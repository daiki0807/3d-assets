"""Python 3 + numpy scipy pyloudnorm, ffmpeg (libmp3lame), curl."""
from functools import lru_cache
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
import pyloudnorm as pyln

import sys, json
root = Path(__file__).resolve().parent
config = {}
if len(sys.argv)>1:
    config = json.loads(Path(sys.argv[1]).read_text())
    root = root/'adjusted'
    root.mkdir(exist_ok=True)
layers = []
base = 'https://raw.githubusercontent.com/GeorgeQLe/assets-sfx-combat/9662dc1bed3b06ae753045915f9accfac044c7ce/assets/kenney/'
sr = 44100
t = np.arange(13230)/sr
rng = np.random.default_rng(807)
meter = pyln.Meter(sr)

def decode(path):
    raw = sp.check_output(['ffmpeg','-v','error','-i',str(path),'-ac','1','-ar',str(sr),'-f','f32le','-'])
    return np.frombuffer(raw,'<f4').astype(float)

def band(x,lo,hi):
    return sosfilt(butter(2,[lo,hi],'bandpass',fs=sr,output='sos'),x)

def unit(x):
    return x/np.max(abs(x))

@lru_cache(None)
def source(name):
    pack = 'impact-sounds' if name.startswith('impact') else 'rpg-audio'
    with TemporaryDirectory() as folder:
        path = Path(folder)/(name+'.ogg')
        sp.run(['curl','-fsSL','--retry','3',base+pack+'/Audio/'+path.name,'-o',str(path)],check=True)
        raw = decode(path)
    return raw

def sample(name,offset,speed,lo,hi,decay):
    raw = source(name)
    y = np.interp((offset+t*speed)*sr,np.arange(len(raw)),raw,right=0)
    return unit(band(y,lo,hi)*np.exp(-t/decay))

def fall(top,bottom,sweep,decay):
    phase = 2*np.pi*(bottom*t+(top-bottom)*sweep*(1-np.exp(-t/sweep)))
    return (np.sin(phase)+.24*np.sin(phase*2))*np.exp(-t/decay)

def air(lo,hi,decay):
    return unit(band(rng.normal(size=len(t)),lo,hi)*np.exp(-t/decay))

# Moving steel: let the scrape pass through the impact, then drop in pitch.
def blade(speed, weight):
    u = t*speed
    drag = sample('knifeSlice',.172,1.02*speed,550,8500,.15)
    tip = sample('knifeSlice2',.19,1.06*speed,700,7900,.19)
    # A descending resonant band follows the trailing edge of the blade.
    phase = 2*np.pi*(470*u+1480*.067*(1-np.exp(-u/.067)))
    rasp = band(rng.normal(size=len(t)),65,330)
    sweep = unit(rasp*np.sin(phase)*np.exp(-u/.083))
    exit_air = air(340,1650,.087)*(1-np.exp(-u/.017))
    shimmer = sum(np.sin(phase*r+q) for q,r in enumerate([1.42,1.465,2.13]))
    tail = np.exp(-u/.082)*(1-np.exp(-u/.007))
    return .81*drag+.68*tip+.53*sweep+.43*exit_air+weight*shimmer*tail

def clock(seconds):
    global t
    t = np.arange(round(seconds*sr))/sr

def env(*points):
    return np.interp(t,*zip(*points))

def oscillate(freq):
    return np.sin(np.cumsum(freq+0*t)*2*np.pi/sr)

def fire(duration):
    roar = air(87,820,duration)*(1+.2*oscillate(24+6*np.sin(33*t)))
    for u in rng.uniform(0,t[-1],int(42*t[-1])):
        roar += .16*air(1350,5400,5)*np.exp(-abs(t-u)/.002)*np.exp(-t/duration)
    return roar

def delay(x,seconds):
    return np.interp(t-seconds,t,x,left=0)

