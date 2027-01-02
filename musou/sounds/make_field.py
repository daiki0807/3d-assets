"""妖怪無双の刀・敵・技・場の音。引数なしで全音、名前を並べるとその分だけ。"""
import sys
sys.dont_write_bytecode = True
from synth import *
import synth

# 種は追加・並べ替えでも動かさない
sounds = {}
def group(k, sec, loud, names):
    for i, name in enumerate(names.split()): sounds[name] = (k+i,sec,loud)

group(101,.5,-18,'cut1_1 cut1_2')
group(103,.6,-17,'cut2_1 cut2_2')
group(105,1.2,-16,'spin')
group(106,.8,-16,'dash')
group(107,1,-15,'rise')
group(108,1.1,-16,'air')
group(109,.9,-14,'blaze')
group(110,1.6,-16,'charge')
group(111,2.6,-8,'slam')
group(112,.4,-18,'dodge')
group(113,.5,-12,'hurt_1 hurt_2')
group(115,.6,-11,'guard_1 guard_2')
group(117,1.2,-9,'breach')
group(118,1.2,-17,'leap')
group(119,1.4,-14,'roar')
group(120,1.6,-7,'pound')
group(121,3,-10,'knell')
group(122,2.2,-11,'howl')
group(123,1,-12,'gale_1 gale_2')
group(125,1.3,-14,'ghost')
group(126,1.8,-9,'fall')
group(127,.7,-13,'gust')
group(128,1.5,-18,'draw')
group(129,2.3,-10,'storm')
group(130,1.8,-8,'thunder')
group(131,1.2,-13,'still')
group(132,.5,-14,'snap')
group(133,.4,-13,'pop_1 pop_2 pop_3')
group(136,.35,-24,'glint')
group(137,.8,-20,'deal')
group(138,1,-15,'take')
group(139,.4,-13,'bump')
group(140,.35,-18,'silk')
group(141,.5,-14,'splat')
group(142,1.6,-11,'screech')
group(143,.6,-9,'stab')
group(144,.4,-21,'skitter')
group(145,2.6,-8,'sink')

def rand(a,b): return synth.rng.uniform(a,b)
def dust(t,a,b,n,lo,hi,d=.006): return grains(t,n,a,b,lo,hi,d,1.6)
def wind(t,lo,hi): return unit(band(white(t),lo,hi))
def swell(t,p,w): return np.exp(-.5*((t-p)/w)**2)
def source(t,name,speed=.78): return unit(fit(take(name),t,speed))

def ring(t,a,f,d,ratios=(1,1.51,2.34,3.78,5.12),attack=.0006):
    # 微妙にずれた振動と、早く消える高次の響き
    r = np.array(ratios)
    return modes(t,f*r*synth.rng.uniform(.992,1.008,len(r)),d/r**.55,a,r**-.38,attack)

def body(t,a,f,d):
    skin = ring(t,a,f,d,(1,1.31,1.77,2.63)) + burst(t,f*.68,f*2.3,d*.72,a)
    return drive(skin,1.85) + .52*drop(t,f*1.13,f*.36,.022,d*1.25,a)

def flame(t,a,d):
    u = np.maximum(0,t-a)
    flutter = .78+.22*unit(band(white(t),6,31))
    return (drive(wind(t,95,420),2.5)+.62*wind(t,620,4300))*flutter*decay(t,d,.028,a) + .46*dust(t,a,min(t[-1],a+3*d),32,900,8500,.003)

def sweep(t,p,w,f,edge=1):
    # 刃の前で空気を圧縮。通過すると風の中心と刃鳴りが一緒に下がる
    q = (t-p)/w
    rate = 1-.51*np.tanh(q)+.027*wind(t,12,48)
    s = np.cumsum(rate)/SR
    rush = np.interp(s,t*1.8,wind(t,f*1.2,f*3.7))
    blade = osc(t,f*rate*2.31)+.45*osc(t,f*rate*3.72)
    x = drive(.96*rush+.51*wind(t,130,420)+.105*blade,1.8)*swell(t,p,w)
    x += edge*(wind(t,1750,8800)+.24*blade)*swell(t,p,w*.43)
    x += .4*drop(t,185,63,w,w*1.55,max(0,p-w),w)*swell(t,p,w)
    return x + .19*dust(t,p,p+1.65*w,11,720,6300,.004)

