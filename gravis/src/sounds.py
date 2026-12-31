"""Original nonmusical procedural effects; seconds match the action timelines."""
import numpy as np, wave
from pathlib import Path
rate=32000
rng=np.random.default_rng(138)
def effect(name,seconds,impact):
 t=np.arange(round(rate*seconds))/rate
 signal=np.zeros(len(t))
 def noise(center,width):
  hz=np.fft.rfftfreq(len(t),1/rate)
  n=np.fft.irfft(np.fft.rfft(rng.normal(size=len(t)))*np.exp(-.5*((hz-center)/width)**2),n=len(t))
  return n/n.std()
 def hit(at,decay,attack=.004):
  u=np.maximum(0,t-at);return (1-np.exp(-u/attack))*np.exp(-u/decay)
 def wind(at,w):
  return np.exp(-((t-at)/w)**2)
 p=np.maximum(0,t-impact)
 def thud(at,g,d):
  u=np.maximum(0,t-at)
  return g*((np.sin(2*np.pi*(47*u+4.5*(1-np.exp(-u*31))))+.43*noise(115,59))*hit(at,d,.002)+.29*noise(1650,1500)*hit(at,.026,.001))
 if name=='Gravity':
  signal+=thud(98/240,.34,.09)+thud(.996,.27,.12)
  signal+=noise(93,32)*(.13*wind(.96,.28)+.28*wind(1.61,.505))*(1+.19*np.sin(31*t))
  signal+=noise(640,220)*.085*wind(1.45,.306)+noise(1940,705)*.049*wind(1.63,.18)
  signal+=thud(1.59,.59,.14)+thud(impact,.54,.14)
  for at in rng.uniform(.74,1.57,27):signal+=.09*noise(960,660)*hit(at,.025)
  for at in rng.uniform(2.215,2.75,34):signal+=rng.uniform(.045,.21)*noise(1400,1290)*hit(at,.016,.001)
 if name=='Shockwave':
  signal+=noise(400,230)*.14*wind(.278,.137)+noise(1270,720)*.18*wind(.48,.045)
  signal+=thud(impact,1.14,.147)+noise(2680,1760)*.33*hit(impact,.057)+noise(205,144)*.26*hit(impact,.204)
 if name=='Dash':
  signal+=thud(.325,.6,.078)+thud(.375,.32,.034)+thud(impact,.83,.095)
  signal+=noise(226,153)*.33*wind(.422,.104)+noise(1240,801)*.14*wind(.394,.078)
  signal+=noise(1600,1150)*.14*hit(impact,.089)+thud(.625,.25,.06)
 if name=='HeroLanding':
  signal+=thud(.35,.58,.082)+noise(440,335)*.18*wind(.42,.088)
  signal+=noise(690,530)*.22*wind(1.068,.106)+noise(127,75)*.15*wind(1.058,.078)
  signal+=thud(impact,1.19,.22)+thud(286/240,.47,.116)+noise(1460,1220)*.28*hit(impact,.09)
  for at in rng.uniform(1.16,1.84,44):signal+=rng.uniform(.018,.145)*noise(2100,1330)*hit(at,.018,.001)
 for delay,g in [(.075,.14),(.139,.09),(.242,.064)]:
  k=int(delay*rate);signal[k:]+=signal[:-k]*g
 signal=np.tanh(signal*1.28)*np.clip((seconds-t)*9,0,1)*np.clip(t*20,0,1)
 with wave.open(str(Path(__file__).parent/(name+'.wav')),'wb') as f:
  f.setparams((1,2,rate,0,'NONE','NONE'));f.writeframes((signal*23000).astype('<i2').tobytes())
for args in [('Gravity',3,487/240),('Shockwave',1.2,.55),('Dash',1.2,.525),('HeroLanding',2.3,266/240)]:effect(*args)
