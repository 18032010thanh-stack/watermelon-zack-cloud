"""Measure evaluated Blender pose endpoints and editability at render time."""

from math import radians

import bpy
from mathutils import Vector

from motion import FEET, FPS, Motion


def evaluated_tail(rig, bone):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = rig.evaluated_get(depsgraph)
    return evaluated.matrix_world @ evaluated.pose.bones[bone].tail


def evaluated_head(rig, bone):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = rig.evaluated_get(depsgraph)
    return evaluated.matrix_world @ evaluated.pose.bones[bone].head


def verify_editability(character):
    rig = character.rig
    bones = rig.pose.bones
    target = bones["CTRL_leg_target.near"]
    tip = "FK_leg_lower.near"
    base = target.location.copy()
    old_tail = evaluated_tail(rig, tip)
    target.location.x += 0.16
    target.location.y += 0.07
    bpy.context.view_layer.update()
    new_tail = evaluated_tail(rig, tip)
    ik_edit_error = (new_tail - evaluated_head(rig, target.name)).length
    movement = (new_tail - old_tail).length
    target.location = base

    setting = "IK_leg_near"
    before = bones["FK_leg_upper.near"].rotation_euler.z
    rig[setting] = 0.0
    rig.update_tag()
    bpy.context.view_layer.update()
    fk_before = evaluated_tail(rig, tip)
    bones["FK_leg_upper.near"].rotation_euler.z = before + radians(16)
    bpy.context.view_layer.update()
    fk_change = (evaluated_tail(rig, tip) - fk_before).length
    bones["FK_leg_upper.near"].rotation_euler.z = before
    rig[setting] = 1.0
    rig.update_tag()
    bpy.context.view_layer.update()

    if ik_edit_error > 0.005 or movement < 0.10 or fk_change < 0.12:
        raise RuntimeError(f"{rig.name} editability failed: IK {ik_edit_error=}, {movement=}, FK {fk_change=}")
    return {"ik_target_edit_m": movement, "ik_target_error_m": ik_edit_error, "fk_pose_edit_m": fk_change}


