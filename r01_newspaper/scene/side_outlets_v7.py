"""Two real side sluices and connected branches seen in the source wides."""
import math


def build_wall(R,rock,rust,steel,rock_chunk):
    gates=[]
    for side in (-1,1):
        # The aperture at X=+/-14 is open through all seven studs of dam.
        for center,width in ((8.45,7.9),(19.05,6.9)):
            R.box('dam_side_pier_v7',(side*center,3,9),(width,7,18),rock,bevel=.12)
        R.box('side_outlet_header_v7',(side*14,3,13.9),(3.2,7,8.2),rock,bevel=.08)
        R.box('side_outlet_sill_v7',(side*14,3,2.2),(3.2,7,4.4),rock,bevel=.08)
        R.box('side_outlet_tunnel_floor_v7',(side*14,4,4.45),(3.15,12,.2),rock,bevel=.03)
        R.box('side_outlet_rear_v7',(side*14,9.05,7.1),(3.12,.08,5.35),R.material('tunnel_dark','#111d20'),bevel=0)
        for x in (11.4,16.6):
            rock_chunk(R,'side_outlet_rock_jamb_v7',(side*x,-.50,7.1),(.94,.8,2.7),rock,201+int(x)+side)
        rock_chunk(R,'side_outlet_rock_header_v7',(side*14,-.50,11.5),(1.62,.8,1.7),rock,242+side)
        gate=R.box('side_sluice_gate_v7',(side*14,-1.18,7.1),(3.08,.32,5.4),rust,bevel=.06)
        gates.append(gate)
        for x in (side*14-1.68,side*14+1.68):
            R.box('side_sluice_guide_v7',(x,-1.10,9.1),(.11,.25,9.5),steel,bevel=.025)
    R.STATE['side_sluice_gates_v7']=gates


def _point(side,u,v,t=0):
    x=side*14*(1-u)**1.4+v*(1.40+u*2.0)
    y=-1.0-20*u
    z=.42+5.05*(1-u)**1.35+.055*math.sin(u*37+v*5+t*3)
    return x,y,z


def build_flow(R,material,rock):
    branches=[];inlets=[];n,m=25,7
    for side in (-1,1):
        pts=[];faces=[]
        for layer in range(2):
            for j in range(n):
                for k in range(m):
                    x,y,z=_point(side,j/(n-1),2*k/(m-1)-1)
                    pts.append((x,y,max(.08,z-.36) if layer else z))
        for j in range(n-1):
            for k in range(m-1):
                a=j*m+k;b=n*m+a
                faces.extend([(a,a+1,a+m+1,a+m),(b+m,b+m+1,b+1,b)])
            for k in (0,m-1):
                a=j*m+k;b=n*m+a;faces.append((a,b,b+m,a+m))
        for j in (0,n-1):
            for k in range(m-1):
                a=j*m+k;b=n*m+a;faces.append((a,a+1,b+1,b))
        water=R.mesh('side_outlet_connected_water_v7',pts,faces,material)
        for face in water.data.polygons:face.use_smooth=True
        branches.append((water,side,n,m))
        inlets.append(R.box('side_outlet_inlet_water_v7',(side*14,4.2,4.98),
                            (2.8,10.4,.98),material,bevel=0))
        # The sloping rock beneath the branch is real geometry, kept below it.
        bed=[];bedfaces=[]
        for j in range(n):
            for k in range(m):
                x,y,z=_point(side,j/(n-1),(2*k/(m-1)-1)*1.15)
                bed.append((x,y,z-.50+.10*math.sin(j*1.7+k*2.1)))
        for j in range(n-1):
            for k in range(m-1):
                a=j*m+k;bedfaces.extend([(a,a+1,a+m+1),(a,a+m+1,a+m)])
        bedob=R.mesh('side_outlet_channel_bed_v7',bed,bedfaces,rock)
        from dam_surface_v7 import surface_uv
        surface_uv(bedob,8)
    R.STATE['side_outlet_flow_v7']=branches
    R.STATE['side_outlet_inlets_v7']=inlets


def update(R,t,gate_open,flow_u,flood_u):
    for gate in R.STATE.get('side_sluice_gates_v7',[]):
        gate.location.z=7.1+5.6*gate_open
    reach=max(.001,min(1,flow_u/.41))
    for ob in R.STATE.get('side_outlet_inlets_v7',[]):
        ob.hide_render=gate_open<.015 or flow_u<.005
    for ob,side,n,m in R.STATE.get('side_outlet_flow_v7',[]):
        ob.hide_render=gate_open<.015 or flow_u<.005
        for layer in range(2):
            for j in range(n):
                u=j/(n-1)*reach
                for k in range(m):
                    x,y,z=_point(side,u,2*k/(m-1)-1,t)
                    ob.data.vertices[layer*n*m+j*m+k].co=(x,y,max(.08,z-.36) if layer else z)
        ob.data.update()
