"""拳の音。当たった音（fist）・拳を振る音（punch）・大型の構えが崩れる音（breach）。拳がめりこみ、奥で骨と肉がつぶれる。引数なしで全6音、名前を並べるとその分だけ。Codex が作成"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import synth
from synth import band, burst, clock, drive, eq, room, save, shape, unit, white
from make_hits import splatter

# 種、種類、長さ、音量、高さ
sounds = {
    'fist_1':  (801, 'fist', .55, -7.5, 1.),
    'fist_2':  (802, 'fist', .55, -7.5, .86),
    'fist_3':  (803, 'fist', .55, -7.5, 1.13),
    'punch_1': (804, 'punch', .42, -17, 1.),
    'punch_2': (805, 'punch', .42, -17, .85),
    'breach':  (808, 'breach', 1.3, -7, .82),
}


def pressure(t, p, at, length, rise=.001):
    # えぐる破裂の胴。低域も乱流にして、二つの帯域を一緒に歪ませる。
    x = burst(t, 57*p, 155*p, length, at, rise, 2)
    x += .83*burst(t, 138*p, 465*p, length*.8, at, rise, 2)
    return drive(x, 4.2)


def wind(t, p):
    u = t-.085
    env = np.exp(-(u/np.where(u<0, .039, .042))**2)
    x = drive(unit(band(white(t), 58*p, 205*p, 2)), 3.4)
    x += .69*unit(band(white(t), 190*p, 680*p, 2))
    env *= 1 + .38*np.exp(-(u/.008)**2)
    return env*x*shape(t, (0,0), (.025,1)) + .19*burst(t, 78, 310, .055, .092, .029)


def fragments(t, body, cracks, lo, hi, target):
    # 崩れる瞬間にだけ鳴る不規則な粒。残響には送らない。
    env = np.zeros_like(t)
    for at, gain in cracks:
        for _ in range(5):
            start = at + synth.rng.uniform(0, .018)
            env += gain*synth.decay(t, synth.rng.uniform(.002, .006), .0003, start)
    chips = env*band(white(t), lo, hi, 2)
    # 元の低い胴の強さ（60〜300ミリ秒）に合わせる。
    span = slice(int(.06*synth.SR), int(.3*synth.SR))
    window = np.hanning(len(t[span]))
    freq = np.fft.rfftfreq(len(window), 1/synth.SR)
    power = np.linalg.norm(np.fft.rfft(body[span].mean(axis=1)*window))
    high = np.linalg.norm(np.fft.rfft(chips[span]*window)[freq > 2000])
    return chips*synth.db(target)*power/(high+1e-12)


def impact(t, p, big):
    rand = synth.rng.uniform
    k = (1.65 if big else 1.)*rand(.93,1.08)
    x = pressure(t, p, 0, .049*k)
    x += drive(burst(t, 172, 1370, .021*k, 0, .0002), 3.1)
    cracks = []
    # 拳が沈んでから、奥で小さな空洞が続けてつぶれる。
    a = .029*k
    x *= shape(t, (a*.46,1), (a,.28))
    x += 1.32*pressure(t, p, a, .039*k)
    x += 1.15*splatter(t, a-.006, .045*k, 17, p)
    x += .54*splatter(t, .091*k, .036*k, 8, .69*p)
    if big:
        # 支えが抜け、大きな塊から順に落ちる。
        for a, g in ((.19,1.1),(.34,.84),(.51,.61),(.67,.39),(.81,.24),(.98,.12)):
            a += rand(-.027,.027)
            cracks.append((a, g))
            x += g*pressure(t,p,a,.064)
            x += g*splatter(t,a,.117,22,.78*p)
            x += .8*g*splatter(t,a+.013,.05,13,.59*p)
    # 最初の破裂だけ中域を開き、後続の崩れは低く残す。
    edge = band(x, 610, 1420, 2)*shape(t, (.021,1), (.051,0))
    x = eq(x, ('high',45,.71), ('bell',295,.83,2.3), *[('low',960,.71)]*3)
    y = room(x, .93, .47 if big else .21, 740, .057, .28)
    y += 1.55*edge[:,None]
    # 短い接触音は残響に送らない。
    tip = drive(burst(t, 1650, 4720, .0034, 0, .00011, 2), 2.4)
    tip *= shape(t, (.006,1), (.010,0))
    snap = burst(t, 1000, 4000, .009, 0, .00012, 2)
    tip += 1.65*snap*shape(t, (.008,1), (.012,0))
    grit = burst(t, 600, 2500, .047, .011, .001, 2)
    grit *= shape(t, (.021,1), (.026,.24), (.031,1), (.061,.72), (.072,0))
    y += 1.8*grit[:,None]
    cracks.extend([(.09*k,1), (.116*k,.68), (.143*k,.34)])
    y += fragments(t, y, cracks, 600, 2500, -22)[:,None]
    return y + 1.72*tip[:,None]


def make(name):
    seed, kind, sec, loud, p = sounds[name]
    synth.seed(seed)
    t = clock(sec)
    x = wind(t, p) if kind == 'punch' else impact(t, p, kind == 'breach')
    save(name, x, loud, fade=.045)


if __name__ == '__main__':
    names = sys.argv[1:] or list(sounds)
    unknown = set(names)-sounds.keys()
    if unknown:
        sys.exit('未登録の音 ' + ', '.join(sorted(unknown)))
    for name in names:
        make(name)
