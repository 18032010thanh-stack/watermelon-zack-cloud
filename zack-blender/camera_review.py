"""Choose interior camera with front-face visibility and multi-point occlusion gate."""
import math,bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

def choose(H,view,points,subjects,lens,fstop,f,front=None):
    sc=H['sc'];cam=H['cam'];dep=bpy.context.evaluated_depsgraph_get()
    aim=sum(points,Vector())/len(points)
    def visible(pos,p):
        d=p-pos; length=d.length
        if length<.05:return False
        hit,loc,_,_,o,_=sc.ray_cast(dep,pos,d.normalized(),distance=length-.035)
        if not hit:return True
        names=[]
        while o:names.append(o.name);o=o.parent
        return any(n.startswith(subjects) for n in names) and (p-loc).length<.18
    candidates=[]
    for z in (.12,.32,.60,-.12,.95):
        for deg in range(0,360,30):
            rad=math.radians(deg);v=Vector((math.sin(rad),-math.cos(rad),z)).normalized()
            if front is not None and v.dot(front)<.55:continue
            for dist in (.55,.85,1.2,1.65,2.2,2.8,3.4):
                pos=aim+v*dist
                if not (-2.12<pos.x<2.12 and -2.42<pos.y<1.62 and .15<pos.z<2.5):continue
                cam.location=pos;cam.rotation_euler=(aim-pos).to_track_quat('-Z','Y').to_euler()
                for ln in (lens,35,24,18):
                    cam.data.lens=ln;bpy.context.view_layer.update()
                    coords=[world_to_camera_view(sc,cam,p) for p in points]
                    if not all(q.z>.15 and .07<q.x<.93 and .07<q.y<.93 for q in coords):continue
                    good=sum(visible(pos,p) for p in points)
                    score=good/len(points)
                    coverage=max(q.y for q in coords)-min(q.y for q in coords)
                    candidates.append((score,coverage,-abs(ln-lens),pos.copy(),ln))
                    break
    if not candidates:
        # Safe interior diagnostic; never claim the view passed.
        pos=Vector((.5,-2.25,1.35))
        H['set_cam'](pos,aim,18,aim,f,8);return False
    score,_,_,pos,ln=max(candidates,key=lambda q:q[:3])
    H['set_cam'](pos,aim,ln,aim,f,max(fstop,5.6))
    return score>=.85
