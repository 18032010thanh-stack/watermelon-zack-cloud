"""Source-facing wheel views and continuous hero placement for climax proof.

This is a scene/bake adapter. The author engine, original R6 rig, other proof
cameras and the backpack are unchanged. A fixed actor placement spans both
wheel views; rigid R6 wrists are solved on the real rim, then released smoothly.
"""
import math

WHEEL_CENTER = (-12.0, 4.7, 21.2)
WHEEL_RADIUS = 3.2
BACKPLATE_CENTER = (-12.0, 6.95, 21.2)
BACKPLATE_RADIUS = 2.70
BACKPLATE_DEPTH = .32
HERO_XY = (-8.1, 4.05)
HERO_YAW = 40.0
HAND_PLANE = 4.35

# Modest absolute drift within each observed shot. The hard cut is retained.
VIEW1_START = dict(tx=-7.2, ty=4.0, tz=20.58, dist=16.05, az=159.0, el=22.0, fov=48.0)
VIEW1_END = dict(tx=-7.8, ty=4.0, tz=20.58, dist=15.65, az=160.0, el=22.0, fov=48.0)
VIEW2_START = dict(tx=-10.35, ty=4.6, tz=21.5, dist=14.0, az=209.0, el=38.0, fov=48.0)
VIEW2_END = dict(tx=-10.35, ty=4.6, tz=21.5, dist=13.7, az=211.0, el=38.0, fov=48.0)


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _mv(a, b):
    return tuple(_dot(row, b) for row in a)


def _transpose(a):
    return tuple(zip(*a))


def _mm(a, b):
    return tuple(tuple(_dot(row, col) for col in zip(*b)) for row in a)


def _normalize(v):
    n = math.sqrt(_dot(v, v))
    return tuple(x/n for x in v)


def _align(a, b):
    """Shortest rotation mapping one direction to the other; no stretch."""
    a, b = _normalize(a), _normalize(b)
    v = _cross(a, b)
    c = max(-1.0, min(1.0, _dot(a, b)))
    if c < -.999999:
        axis = _normalize(_cross(a, (1,0,0) if abs(a[0]) < .9 else (0,1,0)))
        return tuple(tuple(2*axis[i]*axis[j]-(1 if i == j else 0)
                           for j in range(3)) for i in range(3))
    skew = ((0,-v[2],v[1]),(v[2],0,-v[0]),(-v[1],v[0],0))
    square = _mm(skew, skew)
    return tuple(tuple((1 if i == j else 0)+skew[i][j]+square[i][j]/(1+c)
                       for j in range(3)) for i in range(3))


def _xzy(matrix):
    # Blender limb order XZY = Ry * Rz * Rx, matching anim.JOINT_ORDER.
    return (math.atan2(-matrix[1][2], matrix[1][1]),
            math.atan2(-matrix[2][0], matrix[0][0]),
            math.asin(max(-1.0,min(1.0,matrix[1][0]))))


def _angle_delta(a, b):
    return (a-b+math.pi) % (2*math.pi)-math.pi


def _rim_target(shoulder, reach, preferred):
    dx = WHEEL_CENTER[0]-shoulder[0]
    dy = HAND_PLANE-shoulder[1]
    dz = WHEEL_CENTER[2]-shoulder[2]
    a, b = 2*WHEEL_RADIUS*dx, 2*WHEEL_RADIUS*dz
    c = reach*reach-WHEEL_RADIUS**2-dx*dx-dy*dy-dz*dz
    den = math.hypot(a,b)
    ratio = c/den
    if abs(ratio) > 1.000001:
        raise ValueError('Wheel rim outside rigid R6 hand reach: %.6f' % ratio)
    phase = math.atan2(b,a)
    spread = math.acos(max(-1,min(1,ratio)))
    choices = (phase+spread, phase-spread)
    angle = min(choices, key=lambda q:abs(_angle_delta(q, preferred)))
    return (WHEEL_CENTER[0]+WHEEL_RADIUS*math.cos(angle), HAND_PLANE,
            WHEEL_CENTER[2]+WHEEL_RADIUS*math.sin(angle)), angle


def _camera(start, end, u):
    u = max(0.0,min(1.0,u))
    u = u*u*(3-2*u)
    p = {k:start[k]+(end[k]-start[k])*u for k in start}
    az, el = math.radians(p['az']), math.radians(p['el'])
    target = (p['tx'],p['ty'],p['tz'])
    pos = (target[0]-p['dist']*math.sin(az)*math.cos(el),
           target[1]+p['dist']*math.cos(az)*math.cos(el),
           target[2]+p['dist']*math.sin(el))
    return dict(pos=list(pos),target=list(target),roll=0.0,fov=p['fov'],sx=0,sy=0)


