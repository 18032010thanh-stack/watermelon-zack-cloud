"""Story-specific visual revision 1. No changes to original engine/LOOK."""
from pathlib import Path
import json
def edit(p, pairs):
    text=p.read_text()
    for old,new in pairs:
        assert text.count(old)==1, (p,old)
        text=text.replace(old,new)
    p.write_text(text)
p=Path('pilot/film.js')
edit(p,[
("film.subject('rind',()=>({c:V(0,origin.y+.078,.102),r:.075}));","film.subject('rind',()=>({c:V(0,origin.y+.165,.015),r:.125}));"),
("if(s.i===0)g.position.x+=.22*k;","if(s.i===0){g.position.x+=.32*k;g.position.z-=.25*phase(k,.35,1);}"),
("if(s.i===1)g.position.z+=.21*k;","if(s.i===1){g.position.z+=.23*k;g.position.x-=.26*phase(k,.35,1);}"),
("if(s.i===2){g.position.x-=.23*k;g.position.y-=.123*phase(k,.72,1);}","if(s.i===2){g.position.x-=.29*k;g.position.z-=.12*phase(k,.55,1);g.position.y-=.123*phase(k,.62,1);}"),
])
p=Path('pilot/watermelon.js')
edit(p,[
("const flesh=wet('#ffffff',{vertexColors:true,roughness:.36,clearcoat:.45,side:THREE.DoubleSide});", """// Tiny deterministic pulp granularity, sampled in world-scale UVs on each cut plane.
const size=256, pixels=new Uint8Array(size*size*4);
let rng=39281;
for(let i=0;i<size*size;i++){rng=(Math.imul(rng,1664525)+1013904223)>>>0;const x=i%size,y=Math.floor(i/size),grain=128+28*Math.sin(x*.23+y*.36)*Math.cos(y*.41-x*.15)+((rng>>>24)-128)*.26;const j=i*4;pixels[j]=pixels[j+1]=pixels[j+2]=Math.max(0,Math.min(255,grain));pixels[j+3]=255;}
const pulpMap=new THREE.DataTexture(pixels,size,size,THREE.RGBAFormat);pulpMap.wrapS=pulpMap.wrapT=THREE.RepeatWrapping;pulpMap.magFilter=THREE.LinearFilter;pulpMap.minFilter=THREE.LinearMipmapLinearFilter;pulpMap.generateMipmaps=true;pulpMap.needsUpdate=true;
const flesh=wet('#ffffff',{vertexColors:true,roughness:.43,clearcoat:.30,clearcoatRoughness:.32,bumpMap:pulpMap,bumpScale:.0011,side:THREE.DoubleSide});"""),
("if(c.length)geo.setAttribute('color',new THREE.Float32BufferAttribute(c,3));","if(c.length)geo.setAttribute('color',new THREE.Float32BufferAttribute(c,3));if(mat===flesh){const uv=[];for(let i=0;i<p.length;i+=3){const ax=Math.abs(n[i])>.5?0:Math.abs(n[i+1])>.5?1:2;uv.push(p[i+(ax+1)%3]*25,p[i+(ax+2)%3]*25);}geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));}"),
("const w=.12+.16*(.5+.5*Math.sin(q[0]*143+q[1]*119+q[2]*137));","const w=.16+.22*(.5+.5*Math.sin(q[0]*143+q[1]*119+q[2]*137));"),
("std('#cfd5d8',.23,.92,","std('#dce1e3',.29,.82,"),
])
p=Path('pilot/story.json');s=json.loads(p.read_text())
s['lines'][0]['cam']={'from':{'az':44,'el':20,'fill':1.23},'to':{'az':48,'el':24,'fill':1.34}}
s['lines'][1]['cam']={'from':{'az':48,'el':28,'fill':.63},'mid':{'az':52,'el':32,'fill':.71},'to':{'az':53,'el':35,'fill':.72}}
s['lines'][2]['cam']={'from':{'az':49,'el':34,'fill':.68},'to':{'az':35,'el':37,'fill':.76}}
s['lines'][3]['cam']={'from':{'az':34,'el':37,'fill':.70},'to':{'az':38,'el':46,'fill':.78}}
p.write_text(json.dumps(s,indent=2)+'\n')
print('Revision 1 applied: composition, retained fragment visibility, pulp surface, blade material.')


