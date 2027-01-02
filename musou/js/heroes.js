// 主人公ごとの技・モデル・画面の言葉。動きの進め方は hero.js、矢は bow.js が受け持つ

// 技: 使う動き（書かなければ「斬る」）とその動きの範囲（秒）、速さ、当たる時刻（元の動きの秒）、届く距離と角度（片側・ラジアン）、威力、ふき飛ばし、sweep は刀が通った順に当たる、through は駆けぬけた道の両わきに当たる、lunge はふみこみの倍率、steer はこの時刻まで向きを変えられる、impact は地面をたたく時刻、lift は打ち上げる速さ、aloft は浮いた敵だけに当たる、sky は宙にいて攻撃を受けない時刻、until は次の技へつなげる終わり（すぎたら free から3連撃へ）、free は動ける時刻
const KAGERO = {
  cut1: { from: .70, to: 1.30, rate: 1.35, hit: [.97, 1.10], reach: 2.5, arc: 1.0, power: 1, push: 3.2, chain: 1.14, next: 'cut2' },
  cut2: { from: 1.72, to: 2.50, rate: 1.45, hit: [2.06, 2.20], reach: 2.8, arc: 1.0, power: 1, push: 4.6, chain: 2.24, next: 'spin' },
  spin: { clip: 'SpinSlash', from: 0, to: 1.28, rate: 1.12, hit: [.20, .62], sweep: true, lunge: 1, fade: .05, reach: 3.1, arc: Math.PI, power: 2, push: 12, blow: true, chain: .76, next: 'cut1' },
  dash: { clip: 'DashSlash', from: 0, to: 1.12, rate: 1, hit: [.13, .46], through: true, lunge: 1, fade: .05, reach: 2.1, arc: 1.75, power: 1, push: 2, chain: .68, next: 'cut1' },
  rise: { clip: 'RisingSlash', from: 0, to: 1.5, rate: 1.05, hit: [.24, .42], lunge: 1, reach: 3, arc: 1.3, power: 1, push: 0, blow: true, lift: 8, sky: [.24, 1.12], chain: .6, until: .92, free: 1.2, next: 'air' },
  air: { clip: 'AirSlash', from: 0, to: 1.22, rate: 1, hit: [.08, .30], aloft: true, lunge: 1, fade: .06, impact: .62, reach: 3, arc: Math.PI, power: 1, push: .6, blow: true, lift: 2.6, sky: [0, .62], chain: .9, free: .95, next: 'cut1' },
  special: { clip: 'HelmSplit', from: 0, to: 2.42, rate: 1, hit: [9, 9], lunge: 1, fade: .1, steer: .85, impact: 1.5, reach: 8, power: 12, push: 9, blow: true, chain: 2.02, next: 'cut1' },
};

