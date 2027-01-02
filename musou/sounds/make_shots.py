"""銃を撃つ音（rifle・pistol・shotgun）。base/ の切れのよい破裂に、本物の重機関銃の録音（rec_heavy.mp3）の胴を重ねる。引数なしで全10音、名前を並べるとその分だけ。Codex が作成"""
import subprocess
import sys
import numpy as np
import synth
from synth import band, clock, drive, eq, room, shape, unit
from make_guns import shot

# 順序を固定し、選択した音にかかわらず同じ種を使う。
GUNS = {
    'rifle': ((.96, .99, 1.02, 1.04), -10.5, .54),
    'pistol': ((.96, 1., 1.08, 1.12), -11., .50),
    'shotgun': ((.88, .95), -7., 1.25),
}


def previous(t, gun, i):
    # 左右の初期反射と排莢もそのまま使う。拳銃だけ末尾を短くする。
    path = synth.ROOT / 'base' / f'{gun}_{i+1}.mp3'
    data = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                    '-ac', '2', '-ar', str(synth.SR), '-f', 'f32le', '-'])
    y = np.frombuffer(data, '<f4').reshape(-1, 2).astype(float)
    return synth.db(-11 - synth.level(y)) * np.pad(y[:len(t)], ((0, max(0, len(t)-len(y))), (0, 0)))


def stereo_eq(y, *filters):
    return np.stack([eq(ch, *filters) for ch in y.T], 1)


def render(gun, i):
    pitches, loud, length = GUNS[gun]
    t = clock(length)
    q = pitches[i] * (1.17 if gun == 'pistol' else 1.)
    y = previous(t, gun, i)
    # 低域は実録の一撃と最終弾の残響。次弾に重なる部分は広い帯域の胴だけ残す。
    r = shot('rec_heavy', (.138, 1.168, 1.563, 2.07)[i], 2.603, .062, t, .91*q)
    hit = drive(unit(band(r, 68, 670, 2)), 3.3)
    chest = band(drive(unit(band(r, 145, 570)), 4), 135, 660, 2)
    boom = room(.34*hit + .38*chest, 1.65, .39, 720, .115, .48)
    # 録音ごとの残響の差をならし、破裂音が埋もれないようにする。
    boom *= .185 / np.sqrt(np.mean(boom[:synth.SR // 10] ** 2))
    boom *= shape(t, (0,0), (.003,1), (.055,1), (.105,.63), (.17,.52), (.255,0))[:,None]
    y = stereo_eq(y, ('lowshelf', 140, .7, 2.4), ('bell', 1050, .85, -2.6),                      ('highshelf', 2100, .7, 1.2))
    return y + boom, loud


def main(args):
    jobs = {f'{g}_{i+1}': (g,i) for g in GUNS for i in range(len(GUNS[g][0]))}
    wanted = {name.removesuffix('.mp3') for name in args}
    if wanted - jobs.keys():
        sys.exit('不明な音名：' + ', '.join(sorted(wanted - jobs.keys())))
    for seed, (name, job) in enumerate(jobs.items(), 711):
        if not wanted or name in wanted:
            synth.seed(seed)
            synth.save(name, *render(*job), top=.89, fade=.055)


if __name__ == '__main__':
    main(sys.argv[1:])