def loud(x):
    return meter.integrated_loudness(np.pad(x,(0,sr//5)))

def save(name,parts,target,instant=False):
    key = name.split('_')[0]
    cfg = config.get(key,{})
    mix = sum(parts)
    dry = np.tanh(1.85*band(mix,42,9700))*np.minimum(t/.00032,1)
    dry *= np.clip((len(t)/sr-t)/.023,0,1)
    dry *= 10**((target-loud(dry))/20)
    # Partition the processed signal without changing the master. The third
    # layer is the residual, so the editor only needs the first two.
    filtered = 1.85*band(mix,42,9700)
    weight = np.divide(dry,filtered,out=np.zeros_like(dry),where=abs(filtered)>1e-10)
    first,second = [1.85*band(part,42,9700)*weight for part in parts[:2]]
    layers.extend([first,second])
    if cfg:
        dry = (first*cfg['part1']+second*cfg['part2']+(dry-first-second)*cfg['part3'])/100
        dry *= cfg['gain']/100
        for mode,hz,gain in [('bass',155,cfg['bass']),('equalizer',460,cfg['body']),
                            ('equalizer',1350,cfg['fire']),('treble',2950,cfg['edge'])]:
            if gain:
                filt = f'{mode}=f={hz}:g={gain}:t=q:w=0.95'
                out = sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar',str(sr),'-ac','1','-i','-',
                                      '-af',filt,'-f','f32le','-'],input=dry.astype('<f4').tobytes())
                dry = np.frombuffer(out,'<f4').astype(float)
        rate=cfg['rate']/100
        dry=np.interp(t*rate,t,dry,right=0)
        if cfg['attack']:
            dry*=np.minimum(1,t/min(.4*len(t)/sr/rate,cfg['attack']/1000))
        if cfg['tail']<100:
            end=cfg['tail']/100
            dry*=np.interp(t*rate*sr/len(t),[max(.41,end-.15),end],[1,0])
        dry=delay(dry,cfg['delay']/1000)
        dry*=np.clip((len(t)/sr-t)/.01,0,1)
        dry*=min(1,.75/max(.001,max(abs(dry))))
        if instant and np.max(abs(dry[:441]))<=.01:
            raise ValueError(name+' の立ち上がりを10ms以内にしてください')
    assert max(abs(dry)) < .95, (name,max(abs(dry)))
    path = root/(name+'.mp3')
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i','-',
            '-c:a','libmp3lame','-b:a','160k','-write_xing','1',str(path)],input=dry.astype('<f4').tobytes(),check=True)
    x = decode(path)
    onset = np.flatnonzero(abs(x)>.01)[0]*1000/sr
    peak = 20*np.log10(max(abs(resample_poly(x,4,1))))
    crest = np.argmax(np.mean(x.reshape(-1,441)**2,axis=1))*10+5
    print(name,len(x),path.stat().st_size,round(loud(x),2),round(onset,2),round(peak,2),crest,flush=True)
    assert peak < -1 and (not instant or onset <= 10)

# Keep the random stream identical to the approved C take.
for i,speed in enumerate([.84,.94,.78,.89,.71,.66]):
    heavy = i>=4
    clock(.5 if heavy else .3)
    edge = sample('knifeSlice2',.012,1.14*speed/.84,560,7200,.043)
    snap = sample('impactPunch_medium_001',.016,1.16*speed/.84,160,4300,.063)
    crack = air(640,3500,.009)
    if i==0:
        rng.normal(size=4*len(t))
    flame = air(140,1150,.14)*(1-np.exp(-t/.036))*(1+.24*np.sin(2*np.pi*32*t))
    sparks = sum(air(1800,5500,1)*np.exp(-abs(t-u)/.0016) for u in [.042,.068,.11,.134,.18])
    blade_part = blade(speed,.024)+.52*edge
    mass = .32*snap+.26*fall(310,83,.026,.071)+.33*crack
    heat = .83*flame+.21*sparks
    if i in (1,3):
        blade_part += .36*edge
        mass += .28*crack
    if i==1:
        heat *= .76
    if heavy:
        mass += .66*fall(174,56,.026,.125)+.55*sample('impactPunch_heavy_000',.018,speed,50,2200,.16)
        heat += .35*fire(.25)
    mix = (blade_part,mass,heat)
    save(f'heavy_{i-3}' if heavy else f'hit_{i+1}',mix,-18 if heavy else -20,True)

