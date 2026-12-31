"""Generate one full-wall finish per shop. Run with Python + numpy + Pillow."""
from pathlib import Path
import numpy as np
from PIL import Image

out = Path(__file__).parent / 'textures'
w, h = 1024, 512
y, x = np.mgrid[0:h, 0:w]
rng = np.random.default_rng(481)

def noise(a, b):
    return np.asarray(Image.fromarray(rng.standard_normal((b,a)).astype('f')).resize((w,h), Image.Resampling.BICUBIC))

def save(name, data):
    Image.fromarray(np.clip(data,0,255).astype('uint8')).save(out / (name+'.png'))

for name, rgb, height, base, canopy in [
    ('ivory_render', [233,230,220], 3.8, .35, 2.875),
    ('charcoal_render', [99,93,86], 3.6, 0, 3.565)
]:
    z = height * (1-y/(h-1))
    foot = np.maximum(0,z-base)
    drip = np.maximum(0,canopy-z)
    # Irregular rain wash, splashback at foundation and shadow under flashings
    weather = (16+4*noise(42,6))*np.exp(-foot*5)+22*np.exp(-foot*38)
    weather += (13+3*noise(60,3))*np.exp(-drip*6)+16*np.exp(-drip*28)
    weather += np.maximum(0,noise(190,4)-.7)*6*np.exp(-drip*2.3)
    weather += 12*np.exp(-np.minimum(x,w-1-x)/7)
    grain = noise(w,h)
    sand = noise(470,280)
    tone = 2*noise(10,6)+1.8*noise(40,23)+1.4*noise(100,60)+3*sand+4*grain-weather
    save(name, np.array(rgb)+tone[:,:,None])
    dy, dx = np.gradient(.12*grain+.11*sand+.09*noise(132,81))
    n = np.stack([-dx,dy,np.ones_like(dx)],axis=2)
    save(name+'_normal',127.5+127.5*n/np.linalg.norm(n,axis=2,keepdims=True))
