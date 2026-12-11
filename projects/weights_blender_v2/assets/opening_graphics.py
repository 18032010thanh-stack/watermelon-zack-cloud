"""Manually authored Blender vector geometry for the opening's fixed angles.

Every colored region is an editable mesh with small physical depth. Ink is an
editable mesh ribbon. Coordinates were measured from the supplied MP4; no
bitmap, video texture, AI asset, or source frame is loaded by this module.
"""
from __future__ import annotations
import math,random
import bpy
from mathutils import Vector
from . import rig_helpers as H
from .opening_giant_profile import _sample

FOCAL=2304.0


class Drawing:
    def __init__(self,name,camera,depth=4.0,anchor=(960,540),scale=1.,warp=None):
        self.root=H.empty(name,camera);self.root.location=((anchor[0]-960)*depth/FOCAL,(540-anchor[1])*depth/FOCAL,-depth)
        self.name=name;self.depth=depth;self.anchor=anchor;self.unit=depth/FOCAL*scale
        self.keys=[];self.objects=[];self.layer=0.;self.warp=warp;self.mode='always';self.groups={'always':[]}
        self.ink=H.material('Opening contour ink','#231d2d')

    def mesh(self,name,pts,faces,mat):
        layer=self.layer;self.layer+=.00035
        vertices=[((x-self.anchor[0])*self.unit,(self.anchor[1]-y)*self.unit,layer) for x,y in pts]
        obj=H.mesh_object(self.name+'.'+name,vertices,faces,mat,self.root)
        solid=obj.modifiers.new('Real vector geometry depth','SOLIDIFY');solid.thickness=.0006;solid.offset=-1
        if self.warp:
            obj.shape_key_add(name='Basis');key=obj.shape_key_add(name='Source lowered pose')
            for v,(x,y) in zip(key.data,pts):
                x,y=self.warp(x,y,name);v.co=((x-self.anchor[0])*self.unit,(self.anchor[1]-y)*self.unit,layer)
            self.keys.append(key)
        self.objects.append(obj);self.groups.setdefault(self.mode,[]).append(obj);return obj

    def stroke(self,name,pts,mat=None,width=2.,cyclic=False,smooth=True):
        mat=mat or self.ink;points=_sample(pts,cyclic,6) if smooth else pts;n=len(points);vertices=[]
        for j,p in enumerate(points):
            a=Vector(points[(j-1)%n] if cyclic else points[max(0,j-1)]);b=Vector(points[(j+1)%n] if cyclic else points[min(n-1,j+1)])
            d=b-a
            if d.length<1e-9:d=Vector((1,0))
            d.normalize();normal=Vector((-d.y,d.x))*width
            vertices.extend([tuple(Vector(p)-normal),tuple(Vector(p)+normal)])
        faces=[(i*2,i*2+1,((i+1)%n)*2+1,((i+1)%n)*2) for i in range(n if cyclic else n-1)]
        return self.mesh(name,vertices,faces,mat)

    def poly(self,name,points,mat,outline=2.5,smooth=True):
        points2=_sample(points,True,6) if smooth else points
        ob=self.mesh(name,points2,[tuple(range(len(points2)))],mat)
        if outline:self.stroke(name+' outline',points,self.ink,outline,True,smooth)
        return ob

    def ellipse(self,name,cx,cy,rx,ry,mat,outline=0.,angle=0):
        c,s=math.cos(angle),math.sin(angle)
        pts=[(cx+c*rx*math.cos(i*math.tau/64)-s*ry*math.sin(i*math.tau/64),cy+s*rx*math.cos(i*math.tau/64)+c*ry*math.sin(i*math.tau/64)) for i in range(64)]
        return self.poly(name,pts,mat,outline,False)


def _palette():
    return {k:H.material('C00 drawn '+k,c) for k,c in {
      'skin':'#dfa982','shade':'#9e7068','soft':'#bf8c79','light':'#f3d3a1','hair':'#913c2b','hairdark':'#5c2029',
      'beard':'#65232b','blue':'#23458b','blueshade':'#172c64','bluelight':'#315ba6',
      'glove':'#ecd2b4','gloveshade':'#ac99ae','gold':'#dab442','goldshade':'#8e7026',
      'white':'#f0e6c8','pupil':'#1c2031','iris':'#59828d','steel':'#a7a8bb','steelshade':'#686d8e',
      'dust':'#faf2db'}.items()}


def _head_warp(x,y,name):
    # F262 looks down. Its hair occupies the upper face and the features move
    # lower; this is a distinct authored shape rather than a camera tilt.
    if y<220:dy=27
    elif y<320:dy=27+(y-220)*.63
    elif y<470:dy=90-(y-320)*.27
    else:dy=49-(y-470)*.16
    return x+9,y+dy


