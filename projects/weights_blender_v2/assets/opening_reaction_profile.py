"""Source-authored reaction head poses for C00 F262/F272/F282.

Two editable vector-mesh poses preserve the source's downward gaze, compressed
eyes and broad exposed hair top. No bitmap or source-frame image is used.
"""
from __future__ import annotations
import math
from mathutils import Vector
from . import rig_helpers as H


def _resample(points, cyclic, count):
    from .opening_giant_profile import _sample
    points=[Vector(p) for p in _sample(points,cyclic,8)]
    if cyclic:points.append(points[0])
    lengths=[0.]
    for a,b in zip(points,points[1:]):lengths.append(lengths[-1]+(b-a).length)
    result=[];segment=0
    for i in range(count):
        d=lengths[-1]*i/(count if cyclic else count-1)
        while segment<len(lengths)-2 and lengths[segment+1]<d:segment+=1
        u=(d-lengths[segment])/max(1e-9,lengths[segment+1]-lengths[segment])
        result.append(tuple(points[segment].lerp(points[segment+1],u)))
    return result


def build_head(camera):
    from .opening_graphics import Drawing
    d=Drawing('C00.ReactionHead',camera,3.6,(940,310))
    d.nod_keys=[];d.end_mouth_keys=[]
    colors={'skin':'#bb8c77','shade':'#9d6f65','light':'#e2b38a','soft':'#b78372',
            'hair':'#91362b','darkhair':'#582127','beard':'#60212a','rim':'#ddb58c',
            'mouth':'#21151f','teeth':'#e8e1ce','iris':'#5a7e87','pupil':'#222431'}
    p={k:H.material('C00 reaction source '+k,c) for k,c in colors.items()}

    def mesh(name,base,down,faces,mat,closed=None):
        ob=d.mesh(name,base,faces,mat)
        ob.shape_key_add(name='Basis')
        key=ob.shape_key_add(name='Source downward gaze')
        layer=ob.data.vertices[0].co.z
        for v,(x,y) in zip(key.data,down):v.co=((x-940)*d.unit,(310-y)*d.unit,layer)
        d.keys.append(key);d.nod_keys.append(key)
        if closed:
            last=ob.shape_key_add(name='Source late mouth closure');last.relative_key=key
            for v,(x,y) in zip(last.data,closed):v.co=((x-940)*d.unit,(310-y)*d.unit,layer)
            d.keys.append(last);d.end_mouth_keys.append(last)
        return ob

    def stroke(name,base,down,mat=None,width=2.,cyclic=False,closed=None):
        def ribbon(points):
            pts=_resample(points,cyclic,96);verts=[];n=len(pts)
            for i,point in enumerate(pts):
                before=Vector(pts[(i-1)%n] if cyclic else pts[max(0,i-1)])
                after=Vector(pts[(i+1)%n] if cyclic else pts[min(n-1,i+1)])
                tangent=(after-before).normalized();normal=Vector((-tangent.y,tangent.x))*width
                verts += [tuple(Vector(point)-normal),tuple(Vector(point)+normal)]
            return verts
        n=96;faces=[(i*2,i*2+1,((i+1)%n)*2+1,((i+1)%n)*2) for i in range(n if cyclic else n-1)]
        return mesh(name,ribbon(base),ribbon(down),faces,mat or d.ink,ribbon(closed) if closed else None)

    def poly(name,base,down,mat,outline=2.3,closed=None):
        count=192;base2=_resample(base,True,count);down2=_resample(down,True,count)
        ob=mesh(name,base2,down2,[tuple(range(count))],mat,_resample(closed,True,count) if closed else None)
        if outline:stroke(name+' contour',base,down,d.ink,outline,True,closed)
        return ob

    def ellipse(name,base,down,mat):
        def pts(v):
            cx,cy,rx,ry=v
            return [(cx+rx*math.cos(i*math.tau/64),cy+ry*math.sin(i*math.tau/64)) for i in range(64)]
        return poly(name,pts(base),pts(down),mat,0)

    face=[(818,241),(814,320),(822,404),(832,449),(854,478),(894,501),(946,509),(994,503),(1035,480),(1061,444),(1073,375),(1080,288),(1070,230),(1041,205),(879,205)]
    face_down=[(832,305),(825,360),(829,436),(841,484),(869,515),(911,540),(955,546),(999,536),(1034,515),(1054,483),(1064,420),(1071,355),(1059,317),(1036,302),(870,303)]
    poly('face silhouette',face,face_down,p['skin'],3.)
    poly('broad left face shade',[(819,259),(935,228),(940,262),(952,273),(957,334),(952,382),(933,392),(903,390),(874,412),(835,418),(823,380)],
         [(832,332),(936,344),(947,362),(958,367),(964,427),(959,478),(941,486),(917,475),(893,478),(863,484),(835,465)],p['shade'],0)
    poly('right face light plane',[(987,244),(1044,222),(1061,269),(1062,356),(1050,416),(1034,416),(1017,389),(987,378)],
         [(996,352),(1043,337),(1057,361),(1055,424),(1043,478),(1029,482),(1012,464),(992,454)],p['light'],0)
    beard=[(827,396),(853,418),(880,413),(904,394),(936,389),(960,394),(986,390),(1015,393),(1037,415),(1055,417),(1053,452),(1038,480),(999,502),(948,510),(891,499),(853,477),(835,452)]
    beard_down=[(835,449),(859,478),(882,485),(909,473),(935,473),(959,487),(984,474),(1012,477),(1034,486),(1052,471),(1047,502),(1032,521),(996,539),(953,545),(911,539),(873,521),(849,494)]
    poly('red jaw beard',beard,beard_down,p['beard'],2.8)
    poly('beard bottom plane',[(837,439),(859,471),(902,489),(954,496),(1009,486),(1047,454),(1039,482),(1000,504),(949,511),(891,501),(854,482)],
         [(844,476),(874,513),(912,532),(955,536),(996,529),(1036,508),(1032,522),(996,539),(954,545),(909,539),(875,522)],p['darkhair'],0)

    hair=[(814,261),(808,229),(810,170),(816,117),(827,105),(838,109),(851,101),(866,110),(882,106),(901,108),(924,108),(943,100),(962,108),(987,109),(1007,104),(1022,113),(1049,111),(1068,120),(1076,167),(1076,220),(1070,268),(1055,232),(1042,213),(1023,218),(993,224),(960,224),(925,224),(891,221),(872,212),(854,217),(838,246),(831,263)]
    hair_down=[(823,319),(819,284),(820,225),(829,167),(840,145),(855,138),(869,144),(884,136),(901,145),(918,139),(936,145),(953,136),(972,146),(998,147),(1016,140),(1030,152),(1052,163),(1067,176),(1075,226),(1076,289),(1068,348),(1054,338),(1039,344),(1021,350),(994,355),(960,356),(929,355),(901,355),(875,343),(858,340),(843,348),(831,329)]
    poly('large exposed hair top',hair,hair_down,p['hair'],3.0)
    poly('dark lower hair band',[(817,140),(862,149),(912,153),(965,156),(1021,162),(1038,173),(1044,198),(1040,212),(1023,218),(993,224),(958,224),(925,224),(893,220),(872,212),(854,218),(837,247),(827,265),(817,233)],
         [(822,214),(840,246),(864,275),(898,287),(946,291),(991,291),(1034,293),(1060,299),(1068,330),(1066,347),(1055,339),(1039,344),(1023,351),(991,355),(955,356),(925,355),(900,355),(876,343),(855,342),(840,350),(830,327),(822,287)],p['darkhair'],0)
    stroke('hair uneven cream rim',[(822,116),(840,115),(852,110),(868,116),(882,113),(904,115),(927,115),(945,108),(963,116),(988,117),(1010,112),(1026,120),(1052,120),(1065,132)],
           [(838,151),(855,146),(870,151),(885,144),(902,152),(919,147),(936,153),(955,145),(972,154),(999,155),(1016,149),(1030,160),(1051,171),(1060,184)],p['rim'],2.4)
    for i,x in enumerate(range(838,1042,24)):
        stroke('short hair grain'+str(i),[(x,144),(x+2,160)],[(x,285+(i%3)*4),(x+2,300+(i%3)*4)],p['darkhair'],1.1)
    poly('left ear',[(814,257),(802,261),(796,278),(801,315),(812,335),(828,338),(839,323),(838,297),(828,269)],
         [(824,305),(813,309),(809,325),(812,351),(821,370),(837,374),(851,363),(852,344),(843,320)],p['skin'],2.4)
    stroke('ear crease',[(807,272),(816,282),(816,302),(808,290),(813,318)],[(816,318),(827,329),(830,349),(820,335),(825,358)],p['shade'],1.5)
    stroke('forehead horizontal line',[(883,243),(930,239),(986,244)],[(878,365),(931,369),(992,368)],p['soft'],1.1)
    stroke('forehead crease',[(926,253),(965,253),(994,258)],[(886,377),(938,380),(991,377)],p['soft'],1.1)

    for i,side in enumerate((-1,1)):
        x=944+side*56
        base_brow=[(x-32,283),(x-18,275),(x+3,275),(x+29,285),(x+30,293),(x+10,290),(x-12,286),(x-29,288)]
        down_brow=[(876,387),(892,388),(912,394),(934,405),(938,413),(916,407),(896,400),(881,397)] if side<0 else [(978,405),(992,396),(1015,390),(1036,386),(1037,395),(1016,401),(995,410),(981,414)]
        poly('downward brow '+str(i),base_brow,down_brow,p['hair'],1.2)
        eye=[(x-28,305),(x-15,294),(x+4,292),(x+25,300),(x+30,311),(x+13,319),(x-10,319),(x-25,312)]
        eye_down=[(880,398),(892,402),(911,408),(930,412),(925,417),(910,416),(895,412),(885,407)] if side<0 else [(985,411),(995,404),(1013,398),(1032,396),(1025,406),(1013,413),(998,417),(989,417)]
        poly('compressed eye white '+str(i),eye,eye_down,p['teeth'],0)
        xc=903 if side<0 else 1009
        ellipse('teal iris '+str(i),(x+2,306,10.5,12),(xc,407,9,7.5),p['iris'])
        ellipse('dark pupil '+str(i),(x+2,306,6,8),(xc,407,5,5.7),p['pupil'])
        ellipse('eye catchlight '+str(i),(x-1,302,2.8,3),(xc-2,404,2.3,2.1),p['teeth'])
        stroke('sloping upper lid '+str(i),[(x-28,305),(x-15,294),(x+4,292),(x+25,300),(x+30,311)],eye_down[:4],d.ink,2.7)
        stroke('under eye tired crease '+str(i),[(x-29,331),(x-14,337),(x-2,335)],[(875,426),(889,439),(912,441)] if side<0 else [(1002,439),(1017,437),(1034,425)],p['shade'],1.4)

    poly('long face nose light',[(940,262),(957,261),(965,278),(969,330),(979,369),(977,386),(961,392),(945,388),(938,378),(947,369),(949,335)],
         [(946,367),(962,365),(970,378),(972,429),(982,465),(978,481),(964,489),(951,486),(943,477),(954,469),(955,428)],p['light'],0)
    stroke('nose long shade edge',[(928,366),(919,378),(915,389)],[(927,461),(917,470),(911,478)],p['shade'],1.6)
    stroke('nose right crease',[(982,367),(990,380),(994,390)],[(987,459),(995,469),(1004,476)],p['shade'],1.5)

    mouth=[(889,438),(915,432),(945,432),(977,430),(1008,422),(1018,425),(1010,444),(986,457),(954,464),(923,459),(903,449)]
    mouth_down=[(883,497),(907,502),(936,505),(963,505),(993,500),(1016,491),(1017,504),(1001,519),(974,528),(945,530),(916,524),(897,514)]
    mouth_closed=[(899,514),(920,512),(944,513),(969,514),(993,511),(1010,512),(1000,524),(979,529),(951,531),(928,528),(910,523)]
    poly('reaction mouth cavity',mouth,mouth_down,p['mouth'],2.2,mouth_closed)
    teeth=[(898,438),(924,437),(950,437),(978,435),(1009,429),(1005,439),(982,450),(953,453),(926,449),(906,444)]
    teeth_down=[(892,500),(916,506),(940,510),(966,510),(993,505),(1011,498),(1004,510),(982,518),(955,521),(931,518),(910,513),(898,506)]
    teeth_closed=[(908,515),(929,516),(952,517),(976,516),(1001,515),(993,521),(977,525),(953,526),(932,524),(916,520)]
    poly('reaction teeth',teeth,teeth_down,p['teeth'],0,teeth_closed)
    for i in range(8):
        x=910+i*12
        stroke('tooth seam '+str(i),[(x,438-(x-948)*.04),(x,451-abs(x-950)*.11)],[(x,507+abs(x-952)*-.11),(x,519-abs(x-950)*.10)],p['shade'],.75,False,[(x,516),(x,524-abs(x-950)*.08)])
    stroke('lower lip edge',[(904,453),(930,463),(954,467),(982,461),(1001,450)],[(901,515),(923,527),(949,533),(977,529),(1001,518)],p['soft'],1.2,False,[(910,524),(931,529),(954,532),(980,529),(996,524)])
    return d


def evaluate_head(d,nod,end_mouth):
    for key in d.nod_keys:key.value=nod
    for key in d.end_mouth_keys:key.value=end_mouth
