"""銃・命中・爆発の音を作る。python3 make_guns.py（名前を付けると、その音だけ）

銃声は、衝撃波（ほんの一瞬の鋭い山）・火薬の爆ぜ・胸に来る圧・機関部の金属・外の響きの5つを重ねる。
命中は、骨と肉に食いこむ鈍い音。刀は、そこへもとの刃の音（CC0素材が元）を重ねる。"""
import sys
import synth
from synth import *
MADE = {}


def sound(*names):
    def add(f):
        for i, n in enumerate(names): MADE[n] = (f, i)
        return f
    return add


def bang(t, big, pitch=1., at=0.):
    """銃声のもと。big は 1=拳銃、2=散弾銃"""
    wave = np.where((t >= at) & (t < at + .0011 * big), 1 - 2 * (t - at) / (.0011 * big), 0)  # 衝撃波
    crack = burst(t, 1700 * pitch, 9500, .007 * big, at, .0001)
    body = drive(burst(t, 260 * pitch, 2300 * pitch, .026 * big, at, .0003) + .8 * burst(t, 130 * pitch, 620 * pitch, .05 * big, at, .0005), 2.6)
    push = drive(drop(t, 265 * pitch / big ** .35, 74 * pitch / big ** .4, .018 * big, .058 * big, at), 2.4)
    snap = drive(burst(t, 850 * pitch, 5200 * pitch, .015 * big, at, .0002), 2.2)
    return 1.1 * wave + 1.2 * crack + 1.25 * snap + 1.35 * body + .78 * push


def body(x, low=-5., mid=4.):
    """小さなスピーカーでも重く聞こえるよう、いちばん低いところをへらし、胴の鳴りを持ち上げる"""
    return eq(x, ('lowshelf', 105, .7, low), ('bell', 290, .7, mid), ('highshelf', 1100, .6, 2.5))


def crisp(x, mud=-4., bite=5.):
    """こもる 300Hz あたりをけずり、火薬と金属の鋭さ（2〜5kHz）を前に出す"""
    return eq(x, ('bell', 310, .9, mud), ('bell', 3100, .6, bite), ('highshelf', 6000, .7, 3))


def steel(t, at, pitch=1., k=1.):
    """機関部がぶつかる、みじかい金属音"""
    f = np.array([690, 1130, 1870, 2740, 3910, 5230]) * pitch * synth.rng.uniform(.97, 1.03, 6)
    return k * (modes(t, f, [.022, .018, .015, .011, .008, .006], at, [.8, 1, .9, .7, .5, .3]) + .7 * burst(t, 900, 6500, .004, at))


@sound('pistol_1', 'pistol_2', 'pistol_3', 'pistol_4')
def pistol(i):
    """二丁拳銃。1・2 が右手、3・4 が左手（少し高い）。1秒に何発も続くので、尾は短く"""
    t = clock(.62); p = (.94, 1., 1.07, 1.13)[i]; dry = bang(t, 1.05, p) + steel(t, .034, 1.1, .20) + steel(t, .071, .86, .26)
    return room(crisp(dry), 1.5, .42, 3600, .26, .5), -12.5


@sound('rifle_1', 'rifle_2', 'rifle_3', 'rifle_4')
def rifle(i):
    """KESTREL の連写。鋭く、胴は太く。連なっても濁らないよう、響きはひかえめ"""
    t = clock(.5); p = (.9, .95, 1., 1.05)[i]; dry = bang(t, .92, p) + .5 * burst(t, 600, 3200, .018, .004) + steel(t, .028, 1.25, .22)
    return room(crisp(dry), 1.2, .32, 3800, .22, .45), -13.


@sound('shotgun_1', 'shotgun_2')
def shotgun(i):
    """ショットガン。2段の圧と長い響き、そのあと、排莢の「ガシャッ、コン」"""
    t = clock(1.25); p = (.86, .93)[i]
    dry = bang(t, 2.1, p) + .5 * bang(t, 1.6, p * .8, .011) + .5 * drive(drop(t, 130, 50, .05, .15), 2.5) + .8 * burst(t, 260, 1900, .11, .01, .006)
    far = room(crisp(dry, -4, 4), 2.4, .95, 2800, .42, .6); pump = np.zeros(len(t))
    for at, q, k in ((.285, .78, .34), (.305, 1.05, .22), (.425, .92, .42), (.440, .66, .30)): pump += steel(t, at, q, k) + .5 * k * drop(t, 240 * q, 130 * q, .01, .02, at)
    slide = band(white(t), 900, 4200) * shape(t, (0, 0), (.28, 0), (.30, .05), (.40, .035), (.44, 0))
    return far + room(pump + slide, .5, .2, 4000, .2)[:, :] * .8, -7.5