def fit_climax_bake(data):
    """Apply once after S.bake; preserve all cameras from frame103 onward.

    Hands keep the original effort's torso/head/leg poses. The two wrist
    endpoint targets stay on the front surface of the actual rim. A shortest
    rotation keeps the original hand twist as far as the contact permits.
    """
    import anim
    if data.get('r01', {}).get('proof') != 'climax':
        raise ValueError('wheel_view_v7 applies only to the climax proof bake')
    if data['r01'].get('wheel_view_v7_applied'):
        return data
    fps = data['fps']
    yaw = math.radians(HERO_YAW)
    rotation = anim.euler_matrix((0,0,yaw))
    previous = {}
    for index, frame in enumerate(data['frames']):
        actor = frame['actors'].get('hero')
        if actor:
            actor['loc'] = list(actor['loc'])
            actor['loc'][0], actor['loc'][1] = HERO_XY
            actor['yaw'] = yaw
            t = index/fps
            # Source retains the grip to the end of the reverse wheel shot.
            # Release across the gate cut, with enough time to avoid a one-frame
            # arm snap as the original effort pose returns to rest.
            grip = 1-max(0,min(1,(t-3.36)/.30))
            grip = grip*grip*(3-2*grip)
            if grip > 0:
                torso = anim.euler_matrix(actor['joints']['Torso'])
                world = _mm(rotation,torso)
                inverse = _transpose(world)
                origin = (HERO_XY[0],HERO_XY[1],actor['loc'][2]+anim.TORSO_H)
                for name in ('Left Arm','Right Arm'):
                    pivot, _, centre = anim.PARTS[name]
                    shoulder = tuple(origin[i]+_mv(world,pivot)[i] for i in range(3))
                    endpoint = (centre[0],centre[1],centre[2]-1)
                    old = actor['joints'][name]
                    matrix = anim.joint_matrix(name,old)
                    before = _mv(world,_mv(matrix,endpoint))
                    # Front/near hand braces the lower-right quadrant while
                    # the far hand holds above it, matching the source effort.
                    preferred = previous.get(name,math.radians(-20 if name == 'Left Arm' else 20))
                    target, angle = _rim_target(shoulder,math.sqrt(_dot(endpoint,endpoint)),preferred)
                    previous[name] = angle
                    desired = _mv(inverse,tuple(target[i]-shoulder[i] for i in range(3)))
                    fit = _xzy(_mm(_align(_mv(matrix,endpoint),desired),matrix))
                    actor['joints'][name] = [round(old[i]+grip*_angle_delta(fit[i],old[i]),5)
                                            for i in range(3)]
        if index < 64:
            frame['cam'] = _camera(VIEW1_START,VIEW1_END,min(1,index/30))
        elif index < 102:
            frame['cam'] = _camera(VIEW2_START,VIEW2_END,(index-64)/37)
    data['r01']['wheel_view_v7_applied'] = True
    data['r01']['wheel_hero_placement'] = {'xy':list(HERO_XY),'yaw_deg':HERO_YAW,
                                         'continuous_across_cut':True,'backpack_retained':True}
    return data


def add_backplate(R, rust):
    """Add the architectural back disk after the existing wheel assembly.

    Call before the shared rust-UV assignment. The original rim, spokes, hub,
    bearing and pedestal remain; the original axle instance is lengthened.
    """
    import bpy
    existing = R.STATE.get('wheel_backplate_v7')
    if existing:
        return existing
    axle = bpy.data.objects.get('valve_axle')
    if axle is None:
        raise RuntimeError('wheel_view_v7 requires the original valve_axle')
    axle.location.y = (WHEEL_CENTER[1]+BACKPLATE_CENTER[1])/2
    axle.scale.z = (BACKPLATE_CENTER[1]-WHEEL_CENTER[1]+.36)/1.3
    plate = R.cyl('valve_rusted_backplate_v7',BACKPLATE_CENTER,
                  BACKPLATE_RADIUS,BACKPLATE_DEPTH,rust,rot=(90,0,0),vertices=64)
    plate['v7_wheel_plane_gap'] = BACKPLATE_CENTER[1]-BACKPLATE_DEPTH/2-WHEEL_CENTER[1]-.23
    R.STATE['wheel_backplate_v7'] = plate
    return plate
