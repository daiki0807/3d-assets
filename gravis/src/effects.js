import {dustBank,wake} from './environment.js'
import * as T from 'three'
const clamp=x=>Math.max(0,Math.min(1,x)),s=(a,b,t)=>T.MathUtils.smoothstep(t,a,b)
const pulse=(t,a,b,c,d)=>s(a,b,t)*(1-s(c,d,t))
export function powers(scene,hero){
 const cyan=0x38eeff,gold=0xff7629,hot=0xffdb89
 const add=o=>{scene.add(o);return o}
 const blend={transparent:true,depthWrite:false,blending:T.AdditiveBlending}
 const tex=document.createElement('canvas');tex.width=tex.height=128
 const ctx=tex.getContext('2d'),gr=ctx.createRadialGradient(64,64,0,64,64,64)
 for(let [x,a] of [[0,1],[.09,1],[.21,.55],[.4,.16],[.72,.04],[1,0]])gr.addColorStop(x,'rgba(255,255,255,'+a+')')
 ctx.fillStyle=gr;ctx.fillRect(0,0,128,128)
 const glow=new T.CanvasTexture(tex)
 const flare=()=>add(new T.Sprite(new T.SpriteMaterial({...blend,map:glow})))
 const flash=flare(),hand=[flare(),flare()],floor=add(new T.Mesh(new T.PlaneGeometry(),new T.MeshBasicMaterial({...blend,map:glow})))
 floor.rotation.x=-Math.PI/2
 const lamp=add(new T.PointLight(cyan,0,4,1.6))
 const palms=['HandL','HandR'].map(n=>hero.getObjectByName(n))
 const debris=add(new T.InstancedMesh(new T.DodecahedronGeometry(1,0),new T.MeshStandardMaterial({color:0x526078,flatShading:true,roughness:.95}),56))
 const sparks=add(new T.InstancedMesh(new T.BoxGeometry(),new T.MeshBasicMaterial({...blend}),300))
 const o=new T.Object3D(),axis=new T.Vector3(0,1,0),vec=new T.Vector3(),col=new T.Color()
 let seed=1703
 const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
 const particles=Array.from({length:300},(_,i)=>[rand(),rand(),rand(),rand(),rand(),rand()])
 debris.frustumCulled=sparks.frustumCulled=false
 // Each ribbon has a white-hot edge and a wider, feathered corona.
 const bands=Array.from({length:9},(_,i)=>{
  let geom=new T.RingGeometry(.65,1.2,144,2)
  const mat=new T.ShaderMaterial({...blend,side:T.DoubleSide,uniforms:{C:{value:new T.Color()},alpha:{value:0},phase:{value:0},rough:{value:0}},
  vertexShader:`varying vec2 p;void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`varying vec2 p;uniform float alpha,phase,rough;uniform vec3 C;
  void main(){float a=atan(p.y,p.x);float n=sin(13.*a+phase)*.011+sin(29.*a-phase)*.007+sin(53.*a+phase)*.005;
  float d=abs(length(p)-.94+n*rough);
  float f=.92*exp(-175.*d)+.44*exp(-35.*d)+.11*exp(-13.*d);
  float k=.67+.33*sin(5.*a+phase)+.12*sin(37.*a+phase);
  gl_FragColor=vec4(C+vec3(.75)*exp(-140.*d),alpha*f*k);}`})
  return add(new T.Mesh(geom,mat))
 })
 const origin=new T.Vector3(),fixed=new T.Vector3()
 const dust=dustBank(scene),trails=wake(scene,hero)
 let previous=-1,anchored=false
 const stoneShadows=add(new T.InstancedMesh(new T.PlaneGeometry(1,1).rotateX(-Math.PI/2),new T.MeshBasicMaterial({transparent:true,map:glow,color:0x010409,opacity:.67,depthWrite:false}),56))
 stoneShadows.frustumCulled=false
 function bounce(height,speed,time){
  const g=9.81
  for(let i=0;i<3;i++){
   const vy=Math.sqrt(speed*speed+2*g*height),dt=(speed+vy)/g
   if(time<dt)return Math.max(0,height+speed*time-.5*g*time*time)
   time-=dt;speed=vy*.35;height=0
  }
  return 0
 }
 return function(mode,t,travel,rebase){
  const grav=mode===6,shock=mode===7,dash=mode===8,land=mode===9
  const start=grav?487/720:shock?132/288:dash?78/288:266/552
  const age=t-start,active=mode>=6
  const fast=dash?pulse(t,.203,.304,.406,.498):0
  const brake=dash?pulse(t,126/288,.46,.47,.635):0
  const charge=grav?pulse(t,.15,.30,.363,.5):shock?pulse(t,.013,.32,.438,.477):dash?pulse(t,.07,.19,.21,.29):land?pulse(t,.024,.108,.136,.165):0
  const hit=active?pulse(age,0,.009,.014,land?.087:grav?.057:.096):0
  const life=active?pulse(age,0,.035,.15,grav?.276:.42):0
  const lift=grav?(.09*s(.21,.32,t)+.17*s(.32,.34,t)-.09*s(.34,.378,t)+.83*s(.385,.54,t)):0
  const field=grav?lift*(1-s(.675,.795,t)):0
  const tint=land?gold:cyan
  hero.updateMatrixWorld(true)
  palms.forEach((p,i)=>{
   const h=hand[i];h.visible=active&&!land&&(!dash||!!i)
   h.position.copy(scene.worldToLocal(p.localToWorld(vec.set(0,-.01,-.082))))
   h.material.color.set(cyan);h.material.opacity=charge*.88+field*.84+fast*.51
   h.scale.setScalar(.23+.69*charge+.49*field+.3*fast)
  })
  origin.set(0,shock?1.27:land?.05:grav?.28:.84,shock?.97:land?.54:0)
  if(shock)origin.copy(hand[0].position).lerp(hand[1].position,.5)
  if(dash)origin.z=travel-.33
  if(land){origin.set(.08,.067,.18)}
  if(previous!==mode||age<0)anchored=false
  previous=mode
  if((land||shock||dash)&&age>=0){
   if(!anchored){fixed.copy(origin);fixed.z+=rebase;anchored=true}
   origin.copy(fixed);origin.z-=rebase
  }
  if(dash&&t>=126/288){
   const boot=scene.worldToLocal(hero.getObjectByName('BootR').getWorldPosition(vec))
   dust(9,(t-126/288)*.87,boot,particles,0,travel)
  }else dust(mode,age,origin,particles,fast,travel)
  trails(t*1.2,fast)
  flash.position.copy(origin);flash.material.color.set(tint);flash.material.opacity=hit*(land?.53:1.10)
  flash.scale.set(5.5*hit,(land?.66:2.4)*hit,1)
  lamp.position.copy(origin);lamp.position.y+=.38;lamp.color.set(tint)
  lamp.intensity=.52*brake+hit*(land?1.5:3.8)+charge*.93+field*.94+fast*1.82+life*.7
  floor.material.color.set(tint);floor.material.opacity=.49*hit+.4*field+.28*charge+.39*life+.33*fast
  floor.position.set(origin.x,.013,dash?travel:origin.z);floor.scale.setScalar(3+4*life)
  for(let i=0;i<9;i++){
   const b=bands[i],u=age-i*.024
   b.visible=active&&(grav&&field>.01&&i<3||u>0&&u<.29&&i<(dash?2:land?3:5))
   if(!b.visible)continue
   let r=.04+(1-Math.exp(-Math.max(u,0)*5))*(shock?2.63:3.46),opacity=(1-s(.046,.29,u))*(i%3===0?1.7:.77)
   b.position.copy(origin);b.rotation.set(0,0,0)
   if(grav&&i<3){
    r=field*(.78+.133*i);b.rotation.set(1.4+.47*Math.cos(i*2+t*5),.24*Math.sin(i+t*6),t*3)
    b.position.set(0,.04+field*(.6+.27*i),0);opacity=field*.57
   }else if(shock||dash){
    b.position.z+=(1-Math.exp(-5*u))*(dash?-2.6:2.51);b.rotation.y=.07*Math.sin(i)
   }else{b.rotation.x=-Math.PI/2;b.position.y=.04+i*.023}
   b.scale.setScalar(Math.max(.002,r))
   let U=b.material.uniforms;U.phase.value=t*21+i;U.C.value.set(land&&i%2?hot:tint);U.alpha.value=opacity;U.rough.value=grav?.42:land?1.75:.67
  }
  let count=0,rocks=0
  function streak(x,y,z,dx,dy,dz,width,c,intensity){
   vec.set(dx,dy,dz);o.scale.set(width,vec.length(),width);o.position.set(x,y,z)
   o.quaternion.setFromUnitVectors(axis,vec.normalize());o.updateMatrix()
   sparks.setMatrixAt(count,o.matrix);sparks.setColorAt(count++,col.set(c).multiplyScalar(intensity))
  }
  if(active)particles.forEach(([a,b,c,d,e,f],i)=>{
   const angle=6.283*a,X=Math.cos(angle),Z=Math.sin(angle)
   let x,y,z,dx,dy,dz,k=0
   const u=clamp((age-.048*d)/(grav?.22:.36)),radius=(.48+2.55*c)*u
   if(dash){
    if(i>106){
     if(i>161||!brake)return
     const dt=t*1.2-.525
     x=.26+X*dt*2;y=.025+bounce(0,b*1.31,dt);z=3.2-rebase+dt*(.5+3*c)
     dx=X*.049;dy=.014;dz=.11;k=brake*.72
    }else{
    const q=(t*(2.3+3*d)+c)%1
    x=X*(.32+.58*b);y=1+Z*(.32+.65*b);z=travel+.26-q*4.5
    dx=x*.11;dy=(y-1)*.1;dz=-.11-.8*e;k=fast*Math.sin(q*Math.PI)**.66
   }}else if(grav&&i<142){
    const weight=lift*(.965+.035*Math.sin(15*t+b*6))
    const drop=Math.max(0,age-.024*b)*3
    const phi=angle+1.24*b+6.4*(Math.min(t,start)+.105*(1-Math.exp(-drop*3.18)))
    const R=.74+.61*b+.49*(1-Math.exp(-drop*4))
    const H=.28+1.62*e+.13*Math.sin(2*phi)
    x=R*Math.cos(phi);z=R*Math.sin(phi)
    y=.042+(drop?bounce(H,-.5,drop):weight*H)
    dx=-z*.10;dy=.03-drop*.2;dz=x*.1;k=s(.17,.27,t)*(1-s(.91,.998,t))
   }else if(u>0&&u<1){
    const seconds=(age-.048*d)*(land?2.3:shock?1.2:3)
    const distance=(.28+2.42*c)*(1-Math.exp(-seconds*3.2))
    x=origin.x+X*(distance+.042);z=origin.z+Z*(distance+.042)
    const speed=.81+2.58*b*b
    y=.02+bounce(0,speed,seconds)
    dx=X*.129;dz=Z*.129;dy=.051*(speed-seconds*9.81)
    if(y<.06||seconds>2*speed/9.81)dy=0
    k=(1-s(.46,.995,u))*s(0,.053,u)
    if(shock){
     y=origin.y+Z*radius*.71-.64*u*u
     z=origin.z+u*(1+3*d);dy=Z*.16-.05*u;dz=.20
     k*=s(0,.095,y)
    }
   }else if(!grav&&!land&&charge>.01){
    const q=(t*2+b)%1,r=1.54*(1-q)
    x=X*r;y=.9+r*(e-.5);z=Z*r;dx=-X*.065;dy=-(e-.5)*.065;dz=-Z*.065;k=charge*Math.sin(q*Math.PI)
   }
   if(k<.005)return
   if(i<30&&!dash&&(age>0||grav)){
    const rot=grav?t*7:6*(1-Math.exp(-u*5))
    o.rotation.set(7*a+rot,b*5+rot*1.4,c*3+rot*.42)
    const h=(.012+(grav?.074:.054)*f*f)*k
    o.position.set(x,y+.68*h-.015,z);o.scale.set(h*1.24,h*.75,h);o.updateMatrix();debris.setMatrixAt(rocks,o.matrix)
    o.rotation.set(0,0,0);o.position.set(x,.008,z);o.scale.setScalar(7*h/(1+y));o.updateMatrix();stoneShadows.setMatrixAt(rocks++,o.matrix)
   }else streak(x,y,z,dx*k,dy*k,dz*k,(.002+.012*f*f)*k,(land||i%6===1)?hot:cyan,k*(.4+1.5*e))
  })
  sparks.count=count;debris.count=stoneShadows.count=rocks;stoneShadows.instanceMatrix.needsUpdate=true
  sparks.instanceMatrix.needsUpdate=debris.instanceMatrix.needsUpdate=true
  if(count)sparks.instanceColor.needsUpdate=true
  return {fast,hit,charge,field,age,life}
 }
}