// 弓の技: time は [技の時刻, 動きの時刻] の対応（引ききって止まる所を縮め、速く射る）、loose は矢を放つ時刻、shot は放つ矢（count 本数、spread 左右の広がり（片側・ラジアン）、power、push、pierce 貫く数、blow、speed 秒速、range 飛ぶ距離、lord 骸大将への1本ごとの威力、seek 浮いた敵を追う、rain 空から降らせる）
const quick = [[0, .66], [.15, 1.10], [.18, 1.42], [.21, 1.455], [.29, 1.53], [.62, 1.86], [1.15, 2.55]];
const HAYATE = {
  cut1: { clip: 'Shoot', time: quick, from: 0, to: 1.1, rate: 1, hit: [9, 9], lunge: 1, fade: .07, loose: .205, shot: { count: 1, spread: 0, power: 2, push: 3.4, pierce: 3, lord: .8, speed: 40, range: 19 }, chain: .33, next: 'cut2' },
  cut2: { clip: 'Shoot', time: quick, from: 0, to: 1.1, rate: 1, hit: [9, 9], lunge: 1, fade: .07, loose: .205, shot: { count: 1, spread: 0, power: 2, push: 3.4, pierce: 3, lord: .8, speed: 40, range: 19 }, chain: .33, next: 'spin' },
  spin: { clip: 'Shoot', time: [[0, .60], [.24, 1.12], [.34, 1.40], [.38, 1.455], [.48, 1.54], [.80, 1.86], [1.35, 2.55]], from: 0, to: 1.3, rate: 1, hit: [9, 9], lunge: 1, fade: .08, loose: .375, shot: { count: 7, spread: .52, power: 2, push: 8, pierce: 2, blow: true, lord: .36, speed: 38, range: 13 }, chain: .62, next: 'cut1' },
  dash: { clip: 'Dash', from: .16, to: 1.10, rate: 1.15, hit: [.22, .60], through: true, lunge: 1, fade: .05, reach: 1.9, arc: 1.75, power: 1, push: 2, chain: .72, next: 'cut1' },
  rise: { clip: 'Leap', from: .04, to: 1.44, rate: 1.05, hit: [.22, .38], lunge: 1, fade: .05, reach: 3.3, arc: Math.PI, power: 1, push: 0, blow: true, lift: 6, sky: [.20, 1.08], chain: .58, until: .88, free: 1.16, next: 'air' },
  air: { clip: 'AirShot', from: 0, to: 1.2, rate: 1, hit: [9, 9], lunge: 1, fade: .08, loose: .345, shot: { count: 9, spread: .7, power: 2, push: 5, pierce: 1, blow: true, lord: .33, speed: 34, range: 9, seek: true }, sky: [0, .72], chain: .88, free: .92, next: 'cut1' },
  special: { clip: 'SkyShot', from: 0, to: 2.35, rate: 1, hit: [9, 9], lunge: 1, fade: .1, steer: .9, loose: 1.405, shot: { rain: true, count: 64, reach: 9.5, power: 12, push: 3 }, impact: 1.405, chain: 1.84, next: 'cut1' },
};

// 槍の技: 刀より遠くまで届き、ひと振りは少しおそい。払いは石突きの近くを持って振る
const AETHER = {
  cut1: { clip: 'Sweep', from: .05, to: 1.03, rate: 1.2, hit: [.30, .44], lunge: 1.2, reach: 3.3, arc: 1.15, power: 1, push: 3.6, chain: .53, free: .68, next: 'cut2' },
  cut2: { clip: 'Return', from: 0, to: 1.03, rate: 1.2, hit: [.24, .38], lunge: 1.2, reach: 3.4, arc: 1.15, power: 1, push: 4.6, chain: .49, free: .66, next: 'spin' },
  spin: { clip: 'Whirl', from: 0, to: 1.28, rate: 1.12, hit: [.20, .62], sweep: true, lunge: 1, reach: 3.7, arc: Math.PI, power: 2, push: 8.5, blow: true, chain: .78, free: .92, next: 'cut1' },
  dash: { clip: 'Lunge', from: 0, to: 1.18, rate: 1, hit: [.13, .46], through: true, lunge: 1, reach: 2.6, arc: 1.5, power: 1, push: 2, chain: .68, free: .80, next: 'cut1' },
  rise: { clip: 'Vault', from: 0, to: 1.5, rate: 1.05, hit: [.24, .42], lunge: 1, reach: 3.3, arc: 1.3, power: 1, push: 0, blow: true, lift: 8, sky: [.24, 1.12], chain: .6, until: .92, free: 1.2, next: 'air' },
  air: { clip: 'Dive', from: 0, to: 1.28, rate: 1, hit: [.08, .30], aloft: true, lunge: 1, impact: .62, reach: 3.3, arc: Math.PI, power: 1, push: .6, blow: true, lift: 2.6, sky: [0, .62], chain: .9, free: .98, next: 'cut1' },
  special: { clip: 'Skyfall', from: 0, to: 2.45, rate: 1, hit: [9, 9], lunge: 1, fade: .1, steer: .85, impact: 1.5, reach: 8, power: 12, push: 9, blow: true, chain: 2.06, free: 2.12, next: 'cut1' },
};