for i,(length,peak,width,freq) in enumerate([(.4,.24,.048,530),(.4,.253,.054,480),(.5,.275,.068,360),(.5,.29,.072,310),(1.1,.36,.155,225)]):
    clock(length)
    q = (t-peak)/width
    curve = np.exp(-.5*q*q)
    hz = freq*(1-.45*np.tanh(q))
    wind = air(150,1550,3)+.42*air(1750,6200,3)+.25*oscillate(hz)
    steel = sample('knifeSlice',.175,1,750,8300,.12)
    mix = [curve*wind,.38*delay(steel,peak-.058),.28*fire(3)*np.exp(-q*q*.17)]
    if i==4:
        mix[2] += env((0,0),(.23,1),(.57,.73),(.8,.46),(1.1,0))*(.86*fire(2)+.22*oscillate(101+44*np.sin(9*t)))
    save(['cut1_1','cut1_2','cut2_1','cut2_2','spin'][i],mix,[-25,-25,-24,-24,-22][i])

clock(1.5)
rise = env((0,0),(.18,.32),(.86,.75),(.94,1),(1.06,.52),(1.345,1),(1.405,0))
f = 513+49*t+4*np.sin(21*t)
save('charge',(.97*rise*fire(3),rise*(.091*oscillate(f)+.078*oscillate(1.509*f)+.042*oscillate(f*2.73)+.28*air(1800,5200,5)*t),
     .75*air(490,3900,4)*np.exp(-((t-.91)/.062)**2)),-22)
clock(2.5)
stone = sample('impactPlate_heavy_000',0,.56,70,4000,.2)
burst = .85*air(430,6100,.057)+.84*fall(214,47,.036,.39)+.66*stone
column = fire(.82)*env((0,.24),(.14,1),(.53,.92),(2.5,0))
save('slam',(1.22*burst+.53*delay(burst,.063)+.32*delay(burst,.174),1.13*column,
     .31*fall(92,44,.21,.82)+.33*air(48,148,.91)),-17,True)
clock(.3)
save('dodge',(.72*sample('cloth1',0,1.35,280,7700,.18),.13*delay(sample('impactMetal_light_000',0,1,800,5900,.03),.056),
     air(350,2900,.25)*np.exp(-((t-.081)/.053)**2)),-27)
for i,rate in enumerate([.75,.88]):
    save(f'hurt_{i+1}',(.68*sample('impactPlate_heavy_000',0,rate,140,2950,.071),
         .56*sample('impactMetal_light_000',0,rate,300,3600,.046),.37*fall(191,79,.025,.055)),-22,True)

clock(2)
def drum(f):
    return .7*fall(f*2.25,f,.018,.154)+.24*air(180,2700,.039)+.18*oscillate(f*1.59)*np.exp(-t/.1)
def bell(f):
    return (1-np.exp(-t/.004))*sum(w*oscillate(f*r)*np.exp(-t/d) for r,w,d in
        [(1,.36,.68),(1.006,.22,.7),(2.73,.14,.35),(4.18,.083,.16),(6.29,.039,.08)])
save('win',(drum(86)+.62*delay(drum(108),.173),delay(drum(87),.39),delay(bell(529),.39)),-22)
save('lose',(drum(71),.55*bell(149),.35*fall(190,49,.48,.72)+.35*fire(.59)),-23)

# 突進斬り・道の炎・打ち上げ・空中斬り・飛びかかり（前の18音の乱数を変えないよう、最後に作る）
def sweep(peak,width,freq,bend,high=6200):
    q = (t-peak)/width
    hz = np.maximum(40,freq*(1+bend*np.tanh(q)))
    return np.exp(-.5*q*q)*(air(150,1550,3)+.5*air(1750,high,3)+.3*oscillate(hz))
