// Seconds and number of takes. Paths are relative to this module, not the model CDN.
export const bank = {
  cut1:[.4,2], cut2:[.5,2], spin:[1.1,1], hit:[.3,4], heavy:[.5,2],
  charge:[1.5,1], slam:[2.5,1], dodge:[.3,1], hurt:[.3,2], win:[2,1], lose:[2,1],
  dash:[.7,1], blaze:[.8,1], rise:[.9,1], air:[1,1], leap:[1.1,1],
  guard:[.4,2], breach:[.9,1], roar:[1.3,1], pound:[1.3,1],
  knell:[2.6,1], howl:[2,1], gale:[.8,2], ghost:[1.1,1], fall:[1.4,1]
};
export const files = Object.entries(bank).flatMap(([key,[,n]]) =>
  Array.from({length:n},(_,i)=> n===1 ? key : key+'_'+(i+1)));
// ゲームで鳴らす音（sounds/rich/ の中。数は、同じ音の変化の数）。sounds/make_shots.py・make_hits.py・make_fists.py・make_guns.py・make_joys.py・make_field.py で作る。上の bank は、試聴ページ（sounds/preview.html）と、rich を作る素材に使う
export const rich = {
  pistol:4, rifle:4, shotgun:2, launch:1, boom:2, beam:1, jet:1, swap:2, bow:2, flesh:3, maul:2, hit:4, heavy:2, fist:3, punch:2,
  cut1:2, cut2:2, spin:1, dash:1, rise:1, air:1, blaze:1, charge:1, slam:1, dodge:1, hurt:2, guard:3, breach:1, leap:1, roar:1, pound:1,
  knell:1, howl:1, gale:2, ghost:1, fall:1, gust:1, draw:1, storm:1, thunder:1, still:1, snap:1, pop:3, glint:1, deal:1, take:1, bump:1,
  zip:3, zoom:2, rush:1, lose:1, silk:1, splat:1, screech:1, stab:1, skitter:1, sink:1
};
const richFiles = Object.entries(rich).flatMap(([key,n]) => Array.from({length:n},(_,i)=> n===1 ? key : key+'_'+(i+1)));
const GUNS = ['pistol','rifle'], CHOKE = {pistol:.42, rifle:.42, guard:.16}; // 続けて鳴る音。次の1発が鳴ったら、前の響きをこの割合まで下げて、1発ずつ聞こえるようにする（下げすぎると、胴の鳴りが切れて軽くなる）
const HITS = ['hit','heavy','flesh','maul','fist'], VOICES = 26; // VOICES: 同時に鳴らす数。こえたら古い音から消す
// 曲。左右つきのまま鳴らす。felled はボスにとどめを刺した瞬間、triumph は勝利（sounds/make_music.py で作る）
export const tunes = {felled:.9, triumph:.95};
export const defaults = {volume:80, pitch:4, variation:5, limit:3, gap:45, quake:28, crowd:4};
export const flat = {gain:100, rate:100, bass:0, body:0, edge:0, fire:0, attack:0, tail:100, delay:0};

export function unpack(c,buf,key) {
  const r=buf.sampleRate, x=buf.getChannelData(0), len=Math.round(bank[key][0]*r);
  // Some decoders keep MP3 priming. Preserve the intentional lead-in of swings.
  let start = buf.length>len+.02*r ? Math.round(576*r/44100) : 0;
  if (['hit','heavy','slam','hurt','guard','breach','pound','knell','fall'].includes(key)) {
    const first=x.findIndex(v=>Math.abs(v)>.01);
    if(first<0) throw Error('Silent hit');
    if(first-start>.009*r) start=Math.max(0,first-Math.round(.0005*r));
  }
  if(!start && buf.length===len) return buf;
  const clean=c.createBuffer(1,len,r);
  clean.copyToChannel(x.subarray(start,start+len),0);
  return clean;
}

