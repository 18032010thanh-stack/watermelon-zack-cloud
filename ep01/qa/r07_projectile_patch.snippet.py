    obstacles=[]
    for idx,hit,kind in [(0,285,'wood'),(1,310,'stone'),(2,338,'metal')]:
        hs=_stage_at(stage,hit);pose=_actor_core(hit,hs)['discipline']['pose']
        point=pose['near_hand'] if idx==0 else add(pose['head'],(-118,-130)) if idx==1 else pose['near_toe']
        origin=_world(add(point,(27 if idx==0 else 18 if idx==2 else 0,0)),hs)
        age=f-hit
        if idx==1:
            # One continuous falling arc passes the standing-head corridor,
            # left of Motivation, while Discipline ducks forward underneath.
            center=add(origin,(-20*age,28*age+.06*age*age))
        elif age<0:
            dt=age
            center=add(origin,(-7.5*dt,-2.8*dt-.04*dt*dt))
        else:
            # The parried crate clears both heads on its upward deflection.
            velocities=[(-8,-30),(-9,3),(9,-9)]
            vx,vy=velocities[idx]
            center=add(origin,(vx*age,vy*age+.32*age*age))
        obstacles.append({'id':'obstacle_'+str(idx+1),'kind':kind,'center':_screen(center,stage),
                          'visible':hit-22<=f<hit+63,'rotation':age*(.06+.03*idx),
                          'opacity':smooth((f-(hit-22))/4),'impact_frame':hit,'age':age,'impact_origin':_screen(_world(point,hs),stage)})
    props['obstacles']=obstacles
