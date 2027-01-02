"""巨漢のガードと構え崩し。引数なしで全音、名前を並べるとその分だけ。"""
import sys
sys.dont_write_bytecode = True
from synth import *
import synth

sounds = {
    'guard_1': (401,.62,-8.),
    'guard_2': (402,.56,-8.),
    'guard_3': (403,.68,-8.),
    'guard_4': (404,.60,-8.),
    'breach':  (405,1.32,-7.5),
}

# 打点ごとの胴の高さ、沈む速さ、鉄の厚み、はじく時刻、こすれの高さ
hits = {
    'guard_1': (221,102,.034,.061,.034,830),   # 正面
    'guard_2': (240,139,.019,.037,.022,1430),  # 縁
    'guard_3': (198,92,.023,.074,.061,610),    # 胸の奥
    'guard_4': (209,119,.024,.048,.046,1120),  # 斜め
    'breach':  (238,91,.039,.055,.027,760),
}

def iron(t,a,d):
    # 間隔の違う振動を重ね、高い音は先に切る
    edges = np.geomspace(220,2600,29)
    f = synth.rng.uniform(edges[:-1],edges[1:])
    tau = d*(300/f)**.85
    low = f<2000
    x = modes(t,f[low],tau[low],a)
    high = modes(t,f[~low],tau[~low],a)
    return x + .36*high*shape(t-a,(.024,1),(.040,0))

def strike(t,top,base,slide,d,a,f):
    # 打ち込み、胴の圧、鎧の反動
    x = burst(t,180,2250+f,.005,0,.00012,2)*shape(t,(.005,1),(.008,0))
    core = .68*drop(t,top,base,slide,.049,.002,.002)
    core += .47*drop(t,240,base*1.26,.016,.025,.009)
    core += 2.25*burst(t,150,640,.046,.003,.004,2)
    x = 1.8*drive(x,2) + .86*drive(core,2.25)
    x += .78*iron(t,.003,d) + 1.06*burst(t,350,1450,.031,.005)
    # ずれて引っ掛かる「ギッ」
    rub = grains(t,13,a,.084,f*.72,f*1.62,.003,1.1)
    rub += .64*burst(t,f*.6,f*1.45,.016,a,.003,2)
    x += .49*drive(rub,1.8)*shape(t,(.082,1),(.090,0))
    x += .83*drive(burst(t,175,870,.022,a,.001),2.2) + .31*iron(t,a,d*.59)
    return x

def anvil(t,a,low,k):
    # 厚い鉄の輪郭。1.1〜4kHz の密な鳴りを、すぐ消す（長く残すと、うすい板に聞こえる）
    edges = np.geomspace(low,low*3.4,23)
    f = synth.rng.uniform(edges[:-1],edges[1:])
    x = modes(t,f,.038*(low/f)**.7,a,(low/f)**.35)
    return k*(drive(unit(x),1.7) + .75*burst(t,1400,5200,.004,a,.0001))

def fracture(t):
    # 鉄が裂け、骨が続けて折れる
    x = grains(t,39,.068,.256,410,2430,.005,1.3)
    for a,k in ((.074,1),(.109,.62),(.163,.88),(.192,.46)):
        x += k*(1.4*burst(t,470,3150,.012,a) + .52*iron(t,a,.034))
        x += k*drive(drop(t,580,151,.008,.026,a),1.7)
    # 大きな破片から順に落ちて跳ねる
    for a,f,k in ((.311,118,.92),(.439,162,.73),(.607,105,.62),(.856,186,.34)):
        for b,g in ((a,k),(a+synth.rng.uniform(.051,.096),k*.31)):
            chip = drop(t,f*2.3,f,.014,.033,b) + burst(t,135,780,.043,b)
            x += g*(drive(chip,1.9) + .53*iron(t,b,.042) + burst(t,420,2190,.009,b))
    return x + .44*grains(t,46,.24,1.06,280,1760,.009,1.8)

def make(name):
    k,sec,loud = sounds[name]
    synth.seed(k)
    t = clock(sec)
    x = strike(t,*hits[name])
    low = dict(guard_1=1180,guard_2=1420,guard_3=1010,guard_4=1290,breach=1090)[name]
    x += anvil(t,0,low,1.7) + anvil(t,hits[name][4],low*.82,.75)
    x += .72*drive(drop(t,255,96,.03,.085,.001,.001),2.6)   # 体に来る圧
    if name=='breach': x += .83*fracture(t) + anvil(t,.075,1240,2.1) + anvil(t,.165,980,1.3)
    x = eq(x,('high',62,.7),('bell',170,.8,1.5),('bell',330,1.1,-2),('low',8500,.7))
    y = room(x,size=.76,length=.29,dark=1950,wet=.105)
    save(name,y,loud,fade=.05)

if __name__=='__main__':
    names = sys.argv[1:] or sounds
    unknown = set(names)-sounds.keys()
    if unknown: sys.exit('未登録の音 '+', '.join(sorted(unknown)))
    for name in names: make(name)