def build_front_head(camera,name='C00.FrontHead',target=(940,310),scale=1.,depth=3.7):
    p=_palette();d=Drawing(name,camera,depth,(940,310),scale,_head_warp)
    d.root.location=((target[0]-960)*depth/FOCAL,(540-target[1])*depth/FOCAL,-depth)
    q=d.poly;s=d.stroke
    q('face silhouette',[(820,240),(812,295),(819,375),(826,424),(844,469),(888,497),(945,508),(1000,500),(1044,476),(1062,429),(1069,358),(1071,277),(1058,214),(1020,181),(871,186)],p['skin'],3.0)
    q('left face shade',[(823,238),(935,231),(934,260),(949,280),(956,343),(954,375),(933,390),(902,389),(873,413),(839,419),(824,389)],p['shade'],0)
    q('right cheek light',[(982,262),(1044,241),(1063,282),(1064,355),(1051,412),(1029,408),(1010,383),(985,366)],p['skin'],0)
    q('red beard',[(826,397),(850,419),(876,415),(901,395),(930,392),(951,396),(975,390),(1005,392),(1033,418),(1054,415),(1053,454),(1037,482),(1000,500),(947,506),(891,498),(850,480),(833,455)],p['beard'],2.7)
    q('beard dark lower plane',[(832,433),(858,468),(907,485),(957,490),(1006,483),(1046,456),(1037,483),(1000,500),(946,506),(890,498),(852,482)],p['hairdark'],0)
    q('front hair',[(814,261),(811,215),(813,162),(821,121),(828,114),(835,117),(842,108),(851,114),(861,108),(874,117),(891,115),(911,116),(928,115),(945,106),(959,114),(980,114),(1003,115),(1018,108),(1028,116),(1048,116),(1065,127),(1070,170),(1069,221),(1062,267),(1047,233),(1037,222),(1014,230),(966,231),(922,232),(891,230),(870,220),(854,224),(840,245),(831,264)],p['hair'],3.2)
    q('broad dark hair plane',[(821,144),(865,152),(910,155),(960,157),(1019,162),(1039,174),(1045,199),(1037,222),(1012,230),(965,231),(920,232),(889,228),(870,220),(854,226),(837,254),(827,265),(819,235)],p['hairdark'],0)
    s('hair uneven cream rim',[(823,121),(837,121),(850,118),(862,123),(877,122),(898,123),(924,123),(944,116),(962,124),(988,124),(1014,120),(1028,125),(1050,127),(1061,136)],p['light'],2.4)
    for x in range(839,1040,23):s('hair grain',[(x,154),(x+3,169)],p['hairdark'],1.0)
    q('left ear',[(813,265),(803,269),(798,284),(803,321),(813,338),(831,340),(839,327),(838,304),(829,279)],p['soft'],2.4)
    s('ear fold',[(809,277),(818,286),(816,303),(809,291),(813,318)],p['shade'],1.6)
    s('forehead crease',[(885,246),(935,244),(988,250)],p['soft'],1.0)
    s('forehead center crease',[(927,255),(966,255),(992,261)],p['soft'],1.)
    for side in (-1,1):
        x=943+side*55
        q('raised brow',[(x-32,284),(x-18,276),(x+2,276),(x+30,286),(x+30,294),(x+10,291),(x-12,287),(x-29,289)],p['hair'],1.5)
        q('almond eye',[(x-29,307),(x-15,296),(x+5,294),(x+26,302),(x+31,314),(x+13,320),(x-10,320),(x-26,313)],p['white'],0)
        d.ellipse('teal iris',x+2,308,11,12,p['iris'])
        d.ellipse('iris black rim',x+2,308,6.5,8.5,p['pupil'])
        d.ellipse('eye specular',x-1,304,2.8,3.0,p['white'])
        s('heavy upper eyelid',[(x-29,307),(x-15,296),(x+5,294),(x+26,303),(x+31,314)],d.ink,2.7)
        s('lower eye line',[(x-25,314),(x-7,322),(x+15,321)],p['shade'],1.1)
        s('outer eye crease',[(x-33,330),(x-17,336),(x-2,336)],p['soft'],1.0)
    q('long lit nose',[(940,266),(957,266),(965,284),(969,332),(979,370),(977,388),(963,393),(945,389),(938,379),(946,371),(949,336)],p['light'],0)
    s('nose left crease',[(927,368),(916,381),(915,390)],p['shade'],1.7)
    s('nose nostrils',[(924,389),(938,391),(952,395),(968,393),(980,386)],p['shade'],1.6)
    s('right smile crease',[(982,372),(987,385),(995,392)],p['shade'],1.4)
    d.mode='smile'
    q('broad smile cavity',[(891,436),(916,432),(946,432),(979,430),(1009,423),(1019,426),(1009,445),(985,458),(953,464),(923,458),(903,448)],p['pupil'],2.2)
    q('arched white smile teeth',[(897,438),(924,437),(950,437),(978,435),(1009,429),(1005,439),(983,450),(953,453),(926,449),(906,444)],p['white'],0)
    for x in range(911,1003,13):s('separate smile tooth',[(x,436-(x-947)*.045),(x,450-abs(x-950)*.12)],p['shade'],.8)
    s('lower pink lip',[(905,452),(930,463),(956,466),(982,461),(1001,450)],p['soft'],1.4)
    d.mode='clenched'
    q('tight teeth expression',[(889,435),(921,426),(951,426),(984,428),(1015,437),(1006,452),(982,460),(950,463),(919,457),(899,447)],p['pupil'],2.1)
    q('clenched teeth',[(896,436),(922,431),(950,431),(981,433),(1008,438),(1002,449),(980,455),(950,458),(923,453),(904,446)],p['white'],0)
    s('clenched tooth middle row',[(899,441),(927,443),(953,444),(979,443),(1005,442)],p['shade'],1.2)
    for x in range(909,1004,13):s('clenched tooth division',[(x,432),(x,453)],p['shade'],.75)
    d.mode='always'
    return d


