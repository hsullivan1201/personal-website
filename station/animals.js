/* the station, part 4: who lives down here. herons, songbirds, a duck and her ducklings.
   everybody is a little flipbook rendered in the same light as the station, one per spot you can see them from (station-src/extras.py).
   birds snap from pose to pose in real life too, so a handful of frames goes a long way. */
"use strict";
(function () {
  const S = window.STN, R = Math.random, rnd = (a, b) => a + (b - a) * R(), pick = (l) => l[R() * l.length | 0], clamp = (v, a, b) => Math.max(a, Math.min(b, v)), wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
  const Z = (S.zoo = { on: true }); let META = {}, now = 0; const tex = {}, A = () => S.sound;

  // ---------------------------------------------------------------- the cast. at = where to look for them, f = which frame, next = when they'll change their mind
  const C = {
    commuter: { w: "live", at: [4.62, 40.5, 1.15], name: "great blue heron", call: "heron" },
    hat: { w: "live", at: [-4.95, 41.2, 1.6], name: "great blue heron (hat)", call: "heron", depth: 1 },
    fisher: { w: "dead", at: [2.2, 38.4, .35], name: "great blue heron, fishing", call: "heron" },
    rider: { w: "ride", at: [.95, -4, 1.3], name: "great blue heron, again", call: "heron" },
    queue: { w: "live", at: [6.44, 32.56, .12], name: "white-throated sparrows, 4", call: "whitethroat" },
    cardinal: { w: "dead", at: [3.28, 6.62, 5.40], name: "northern cardinal", song: 1 }, goldfinch: { w: "dead", at: [3.28, 7.10, 5.38], name: "american goldfinch", song: 1 },
    jay: { w: "live", at: [2.50, 4.89, 5.42], name: "blue jay", song: 1 }, robin: { w: "live", at: [3.28, 6.85, 5.41], name: "american robin", song: 1 },
    swanbird: { w: "dead", at: null, name: "black-capped chickadee, visiting", song: 1, call: "chickadee" },
    tree1: { w: "dead", at: null, name: "northern cardinal", song: 1, call: "cardinal" }, tree2: { w: "dead", at: null, name: "american goldfinch", song: 1, call: "goldfinch" }, tree3: { w: "dead", at: null, name: "blue jay", song: 1, call: "jay" }, tree4: { w: "dead", at: null, name: "black-capped chickadee, visiting", song: 1, call: "chickadee" } };
  for (const [id, c] of Object.entries(C)) Object.assign(c, { id, f: 0, g: 0, k: 1, next: 0, seen: 1, poke: 0, sing: null });
  const pose = (c, f, hold) => { if (f !== c.f) { c.g = c.f; c.f = f; c.k = 0; } c.next = now + hold; };

  const poked = (c) => now < c.poke;
  /* what each of them does with its day. leg/t: the train's timetable */
  const DO = {
    commuter(c, leg, t) { // gets on when the doors are about to close, comes back a while after the train has gone
      const aboard = leg === "out" || (leg === "parked" && t > 44) || (leg === "away" && t < 15); c.seen += ((aboard ? 0 : 1) - c.seen) * .12; if (poked(c)) return pose(c, 4, .3);
      if (leg === "in") return pose(c, 2, .5); if (now > c.next) { const r = R(); r < .34 ? pose(c, 0, rnd(2, 6)) : r < .58 ? pose(c, 1, rnd(1.2, 3)) : r < .70 ? pose(c, 5, rnd(1.5, 3)) : r < .82 ? pose(c, 6, rnd(1, 2)) : r < .92 ? pose(c, 7, rnd(4, 9)) : pose(c, 3, rnd(.8, 1.8)); } },
    hat(c, leg) { if (poked(c)) return pose(c, 5, .4); if (leg === "in" || leg === "out") { if (now > c.next) pose(c, leg === "in" ? 2 : 3, 1); return; } if (now > c.next) pose(c, pick([0, 0, 1, 3, 4, 4, 5]), rnd(1.6, 6)); },
    fisher(c) { // stare, stare, stare, strike. it's never a fish
      if (poked(c) && c.step !== 3) { c.step = 0; return pose(c, 2, .6); } if (now < c.next) return; c.step = (c.step || 0) + 1;
      if (c.step === 1) pose(c, 0, rnd(4, 8)); else if (c.step === 2) pose(c, 1, rnd(2, 5)); else if (c.step === 3) { pose(c, 3, .42); c.k = .6; for (let i = 0; i < 3; i++) S.drop(1.98 + i * .05, 37.98, .14, .55); S.scare(2, 38); if (near(c, 14)) A().plop(.55); } else if (c.step === 4) pose(c, 4, rnd(2.4, 3.4)); else if (c.step === 5) pose(c, 5, rnd(1.4, 2.4)); else if (c.step === 6) pose(c, 4, 1); else { pose(c, R() < .5 ? 6 : 7, rnd(2, 5)); c.step = 0; } },
    rider(c) { // only stares when you're not looking
      const d = [c.at[0] - S.cam.p[0], c.at[1] - S.cam.p[1]], off = Math.abs(wrap(Math.atan2(d[0], d[1]) - S.cam.yaw)); if (poked(c)) return pose(c, 3, .5); if (off > .62) { if (c.f !== 2 && now > c.next) pose(c, 2, .1); } else if (c.f === 2 || c.f === 3) { if (!c.caught) c.caught = now + .38; if (now > c.caught) { pose(c, 0, 2.5); c.caught = 0; } } else if (now > c.next) pose(c, pick([0, 1, 4, 0]), rnd(2, 5)); },
    queue(c, leg) { if (poked(c)) return pose(c, 2, .3); if (leg === "in" || leg === "out") { if (now > c.next) pose(c, leg === "in" ? 1 : 5, 1.4); return; } if (now > c.next) pose(c, pick([0, 0, 3, 4, 5, 1]), rnd(.7, 3)); },
    song(c, leg, t) { if (c.sing) { const u = now - c.sing.t; if (u > c.sing.dur) { c.sing = null; pose(c, 0, .5); } else { const open = c.sing.env ? c.sing.env(u) : Math.sin(u * 23) + Math.sin(u * 9.1) > .1; const f = open ? (Math.floor(u * 2) % 2 ? 6 : 5) : c.song0 || 0; if (f !== c.f) { pose(c, f, 0); c.k = .5; } } return; }
      if ((leg === "in" && t > 3 && t < 3.6) || (leg === "out" && t < .5)) return pose(c, pick([1, 2]), rnd(1, 2.5)); if (now > c.next) pose(c, pick([0, 1, 2, 3, 3, 4, 7]), R() < .3 ? rnd(.25, .5) : rnd(.6, 3.2)); } };
  const near = (c, m) => c.at && Math.hypot(c.at[0] - S.cam.p[0], c.at[1] - S.cam.p[1]) < m;
  function sing(c) { const s = A().call(c.call || c.id, c.at, true); c.sing = { t: now, dur: s ? s.dur : rnd(1.6, 3), env: s && s.env }; }
  Z.poke = (id) => { if (id === "duck" || id === "duckling") { for (const d of flock) { d.a += rnd(-1.2, 1.2); d.v = 1.1; } A().call(id === "duck" ? "duck" : "peep", ducks.at); return; } const c = C[id]; if (!c) return; c.poke = now + 2.4; if (c.song) sing(c); else A().call(c.call, c.at); };
  let songT = 9;

  // ---------------------------------------------------------------- the ducks. she goes where your hand is, they go where she went
  const flock = [], trail = [], ducks = { at: [1, 18, -.3] }; let lure = null, lureT = 0, peepT = 3;
  for (let i = 0; i < 7; i++) flock.push({ x: -.6 + rnd(-.2, .2), y: 17 - i * .4, a: 1.2, v: 0, big: i === 0, k: i ? rnd(1.25, 1.45) : 1.2, ph: R() * 9, w: rnd(.8, 1.2) });
  const ROCKS = [[.6, 42, 3.0, 1.25], [-2.75, 30.2, 1.15, 1.75], [2.25, 38.4, .55, 1], [4.0, 32, .5, 2.4]]; // tree, swan boat, heron, ramp: x, y, radius, how much longer than wide
  function steer(d, tx, ty, want, dt, turn) {
    let ax = tx - d.x, ay = ty - d.y; const L = Math.hypot(ax, ay) || 1; ax /= L; ay /= L;
    for (const [x, y, r, s] of ROCKS) { const ex = d.x - x, ey = (d.y - y) / s, e = Math.hypot(ex, ey), k = (r + .5 - e) / .5; if (k > 0) { const o = Math.min(3, k * 1.8), sg = ex * ay - ey * ax > 0 ? 1 : -1; ax += (ex / e) * o + (-ey / e) * sg * o * .5; ay += (ey / e) * o + (ex / e) * sg * o * .5; if (e < r) { d.x = x + ex / e * r; d.y = y + ey / e * r * s; } } }
    if (d.x > 3.7) ax -= 2; if (d.x < -3.8) ax += 2; const da = wrap(Math.atan2(ay, ax) - d.a); d.a += clamp(da * 3.2, -turn, turn) * dt; d.v += (want * Math.max(.25, Math.cos(da * .6)) - d.v) * Math.min(1, dt * 2.6); d.x = clamp(d.x + Math.cos(d.a) * d.v * dt, -4, 3.95); d.y = clamp(d.y + Math.sin(d.a) * d.v * dt, -4, 72); d.ph += dt * (2 + d.v * 9);
  }
  function swim(dt) {
    const p = S.cam.p, m = flock[0], home = clamp(p[1] + (p[2] > 4 ? 12 : 4.5), 2, 66);
    if (!m.met) { m.met = 1; flock.forEach((d, i) => { d.x = -.9 + rnd(-.2, .2); d.y = home - 2.5 - i * .35; }); }
    if (Math.abs(m.y - home) > 26) { const y = home + (m.y > home ? 14 : -9); flock.forEach((d, i) => { d.x = clamp(-1 + rnd(-.3, .3), -3, 3); d.y = y + (m.y > home ? i : -i) * .35; }); trail.length = 0; } // they took a shortcut
    if (lure && now - lureT < 6 && lure[1] < 72) { m.tx = lure[0]; m.ty = lure[1]; m.hurry = 1; } else if (!m.tx || Math.hypot(m.tx - m.x, m.ty - m.y) < .7 || now > (m.til || 0) || Math.abs(m.ty - home) > 9) { m.tx = rnd(-2.6, 3); m.ty = home + rnd(-3.5, 5); m.til = now + rnd(6, 14); m.hurry = 0; }
    const far = Math.hypot(m.tx - m.x, m.ty - m.y); steer(m, m.tx, m.ty, far < .75 ? .04 : m.hurry ? Math.min(1.25, .45 + far * .22) : Math.abs(m.y - home) > 8 ? 1.1 : .34, dt, 2.2);
    const l = trail[0]; if (!l || Math.hypot(l[0] - m.x, l[1] - m.y) > .06) { trail.unshift([m.x, m.y]); if (trail.length > 90) trail.pop(); }
    for (let i = 1; i < flock.length; i++) { const d = flock[i], q = trail[Math.min(trail.length - 1, 3 + i * 4)] || [m.x, m.y], sx = Math.sin(now * .5 * d.w + d.ph * .02 + i) * .16, gap = Math.hypot(q[0] - d.x, q[1] - d.y); for (const o of flock) if (o !== d) { const ex = d.x - o.x, ey = d.y - o.y, e = Math.hypot(ex, ey), r = o.big ? .42 : .24; if (e < r && e > 0) { d.x += ex / e * (r - e) * .25; d.y += ey / e * (r - e) * .25; } } steer(d, q[0] + sx, q[1] + sx, gap < .16 ? .05 : Math.min(1.7, .15 + gap * 1.5), dt, 4.5); }
    for (const d of flock) if (R() < dt * (.7 + d.v * 9)) S.drop(d.x - Math.cos(d.a) * .1, d.y - Math.sin(d.a) * .1, d.big ? .13 : .075, (d.big ? .06 : .035) * (.35 + d.v)); ducks.at[0] = m.x; ducks.at[1] = m.y; ducks.at[2] = S.W + .2;
    peepT -= dt; if (peepT < 0) { peepT = rnd(2.5, 9); if (Math.hypot(m.x - p[0], m.y - p[1]) < 16) A().call(R() < .22 ? "duck" : "peep", ducks.at); }
  }
  Z.lure = (w) => { if (w) { lure = [clamp(w[0], -3.6, 3.6), w[1]]; lureT = now; } };
  Z.fuss = () => { for (const d of flock) { d.a += rnd(-1.5, 1.5); d.v = 1.4; } };
  function duckSprite(d) { // pick the picture taken from this side and about this height
    const kind = d.big ? "duck" : "duckling", m = META["dead_" + kind + "_all"], t = tex["dead_" + kind + "_all"]; if (!m || !t || !t.t) return null; const p = S.cam.p, dx = p[0] - d.x, dy = p[1] - d.y, h = Math.hypot(dx, dy) || .01, z0 = S.W + .005 * Math.sin(now * 2.1 + d.ph), up = m.up * d.k, r = m.rad * d.k, dz = p[2] - z0 - up, e = Math.atan2(dz, h); let row = 0; m.el.forEach((v, i) => { if (Math.abs(v - e) < Math.abs(m.el[row] - e)) row = i; });
    const n = m.yaw, u = (((d.a + .06 * Math.sin(d.ph) - Math.atan2(dy, dx) + m.az) / (2 * Math.PI)) % 1 + 1) % 1 * n, i = Math.floor(u), q = clamp((u - i - .3) / .4, 0, 1), W = 16, H = m.el.length * n / W, cell = (j) => { j = (j + n) % n; return [(j % W) / W, (row * n / W + Math.floor(j / W)) / H, 1 / W, 1 / H]; };
    const ce = Math.cos(e), se = Math.sin(e), rx = -dy / h, ry = dx / h, ux = -dx / h * se, uy = -dy / h * se, c = [d.x, d.y, z0 + up], P = (a, b) => [c[0] + rx * a * r + ux * b * r, c[1] + ry * a * r + uy * b * r, c[2] + ce * b * r]; const sun = Math.hypot(d.x - .9, (d.y - 41.5) * .8), g = .52 + .55 * clamp((9 - sun) / 7, 0, 1);
    return { t: t.t, q: [P(-1, 1), P(1, 1), P(1, -1), P(-1, -1)], f0: cell(i), f1: cell(i + 1), k: q * q * (3 - 2 * q), a: t.in, tint: [g, g, g], depth: 1, d: Math.hypot(h, dz) };
  }

  // ---------------------------------------------------------------- pictures
  Z.meta = (m) => { META = m; for (const [k, v] of Object.entries(m)) { const c = C[k.split("_")[1]]; if (c && !c.at && v.c) { const q = v.c; c.at = [0, 1, 2].map((i) => (q[0][i] + q[2][i]) / 2); } } };
  Z.need = (w, n) => { const l = []; for (const k of Object.keys(META)) { const [kw, , kn, m] = k.split("_"); if ((kw === w && !m && (kn === n || kn === "all")) || (w === "dead" && kw === "live" && m && kn === n)) l.push(k); } return l; };
  Z.load = (w, n) => Promise.all(Z.need(w, n).map((k) => { const e = tex[k] || (tex[k] = { in: 0, t: null, job: null }); return e.job || (e.job = Z.fetch(k).then((t) => { e.t = t; }).catch(() => { e.job = null; })); }));
  Z.flock = flock; Z.cast = () => Object.values(C).filter((c) => c.at); Z.ducks = ducks;

  /* everybody to draw this frame: [in the room], [upside down in the water] */
  Z.step = function (dt) {
    const v = S.view, w = v.w; now += dt; const [leg, t] = S.legNow ? S.legNow() : ["away", 0], up = [], down = []; if (!v.a || !Z.on) return [up, down];
    for (const c of Object.values(C)) { if (c.w !== w && !(c.id === "hat" && w === "dead")) continue; (DO[c.id] || DO.song)(c, leg, t); c.k = Math.min(1, c.k + dt / .11); }
    songT -= dt; if (songT < 0) { songT = rnd(7, 19); const l = Object.values(C).filter((c) => c.song && c.w === w && near(c, 15) && !c.sing); if (l.length) { const c = pick(l); sing(c); const r = pick(l); if (r !== c && R() < .6) setTimeout(() => { if (S.view.w === w && !r.sing) sing(r); }, 1800 + R() * 1500); } }
    const mix = v.b ? v.mix : 0;
    for (const [s, al] of v.b ? [[v.a, 1 - mix], [v.b, mix]] : [[v.a, 1]]) for (const k of Z.need(w, s.n)) { const m = META[k], e = tex[k], c = C[k.split("_")[1]]; if (!c || !e || !e.t) continue; e.in = Math.min(1, e.in + dt * 2.2); const mir = /_m$/.test(k), g = c.at, d = Math.hypot(g[0] - S.cam.p[0], g[1] - S.cam.p[1], g[2] - S.cam.p[2]), close = v.b ? clamp((d - .8) / .9, 0, 1) : 1, a = al * e.in * c.seen * close; if (a < .01) continue; (mir ? down : up).push({ t: e.t, q: m.c, f0: [c.g / m.n, 0, 1 / m.n, 1], f1: [c.f / m.n, 0, 1 / m.n, 1], k: c.k, a, d, depth: c.depth || !!v.b }); }
    if (w === "dead") { swim(dt); for (const k of ["duck", "duckling"]) { const e = tex["dead_" + k + "_all"]; if (e && e.t) e.in = Math.min(1, e.in + dt * 1.5); } for (const d of flock) { const s = duckSprite(d); if (s) up.push({ ...s, q: s.q.map(([x, y, z]) => [x, y, 2 * S.W - z]), a: s.a * .3, tint: s.tint.map((v) => v * .7), d: s.d + .02 }, s); } }
    for (const p of Z.props || []) if (p.w === w) up.push({ ...p, d: Math.hypot(p.q[0][0] - S.cam.p[0], p.q[0][1] - S.cam.p[1]), depth: !!v.b });
    up.sort((a, b) => b.d - a.d); return [up, down];
  };
})();
