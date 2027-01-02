"""ボスにとどめを刺した音 felled.mp3 と、勝利の曲 triumph.mp3 を作る。

楽器の録音は VSCO 2: Community Edition（Versilian Studios、CC0 1.0）。曲と編集は自作。
用意するもの: Python 3、numpy scipy pyloudnorm、ffmpeg（libmp3lame）、curl。
    python3 make_music.py [録音を取っておくフォルダ]
"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from tempfile import mkdtemp
from urllib.parse import quote
import subprocess as sp, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
import pyloudnorm as pyln

root = Path(__file__).resolve().parent
store = Path(sys.argv[1] if len(sys.argv) > 1 else mkdtemp())
store.mkdir(parents=True, exist_ok=True)
BASE = 'https://raw.githubusercontent.com/sgossner/VSCO-2-CE/52ceb8232052f43e60090dbdccc6eff7d0252ac2/'
SR = 44100
rng = np.random.default_rng(56)

# ---- 録音 ----  音名は C3 = 60。{} に音名が入る
PC = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
midi = lambda name: PC[name[:-1]] + 12 * (int(name[-1]) + 2)
KIT = {
    'trumpet': ('Brass/Trumpet/sus/Sum_SHTrumpet_sus_{}_v3_rr1.wav', 'F2 A2 C3 D#3 G3 A#3 D4 F4 A4'),
    'horn': ('Brass/F Horn/sus/MOHorn_sus_{}_v3_1.wav', 'C1 D#1 G1 A#1 D2 F2 A2 C3'),
    'trombone': ('Brass/Tenor Trombone/sus/tenortbn_sus_{}_v3_1.wav', 'D#1 F1 A#1 D2 F2 C3'),
    'tuba': ('Brass/Tuba/sus/Tuba3_sus_{}_v3_rr1_Mid.wav', 'A#0 D#1 F1 A#1'),
    'violins': ('Strings/Violin Section/susVib/VlnEns_susVib_{}_v2.wav', 'D3 F#3 A3 C4 E4 G4 B4 D5'),
    'violas': ('Strings/Viola Section/susvib/ViolaEns_susvib_{}_v2_1.wav', 'C2 E2 G2 B2 D3 F3 A3'),
    'cellos': ('Strings/Cello Section/susvib/susvib_{}_v3_1.wav', 'C1 E1 G1 B1 D2 F2 A2'),
    'bass': ('Strings/Solo Contrabass/SusVib/BKCtbss_SusVib_{}_v3_rr1.wav', 'F#0 A#0 D1'),
    'bite': ('Strings/Cello Section/spic/spic_{}_v2_RR1.wav', 'C1 E1 G1 B1 D2 F2 A2'),
    'bite2': ('Strings/Viola Section/spic/Violas_spic_{}_v2_rr2.wav', 'C2 E2 G2 B2 D3 F3 A3'),
    'harp': ('Strings/Harp/KSHarp_{}_mf.wav', 'D2 F2 A2 C3 E3 G3 B3 D4 F4 A4'),
}
P1, P2 = 'VSCO 1 Percussion/', 'Percussion/Timpani/'
HITS = {
    'taiko': P1 + 'drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_ff_1.wav',
    'taiko2': P1 + 'drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_ff_2.wav',
    'rim': P1 + 'drums/other/ethnic/giant/sticks/EthnicLargeSticks_hit_fff_1.wav',
    'boom': P1 + 'drums/bass/bdrum_fff_1.wav',
    'boom2': P1 + 'drums/bass/bdrum_ff_1.wav',
    'gong': P1 + 'varMetal/Gong/gong_hit_ff.wav',
    'crash': P1 + 'varMetal/Cymbals/clash/crash_hit_fff_loose.wav',
    'crash2': P1 + 'varMetal/Cymbals/clash/crash_hit_fff_loose_2.wav',
    'swell': P1 + 'varMetal/Cymbals/susp/susp_hit_softmall_roll2_cresc.wav',
    **{f'timp{i}': P2 + f'Timpani{i}_Hit_v4_rr1_Sum.wav' for i in (2, 3, 4)},
    **{f'roll{i}': P2 + f'Rolls/Timpani{i}_Roll_v5_rr1_Sum.wav' for i in (2, 3)},
}

def fetch(path):
    out = store / path.replace('/', '__')
    if not out.exists():
        tmp = out.with_suffix('.part')
        sp.run(['curl', '-fsSL', '--retry', '3', BASE + quote(path), '-o', str(tmp)], check=True)
        tmp.rename(out)
    return out

@lru_cache(None)
def load(path):
    """左右つき。頭の無音を切り、鳴っている所の大きさをそろえる。戻り値は (音, 立ち上がりの秒)"""
    raw = sp.check_output(['ffmpeg', '-v', 'error', '-i', str(fetch(path)), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'])
    x = np.frombuffer(raw, '<f4').astype(float).reshape(-1, 2)
    x = sosfilt(butter(2, 28, 'highpass', fs=SR, output='sos'), x, axis=0)
    level = np.abs(x).max(1)
    x = x[max(0, np.argmax(level > .02 * level.max()) - 60):]
    hop = 441
    rms = np.sqrt((x[:len(x) // hop * hop] ** 2).mean(1).reshape(-1, hop).mean(1))
    top = np.sort(rms)[-max(8, len(rms) // 4):].mean()
    return x / top, np.argmax(rms > .5 * top) * hop / SR

def pitch(x, near):
    """near（MIDI）のまわり ±1.5 半音で、いちばん合う高さ"""
    y = x[int(.35 * SR):int(1.55 * SR)].mean(1)
    if len(y) < SR * .3: y = x[int(.03 * SR):int(.5 * SR)].mean(1)
    n = 1 << 19
    s = np.abs(np.fft.rfft(y * np.hanning(len(y)), n))
    c = near + np.arange(-1.5, 1.501, .02)
    f = 440 * 2 ** ((c - 69) / 12)
    score = sum(s[np.clip((f * h * n / SR).round().astype(int), 0, len(s) - 1)] / h ** .5 for h in range(1, 9))
    return c[np.argmax(score)]

def eq(x, lo=None, mud=0, edge=0, snap=0):
    """低い濁り・硬さをけずり、太鼓のばちの音を足す（数字はdBではなく、混ぜる割合）"""
    f = lambda n, w, kind: sosfilt(butter(n, w, kind, fs=SR, output='sos'), x, axis=0)
    y = x - mud * f(1, [170, 360], 'bandpass') - edge * f(1, [2500, 4600], 'bandpass') + snap * f(1, [1900, 4600], 'bandpass')
    return sosfilt(butter(2, lo, 'highpass', fs=SR, output='sos'), y, axis=0) if lo else y
TONE = {'trumpet': dict(lo=170, edge=.42), 'horn': dict(lo=105, mud=.35), 'trombone': dict(lo=80, mud=.4, edge=.25), 'violins': dict(lo=190, edge=.2), 'violas': dict(lo=140, mud=.45), 'cellos': dict(lo=75, mud=.45), 'harp': dict(lo=130)}

@lru_cache(None)
def tuned(part, name):
    x, rise = load(KIT[part][0].format(name))
    return eq(x, **TONE.get(part, {})), rise, pitch(x, midi(name))

# ---- 並べる ----
class Score:
    def __init__(self, seconds): self.dry, self.wet = np.zeros((2, int(seconds * SR), 2))
    def add(self, y, at, gain, pan, room):
        i = int(round(at * SR))
        if i < 0: y, i = y[-i:], 0
        y = y[:len(self.dry) - i] * gain * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.414
        self.dry[i:i + len(y)] += y; self.wet[i:i + len(y)] += y * room
    def note(self, part, m, at, length, gain=1, pan=0, room=.5, players=1, swell=None, release=.16):
        names = KIT[part][1].split()
        for p in range(players):  # 人数ぶん、少しずつ違う高さ・間・録音で重ねて、厚みを出す
            near = sorted(names, key=lambda n: abs(midi(n) - m))[p % 2 if players > 1 else 0]
            if abs(midi(near) - m) > 4: near = min(names, key=lambda n: abs(midi(n) - m))
            x, rise, real = tuned(part, near)
            rate = 2 ** ((m - real + (rng.uniform(-.07, .07) if p else 0)) / 12)
            lead = min(rise / rate, .12)
            n = int((length + lead + release) * SR)
            pos = np.arange(n) * rate
            pos = pos[pos < len(x) - 2]
            i = pos.astype(int); k = (pos - i)[:, None]
            y = x[i] * (1 - k) + x[i + 1] * k
            e = np.ones(len(y)); r = min(int(release * SR), len(y)); e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
            e[:90] *= np.linspace(0, 1, 90)
            if swell: e *= np.interp(np.arange(len(y)) / SR, *zip(*swell))
            self.add(y * e[:, None], at - lead + (rng.uniform(0, .016) if p else 0), gain / players ** .6, pan + (p - (players - 1) / 2) * .22, room)
    def hit(self, name, at, gain=1, pan=0, room=.5, rate=1, cut=None, env=None, end=None):
        """end を渡すと、音の一番大きい所がその時刻にくる（だんだん大きくなる音）"""
        x, _ = load(HITS[name]); x = x / np.abs(x).max()
        if name.startswith('taiko'): x = eq(x, 45, .2, 0, 2.2); x /= np.abs(x).max()
        if rate != 1: pos = np.arange(int(len(x) / rate) - 2) * rate; i = pos.astype(int); k = (pos - i)[:, None]; x = x[i] * (1 - k) + x[i + 1] * k
        if end is not None:
            w = sosfilt(butter(1, 6, fs=SR, output='sos'), np.abs(x).max(1)); at = end - np.argmax(w) / SR
        if cut: x = x[:int(cut * SR)] * np.cos(np.linspace(0, np.pi / 2, int(cut * SR)))[:len(x), None] ** .5
        if env: x = x * np.interp(np.arange(len(x)) / SR, *zip(*env))[:, None]
        self.add(x, at, gain, pan, room)
    def mix(self, loud, fade):
        """広い堂の残響をつけ、大きさをそろえる"""
        n = int(3.2 * SR); u = np.arange(n) / SR
        ir = rng.normal(size=(n, 2)) * np.exp(-u * 6.9 / 2.3)[:, None] * np.minimum(1, u / .02)[:, None]
        dark = sosfilt(butter(1, 2600, fs=SR, output='sos'), ir, axis=0)
        ir = sosfilt(butter(1, 260, 'highpass', fs=SR, output='sos'), dark + .25 * ir * np.exp(-u * 5)[:, None], axis=0)
        ir = np.concatenate([np.zeros((int(.022 * SR), 2)), ir]); ir /= np.sqrt((ir ** 2).sum(0))
        x = self.dry + .46 * np.stack([fftconvolve(self.wet[:, c], ir[:, c])[:len(self.dry)] for c in (0, 1)], 1)
        f = int(fade * SR); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None] ** 2
        m = pyln.Meter(SR)
        for _ in range(4):  # 大きさを合わせ、飛びぬけた山だけをやわらかくおさえる
            x = x * 10 ** ((loud - m.integrated_loudness(x)) / 20)
            a = np.abs(x); x = np.where(a < .55, x, np.sign(x) * (.55 + .33 * np.tanh((a - .55) / .33)))
        return x

def save(name, x):
    peak = np.abs(resample_poly(x, 4, 1, axis=0)).max()
    assert peak < .98, peak
    out = root / f'{name}.mp3'
    sp.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '160k', '-map_metadata', '-1', str(out)],
           input=x.astype('<f4').tobytes(), check=True)
    print(name, f'{len(x) / SR:.2f}s', out.stat().st_size, 'bytes', f'{pyln.Meter(SR).integrated_loudness(x):.1f} LUFS', f'peak {20 * np.log10(peak):.1f} dB')

def drums(s, at, k=1):
    """大太鼓の一撃"""
    s.hit('taiko', at, 1.35 * k, -.1, .3, .84); s.hit('boom', at, .85 * k, .05, .3)

def felled():
    """とどめ。銅鑼と大太鼓の一撃のあと、3.6秒の山へ向かって低い音が高まる（つぎの曲か、地割れへつながる）"""
    s = Score(6.4); top = 3.6
    drums(s, 0, .95); s.hit('gong', 0, .5, .1, .5, .84); s.hit('crash', 0, .34, -.2, .5); s.hit('timp2', 0, .8, .15)
    for m, p, g in [(38, 'trombone', .22), (50, 'horn', .18), (53, 'horn', .16)]: s.note(p, m, .02, .5, g, -.2 if p == 'horn' else .25, .7, 2, release=.5)
    s.note('tuba', 34, .02, .6, .24, .1, .5, release=.5)
    for b, g in [(1.5, .5), (1.72, .32), (2.35, .6), (2.57, .4), (2.9, .5), (3.1, .6), (3.27, .7), (3.42, .8)]: s.hit('taiko2' if g < .5 else 'taiko', b, g, -.15 if g < .5 else .1, .3, .84)
    up = [(0, 0), (.5, .12), (1.3, .4), (1.95, 1.25), (2.5, .7), (3, .3)]
    for p, m, g, a in [('cellos', 38, .3, -.3), ('cellos', 45, .24, -.2), ('violas', 50, .2, .2), ('violas', 57, .2, .3), ('bass', 38, .3, .3), ('violins', 62, .16, -.4), ('violins', 69, .16, -.3)]: s.note(p, m, 1.7, 2.1, g, a, .7, 2 if p != 'bass' else 1, up, .9)
    for p, m, g, a in [('trombone', 46, .26, .3), ('trombone', 53, .22, .2), ('horn', 58, .24, -.3), ('horn', 62, .22, -.25), ('tuba', 34, .26, .1)]: s.note(p, m, 2.2, 1.45, g, a, .7, 2 if p != 'tuba' else 1, [(0, .05), (.8, .35), (1.4, 1.25), (2, .8)], .7)
    s.hit('roll2', 1.6, .8, .1, .5, env=[(0, 0), (.3, .12), (2, 1), (2.15, .5), (3.3, 0)], cut=3.3)
    s.hit('swell', 0, .7, -.15, .5, end=top); s.hit('boom', top, .9, 0, .5); s.hit('taiko', top, 1.1, -.1, .4, .8)
    return s.mix(-17, 1.4)

def triumph():
    """勝利。三連符の呼びかけから、変ロ→ハ→ニ長調と明るく開いて終わる"""
    beat = .6; T = lambda b: b * beat; s = Score(T(15) + 3.4)
    tune = [(0, .3, 62), (1 / 3, .3, 62), (2 / 3, .3, 62), (1, 1.9, 69), (3, .48, 67), (3.5, .48, 69), (4, 1.45, 72), (5.5, .48, 69), (6, 1.9, 74), (8, .95, 74), (9, .95, 77), (10, .95, 76), (11, .95, 79), (12, 2.6, 81)]
    for b, d, m in tune:
        g = 1.12 if b in (1, 4, 6, 12) else 1
        s.note('trumpet', m, T(b), T(d), .34 * g, -.12, .6, 2, release=.3 if b == 12 else .1)
        s.note('horn', m - 12, T(b), T(d), .40 * g, -.38, .8, 3, release=.35 if b == 12 else .12)
        if b >= 1: s.note('violins', m + (12 if m < 75 else 0), T(b), T(d), .22 * g, -.5, .8, 2, release=.35 if b == 12 else .14)
    chords = [(0, 1, 38, 50, [50, 57], [57, 62]), (1, 3, 38, 50, [50, 57], [57, 65]), (4, 2, 41, 53, [53, 60], [60, 65]), (6, 2, 31, 55, [50, 58], [58, 62]), (8, 2, 34, 46, [53, 58], [62, 65]), (10, 2, 36, 48, [52, 55], [60, 67]), (12, 2.6, 38, 50, [54, 57], [62, 66])]
    for b, d, low, root, mid, high in chords:
        L = T(d) * .97; last = b == 12; r = .4 if last else .14; stabs = [(0, .3), (1 / 3, .3), (2 / 3, .3)] if b == 0 else [(0, d * .97)]
        for o, q in stabs:
            s.note('tuba', low if low >= 34 else low + 12, T(b + o), T(q), .38, .15, .5, release=r)
            for i, m in enumerate([low + 12 if low + 12 < 48 else low, *mid]): s.note('trombone', m, T(b + o), T(q), .27, .32 - i * .08, .6, 2, release=r)
        s.note('bass', low if low >= 30 else 31, T(b), L, .36, .4, .4, release=r)
        for m in (root - 12 if root - 12 >= 36 else root, root): s.note('cellos', m, T(b), L, .25, .35, .7, 2, release=r)
        for m in high: s.note('violas', m, T(b), L, .20, .15, .8, 2, release=r)
        if last:
            for m, g in [(74, .26), (78, .26)]: s.note('trumpet', m, T(b), L, g, .05, .6, 2, release=r)
            for m in (54, 57, 62, 66): s.note('horn', m, T(b), L, .24, -.3, .8, 2, release=r)
            for m in (74, 78, 86): s.note('violins', m, T(b), L, .2, -.45, .8, 2, release=r)
        elif b:
            for i in range(d * 3):  # 弦のきざみ。前へ進む力
                up = [0, 7, 12][i % 3]; g = .30 if i % 3 == 0 else .2
                s.note('bite', root - 12 + up if root - 12 + up >= 36 else root + up, T(b + i / 3), .2, g, .3, .5)
                s.note('bite2', root + up, T(b + i / 3), .2, g * .8, -.05, .6)
    # 打楽器
    for b, g in [(0, 1), (1 / 3, .55), (2 / 3, .65), (1, 1), (2, .5), (2 + 2 / 3, .5), (3, .7), (3 + 1 / 3, .45), (3 + 2 / 3, .6), (4, 1), (5, .5), (5 + 2 / 3, .6), (6, 1), (7, .5), (7 + 1 / 3, .5), (7 + 2 / 3, .65), (8, 1), (8 + 2 / 3, .5), (9, .75), (9 + 2 / 3, .55), (10, 1), (10 + 1 / 3, .5), (10 + 2 / 3, .6), (11, .8), (11 + 1 / 6, .5), (11 + 1 / 3, .6), (11 + 1 / 2, .7), (11 + 2 / 3, .8), (11 + 5 / 6, .9), (12, 1.15), (13, .35), (14, .5), (14 + 1 / 3, .6), (14 + 2 / 3, .85), (15, 1.25)]:
        if g >= 1: drums(s, T(b), .85 * g)
        else: s.hit('taiko2' if int(b * 3) % 2 else 'taiko', T(b), g * 1.15, -.18 if int(b * 3) % 2 else .12, .3, .9)
    for b, k, rate, g in [(0, 2, 1, .7), (1, 2, 1, .8), (4, 3, 1, .6), (6, 3, 1, .6), (8, 3, 1, .6), (10, 2, 1, .6), (12, 2, 1, .9), (15, 2, 1, 1)]: s.hit(f'timp{k}', T(b), g * .8, .2, .5, TIMP(k, b))
    for b, g, n in [(1, .5, 'crash'), (8, .38, 'crash2'), (12, .62, 'crash'), (15, .6, 'crash2')]: s.hit(n, T(b), g, -.2, .5)
    s.hit('swell', 0, .55, -.1, .5, end=T(12) - .03); s.hit('gong', T(12), .5, .15, .5); s.hit('gong', T(15), .5, .1, .5, .84)
    s.hit('roll2', T(12.2), .55, .2, .5, TIMP('r2', 12), env=[(0, 0), (.2, .5), (.9, .4), (1.55, 1), (1.65, 0)], cut=1.7)
    for i, m in enumerate([50, 54, 57, 62, 66, 69, 74, 78, 81, 86]): s.note('harp', m, T(11.25) + i * .045, 1.6, .16 + i * .012, -.5 + i * .09, .8, release=.8)
    # 締めの一打
    for p, ms, g, a in [('trumpet', (74, 78, 81), .30, -.1), ('horn', (57, 62, 66), .3, -.35), ('trombone', (50, 54, 57), .28, .3), ('tuba', (38,), .42, .15), ('violins', (74, 81, 86), .22, -.5), ('violas', (62, 66), .2, .1), ('cellos', (38, 50), .28, .35), ('bass', (38,), .36, .4)]:
        for m in ms: s.note(p, m, T(15), .42, g, a, 1, 2 if p not in ('tuba', 'bass') else 1, release=.35)
    return s.mix(-15.5, 1.6)

@lru_cache(None)
def TIMP(k, b):
    """ティンパニの録音を、その拍の和音の根音に合わせる倍率"""
    x, _ = load(HITS[f'roll{k[1]}' if isinstance(k, str) else f'timp{k}'])
    want = {0: 38, 1: 38, 4: 41, 6: 43, 8: 46, 10: 36, 12: 38, 15: 38}[b]
    y = x[int(.12 * SR):int(1.6 * SR)].mean(1); n = 1 << 19; s = np.abs(np.fft.rfft(y * np.hanning(len(y)), n)); lo, hi = int(60 * n / SR), int(200 * n / SR)
    real = 69 + 12 * np.log2((lo + np.argmax(s[lo:hi])) * SR / n / 440)
    step = (want - real + 6) % 12 - 6
    return 2 ** (step / 12)

if __name__ == '__main__':
    paths = [p.format(n) for p, ns in KIT.values() for n in ns.split()] + list(HITS.values())
    with ThreadPoolExecutor(8) as pool: list(pool.map(fetch, paths))
    for part, (_, ns) in KIT.items():
        off = {n: round(100 * (tuned(part, n)[2] - midi(n))) for n in ns.split()}
        print(part, 'ずれ（セント）', off)
    print('timpani', {k: round(12 * np.log2(TIMP(k, 12)), 2) for k in (2, 3, 4, 'r2')})
    save('felled', felled()); save('triumph', triumph())