// 格闘の技: 届く距離は短いが、次の技へつながるのが早い。必殺は、まわりの敵を重力で浮かせて引き寄せてからたたきつける（gravity.js）
const GRAVIS = {
  cut1: { clip: 'Straight', from: 0, to: .82, rate: 1.25, hit: [.17, .28], lunge: 1.4, reach: 2.5, arc: 1.0, power: 1, push: 3.4, chain: .38, free: .54, next: 'cut2' },
  cut2: { clip: 'Hook', from: 0, to: .86, rate: 1.25, hit: [.16, .27], lunge: 1.4, reach: 2.6, arc: 1.15, power: 1, push: 4.6, chain: .38, free: .56, next: 'spin' },
  spin: { clip: 'Round', from: 0, to: 1.08, rate: 1.12, hit: [.25, .42], lunge: 1, reach: 2.9, arc: Math.PI, power: 2, push: 9, blow: true, chain: .62, free: .76, next: 'cut1' },
  dash: { clip: 'Strike', from: 0, to: 1.18, rate: 1, hit: [.13, .46], through: true, lunge: 1, reach: 2.1, arc: 1.75, power: 1, push: 2, chain: .68, free: .80, next: 'cut1' },
  rise: { clip: 'Upper', from: 0, to: 1.5, rate: 1.05, hit: [.24, .42], lunge: 1, reach: 2.9, arc: 1.3, power: 1, push: 0, blow: true, lift: 8, sky: [.24, 1.12], chain: .6, until: .92, free: 1.2, next: 'air' },
  air: { clip: 'Meteor', from: 0, to: 1.28, rate: 1, hit: [.08, .30], aloft: true, lunge: 1, impact: .62, reach: 3, arc: Math.PI, power: 1, push: .6, blow: true, lift: 2.6, sky: [0, .62], chain: .9, free: .98, next: 'cut1' },
  special: { clip: 'Collapse', from: 0, to: 2.48, rate: 1, hit: [9, 9], lunge: 1, fade: .1, steer: .85, impact: 1.5, reach: 8, power: 12, push: 9, blow: true, chain: 2.06, free: 2.12, next: 'cut1' },
};

// 銃の技: walk は撃ちながら歩く速さの倍率（体は hero.js の shoot が進める）、shots は弾を放つ時刻、near はこの距離より近ければ大型の構えも崩す、gain はゲージのたまり方の倍率、bomb はてき弾、beam は光線（until まで出る）。銃そのものは gun.js
const KESTREL = {
  cut1: { clip: 'Auto', from: 0, to: .4, rate: 1, hit: [9, 9], lunge: 1, walk: .52, shots: [.02, .12, .22, .32], shot: { count: 1, spread: .022, power: .7, push: 1.5, pierce: 1, lord: .17, speed: 62, range: 20, gain: .4 }, chain: .4, next: 'cut1' },
  shell: { clip: 'Shell', from: 0, to: .68, rate: 1, hit: [9, 9], lunge: 1, walk: .36, shots: [.03], shot: { count: 10, spread: .30, power: 1, push: 9, pierce: 2, blow: true, lord: .6, speed: 46, range: 8.5, near: 4.5, gain: .45 }, chain: .68, next: 'cut1' },
  dash: { clip: 'Slide', from: 0, to: 1.12, rate: 1.05, hit: [.13, .46], through: true, lunge: 1, loose: .36, shot: { count: 8, spread: .34, power: 1, push: 8, pierce: 2, blow: true, lord: .3, speed: 46, range: 8, near: 4, gain: .45 }, reach: 1.9, arc: 1.75, power: 1, push: 2, chain: .74, free: .86, next: 'cut1' },
  rise: { clip: 'Grenade', from: .04, to: .96, rate: 1, hit: [9, 9], lunge: 1, loose: .295, shot: { bomb: true, range: 8, reach: 2.7, power: 1, push: 1.5, lift: 8 }, chain: .74, free: .78, next: 'cut1' },
  special: { clip: 'Burst', from: 0, to: 2.52, rate: 1, hit: [9, 9], lunge: 1, fade: .1, steer: .9, loose: 1.30, shot: { beam: true, until: 2.02, reach: 11, power: 12, push: 9 }, impact: 1.30, chain: 2.34, free: 2.38, next: 'cut1' },
};