def build_windup(camera):
    p=_palette();d=Drawing('C00.WindupDrawnBody',camera,4.0);q=d.poly;s=d.stroke
    q('neck and rear shoulder',[(441,638),(413,728),(362,818),(293,1089),(921,1109),(1114,919),(1248,769),(1270,691),(1177,658),(1056,701),(942,770),(854,818),(762,773),(745,719)],p['skin'],3.4)
    q('neck dark side',[(443,652),(434,753),(393,837),(607,945),(734,831),(745,721)],p['shade'],0)
    q('visible cobalt torso',[(335,918),(392,964),(499,1098),(284,1098)],p['blue'],2.7)
    q('far upper arm shade',[(950,739),(987,725),(1037,741),(1069,791),(1140,818),(1085,877),(1010,919),(899,895)],p['shade'],0)
    q('far powdered forearm',[(1038,724),(1139,691),(1241,651),(1300,618),(1363,694),(1244,766),(1145,830),(1100,821),(1065,788)],p['gloveshade'],1.9)
    q('far forearm warm rim',[(1039,724),(1082,710),(1134,711),(1171,691),(1212,685),(1242,659),(1306,628),(1333,647),(1286,682),(1238,698),(1205,731),(1168,731),(1155,759),(1132,755),(1127,790),(1112,812),(1093,789),(1082,747)],p['glove'],0)
    q('far gold wristband',[(1192,655),(1250,638),(1279,682),(1299,718),(1267,751),(1231,766),(1206,736),(1181,687)],p['gold'],2.3)
    q('far gold shaded edge',[(1188,666),(1205,699),(1224,737),(1251,756),(1233,766),(1207,736),(1181,689)],p['goldshade'],0)
    for x in (1202,1215):s('far gold engraved rim',[(x,658),(x+7,699),(x+24,744)],p['goldshade'],1.8)
    q('foreground arm silhouette',[(463,728),(507,731),(586,747),(671,777),(780,812),(890,854),(1000,899),(1127,937),(1226,995),(1281,1072),(1282,1112),(312,1113),(323,957),(353,854),(400,779)],p['skin'],3.2)
    q('foreground lower arm shadow',[(332,879),(360,806),(391,773),(426,800),(451,846),(525,889),(653,930),(805,968),(951,1007),(1091,1045),(1227,1087),(1264,1110),(314,1110),(322,951)],p['shade'],0)
    s('bicep lower definition',[(729,914),(815,960),(920,997),(1058,1024),(1142,1019)],p['shade'],1.9)
    # Anatomical forearm and hand stay connected to the same source-space grip.
    q('near powdered forearm',[(1133,977),(1180,892),(1239,842),(1301,815),(1372,789),(1450,827),(1419,895),(1329,948),(1288,1004),(1253,1088),(1199,1108)],p['glove'],2.2)
    q('near powder shadow',[(1139,978),(1181,922),(1231,925),(1240,890),(1280,878),(1302,835),(1339,837),(1354,811),(1422,823),(1399,873),(1346,919),(1289,962),(1266,1005),(1241,1094),(1194,1106)],p['gloveshade'],0)
    hand=Drawing('C00.WindupGripHands',camera,1.25);q2=hand.poly;s2=hand.stroke
    q2('far gripping glove',[(1282,625),(1303,584),(1320,556),(1342,533),(1375,529),(1406,544),(1431,580),(1467,595),(1489,631),(1480,669),(1455,700),(1411,718),(1369,733),(1322,721),(1290,692)],p['glove'],3.0)
    q2('far glove shadow',[(1287,647),(1313,610),(1356,629),(1382,651),(1421,664),(1457,657),(1472,674),(1453,704),(1408,720),(1367,733),(1323,720),(1290,690)],p['gloveshade'],0)
    for pts in ([(1400,550),(1420,571),(1447,588),(1460,611)],[(1418,600),(1445,614),(1464,636)],[(1419,640),(1442,650),(1464,655)]):s2('far glove finger joint',pts,hand.ink,2.0)
    q2('near gripping glove',[(1371,758),(1400,749),(1428,754),(1466,773),(1490,780),(1527,800),(1556,826),(1574,864),(1581,905),(1569,941),(1554,956),(1535,953),(1526,935),(1518,961),(1499,970),(1482,961),(1475,942),(1462,951),(1442,941),(1442,919),(1417,908),(1383,891),(1366,868),(1353,828),(1351,791)],p['glove'],3.)
    q2('near glove lower shadow',[(1364,813),(1392,834),(1412,865),(1448,884),(1481,887),(1500,908),(1533,924),(1565,907),(1568,943),(1555,956),(1536,952),(1525,934),(1518,961),(1500,970),(1482,959),(1477,939),(1462,951),(1443,941),(1443,920),(1417,907),(1386,891),(1368,869)],p['gloveshade'],0)
    for pts in ([(1482,897),(1478,921),(1477,939)],[(1513,900),(1528,915),(1525,935)],[(1548,883),(1558,900),(1567,922)]):s2('near curled finger detail',pts,hand.ink,1.8)
    head=build_front_head(camera,'C00.WindupHead',(606,492),1.39,3.7)
    return {'body':d,'hands':hand,'head':head,'roots':[d.root,hand.root,head.root]}


