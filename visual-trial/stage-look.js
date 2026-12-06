// Shared trial: reference-derived stage palette and typography only; no RC1 changes.
// Background colors describe illustrative scale environments, not literal micro-world colors.
import * as T from 'three';
export function makeStageLook(scene,kind){
 const mat=new T.ShaderMaterial({
  side:T.BackSide,depthWrite:false,toneMapped:false,
  uniforms:{upper:{value:new T.Color()},lower:{value:new T.Color()},sideColor:{value:new T.Color()},glowColor:{value:new T.Color()},clock:{value:0},late:{value:0}},
  vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`varying vec3 p;uniform vec3 upper,lower,sideColor,glowColor;uniform float clock,late;
  void main(){vec3 d=normalize(p);float h=smoothstep(-.55,.6,d.y);vec3 c=mix(lower,upper,h);
  float side=smoothstep(.0,.8,d.x*.7+d.z*.55);c=mix(c,sideColor,.78*side);
  float k=exp(-5.*pow(d.y-.05,2.)-3.*pow(d.x+.38,2.));c=mix(c,glowColor,.36*k);
  // Abstract, slow moving side illumination; no particles or purported
  // Planck-scale structure. Keep the central reading area quiet.
  float bands=.5+.5*sin(12.*d.x+8.*d.y+2.*sin(6.*d.z+clock*.45)+clock*.35);
  float sideMask=smoothstep(.20,.80,abs(d.x))*smoothstep(-.9,.25,d.y);
  c+=late*sideMask*pow(bands,5.)*.12*mix(vec3(.18,.30,.65),vec3(.55,.35,.68),h);
  gl_FragColor=vec4(c,1.);}`
 });
 const backdrop=new T.Mesh(new T.SphereGeometry(12,48,24),mat);
 backdrop.userData.noEnv=true;backdrop.renderOrder=-100;scene.add(backdrop);
 const palettes=kind==='coffee'?[
 [0,'#51402e','#221910','#674b2f','#a78659'],[6,'#8a7863','#423a32','#75624e','#b2a394'],
 [42,'#527479','#263f47','#426366','#7a9fa0'],[69,'#203c65','#081224','#393552','#426a93'],
 [75,'#16345b','#050c20','#292b52','#546da4'],[117,'#37304c','#090a16','#54506c','#75678c'],
 [123,'#46264d','#100813','#38264d','#a46439'],[141,'#302144','#04060c','#1a3250','#64507f']
 ]:[
 [0,'#8c6540','#38291d','#906d4b','#b7a080'],[9,'#a48262','#635347','#9c8165','#c0ac95'],
 [27,'#a8adb2','#596975','#8e9fa6','#d0d2ca'],[42,'#8c989c','#48525c','#687a80','#b6bdc2'],
 [63,'#124e54','#05242c','#1a646d','#658d7e'],[78,'#1d4267','#071324','#234f6b','#466a92'],
 [93,'#162c58','#050a1b','#242b4c','#5473a9'],[135,'#3e354d','#0a0b17','#57546a','#79738c'],
 [141,'#492447','#100713','#3d2857','#a66d42'],[159,'#342449','#04060d','#183553','#69578f']
 ];
 const names=['upper','lower','sideColor','glowColor'];
 const lightBase=[];scene.traverse(o=>{if(o.isLight&&o.color)lightBase.push([o,o.color.clone()])});
 const tint=new T.Color(),a=new T.Color(),b=new T.Color();
 return (n,t=0,late=false)=>{mat.uniforms.clock.value=t;mat.uniforms.late.value=late?1:0;
  let i=palettes.findIndex((v,j)=>j>0&&n<v[0]);if(i<0)i=palettes.length;
  const prev=palettes[Math.max(0,i-1)],next=palettes[Math.min(i,palettes.length-1)];
  const q=prev===next?0:T.MathUtils.smoothstep(n,next[0]-3,next[0]);
  for(let j=0;j<4;j++)mat.uniforms[names[j]].value.copy(a.set(prev[j+1]).lerp(b.set(next[j+1]),q));
  // Restrained environment tint on existing lights; preserve authored intensities.
  tint.copy(mat.uniforms.sideColor.value).lerp(new T.Color('#ffffff'),.78);
  for(const [light,base] of lightBase)light.color.copy(base).multiply(tint);
  if(scene.fog)scene.fog.color.copy(mat.uniforms.lower.value);
 };
}