def voice(t,f,peaks,curve):
    # 不規則な声門パルスに息を交ぜ、喉と口の共鳴を重ねる
    hz = f*curve*(1+.048*np.sin(t*rand(26,45))+.09*wind(t,5,43)+.035*wind(t,70,190))
    phase = np.cumsum(hz)/SR
    pulse = np.exp(-19*(1-np.cos(2*np.pi*phase)))
    rasp = (pulse-.095)*(.84+.34*np.sin(np.pi*phase))+.095*white(t)
    y = sum(g*unit(eq(rasp,('band',h,q))) for h,q,g in peaks)
    return drive(y,1.65)+.3*wind(t,140,960)

def creak(t,end):
    u = t/end
    tension = shape(u,(0,.06),(.45,.44),(.58,.32),(1,1),(1.12,0))
    grit = wind(t,22,93)
    cord = 135+164*u+17*grit
    x = (.18*osc(t,cord)+.13*osc(t,cord*2.035)+wind(t,240,1650))*np.maximum(.08,.5+grit)
    for a in np.linspace(.05,end*.97,13):
        x += .56*ring(t,a+rand(-.013,.013),rand(240,390),.024,(1,2.24,4.7))
    return tension*(drive(x,1.9)+.24*wind(t,1700,5600)+.31*drop(t,152,83,end,end,0,end*.8)+.6*dust(t,0,end,49,450,3600,.005))

def quake(t,name):
    # 裂け目、土、火柱、雷鳴で反射の間隔も変える
    sec = t[-1]
    x = body(t,0,164,.18)+1.3*burst(t,490,8100,.046)
    x += .78*drive(wind(t,48,255),2.3)*decay(t,sec*.41,.035)
    x += .58*dust(t,.026,sec*.87,62,170,3200,.018)
    if name=='slam':
        x += .95*source(t,name,.86)+1.2*flame(t,.035,.55)
        x += .67*body(t,.094,212,.23)+.5*body(t,.29,145,.29)
    elif name=='pound':
        x += .86*source(t,name,.72)+.93*burst(t,140,610,.21)
        x += .7*dust(t,.072,.85,24,260,920,.026)+.47*body(t,.13,188,.12)
    elif name=='thunder':
        crack = 3.4*burst(t,960,12700,.074)+2.1*burst(t,170,1900,.19)
        x += crack+.69*later(crack,.021)+.43*later(crack,.076)
        for a in (.17,.36,.61,.94,1.18):
            x += (1.3-a)*drive(burst(t,65,330,.21,a,.045),2.6)
    else:
        for i,a in enumerate((0,.12,.29,.43,.64,.81,1.)):
            x += (1-.042*i)*(body(t,a,235-15*i,.12)+burst(t,390,4100-470*i,.067,a))
        x += .65*burst(t,52,195,.64,1,.11)
    return x

# 山の位置、風の幅、胴の中心、刃先の強さ
swings = dict(cut1_1=(.24,.048,329,1.18),cut1_2=(.253,.054,295,1.06),
    cut2_1=(.275,.066,245,.91),cut2_2=(.29,.071,211,.84),spin=(.36,.138,184,1),
    dash=(.27,.068,234,1.4),rise=(.27,.083,207,1.12),dodge=(.08,.043,310,.58),
    gale_1=(.16,.081,174,.88),gale_2=(.16,.091,150,.77))

def align(y,t,peaks):
    # 左右を合わせた30msの実効値で風の山を測る。二振りは別々に補正
    n = round(.03*SR)
    c = np.cumsum(np.r_[0,y.mean(1)**2])
    power = c[n:]-c[:-n]
    shifts = np.zeros(len(t))
    for p in peaks:
        i = max(0,round((p-.085)*SR))
        j = i+np.argmax(power[i:i+round(.14*SR)])
        shifts += (round(j+n/2-p*SR)/SR)*shape(abs(t-p),(0,1),(.04,1),(.16,0))
    return np.stack([np.interp(t+shifts,t,c,left=0,right=0) for c in y.T],1)