def _reaction_warp(x,y,name):
    # Only the forearms/held rods rise in the downward glance. The old
    # left/right split deformed the tank's centre into an impossible notch.
    if any(word in name for word in ('singlet','tank','neck and chest','collarbone','center chest')):return x,y
    if 'left broken' in name or 'left rod' in name:
        u=min(1,max(0,(y-360)/745));return x+84*(1-u)+4*u,y-60*(1-u)
    if 'neck shoulders arms silhouette' in name:
        weight=min(1,max(0,(760-x)/100)) if x<950 else min(1,max(0,(x-1190)/100))
    else:weight=1.
    if x<950 and y>660:
        k=min(1,max(0,(y-660)/170))*weight;return x+24*k,y-126*k
    if x>=950 and y>660:
        k=min(1,max(0,(y-660)/140))*weight;return x+4*k,y-70*k
    return x,y


def build_reaction(camera):
    p=_palette();d=Drawing('C00.ReactionBody',camera,4.,warp=_reaction_warp);q=d.poly;s=d.stroke
    q('neck shoulders arms silhouette',[(820,423),(774,500),(708,552),(651,536),(602,547),(559,581),(515,650),(469,756),(421,857),(391,949),(397,1013),(436,1055),(505,1077),(561,1060),(622,1038),(679,998),(715,1094),(1191,1092),(1231,984),(1294,1003),(1360,1028),(1437,1010),(1486,979),(1517,940),(1520,892),(1500,850),(1443,756),(1392,668),(1341,592),(1297,557),(1240,537),(1195,540),(1142,521),(1090,474),(1060,418)],p['skin'],3.1)
    q('neck and chest shadow',[(821,440),(872,520),(917,558),(963,571),(911,598),(868,624),(844,654),(868,693),(921,715),(966,735),(1012,772),(1015,823),(947,853),(867,826),(809,738),(778,635),(777,514)],p['shade'],0)
    q('left upper arm shade',[(583,569),(553,617),(540,674),(516,734),(495,788),(463,848),(423,915),(417,971),(443,1020),(498,1041),(549,1038),(615,1007),(657,961),(669,882),(654,836),(623,853),(587,888),(568,893),(590,815),(622,750),(650,699),(666,643),(632,585)],p['shade'],0)
    q('right upper arm shade',[(1247,558),(1269,609),(1264,663),(1290,722),(1328,763),(1388,826),(1437,892),(1438,953),(1404,993),(1345,1000),(1288,976),(1243,949),(1196,873),(1197,788),(1218,729),(1237,661)],p['shade'],0)
    q('deep U blue singlet',[(768,493),(797,470),(808,607),(827,704),(858,781),(904,827),(944,838),(986,830),(1025,795),(1055,731),(1078,644),(1094,494),(1139,531),(1152,672),(1146,798),(1208,1017),(1191,1110),(711,1110),(697,1018),(706,845),(716,738),(735,650)],p['blue'],3.)
    q('singlet left broad shade',[(773,522),(793,588),(812,701),(848,784),(903,835),(946,843),(985,831),(1045,772),(1063,852),(1036,928),(1015,1021),(1068,1105),(712,1105),(716,978),(737,862),(724,738)],p['blueshade'],0)
    q('singlet right light fold',[(1110,695),(1136,755),(1134,832),(1185,1018),(1188,1108),(1069,1107),(1019,1035),(1029,978),(1079,912)],p['bluelight'],0)
    s('left shoulder muscle',[(554,632),(575,680),(609,709),(658,716)],p['shade'],1.8)
    s('right shoulder muscle',[(1325,613),(1314,659),(1287,687),(1246,698)],p['shade'],1.8)
    s('collarbone left',[(793,592),(852,605),(910,615)],p['shade'],1.4)
    s('collarbone right',[(986,612),(1039,601),(1091,592)],p['shade'],1.4)
    s('center chest division',[(950,660),(952,710),(953,759)],p['shade'],1.4)
    s('tank lower fold',[(847,944),(927,950),(1003,942),(1054,929)],p['blueshade'],1.6)
    # Each rod has a small-depth mesh profile, outlined and lit in the source
    # style. Its split end and grip share the same deformation as the fingers.
    for side in ('left','right'):
        points=[(677,360),(741,598),(784,815),(825,1105)] if side=='left' else [(1207,176),(1178,449),(1164,735),(1135,1106)]
        d.stroke(side+' broken rod outline',points,d.ink,32,False)
        d.stroke(side+' broken steel',points,p['steelshade'],26,False)
        offset=-10 if side=='left' else 9
        d.stroke(side+' rod pale face',[(x+offset,y-3) for x,y in points],p['steel'],16,False)
        d.stroke(side+' rod edge shine',[(x+offset+13,y-6) for x,y in points],p['white'],3,False)
    # Powdered forearms, gold cuffs, and the four wrapping fingers.
    for side in (-1,1):
        left=side<0
        fore=[(426,899),(467,873),(521,863),(564,878),(622,897),(684,874),(727,907),(733,978),(665,1016),(603,1043),(546,1069),(492,1071),(440,1052),(403,1017),(392,971)] if left else [(1266,781),(1315,795),(1360,809),(1411,832),(1461,874),(1499,920),(1489,961),(1448,999),(1401,1014),(1356,1006),(1316,985),(1276,950),(1234,901)]
        q(('left' if left else 'right')+' powdered forearm',fore,p['glove'],2.2)
        shade=[(405,941),(436,897),(469,907),(487,948),(516,967),(535,997),(586,1017),(647,1008),(605,1040),(546,1067),(493,1071),(440,1053),(407,1024),(394,980)] if left else [(1289,835),(1310,855),(1326,895),(1371,926),(1410,936),(1465,936),(1481,953),(1448,997),(1402,1015),(1356,1006),(1321,982),(1280,950),(1247,908)]
        q(('left' if left else 'right')+' broad powder shadow',shade,p['gloveshade'],0)
        cuff=[(588,893),(627,893),(659,904),(655,1015),(620,1036),(582,1039),(561,1012),(556,969),(566,925)] if left else [(1308,806),(1343,814),(1364,838),(1368,886),(1351,921),(1327,944),(1291,938),(1276,922),(1298,865)]
        q(('left' if left else 'right')+' gold cuff',cuff,p['gold'],2.1)
        for xshift in (0,13):
            pts=[(582+xshift,904),(577+xshift,946),(580+xshift,992),(598+xshift,1026)] if left else [(1340+xshift*.3,830),(1347+xshift*.3,864),(1336+xshift*.3,902),(1316+xshift*.3,926)]
            s('gold engraved curve',pts,p['goldshade'],1.8)
        palm=[(657,903),(694,873),(732,858),(774,859),(804,888),(816,943),(804,1002),(782,1027),(720,1028),(667,1015),(642,986),(638,947)] if left else [(1202,763),(1241,762),(1270,777),(1307,812),(1320,856),(1312,903),(1281,930),(1232,928),(1181,908),(1150,860),(1150,809)]
        q(('left' if left else 'right')+' glove palm',palm,p['glove'],2.5)
        pshade=[(650,923),(682,900),(709,898),(725,931),(743,949),(743,1025),(701,1024),(666,1014),(645,990),(638,949)] if left else [(1192,779),(1213,795),(1234,823),(1248,860),(1286,894),(1305,902),(1282,928),(1232,927),(1181,908),(1151,861),(1150,811)]
        q('glove palm shadow',pshade,p['gloveshade'],0)
        for j in range(4):
            cx=792 if left else 1177;cy=(876 if left else 783)+j*(43 if left else 42);w=56 if left else 58
            q(('left' if left else 'right')+' curled finger'+str(j),[(cx-w,cy-9),(cx-w*.6,cy-25),(cx+34,cy-26),(cx+w,cy-10),(cx+w-1,cy+10),(cx+34,cy+18),(cx-w*.55,cy+18),(cx-w,cy+8)],p['glove'],2.0)
            q('finger soft lower shade',[(cx-w+2,cy-3),(cx-w*.45,cy+4),(cx+35,cy+7),(cx+w-1,cy+2),(cx+w-1,cy+11),(cx+31,cy+18),(cx-w*.55,cy+18),(cx-w,cy+8)],p['gloveshade'],0)
    rng=random.Random(262270)
    for i in range(34):
        x=rng.uniform(455,660) if i%2 else rng.uniform(1250,1390);y=rng.uniform(973,1058) if i%2 else rng.uniform(882,1000)
        d.ellipse('white chalk chip'+str(i),x,y,rng.uniform(2,5),rng.uniform(2,5),p['dust'])
    from .opening_reaction_profile import build_head
    head=build_head(camera)
    return {'body':d,'head':head,'roots':[d.root,head.root]}


