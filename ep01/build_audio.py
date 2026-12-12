"""Deterministic original SFX for EP01. No external sample recordings.

The optional reference composite is PRIVATE and is not a clean music stem.
It must never be uploaded to the public code/render repository. All outputs
carry independent technical, listening and publication-rights states.

Example:
  python build_audio.py --sync-motion --revision r01
  python build_audio.py --sync-motion --revision r01 --reference /path/to/MASTER_SOURCE_MIX.m4a
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib
import json
import math
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt, resample_poly

ROOT = Path(__file__).resolve().parent
SR = 48000
FPS = 30
FRAME_COUNT = 1107
DURATION = FRAME_COUNT / FPS
N = round(DURATION * SR)
STEMS = ("FOLEY", "IMPACT", "MAGIC", "COMEDY_SFX", "AMBIENCE")
RIGHTS = {
    "method": "Original deterministic procedural audio synthesis from mathematical signals",
    "third_party_recordings": False,
    "external_sample_dependencies": [],
    "source_code": "build_audio.py",
    "use": "Created for this user and EP01; no third-party recording license required",
    "music_rights_are_separate": True,
}


def db(gain_db):
    return 10.0 ** (float(gain_db) / 20.0)


def timer(seconds):
    return np.arange(max(1, round(seconds * SR)), dtype=np.float64) / SR


def fade(y, attack=.001, release=.02):
    y = np.asarray(y, dtype=np.float64).copy()
    a, r = min(len(y), round(attack * SR)), min(len(y), round(release * SR))
    if a > 0:
        y[:a] *= np.linspace(0.0, 1.0, a)
    if r > 0:
        y[-r:] *= np.linspace(1.0, 0.0, r)
    return y


def unit(y, peak=.9):
    return y * (peak / max(1e-8, float(np.max(np.abs(y)))))


def noise(seconds, seed, low=300, high=9000):
    y = np.random.default_rng(seed).normal(0, 1, round(seconds * SR))
    if low and high:
        sos = butter(2, [low, high], btype="bandpass", fs=SR, output="sos")
    elif high:
        sos = butter(2, high, btype="lowpass", fs=SR, output="sos")
    else:
        sos = butter(2, low, btype="highpass", fs=SR, output="sos")
    return sosfilt(sos, y)


def modal(seconds, fundamental, ratios, amps, decays, seed=0, strike=.08):
    """Inharmonic resonances, rather than a generic blast, for metal/glass."""
    t = timer(seconds)
    y = np.zeros_like(t)
    rng = np.random.default_rng(seed)
    for ratio, amp, decay in zip(ratios, amps, decays):
        # Slight beating adds shell resonance while preserving the attack.
        phase = rng.uniform(-.15, .15)
        y += amp * np.sin(2 * np.pi * fundamental * ratio * t + phase) * np.exp(-t / decay)
        y += amp * .14 * np.sin(2 * np.pi * (fundamental * ratio + 2.7) * t) * np.exp(-t / (decay * .78))
    y += strike * noise(seconds, seed + 800, low=1000, high=10000) * np.exp(-t / .006)
    return fade(unit(y), .0005, .045)


def sfx(name, seed=100):
    if name in ("step_solid", "step_light", "step_dull", "land", "body_catch", "body_hit"):
        light = name == "step_light"
        length = .13 if name.startswith("step") else .24
        t = timer(length)
        freq = 135 if light else 85
        y = .9 * np.sin(2 * np.pi * (freq * t - 90 * t * t)) * np.exp(-t / .035)
        y += noise(length, seed, 500 if light else 190, 8200 if light else 4200) * np.exp(-t / (.014 if light else .023)) * .26
        if name in ("body_hit", "body_catch"):
            y += noise(length, seed + 1, 80, 1000) * np.exp(-t / .06) * .5
        return fade(unit(y), .0005, .025)
    if name == "wood_hit":
        return modal(.25, 210, [1, 2.76, 4.1, 6.7], [1, .5, .25, .1], [.065, .037, .02, .01], seed, .3)
    if name == "stone_hit":
        t = timer(.24)
        y = .45 * noise(.24, seed, 280, 6700) * np.exp(-t / .035)
        y += .32 * np.sin(2 * np.pi * 115 * t) * np.exp(-t / .055)
        return fade(unit(y), .0003, .035)
    if name == "metal_hit":
        return modal(.62, 640, [1, 1.51, 2.43, 3.69, 5.22], [1, .6, .5, .19, .09], [.19, .14, .24, .12, .08], seed, .14)
    if name == "bong":
        # Broad, low bowl/clock-shell fundamental and long round metallic decay.
        # Attack starts precisely at contact, with no reverse swell before it.
        y = modal(1.62, 304, [1, 1.472, 2.13, 2.87, 4.11, 5.34],
                  [1, .62, .52, .38, .16, .055], [.78, .62, .52, .41, .28, .19], seed, .055)
        delay = round(.112 * SR)
        y[delay:] += y[:-delay].copy() * .12
        return fade(unit(y), .0004, .10)
    if name in ("glass_break", "glass_tinkle"):
        length = .9 if name == "glass_break" else .30
        t = timer(length)
        y = np.zeros_like(t)
        rng = np.random.default_rng(seed)
        for i in range(15 if name == "glass_break" else 4):
            start = 0 if i == 0 else int(rng.uniform(.018, length * .65) * SR)
            seglen = (len(y) - start) / SR
            tone = modal(seglen, rng.uniform(1700, 4400), [1, 1.73, 2.32],
                         [1, .31, .15], [.04, .07, .025], seed + i, .18)
            y[start:] += tone * (1 if i == 0 else .25)
        if name == "glass_break":
            y += .30 * noise(length, seed + 99, 2100, 14000) * np.exp(-t / .027)
        return fade(unit(y), .0003, .06)
    if name in ("whoosh", "whoosh_throw", "energy_dissolve"):
        length = .22 if name == "whoosh" else .43 if name == "whoosh_throw" else .65
        t = timer(length)
        y = noise(length, seed, 420 if name != "energy_dissolve" else 170, 6800)
        y *= np.sin(np.pi * t / length) ** (1.9 if name != "energy_dissolve" else .7)
        if name == "energy_dissolve":
            y += .18 * np.sin(2 * np.pi * (720 * t - 390 * t * t)) * np.exp(-t * 5)
        return fade(unit(y), .009, .045)
    if name in ("sparkle", "summon", "mirror_lure"):
        length = .64 if name == "sparkle" else .85
        t = timer(length)
        y = np.zeros_like(t)
        # Sparse ascending overtones make props recognizable before contact.
        for i, freq in enumerate((1046.5, 1568.0, 2093.0, 2794.0)):
            start = int((.0 + .095 * i) * SR)
            tt = np.arange(len(y) - start) / SR
            y[start:] += (np.sin(2 * np.pi * freq * tt) + .12 * np.sin(2 * np.pi * freq * 2.8 * tt)) * np.exp(-tt / .18) * .35
        if name == "summon":
            y += noise(length, seed, 250, 3800) * np.sin(np.pi * t / length) * .16
        if name == "mirror_lure":
            y += .18 * np.sin(2 * np.pi * 523.25 * t) * np.sin(np.pi * t / length) ** 2
        return fade(unit(y), .004, .08)
    if name == "pop":
        t = timer(.19)
        phase = 2 * np.pi * (390 * t - 500 * t * t)
        y = np.sin(phase) * np.exp(-t / .036) + .10 * noise(.19, seed, 450, 4500) * np.exp(-t / .012)
        return fade(unit(y), .001, .025)
    if name == "scuff":
        t = timer(.32)
        return fade(unit(noise(.32, seed, 450, 6000) * np.sin(np.pi * t / .32) * np.exp(-t * 6)), .01, .05)
    if name == "breath":
        t = timer(.50)
        return fade(unit(noise(.50, seed, 300, 2100) * np.sin(np.pi * t / .50) ** 1.5), .035, .08)
    if name == "tick":
        return modal(.09, 1250, [1, 2.72, 4.2], [1, .25, .1], [.009, .006, .003], seed, .2)
    if name == "alarm":
        t = timer(.80)
        y = np.zeros_like(t)
        for i in range(14):
            start = round(i * .052 * SR)
            bell = modal((len(y)-start)/SR, 1470 if i % 2 == 0 else 1810,
                         [1, 1.48, 2.1, 3.2], [1, .3, .12, .05], [.055, .04, .035, .02], seed+i, .07)
            y[start:] += bell * .65
        return fade(unit(y), .001, .04)
    if name in ("chain_rattle", "chain_snap", "chain_drop"):
        length = .40 if name == "chain_rattle" else .65 if name == "chain_snap" else .48
        t = timer(length)
        y = np.zeros_like(t)
        rng = np.random.default_rng(seed)
        for i in range(10 if name != "chain_snap" else 5):
            start = 0 if i == 0 else int(rng.uniform(.012, length * .62) * SR)
            bell = modal((len(y)-start)/SR, rng.uniform(780, 2300),
                         [1, 1.43, 2.84], [1, .3, .11], [.045, .025, .015], seed+i, .22)
            y[start:] += bell * (1.0 if i == 0 else .45)
        if name == "chain_snap":
            y += noise(length, seed+70, 1800, 14000) * np.exp(-t / .011) * .48
            y += np.sin(2*np.pi*180*t) * np.exp(-t/.04) * .21
        return fade(unit(y), .0005, .045)
    if name == "chain_tension":
        t = timer(1.2)
        phase = 2*np.pi*(440*t+160*t*t)
        y = np.sin(phase) * .30 + np.sin(phase*2.13) * .14
        y += noise(1.2,seed,1700,6200) * .14
        y *= (.6+.4*np.sin(2*np.pi*11*t)**2)*np.sin(np.pi*t/1.2)**.6
        return fade(unit(y), .10, .045)
    if name == "shadow_pressure":
        t = timer(.95)
        y = noise(.95,seed,40,1200) * .8
        y += np.sin(2*np.pi*(71*t-11*t*t))*.42
        y *= np.sin(np.pi*t/.95)**.65
        return fade(unit(y), .06, .12)
    if name == "crowd_murmur":
        t = timer(2.5)
        y = np.zeros_like(t)
        # Nonverbal stylized murmur. No words or cloned recognizable voices.
        rng = np.random.default_rng(seed)
        for freq in (126,159,198,237):
            envelope = np.sin(np.pi*t/2.5)**.6 * (.4+.6*np.sin(2*np.pi*rng.uniform(2.5,4.2)*t)**6)
            voice = sum(np.sin(2*np.pi*freq*k*t + .03*np.sin(2*np.pi*7*t))/k for k in range(1,9))
            y += envelope * voice * .11
        y += noise(2.5,seed,480,1900)*.13*np.sin(np.pi*t/2.5)
        return fade(unit(y), .12, .28)
    raise ValueError(f"Unknown SFX {name}")


def stereo(y, pan=0, width=0):
    # Equal-power panning; small deterministic cross-delay adds room to BONG.
    theta = (float(np.clip(pan, -1, 1)) + 1) * math.pi / 4
    out = np.column_stack((y*math.cos(theta), y*math.sin(theta)))
    if width:
        delay = round(.009 * SR)
        out[delay:,0] += y[:-delay] * width * .12
        delay = round(.015 * SR)
        out[delay:,1] += y[:-delay] * width * .10
    return out


def write_wav(path, y):
    path.parent.mkdir(parents=True, exist_ok=True)
    assert np.isfinite(y).all()
    assert float(np.max(np.abs(y))) < .99999, f"Clipping at {path}"
    pcm = np.round(y * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1 if pcm.ndim == 1 else pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def audio_stats(y):
    # Four-times polyphase reconstruction peak is measured, not an ear test.
    true_peak = float(np.max(np.abs(resample_poly(y, 4, 1, axis=0))))
    rms = float(np.sqrt(np.mean(y*y)))
    return {"samples":len(y), "sample_rate":SR, "channels":y.shape[1] if y.ndim>1 else 1,
            "duration_s":len(y)/SR, "sample_peak_dbfs":round(20*math.log10(max(1e-12,float(np.max(np.abs(y))))),3),
            "true_peak_4x_dbtp":round(20*math.log10(max(1e-12,true_peak)),3),
            "rms_dbfs":round(20*math.log10(max(1e-12,rms)),3),
            "finite":bool(np.isfinite(y).all()), "sample_clipping":bool(np.max(np.abs(y))>=1)}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cues_base():
    cues=[]
    def cue(identifier,frame,event,stem,asset,gain,pan=0,note=""):
        cues.append(dict(id=identifier,frame=int(frame),event_or_contact_id=event,stem=stem,
                         asset=asset,gain_db=gain,pan=pan,offset_ms=0,note=note))
    cue("race_jump_takeoff",44,"motivation_jump_takeoff","FOLEY","scuff",-20,-.3)
    cue("race_jump_air",46,"motivation_jump","FOLEY","whoosh",-24,-.15)
    cue("race_landing",65,"motivation_jump_landing","FOLEY","land",-13,.05)
    cue("trophy_summon",80,"trophy_spawn","MAGIC","summon",-18,.45)
    cue("trophy_glint",98,"trophy_readable","MAGIC","sparkle",-22,.35)
    cue("trophy_pop",128,"trophy_contact","COMEDY_SFX","pop",-10,.22)
    cue("trophy_stumble",131,"motivation_stumble","FOLEY","scuff",-15,.10)
    cue("energy_swipe",150,"discipline_clear_energy","FOLEY","whoosh",-22,-.10)
    cue("mirror_summon",165,"mirror_spawn","MAGIC","mirror_lure",-20,.35)
    cue("mirror_lure",190,"mirror_reflection_readable","MAGIC","sparkle",-25,.3)
    cue("shoulder_assist",208,"mirror_shoulder_assist","FOLEY","body_catch",-22,-.1)
    cue("mirror_punch_air",225,"mirror_punch","FOLEY","whoosh",-17,0)
    cue("mirror_shatter",230,"mirror_contact","IMPACT","glass_break",-5,.2)
    cue("mirror_shards_1",236,"mirror_shards_fall","IMPACT","glass_tinkle",-22,.2)
    cue("mirror_shards_2",245,"mirror_shards_fall","IMPACT","glass_tinkle",-26,-.05,
        "Airborne glass cascade; no unmeasured stair landing is asserted")
    cue("crowd_arrival",256,"crowd_spawn","MAGIC","summon",-25,.4)
    cue("crowd_murmur",263,"crowd_taunt","AMBIENCE","crowd_murmur",-30,.1)
    cue("obstacle_wood_flight",278,"npc_wood_throw","FOLEY","whoosh",-21,.5)
    cue("parry_wood",285,"npc_parry","IMPACT","wood_hit",-13,-.05)
    cue("wood_fall_air",296,"npc_wood_fall","FOLEY","whoosh",-28,-.55)
    cue("obstacle_stone_flight",305,"npc_stone_throw","FOLEY","whoosh",-19,.45)
    cue("dodge_scuff",310,"npc_dodge","FOLEY","scuff",-20,-.05)
    cue("stone_miss_air",318,"npc_stone_fall","FOLEY","whoosh_throw",-23,-.5,
        "Stone misses and continues falling; geometry exposes no measured ground contact")
    cue("obstacle_metal_flight",331,"npc_metal_throw","FOLEY","whoosh",-21,.4)
    cue("kick_air",335,"npc_kick","FOLEY","whoosh",-18,-.05)
    cue("kick_metal",338,"npc_kick_contact","IMPACT","metal_hit",-13,.15)
    cue("metal_fall_rattle",350,"npc_metal_fall","IMPACT","metal_hit",-29,-.55,
        "Quiet ringing tail from the already-struck metal object, not a new stair impact")
    for i,frame in enumerate((372,404,436)):
        cue(f"fatigue_breath_{i}",frame,"motivation_fatigue","FOLEY","breath",-29,.05)
    for i,frame in enumerate((455,464)):
        cue(f"clock_setup_tick_{i}",frame,"clock_setup","COMEDY_SFX","tick",-24,.5)
    cue("clock_alarm_setup",470,"clock_alarm_setup","COMEDY_SFX","alarm",-16,.5)
    cue("clock_alarm_setup_tail",493,"clock_alarm_setup","COMEDY_SFX","alarm",-22,.5)
    cue("motivation_trip",510,"motivation_trip","FOLEY","scuff",-14,.05)
    cue("discipline_catch_friend",516,"trip_catch","FOLEY","body_catch",-16,-.05)
    cue("chain_summon",545,"chain_spawn","MAGIC","summon",-19,.4)
    cue("chain_attach",560,"chain_ankle_attach","IMPACT","chain_rattle",-15,.0)
    for i,frame in enumerate((575,590,619,638,680,694)):
        cue(f"chain_drag_{i}",frame,"chain_pull","IMPACT","chain_rattle",-19,-.2)
    cue("rescue_grab",600,"rescue_hand_attach","FOLEY","body_catch",-20,-.25)
    cue("rescue_brace",607,"rescue_foot_brace","FOLEY","scuff",-23,-.15)
    cue("chain_tension_1",665,"chain_tension","IMPACT","chain_tension",-19,-.15)
    cue("chain_tension_2",714,"chain_tension","IMPACT","chain_tension",-16,-.1)
    for i,frame in enumerate((575,613,638,676,694,720)):
        cue(f"chain_brace_{i}",frame,"chain_heave","FOLEY","scuff",-16,-.22)
    cue("chain_snap",720,"chain_break","IMPACT","chain_snap",-5,-.05)
    cue("chain_drop_1",725,"chain_broken_end_fall","IMPACT","chain_drop",-22,-.35)
    cue("chain_drop_2",737,"chain_links_fall_rattle","IMPACT","chain_drop",-25,-.55)
    cue("rescue_recovery",748,"motivation_recovery","FOLEY","breath",-30,.0)
    cue("hand_release",756,"rescue_hand_release","FOLEY","scuff",-29,-.1)
    cue("recovery_hop_air",759,"motivation_recovery_hop","FOLEY","whoosh",-20,.12)
    cue("shadow_summon",784,"shadow_spawn","MAGIC","summon",-21,.5)
    cue("shadow_pressure",795,"shadow_push","MAGIC","shadow_pressure",-19,.3)
    cue("shadow_block",805,"shadow_block_contact","IMPACT","body_hit",-13,.05)
    cue("shadow_repel_air",830,"shadow_repel","FOLEY","whoosh",-17,.1)
    cue("shadow_repel_hit",836,"shadow_repel_contact","IMPACT","body_hit",-11,.2)
    cue("shadow_dissolve",838,"shadow_dissolve","MAGIC","energy_dissolve",-20,.4)
    cue("clock_alarm_callback",857,"clock_callback","COMEDY_SFX","alarm",-16,.5)
    cue("clock_incoming",878,"clock_antagonist_release","FOLEY","whoosh_throw",-16,.2)
    cue("clock_duck",884,"clock_motivation_duck","FOLEY","scuff",-25,-.05)
    cue("clock_catch",892,"clock_hero_attach","IMPACT","body_catch",-16,-.1)
    cue("clock_catch_tick",894,"clock_hero_hold","COMEDY_SFX","tick",-26,-.1)
    cue("clock_throw_return",906,"clock_hero_release","FOLEY","whoosh_throw",-10,.25)
    cue("clock_BONG",918,"clock_head_contact","COMEDY_SFX","bong",-1.8,.40,
        "Exact head contact, no pre-hit sound; 1.62s metallic bowl decay, not an explosion")
    cue("clock_bounce",924,"clock_rebound","COMEDY_SFX","metal_hit",-21,.45)
    cue("distraction_gag_fall",933,"clock_distraction_fall","IMPACT","body_hit",-15,.4)
    cue("clock_fall_rattle",940,"clock_airborne_rattle","COMEDY_SFX","tick",-29,.55,
        "Loose clock mechanism rattles during fall; no ground-contact cue without a landing event")
    cue("distraction_last_swing",979,"distraction_last_attack","FOLEY","whoosh",-21,.4)
    cue("motivation_last_block",984,"motivation_final_block","IMPACT","body_hit",-13,.1)
    cue("partner_clear_hop_air",991,"motivation_clear_push_corridor","FOLEY","whoosh",-21,.25)
    cue("discipline_push_air",1008,"discipline_final_push","FOLEY","whoosh",-18,.1)
    cue("discipline_final_push",1013,"discipline_final_push_contact","IMPACT","body_hit",-10,.2)
    for i,(frame,gain,pan) in enumerate(((1024,-18,.1),(1033,-22,-.25),(1043,-27,-.65))):
        cue(f"distraction_stair_hit_{i}",frame,"distraction_tumble","IMPACT","body_hit",gain,pan)
    return cues


def motion_steps(cues):
    """Read current animation, returning cues from actual swing-to-stance changes.

    Deliberately no made-up default cadence: missing API is explicitly reported.
    """
    try:
        # Freeze one source snapshot: an editor may be changing the live file
        # while the independent audio task runs. Receipt hash must identify the
        # bytes actually executed, not a later read of the mutable file.
        from types import ModuleType
        motion_source = (ROOT/"ep01_motion.py").read_bytes()
        motion = ModuleType("audio_frozen_ep01_motion")
        exec(compile(motion_source,str(ROOT/"ep01_motion.py"),"exec"),motion.__dict__)
    except Exception as e:
        return {"status":"NOT_SYNCED", "reason":f"Animation API unavailable: {type(e).__name__}: {e}", "count":0}
    if not hasattr(motion,"scene_state"):
        return {"status":"NOT_SYNCED", "reason":"scene_state API unavailable", "count":0}
    stage_module=importlib.import_module('ep01_stage')
    stage_class=stage_module.EP01Stage
    count = 0
    cast=(("discipline","step_solid",-15,-.22),
          ("motivation","step_light",-18,.08),
          ("distraction","step_dull",-24,.55))
    previous=motion.scene_state(0,stage_class(0,progress=motion.root_progress(0)))['actors']
    previous_hit={actor:-999 for actor,_,_,_ in cast}
    jump_start=jump_landing=None
    gag_landing=next(q for q in cues if q['id']=='distraction_gag_fall')
    gag_landing_contact=None
    recovery_steps=[]
    for frame in range(1,FRAME_COUNT):
        state=motion.scene_state(frame,stage_class(frame,progress=motion.root_progress(frame)))
        actors=state['actors']
        if frame==gag_landing['frame']:
            gag_landing_contact=next((q for q in state.get('contacts',[]) if
                q.get('id')==gag_landing['event_or_contact_id'] and q.get('frame')==frame and q.get('gap',1e9)<=3),None)
        if frame<75:
            if previous['motivation']['grounded'] and not actors['motivation']['grounded']:
                jump_start=frame-1
            if not previous['motivation']['grounded'] and actors['motivation']['grounded']:
                jump_landing=frame
        for actor,asset,base_gain,pan in cast:
            current=actors[actor]
            prior=previous[actor]
            if not current.get('grounded',True) or current.get('opacity',1)<.18:
                continue
            recovery=(actor=='distraction' and gag_landing_contact is not None and
                      gag_landing['frame']<frame<=gag_landing['frame']+13)
            if current['progress']<prior['progress'] and not recovery:
                continue
            before={q['side']:q for q in prior.get('foot_contacts',[])}
            for foot in current.get('foot_contacts',[]):
                old=before.get(foot['side'],{})
                touchdown=foot['phase']=='stance' and old.get('phase') in ('swing','airborne')
                if touchdown and frame-previous_hit[actor]>=4:
                    # A full-body landing has one stronger explicit cue.
                    if actor=='motivation' and frame<75 and (jump_landing and abs(frame-jump_landing)<4):
                        continue
                    if actor=='distraction' and frame==gag_landing['frame']:
                        continue  # The shared full-body landing cue already covers this contact.
                    gain=base_gain
                    if actor=='motivation' and 360<=frame<450:
                        gain-=3*(frame-360)/90
                    cues.append({'id':f'step_{actor}_{frame:04d}','frame':frame,
                        'event_or_contact_id':f"{actor}_{foot['side']}_step_{foot['step']}",
                        'stem':'FOLEY','asset':asset,'gain_db':round(gain,3),'pan':pan,'offset_ms':0,
                        'note':'Derived from actual grounded foot_contacts phase transition to stance',
                        'foot':{'side':foot['side'],'step':foot['step'],'lane':foot['lane']}})
                    count+=1
                    previous_hit[actor]=frame
                    if recovery:
                        cues[-1]['note']='Derived from a supported recovery replant; backward root progress is intentional'
                        recovery_steps.append(frame)
        previous=actors
    for cue in cues:
        if cue['id']=='race_jump_takeoff' and jump_start is not None:cue['frame']=jump_start
        if cue['id']=='race_jump_air' and jump_start is not None:cue['frame']=jump_start+2
        if cue['id']=='race_landing' and jump_landing is not None:cue['frame']=jump_landing
    return {"status":"SYNCED_TO_FOOT_CONTACT_STATES", "count":count,
            "method":"Visible grounded swing/airborne-to-stance transitions during forward gait or verified supported recovery; full-body landing replaces simultaneous footstep",
            "opening_jump":{"takeoff_frame":jump_start,"landing_frame":jump_landing},
            "clock_fall_landing":{"frame":gag_landing['frame'],"event_or_contact_id":gag_landing['event_or_contact_id'],
                "contact_gap_px":gag_landing_contact.get('gap') if gag_landing_contact else None,
                "body_hit_replaces_simultaneous_footstep":True,"recovery_footstep_frames":recovery_steps},
            "stage_source_sha256":sha(ROOT/"ep01_stage.py"),
            "motion_source_sha256":hashlib.sha256(motion_source).hexdigest()}


def remap_events(cues, event_overrides):
    if not event_overrides:
        return
    for cue in cues:
        if cue["event_or_contact_id"] in event_overrides:
            cue["frame"] = int(event_overrides[cue["event_or_contact_id"]])


def apply_contract(cues):
    """One shared source for picture, FX and primary SFX contact frames."""
    contract = importlib.import_module("ep01_contract")
    cue_to_event = {
        "trophy_pop":"trophy_touch", "shoulder_assist":"mirror_assist",
        "mirror_shatter":"mirror_break", "parry_wood":"npc_parry",
        "dodge_scuff":"npc_dodge", "kick_metal":"npc_kick",
        "clock_alarm_setup":"clock_setup", "motivation_trip":"trip",
        "discipline_catch_friend":"support", "chain_attach":"chain_attach",
        "rescue_grab":"hand_grab", "chain_snap":"chain_break",
        "hand_release":"hand_release", "shadow_block":"shadow_contact",
        "shadow_repel_hit":"shadow_repel", "clock_incoming":"clock_throw",
        "clock_catch":"clock_catch", "clock_throw_return":"clock_return",
        "clock_BONG":"clock_hit", "motivation_last_block":"final_block",
        "discipline_final_push":"final_push",
    }
    for cue in cues:
        if cue['id'] in cue_to_event:
            key=cue_to_event[cue['id']]
            cue['event_or_contact_id']=key
            cue['frame']=int(contract.EVENTS[key])
            cue['contract_source']='ep01_contract.EVENTS'
    return {"source":"ep01_contract.py", "sha256":sha(ROOT/'ep01_contract.py'),
            "primary_contacts":len(cue_to_event), "status":"SYNCED_TO_SHARED_EVENT_CONTRACT"}


def read_audio(path):
    cp=subprocess.run(["ffmpeg","-v","error","-i",str(path),"-vn","-ac","2","-ar",str(SR),
                       "-f","f32le","-"],check=True,capture_output=True)
    y=np.frombuffer(cp.stdout,dtype="<f4").reshape(-1,2).astype(np.float64)
    if len(y)<N:
        raise ValueError(f"Reference has {len(y)} samples, needs {N}; refusing silent padding")
    return y[:N].copy()


def run(args):
    dest=Path(args.output).resolve()
    dest.mkdir(parents=True,exist_ok=True)
    assets=dest/"sfx_assets"
    assets.mkdir(exist_ok=True)
    cue_list=cues_base()
    event_sync=apply_contract(cue_list)
    motion_status=motion_steps(cue_list) if args.sync_motion else {"status":"NOT_REQUESTED","count":0}
    if args.event_overrides:
        remap_events(cue_list,json.loads(Path(args.event_overrides).read_text()))
    cue_list.sort(key=lambda c:(c["frame"],c["id"]))
    assert len({c['id'] for c in cue_list})==len(cue_list)
    stems={name:np.zeros((N,2),dtype=np.float64) for name in STEMS}
    kinds=sorted({q["asset"] for q in cue_list})
    rendered={}
    for index,name in enumerate(kinds):
        y=sfx(name,seed=410731+index*100)
        rendered[name]=y
        write_wav(assets/(name+".wav"),y)
    for q in cue_list:
        y=rendered[q["asset"]]
        out=stereo(y,q["pan"],width=.7 if q["asset"]=="bong" else 0)*db(q["gain_db"])
        start=round((q["frame"]/FPS+q["offset_ms"]/1000)*SR)
        end=min(N,start+len(out))
        if not 0<=start<N:
            raise ValueError(f"Cue outside timeline: {q}")
        stems[q["stem"]][start:end]+=out[:end-start]
        active=np.flatnonzero(np.abs(y)>1e-5)
        onset_offset=int(active[0]) if len(active) else None
        q.update(file=f"audio/sfx_assets/{q['asset']}.wav", duration_s=round(len(y)/SR,6),
                 source_rights="ORIGINAL_PROCEDURAL_SYNTHESIS_SEE_AUDIO_QA", status="SYNTHESIZED_NOT_LISTENED",
                 fade={"attack_in_asset":True,"tail_in_asset":True},
                 actual_start_sample=start, target_frame_sample=q["frame"]*(SR//FPS),
                 onset_offset_samples=onset_offset,asset_sha256=sha(assets/(q["asset"]+".wav")))
    combined=sum(stems.values())
    measured_peak=float(np.max(np.abs(resample_poly(combined,4,1,axis=0))))
    trim=min(db(2.0),db(-1.6)/max(1e-8,measured_peak))
    for name in stems:
        stems[name]*=trim
    combined*=trim
    # All stems retain exactly N samples; fade only the final five frames.
    tail=round(5/FPS*SR)
    ending=np.linspace(1,0,tail)[:,None]
    for y in stems.values():
        y[-tail:]*=ending
    combined[-tail:]*=ending
    files=[]
    stats={}
    for name,y in stems.items():
        path=dest/(name+".wav")
        write_wav(path,y)
        files.append(path)
        stats[name]=audio_stats(y)
    sfx_path=dest/"SFX_ONLY.wav"
    write_wav(sfx_path,combined)
    files.append(sfx_path)
    stats["SFX_ONLY"]=audio_stats(combined)
    # The gag excerpt is an actual audio file for later listening, not approval.
    gagpath=dest/"CLOCK_GAG_SFX_REVIEW.wav"
    write_wav(gagpath,combined[855*(SR//FPS):975*(SR//FPS)])
    files.append(gagpath)
    source_ref=None
    if args.reference:
        ref=Path(args.reference).resolve()
        music=read_audio(ref)
        music_gain=db(1.0)
        # Mild smooth peak compression; no time change.
        music=np.tanh(music*1.1)/1.1
        duck=np.ones(N)
        bong_frame=next(q["frame"] for q in cue_list if q["id"]=="clock_BONG")
        center=round(bong_frame/FPS*SR)
        # 20 ms descent, 140 ms low plateau, 180 ms recovery. No tempo change.
        a,b,c,d=(center-round(.02*SR),center,center+round(.14*SR),center+round(.32*SR))
        duck[a:b]=np.linspace(1,db(-6),b-a)
        duck[b:c]=db(-6)
        duck[c:d]=np.linspace(db(-6),1,d-c)
        music*=music_gain*duck[:,None]
        private=music+combined
        # Bounded soft saturation to restore average energy, not arbitrary
        # clipping or a single +6.8 dB gain. Preserve SFX/musical timing.
        target=db(-12.5)
        current=np.sqrt(np.mean(np.mean(private,axis=1)**2))
        drive=min(db(4.0),max(1.0,target/max(1e-8,current)))
        private=np.tanh(private*drive/0.94)*0.94
        peak=float(np.max(np.abs(resample_poly(private,4,1,axis=0))))
        private_gain=min(1.0,db(-1.4)/max(1e-8,peak))
        private*=private_gain
        private[-tail:]*=ending
        privatepath=dest/"PRIVATE_SOURCE_REFERENCE_PLUS_SFX.wav"
        write_wav(privatepath,private)
        files.append(privatepath)
        stats["PRIVATE_SOURCE_REFERENCE_PLUS_SFX"]=audio_stats(private)
        # MUSIC_REFERENCE retains the original mix, including possible legacy SFX.
        music_path=dest/"PRIVATE_MUSIC_REFERENCE_NOT_CLEAN.wav"
        write_wav(music_path,music*private_gain)
        files.append(music_path)
        stats["PRIVATE_MUSIC_REFERENCE_NOT_CLEAN"]=audio_stats(music*private_gain)
        source_ref={"file_name":ref.name,"sha256":sha(ref),"edit_start_s":0,"duration_s":DURATION,
                    "generation_revision":args.revision,
                    "gain_db":1.0,"clean_music":False,"tempo_changed":False,"time_stretch":False,
                    "private_only":True,"publication_rights":"UNVERIFIED",
                    "legacy_sfx_presence":"POSSIBLE_NOT_LISTENED","music_identity":"ATTRIBUTION_IDENTIFIED_EXACT_AUDIO_MATCH_UNVERIFIED",
                    "music_provenance_file":"audio/MUSIC_PROVENANCE.json","clean_recording_edit_start_s":None,
                    "gag_duck":{"contact_frame":bong_frame,"attack_ms":20,"hold_ms":140,"release_ms":180,"depth_db":6},
                    "soft_limiter_drive_db":round(20*math.log10(drive),4),"additional_mix_attenuation_db":round(20*math.log10(private_gain),4)}
    receipt={"episode_id":"EP01_DISCIPLINE_MOTIVATION","revision":args.revision,
             "format":{"sample_rate":SR,"channels":2,"samples":N,"duration_s":DURATION,"fps":FPS,"frame_count":FRAME_COUNT},
             "cue_count":len(cue_list),"cue_status":"IMPLEMENTED_NOT_LISTENED",
             "event_sync":event_sync,
             "motion_sync":motion_status,"technical_status":"PASS" if all(s['finite'] and not s['sample_clipping'] and s['true_peak_4x_dbtp']<=-1 for s in stats.values()) else "FAIL",
             "listening_status":"NOT_TESTED","picture_sync_review":"NOT_TESTED",
             "public_music_rights":"UNVERIFIED","clean_music_file":None,
             "release_status":"AUDIO_RELEASE_BLOCKED","sfx_rights":RIGHTS,
             "global_sfx_attenuation_db":round(20*math.log10(trim),4),
             "reference":source_ref,"stats":stats,
             "files":[{"file":p.name,"bytes":p.stat().st_size,"sha256":sha(p),
                       "public_safe_no_third_party_samples":not p.name.startswith('PRIVATE_')} for p in files],
             "limitations":["No available tool performs real audio listening; waveform and codec checks do not establish listening pass.",
                            "Source-video music attribution is documented in MUSIC_PROVENANCE.json; exact clean recording, edit offset and reuse rights remain unverified, with possible old story SFX.",
                            "Private composite is for internal cue comparison only; it is not a release-ready music mix.",
                            "Footstep sync is numerical and must be reviewed against actual motion playback."]}
    (dest/"AUDIO_QA.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    (dest/"AUDIO_CUES.json").write_text(json.dumps(cue_list,ensure_ascii=False,indent=2)+"\n")
    with (dest/"AUDIO_CUES.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["id","frame","event_or_contact_id","stem","file","gain_db","duration_s","pan","status"])
        w.writeheader()
        for q in cue_list:w.writerow({k:q[k] for k in w.fieldnames})
    (dest/"README_AUDIO.txt").write_text(
        "EP01 — AUDIO PACKAGE\n"
        "Real deterministic synthesized SFX: FOLEY, IMPACT, MAGIC, COMEDY_SFX and AMBIENCE.\n"
        "48 kHz stereo, exactly 36.9 s / 1,771,200 samples for each full stem and mix.\n"
        "SFX_ONLY.wav includes original procedural effects; no music.\n"
        "PRIVATE_ files contain supplied source audio: internal cue comparison only. Never upload them to public GitHub.\n"
        "They are not clean music stems. See MUSIC_PROVENANCE.json for identified attribution; exact audio match, clean recording offset and publication rights remain unverified.\n"
        "BONG is synthesized metallic resonance at F918 (unless event override changes it), with decay.\n"
        "No real listening or picture-plus-sound playback review has occurred: NOT_TESTED.\n"
        "This package is not release approved. See AUDIO_QA.json for measured technical values.\n"
        "Rebuild: python build_audio.py --sync-motion --revision <revision>\n"
        "Optional private reference: add --reference <MASTER_SOURCE_MIX.m4a>\n"
        "Audio timing override: --event-overrides <JSON mapping event_or_contact_id to frame>\n")
    print(json.dumps({"audio_output":str(dest),"cue_count":len(cue_list),"motion_sync":motion_status,
                      "technical_status":receipt["technical_status"],"listening":"NOT_TESTED",
                      "release":"AUDIO_RELEASE_BLOCKED","sfx_true_peak":stats["SFX_ONLY"]["true_peak_4x_dbtp"]},indent=2))


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",default=str(ROOT/"audio"))
    ap.add_argument("--revision",default="r01")
    ap.add_argument("--sync-motion",action="store_true")
    ap.add_argument("--reference",help="Optional PRIVATE mixed reference, not public or release music")
    ap.add_argument("--event-overrides",help="JSON event/contact ID to frame mapping")
    run(ap.parse_args())
