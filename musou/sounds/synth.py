"""効果音を作る部品。make_guns.py と make_field.py が使う。numpy と ffmpeg（libmp3lame）だけで動く。

音は「はじめの一撃・胴の鳴り・低い圧・あとから飛び散る物・まわりの響き」を重ねて作る。
スマホのスピーカーは 150Hz より下がほとんど鳴らないので、重さは低音だけに頼らず、drive で倍音を足して 150〜500Hz でも感じさせる。"""
from pathlib import Path
import subprocess as sp
import numpy as np
SR = 44100
ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'rich'
rng = np.random.default_rng(1)


def seed(k):
    """音ごとに乱数をそろえる。ほかの音を足しても、前の音は変わらない"""
    global rng
    rng = np.random.default_rng(k)


def clock(sec): return np.arange(round(sec * SR)) / SR
def white(t): return rng.normal(size=len(t))
def unit(x): return x / (np.abs(x).max() + 1e-12)
def db(v): return 10 ** (v / 20)


def _biquad(kind, hz, q, gain=0.):
    w = 2 * np.pi * min(hz, SR * .49) / SR; c, a = np.cos(w), np.sin(w) / (2 * q); A = 10 ** (gain / 40)
    if kind == 'low': return [(1 - c) / 2, 1 - c, (1 - c) / 2], [1 + a, -2 * c, 1 - a]
    if kind == 'high': return [(1 + c) / 2, -1 - c, (1 + c) / 2], [1 + a, -2 * c, 1 - a]
    if kind == 'band': return [a, 0, -a], [1 + a, -2 * c, 1 - a]
    if kind == 'bell': return [1 + a * A, -2 * c, 1 - a * A], [1 + a / A, -2 * c, 1 - a / A]
    s = 2 * np.sqrt(A) * a; k = 1 if kind == 'lowshelf' else -1
    return [A * ((A + 1) - k * (A - 1) * c + s), k * 2 * A * ((A - 1) - k * (A + 1) * c), A * ((A + 1) - k * (A - 1) * c - s)], \
           [(A + 1) + k * (A - 1) * c + s, -k * 2 * ((A - 1) + k * (A + 1) * c), (A + 1) + k * (A - 1) * c - s]


