"""Python 3 + numpy scipy pyloudnorm, ffmpeg (libmp3lame), curl."""
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
import pyloudnorm as pyln

root = Path(__file__).resolve().parent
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

def sample(name,offset,speed,lo,hi,decay):
    pack = 'impact-sounds' if name.startswith('impact') else 'rpg-audio'
    with TemporaryDirectory() as folder:
        path = Path(folder)/(name+'.ogg')
        sp.run(['curl','-fsSL','--retry','3',base+pack+'/Audio/'+path.name,'-o',str(path)],check=True)
        raw = decode(path)
    y = np.interp((offset+t*speed)*sr,np.arange(len(raw)),raw,right=0)
    return unit(band(y,lo,hi)*np.exp(-t/decay))

def fall(top,bottom,sweep,decay):
    phase = 2*np.pi*(bottom*t+(top-bottom)*sweep*(1-np.exp(-t/sweep)))
    return (np.sin(phase)+.24*np.sin(phase*2))*np.exp(-t/decay)

def air(lo,hi,decay):
    return unit(band(rng.normal(size=len(t)),lo,hi)*np.exp(-t/decay))

edge = sample('knifeSlice2',.012,1.14,560,7200,.043)
steel = sample('impactMetal_light_000',0,1.21,1100,6900,.036)
snap = sample('impactPunch_medium_001',.016,1.16,160,4300,.063)
body = sample('impactPunch_heavy_000',.019,.94,65,2400,.09)
ring = sum(np.sin(2*np.pi*f*t)*np.exp(-t/d) for f,d in [(1710,.054),(2733,.037),(4110,.019)])
crack = air(640,3500,.009)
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

a = blade(1.26,.068)+.43*edge+.16*steel+.34*snap+.25*fall(360,105,.018,.042)+.061*ring+.075*np.sin(2*np.pi*(2120*t+12*(1-np.exp(-t/.038))))*np.exp(-t/.102)+.29*crack
b = blade(.95,.052)+.45*edge+.12*steel+.49*body+.36*snap+.47*fall(243,74,.022,.060)+.38*crack
flame = air(140,1150,.14)*(1-np.exp(-t/.036))*(1+.24*np.sin(2*np.pi*32*t))
sparks = sum(air(1800,5500,1)*np.exp(-abs(t-u)/.0016) for u in [.042,.068,.11,.134,.18])
c = blade(.84,.024)+.52*edge+.32*snap+.26*fall(310,83,.026,.071)+.83*flame+.21*sparks+.33*crack

def loud(x):
    return meter.integrated_loudness(np.pad(x,(0,sr//5)))

for letter,y in zip('abc',[a,b,c]):
    y = np.tanh(1.85*band(y,42,9700))*np.minimum(t/.00032,1)*np.clip((.3-t)/.023,0,1)
    y *= 10**((-20-loud(y))/20)
    path = root/f'hit_{letter}.mp3'
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i','-',
            '-c:a','libmp3lame','-b:a','160k','-write_xing','1',str(path)],input=y.astype('<f4').tobytes(),check=True)
    x = decode(path)
    onset = np.flatnonzero(abs(x)>.01)[0]*1000/sr
    peak = 20*np.log10(max(abs(resample_poly(x,4,1))))
    print(letter,len(x),path.stat().st_size,round(loud(x),2),round(onset,2),round(peak,2))
    assert peak < -1 and onset <= 10 and max(abs(y)) < 1