// 二丁拳銃の技: volley の間（from から to まで every 秒ごと）、左右交互に shot を撃つ。銃そのものは twin.js
const AXION = {
  cut1: { clip: 'Auto', from: 0, to: 3.2, rate: 1, fade: .13, hit: [9, 9], lunge: 1, walk: .68, shots: Array.from({ length: 32 }, (_, i) => .02 + i / 10), shot: { count: 1, spread: .016, power: .7, push: 1.5, pierce: 1, lord: .11, speed: 58, range: 16, gain: .4 }, chain: 3.2, next: 'cut1' },
  // 近づいた敵への3連の型（ガンフー）。打つ（hit・reach・arc）のと、撃つ（volley の at の時刻に、hands の手で）のを続ける。0 が右手、1 が左手。flow は、次の型へつなぐ敵までの近さ（m）
  kata1: { clip: 'Clash', from: 0, to: .66, rate: .94, hit: [.11, .20], lunge: 1.1, kata: true, reach: 1.9, arc: 1.2, power: .6, push: 2.2, volley: { at: [.24, .30, .36], hands: [0, 0, 0] }, shot: { spread: .02, power: .7, push: 1.5, pierce: 2, lord: .07, speed: 58, range: 9, gain: .4 }, chain: .42, free: .46, flow: 2.4, next: 'kata2' },
  kata2: { clip: 'Cross', from: 0, to: .84, rate: .84, hit: [.10, .28], lunge: 1.1, kata: true, reach: 2, arc: Math.PI, power: .6, push: 2.6, volley: { at: [.34, .34, .40, .40, .46, .46, .52, .52], hands: [0, 1, 0, 1, 0, 1, 0, 1] }, shot: { spread: .03, power: .7, push: 3, pierce: 2, lord: .07, speed: 58, range: 9, gain: .4 }, chain: .58, free: .60, flow: 3.2, next: 'kata3' },
  kata3: { clip: 'Wheel', from: 0, to: 1.10, rate: .90, hit: [.20, .42], lunge: 1, kata: true, reach: 2.3, arc: Math.PI, power: 1.1, push: 9, blow: true, volley: { at: [.60, .60, .66, .72, .72], hands: [0, 1, 1, 0, 1] }, shot: { spread: .02, power: 1, push: 6, pierce: 3, blow: true, lord: .09, near: 4, speed: 58, range: 12, gain: .45 }, chain: .84, free: .84, next: 'cut1' },
  dash: { clip: 'Pirouette', from: 0, to: 1.02, rate: 1.05, hit: [.13, .5], through: true, lunge: 1, volley: { from: .16, to: .62, every: .04 }, shot: { spread: .03, power: .8, push: 6, pierce: 2, blow: true, lord: .14, speed: 50, range: 9, near: 4, gain: .45 }, reach: 1.9, arc: 1.75, power: 1, push: 2, chain: .72, free: .82, next: 'cut1' },
  rise: { clip: 'Boost', from: 0, to: 1.44, rate: 1.05, hit: [.20, .36], lunge: 1, reach: 3, arc: Math.PI, power: 1, push: 0, blow: true, lift: 8, sky: [.20, 1.10], volley: { from: .44, to: .92, every: .06 }, shot: { seek: true, spread: .01, power: 1, push: 3, pierce: 1, blow: true, lord: .14, speed: 46, range: 9, gain: .45 }, chain: 1.16, free: 1.20, next: 'cut1' },
  special: { clip: 'Burst', from: 0, to: 2.6, rate: 1, hit: [9, 9], lunge: 1, fade: .1, steer: .9, loose: 1.30, shot: { beam: true, until: 2.06, reach: 10, power: 6, push: 9 }, impact: 1.30, chain: 2.38, free: 2.42, next: 'cut1' },
};

const dl = a => a.map(([k, t, touch]) => `<dt class="${touch ? 'touch' : 'mouse'}">${k}</dt><dd class="${touch ? 'touch' : 'mouse'}">${t}</dd>`).join('');
const help = (act, rise, riseText, more = [], touch = []) => dl([...more, ['WASD・矢印', '動く'], ['左クリック・J', `${act}（押しっぱなしで連続）`], ['F・L', riseText], ['スペース', '回避（敵の目が光った瞬間なら「見切り」）'], ['E・K', '必殺（ゲージ満タンのとき）'], ['右ドラッグ・Q・R', '見回す'], ['H', '遊んでいる間の、操作の表示を出す・消す'],
  ...touch, ['左のスティック', '動く', 1], [act, '押しっぱなしで連続', 1], [rise, riseText, 1], ['回避', 'すばやくかわす（光った瞬間なら「見切り」）', 1], ['必殺', 'ゲージ満タンのとき', 1], ['画面をなぞる', '見回す', 1]]);