def eq(x, *bands):
    """bands は (種類, 周波数, Q, dB)。種類は low high band bell lowshelf highshelf。前にもれない（立ち上がりがにじまない）"""
    n = 1 << int(np.ceil(np.log2(len(x) + SR // 2))); z = np.exp(-1j * np.linspace(0, np.pi, n // 2 + 1)); H = 1.
    for k in bands: b, a = _biquad(*k); H = H * (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
    return np.fft.irfft(np.fft.rfft(x, n) * H, n)[:len(x)]


def band(x, lo, hi, steep=1):
    """lo〜hi だけ通す。steep を上げると切れがよくなる"""
    return eq(x, *([('high', lo, .707), ('low', hi, .707)] * steep))


def decay(t, tau, attack=.0004, at=0.):
    """at 秒に attack でたち上がり、tau で消える形"""
    u = t - at; return np.where(u < 0, 0, np.minimum(1, u / max(attack, 1e-6)) * np.exp(-np.maximum(u, 0) / tau))


def shape(t, *points):
    """(秒, 大きさ) を結んだ形"""
    return np.interp(t, *zip(*points))


def osc(t, hz): return np.sin(2 * np.pi * np.cumsum(hz + 0 * t) / SR)


def drop(t, top, bottom, slide, tau, at=0., attack=.0008):
    """高さが top から bottom へ落ちる低い「ドン」"""
    u = np.maximum(t - at, 0); return np.sin(2 * np.pi * (bottom * u + (top - bottom) * slide * (1 - np.exp(-u / slide)))) * decay(t, tau, attack, at)


def burst(t, lo, hi, tau, at=0., attack=.0004, steep=1): return unit(band(white(t), lo, hi, steep)) * decay(t, tau, attack, at)


def modes(t, freqs, taus, at=0., amps=None, attack=.0002):
    """金属・骨・石の鳴り。freqs の倍音がそれぞれの長さで消える"""
    u = np.maximum(t - at, 0); amps = np.ones(len(freqs)) if amps is None else amps
    return sum(a * np.sin(2 * np.pi * f * u + p) * np.exp(-u / d) for f, d, a, p in zip(freqs, taus, amps, rng.uniform(0, 6.28, len(freqs)))) * np.where(t < at, 0, np.minimum(1, u / attack)) / len(freqs) ** .5


def grains(t, count, begin, end, lo, hi, tau, fade=3.):
    """ばらばらに飛び散る小さな音（しぶき・破片・火の粉）"""
    out = np.zeros(len(t))
    for u in np.sort(rng.uniform(begin, end, count)):
        f = lo * (hi / lo) ** rng.uniform(); k = rng.uniform(.3, 1) * np.exp(-fade * (u - begin) / max(end - begin, 1e-6)); i = int(u * SR); s = t[:min(len(t) - i, int(tau * 9 * SR))]
        if len(s) > 8: out[i:i + len(s)] += k * (unit(band(white(s), f * .7, f * 1.4)) * .7 + .5 * np.sin(2 * np.pi * f * s)) * decay(s, tau * rng.uniform(.5, 1.5))
    return out


def drive(x, k): return np.tanh(x * k) / np.tanh(k)
def later(x, sec): n = int(sec * SR); return np.r_[np.zeros(n), x[:len(x) - n]] if n else x


def room(x, size=1., length=.4, dark=3500, wet=.3, early=.5):
    """まわりの響き。左右で別の響きにして広がりを出す。返すのは (長さ, 2)。size は壁までの遠さ、length は残る秒数"""
    n = len(x); t = np.arange(n) / SR; out = []
    for side in (0, 1):
        h = np.zeros(n)
        for k in range(7): i = int((.007 + .011 * size * (k + rng.uniform(.3, 1))) * SR); h[min(i, n - 1)] += early * rng.choice([-1, 1]) * .8 ** k
        tail = band(white(t), 110, dark) * np.exp(-t / (length / 3)) + band(white(t), 70, dark * .3) * np.exp(-t / (length / 2)) * .8
        h += tail * np.minimum(1, t / (.012 * size + .002)) * .055; m = 2 * n; w = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(eq(h, ('low', dark * 1.6, .6)), m), m)[:n]; out.append(x + wet * w * 2.2)
    return np.stack(out, 1)


def take(name):
    """もとからある録音・合成の音（musou/sounds の mp3）を、左右なしで読む"""
    return np.frombuffer(sp.check_output(['ffmpeg', '-v', 'error', '-i', str(ROOT / (name + '.mp3')), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']), '<f4').astype(float)


def fit(x, t, speed=1., at=0.):
    """読んだ音を、速さを変えて at 秒から置く"""
    return np.interp((t - at) * speed * SR, np.arange(len(x)), x, left=0, right=0)


def level(x):
    """いちばん強い 0.1 秒の、耳で感じる大きさ（dB）"""
    x = x if x.ndim == 2 else x[:, None]; w = sum(eq(c, ('highshelf', 1682, .707, 4), ('high', 38, .5)) ** 2 for c in x.T) / x.shape[1]; n = SR // 10
    s = np.cumsum(np.r_[0, np.pad(w, (0, n))]); return 10 * np.log10((s[n:] - s[:-n]).max() / n + 1e-12)


def save(name, x, loud, top=.89, fade=.03):
    """loud はいちばん強い 0.1 秒の大きさ（dB）。山が top をこえる分は、やわらかくつぶす"""
    x = x if x.ndim == 2 else np.stack([x, x], 1); n = len(x); x = np.stack([eq(c, ('high', 32, .707)) for c in x.T], 1)
    x = x * np.clip((n - np.arange(n)) / (fade * SR), 0, 1)[:, None]; k = 1.
    for _ in range(12):
        y = x * k; a = np.abs(y); y = np.where(a < .6 * top, y, np.sign(y) * (.6 * top + .4 * top * np.tanh((a - .6 * top) / (.4 * top)))); k *= db(np.clip(loud - level(y), -12, 12) * .8)
    OUT.mkdir(exist_ok=True); path = OUT / (name + '.mp3')
    sp.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '128k', str(path)], input=y.astype('<f4').tobytes(), check=True)
    P = (np.abs(np.fft.rfft(y.mean(1))) ** 2); q = np.fft.rfftfreq(n, 1 / SR); share = [P[(q >= a) & (q < b)].sum() / P.sum() for a, b in ((0, 120), (120, 500), (500, 3000), (3000, 22050))]; on = np.flatnonzero(np.abs(y).max(1) > .05)[0] / SR * 1000
    print(f'{name:12}{n / SR:5.2f}s {path.stat().st_size // 1024:3}KB 大きさ{level(y):6.1f} 山{np.abs(y).max():.2f} 出だし{on:5.1f}ms 低{share[0]:4.0%} 中低{share[1]:4.0%} 中{share[2]:4.0%} 高{share[3]:4.0%} スマホ{level(np.stack([eq(c, ("high", 200, .707), ("high", 200, .707)) for c in y.T], 1)):6.1f}', flush=True)
