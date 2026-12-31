import * as T from 'three'
export function rooftop(scene,stage,disk,grid,rings){
 let seed=6
 const rnd=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
 scene.fog=new T.FogExp2(0x273765,.036)
 const pano=new T.Mesh(new T.SphereGeometry(48,36,24),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,
 vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec3 p;void main(){vec3 d=normalize(p); float h=max(0.,d.y);
 vec3 c=mix(vec3(.99,.43,.27),vec3(.16,.24,.48),smoothstep(-.06,.13,d.y));
 c=mix(c,vec3(.019,.047,.145),smoothstep(.10,.42,h)); gl_FragColor=vec4(c,1.);}`}))
 scene.add(pano)
 const city=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshBasicMaterial({color:0x0c1834}),144)
 const windows=new T.InstancedMesh(new T.PlaneGeometry(),new T.MeshBasicMaterial(),18000)
 const o=new T.Object3D();let count=0
 for(let i=0;i<144;i++){
  const a=i*2.39996,r=12+rnd()*21,x=r*Math.sin(a),z=r*Math.cos(a),w=1+rnd()*2.4,h=3+8*rnd()**2+Math.max(0,r-18)*.23
  o.position.set(x,h/2-4,z);o.scale.set(w,h,1.8);o.rotation.set(0,a,0);o.updateMatrix();city.setMatrixAt(i,o.matrix)
  const amber=rnd()<.35
  for(let y=.12;y<h-4;y+=.255)for(let u=-w*.43;u<w*.45;u+=.23){
   if(rnd()>.4||count>=18000)continue
   o.position.set(x-.906*Math.sin(a)+u*Math.cos(a),y,z-.906*Math.cos(a)-u*Math.sin(a))
   o.rotation.y=a+Math.PI;o.scale.set(.135,.087,1);o.updateMatrix()
   windows.setMatrixAt(count,o.matrix);windows.setColorAt(count++,new T.Color(amber?0xffbc73:0x7ebffa).multiplyScalar(.12+rnd()*.84))
  }
 }
 windows.count=count;scene.add(city,windows)
 disk.material.color.set(0x061024);disk.material.roughness=1;disk.material.metalness=.7;grid.material.transparent=true;grid.material.opacity=.22
 for(const o of rings)o.material.opacity*=.38
 const strip=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshBasicMaterial(),80)
 for(let i=0;i<80;i++){
  let a=Math.PI*i/40;o.position.set(Math.sin(a)*7.3,.015,Math.cos(a)*7.3);o.rotation.y=a;o.scale.set(.49,.03,.045);o.updateMatrix();strip.setMatrixAt(i,o.matrix);strip.setColorAt(i,new T.Color(i%8===0?0xff5431:0x569ddc))
 }
 stage.add(strip)
 const base=new T.Mesh(new T.CylinderGeometry(8,8,8,128),new T.MeshBasicMaterial({color:0x081328}))
 base.position.y=-4.01;stage.add(base)
 const horizon=new T.Mesh(new T.CircleGeometry(46,64),new T.MeshBasicMaterial({color:0x090f26}))
 horizon.rotation.x=-Math.PI/2;horizon.position.y=-4;stage.add(horizon)
}
