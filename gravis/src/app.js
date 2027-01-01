import {details} from './environment.js'
import {powers} from './effects.js'
import {rooftop} from './stage.js'
import {heroEnvironment,polish} from './finish.js'
import * as T from 'three'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
const renderer=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:false})
const canvas=renderer.domElement;document.body.prepend(canvas)
const scene=new T.Scene(),cam=new T.PerspectiveCamera(35,1,.05,60)
const light=(x,y,z,c,i)=>{let l=new T.DirectionalLight(c,i);l.position.set(x,y,z);scene.add(l)}
light(4,5,4,0xffeed9,2.3);light(-3,3,-4,0x98c6ff,2.4);light(-3,1,3,0xbdd6ff,.84)
scene.add(new T.HemisphereLight(0xd5ebff,0x9789ae,1.44))
const stage=new T.Group();scene.add(stage)
const disk=new T.Mesh(new T.CircleGeometry(8,128),new T.MeshStandardMaterial({color:0x1a2e47,roughness:.87}));disk.rotation.x=-Math.PI/2;stage.add(disk)
scene.fog=new T.FogExp2(0x283e57,.078)
const grid=new T.GridHelper(14,28,0x49647d,0x49647d);grid.position.y=.001;stage.add(grid)
const tex=document.createElement('canvas');tex.width=tex.height=128
const ctx=tex.getContext('2d'),grad=ctx.createRadialGradient(64,64,0,64,64,64);grad.addColorStop(0,'#000');grad.addColorStop(1,'#0000');ctx.fillStyle=grad;ctx.fillRect(0,0,128,128)
const shadow=new T.Mesh(new T.PlaneGeometry(1.25,.9),new T.MeshBasicMaterial({map:new T.CanvasTexture(tex),transparent:true,depthWrite:false}));shadow.rotation.x=-Math.PI/2;shadow.position.y=.006;stage.add(shadow)
let rings=[]
for(const r of [1.36,1.4,1.48]){let o=new T.Mesh(new T.RingGeometry(r,r+.009,128),new T.MeshBasicMaterial({color:0x5bdeed,transparent:true,opacity:r===1.4?.75:.24}));o.rotation.x=-Math.PI/2;o.position.y=.003;stage.add(o);rings.push(o)}
let yaw=.74,target=yaw,zoom=1,drag=null,rate=1,paused=false,mode=0,elapsed=0,center=1.02,dist=1,vel=0,prev=0
const $=s=>document.querySelector(s)
let viewH=1 // innerWidth・innerHeight は、スマホでは描画面がはみ出した分まで含むことがあるので使わない
function resize(){const{clientWidth:w,clientHeight:h}=document.documentElement;viewH=h;renderer.setPixelRatio(Math.min(devicePixelRatio,1.4));renderer.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix()}
resize();onresize=resize
canvas.onpointerdown=e=>{drag=e.clientX;canvas.setPointerCapture(e.pointerId)}
canvas.onpointermove=e=>{if(drag!==null){target+=(drag-e.clientX)*.013;drag=e.clientX}}
canvas.onpointerup=canvas.onpointercancel=()=>drag=null
canvas.onwheel=e=>zoom=T.MathUtils.clamp(zoom*Math.exp(e.deltaY*.001),.58,1.45)
$('#back').onclick=()=>{target=Math.cos(target)>0?Math.PI+.3:.51;$('#back').textContent=Math.cos(target)>0?'背面':'正面'}
$('#slow').onclick=e=>{rate=rate===1?.4:1;e.target.classList.toggle('on',rate!==1)}
$('#pause').onclick=e=>{paused=!paused;e.target.textContent=paused?'再生':'停止'}
const sounds=['Gravity','Shockwave','Dash','HeroLanding'].map(n=>new Audio('data:audio/wav;base64,'+SOUND_DATA[n]))
let audioOn=false
function syncAudio(){
 for(let j=0;j<sounds.length;j++){
  const sound=sounds[j]
  if(!audioOn||paused||mode!==j+6){sound.pause();continue}
  sound.playbackRate=rate;sound.preservesPitch=false
  sound.currentTime=Math.min(elapsed,sound.duration||elapsed);sound.play().catch(()=>{})
 }
}
$('#audio').onclick=e=>{
 audioOn=!audioOn;e.target.textContent=audioOn?'音 ON':'音 OFF'
 e.target.classList.toggle('on',audioOn);e.target.setAttribute('aria-pressed',String(audioOn));syncAudio()
}
for(let id of ['#slow','#pause'])$(id).addEventListener('click',syncAudio)
const bytes=Uint8Array.from(atob('BASE64GLB'),c=>c.charCodeAt(0))
new GLTFLoader().parse(bytes.buffer,'',g=>{
scene.add(g.scene);g.scene.traverse(o=>{if(o.isMesh)o.frustumCulled=false})
polish(g.scene,heroEnvironment(renderer,'rooftop').texture)
const mixer=new T.AnimationMixer(g.scene)
const actions=['Idle','Walk','Run','Jump','Hover','Flight','Gravity','Shockwave','Dash','HeroLanding'].map(n=>mixer.clipAction(T.AnimationClip.findByName(g.animations,n)))
const single=i=>i===3||i>=6
actions.forEach((a,i)=>{if(single(i)){a.setLoop(T.LoopOnce,1);a.clampWhenFinished=true}})
let weights=[1,0,0,0,0,0,0,0,0,0],from=weights.slice(),fade=1
actions[0].play()
let queue=null
function select(i){
 if(single(mode)&&elapsed<actions[mode].getClip().duration-.00001){queue=i;return}
 if(single(i)&&(mode===4||mode===5)){select(0);queue=i;return}
 queue=null;const last=mode;mode=i;elapsed=0;fade=0;from=weights.slice()
 if(last===8){surfaces(2.9-rebase);rebase=0}
 if((last===0||last>=6)&&(i===0||i>=6)){
  actions[last].stop();weights.fill(0);weights[i]=1;from=weights.slice();fade=1
 }
 syncAudio()
 if(single(i)||!actions[i].isRunning())actions[i].reset().play()
 if((last===1&&i===2)||(last===2&&i===1))actions[i].time=actions[last].time/actions[last].getClip().duration*actions[i].getClip().duration
 if(single(i))prev=i===3&&last<3?last:0
 document.querySelectorAll('nav button').forEach((o,j)=>o.classList.toggle('on',i===j))
}
;['待機','歩く','走る','ジャンプ','空中静止','高速飛行','重力操作','衝撃波','超高速ダッシュ','ヒーロー着地'].forEach((s,i)=>{const b=document.createElement('button');b.textContent=s;b.onclick=()=>select(i);$('nav').append(b)})
select(0)
onkeydown=e=>{if(/^[0-9]$/.test(e.key))select((+e.key+9)%10)}
const smoothStep=(a,b,x)=>T.MathUtils.smoothstep(x,a,b)
const effects=powers(scene,g.scene)
rooftop(scene,stage,disk,grid,rings)
const surfaces=details(scene,renderer,g.scene,disk,grid,rings)
light(-2,2,-3,0x46faff,1.15)
let rebase=0,focus=0,arc=0,roll=0,travel=0,drift=0,shake=0
function update(dt){
 const d=paused?0:dt*rate
 if(single(mode)&&elapsed>=actions[mode].getClip().duration-1e-6){
  elapsed=actions[mode].getClip().duration
  if(!paused)select(queue??prev)
 }else if(mode===0&&queue!==null&&elapsed>=.45)select(queue)
 elapsed+=d
 fade=Math.min(1,fade+d/(single(mode)?.215:mode>=4||from[5]>.1?.42:.25))
 const a=fade**3*(10-15*fade+6*fade*fade)
 weights=from.map((v,i)=>v*(1-a)+(i===mode?a:0))
 actions.forEach((o,i)=>{o.setEffectiveWeight(weights[i]);if(!weights[i]&&i!==mode&&o.isRunning())o.stop()})
 mixer.update(d)
 const playing=sounds[mode-6]
 if(playing&&audioOn&&!paused&&!playing.paused&&Math.abs(playing.currentTime-elapsed)>.067)playing.currentTime=elapsed
 const phase=Math.min(1,elapsed/actions[mode].getClip().duration)

 const follow=(a,b,h)=>a+(b-a)*(1-Math.exp(-d*h))
 const landing=mode===9,shock=mode===7,dash=mode===8
 const t=elapsed,grav=mode===6
 const env=(a,b,c,e)=>smoothStep(a,b,t)*(1-smoothStep(c,e,t))
 const up=landing?env(.26,.68,.872,1.17):0
 const down=landing?env(1.052,1.246,1.53,2.18):0
 const driftZ=dash?2.9*smoothStep(.293,.631,t):0
 g.scene.position.z=-driftZ
 surfaces(d*(1.14*weights[1]+2.835*weights[2]+8*weights[5])+driftZ-rebase)
 rebase=driftZ
 const hip=g.scene.getObjectByName('Hips').getWorldPosition(new T.Vector3())
 travel=hip.z
 shadow.position.z=travel;shadow.position.x=hip.x
 const {fast,hit,charge,field,age,life}=effects(mode,phase,travel,rebase)
 const air=weights[4]+weights[5],jump=weights[3]
 shadow.material.opacity=.87-air*.64-jump*.38-up*.77-fast*.24
 focus=follow(focus,(dash?.39*travel:shock?.66*env(.35,.64,.78,1.21):grav?.21*field:.25*weights[5]),16)
 arc=follow(arc,dash?.46*env(.01,.33,.64,1.16):shock?.34*env(.01,.45,.66,1.15):landing?-.20*env(.2,.83,1.33,2.23):grav?-.19*env(.13,1.46,1.98,2.9):0,10)
 const impulse=(at,k,hz,decay)=>{
  const x=t-at;return x<0?0:k*Math.exp(-x*decay)*Math.sin(6.283185*hz*x)
 }
 shake=shock?impulse(.55,1,11,14):landing?impulse(266/240,1.48,8,10)+impulse(.35,.32,10,16):dash?impulse(.325,.35,12,19)+impulse(.525,.78,10,15):grav?impulse(98/240,.19,10,19)+impulse(1.59,.35,8,9)+impulse(2.31,.27,9,9):0
 roll=follow(roll,-.036*fast+.022*field-.018*life,15)
 yaw+=(target-yaw)*(1-Math.exp(-dt*13))
 center=follow(center,1.02+.38*weights[4]+.09*weights[5]+.5*jump-.32*down-.15*charge+.13*field,15)
 const wide=cam.aspect<.82
 dist=follow(dist,1+.43*jump+.05*air-.066*down-.068*charge+.07*life+(wide?.32:.024)*fast,14)
 const pull=landing?env(.26,.61,.91,1.21):0
 const r=zoom*(dist+.63*pull)*Math.max(viewH<550?5.33:4.95,4.48/cam.aspect**.79)
 const y=center+1.34*pull-(viewH<550?.115:viewH<780?.216:.134)*dist
 const aView=yaw+arc
 const kick=shake*.052
 cam.fov=35+fast*5+hit*1.4
 cam.updateProjectionMatrix()
 cam.position.set(Math.sin(aView)*r+kick*Math.sin(elapsed*45),center+1.34*pull+r*(.058+.142*down-.131*field-(wide?.034:.124)*fast-.06*charge)+kick,Math.cos(aView)*r+focus)
 cam.lookAt(.023*shake,y-.029*shake,focus+(shock?.08*shake:0));cam.rotateZ(roll+.009*shake);renderer.render(scene,cam)
}
window.lab={select,update,angle:v=>yaw=target=v,hero:g.scene,actions,cam,get time(){return elapsed},get mode(){return mode}}
let old=performance.now()
let mean=1/60
function tick(now){
 if(window.manual)return
 const actual=Math.max(0,(now-old)/1000);old=now
 if(actual<.2){
  mean+=(actual-mean)*.10
  update(Math.min(.055,actual))
 }
 requestAnimationFrame(tick)
}
document.addEventListener('visibilitychange',()=>{
 old=performance.now()
 if(document.hidden)sounds.forEach(a=>a.pause());else syncAudio()
})
tick(old)
},console.error)
