"""ダメージを与えた音に重ねる、爽快感の音。zip=当てるたび、zoom=倒した時、rush=まとめて倒した時。当たった所が二段三段に破裂して、かけらが吹き飛ぶ。
もとの当たりの出だしを消さないよう、少しおくれて立ち上がる。引数なしで全6音、名前を並べるとその分だけ"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import synth
from synth import *

# 種、長さ、音量、高さ
sounds = {
    'zip_1': (1007, .38, -15, 1.), 'zip_2': (1008, .38, -15, .9), 'zip_3': (1009, .38, -15, 1.12),
    'zoom_1': (1010, .95, -10.5, 1.), 'zoom_2': (1011, .95, -10.5, .88), 'rush': (1012, 1.9, -8, 1.),
}


def sweep(t, path, width=.55):
    """高さが動く風。path は (秒, Hz)。いくつもの帯の風を、動く山でつなぐ"""
    hz = np.exp(np.interp(t, [a for a, _ in path], [np.log(f) for _, f in path])); out = np.zeros_like(t)
    for f in np.geomspace(90, 9000, 20):
        out += unit(band(white(t), f * .8, f * 1.25)) * np.exp(-(np.log(hz / f) / width) ** 2)
    return unit(out)


def sub(t, top, low, slide, tau, at, k=3.):
    """落ちる低音。倍音を足して、小さいスピーカーでも太く感じさせる"""
    return drive(drop(t, top, low, slide, tau, at, .004), k)


def pop(t, kind, p):
    def crack(at, k, size):
        return k*(1.1*drive(burst(t, 260*p, 2100*p, .016*size, at, .0004), 3) + 1.25*burst(t, 1300*p, 4800, .007*size**.5, at, .0002) + .7*sub(t, 260*p, 92*p, .018*size, .035*size, at))
    if kind == 'zip':
        return crack(.026, 1, 1) + crack(.064, .55, .8) + .35*grains(t, 12, .07, .22, 500*p, 2600*p, .004, 2), 1., .2, 4200, .18
    if kind == 'zoom':
        x = crack(.03, 1.1, 2.1) + crack(.085, .75, 1.5) + crack(.15, .5, 1.2) + crack(.235, .3, 1.)
        x += .6*sub(t, 200*p, 60*p, .05, .15, .032) + .55*grains(t, 46, .09, .62, 380*p, 3000*p, .006, 2.4)
        return x + .35*sweep(t, ((.03, 2600), (.45, 420))) * shape(t, (.03, 0), (.05, 1), (.5, 0)), 1.6, .5, 3600, .27
    x = sum(crack(a, k, z) for a, k, z in ((.03, 1, 2.8), (.10, .85, 2.3), (.18, .75, 2.1), (.275, .6, 1.9), (.39, .42, 1.6), (.53, .26, 1.4)))
    x += 1.*sub(t, 180, 46, .08, .36, .035) + .6*grains(t, 110, .15, 1.35, 300, 2800, .008, 2.4)
    return x + .55*sweep(t, ((.03, 3000), (1., 260))) * shape(t, (.03, 0), (.08, 1), (.4, .4), (1.2, 0)), 2.5, 1.1, 3200, .36


def make(name):
    k, sec, loud, p = sounds[name]; synth.seed(k); t = clock(sec)
    x, size, length, dark, wet = pop(t, name.split('_')[0], p)
    x = eq(x, ('high', 42, .7), ('bell', 300, .8, -2), ('highshelf', 6500, .7, -5))
    x = eq(x, ('bell', 290, 1., -4), ('bell', 1700, .8, 2.5), ('highshelf', 3000, .7, -4))   # こもりを削り、はじける所を前へ。高い響きを残すとシンバルに聞こえる
    save(name, room(x, size, length, dark, wet), loud, fade=.06)


if __name__ == '__main__':
    for n in sys.argv[1:] or sounds: make(n)
