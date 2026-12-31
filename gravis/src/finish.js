import * as T from 'three'
// What the armor reflects. Gloss only reads when there is something to mirror:
// a bright horizon, building silhouettes, a key light and two long rim lights.
export const LOOKS = {
  day: { zenith: 0x3f7fd0, horizon: 0xe6f1fb, ground: 0x4d5258, city: 0x59626e, windows: 0x9fc4e6, key: 0xfff4de, power: 7, rim: 2.4, lit: .35 },
  golden: { zenith: 0x4a5f9c, horizon: 0xffc48a, ground: 0x463c3a, city: 0x43384a, windows: 0xffd596, key: 0xffb869, power: 8, rim: 2.2, lit: .5 },
  night: { zenith: 0x0b1230, horizon: 0x36456f, ground: 0x15181f, city: 0x0a0e1b, windows: 0xffcf8a, key: 0xbcd2ff, power: 2.6, rim: 1.5, lit: 1.5 },
  rooftop: { zenith: 0x0c1a44, horizon: 0xff8a5c, ground: 0x18202e, city: 0x0b1430, windows: 0x8cc6ff, key: 0xffecd6, power: 7, rim: 3.2, lit: 1.1 }
}
export function heroEnvironment(renderer, name = 'day') {
  const l = LOOKS[name] || LOOKS.day, c = k => ({ value: new T.Color(l[k]) })
  const scene = new T.Scene()
  const sky = new T.Mesh(new T.SphereGeometry(10, 64, 32), new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false,
    uniforms: { zenith: c('zenith'), horizon: c('horizon'), ground: c('ground'), city: c('city'), windows: c('windows'), key: c('key'), power: { value: l.power }, rim: { value: l.rim }, lit: { value: l.lit } },
    vertexShader: 'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 p;uniform vec3 zenith,horizon,ground,city,windows,key;uniform float power,rim,lit;
    float hash(float n){return fract(sin(n*91.7)*4375.5);}
    float box(vec2 q,vec2 s,float e){vec2 d=abs(q)-s;return 1.-smoothstep(-e,e,max(d.x,d.y));}
    void main(){vec3 d=normalize(p);float h=d.y,a=atan(d.x,d.z);
     vec3 col=mix(horizon,zenith,pow(clamp(h,0.,1.),.45));
     col=mix(col,ground*(.55+.9*exp(h*5.)),smoothstep(.0,-.03,h));
     float n=a*5.4,i=floor(n),top=.07+.36*pow(hash(i+3.),1.8);
     float wall=step(h,top)*step(-.01,h)*step(.05,fract(n));
     vec2 w=vec2(fract(n*6.),fract(h*42.));
     float on=step(.52,hash(i*17.+floor(n*6.)*3.1+floor(h*42.)*7.7))*box(w-.5,vec2(.33,.30),.05);
     col=mix(col,city+windows*on*lit,wall);
     vec2 k=vec2(a-.72,h-.62);col+=key*power*box(k,vec2(.34,.15),.04);
     col+=key*rim*box(vec2(abs(a)-2.35,h-.28),vec2(.07,.42),.03);
     col+=mix(key,vec3(.55,.8,1.),.7)*rim*.6*box(vec2(a+1.15,h-.35),vec2(.10,.36),.04);
     gl_FragColor=vec4(col,1.);}`
  }))
  scene.add(sky)
  const pmrem = new T.PMREMGenerator(renderer), target = pmrem.fromScene(scene, 0, .1, 30)
  pmrem.dispose(); sky.geometry.dispose(); sky.material.dispose()
  return target
}
// Applied to every hero material in both the viewer and the town.
export function polish(body, texture, strength = 1) {
  body.traverse(o => {
    if (!o.isMesh) return
    const m = o.material
    m.envMap = texture; m.envMapIntensity = strength * (/Suit|Rubber|Scarf/.test(m.name) ? .55 : 1)
    for (const t of [m.normalMap, m.roughnessMap]) if (t) t.anisotropy = 4
    m.needsUpdate = true
  })
}