# Revision 2 — evidence from run 47544232816: opening crop, flat pulp,
# regular seed ring, dominant table texture, blade obscures third cut.
p=Path('pilot/film.js')
edit(p,[
("blend(first.park,first.start,t/Math.max(.001,film.at(1,0)))","blend(first.park.clone().setY(1.077),first.start,t/Math.max(.001,film.at(1,0)))"),
("c:V(0,origin.y+.165,.015),r:.125","c:V(0,origin.y+.143,.015),r:.145"),
("tint:new THREE.Color(.80,.762,.762)","tint:new THREE.Color(.65,.68,.71)"),
])
p=Path('pilot/watermelon.js')
edit(p,[
("const flesh=wet('#ffffff',{vertexColors:true,roughness:.43,clearcoat:.30,clearcoatRoughness:.32,bumpMap:pulpMap,bumpScale:.0011,side:THREE.DoubleSide});", """const colorPixels=new Uint8Array(pixels.length);
for(let i=0;i<size*size;i++){
 const x=i%size,y=Math.floor(i/size),j=i*4;
 const fib=.5+.5*Math.sin(x*.09+Math.sin(y*.11)*1.8)*Math.cos(y*.13-x*.07);
 const grain=pixels[j]/255, v=Math.round(255*(.70+.18*fib+.12*grain));
 colorPixels[j]=v;colorPixels[j+1]=Math.round(v*(.94+.06*fib));colorPixels[j+2]=Math.round(v*(.91+.09*fib));colorPixels[j+3]=255;
}
const pulpColor=new THREE.DataTexture(colorPixels,size,size,THREE.RGBAFormat);
pulpColor.colorSpace=THREE.SRGBColorSpace;pulpColor.wrapS=pulpColor.wrapT=THREE.RepeatWrapping;pulpColor.magFilter=THREE.LinearFilter;pulpColor.minFilter=THREE.LinearMipmapLinearFilter;pulpColor.generateMipmaps=true;pulpColor.needsUpdate=true;
const flesh=wet('#ffffff',{vertexColors:true,map:pulpColor,roughness:.49,clearcoat:.22,clearcoatRoughness:.36,bumpMap:pulpMap,bumpScale:.0018,side:THREE.DoubleSide});"""),
("p[i+(ax+1)%3]*25,p[i+(ax+2)%3]*25","p[i+(ax+1)%3]*12,p[i+(ax+2)%3]*12"),
("const a=i*2.3999632297+axis*.83,rad=.36+.28*((i*7%19)/19)","const a=i*2.3999632297+axis*.83+.23*Math.sin(i*7.13+axis),rad=.26+.43*((i*7%19)/19)"),
("m.scale.set(.0021,.0048,.0008)","m.scale.set(.0018+.0006*(.5+.5*Math.sin(i*3.7)),.0035+.0016*(.5+.5*Math.cos(i*2.1)),.00085)"),
])
p=Path('pilot/story.json');s=json.loads(p.read_text())
s['lines'][0]['cam']={'from':{'az':44,'el':24,'fill':1.05},'to':{'az':48,'el':26,'fill':1.20}}
s['lines'][3]['cam']={'from':{'az':45,'el':48,'fill':.68},'to':{'az':42,'el':51,'fill':.76}}
p.write_text(json.dumps(s,indent=2)+'\n')
print('Revision 2 applied: opening framing, organic pulp color and seed variation, quieter table, elevated third-cut camera.')


# Revision 3 — V4 render review (run 47546776183).
# Remove visible streaking on blade; use the author's standard metal shader,
# not a new lighting setup. Reduce repetitive pulp stripes.
p=Path('pilot/watermelon.js')
edit(p,[
("std('#dce1e3',.29,.82,{roughnessMap:film.TEX.steel.rgh,normalMap:film.TEX.steel.nrm,normalScale:new THREE.Vector2(.13,.13)})","std('#e1e5e8',.26,.85)"),
("const fib=.5+.5*Math.sin(x*.09+Math.sin(y*.11)*1.8)*Math.cos(y*.13-x*.07);","const fib=.5+.22*Math.sin(x*.073+2.7*Math.sin(y*.041+x*.029))+.16*Math.cos(y*.097+2.1*Math.sin(x*.061))+.08*Math.sin(x*.19+y*.17);"),
("v=Math.round(255*(.70+.18*fib+.12*grain))","v=Math.round(255*(.81+.10*fib+.09*grain))"),
("bumpMap:pulpMap,bumpScale:.0018","bumpMap:pulpMap,bumpScale:.00065"),
])
print('Revision 3 applied: smooth steel using stock material, quieter non-periodic pulp detail.')


# Revision 4 — V5 stills (run 47549392305): blade streaks gone,
# but opening captions overlap the fruit; first cut is hard to read.
p=Path('pilot/film.js')
edit(p,[
("c:V(0,origin.y+.143,.015),r:.145","c:V(0,origin.y+.045,.015),r:.155"),
])
p=Path('pilot/story.json');s=json.loads(p.read_text())
s['lines'][0]['cam']={'from':{'az':55,'el':22,'fill':.86},'to':{'az':58,'el':24,'fill':.93}}
s['lines'][1]['cam']={'from':{'az':58,'el':26,'fill':.63},'mid':{'az':68,'el':30,'fill':.69},'to':{'az':66,'el':34,'fill':.70}}
s['lines'][2]['cam']['from']['az']=62
p.write_text(json.dumps(s,indent=2)+'\n')
print('Revision 4 applied: reserve caption space and clarify first blade plane; LOOK unchanged.')


# Revision 5 — V6 contact sheet (run 47551832332), 7.4s:
# blade obscures the final retained piece; withdraw along the actual cut
# direction, lift clear of the fruit, then park by the support.
p=Path('pilot/film.js')
edit(p,[
("park.copy(start);park.y=1.19;","park.copy(start);park.y=1.19;if(i===2)park.set(.46,1.19,-.34);"),
("approach:film.at(line,.20),through:film.at(line,.53),retract:film.at(line,.78),finish:film.at(line,1)","approach:film.at(line,.20),through:film.at(line,i===2?.43:.53),retract:film.at(line,i===2?.58:.78),finish:film.at(line,1)"),
("return {p:blend(s.start,s.park,(t-s.retract)/(s.finish-s.retract)),q:s.q};","""if(s.i===2){
   const lift=s.start.clone().setY(s.park.y), lifted=film.at(s.line,.68), parked=film.at(s.line,.83);
   if(t<lifted)return {p:blend(s.start,lift,(t-s.retract)/(lifted-s.retract)),q:s.q};
   return {p:blend(lift,s.park,(t-lifted)/(parked-lifted)),q:s.q};
  }
  return {p:blend(s.start,s.park,(t-s.retract)/(s.finish-s.retract)),q:s.q};"""),
])
print('Revision 5 applied: final blade withdrawal and clear final piece; narration and LOOK unchanged.')