clock(.7)
steel = sample('knifeSlice',.175,.92,750,8300,.16)
save('dash',(sweep(.27,.085,420,-.5)+.4*sweep(.15,.05,210,.4),.55*delay(steel,.2)+.3*delay(sample('knifeSlice2',.19,.8,700,7900,.2),.25),
     .5*fire(3)*env((0,0),(.12,.3),(.27,1),(.45,.5),(.7,0))),-22.5)
clock(.8)
pops = sum(w*delay(air(160,3900,.05)+.8*fall(190,58,.03,.09),u) for w,u in [(1,0),(.85,.045),(.8,.088),(.7,.13),(.62,.172),(.5,.21)])
save('blaze',(pops,1.25*fire(.32)*env((0,.5),(.2,1),(.45,.5),(.8,0)),.4*fall(96,45,.1,.25)),-20.5,True)
clock(.9)
steel = sample('knifeSlice2',.19,1.1,700,8600,.22)
save('rise',(sweep(.27,.09,330,.55)+.45*sweep(.42,.13,620,.3),.6*delay(steel,.2)+.1*env((0,0),(.25,1),(.9,0))*oscillate(1180+420*np.tanh((t-.3)/.12)),
     .8*fire(3)*env((0,0),(.2,.15),(.27,1),(.5,.55),(.9,0))+.5*delay(fall(150,52,.03,.11),.235)),-21.5)
clock(1)
steel = sample('knifeSlice',.175,1,750,8300,.12)
save('air',(sweep(.19,.075,300,-.4)+1.15*sweep(.53,.075,430,-.55),.5*delay(steel,.13)+.6*delay(steel,.47),
     .45*fire(3)*env((0,0),(.2,.8),(.36,.3),(.56,1),(.7,.3),(1,0))),-22.5)
clock(1.1)
strain = env((0,0),(.05,.5),(.4,1),(.46,0),(1.1,0))
creak = strain*band(np.sign(oscillate(31+38*t))*.5+air(180,900,3),140,1400)
save('leap',(.8*creak,1.1*sweep(.56,.085,260,-.35,3600)+.3*delay(sample('cloth1',0,1,280,7700,.2),.47),
     .8*delay(fall(140,50,.03,.07)+.4*air(120,1500,.06),.98)),-24)

# 大型の構え・大振り（これも最後に足す）
for i,rate in enumerate((.78,.70)):
    clock(.4)
    save(f'guard_{i+1}',(.9*sample('impactPlate_heavy_000',0,rate,90,2600,.09)+.4*air(300,2400,.02),.8*sample('impactMetal_light_000',0,rate*1.05,500,5200,.11)+.16*fall(1650*rate,1500*rate,.05,.10),
         .7*fall(150,66,.02,.07)),-21,True)
clock(.9)
shards = sum(w*delay(sample('impactMetal_light_000',0,r,600,6200,.10),u) for w,r,u in [(.8,.82,0),(.5,1.05,.07),(.36,1.3,.13),(.24,1.55,.21)])
save('breach',(1.1*sample('impactPlate_heavy_000',0,.62,70,3600,.16)+.7*sample('impactPunch_heavy_000',.018,.8,50,2400,.16),shards,
     .9*fall(170,40,.05,.24)+.5*air(90,1400,.14)),-19,True)
clock(1.3)
strain = env((0,0),(.12,.55),(.55,.7),(.98,1),(1.06,0),(1.3,0))
rasp = np.sign(oscillate(34+15*t+5*np.sin(21*t)))*.5+air(140,800,3)
save('roar',(strain*(band(rasp,90,420)+.7*band(rasp,520,1050)),1.3*sweep(1.14,.07,170,-.4,2600),
     .35*strain*air(700,2600,3)),-22.5)