/** 読む道具によっては、mp3 の頭に短い無音が残る。出だしのはっきりした音だけ、無音をつめる */
const SHARP=['pistol','rifle','shotgun','launch','boom',...HITS,'slam','hurt','guard','breach','pound','fall','thunder','pop','bump','splat','stab','bow'];
function prime(c,buf,key) {
  if(!SHARP.includes(key)) return buf;
  const x=buf.getChannelData(0), first=x.findIndex(v=>Math.abs(v)>.02), skip=first-Math.round(.0005*buf.sampleRate);
  if(skip<.004*buf.sampleRate) return buf;
  const cut=c.createBuffer(buf.numberOfChannels,buf.length-skip,buf.sampleRate);
  for(let i=0;i<buf.numberOfChannels;i++) cut.copyToChannel(buf.getChannelData(i).subarray(skip),i);
  return cut;
}

export function createSound(options={}) {
  const plain=!!options.plain; // true なら、もとの音だけで鳴らす（試聴ページ）
  let c,out,bus,hiss,on=true,master,ready,group,lastHit=-Infinity,tune=null;
  const active=new Set(), timers=new Set(), sounds={}, last={}, tails={}, joys={};
  const settings=()=>options.settings?.() || defaults;
  const track=node=>{
    const rec={node,group,at:c.currentTime};
    active.add(rec);
    node.onended=()=>active.delete(rec);
  };
  function later(fn,ms) {
    const id=setTimeout(()=>{timers.delete(id);fn();},ms);
    timers.add(id);
  }
  function stop() {
    for(const id of timers) clearTimeout(id);
    timers.clear();
    for(const {node} of active) {node.stop();node.disconnect();}
    active.clear(); tune=null;
    lastHit=-Infinity;
  }
  const env = (g, t, a, v, d) => { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + a); g.gain.exponentialRampToValueAtTime(.0001, t + a + d); };
  const noise = (f0, f1, q, v, a, d) => { if (!c || !on) return; const t = c.currentTime, s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = hiss; f.type = 'bandpass'; f.Q.value = q; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + a + d); env(g, t, a, v, d); s.connect(f).connect(g).connect(out); track(s); s.start(t, Math.random()); s.stop(t + a + d + .05); };
  const tone = (f0, f1, v, d, type = 'sine') => { if (!c || !on) return; const t = c.currentTime, o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + d); env(g, t, .004, v, d); o.connect(g).connect(out); track(o); o.start(t); o.stop(t + d + .05); };
  const synth = {
    swing() { noise(500, 2600, 1.1, .5, .05, .16); }, hit(n) { noise(2600, 500, .8, Math.min(.9, .5 + n * .06), .002, .13); tone(170, 52, Math.min(.9, .5 + n * .06), .16); tone(1900, 1200, .10, .12, 'triangle'); },
    charge() { noise(160, 2200, 1.4, .55, 1.1, .25); tone(55, 210, .45, 1.3, 'triangle'); }, slam() { noise(900, 60, .5, 1, .002, 1.3); noise(3200, 400, .7, .7, .002, .25); tone(120, 26, 1, 1.1); tone(64, 30, .9, 1.5, 'triangle'); }, hurt() { tone(130, 60, .6, .2, 'square'); }, dodge() { noise(900, 300, .8, .3, .02, .16); }, end(win) { [0, 1, 2].forEach(i => later(() => tone(win ? [392, 523, 784][i] : [294, 247, 196][i], win ? [392, 523, 784][i] : [290, 243, 190][i], .35, .5, 'triangle'), i * 150)); }
  };
  function start() {
    try {
      if(!c) {
        c=new (window.AudioContext||window.webkitAudioContext)({latencyHint:'interactive'});
        hiss=c.createBuffer(1,c.sampleRate*2,c.sampleRate);
        const d=hiss.getChannelData(0);
        for(let i=0;i<d.length;i++) d[i]=Math.random()*2-1;
        out=c.createGain(); out.gain.value=.5;
        master=c.createGain(); master.gain.value=on?1:0;
        const limiter=c.createWaveShaper();
        limiter.curve=Float32Array.from({length:4097},(_,i)=>{
          const x=i/2048-1, a=Math.abs(x);
          return a<.68?x:Math.sign(x)*(.68+.26*Math.tanh((a-.68)/.26));
        });
        bus=c.createGain(); // 効果音の通り道。音が重なったとき、割れないようまとめて押さえる（曲は通さない）
        if(plain) bus.connect(master);
        else {
          const press=c.createDynamicsCompressor(), trim=c.createGain();
          press.threshold.value=-13; press.knee.value=9; press.ratio.value=4; press.attack.value=.006; press.release.value=.14; trim.gain.value=.80;
          let clear=bus; // こもりやすい 300Hz あたりを少しけずり、輪郭の高い音を足す
          for(const [kind,hz,db] of [['peaking',310,-2.5],['highshelf',2600,3]]) { const f=c.createBiquadFilter(); f.type=kind; f.frequency.value=hz; f.Q.value=.8; f.gain.value=db; clear=clear.connect(f); }
          clear.connect(press).connect(trim).connect(master);
        }
        out.connect(bus); master.connect(limiter).connect(c.destination);
      }
      c.resume().catch(()=>{});
      ready??=Promise.all([options.prepare?.(c),...(plain?files:richFiles).map(async name=>{
        try {
          const bytes=options.bytes ? await options.bytes(name) :
            await fetch(new URL((plain?'../sounds/':'../sounds/rich/')+name+'.mp3',import.meta.url)).then(r=>{
              if(!r.ok) throw Error('Missing sound');
              return r.arrayBuffer();
            });
          const buf=await c.decodeAudioData(bytes); sounds[name]=plain?unpack(c,buf,name.split('_')[0]):prime(c,buf,name.split('_')[0]);
        } catch { /* A missing take falls back to synthesis. */ }
      }),...Object.keys(tunes).map(async name=>{
        try {
          const r=await fetch(new URL('../sounds/'+name+'.mp3',import.meta.url));
          if(r.ok) sounds[name]=await c.decodeAudioData(await r.arrayBuffer());
        } catch { /* 曲がなければ、前からの短い音を鳴らす */ }
      })]);
      return ready;
    } catch { return Promise.resolve(); }
  }
  function fallback(key,n) {
    if(['cut1','cut2','spin','dash','rise','air'].includes(key)) synth.swing();
    else if(key==='hit'||key==='heavy') synth.hit(n);
    else if(key==='win'||key==='lose') synth.end(key==='win');
    else if(key==='blaze') synth.hit(n);
    else if(key==='leap'||key==='roar') synth.dodge();
    else if(key==='guard'||key==='breach') synth.hit(n);
    else if(key==='pound'||key==='knell'||key==='fall') synth.slam();
    else if(key==='howl') synth.charge();
    else if(key==='gale'||key==='ghost') synth.swing();
    else synth[key]();
  }
  /** 曲を1つ鳴らす。前の曲は、短く消して入れかえる。まだ読めていなければ false */
  function sing(name) {
    hush(.25);
    if(!on||!c||!sounds[name]) return false;
    const src=c.createBufferSource(), g=c.createGain();
    src.buffer=sounds[name]; g.gain.value=settings().volume/100*tunes[name];
    src.connect(g).connect(master); group=null; track(src); src.start(); tune={src,g};
    return true;
  }
  /** 鳴っている曲を消す */
  function hush(fade=.6) {
    if(!tune) return;
    const {src,g}=tune, t=c.currentTime; tune=null;
    g.gain.setValueAtTime(g.gain.value,t); g.gain.linearRampToValueAtTime(0,t+fade);
    try { src.stop(t+fade+.02); } catch { /* もう終わっている */ }
  }
  /** 音を1つ鳴らす。take は決まった1つを選ぶとき、pan は左右（-1〜1）。鳴らせる音がないときだけ false */
  function play(key,n=1,take='',scale=1,pan=0) {
    if(!on||!c) return true;
    if(!plain && !bank[key] && !richFiles.some(f=>f.split('_')[0]===key && sounds[f])) return false; // まだ読めていない。呼んだ側が、かわりの音を鳴らす
    const cfg=settings(), now=c.currentTime, hit=HITS.includes(key);
    if(hit) {
      const voices=new Set();
      for(const rec of active) if(rec.group && (plain || now-rec.at<.2)) voices.add(rec.group);
      if(now-lastHit<cfg.gap/1000 || voices.size>=cfg.limit) return true;
      lastHit=now;
    }
    if(!plain && active.size>=VOICES) { const old=[...active].find(r=>r.node!==tune?.src); if(old) { active.delete(old); old.node.stop(); } }
    group=hit?{}:null;
    let names=(plain?files:richFiles).filter(f=>f.split('_')[0]===key && sounds[f]);
    if(names.length>1) names=names.filter(f=>f!==last[key]);
    const name=take||names[Math.floor(Math.random()*names.length)];
    if(options.legacy?.()||!sounds[name]) {fallback(key,n);return true;}
    last[key]=name;
    const src=c.createBufferSource(), g=c.createGain(), p=cfg[key]||flat;
    src.buffer=options.mix?.(c,name,sounds[name],p) || sounds[name];
    const jitter=amount=>1+(Math.random()*2-1)*amount/100;
    const rate=p.rate/100*jitter(key==='charge'?Math.min(1,cfg.pitch):cfg.pitch);
    src.playbackRate.value=rate;
    const t=now+p.delay/1000+(key==='flesh'?.022:0), len=src.buffer.duration/rate;
    const gain=cfg.volume/100*p.gain/100*scale*jitter(cfg.variation)*
      (hit?1+Math.min(5,n-1)*cfg.crowd/100:1);
    g.gain.value=gain;
    if(p.attack) {
      g.gain.setValueAtTime(0,t);
      g.gain.linearRampToValueAtTime(gain,t+Math.min(p.attack/1000,len*.4));
    }
    if(p.tail<100) {
      g.gain.setValueAtTime(gain,t+len*Math.max(.41,p.tail/100-.15));
      g.gain.linearRampToValueAtTime(0,t+len*p.tail/100);
    }
    let chain=src;
    for(const [kind,hz,db] of [['lowshelf',155,p.bass],['peaking',460,p.body],
      ['peaking',1350,p.fire],['highshelf',2950,p.edge]]) {
      if(!db) continue;
      const f=c.createBiquadFilter(); f.type=kind; f.frequency.value=hz;
      f.gain.value=db; f.Q.value=.95; chain=chain.connect(f);
    }
    chain=chain.connect(g);
    if(key==='flesh'||key==='maul') for(const k of GUNS) if(tails[k]) tails[k].gain.setTargetAtTime(tails[k].gain.value*.72,t+.02,.02); // 命中が銃声にうもれないよう、銃の響きをゆずらせる
    if(!plain && CHOKE[key]) { const was=tails[key]; if(was) was.gain.setTargetAtTime(was.gain.value*CHOKE[key],now,.018); tails[key]=g; }
    if(pan && c.createStereoPanner) { const p=c.createStereoPanner(); p.pan.value=pan; chain=chain.connect(p); }
    chain.connect(bus);
    track(src);src.start(t); return true;
  }
  return {
    start,stop,play,hush,
    /** ボスにとどめを刺した瞬間 */
    felled(){sing('felled');},
    get on(){return on;},
    set on(value){
      on=value;
      if(!on) stop();
      if(master) master.gain.value=on?1:0;
      if(on&&c) c.resume().catch(()=>{});
    },
    swing(move){play(move);},
    /** 当たった音に重ねる、爽快感の音。当てるたびに zip、倒すと zoom、まとめて倒すと（big）rush。続けて鳴りすぎないよう、間をあける。gap は zip の間（秒） */
    joy(kill,big,gap=.12){
      if(!on||!c) return; const now=c.currentTime, since=k=>now-(joys[k]??-9);
      const key=big&&since('rush')>1.2?'rush':kill?(since('zoom')>.22&&since('rush')>.4?'zoom':''):since('zip')>gap&&since('zoom')>.1&&since('rush')>.3?'zip':'';
      if(key&&play(key)) joys[key]=now;
    },
    /** 当たった音。kind は flesh（弾や矢）・maul（散弾や強い弾）・fist（拳と体術）。なければ刃 */
    hit(n,move,kind){const scale=move==='special'?settings().quake/100:1; if(!(kind&&!plain&&play(kind,n,'',scale))) play(move==='spin'?'heavy':'hit',n,'',scale);},
    /** ここから下は、sounds/rich/ の音を鳴らす。|| の後ろは、読みこめなかったときにその場で作る音 */
    shot(wide){if(play('bow',1,wide?'bow_2':'bow_1'))return;noise(5200,900,.7,wide?.55:.42,.002,wide?.24:.15);tone(wide?250:310,wide?96:140,wide?.5:.36,wide?.2:.13,'triangle');tone(1500,620,.10,.07);},
    rifle(){if(play('rifle',1,'',.72))return;noise(3800,620,.6,.42,.001,.085);tone(330,88,.34,.075,'square');tone(140,58,.3,.09);},
    /** 二丁拳銃と、背中の噴射。side で左右の高さを少し変える */
    pistol(side){if(play('pistol',1,'pistol_'+((side?3:1)+(Math.random()<.5?0:1)),.76,side?-.22:.22))return;const k=side?1.12:1;noise(4600*k,900,.6,.40,.001,.065);tone(420*k,120,.30,.07,'square');tone(170*k,64,.3,.08);},
    jet(){if(play('jet'))return;noise(500,2600,.5,.70,.03,.55);tone(70,150,.45,.5,'triangle');},
    shotgun(){if(play('shotgun'))return;noise(2600,170,.45,.95,.001,.30);noise(6200,1500,.7,.35,.001,.07);tone(165,38,.85,.26);later(()=>noise(2100,2900,3,.20,.004,.05),270);later(()=>noise(2900,1700,3,.24,.004,.06),430);},
    launch(){if(play('launch'))return;tone(210,62,.7,.17);noise(900,260,.9,.5,.004,.16);},
    beam(){if(play('beam'))return;noise(900,3400,.5,.75,.03,.85);tone(880,210,.30,.85,'sawtooth');tone(96,48,.6,.95,'triangle');},
    swap(heavy){if(play('swap',1,heavy?'swap_2':'swap_1'))return;noise(3000,1900,4,.28,.002,.04);later(()=>{noise(2000,3100,4,.34,.002,.05);tone(heavy?190:420,heavy?120:620,.14,.08,'triangle');},75);},
    draw(){if(play('draw'))return;noise(260,1900,1.6,.4,1.0,.25);tone(110,440,.28,1.35,'triangle');},
    storm(){if(play('storm'))return;noise(700,6000,.6,.8,.01,.7);tone(220,900,.4,.5,'triangle');later(()=>noise(5200,700,.5,.55,.25,1.3),420);},
    punch(){if(play('punch'))return;noise(420,1500,.9,.5,.03,.12);tone(150,60,.25,.12);},
    /** 強化の札（ならぶ・選ぶ）と、落ちる雷 */
    deal(){if(play('deal'))return;for(const [i,f] of [523,659,880].entries())later(()=>{tone(f,f*.99,.16,.5,'triangle');noise(2600,4200,2,.10,.004,.06);},i*90);},
    take(){if(play('take'))return;tone(440,880,.26,.35,'triangle');tone(1320,1310,.12,.7);noise(700,3800,.8,.35,.03,.35);},
    thunder(){if(play('thunder'))return;noise(5200,300,.5,.8,.002,.35);tone(92,34,.7,.6,'triangle');later(()=>noise(300,90,.6,.45,.02,.7),60);},
    /** 見切り: 時が遅くなる・ためる・次々にはじける（k は 0〜1 で、だんだん高くなる）・敵の攻撃が当たる寸前の合図 */
    still(){if(play('still'))return;noise(4200,130,.7,.7,.004,.75);tone(620,58,.5,.8,'triangle');tone(1860,1840,.13,.5);},
    snap(){if(play('snap'))return;noise(180,5200,.8,.6,.17,.05);tone(90,760,.34,.22,'triangle');},
    pop(k){if(play('pop',1,'pop_'+(1+Math.round(Math.min(1,Math.max(0,k))*2))))return;noise(3000,260,.6,.75,.002,.16);tone(150+k*130,46,.75,.17);tone(620*2**(k*1.2),600*2**(k*1.2),.16,.20,'triangle');},
    glint(big){if(play('glint',1,'',big?1:.45))return;tone(big?2300:3100,big?2280:3080,big?.13:.045,big?.24:.1);},
    /** 地の底のボス（weaver.js）: 糸をはなつ・床にはりつく・きしむ声・脚が刺さる・地面が割れて落ちる */
    silk(k=1){if(play('silk',1,'',k))return;noise(1500,6800,1.6,.30*k,.03,.13);tone(1900,3300,.05*k,.14);},splat(){if(play('splat'))return;noise(1300,260,1.2,.42,.003,.16);tone(300,90,.18,.12);},
    screech(k=1){if(play('screech',1,'',k))return;noise(2100,5200,5,.55*k,.05,.75);tone(1320,420,.16*k,.9,'sawtooth');tone(1390,510,.13*k,.85,'sawtooth');tone(88,40,.5*k,1.1,'triangle');},
    stab(k=1){if(play('stab',1,'',k))return;noise(3400,420,.8,.6*k,.002,.12);tone(210,48,.7*k,.17);},skitter(k=1){if(play('skitter',1,'',k))return;for(let i=0;i<5;i++)later(()=>noise(3200+i*260,1900,5,.12*k,.002,.03),i*42);},
    sink(){if(play('sink'))return;noise(240,46,.5,1,.05,1.9);tone(70,24,.9,1.9,'triangle');for(let i=0;i<7;i++)later(()=>{noise(1500-i*130,200,.8,.45,.002,.16);tone(150-i*9,44,.35,.18);},i*150);},
    bump(){if(play('bump',1,'',.5))return;noise(900,180,.8,.42,.002,.10);tone(190,62,.42,.11);},
    gust(){if(play('gust'))return;noise(240,1700,.8,.8,.07,.4);},
    charge(){play('charge');},slam(){play('slam');},hurt(){play('hurt');},
    dodge(){play('dodge');},blaze(){play('blaze');},
    /** 地面への一撃。fire なら、てき弾や灯ろうの爆発 */
    thud(fire){if(!(fire&&play('boom')))play('slam',1,'',.6);},
    guard(){play('guard');},breach(){play('breach');},
    roar(far){play('roar',1,'',Math.min(1,Math.max(.4,1.25-far/9)));},
    pound(far){play('pound',1,'',Math.min(1,Math.max(.3,1.25-far/9)));},
    knell(){play('knell');},gale(){play('gale');},fall(){play('fall');},
    howl(far){play('howl',1,'',Math.min(1,Math.max(.55,1.3-far/14)));},
    ghost(far){play('ghost',1,'',Math.min(1,Math.max(.4,1.25-far/11)));},
    leap(far){play('leap',1,'',Math.min(1,Math.max(.35,1.25-far/8)));},end(win){if(!win){hush();play('lose');}else if(!sing('triumph'))play('win');}
  };
}
