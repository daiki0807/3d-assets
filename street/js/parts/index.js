// 一覧に出す小物。look は見る高さ、far はカメラまでの距離
const def = (id, label, look, far, usageHint, originNote = '接地面の中央 (0, 0, 0) / +Z正面') => ({
  id, label, fileName: `street_${id}.glb`, originNote, usageHint, cameraPos: [far * .62, look + far * .3, far * .74], cameraTarget: [0, look, 0],
});

export const STREET_DEFINITIONS = [
  def('bicycle', '自転車', .5, 2.6, '駅前・店先・住宅街向け。車体の色は Street_Frame の材質で変えられます', '車体中央の接地面 (0, 0, 0) / +Z前'),
  def('cycle_shelter', '駐輪場', 1.1, 6.4, '公園・学校・マンション向け。自転車が6台入ります'),
  def('postbox', '郵便ポスト', .7, 2.7, '歩道・店先向け'),
  def('sign_stop', '標識（止まれ）', 1.5, 4.6, '交差点の手前向け'),
  def('sign_speed30', '標識（最高速度30）', 1.5, 4.6, '生活道路・通学路向け'),
  def('sign_crosswalk', '標識（横断歩道）', 1.5, 4.6, '横断歩道のわき向け'),
  def('curve_mirror', 'カーブミラー', 1.7, 5.2, '見通しの悪い角向け'),
  def('guardrail', 'ガードレール', .4, 5.2, '長さ約4m。横に並べてつなげます。+Zが車道側'),
  def('shop_board', '立て看板', .5, 2.3, 'カフェ・食堂の店先向け'),
  def('nobori_ramen', 'のぼり旗（ラーメン）', 1.25, 4.2, '店先向け', '竿の根元 (0, 0, 0) / +Z正面'),
  def('nobori_welcome', 'のぼり旗（いらっしゃいませ）', 1.25, 4.2, '店先向け', '竿の根元 (0, 0, 0) / +Z正面'),
  def('nobori_open', 'のぼり旗（営業中）', 1.25, 4.2, '店先向け', '竿の根元 (0, 0, 0) / +Z正面'),
  def('traffic_cone', '三角コーン', .33, 1.9, '工事・駐車場向け。街では攻撃で飛びます'),
  def('cardboard_box', '段ボール箱', .16, 1.4, '店の裏口・倉庫向け。街では攻撃で飛びます'),
];
