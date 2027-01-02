// 軽くするための道具。残像と影には、主人公の細かい形はいらないので、点をまとめた粗い形を1つ作って使う
import * as THREE from 'three';

export const LITE = { echo: 62, shadow: 84 };  // 体の高さを、いくつに分けるか（大きいほど細かく、重い）

/** 同じ骨で動く形をひとまとめにして、近くの点どうしをくっつける。{ geometry, meshes: まとめた元の形 } */
function thin(root, parts) {
  const meshes = []; root.traverse(o => { if (o.isSkinnedMesh && (!meshes.length || o.parent === meshes[0].parent && o.skeleton === meshes[0].skeleton && o.bindMatrix.equals(meshes[0].bindMatrix))) meshes.push(o); }); if (!meshes.length) return null;
  const box = new THREE.Box3(), size = new THREE.Vector3(); for (const m of meshes) { if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); box.union(m.geometry.boundingBox); } box.getSize(size); const cell = Math.max(size.x, size.y, size.z) / parts;
  const seen = new Map(), pos = [], bone = [], weight = [], index = [], used = new Set();
  for (const m of meshes) {
    const { position: P, skinIndex: I, skinWeight: W } = m.geometry.attributes, to = new Uint32Array(P.count), ids = m.geometry.index, n = ids ? ids.count : P.count;
    for (let i = 0; i < P.count; i++) {  // いちばん強くついている骨が違う点は、近くてもくっつけない（腕と胴がつながらないように）
      const w = [W.getX(i), W.getY(i), W.getZ(i), W.getW(i)], b = [I.getX(i), I.getY(i), I.getZ(i), I.getW(i)], x = P.getX(i), y = P.getY(i), z = P.getZ(i), key = `${Math.round(x / cell)},${Math.round(y / cell)},${Math.round(z / cell)},${b[w.indexOf(Math.max(...w))]}`;
      let k = seen.get(key); if (k === undefined) { seen.set(key, k = pos.length / 3); pos.push(x, y, z); bone.push(...b); weight.push(...w); } to[i] = k;
    }
    for (let i = 0; i < n; i += 3) { const [a, b, c] = [0, 1, 2].map(j => to[ids ? ids.getX(i + j) : i + j]); if (a === b || b === c || a === c) continue; const key = [a, b, c].sort((p, q) => p - q).join(); if (used.has(key)) continue; used.add(key); index.push(a, b, c); }
  }
  const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)).setAttribute('skinIndex', new THREE.Uint16BufferAttribute(bone, 4)).setAttribute('skinWeight', new THREE.Float32BufferAttribute(weight, 4)); geometry.setIndex(index); geometry.computeVertexNormals(); return { geometry, meshes };
}

/** 残像に使う粗い形。まとめた元の形は何番目か（root を順にたどったとき）も返す */
export const ghostly = root => { const t = thin(root, LITE.echo); if (!t) return null; const order = []; root.traverse(o => order.push(o)); return { geometry: t.geometry, at: t.meshes.map(m => order.indexOf(m)) }; };

/** 影だけを落とす粗い形を足し、元の形は影を落とさないようにする。画面には映らない */
export function shade(root) {
  const t = thin(root, LITE.shadow); if (!t) return; const [m] = t.meshes, o = new THREE.SkinnedMesh(t.geometry, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); o.name = 'shade'; o.position.copy(m.position); o.quaternion.copy(m.quaternion); o.scale.copy(m.scale); o.bind(m.skeleton, m.bindMatrix); o.castShadow = true; o.frustumCulled = false; for (const s of t.meshes) s.castShadow = false; m.parent.add(o);
}

/** 主人公の明かりの数を、いつも同じにする。明かりの数が変わると、three.js が画面じゅうの描き方を作り直して、しばらく止まるため */
export function createLamps(scene) {
  const spare = new THREE.PointLight(0, 0, 1), sets = new Map(), find = () => { const s = new Set(); scene.traverse(o => { if (o.isPointLight && o !== spare) s.add(o); }); return s; }; scene.add(spare);
  return {
    /** make の間に増えた明かりを、id の主人公のものとしておぼえる */
    gather(id, make) { const was = find(), made = make(); const own = [...find()].filter(l => !was.has(l)); for (const l of own) l.visible = false; /* 読み込みの途中で別の人が選ばれても、数が増えないように */ sets.set(id, own); return made; },
    /** id の主人公の明かりだけをつける */
    only(id) { for (const [k, all] of sets) for (const l of all) l.visible = k === id; spare.visible = !sets.get(id)?.length; },
  };
}

/** 大きな絵を半分の細かさにする（スマホ用。もとのファイルは変えない）。画面では小さく映る敵に使う */
export function slim(gltf, from = 1024) {
  const done = new Set(); gltf.scene.traverse(o => { for (const m of [o.material].flat()) for (const t of Object.values(m ?? {})) {
    const i = t?.isTexture && t.image; if (!i || done.has(t.source) || Math.max(i.width, i.height) < from) continue; done.add(t.source);
    const c = document.createElement('canvas'); c.width = i.width / 2; c.height = i.height / 2; const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(i, 0, 0, c.width, c.height); t.source.data = c; t.source.needsUpdate = true;
  } }); return gltf;
}