def verify_blender(views, settings):
    report = {"frames": {}, "characters": {}, "limits_m": {
        "ankle_target_error": 0.009, "wrist_target_error": 0.009,
        "stance_frame_drift": 0.009, "hand_contact_error": 0.009,
    }}
    trajectories = {}
    for name, character in views.items():
        scene, rig = character.scene, character.rig
        bpy.context.window.scene = scene
        current = Motion(character.profile, *settings)
        comparison = Motion(character.profile, speed=1.25, stride=0.80, amplitude=0.70)
        initial_target = current.sample(0.92)["hands"]["near"]
        variant_target = comparison.sample(0.92)["hands"]["near"]
        option_change = (Vector(variant_target) - Vector(initial_target)).length
        stats = {
            "max_ankle_target_error_m": 0.0, "max_stance_frame_drift_m": 0.0,
            "min_foot_surface_height_m": 0.0, "max_hand_contact_error_m": 0.0,
            "max_wrist_target_error_m": 0.0, "contact_frames": 0,
        }
        previous = {}
        camera_path = []
        root_path = []
        advance_lean, retreat_lean = [], []
        for frame in range(1, scene.frame_end+1):
            scene.frame_set(frame)
            pose = current.sample((frame-1)/FPS)
            evaluated = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            root_path.append(evaluated.pose.bones["CTRL_Root"].head.x)
            camera_path.append(scene.camera.location.x)
            if pose["state"] == "advance":
                advance_lean.append(pose["lean"])
            if pose["state"] == "retreat":
                retreat_lean.append(pose["lean"])
            for side in FEET:
                x, height, planted = pose["feet"][side]
                radius = character.profile["stroke"] / 2
                point = evaluated.pose.bones[f"FK_leg_lower.{side}"].tail
                error = (point - Vector((x, height + radius, 0))).length
                stats["max_ankle_target_error_m"] = max(stats["max_ankle_target_error_m"], error)
                if stats["max_ankle_target_error_m"] == error:
                    stats["ankle_error_frame"] = frame
                    stats["ankle_error_side"] = side
                stats["min_foot_surface_height_m"] = min(stats["min_foot_surface_height_m"], point.y - radius)
                if side in previous and planted and previous[side][1]:
                    drift = (point - previous[side][0]).length
                    stats["max_stance_frame_drift_m"] = max(stats["max_stance_frame_drift_m"], drift)
                previous[side] = point.copy(), planted
                wrist = evaluated.pose.bones[f"FK_arm_lower.{side}"].tail
                wrist_error = (wrist - Vector((*pose["hands"][side], 0))).length
                stats["max_wrist_target_error_m"] = max(stats["max_wrist_target_error_m"], wrist_error)
            if pose["grip"]:
                tip = evaluated.pose.bones["FK_arm_lower.near"].tail
                surface = character.prop.location.x
                target = Vector((surface - character.profile["stroke"]/2, character.profile["push"]["wrist_y"], 0))
                stats["contact_frames"] += 1
                stats["max_hand_contact_error_m"] = max(stats["max_hand_contact_error_m"], (tip-target).length)
        peak_x = max(root_path)
        speeds = [(b-a)*FPS for a, b in zip(root_path, root_path[1:])]
        forward_speeds = [s for s in speeds if s > 0.10]
        backward_speeds = [-s for s in speeds if s < -0.10]
        stats.update({
            "forward_distance_m": peak_x - root_path[0], "backward_distance_m": peak_x - root_path[-1],
            "forward_speed_range_mps": [min(forward_speeds), max(forward_speeds)],
            "backward_speed_range_mps": [min(backward_speeds), max(backward_speeds)],
            "minimum_advance_torso_degrees": min(advance_lean), "maximum_advance_torso_degrees": max(advance_lean),
            "minimum_retreat_torso_degrees": min(retreat_lean), "maximum_retreat_torso_degrees": max(retreat_lean),
            "candidate_variant_wrist_change_m": option_change,
            "camera_x_at_start_peak_end_m": [camera_path[0], max(camera_path), camera_path[-1]],
            "rig_bones": len(rig.pose.bones),
        })
        scene.frame_set(1)
        stats.update(verify_editability(character))
        scene.frame_set(46)
        report["frames"][name] = scene.frame_end
        report["characters"][name] = stats
        trajectories[name] = root_path
    for name, stats in report["characters"].items():
        if (
            stats["max_ankle_target_error_m"] > report["limits_m"]["ankle_target_error"]
            or stats["max_wrist_target_error_m"] > report["limits_m"]["wrist_target_error"]
            or stats["max_stance_frame_drift_m"] > report["limits_m"]["stance_frame_drift"]
            or stats["max_hand_contact_error_m"] > report["limits_m"]["hand_contact_error"]
            or min(stats["forward_distance_m"], stats["backward_distance_m"]) < 0.35
            or stats["minimum_retreat_torso_degrees"] >= stats["maximum_advance_torso_degrees"] - 5
            or stats["min_foot_surface_height_m"] < -0.006
            or stats["forward_speed_range_mps"][1] - stats["forward_speed_range_mps"][0] < 0.40
            or stats["backward_speed_range_mps"][1] - stats["backward_speed_range_mps"][0] < 0.40
        ):
            raise RuntimeError(f"{name} motion/contact verification: {stats}")
    if len({tuple(path) for path in trajectories.values()}) != len(views):
        raise RuntimeError("Two characters have identical root paths")
    if report["characters"]["Discipline"]["contact_frames"] < 5:
        raise RuntimeError("Discipline did not maintain slider contact")
    bpy.context.window.scene = views["Madness"].scene
    return report


