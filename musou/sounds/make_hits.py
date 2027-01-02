"""当たった音（flesh・maul）と、大型の構えにはじかれた音（guard）。大口径がえぐる、低い破裂。引数なしで全8音、名前を並べるとその分だけ。Codex が作成"""
import sys
import numpy as np
import synth
from synth import burst, clock, drive, drop, eq, room, save, shape

# 長さ・音量・個体ごとの高さ
spec = {
    'flesh': ((.36, .39, .35), -10, (1., .89, 1.12)),
    'maul':  ((.61, .66), -7.5, (.88, .78)),
    'guard': ((.56, .52, .62), -8, (1., 1.13, .91)),
}
sounds = {}
for kind, (lengths, loud, pitches) in spec.items():
    for i, (sec, pitch) in enumerate(zip(lengths, pitches), 1):
        sounds[f'{kind}_{i}'] = (617 + len(sounds), kind, sec, loud, pitch)


def mass(t, p, top, base, slide, length, at=0):
    # 低音と不規則な胴鳴りを一緒に歪ませ、小さいスピーカーにも芯を残す
    x = drop(t, top*p, base*p, slide, length, at, .0012)
    x += 1.35*burst(t, 115*p, 470*p, length*.82, at, .002, 2)
    return drive(x, 2.25)


def splatter(t, start, span, count, p):
    # 小さな空洞が次々つぶれる。粒ごとに高さと長さを変える
    rand = synth.rng.uniform
    x = np.zeros_like(t)
    for u in np.sort(rand(0, 1, count)):
        at = start + span*u
        f = rand(430, 1180)*p
        d = rand(.002, .006)
        pop = drop(t, f*1.8, f*.39, d*.55, d, at, .00025)
        pop += 1.4*burst(t, f*.65, f*2.4, d, at)
        x += rand(.45, 1)*np.exp(-1.65*u)*pop
    return drive(x, 1.65)


def rupture(t, p, k, guard):
    x = mass(t, p, 188, 61, .022, .056*k)
    x += 1.22*drive(burst(t, 165, 1420, .023*k, 0, .0002), 3.1)
    at = synth.rng.uniform(.017, .026)*k
    x += .88*mass(t, p, 325, 69, .009, .032*k, at)
    x += .87*drive(burst(t, 280, 2220, .018*k, at), 2.7)
    # 破裂のあと、間を空けて塊が二度散る
    if not guard:
        for a, g in ((.087, .65), (.158, .34), (.218, .16)):
            b = (a + synth.rng.uniform(-.009, .009))*k
            x += g*(splatter(t, b, .047*k, 9, p) +
                    drive(burst(t, 150, 920, .012, b), 2.4))
    return x


def make(name):
    seed, kind, sec, loud, p = sounds[name]
    synth.seed(seed)
    t = clock(sec)
    guard = kind == 'guard'
    k = {'flesh': 1., 'maul': 1.55, 'guard': 1.12}[kind]
    x = rupture(t, p, k, guard)
    x += 1.45*drive(burst(t, 2050, 5750, .0036, 0, .00012, 2), 2.2)
    if guard:
        # 腕で止まり、押し返す。破片の代わりに短く重い二打目
        a = synth.rng.uniform(.036, .053)
        x *= shape(t, (a*.63, 1), (a, .16))
        x += 1.25*mass(t, p, 228, 96, .019, .047, a)
        x += 1.18*drive(burst(t, 175, 850, .025, a, .0003, 2), 2.7)
        x += .62*burst(t, 450, 1610, .022, a+.009)
        x += .48*drive(burst(t, 130, 660, .035, .112), 2)
    elif kind == 'maul':
        for a in (.008, .019, .031):
            x += .68*drive(burst(t, 260, 1940, .012, a), 2.6)
        x += .59*mass(t, p, 174, 72, .028, .067, .012)
    x = eq(x, ('high', 48, .7), ('low', 6700, .7))
    if kind == 'maul':
        x = eq(x, ('lowshelf', 132, .7, -4), ('bell', 310, .85, 3))
    save(name, room(x, .62, .19*k, 1550, .092, .32), loud, fade=.04)


if __name__ == '__main__':
    names = [s.removesuffix('.mp3') for s in sys.argv[1:]] or list(sounds)
    unknown = set(names) - sounds.keys()
    if unknown:
        sys.exit('未登録の音 ' + ', '.join(sorted(unknown)))
    for name in names:
        make(name)
