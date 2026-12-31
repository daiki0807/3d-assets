"""Seamless concrete and full-pane glass for the street. Python + NumPy + Pillow."""
from pathlib import Path
import numpy as np
from PIL import Image

out = Path(__file__).parent / "textures"
rng = np.random.default_rng(230)
def save(name, values):
    Image.fromarray(np.clip(values, 0, 255).astype('uint8')).save(out / (name+'.png'))

def noise(width, height):
    grid = rng.standard_normal((height, width)).astype('f')
    sheet = Image.fromarray(np.tile(grid, (3, 3))).resize((1536, 1536), Image.Resampling.BICUBIC)
    return np.array(sheet)[512:1024,512:1024]

sand = noise(512,512)
pores = np.maximum(0, -noise(300,300)-1.45)
tone = 4*noise(7,7)+3*noise(22,22)+3*noise(95,8)+3*noise(75,75)+5*sand-24*pores
save('cast_cement', np.array([182,181,176])+tone[:,:,None])
height = .085*sand-.32*pores
dx, dy = [np.roll(height,1,i)-np.roll(height,-1,i) for i in (1,0)]
normal = np.stack([dx,-dy,np.ones_like(dx)], axis=2)
save('cast_cement_n',127.5+127.5*normal/np.linalg.norm(normal,axis=2,keepdims=True))

# A cool upper reflection and a darker street at eye level.
v,u = np.mgrid[0:1:128j,0:1:256j]
sky = 1/(1+np.exp(18*(v-.48)))
light = 15*np.exp(-((v-.85)/.15)**2)+14*np.exp(-((u+.26*v-.43)/.09)**2)
edge = np.minimum.reduce((u,v,1-u,1-v))
save('street_glass', [32,46,56]+sky[:,:,None]*[46,65,78]+(light-24*np.exp(-edge*50))[:,:,None])
