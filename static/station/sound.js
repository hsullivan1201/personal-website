/* the station, part 2: what it sounds like. one song plays in the live station. in the dead one you hear the same song from
   the wrong side of the water: slowed, low, soaked in reverb. diving winds it back up to speed. */
"use strict";
(function () {
  const S = window.STN; let C = null, out, rev, wet, noise, el, src, mLP, mHP, mG, mWet, beds = {}, world = "dead", on = false, timer, ringAt = 14, birdBuf = null;
  const A = (S.sound = { get on() { return on; } });
  const now = () => C.currentTime, to = (p, v, t = .6) => { p.cancelScheduledValues(now()); p.setTargetAtTime(v, now(), t / 3); };
  function ir() { const n = C.sampleRate * 4.6, b = C.createBuffer(2, n, C.sampleRate); for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); let lp = 0; for (let i = 0; i < n; i++) { const t = i / n, k = .55 - .47 * Math.min(1, t * 3); lp += k * ((Math.random() * 2 - 1) - lp); d[i] = lp * Math.pow(1 - t, 3.1) * (i < 900 ? i / 900 : 1) * 2.2; } } return b; }
  const filt = (type, f, q = .7) => { const x = C.createBiquadFilter(); x.type = type; x.frequency.value = f; x.Q.value = q; return x; };
  const gain = (v) => { const g = C.createGain(); g.gain.value = v; return g; };
  const chain = (...n) => { for (let i = 1; i < n.length; i++) n[i - 1].connect(n[i]); return n[n.length - 1]; };
  function at(p, w = .5) { const q = C.createPanner(); q.panningModel = "HRTF"; q.distanceModel = "inverse"; q.refDistance = 2; q.rolloffFactor = 1.1; q.positionX.value = p[0]; q.positionY.value = p[2]; q.positionZ.value = -p[1]; q.connect(out); const s = gain(w); q.connect(s); s.connect(rev); return q; }
  const env = (g, t, a, v, d) => { g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(v, t + a); g.gain.exponentialRampToValueAtTime(.0001, t + a + d); };
  function tone(f, t, d, v, type = "sine", dst = out, f2) { const o = C.createOscillator(), g = gain(0); o.type = type; o.frequency.setValueAtTime(f, t); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + d * .8); env(g, t, .004, v, d); chain(o, g, dst); const w = gain(.6); chain(g, w, rev); o.start(t); o.stop(t + d + .1); }
  function puff(t, d, v, f, q = .8, type = "bandpass", f2) { const s = C.createBufferSource(); s.buffer = noise; const x = filt(type, f, q), g = gain(0); if (f2) { x.frequency.setValueAtTime(f, t); x.frequency.exponentialRampToValueAtTime(f2, t + d); } env(g, t, d * .08, v, d); chain(s, x, g, out); const w = gain(.5); chain(g, w, rev); s.start(t, Math.random() * 2, d + .3); }
  function bed(k, f, type, q, lfo, depth) { const s = C.createBufferSource(); s.buffer = noise; s.loop = true; const x = filt(type, f, q), g = gain(0); chain(s, x, g, out); if (lfo) { const o = C.createOscillator(), h = gain(depth); o.frequency.value = lfo; chain(o, h, x.frequency); o.start(); } s.start(); beds[k] = g.gain; }
  A.start = async function () {
    if (!C) {
      C = new (window.AudioContext || window.webkitAudioContext)(); out = gain(0); const comp = C.createDynamicsCompressor(); comp.threshold.value = -16; chain(out, comp, C.destination); rev = C.createConvolver(); rev.buffer = ir(); wet = gain(.5); chain(rev, wet, out);
      noise = C.createBuffer(1, C.sampleRate * 4, C.sampleRate); const d = noise.getChannelData(0); let a = 0, b = 0; for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; a = .98 * a + .12 * w; b = .7 * b + .3 * w; d[i] = (a + b * .5) * .8; }
      bed("air", 170, "lowpass", .5, .05, 60); bed("lap", 520, "bandpass", .6, .13, 260); bed("vent", 900, "bandpass", .4); bed("rail", 95, "lowpass", 1.2, .31, 30); bed("sea", 700, "bandpass", .3, .09, 330);
      el = new Audio(); el.loop = true; el.preload = "none"; el.crossOrigin = "anonymous"; ["preservesPitch", "webkitPreservesPitch", "mozPreservesPitch"].forEach((k) => { if (k in el) el[k] = false; });
      src = C.createMediaElementSource(el); mHP = filt("highpass", 60); mLP = filt("lowpass", 600); mG = gain(0); mWet = gain(.6); chain(src, mHP, mLP, mG, out); chain(mLP, mWet, rev);
      timer = setInterval(tick, 400);
      fetch("/sparrows/audio/house.mp3").then((r) => r.arrayBuffer()).then((x) => C.decodeAudioData(x)).then((x) => (birdBuf = x)).catch(() => {});
    }
    on = true; await C.resume(); to(out.gain, 1.5, 1.2); A.world(S.view.w, 1);
  };
  A.stop = () => { on = false; if (C) { to(out.gain, 0, .5); setTimeout(() => { if (!on) { el.pause(); C.suspend(); } }, 700); } };
  let song = "";
  function play(name) { const f = S.base + "audio/" + name + ".mp3" + S.v; if (song !== name) { song = name; el.src = f; } el.play().catch(() => {}); }
  let rateT;
  function rate(v, sec) { clearInterval(rateT); const a = el.playbackRate, t0 = performance.now(); rateT = setInterval(() => { const k = Math.min(1, (performance.now() - t0) / (sec * 1000)); try { el.playbackRate = a + (v - a) * (k * k * (3 - 2 * k)); } catch (e) {} if (k >= 1) clearInterval(rateT); }, 40); }
  A.world = function (w, sec = 1.6) {
    world = w; if (!C || !on) return; play(w === "ride" ? "faith-love-remix" : "deeper");
    const m = { dead: [900, .46, .34, .76], live: [9000, .50, .10, 1], ride: [9000, .46, .08, 1] }[w]; to(mLP.frequency, m[0], sec); to(mG.gain, m[1], sec); to(mWet.gain, m[2], sec); rate(m[3], sec);
    const b = { dead: { air: .06, lap: .05, vent: 0, rail: 0, sea: 0 }, live: { air: .035, lap: .03, vent: .014, rail: 0, sea: .015 }, ride: { air: .03, lap: 0, vent: .012, rail: .15, sea: .035 } }[w]; for (const k in b) to(beds[k], b[k], sec); to(wet.gain, w === "ride" ? .12 : .5, sec);
  };
  A.listener = (p, f, u) => { if (!C) return; const L = C.listener; if (L.positionX) { L.positionX.value = p[0]; L.positionY.value = p[2]; L.positionZ.value = -p[1]; L.forwardX.value = f[0]; L.forwardY.value = f[2]; L.forwardZ.value = -f[1]; L.upX.value = 0; L.upY.value = 1; L.upZ.value = 0; } };
  const live = () => C && on;
  A.drip = (v = 1) => { if (!live()) return; const p = S.cam.p, q = at([Math.random() * 8 - 4, p[1] + Math.random() * 22 - 6, -.4], 1.1), t = now(), f = 700 + Math.random() * 1100; tone(f, t, .16, .10 * v, "sine", q, f * 1.7); };
  A.plop = (v = 1) => { if (!live()) return; const t = now(); tone(420, t, .22, .20 * v, "sine", out, 130); puff(t + .01, .22, .07 * v, 1900, .6); };
  A.dive = () => { if (!live()) return; const t = now(); puff(t, .9, .55, 1500, .5, "lowpass", 160); puff(t + .05, 1.6, .35, 260, .8, "lowpass", 90); for (let i = 0; i < 26; i++) { const f = 260 + Math.random() * 700; tone(f, t + .15 + Math.random() * 1.1, .09, .05, "sine", out, f * 2); } to(mLP.frequency, 260, .3); };
  A.surface = () => { if (!live()) return; const t = now(); puff(t, .8, .42, 500, .5, "lowpass", 4200); for (let i = 0; i < 5; i++) setTimeout(() => A.drip(1.4), 300 + i * 170); };
  A.step = () => { if (!live()) return; const t = now(); puff(t, .09, .13, 260, 1.2); puff(t + .02, .05, .04, 2300, 1); };
  A.chime = () => { if (!live()) return; const t = now(); [[659.3, 0], [523.3, .46]].forEach(([f, d]) => [1, 2, 3.01].forEach((k, i) => tone(f * k, t + d, 1.5 / k, .15 / (1 + i * 2.6)))); };
  A.train = () => { if (!live()) return; const t = now(); puff(t + .9, .7, .16, 3200, .4, "highpass"); tone(90, t + 1.9, 5, .10, "sawtooth", chain(filt("lowpass", 700), out), 420); puff(t + 1.8, 5.5, .5, 120, .6, "lowpass", 620); };
  /* the moving train: wheels, a motor that sings with speed, and it all comes from where the train is. in the flooded station you get it through the water */
  let RL = null;
  function railSet() { if (RL) return RL; const s = C.createBufferSource(); s.buffer = noise; s.loop = true; const lp = filt("lowpass", 160, .9), g = gain(0), q = at([-2.6, 60, .4], .55); q.refDistance = 5; q.rolloffFactor = .9; chain(s, lp, g, q); s.start(); const mg = gain(0), mb = filt("lowpass", 900, .8), os = [1, 1.504, 2.01].map((k, i) => { const o = C.createOscillator(), h = gain([.5, .3, .2][i]); o.type = "sawtooth"; chain(o, h, mb); o.start(); return [o, k]; }); chain(mb, mg, q); const am = C.createOscillator(), ag = gain(0); am.frequency.value = 3; chain(am, ag, g.gain); am.start(); return (RL = { lp, g, q, mg, mb, os, am, ag }); }
  A.railAt = (dy, v) => { if (!live()) return; if (!v && !RL) return; const r = railSet(), p = S.cam.p, y = Math.max(15.8 + dy, Math.min(62 + dy, p[1])), dead = world === "dead", k = world === "ride" ? 0 : Math.min(1, v / 14), t = now(), T = (a, x, c = .12) => a.setTargetAtTime(x, t, c); T(r.q.positionX, -2.6); T(r.q.positionY, dead ? -1.5 : .5); T(r.q.positionZ, -y); T(r.g.gain, k * (dead ? .72 : .42)); T(r.ag.gain, k * .22); T(r.am.frequency, 1.5 + v * .42); T(r.lp.frequency, dead ? 90 + v * 7 : 150 + v * 62); T(r.mg.gain, Math.min(1, v / 4) * (dead ? .028 : .036) * (v > 12 ? Math.max(.25, 1 - (v - 12) / 25) : 1)); T(r.mb.frequency, dead ? 260 : 1100); for (const [o, m] of r.os) T(o.frequency, (48 + v * 15) * m); };
  A.rail = (what) => { if (!live() || world === "ride") return; const t = now(), dead = world === "dead", dst = dead ? chain(filt("lowpass", 420), gain(1.6), out) : out; if (what === "in") puff(t, 5, dead ? .22 : .12, 60, .7, "lowpass", 150); else if (what === "stop") { if (!dead) { puff(t, .7, .10, 3400, .5, "highpass"); [2480, 3710].forEach((f) => tone(f, t - .0, .9, .012, "sine", dst, f * .93)); } [[523.3, .9], [659.3, 1.3]].forEach(([f, d]) => [1, 2, 3.01].forEach((k, i) => tone(f * k, t + d, 1.4 / k, .11 / (1 + i * 2.6), "sine", dst))); } else { [[659.3, 0], [523.3, .42]].forEach(([f, d]) => [1, 2, 3.01].forEach((k, i) => tone(f * k, t + d, 1.4 / k, .11 / (1 + i * 2.6), "sine", dst))); if (!dead) puff(t + 1.1, .6, .10, 3000, .5, "highpass"); } };
  A.tick = () => { if (live()) tone(1900, now(), .04, .03, "triangle"); };
  A.pick = () => { if (!live()) return; const t = now(); puff(t, .05, .25, 1800, 1); tone(350, t + .25, .8, .035); tone(440, t + .25, .8, .035); ringAt = 1e9; };
  function ring() { const q = at([8.25, 60, 1.5], .7), t = now(); for (const d of [0, 3.6]) { const g = gain(0), l = C.createOscillator(), lg = gain(.5); l.frequency.value = 20; g.gain.setValueAtTime(0, t + d); g.gain.linearRampToValueAtTime(.11, t + d + .02); g.gain.setValueAtTime(.11, t + d + 1.7); g.gain.linearRampToValueAtTime(0, t + d + 1.9); const am = gain(.5); chain(l, lg, am.gain); for (const f of [1180, 1530, 2650]) { const o = C.createOscillator(); o.frequency.value = f; const og = gain(f > 2000 ? .3 : 1); chain(o, og, am); o.start(t + d); o.stop(t + d + 2); } chain(am, g, q); l.start(t + d); l.stop(t + d + 2); } S.ringing = performance.now(); }
  A.bird = (v = 1) => { if (!live() || !birdBuf) return; const s = C.createBufferSource(); s.buffer = birdBuf; const g = gain(0), t = now(), L = Math.min(5, birdBuf.duration), o = Math.random() * Math.max(0, birdBuf.duration - L); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.55 * v, t + .3); g.gain.setValueAtTime(.55 * v, t + L - .6); g.gain.linearRampToValueAtTime(0, t + L); chain(s, filt("highpass", 1500), g, at([.4, 41.6, 2.4], .9)); s.start(t, o, L); };
  let acc = 0;
  function tick() { if (!live() || document.hidden) return; acc += .4; if (world !== "ride" && Math.random() < (world === "dead" ? .16 : .03)) A.drip(.7); if (world === "live" && acc > ringAt) { ring(); ringAt = acc + 34; } if (world === "dead" && Math.random() < .035) A.bird(.8); if (world === "ride" && (acc % 1.2) < .4) { const t = now(); puff(t, .06, .16, 210, 1.5); puff(t + .13, .06, .13, 190, 1.5); } }
  document.addEventListener("visibilitychange", () => { if (!C) return; if (document.hidden) { el.pause(); C.suspend(); } else if (on) { C.resume(); el.play().catch(() => {}); } });
})();