clock(1.3)
rubble = np.zeros_like(t)
for u in rng.uniform(.05,.8,46):
    rubble += rng.uniform(.1,.5)*np.exp(-u*2.6)*delay(air(300,3600,.018),u)
save('pound',(1.15*sample('impactPlate_heavy_000',0,.5,45,2600,.22)+.9*sample('impactPunch_heavy_000',.018,.66,40,1900,.2),.8*rubble+.5*air(160,1500,.2),
     1.1*fall(120,31,.07,.42)),-18,True)

# 骸大将（これも最後に足す）
clock(2.6)
def temple(f,d):
    return (1-np.exp(-t/.003))*sum(w*oscillate(f*r)*np.exp(-t/(d*k)) for r,w,k in
        [(1,.42,1),(1.008,.30,.95),(2.02,.20,.6),(2.76,.18,.42),(3.94,.10,.28),(5.43,.06,.16)])
save('knell',(.95*drum(58)+.55*delay(drum(64),.95)+.75*delay(drum(54),1.25),.85*temple(98,1.1),
     .5*fall(70,34,.2,.7)+.14*air(50,240,3)*env((0,0),(1.2,.5),(2.4,1),(2.6,0))),-19,True)
clock(2)
throat = env((0,0),(.10,.35),(.30,1),(1.2,.85),(1.6,.4),(1.95,0),(2,0))
pitch = env((0,52),(.3,84),(1.1,72),(2,40))*(1+.05*oscillate(6.5))+6*band(rng.normal(size=len(t)),3,30)
growl = np.sign(oscillate(pitch))*.45+.4*oscillate(pitch*.5)+air(140,900,4)*.8
save('howl',(throat*(band(growl,80,380)+.9*band(growl,480,980)+.45*band(growl,1500,2500)),throat*(.5*fire(3)+.35*air(900,3200,4)),
     throat*(.5*oscillate(41)+.35*air(40,150,4))),-18)
for i,rate in enumerate((.72,.62)):
    clock(.8)
    steel = sample('knifeSlice2',.19,rate*1.15,500,6800,.22)
    save(f'gale_{i+1}',(1.2*sweep(.16,.075,170*rate*1.3,-.45,4200)+.5*sweep(.30,.10,120,-.3,2400),.6*delay(steel,.10),
         .55*fire(2)*env((0,0),(.15,1),(.4,.5),(.8,0))),-20)
clock(1.1)
moan = oscillate(310+70*np.sin(2*np.pi*2.6*t)-90*t)+.6*oscillate(468+95*np.sin(2*np.pi*2.1*t+1)-130*t)
save('ghost',(sum(w*delay(air(240,4200,.05)+.6*fall(170,60,.03,.09),u) for w,u in [(.9,0),(.85,.10),(.75,.20),(.65,.31),(.5,.43),(.36,.56)]),
     fire(.5)*env((0,.4),(.2,1),(.7,.5),(1.1,0)),.34*moan*env((0,0),(.2,1),(.7,.6),(1.1,0))),-20.5)
clock(1.4)
plates = sum(w*delay(sample('impactMetal_light_000',0,r,420,5200,.11)+.5*sample('impactPlate_heavy_000',0,r*.9,120,2600,.08),u) for w,r,u in
    [(.9,.62,0),(.5,.9,.09),(.62,.7,.21),(.36,1.1,.30),(.42,.8,.47),(.22,1.2,.60),(.16,.95,.78)])
save('fall',(.9*sample('impactPunch_heavy_000',.018,.6,40,1800,.2)+.35*air(160,1400,.18),plates,.95*fall(110,34,.06,.32)),-19,True)

if not config:
    (root/'editor').mkdir(exist_ok=True)
    stems = np.concatenate(layers)*.5
    assert max(abs(stems))<.95
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i','-',
            '-c:a','libmp3lame','-b:a','160k',str(root/'editor/layers.mp3')],
            input=stems.astype('<f4').tobytes(),check=True)