def build_impact_inserts(camera):
    groups=[]
    for inverted in (False,True):
        d=Drawing('C00.InvertedImpact' if inverted else 'C00.DarkImpact',camera,.60)
        dark=H.material('Impact dark ink','#11141f');bg=H.material('Impact midnight field','#222536');cream=H.material('Impact paper cream','#f2e8c9')
        # F194 changes the field and rays, not the actors: the source keeps
        # the giant dark and the hero cream across both impact palettes.
        if inverted:
            dark=H.material('Impact cream-field navy ink','#303043')
            bg=H.material('Impact inverted background','#d3c8ad')
            cream=H.material('Impact cream-field hero','#f0e9c9')
        rays=dark if inverted else cream
        d.poly('field',[(-20,-20),(1940,-20),(1940,1100),(-20,1100)],bg,0,False)
        rng=random.Random(192);center=Vector((1341,641))
        for i in range(84):
            a=rng.uniform(0,math.tau);direction=Vector((math.cos(a),math.sin(a)));normal=Vector((-direction.y,direction.x))
            start=center+direction*rng.uniform(35,90);end=center+direction*rng.uniform(550,2100);w=rng.uniform(1.,9.)
            d.poly('radial impact wedge'+str(i),[tuple(start),tuple(end+normal*w),tuple(end-normal*w*.8)],rays,0,False)
        silhouette=[(165,1097),(146,1051),(149,1007),(131,973),(135,907),(149,850),(160,785),(179,759),(182,629),(182,528),(178,467),(196,424),(226,398),(268,382),(327,326),(359,282),(371,242),(391,239),(381,191),(380,139),(393,90),(402,79),(415,81),(430,88),(448,89),(461,92),(487,94),(502,101),(523,101),(544,104),(565,112),(594,115),(597,143),(591,187),(600,223),(615,260),(611,278),(594,284),(592,320),(582,346),(561,361),(530,362),(529,390),(573,410),(624,451),(675,480),(718,512),(758,514),(806,522),(849,543),(881,562),(917,575),(954,608),(954,656),(938,674),(909,681),(878,675),(861,659),(758,657),(748,675),(719,683),(683,679),(666,667),(663,658),(542,659),(534,734),(528,785),(531,817),(516,850),(497,876),(480,923),(472,950),(503,975),(531,1004),(519,1032),(570,1096)]
        d.poly('giant silhouette',silhouette,dark,0,True)
        if not inverted:d.stroke('giant ivory contour',silhouette,cream,1.6,True)
        for j in range(4):d.ellipse('left weight'+str(j),325+j*35,582,84,174,dark,2.8)
        # The ring borders use the opposite ink, not the generic drawing ink.
        for j in range(4):d.stroke('left bright rim'+str(j),[(325+j*35+84*math.cos(t*math.tau/64),582+174*math.sin(t*math.tau/64)) for t in range(64)],cream,2.4,True,False)
        d.stroke('bar outer',[(507,590),(1338,640),(1660,641)],cream,21)
        d.stroke('bar core',[(507,590),(1338,640),(1660,641)],dark,15)
        d.stroke('angled bar outer',[(1344,640),(1778,805),(1990,949)],cream,22)
        d.stroke('angled bar core',[(1344,640),(1778,805),(1990,949)],dark,15)
        for j in range(4):
            x=1773+j*28;y=806+j*12
            pts=[(x+74*math.cos(t*math.tau/64)*.83-149*math.sin(t*math.tau/64)*.55,y+74*math.cos(t*math.tau/64)*.55+149*math.sin(t*math.tau/64)*.83) for t in range(64)]
            d.poly('right weight'+str(j),pts,dark,0,False);d.stroke('right bright rim'+str(j),pts,cream,2.8,True,False)
        d.ellipse('left hub',325,580,17,34,cream);d.ellipse('right hub',1820,822,16,30,cream,0,.4)
        body=[(1298,619),(1262,661),(1232,707),(1228,772),(1230,842),(1215,907),(1197,938),(1197,995),(1221,1017),(1225,1095),(1476,1095),(1466,1049),(1487,1015),(1487,953),(1468,939),(1470,866),(1463,794),(1450,729),(1424,672),(1387,623)]
        d.poly('hero body silhouette',body,cream,1.6)
        d.ellipse('hero empty head',1340,473,156,155,cream,1.5)
        d.stroke('hero curl',[(1337,320),(1334,294),(1320,276),(1294,274),(1277,287),(1276,303),(1290,306),(1307,294)],cream,10.)
        star=[(1330,639),(1284,604),(1321,617),(1327,559),(1343,622),(1371,608),(1361,632),(1400,643),(1365,655),(1388,731),(1344,670),(1300,732),(1322,658),(1262,671)]
        d.poly('contact burst',star,dark,0,False);d.stroke('contact ivory center',[(1300,648),(1333,634),(1340,614),(1348,642),(1372,646),(1349,655),(1340,676),(1334,653),(1300,663)],cream,3.,True,False)
        groups.append(d)
    return groups


