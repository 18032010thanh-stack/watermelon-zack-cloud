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
