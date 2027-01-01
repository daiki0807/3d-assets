// 効果音。音のファイルは使わず、その場で作る
export function createSound() {
  let c, out, hiss, on = true;
  const env = (g, t, a, v, d) => { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + a); g.gain.exponentialRampToValueAtTime(.0001, t + a + d); };
  const noise = (f0, f1, q, v, a, d) => { if (!c || !on) return; const t = c.currentTime, s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = hiss; f.type = 'bandpass'; f.Q.value = q; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + a + d); env(g, t, a, v, d); s.connect(f).connect(g).connect(out); s.start(t, Math.random()); s.stop(t + a + d + .05); };
  const tone = (f0, f1, v, d, type = 'sine') => { if (!c || !on) return; const t = c.currentTime, o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + d); env(g, t, .004, v, d); o.connect(g).connect(out); o.start(t); o.stop(t + d + .05); };
  return {
    start() { try { if (!c) { c = new (window.AudioContext || window.webkitAudioContext)(); const k = c.createDynamicsCompressor(); out = c.createGain(); out.gain.value = .5; out.connect(k).connect(c.destination); hiss = c.createBuffer(1, c.sampleRate * 2, c.sampleRate); const d = hiss.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; } c.resume(); } catch { c = null; } },
    get on() { return on; }, set on(v) { on = v; },
    swing() { noise(500, 2600, 1.1, .5, .05, .16); }, hit(n) { noise(2600, 500, .8, Math.min(.9, .5 + n * .06), .002, .13); tone(170, 52, Math.min(.9, .5 + n * .06), .16); tone(1900, 1200, .10, .12, 'triangle'); },
    charge() { noise(160, 2200, 1.4, .55, 1.1, .25); tone(55, 210, .45, 1.3, 'triangle'); }, slam() { noise(900, 60, .5, 1, .002, 1.3); noise(3200, 400, .7, .7, .002, .25); tone(120, 26, 1, 1.1); tone(64, 30, .9, 1.5, 'triangle'); }, hurt() { tone(130, 60, .6, .2, 'square'); }, dodge() { noise(900, 300, .8, .3, .02, .16); }, end(win) { [0, 1, 2].forEach(i => setTimeout(() => tone(win ? [392, 523, 784][i] : [294, 247, 196][i], win ? [392, 523, 784][i] : [290, 243, 190][i], .35, .5, 'triangle'), i * 150)); }
  };
}
