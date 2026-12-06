// D5 coffee-only visual experiment. Ray-integrated illustrative density,
// not a solved electron orbital, proton structure, or measured probability.
import * as T from 'three';
export function makeDensityVolume(dims,ranges,target,factor,stage){
 const center=ranges.map(q=>(q[0]+q[1])*.5);
 const mat=new T.ShaderMaterial({
  uniforms:{eye:{value:new T.Vector3()},halfDim:{value:new T.Vector3(...dims.map(x=>x*.5))},
   center:{value:new T.Vector3(...center)},anchor:{value:new T.Vector3(...target)},
   invFactor:{value:1/factor},atom:{value:stage==='atom'?1:0}},
  vertexShader:`varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`varying vec3 p;
uniform vec3 eye,halfDim,center,anchor;uniform float invFactor,atom;
float hash(vec3 q){return fract(sin(dot(q,vec3(127.1,311.7,74.7)))*43758.5453);}
float noise3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);}
void main(){
 vec3 rd=normalize(p-eye);
 vec3 inv=sign(rd+vec3(.000001))/max(abs(rd),vec3(.000001));
 vec3 t0=(-halfDim-eye)*inv,t1=(halfDim-eye)*inv;
 vec3 lo=min(t0,t1),hi=max(t0,t1);
 float start=max(0.,max(lo.x,max(lo.y,lo.z))),stop=min(hi.x,min(hi.y,hi.z));
 if(stop<=start)discard;
 float dt=(stop-start)/24.;vec4 accum=vec4(0.);
 for(int i=0;i<24;i++){
  vec3 local=eye+rd*(start+(float(i)+.5)*dt);
  vec3 q=center+local*invFactor;
  vec3 delta=q-anchor;
  float d2=dot(delta,delta);
  float broad=exp(-d2/(2.*.22*.22));
  float core=exp(-d2/(2.*.07*.07));
  vec3 u=local/max(halfDim,vec3(.001));
  float fine=noise3(u*11.0+q*13.);
  float detail=.14+.56*noise3(u*3.4+q*7.)+.30*fine;
  float taper=exp(-2.4*dot(u,u))*smoothstep(0.,.34,1.-max(abs(u.x),max(abs(u.y),abs(u.z))));
  float density=(.62*broad+.38*core)*detail*taper;
  float a=1.-exp(-density*dt*12.);
  vec3 tint=mix(vec3(.14,.24,.61),vec3(.66,.32,.09),1.-atom);
  vec3 glow=mix(tint,vec3(.79,.88,1.),.10+.40*fine+.18*core*atom);
  accum.rgb+=(1.-accum.a)*a*glow;accum.a+=(1.-accum.a)*a;
 }
 if(accum.a<.002)discard;
 gl_FragColor=vec4(accum.rgb/max(accum.a,.001),accum.a);
}`,
  side:T.FrontSide,transparent:true,depthWrite:false,toneMapped:false
 });
 const mesh=new T.Mesh(new T.BoxGeometry(...dims),mat);
 mesh.userData.noEnv=true;
 const pos=new T.Vector3();
 mesh.onBeforeRender=(_renderer,_scene,camera)=>{camera.getWorldPosition(pos);mesh.worldToLocal(pos);mat.uniforms.eye.value.copy(pos);};
 return mesh;
}
