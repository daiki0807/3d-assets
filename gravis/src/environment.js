import * as T from 'three'
export function details(scene,renderer,body,disk,grid,rings){
 const mobile=innerWidth<650
 const key=scene.children.find(o=>o.isDirectionalLight)
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap
 key.castShadow=true;key.position.set(3,6,3)
 Object.assign(key.shadow.camera,{left:-3.7,right:3.7,top:3.7,bottom:-3.7,near:.4,far:16})
 key.shadow.camera.updateProjectionMatrix()
 key.shadow.mapSize.setScalar(mobile?512:1024);key.shadow.normalBias=.009;key.shadow.bias=-.00025
 body.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true}})
 let seed=308
 const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
 const size=512
 const table=Array.from({length:7},(_,i)=>{let n=2<<i;return Array.from({length:n*n},random)})
 function noise(x,y,i){
  let n=2<<i,u=x*n/size,v=y*n/size,U=Math.floor(u),V=Math.floor(v)
  const get=(a,b)=>table[i][(a%n)+(b%n)*n]
  u-=U;v-=V;u=u*u*(3-2*u);v=v*v*(3-2*v)
  return (get(U,V)*(1-u)+get(U+1,V)*u)*(1-v)+(get(U,V+1)*(1-u)+get(U+1,V+1)*u)*v
 }
 const data=new Uint8Array(size*size*4),rough=data.slice()
 for(let j=0;j<size;j++)for(let i=0;i<size;i++){
  let p=(i+j*size)*4,h=0
  for(let a=0;a<7;a++)h+=(noise(i,j,a)-.5)*(.36-.033*a)
  const seam=Math.min(i%256,j%256)
  let m=(.66+h*.6+(random()-.5)*.32)*(seam<2?.32:seam===2?1.26:1)
  data.set([49*m,65*m,80*m,255],p)
  let r=208+35*Math.tanh(4*h)+42*(random()-.5);rough.set([r,r,r,255],p)
 }
 const texture=(a)=>{const tex=new T.DataTexture(a,size,size)
  tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.set(5,5);tex.magFilter=T.LinearFilter;tex.minFilter=T.LinearMipmapLinearFilter;tex.generateMipmaps=true;tex.anisotropy=4;tex.needsUpdate=true;return tex}
 const map=texture(data);map.colorSpace=T.SRGBColorSpace
 disk.material=new T.MeshStandardMaterial({map,roughnessMap:texture(rough),roughness:1,metalness:.46,bumpMap:map,bumpScale:.0014})
 disk.receiveShadow=true;grid.visible=false;rings.forEach(o=>o.visible=false)
 const masks=[]
 for(const name of ['BootL','BootR']){
  const boot=body.getObjectByName(name)
  const geo=new T.PlaneGeometry(.34,.5).rotateX(-Math.PI/2)
  const blob=new T.Mesh(geo,new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{amp:{value:0}},vertexShader:'varying vec2 v;void main(){v=uv-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 v;uniform float amp;void main(){gl_FragColor=vec4(.002,.005,.012,amp*exp(-dot(v,v)*13.));}'}))
  scene.add(blob);masks.push({boot,blob})
 }
 let distance=0
 return (delta)=>{
  distance=(distance+delta/3.2)%1
  map.offset.y=disk.material.roughnessMap.offset.y=-distance
  for(let {boot,blob} of masks){
   blob.position.set(0,-.066,-.086);boot.localToWorld(blob.position)
   blob.material.uniforms.amp=.84*Math.exp(-Math.max(0,blob.position.y)*10);blob.position.y=.007
  }
 }
}
// One draw call for the dust bank. Each puff expands and rises at its own speed.
export function dustBank(scene){
 const n=46,g=new T.InstancedBufferGeometry()
 const base=new T.PlaneGeometry(1,1);g.index=base.index;g.attributes=base.attributes
 const centers=new T.InstancedBufferAttribute(new Float32Array(n*4),4)
 const fades=new T.InstancedBufferAttribute(new Float32Array(n*2),2)
 g.setAttribute('centerSize',centers);g.setAttribute('fadeAge',fades);g.instanceCount=n
 const mat=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{hue:{value:new T.Color()}},
 vertexShader:`attribute vec4 centerSize;attribute vec2 fadeAge;varying vec2 p;varying vec2 f;
 void main(){p=uv-.5;f=fadeAge;vec4 view=modelViewMatrix*vec4(centerSize.xyz,1.);
 view.xy+=position.xy*centerSize.w*vec2(1.25,.77);gl_Position=projectionMatrix*view;}`,
 fragmentShader:`varying vec2 p;varying vec2 f;uniform vec3 hue;
 float hash(vec2 x){vec3 a=fract(x.xyx*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
 float noise(vec2 x){vec2 a=floor(x),b=fract(x);b=b*b*(3.-2.*b);return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+1.),b.x),b.y);}
 void main(){vec2 uv=p*5.+vec2(f.y,-f.y*.7);
 float cloud=.62*noise(uv)+.26*noise(uv*2.4)+.12*noise(uv*5.4);
 float a=(1.-smoothstep(.04,.49,length(p)))*smoothstep(.18,.82,cloud)*f.x;
 gl_FragColor=vec4(hue*(.6+.62*cloud),a);}`})
 const dust=new T.Mesh(g,mat);dust.frustumCulled=false;scene.add(dust)
 return (mode,age,origin,particles,fast,travel)=>{
  const landing=mode===9,gravity=mode===6,dash=mode===8
  dust.visible=mode>=6&&(age>-.08||fast>.005);if(!dust.visible)return
  mat.uniforms.hue.value.setRGB(...(landing?[.85,.66,.49]:[.51,.69,.81]))
  for(let i=0;i<n;i++){
   const [a,b,c,d,e]=particles[i],A=a*6.283
   const delay=gravity?.067+.088*a:landing?.052*b:.012+b*.05
   const v=dash?(age*2.64+a+4)%1:T.MathUtils.clamp((age-delay)/(gravity?.14+.07*e:.23+.23*e),0,1)
   const R=(1-Math.exp(-v*4))*(.63+1.95*c)
   let x=Math.cos(A)*R+origin.x,z=Math.sin(A)*R+origin.z,y=.046+(.11+.43*d)*v
   if(gravity){x+=.96*Math.cos(A);z+=.96*Math.sin(A)}
   if(mode===7){x*=.68;z=1+R*1.5}
   if(dash){x=.78*Math.cos(A);z=travel-.12-3.5*v;y=.072+.43*v*b}
   centers.setXYZW(i,x,y,z,(.17+.99*v)*(.78+d))
   fades.setXY(i,(dash?fast*.25:landing?.53:.29)*Math.sin(Math.PI*Math.pow(v,.61))*(1-T.MathUtils.smoothstep(age,.28,.43)),v*2+10*a)
  }
  centers.needsUpdate=fades.needsUpdate=true
 }
}
// Streaks follow the real wrist/ankle path over the last 170 milliseconds.
export function wake(scene,hero){
 const paths=['HandR','HandL','BootR','BootL'].map((n,i)=>{
  const g=new T.PlaneGeometry(1,1,30,1),p=g.attributes.position
  const m=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending,
   uniforms:{power:{value:0}},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
   fragmentShader:'varying vec2 v;uniform float power;void main(){float d=abs(v.y-.5);gl_FragColor=vec4(.16+exp(-25.*d),.85,1.,power*(1.-v.x)*(.9*exp(-38.*d)+.4*exp(-6.*d)));}'})
  const ribbon=new T.Mesh(g,m);ribbon.frustumCulled=false;scene.add(ribbon)
  return {bone:hero.getObjectByName(n),ribbon,p,track:[]}
 })
 return (time,power)=>{
  for(const {bone,p,ribbon,track} of paths){
   ribbon.visible=power>0
   if(!ribbon.visible){track.length=0;continue}
   if(!track.length||time>track[0].time)track.unshift({time,v:scene.worldToLocal(bone.getWorldPosition(new T.Vector3()))})
   while(track.length>2&&time-track[track.length-2].time>.18)track.pop()
   let k=0
   for(let j=0;j<=30;j++){
    const lag=Math.min(.18,time-track[track.length-1].time)*j/30
    while(k<track.length-2&&time-track[k+1].time<lag)k++
    const a=track[k],b=track[k+1]||a
    const u=T.MathUtils.clamp((a.time-time+lag)/(a.time-b.time||1),0,1)
    const x=a.v.x+(b.v.x-a.v.x)*u,y=a.v.y+(b.v.y-a.v.y)*u,z=a.v.z+(b.v.z-a.v.z)*u-lag*7
    const h=.055+.07*j/30
    p.setXYZ(j,x,y+h,z);p.setXYZ(31+j,x,y-h,z)
   }
   p.needsUpdate=true;ribbon.material.uniforms.power.value=power
  }
 }
}