def verify_jump(views, settings):
    from jump import Jump, RunJump

    report = {"frames": {}, "characters": {}}
    for name, character in views.items():
        scene = character.scene
        bpy.context.window.scene = scene
        jump = (RunJump if scene["performance"] == "run_jump" else Jump)(character.profile, *settings)
        roots = []
        previous = {}
        last_joints = {}
        largest_delta = 0.0
        airborne = []
        hip_heights = []
        max_error = 0.0
        drift = 0.0
        floor = float("inf")
        min_clearance = float("inf")
        for frame in range(1, scene.frame_end+1):
            scene.frame_set(frame)
            pose = jump.sample((frame-1)/FPS)
            rig = character.rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            bones = rig.pose.bones
            for bone in bones:
                if bone.name.startswith("FK_"):
                    tip = bone.tail.copy()
                    if bone.name in last_joints:
                        change = (tip - last_joints[bone.name]).length
                        largest_delta = max(largest_delta, change)
                        if change > 0.31 * jump.speed:
                            raise ValueError(f"{name} {bone.name} discontinuity at {frame}: {change} m")
                    last_joints[bone.name] = tip
            roots.append(bones["CTRL_Root"].head.x)
            hip_heights.append(bones["CTRL_Pelvis"].head.y)
            crown = bones["CTRL_Head"].tail.y + character.profile["head"]
            min_clearance = min(min_clearance, scene.camera.location.y + scene.render.resolution_y/200 - 0.48 - crown)
            soles = []
            for side in FEET:
                x, lift, planted = pose["feet"][side]
                radius = character.profile["stroke"]/2
                foot = bones[f"FK_leg_lower.{side}"].tail.copy()
                wrist = bones[f"FK_arm_lower.{side}"].tail
                soles.append(foot.y-radius)
                max_error = max(max_error, (foot-Vector((x, lift+radius, 0))).length,
                                (wrist-Vector((*pose["hands"][side], 0))).length)
                if planted and side in previous:
                    drift = max(drift, (foot-previous[side]).length)
                if planted:
                    previous[side] = foot
                else:
                    previous.pop(side, None)
            floor = min(floor, *soles)
            if min(soles) > 0.001:
                airborne.append(frame)
        if not airborne or airborne != list(range(airborne[0], airborne[-1]+1)):
            raise ValueError(f"Missing or interrupted jump in {name}")
        landing = airborne[-1] + 1
        measured = {
            "max_limb_delta_m_per_frame": largest_delta,
            "first_airborne_frame": airborne[0], "ground_contact_frame": landing,
            "peak_hip_rise_m": max(hip_heights)-hip_heights[0],
            "landing_compression_m": hip_heights[landing-1]-min(hip_heights[landing-1:]),
            "max_target_error_m": max_error, "max_planted_drift_m": drift,
            "minimum_floor_m": floor, "minimum_label_clearance_m": min_clearance,
        }
        if (max_error > 0.002 or drift > 0.001 or floor < -0.001 or min_clearance < 0
                or measured["landing_compression_m"] < 0.04
                or abs(landing-1-jump.touch*FPS/jump.speed) > 1.1):
            raise ValueError(f"{name} jump QA failed: {measured}")
        if isinstance(jump, RunJump):
            velocities = [(b-a)*FPS for a,b in zip(roots,roots[1:])]
            if min(velocities) <= 0:
                raise ValueError(f"{name} stopped between actions")
            for event, time in (("takeoff", jump.takeoff), ("landing", jump.touch)):
                k = round(time*FPS/jump.speed)
                delta = abs(velocities[k]-velocities[k-1])
                measured[event+"_speed_delta_mps"] = delta
                if delta > 0.12*jump.speed**2:
                    raise ValueError(f"{name} {event} speed discontinuity: {delta}")
            measured["travel_m"] = roots[-1]-roots[0]
        scene.frame_set(1)
        measured.update(verify_editability(character))
        scene.frame_set(42)
        report["characters"][name] = measured
        report["frames"][name] = scene.frame_end
    bpy.context.window.scene = views["Madness"].scene
    return report