def make(name):
    k,sec,loud = sounds[name]; seed(k); t = clock(sec)
    wet = .16; dark = 3400
    if name in swings:
        p,w,f,e = swings[name]
        x = sweep(t,p,w,f,e)+.64*source(t,name,1)*swell(t,p,w*2)
        if name=='spin': x += .62*flame(t,.246,.34)+.46*sweep(t,.67,.13,155,.5)
        if name=='rise': x += .93*flame(t,.241,.29)
        if name=='dash': x += .57*wind(t,90,1350)*swell(t,.33,.15)
        if name.startswith('gale'): x += .57*sweep(t,.312,.114,138,.43)
    elif name=='air':
        x = sweep(t,.19,.049,338,1.3)+1.12*sweep(t,.53,.072,239,1.1)+.56*source(t,name,1)
    elif name in ('blaze','ghost'):
        ghost = name=='ghost'
        x = .56*flame(t,0,.39 if ghost else .23)
        for i,a in enumerate(np.linspace(0,.56 if ghost else .21,6)):
            x += (1-.076*i)*(.68*body(t,a,rand(165,287),.038)+1.94*burst(t,550,6700,.015,a))
        if ghost:
            x += .46*voice(t,116,[(330,5,1),(710,6,.56),(1350,9,.34)],1.32-.64*t)*swell(t,.61,.31)
            wet = .17
    elif name=='charge':
        env = shape(t,(0,.02),(.75,.36),(1.19,.68),(1.35,1),(1.53,0))
        x = env*(drive(wind(t,112,390),2)+wind(t,760,4800)+.65*source(t,name,1))
        x += .76*sweep(t,.91,.059,257)+.7*flame(t,1.29,.084)
    elif name in ('pound','slam','sink','thunder'):
        x = quake(t,name); wet = .155
        if name=='slam': x += 1.13*burst(t,1050,6800,.078)+.7*wind(t,730,3600)*swell(t,.29,.155)
        if name=='sink': x += .89*dust(t,.02,1.42,43,730,5100,.023)
        if name=='pound': x += 1.24*burst(t,460,3200,.083)+.64*dust(t,.065,.62,18,660,3300,.012)
    elif name.startswith('hurt'):
        f = 182 if k==113 else 156
        x = body(t,0,f,.074)+.83*burst(t,280,3200,.029)+.51*source(t,name,.73)
        x += .72*wind(t,315,1100)*swell(t,.119,.045)+.28*dust(t,.018,.19,9,460,2300)
        wet = .09; dark = 1600
    elif name.startswith('guard') or name in ('breach','fall'):
        f = {115:322,116:273,117:215,126:158}[k]
        x = body(t,0,f*.79,.122)+.86*source(t,name,.8)+burst(t,1050,8400,.033)
        x += .69*ring(t,.003,f*4.2,.16,(1,1.024,1.78,2.54,3.21))
        x += .87*ring(t,0,f,.24,(1,1.017,2.53,4.78,7.49,11.6))
        x += .53*dust(t,.012,sec*.69,12 if sec<1 else 38,630,7200,.012)
        if name=='breach':
            x += .84*burst(t,360,4600,.154,.04)+.69*body(t,.081,169,.21)
            for a in (.054,.13,.22,.38): x += .48*ring(t,a,rand(470,960),.16)
        if name=='fall':
            for a,f,g in [(.18,320,.64),(.39,212,.92),(.61,151,1.14),(.91,270,.49),(1.18,190,.33)]:
                x += g*(body(t,a,f,.125)+.68*ring(t,a,2.9*f,.18)+burst(t,360,3900,.06,a))
    elif name=='leap':
        x = .6*creak(t,.396)+sweep(t,.56,.071,282)+.82*body(t,.98,190,.085)
        x += .53*source(t,name,1)+.79*burst(t,310,3300,.038,.98)
    elif name in ('roar','howl','screech'):
        spider = name=='screech'; giant = name=='howl'
        u = t/sec
        curve = shape(u,(0,.61),(.16,1.17),(.28,.97),(.47,1.21),(.74,.84),(1,.48))
        env = shape(u,(0,0),(.083,.86),(.23,.68),(.39,1),(.66,.77),(.87,.29),(1,0))
        x = voice(t,74 if giant else 93,[(252,4,1),(515,5,.75),(960,6,.44)],curve)
        if spider or giant:
            x += .84*voice(t,324 if spider else 124,[(590,6,.89),(1180,7,1),(1750,8,.55)],curve[::-1])
            x += .53*voice(t,419 if spider else 58,[(392,4,.82),(860,7,.63),(1510,7,.68)],curve)
        x = env*(x+.46*wind(t,520,2700))+.42*drop(t,177,51,.21,.56,0,.057)+.41*dust(t,.08,sec*.87,36,160,1260,.021)
        if name=='roar': x += 1.45*sweep(t,1.14,.069,171)
        if spider: x = eq(x,('bell',2900,.93,-10),('low',4800,.7))
        wet = .16; dark = 2400
    elif name in ('knell','take'):
        big = name=='knell'
        x = .31*ring(t,.021,741 if big else 1090,.75 if big else .34,(1,1.011,1.57,2.48),.007)
        x += .87*ring(t,.016,153 if big else 386,1.37 if big else .51,(1,1.013,2.08,2.81,4.32,6.15),.01)
        for a,g in ([(0,1),(.95,.76),(1.25,1.06)] if big else [(0,.91)]):
            x += g*(body(t,a,148,.185)+.79*burst(t,210,2350,.053,a)+.63*drop(t,142,55,.036,.29,a))
        x += .24*dust(t,.035,.46,13,500,4200)
        if not big: x += .7*sweep(t,.23,.124,253,.59)
        wet = .26
    elif name=='gust':
        x = sweep(t,.108,.075,210,.67)+.81*body(t,.032,176,.089)+.68*burst(t,270,2080,.088,.032)
    elif name=='draw': x = creak(t,1.3)
    elif name=='storm':
        x = body(t,0,195,.17)+1.17*burst(t,540,6200,.096)+.76*ring(t,.008,247,.24,(1,2.014,3.07,4.14))
        x += .49*dust(t,.02,.38,17,630,6100)
        # 矢ごとに速さと通過音を変える
        for a in np.linspace(.42,1.98,42):
            i = round(a*SR); s = t[:min(len(t)-i,round(.28*SR))]
            w = rand(.019,.053); p = rand(.058,.103)
            hz = rand(930,3100)*(1-.42*np.tanh((s-p)/w))
            x[i:i+len(s)] += rand(.22,.6)*swell(s,p,w)*(wind(s,600,7500)+.23*osc(s,hz)+.12*osc(s,hz*1.73))
        x += .63*drive(wind(t,150,550),1.7)*shape(t,(.42,0),(.71,1),(1.52,.8),(2.23,0))
    elif name=='still':
        x = .74*sweep(t,.091,.084,176,.5)+.87*drop(t,210,46,.135,.32,0,.026)
        x += .36*ring(t,.041,620,.46,(1,1.009,1.81,2.77),.026)+.48*burst(t,68,270,.49,0,.11)
        wet = .27; dark = 1450
    elif name=='snap' or name.startswith('pop'):
        a = .17 if name=='snap' else 0
        r = 1.46 if a else (1,1.28,1.65)[k-133]
        x = .81*body(t,a,185*r,.061)+r*burst(t,740*r,6300*r,.032/r,a)
        x += .71*ring(t,a,510*r,.091,(1,1.63,2.9,4.36))+.34*dust(t,a+.01,a+.16,13,950,7800)
        if a: x += .63*sweep(t,.165,.047,338,1.24)
        wet = .11
    elif name=='glint':
        x = ring(t,.007,2580,.113,(1,1.018,1.32,1.71,1.89))+.39*burst(t,2600,5200,.028)
        x += .057*body(t,0,392,.033)+.25*dust(t,.016,.09,6,2500,4900,.004)
        dark = 5200
    elif name=='deal':
        x = .32*ring(t,.183,1330,.26,(1,1.017,2.22,3.13))
        for i,a in enumerate((0,.09,.18)):
            x += .7*body(t,a,268-24*i,.039)+.89*burst(t,980,7400,.022,a)+.39*dust(t,a+.005,a+.071,7,1900,7200,.003)
    elif name=='bump':
        x = body(t,0,189,.081)+.65*ring(t,.009,342,.12)+burst(t,360,2700,.037)+.42*dust(t,.022,.18,8,350,1650)
    elif name in ('silk','splat'):
        spit = name=='silk'
        x = .69*sweep(t,.057,.036,406,1.29) if spit else body(t,0,244,.066)+burst(t,450,3700,.048)
        for a in np.linspace(.009,.2 if spit else .29,15):
            f = rand(480,1720)
            x += .24*drive(drop(t,f,2.6*f if spit else .24*f,rand(.005,.022),.018,a),1.6)
        if spit: x += .31*drive(burst(t,190,440,.085,.014,.032),2)
        x += .46*dust(t,.028,.28,19,420,4700,.007)
        wet = .09
    elif name=='stab':
        x = body(t,0,204,.134)+1.32*burst(t,870,9900,.034)+.63*ring(t,.004,487,.083)
        x += .71*burst(t,260,1560,.083,.016)+.66*dust(t,.017,.393,21,530,6600,.011)
    elif name=='skitter':
        x = 0
        for a in (0,.042,.093,.132,.194):
            x += .31*body(t,a,rand(290,430),.012)+burst(t,1700,7900,.009,a)+.51*dust(t,a+.004,a+.034,4,1200,5600,.003)
        wet = .08
    else: raise ValueError(name)
    y = room(x,size=.75+sec*.25,length=min(.87,sec*.51),dark=dark,wet=wet)
    if name in swings or name=='air':
        y = align(y,t,(.19,.53) if name=='air' else (swings[name][0],))
    save(name,y,loud,fade=min(.12,.095*sec))

if __name__=='__main__':
    names = sys.argv[1:] or sounds
    unknown = set(names)-sounds.keys()
    if unknown: sys.exit('未登録の音 '+', '.join(sorted(unknown)))
    for name in names: make(name)