@sound('launch')
def launch(i):
    """てき弾を打ち出す、太い「ドゥンッ」"""
    t = clock(.8); dry = .9 * drive(drop(t, 205, 72, .035, .09), 3) + 1.3 * burst(t, 190, 1100, .06, 0, .002) + 1.1 * burst(t, 900, 5200, .016) + steel(t, .004, .6, .3) + .25 * band(white(t), 500, 2600) * decay(t, .12, .03, .02)
    pop = modes(t, [430, 655, 1010], [.045, .03, .02], .001, [1, .8, .5])  # 筒から抜ける「ポンッ」
    return room(body(dry, -8, 4) + 1.1 * pop, 1.6, .55, 2600, .3), -10.


@sound('boom_1', 'boom_2')
def boom(i):
    """てき弾・灯ろうの爆発。裂ける音 → 火の玉 → 地鳴り → 降ってくる破片"""
    t = clock(1.9); p = (1., .88)[i]
    dry = .8 * burst(t, 1200, 8500, .012) + 1.2 * drive(burst(t, 190 * p, 1500, .07, 0, .0006) + burst(t, 110, 520, .16, .004, .003), 2.6) + 1.3 * drive(drop(t, 170 * p, 38 * p, .05, .26), 2.6)
    fire = unit(band(white(t) * (1 + .6 * band(white(t), 6, 30) * 6), 120, 900)) * decay(t, .30, .05, .02); fall = grains(t, 46, .16, 1.4, 500, 3600, .006, 2.4)
    return room(crisp(dry, -2, 6) + .6 * fire, 2.6, 1.3, 2300, .42, .6) + room(.42 * fall, 1.2, .3, 5000, .3), -7.


@sound('beam')
def beam(i):
    """光線。溜まった力が一気にあふれる、うなる太い束"""
    t = clock(1.35); hold = shape(t, (0, 0), (.02, 1), (.75, .95), (1.0, .35), (1.3, 0)); f = 62 + 5 * band(white(t), 3, 18) * 8; saw = sum(np.sin(2 * np.pi * np.cumsum(f * n * d) / SR + n) / n ** .8 for n in range(1, 15) for d in (.994, 1.007))
    hum = drive(eq(saw, ('bell', 240, 1, 6), ('low', 1500, .7)) * .35, 2); air = unit(band(white(t) * (1 + .5 * np.sin(2 * np.pi * np.cumsum(f) / SR)), 420, 3600)); hiss = unit(band(white(t), 3500, 9000))
    dry = hold * (1. * hum + .55 * air + .12 * hiss) + 1.5 * crisp(bang(t, 1.8, .9), -3, 7) + .7 * drop(t, 130, 45, .08, .3) + .12 * grains(t, 60, .05, .95, 1500, 6000, .002, .5)
    return room(eq(dry, ('bell', 300, .8, -4), ('highshelf', 2500, .7, 5)), 1.8, .7, 3200, .3), -10.


@sound('jet')
def jet(i):
    """背中の噴射。点火の「ボンッ」と、太い炎の風"""
    t = clock(.95); flow = shape(t, (0, 0), (.03, 1), (.34, .8), (.62, .28), (.95, 0)); rough = 1 + .5 * unit(band(white(t), 25, 90))
    dry = 1.5 * flow * rough * (unit(band(white(t), 200, 900)) + .8 * unit(band(white(t), 820, 4200))) * .8 + .7 * drive(drop(t, 160, 62, .04, .10), 2.5) + .5 * burst(t, 300, 2500, .03)
    return room(eq(dry, ('bell', 300, .9, -3)), 1.4, .5, 3000, .26), -12.