def build_wide_hero(camera):
    """The source keeps the stationary hero's leg and sash at the right edge."""
    p=_palette();d=Drawing('C00.WideForegroundHero',camera,1.0);q=d.poly;s=d.stroke
    navy=H.material('C00 foreground hero trouser navy','#292e54');navylight=H.material('C00 foreground trouser light','#3b456c')
    sash=H.material('C00 foreground burgundy sash','#833d65');sashlight=H.material('C00 foreground sash light','#a66083')
    porcelain=H.material('C00 foreground porcelain skin','#e4ddf2');shadow=H.material('C00 foreground porcelain shadow','#afa4cd')
    metal=H.material('C00 foreground cuff black','#303141');edge=H.material('C00 foreground cuff edge','#64647a')
    q('far trouser leg',[(1736,-50),(1970,-50),(1978,815),(1908,840),(1787,823),(1715,773)],navy,5.)
    q('near trouser leg',[(1558,-45),(1778,-44),(1801,179),(1807,408),(1798,647),(1812,774),(1782,814),(1706,827),(1635,807),(1618,779),(1622,523),(1607,267)],navy,4.8)
    q('near trouser light strip',[(1641,47),(1680,19),(1683,769),(1710,789),(1670,790),(1648,775)],navylight,0)
    q('far sash tail',[(1589,-42),(1684,-42),(1654,334),(1649,590),(1605,651),(1506,626),(1526,316)],sash,5.)
    q('far sash long fold',[(1597,2),(1616,7),(1597,322),(1582,589),(1555,611),(1548,591),(1560,292)],H.material('C00 sash fold dark','#5e2a4f'),0)
    q('near sash tail',[(1695,-40),(1770,-38),(1790,249),(1824,509),(1726,534),(1684,315)],sash,4.8)
    for yy in (484,501):s('sash hem stripe',[(1722,yy+27),(1813,yy)],sashlight,5.)
    for yy in (581,598):s('far sash hem stripe',[(1519,yy),(1627,yy+20)],sashlight,5.)
    q('porcelain fingers',[(1693,94),(1711,100),(1721,130),(1739,185),(1773,226),(1766,246),(1748,251),(1723,227),(1703,198),(1721,247),(1753,284),(1751,309),(1730,315),(1701,294),(1678,262),(1692,302),(1716,329),(1715,349),(1698,355),(1671,336),(1648,306),(1633,280),(1631,252),(1641,217),(1655,183),(1657,145),(1669,113)],porcelain,4.5)
    q('finger side shadow',[(1699,111),(1712,138),(1735,193),(1761,222),(1766,241),(1749,245),(1725,224),(1704,197),(1721,248),(1748,281),(1750,302),(1728,309),(1706,291),(1678,261),(1691,301),(1712,328),(1712,345),(1696,349),(1672,333),(1651,306),(1639,282),(1640,263),(1655,289),(1670,310),(1662,272),(1654,241),(1670,207),(1671,166)],shadow,0)
    q('near exposed ankle',[(1644,809),(1787,817),(1783,925),(1701,951),(1660,928)],porcelain,4.)
    q('ankle lavender plane',[(1745,817),(1787,817),(1783,925),(1732,942)],shadow,0)
    q('near ankle weight',[(1587,883),(1669,872),(1781,891),(1835,921),(1836,1087),(1571,1092),(1545,1034),(1545,946)],metal,5.)
    q('near cuff front light face',[(1572,942),(1610,922),(1752,944),(1792,975),(1791,1070),(1581,1065)],edge,0)
    q('near cuff inner black face',[(1590,954),(1620,938),(1737,955),(1772,981),(1772,1048),(1598,1049)],metal,0)
    d.ellipse('large cuff hinge',1680,1010,40,25,edge,4.)
    d.ellipse('hinge center',1680,1010,26,15,porcelain)
    s('cuff top steel edge',[(1558,932),(1602,910),(1661,907)],edge,4.)
    return d