export const HEROES = {
  kagero: { name: 'KAGERO', moves: KAGERO, clips: ['Slash', 'SpinSlash', 'DashSlash', 'RisingSlash', 'AirSlash', 'HelmSplit'], model: 'kagero/Kagero.glb', blade: true, cool: 0, aim: { near: 4.2, off: 1.9 }, back: 0, act: '斬る', rise: '打上', keys: { act: '斬る', run: '走って 斬る', dash: '突進斬り', up: '打ち上げ' }, press: '今のうちに斬りこめ', tip: '斬りどき',
    lead: '押し寄せるゾンビを斬りまくる、試作版。続けて斬ると3回目は回転斬り、走りこんで斬ると突進斬りになる。赤く光った敵は飛びかかってくる。大型の構えは打ち上げで崩し、赤い輪からは回避で逃げる。決まった数を倒すと、最後に骸大将（むくろだいしょう）が現れる。', help: help('斬る', '打上', '打ち上げ（続けて斬ると空中斬り）') },
  hayate: { name: 'HAYATE', moves: HAYATE, clips: ['Shoot', 'Dash', 'Leap', 'AirShot', 'SkyShot'], model: 'hayate/Hayate.glb', blade: false, cool: 1, aim: { near: 17, off: 1.05 }, back: 1.3, act: '射る', rise: '跳ぶ', keys: { act: '射る', run: '走って 射る', dash: '突進', up: '跳んで巻き上げ' }, press: '今のうちに射ぬけ', tip: '射どき',
    lead: '押し寄せるゾンビを光の矢で射ぬく、試作版。矢は敵を貫き、続けて射ると3回目は扇射ちになる。走りこんで射ると突進。囲まれたら跳んで巻き上げ、空中から射落とす。大型の構えは矢をはじくので、跳んで崩すか、背中をねらう。赤い輪からは回避で逃げる。決まった数を倒すと、最後に骸大将（むくろだいしょう）が現れる。', help: help('射る', '跳ぶ', '跳んで敵を巻き上げる（続けて射ると空中射ち）') },
  // smooth: 動きのつなぎ目・走り出し・止まり・向き直りを、なめらかにする（hero.js）。weapon: 光をまとう刃の場所（骨と、体の座標での握り・向き。blender/aether_rig.py と同じ）
  aether: { name: 'AETHER', moves: AETHER, clips: ['Sweep', 'Return', 'Whirl', 'Lunge', 'Vault', 'Dive', 'Skyfall', 'Evade'], model: 'aether/Aether.glb', blade: true, smooth: true, cool: 2, weapon: { bone: 'Glaive', grip: [-.223, .838, .008], blade: [-.26, -.62, .76], root: .56, tip: 1.18, size: .85, violet: true }, aim: { near: 5, off: 1.9 }, back: .5, act: '払う', rise: '打上', keys: { act: '払う', run: '走って 払う', dash: '突進突き', up: '打ち上げ' }, press: '今のうちに突きこめ', tip: '突きどき',
    lead: '押し寄せるゾンビを光る槍でなぎ払う、試作版。刀より遠くまで届き、続けて払うと3回目は一回転のなぎ払い、走りこんで払うと突進突きになる。赤く光った敵は飛びかかってくる。大型の構えは打ち上げで崩し、赤い輪からは回避で逃げる。決まった数を倒すと、最後に骸大将（むくろだいしょう）が現れる。', help: help('払う', '打上', '打ち上げ（続けて払うと、空中で回して突き下ろす）') },
  // fist: 武器を持たず、両手と蹴り足に重力の光をまとう（gravity.js）。motions: 動きだけのファイル（モデルは街などでも使うので変えない）
  gravis: { name: 'GRAVIS', moves: GRAVIS, clips: ['Straight', 'Hook', 'Round', 'Strike', 'Upper', 'Meteor', 'Collapse', 'Evade'], model: 'gravis/Gravis.glb', motions: 'gravis/Fight.glb', blade: true, fist: true, smooth: true, cool: 1, aim: { near: 4.2, off: 1.9 }, back: 0, act: '打つ', rise: '打上', keys: { act: '打つ', run: '走って 打つ', dash: '飛びこみ', up: '打ち上げ' }, press: '今のうちに打ちこめ', tip: '打ちどき',
    lead: '押し寄せるゾンビを、重力をまとった拳と蹴りで打ちくだく、試作版。届く距離は短いが、技のつながりが早い。続けて打つと3回目は回し蹴り、走りこんで打つと飛びこみパンチになる。必殺は、まわりの敵を浮かせて引き寄せ、まとめて地面へたたきつける。大型の構えは打ち上げで崩し、赤い輪からは回避で逃げる。決まった数を倒すと、最後に骸大将（むくろだいしょう）が現れる。', help: help('打つ', '打上', '打ち上げ（続けて打つと、空中からたたきつける）') },
  // gun: 連写とショットガンを切りかえる銃（gun.js）。strides: 撃ちながら歩くときの下半身の動き（0 が前、左回りに45度ずつ）。上半身に重ねる。runup: 走りこみの突進は出さず、走りながら撃てるようにする
  kestrel: { name: 'KESTREL', moves: KESTREL, clips: ['Auto', 'Shell', 'Grenade', 'Slide', 'Burst', 'Evade'], strides: [0, 1, 2, 3, 4, 5, 6, 7].map(i => 'Stride' + i), model: 'kestrel/Kestrel.glb', blade: false, gun: true, smooth: true, runup: 1e9, cool: 1, aim: { near: 15, off: 1.35 }, back: 1, act: '撃つ', rise: 'てき弾', keys: { act: '撃つ（歩きながらでも）', run: '回避中に 撃つ', dash: 'すべりこみ', up: 'てき弾' }, press: '今のうちに撃ちこめ', tip: '撃ちどき',
    lead: '押し寄せるゾンビを銃で撃ちまくる、試作版。銃は、遊んでいる間いつでも切りかえられる。連写は、歩きながら遠くの敵を撃ち続けられる。ショットガンは近いほど強く、まとめてふき飛ばす。大型の構えは連写の弾をはじくので、てき弾か、近くからのショットガンで崩す。赤い輪からは回避で逃げる。決まった数を倒すと、最後に骸大将（むくろだいしょう）が現れる。', help: help('撃つ', 'てき弾', 'てき弾（爆発で打ち上げ、構えを崩す）', [['C', '連写とショットガンを切りかえる']], [['切替', '連写とショットガンを切りかえる', 1]]) },
  // twin: 両手に拳銃を持つ（twin.js）。撃ちながら歩く仕組みは KESTREL と同じ
  axion: { name: 'AXION', moves: AXION, clips: ['Auto', 'Clash', 'Cross', 'Wheel', 'Settle', 'Pirouette', 'Boost', 'Burst', 'Evade'], strides: [0, 1, 2, 3, 4, 5, 6, 7].map(i => 'Stride' + i), model: 'axion/Axion.glb', blade: false, gun: true, twin: true, smooth: true, waist: true, pace: 4, runup: 1e9, cool: 0, aim: { near: 13, off: 1.5 }, back: .8, act: '撃つ', rise: '噴射', keys: { act: '撃つ（歩きながらでも）', run: '回避中に 撃つ', dash: '回り撃ち', up: '噴射で跳ぶ' }, press: '今のうちに撃ちこめ', tip: '撃ちどき',
    lead: '押し寄せるゾンビを二丁拳銃で撃ちぬく、試作版。右手と左手が、それぞれ別の敵をねらう。歩きながら撃つ足が速いかわりに、弾の届く距離は KESTREL より短い。近づいた敵には、銃身の払い・回り打ち・回し蹴りと零距離の射撃を続ける。回避中に撃つと、回りながらまわり全部を撃つ。囲まれたら背中の噴射で跳び、浮かせた敵を撃ち落とす。大型の構えは正面からの弾をはじくので、噴射で跳んで崩す。赤い輪からは回避で逃げる。決まった数を倒すと、最後に骸大将（むくろだいしょう）が現れる。', help: help('撃つ', '噴射', '噴射で跳ぶ（まわりの敵を浮かせて撃ち落とし、構えを崩す）', [['回避中に撃つ', '回り撃ち'], ['近くの敵に撃つ', '体術と射撃の3連']], [['回避中に撃つ', '回り撃ち', 1], ['近くの敵に撃つ', '体術と射撃の3連', 1]]) },
};