@sound('swap_1', 'swap_2')
def swap(i):
    """持ちかえ。レバーを引いて、重く閉じる。2 はショットガン"""
    t = clock(.42); q = (1., .76)[i]; dry = steel(t, .002, 1.05 * q, .5) + steel(t, .078, .8 * q, .8) + steel(t, .088, .55 * q, .6) + .7 * drop(t, 260 * q, 120 * q, .012, .03, .079) + band(white(t), 1200, 5000) * shape(t, (0, 0), (.01, .06), (.07, .04), (.085, 0))
    return room(dry, .6, .22, 4200, .24), -17.


@sound('bow_1', 'bow_2')
def bow(i):
    """弓。弦がはじけ、弓の木が鳴り、矢が空気を裂く。2 は広がる矢"""
    t = clock((.55, .75)[i]); q = (1., .8)[i]; string = drive(sum(np.sin(2 * np.pi * np.cumsum(118 * q * n * (1 + .5 * np.exp(-t / .012))) / SR) * np.exp(-t / (.085 / n ** .5)) / n ** .7 for n in range(1, 9)) * .4, 2) * decay(t, .2, .0006)
    wood = modes(t, np.array([212, 365, 590, 940]) * q, [.05, .04, .03, .02], .002, [1, .8, .6, .4]); wind = unit(band(white(t), 900, 5200)) * shape(t, (0, 0), (.008, .7), (.05, .5), (.2, 0))
    dry = string + .9 * wood + 1.1 * wind + .6 * drop(t, 200 * q, 84 * q, .02, .05) + 1.1 * burst(t, 1500, 7500, .009)
    if i: dry += .5 * later(wind, .03) + .4 * later(wind, .055)
    return room(dry, 1.3, .4, 3200, .28), (-14., -12.)[i]


def meat(t, k=1., pitch=1.):
    """骨と肉に食いこむ音。鈍い打撃・湿ったつぶれ・骨の割れ・しぶき"""
    thud = drive(drop(t, 205 * pitch, 76 * pitch, .016, .05 * k), 2.6); slap = drive(burst(t, 230 * pitch, 1150 * pitch, .021 * k, 0, .0005), 2.2)
    f = 380 * pitch * np.exp(-t / .07) + 260; wet = unit(band(white(t), 60, 420) * np.sin(2 * np.pi * np.cumsum(f * 2.1) / SR) + .5 * band(white(t), 350, 1500)) * shape(t, (0, 0), (.007, .3), (.02, 1), (.05 * k, .5), (.13 * k, 0)) * (1 + .6 * unit(band(white(t), 40, 130)))
    bone = sum(modes(t, np.array([810, 1390, 2230, 3050]) * pitch * synth.rng.uniform(.9, 1.1), [.007, .006, .004, .003], at, [1, .9, .7, .4]) * w for at, w in ((.001, 1), (.010 + synth.rng.uniform(0, .006), .7), (.024 + synth.rng.uniform(0, .01), .45)))
    crush = drive(burst(t, 700 * pitch, 3400, .010 * k, 0, .0003), 2)
    return .85 * thud + 1.25 * slap + .9 * crush + 1.25 * wet + 1.1 * bone + .32 * grains(t, int(9 * k), .03, .17 * k, 700, 3200, .004, 1.5)


@sound('flesh_1', 'flesh_2', 'flesh_3', 'flesh_4', 'flesh_5')
def flesh(i):
    """弾が当たる。先に「ビシッ」、すぐ「ドスッ」"""
    t = clock(.36); p = (1., .9, 1.08, .84, .96)[i]; dry = meat(t, .9, p) + 1. * burst(t, 1900, 8500, .006)
    return room(eq(body(dry, -5, 0), ('bell', 1900, .7, 5), ('highshelf', 4000, .7, 5)), .7, .2, 4200, .16), -11.


@sound('maul_1', 'maul_2', 'maul_3')
def maul(i):
    """散弾・強い弾。何発もが一度に食いこみ、体ごと吹きとばす"""
    t = clock(.6); p = (.84, .76, .9)[i]; dry = meat(t, 1.5, p) + .6 * later(meat(t, 1., p * 1.15), .009) + .45 * later(meat(t, 1.1, p * .93), .021) + .55 * drive(drop(t, 145 * p, 56, .035, .11), 2.4) + 1.1 * burst(t, 1200, 7500, .012)
    return room(eq(body(dry, -4, 0), ('bell', 1900, .7, 5), ('highshelf', 4000, .7, 4)), 1.1, .35, 3200, .22), -8.5