def build_hero_close_foreground(camera):
    p=_palette();d=Drawing('C00.HeroCloseForegroundHand',camera,1.0);q=d.poly;s=d.stroke
    q('foreground broken rod',[ (107,-30),(228,-30),(223,247),(239,510),(245,873),(123,900),(106,531),(105,256)],p['steelshade'],5.)
    q('rod left side shade',[(108,-30),(149,-30),(155,839),(129,880),(111,603)],H.material('C00 close rod shade','#535575'),0)
    q('rod small bevel glint',[(213,-30),(229,-30),(237,530),(244,867),(224,868)],p['steel'],0)
    q('gloved foreground grip',[(0,1008),(31,946),(72,902),(127,877),(177,867),(216,861),(259,826),(301,830),(344,858),(386,885),(418,925),(447,979),(504,1023),(590,1089),(114,1110),(101,1060),(65,1065),(30,1051)],p['glove'],4.4)
    q('near glove shaded plane',[(12,1008),(49,951),(99,926),(137,918),(156,945),(170,975),(215,984),(220,1020),(244,1075),(252,1108),(116,1109),(100,1061),(66,1063),(29,1049)],p['gloveshade'],0)
    q('glove thumb',[(158,896),(189,869),(230,871),(277,885),(316,907),(337,936),(330,965),(307,981),(282,975),(255,949),(231,947),(203,962),(175,951),(159,929)],p['glove'],3.)
    q('thumb lavender shadow',[(164,912),(192,904),(217,912),(244,920),(277,940),(310,949),(333,943),(330,965),(308,981),(282,974),(254,949),(232,947),(202,962),(176,950)],p['gloveshade'],0)
    s('fingers bend ink',[(67,961),(90,944),(119,944),(144,956)],d.ink,2.5)
    s('glove lower knuckle',[(90,1029),(108,1016),(133,1017),(152,1032)],d.ink,2.)
    q('foreground gold cuff edge',[(449,984),(482,1009),(519,1040),(548,1080),(519,1105),(484,1080),(463,1040),(434,1012)],p['gold'],2.)
    return d


