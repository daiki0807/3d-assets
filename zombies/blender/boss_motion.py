"""骸大将の動き（14種）。部品の意味は zombie_motion.py と同じ。右手（+X 側）に大太刀を持つ。

刀の向き: 腕を前へ上げた角度（af + ae）が 90 で刀は真上を向き、手首 aw を 90 にすると腕とまっすぐになる。at は腕のまわりのひねり。
前へ進む分はゲームの側で動かす（跳ぶ高さは動きに入っている）。当たる時刻は HITS。"""
import numpy as np

HITS = {'Sweep': (.90, 1.10), 'Back': (.50, .68), 'Cleave': 1.20, 'Vault': 1.20}


def clips(frames, both_):
    left = dict(afL=14, abL=20, arL=0, aeL=34, atL=40, ahL=10)
    base = dict(hx=0, hy=-.055, hz=0, hp=5, hw=-10, hr=0, sp=6, sw=4, sr=0, cp=9, cw=8, cr=0, np=-14, nw=2, nr=3, jaw=5, fxL=-.07, fxR=.07, fyL=0, fyR=0, fzL=.14, fzR=-.16, fpL=0, fpR=0, fwL=4, fwR=34, ik=1, ground=0, afR=16, abR=20, arR=0, aeR=16, atR=24, ahR=0, awR=52, tfL=8, tfR=4, tkL=12, tkR=14, tbL=0, tbR=0, taL=0, taR=0) | left
    out = {}; sn = np.sin

    def breath(c, x, q):
        c['cp'] += 2.2 * sn(q); c['sp'] += 1.2 * sn(q - .5); c['hy'] += -.008 * (1 + sn(q)); c['np'] += -2.5 * sn(q - .6); c['nw'] += 4 * sn(q + 2); c['jaw'] += 3 * sn(q + 1); c['afR'] += 2 * sn(q - .8); c['awR'] += 2.5 * sn(q - 1.2); c['aeL'] += 5 * sn(q - 1); c['ahL'] += 6 * sn(2 * q)
    out['Idle'] = frames([(0, base), (3.6, {})], True, breath)

    def gait(T, stride, duty, lift, run):
        def over(c, x, q):
            for k, ph in (('L', 0.), ('R', .5)):
                t = (x / T + ph) % 1; on = t < duty; v = np.clip((t - duty) / (1 - duty), 0, 1); e = v * v * (3 - 2 * v); off = np.clip((t / duty - .72) / .28, 0, 1)
                c['fz' + k] = np.where(on, stride * (1 - 2 * t / duty), stride * (-1 + 2 * e)); c['fy' + k] = np.where(on, .05 * off ** 2, lift * sn(np.pi * v) ** 1.1 + .05 * (1 - v) ** 3); c['fp' + k] = np.where(on, 44 * off ** 2, 44 * (1 - v) ** 2 - 80 * v ** 3 * (1 - v)); c['fx' + k] *= .7
            a = 1.5 if run else 1.; c['hy'] += (-.05 if run else -.03) + (.034 if run else .020) * sn(2 * q + (.6 if run else 2.6)); c['hx'] += (.012 if run else .030) * -sn(q + .3); c['hw'] += 7 * a * -np.cos(q); c['cw'] += 11 * a * np.cos(q - .3); c['hr'] += 3 * sn(q + .5); c['sr'] += -5 * sn(q + .3); c['nw'] += -5 * np.cos(q); c['np'] += 2 * sn(2 * q + 1)
            c['afL'] += (26 if run else 14) * sn(q + 1.2); c['aeL'] += 8 * sn(2 * q); c['afR'] += (8 if run else 6) * sn(q + 1.2 + np.pi); c['awR'] += 4 * sn(2 * q + .6)
        return over
    # 刀を後ろへ引きずって歩く・走る
    drag = base | dict(afR=-18, abR=30, aeR=10, atR=176, awR=74, hw=0, cw=0, fwL=-4, fwR=16)
    out['Walk'] = frames([(0, drag), (1.5, {})], True, gait(1.5, .30, .62, .09, False)); out['Run'] = frames([(0, drag | dict(hp=16, sp=12, cp=14, np=-34, jaw=16, afR=-34, abR=36, awR=98, fwL=-2, fwR=6, aeL=60)), (.66, {})], True, gait(.66, .46, .44, .22, True))

    # 横なぎ。体をひねって刀を後ろへ回し（0.9秒まで）、前を大きく払う
    wind = dict(hw=26, sw=24, cw=42, nw=-62, hp=10, sp=8, cp=8, np=-10, hy=-.20, hz=-.06, fzL=.24, fzR=-.24, fxL=-.10, fxR=.12, fwR=50, afR=6, abR=78, aeR=14, atR=60, awR=104, afL=48, abL=10, aeL=70, jaw=12)
    out['Sweep'] = frames([(0, base), (.42, wind), (.80, dict(hw=30, cw=47, sw=27, hy=-.23, abR=82, awR=110, hz=-.09)), (.90, dict(hw=24, cw=36, sw=20, hz=-.02, nw=-50)), (.97, dict(hw=2, sw=2, cw=6, nw=-8, hy=-.20, hz=.08, fzL=.34, afR=36, abR=78, aeR=4, awR=94, afL=10, abL=40, aeL=40, jaw=26)), (1.04, dict(hw=-18, sw=-16, cw=-26, nw=26, afR=84, abR=60, awR=86)), (1.12, dict(hw=-28, sw=-24, cw=-42, nw=48, afR=104, abR=30, aeR=12, awR=80, afL=-22, abL=52)),
                             (1.26, dict(hw=-31, sw=-26, cw=-46, nw=56, afR=110, abR=22, aeR=20, hy=-.22)), (1.55, dict(jaw=10)), (2.05, base)])
    # 返しの二太刀目。横なぎの終わりの姿勢から始まり、逆へ払う
    end = base | wind | dict(hw=-31, sw=-26, cw=-46, nw=56, hz=.08, fzL=.34, afR=110, abR=22, aeR=20, awR=80, afL=-22, abL=52, aeL=40, hy=-.22)
    out['Back'] = frames([(0, end), (.36, dict(hw=-35, cw=-50, hy=-.25, aeR=30, jaw=22)), (.50, dict(hw=-26, sw=-20, cw=-34, nw=36, aeR=12)), (.57, dict(hw=-4, sw=-2, cw=0, nw=0, afR=78, abR=62, aeR=4, awR=86, hz=.14, fzR=-.10, jaw=30)), (.63, dict(hw=14, sw=14, cw=24, nw=-30, afR=34, abR=78)), (.72, dict(hw=26, sw=24, cw=42, nw=-54, afR=4, abR=84, aeR=10, awR=78)), (.86, dict(hw=29, sw=26, cw=46, nw=-60, hy=-.24)), (1.20, dict(jaw=10)), (1.75, base)])

    # 縦割り。両手で振りかぶってため（1.05秒まで）、1.20秒に地面を割る。刀が食いこんで 2.2秒まで抜けない
    over = both_(af=164, ab=6, ae=44, at=0, ah=0) | dict(abL=-4, arL=24, arR=10, awR=20, hp=-8, sp=-12, cp=-18, hw=0, sw=0, cw=0, np=10, nw=0, nr=0, hy=-.02, hz=-.10, fzL=.10, fzR=-.26, jaw=26)
    land = both_(af=92, ab=-3, ae=6, at=0) | dict(arL=20, arR=6, aeL=16, awR=58, hp=30, sp=20, cp=16, np=-44, hy=-.33, hz=.12, fzL=.44, fzR=-.30, fpR=28, jaw=36)
    out['Cleave'] = frames([(0, base), (.34, both_(af=70, ab=10, ae=60) | dict(awR=10, hp=12, sp=10, cp=10, hy=-.18, hw=0, cw=0, sw=0, nw=0, np=-20)), (.72, over), (1.05, dict(cp=-23, sp=-14, aeR=54, aeL=54, hy=.0, hz=-.14)), (1.13, both_(af=136, ae=14) | dict(awR=40, hp=14, sp=6, cp=2, np=-20, hy=-.14, hz=.02, fzL=.40)), (1.20, land), (1.30, dict(hy=-.36, hp=32, afR=89, afL=89)), (1.46, dict(hy=-.33, hp=30, afR=92, afL=92, jaw=18)),
                              (1.78, dict(hr=3, np=-32, sw=5)), (1.98, dict(hr=-3, sw=-5, jaw=28)), (2.20, dict(hr=0, sw=0)), (2.42, dict(hp=18, sp=14, cp=12, hy=-.20, afR=58, aeR=18, awR=60, afL=40, arL=0, arR=0, np=-22, fpR=8)), (2.85, base)])

    # 跳び斬り。沈んで（0.55秒まで）高く跳び、1.20秒に落ちながら斬り下ろす
    out['Vault'] = frames([(0, base), (.24, dict(hy=-.36, hz=-.06, hp=34, sp=18, cp=14, np=-52, hw=8, cw=14, afR=-30, abR=40, aeR=14, atR=150, awR=40, afL=34, aeL=60, fzL=.20, fzR=-.20, jaw=12)), (.50, dict(hy=-.44, hp=40, sp=22, np=-60, afR=-44, jaw=22)), (.58, dict(hy=-.02, hz=.04, hp=18, sp=6, cp=0, np=-26, hw=0, cw=0, afR=40, atR=30, abR=20, aeR=40, fpL=46, fpR=54, afL=80)),
                             (.68, over | dict(ik=0, hy=.70, hz=.10, hp=6, np=-10, tfL=66, tkL=92, tfR=12, tkR=74, taL=24, taR=40, tbL=6, tbR=6, fpL=0, fpR=0)), (.86, dict(hy=1.18, hp=-4, sp=-16, cp=-24, aeR=56, aeL=56, tfL=78, tkL=104, tfR=20, tkR=92)), (1.02, dict(hy=.90, hp=8, sp=-6, cp=-12, tfL=62, tkL=66, tfR=6, tkR=60)), (1.13, both_(af=130, ae=12) | dict(hy=.14, hp=24, sp=10, cp=6, awR=44, tfL=58, tkL=44, tfR=-6, tkR=40, np=-30)), (1.20, land | dict(ik=1, hy=-.44, hp=36)), (1.32, dict(hy=-.48, hp=38)), (1.52, dict(hy=-.42, hp=34, jaw=16)),
                             (1.95, dict(hy=-.38)), (2.20, dict(hp=18, sp=14, cp=12, hy=-.20, afR=58, aeR=18, awR=60, afL=40, arL=0, arR=0, np=-22, fpR=8)), (2.60, base)])

    # 咆哮。身をかがめ、両腕を広げて天にほえる
    out['Howl'] = frames([(0, base), (.40, both_(af=58, ab=-2, ae=70) | dict(arL=40, hp=26, sp=22, cp=24, np=4, hw=0, cw=0, nw=0, hy=-.24, awR=40, fxL=-.10, fxR=.10)), (.66, both_(af=6, ab=62, ae=34, ah=-10) | dict(arL=0, atL=-40, atR=10, awR=40, hp=-10, sp=-14, cp=-24, np=-28, hy=-.10, hz=-.05, jaw=46)), (.80, dict(cp=-27, np=-33)), (1.55, dict(cp=-25, np=-30, jaw=42)), (1.85, dict(jaw=20)), (2.25, base)], False, lambda c, x, q: [c.__setitem__(k, c[k] + a * sn(x * 62 + d) * ((x > .66) & (x < 1.7))) for k, a, d in (('nw', 2.2, 0), ('cw', 1.2, 1), ('ahL', 5, 2), ('jaw', 2.5, 3), ('awR', 2, 4))])

    # ここから3つは、怒った姿「骸鬼」だけが使う。背中のうではゲームの側（musou/js/oni.js）で動かす
    # 乱れ打ち。刀を後ろへ引き、背中のうで4本が順に地面をたたく（.85秒から .35秒おき）。最後に4本そろえて振り下ろし（2.60秒）、抜けなくなる（3.7秒まで）
    low = dict(hp=18, sp=14, cp=16, np=-38, hw=0, sw=0, cw=0, nw=0, hy=-.24, hz=.02, afR=-22, abR=44, aeR=14, atR=150, awR=64, afL=12, abL=40, aeL=58, fzL=.28, fzR=-.26, fxL=-.12, fxR=.12, jaw=26); keys = [(0, base), (.42, low | dict(hp=4, sp=-4, cp=-12, np=-18, hy=-.10, hz=-.08, jaw=42)), (.72, dict(cp=-16, sp=-7, jaw=46))]
    for i, t in enumerate((.85, 1.20, 1.55, 1.90)): k = 1 if i % 2 else -1; keys += [(t, low | dict(cw=-13 * k, sw=-6 * k, nw=12 * k, cr=5 * k, cp=24, hy=-.30)), (t + .17, dict(cw=6 * k, sw=3 * k, nw=-4 * k, cr=0, cp=9, hy=-.20))]
    out['Flurry'] = frames(keys + [(2.36, low | dict(hp=-4, sp=-10, cp=-20, np=-20, hy=-.03, hz=-.12, jaw=48)), (2.60, low | dict(hp=32, sp=22, cp=24, np=-50, hy=-.38, hz=.12, fzL=.42, fzR=-.32, jaw=34)), (2.72, dict(hy=-.41, hp=34)), (3.05, dict(hr=3, sw=5, hy=-.36, jaw=20)), (3.35, dict(hr=-3, sw=-6, jaw=34)), (3.62, dict(hr=0, sw=0, hp=26, cp=16)), (4.20, base)])
    # つかみ。身を引いて（.95秒まで）、上のうで2本を前へのばす。外すと 2.4秒までよろける
    out['Grab'] = frames([(0, base), (.40, low | dict(hp=4, sp=0, cp=-8, np=-14, cw=-10, hy=-.20, hz=-.14, jaw=30)), (.84, dict(cp=-15, sp=-6, hz=-.18, jaw=48)), (.97, low | dict(hp=26, sp=18, cp=18, np=-46, hy=-.28, hz=.16, fzL=.44, fzR=-.30)), (1.20, dict(hp=28)), (1.60, dict(hp=34, sp=22, hr=5, hy=-.34, np=-20, jaw=16)), (2.10, dict(hr=-4, hp=30)), (2.45, dict(hr=0, hp=18, cp=12)), (2.90, base)])
    # にぎりつぶし。つかんだ相手を顔の前へ持ち上げて（.45秒から）しめつけ、1.90秒に地面へたたきつける
    hold = low | dict(hp=-2, sp=-6, cp=-12, np=-2, hy=-.10, hz=-.06, jaw=44)
    out['Crush'] = frames([(0, low | dict(hp=28, sp=18, cp=18, np=-46, hy=-.28, hz=.16, fzL=.44, fzR=-.30)), (.45, hold), (1.00, dict(np=6, nw=10, jaw=30)), (1.35, dict(np=-6, nw=-10, jaw=48)), (1.68, dict(hp=-8, cp=-20, sp=-10, nw=0, hy=-.04)), (1.90, low | dict(hp=32, sp=20, cp=22, np=-46, hy=-.36, hz=.10)), (2.30, dict(hy=-.32, jaw=14)), (2.80, base)], False, lambda c, x, q: [c.__setitem__(k, c[k] + a * sn(x * 46 + d) * ((x > .5) & (x < 1.6))) for k, a, d in (('cw', 1.6, 0), ('nw', 2.5, 1), ('jaw', 3, 2))])

    # 崩れる。よろめいて片ひざをつき、刀を杖にして耐える
    knee = dict(hp=24, sp=22, cp=20, np=16, hw=10, cw=-8, hy=-.47, hz=-.05, fzL=.30, fzR=-.42, fxL=-.10, fxR=.08, fpR=62, fwR=10, afR=66, abR=8, aeR=34, atR=0, awR=96, afL=26, abL=14, aeL=30, jaw=20, nr=8)
    out['Break'] = frames([(0, base), (.10, both_(af=70, ab=52, ae=24) | dict(hp=-12, sp=-14, cp=-22, np=-24, hy=-.06, hz=-.12, jaw=40, awR=30)), (.34, dict(hp=-8, hz=-.24, fzR=-.42, hy=-.14, cw=18, np=0)), (.66, knee), (.78, dict(hy=-.50, np=24)), (1.4, dict(cp=23, hy=-.48)), (2.0, dict(cp=18, hy=-.50, np=18)), (2.5, dict(np=4, jaw=10)), (2.9, dict(hp=18, sp=14, cp=14, hy=-.24, fpR=14, afR=34, awR=70)), (3.3, base)])

    # 現れる。地面から刀がまっすぐ突き出し、体がせり上がって、刀を払って構える
    up = base | dict(ik=0, afR=168, abR=-2, aeR=6, atR=0, awR=86, afL=20, abL=10, aeL=30, hp=4, sp=4, cp=4, np=20, hw=0, cw=0, nw=0, tfL=2, tfR=2, tkL=6, tkR=6, taL=40, taR=40, jaw=0)
    out['Rise'] = frames([(0, up | dict(hy=-3.45)), (.55, dict(hy=-2.62)), (1.25, dict(hy=-2.52)), (1.45, dict(hy=-2.10)), (2.35, dict(hy=-.16, np=26, taL=10, taR=10)), (2.50, dict(ik=1, hy=-.10)), (3.0, dict(hy=-.07, np=22)), (3.25, dict(np=-8, jaw=12)), (3.50, dict(afR=120, abR=30, awR=70, cw=-10)), (3.66, dict(afR=14, abR=58, aeR=8, awR=74, cw=18, hp=12, hy=-.16, np=-18, jaw=30)), (3.90, dict(hy=-.18)), (4.4, base)])

    # 立ち往生。刀を突き立てて両ひざをつき、うなだれたまま動かなくなる
    last = dict(hp=10, sp=16, cp=18, np=30, hw=0, cw=0, hy=-.50, hz=.0, ik=0, ground=1, tfL=10, tkL=100, taL=42, tfR=2, tkR=94, taR=42, tbL=9, tbR=9, afR=74, abR=-2, aeR=46, atR=0, awR=112, afL=70, abL=-10, arL=34, aeL=54, nr=6, jaw=14)
    out['Death'] = frames([(0, base), (.12, both_(af=60, ab=56, ae=20) | dict(hp=-14, sp=-16, cp=-24, np=-34, hz=-.14, jaw=46, awR=30)), (.55, dict(hp=-6, hz=-.28, fzR=-.44, hy=-.12, cw=20, np=-20)), (1.0, dict(hp=14, sp=14, cp=12, hz=-.20, hy=-.22, cw=-10, np=-6, afR=60, abR=12, aeR=40, awR=90, afL=40, aeL=50)), (1.45, last | dict(ground=.6, np=6)), (1.60, dict(ground=1, np=20, sp=20)), (2.3, last), (3.2, dict(np=38, jaw=20))])
    return out


ONCE = {'Sweep', 'Back', 'Cleave', 'Vault', 'Howl', 'Break', 'Rise', 'Death', 'Flurry', 'Grab', 'Crush'}