@sound('hit_1', 'hit_2', 'hit_3', 'hit_4')
def hit(i):
    """刀が当たる。刃が食いこみ、骨ごと断つ"""
    t = clock(.45); p = (1., .9, 1.06, .84)[i]; edge = fit(take(f'hit_{i + 1}'), t, .84); ring = modes(t, np.array([1480, 2210, 3170, 4420]) * p, [.05, .04, .03, .02], .001, [.7, 1, .8, .5])
    tear = unit(band(white(t), 1100, 5600)) * shape(t, (0, 0), (.004, 1), (.03, .55), (.11, 0)) * (1 + .5 * unit(band(white(t), 60, 260)))
    return room(1.1 * meat(t, 1.1, p * .95) + 1.3 * eq(unit(edge), ('highshelf', 4200, .7, -5)) + .42 * tear + .10 * ring, .9, .26, 3000, .2), -10.


@sound('heavy_1', 'heavy_2')
def heavy(i):
    """大きな一撃。断ち切ったあとに、体が砕ける"""
    t = clock(.75); p = (.82, .74)[i]; edge = fit(take(f'heavy_{i + 1}'), t, .78); tear = unit(band(white(t), 800, 5000)) * shape(t, (0, 0), (.005, 1), (.05, .6), (.17, 0)) * (1 + .6 * unit(band(white(t), 50, 200)))
    return room(body(1.3 * meat(t, 1.7, p) + 1.3 * eq(unit(edge), ('highshelf', 4200, .7, -4)) + .5 * tear + .6 * drive(drop(t, 150, 54, .04, .14), 2.5) + .5 * later(meat(t, 1, p * 1.2), .03)), 1.3, .45, 2600, .26), -7.5


@sound('fist_1', 'fist_2', 'fist_3')
def fist(i):
    """鉄の拳と、体術。金属の重みで、骨ごとへこませる"""
    t = clock(.6); p = (.86, .78, .92)[i]; plate = modes(t, np.array([240, 415, 660, 1020, 1710, 2580]) * p, [.07, .055, .04, .03, .02, .012], .0005, [1, 1, .8, .6, .5, .3])
    return room(body(1.3 * meat(t, 1.4, p) + 1.1 * plate + .6 * drive(drop(t, 175 * p, 58, .028, .10), 2.8) + 1.6 * burst(t, 900, 7000, .011) + .5 * steel(t, .0005, .8)), 1.1, .35, 3000, .2), -8.5


@sound('punch_1', 'punch_2')
def punch(i):
    """拳を振る。太い腕が空気を押す"""
    t = clock(.42); p = (1., .85)[i]; q = (t - .085) / .036; curve = np.exp(-.5 * q * q); wind = unit(band(white(t), 170 * p, 900 * p)) + .5 * unit(band(white(t), 900, 3200))
    return room(curve * (wind + .5 * osc(t, 105 * p * (1 - .3 * np.tanh(q)))) + .25 * steel(t, .03, .7, .5), 1., .25, 2600, .2), -18.


@sound('lose')
def lose(i):
    """力つきる。大太鼓が1つ、遠くの鐘、沈んでいく地鳴り"""
    t = clock(3.); drum = drive(drop(t, 150, 58, .03, .28) + .5 * burst(t, 160, 900, .05), 2.2) + .6 * drive(drop(t, 120, 48, .04, .34, .62), 2)
    bell = modes(t, [131, 262.5, 361, 523, 709, 1046], [1.1, .8, .6, .45, .3, .2], .004, [1, .8, .7, .4, .3, .15], .003); low = unit(band(white(t), 45, 260)) * shape(t, (0, 0), (.3, .5), (1.2, .35), (2.9, 0))
    return room(body(drum) + .55 * bell + .35 * low + .5 * unit(fit(take('lose'), t, .8)), 3, 1.8, 1700, .5), -11.


if __name__ == '__main__':
    for k, (name, (make, i)) in enumerate(MADE.items()):
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        seed(500 + k); x, loud = make(i); save(name, x, loud)