def set_head_expression(d,mode='smile',nod=0.):
    for key in d.keys:key.value=nod
    for name,objects in d.groups.items():
        if name=='always':continue
        for obj in objects:H.set_visible(obj,name==mode)


def build(camera):
    windup=build_windup(camera);reaction=build_reaction(camera);impact=build_impact_inserts(camera);wide_hero=build_wide_hero(camera);close_hand=build_hero_close_foreground(camera)
    all_drawings=[windup['body'],windup['hands'],windup['head'],reaction['body'],reaction['head'],*impact,wide_hero,close_hand]
    for d in all_drawings:H.set_visible(d.root,False)
    return {'windup':windup,'reaction':reaction,'impact':impact,'wide_hero':wide_hero,'close_hand':close_hand,'drawings':all_drawings,'objects':[o for d in all_drawings for o in [d.root,*d.objects]]}


def hide(graphics):
    for d in graphics['drawings']:
        H.set_visible(d.root,False)
        for key in d.keys:key.value=0


def evaluate(graphics,frame):
    f=int(frame);selected=[]
    if 62<=f<92:selected=[graphics['windup'][k] for k in ('body','hands','head')]
    elif 262<=f<283:selected=[graphics['reaction'][k] for k in ('body','head')]
    elif 192<=f<195:selected=[graphics['impact'][1 if f==194 else 0]]
    elif 92<=f<160:selected=[graphics['wide_hero']]
    elif 283<=f<308:selected=[graphics['close_hand']]
    for d in graphics['drawings']:
        H.set_visible(d.root,d in selected)
        if d not in selected:
            for key in d.keys:key.value=0
    if 62<=f<92:
        w=graphics['windup']
        for root in w['roots']:H.set_visible(root,True)
        set_head_expression(w['head'],'clenched' if f>=81 else 'smile',0)
        # Tiny held anticipation movement is present before the wider swing.
        off=math.sin((f-62)/30*math.pi)*3
        w['head'].root.location.x=(606-960+off)*w['head'].depth/FOCAL
    elif 262<=f<283:
        r=graphics['reaction']
        for root in r['roots']:H.set_visible(root,True)
        phase=(f-262)/20;nod=abs(2*phase-1)**1.7
        for key in r['body'].keys:key.value=nod
        from .opening_reaction_profile import evaluate_head
        end_mouth=max(0,min(1,(f-276)/6));evaluate_head(r['head'],nod,end_mouth)
        # The source reaction camera advances after the first downward glance.
        z=max(0,min(1,(f-272)/10));zoom=1.+.24*z*z*(3-2*z)
        for drawing in (r['body'],r['head']):
            drawing.root.scale=(zoom,zoom,1.)
            ax,ay=drawing.anchor;drawing.root.location.x=((940-960)+(ax-940)*zoom)*drawing.depth/FOCAL
            drawing.root.location.y=((540-540)+(540-ay)*zoom)*drawing.depth/FOCAL
    elif 192<=f<195:
        H.set_visible(graphics['impact'][1 if f==194 else 0].root,True)
    elif 92<=f<160:
        H.set_visible(graphics['wide_hero'].root,True)
    elif 283<=f<308:
        d=graphics['close_hand'];H.set_visible(d.root,True);d.root.location.x=-(f-283)/24*155*d.unit
    return {d.name:[k.value for k in d.keys] for d in graphics['drawings']}


def cache(graphics):return {d.name:[k.value for k in d.keys] for d in graphics['drawings']}


def keyframe(graphics,state,frame):
    for d in graphics['drawings']:
        for key,value in zip(d.keys,state[d.name]):key.value=value;key.keyframe_insert(data_path='value',frame=frame)
