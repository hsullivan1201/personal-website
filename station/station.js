/* the station, part 3: walking around in it. each part of the site lives in something physical down here. */
"use strict";
(function () {
  const S = window.STN, doc = document, root = doc.documentElement, $ = (s, e = doc) => e.querySelector(s), el = $("#station");
  if (!el || !root.classList.contains("station-on")) return;
  const DATA = JSON.parse($("#station-data").textContent); S.base = DATA.base; S.v = "?v=" + DATA.v; S.debug = /stationdebug/.test(location.search);
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, coarse = matchMedia("(pointer: coarse)").matches, A = S.sound;
  const store = { get: (k) => { try { return sessionStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { sessionStorage.setItem(k, v); } catch (e) {} } };
  let ok = null; try { ok = S.boot($("#st-view")); } catch (e) { console.error(e); }
  if (!ok) { root.classList.remove("station-on"); return; }
  const { cam, view, NODES } = S, lerp = (a, b, t) => a + (b - a) * t, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), smooth = (t) => t * t * (3 - 2 * t), Z = S.zoo, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

  // ---------------------------------------------------------------- places
  const LOOK = { mezz: [.10, -.12], foot: [.12, -.05], bench: [-.24, -.12], edge: [-.62, -.10], phone: [.62, -.06], water: [-1.02, .0], ride: [1.92, .03] };
  const WAYS = { mezz: ["foot"], foot: ["mezz", "bench"], bench: ["foot", "edge"], edge: ["bench", "phone"], phone: ["edge"], water: ["edge", "bench"], ride: [] };
  const NAMES = { mezz: "the mezzanine", foot: "the bottom of the escalator", bench: "the bench", edge: "the platform edge", phone: "the far end", water: "on the water" };
  const THINGS = [
    { id: "map", at: [4.32, 7.0, 5.50], in: ["mezz"], label: "system map", go: () => openMap() },
    { id: "logs", at: [7.68, 18.6, .86], in: ["foot"], label: "newspaper box" },
    { id: "arrivals", at: [6.4, 23.9, 2.78], in: ["foot"], label: "next train" },
    { id: "horloge", at: [6.35, 34.32, 3.12], in: ["bench"], label: "station clock" },
    { id: "horloge", at: [6.35, 34.5, 3.12], in: ["edge"], label: "station clock" },
    { id: "about", at: [7.27, 30.42, .74], in: ["bench"], label: "somebody’s suitcase" },
    { id: "sparrows", at: [4.66, 39.0, .06], in: ["edge"], label: "a field notebook" },
    { id: "birds", at: [.42, 41.5, 2.45], in: ["edge", "bench"], w: "dead", quiet: "listen", go: () => { A.bird(1.5); say("house sparrow"); } },
    { id: "now", at: [8.2, 60.02, 1.5], in: ["phone"], label: "payphone" },
    { id: "stepout", at: [1.7, 33, -.44], in: ["edge", "bench"], w: "live", quiet: "step out onto the water", go: () => walk("water") },
    { id: "train", at: [-1.05, 34.35, 1.1], in: ["water"], w: "live", quiet: "get on", when: () => leg === "parked", go: () => board() },
    { id: "dive", at: [2.2, 40.2, -.44], in: ["edge"], w: "dead", quiet: "go under", go: () => dive() },
    { id: "dive", at: [2.9, 33.4, -.44], in: ["bench"], w: "dead", quiet: "go under", go: () => dive() },
    { id: "dive", at: [2.6, 31.2, -.44], in: ["water"], w: "live", quiet: "go back under", go: () => dive() },
    { id: "off", at: [1.4, 0, 1.15], in: ["ride"], w: "ride", quiet: "get off here", go: () => alight() },
    { id: "map", at: [1.32, 1.21, 1.585], in: ["ride"], w: "ride", label: "system map", go: () => openMap() },
    { id: "ticket", at: [-2.99, 31.60, .90], in: ["foot", "bench", "edge"], w: "dead", label: "parking ticket" },
    { id: "duck", at: Z.ducks.at, in: ["mezz", "foot", "bench", "edge", "phone"], w: "dead", label: "mallard, with ducklings", bare: 1, go: () => Z.poke("duck") },
  ];
  const CARDS = DATA.cards;

  // ---------------------------------------------------------------- textures
  const big = Math.min(S.maxTex, 8192), wide = Math.max(innerWidth, innerHeight) * Math.min(devicePixelRatio || 1, 2), save = navigator.connection && (navigator.connection.saveData || /2g/.test(navigator.connection.effectiveType || ""));
  const EYE = !save && !coarse && big >= 6144 && wide >= 1100 ? "e6" : "e4", KEEP = coarse ? 12 : 26, SHARP = !save && !coarse && wide >= 1500, pool = new Map(); let SHOTS = {};
  Z.fetch = async (k) => S.setTex(S.gl.createTexture(), await bitmap(S.base + "pano/t_" + k + ".webp"));
  async function bitmap(u) { const r = await fetch(u + S.v); if (!r.ok) throw new Error(r.status + " " + u); const b = await r.blob(); try { return await createImageBitmap(b, { premultiplyAlpha: "none", colorSpaceConversion: "none" }); } catch (e) { const i = new Image(); i.src = URL.createObjectURL(b); await i.decode(); return i; } }
  function tex(name, o) { let e = pool.get(name); if (e) { e.used = performance.now(); return e.job; } e = { used: performance.now(), t: null }; e.job = bitmap(S.base + "pano/" + name + ".webp").then((b) => { const t = S.setTex(S.gl.createTexture(), b, o); if (b.close) b.close(); return (e.t = t); }); e.job.catch(() => pool.delete(name)); pool.set(name, e); return e.job; }
  function tidy() { const busy = new Set([view.a, view.b].filter(Boolean).flatMap((v) => [v.eye, v.mir, v.mask, v.maskV, v.det && v.det.t, v.gap && v.gap.t, v.mgap && v.mgap.t])); const l = [...pool].filter(([, e]) => e.t && !busy.has(e.t)).sort((a, b) => a[1].used - b[1].used); while (pool.size > KEEP && l.length) { const [k, e] = l.shift(); S.gl.deleteTexture(e.t); pool.delete(k); } }
  const other = (w) => (w === "dead" ? "live" : "dead");
  /* small versions first so nothing ever waits long, then the real ones swap in underneath you */
  async function spot(w, n) {
    const v = { n, w, p: NODES[n], eye: null, mir: null, mask: null, det: null, gap: null, mgap: null, maskV: null }, mw = w === "ride" ? "ride" : other(w), R = { repeat: true };
    const crop = (name) => (SHOTS[name] ? tex(name).then((t) => ({ t, r: SHOTS[name].r })) : null), extra = w === "live" ? [crop(`away_${n}_e`).then((o) => (v.gap = o)), tex(`live_${n}_v`, { repeat: true, gray: true }).then((t) => (v.maskV = t))] : w === "dead" ? [crop(`away_${n}_m`).then((o) => (v.mgap = o))] : [];
    Z.load(w, n); const lo = Promise.all([pool.get(`${w}_${n}_${EYE}`)?.t || tex(`${w}_${n}_e1`, R), tex(`${mw}_${n}_m`, R), tex(`${w}_${n}_w`, { repeat: true, gray: true })]);
    [v.eye, v.mir, v.mask] = await lo; await Promise.all(extra); if (SHARP && SHOTS[`${w}_${n}_d`]) v.sharp = crop(`${w}_${n}_d`).then((o) => { v.det = o; }).catch(() => {}); v.full = tex(`${w}_${n}_${EYE}`, R).then((t) => { v.eye = t; }).catch(() => {}); return v;
  }
  const warm = (w, ns) => { if (!save) ns.forEach((n, i) => setTimeout(() => { if (view.w === w) { tex(`${w}_${n}_e1`, { repeat: true }); tex(`${other(w)}_${n}_m`, { repeat: true }); tex(`${w}_${n}_w`, { repeat: true, gray: true }); if (w === "live") { tex(`away_${n}_e`); tex(`live_${n}_v`, { repeat: true, gray: true }); } else tex(`away_${n}_m`); if (!coarse) tex(`${w}_${n}_${EYE}`, { repeat: true }); } }, 500 + i * 500)); };

  // ---------------------------------------------------------------- the train. it keeps to a timetable, in both stations at once: in one it's on the track, in the other it's only in the water
  const TR = S.tr, FAR = 165, DUR = { parked: 48, out: 13, away: 34, in: 13 }, NEXT = { parked: "out", out: "away", away: "in", in: "parked" }; let leg = "away", legT = DUR.away - 3.5, hold = false, stirT = 0;
  const NEED = { live: { cp: "cap_p", cw: "cap_w", cz: "cap_z", mp: null, mz: null }, dead: { mp: "mir_p", mz: "mir_z" } }, sets = {};
  function photos(w) { // every angle of the train this station will need, once
    if (!NEED[w]) return Promise.resolve();
    return sets[w] || (sets[w] = (async () => { await S.loadGeo("train"); for (const [k, pre] of Object.entries(NEED[w])) { if (!pre) continue; const l = Object.keys(SHOTS).filter((n) => n.startsWith(pre + "_")).sort((a, b) => SHOTS[b].p[1] - SHOTS[a].p[1]); TR.sets[k] = await Promise.all(l.map(async (n) => ({ p: SHOTS[n].p, r: SHOTS[n].r, t: S.setTex(S.gl.createTexture(), await bitmap(S.base + "pano/" + n + ".webp")) }))); } const far = TR.sets.cp; if (w === "live") TR.sets.cw = TR.sets.cw.concat(far.filter((c) => c.p[1] < 0)); sets[w].ok = true; })().catch((e) => { console.warn(e); })), sets[w];
  }
  const smoothOut = (t) => Math.pow(1 - t, 2.3);
  function setLeg(l, t = 0) { leg = l; legT = t; TR.mode = l === "parked" ? "parked" : l === "away" ? "away" : "moving"; if (l === "parked") { TR.dy = TR.v = 0; } if (!moving && view.a && view.w === "live") buildSpots(); }
  function timetable(dt) {
    if (view.w === "ride") { TR.mode = "parked"; TR.glow = 0; return; } const ok = sets[view.w] && sets[view.w].ok; if ((leg === "in" || leg === "out") && !ok) setLeg(leg === "in" ? "parked" : "away");
    const still = (leg === "parked" || leg === "away"), wait = still && legT > DUR[leg] - 1 && (!ok || hold || moving); if (!wait && !S.freeze) legT += dt; if (legT >= DUR[leg]) { setLeg(NEXT[leg]); if (leg === "in") A.rail && A.rail("in"); if (leg === "out") A.rail && A.rail("out"); if (leg === "parked") A.rail && A.rail("stop"); if (leg === "away") run_++; }
    if (leg === "in" || leg === "out") { const k = legT / DUR[leg], f = (t) => FAR * (leg === "in" ? smoothOut(t) : smoothOut(1 - t)); const y = f(k); TR.v = Math.abs(f(Math.min(1, k + .002)) - f(Math.max(0, k - .002))) / (.004 * DUR[leg]); TR.dy = y; }
    // the ceiling light, the wind, and the water it pushes
    const near = TR.mode === "moving" ? clamp(1.25 - TR.dy / 90, 0, 1) * Math.min(1, .25 + TR.v / 9) : 0; TR.glow = lerp(TR.glow, near, 1 - Math.pow(.05, dt)); TR.gust = lerp(TR.gust, TR.mode === "moving" ? (leg === "in" ? -1 : 1) * Math.min(1.5, TR.v / 9) * clamp(1.4 - TR.dy / 60, 0, 1) : 0, 1 - Math.pow(leg === "away" || leg === "parked" ? .55 : .12, dt));
    if (TR.mode === "moving" && TR.v > .6 && TR.dy < 75) { stirT -= dt; if (stirT <= 0) { stirT = .07; const a = 15.8 + TR.dy, b = 62 + TR.dy, y0 = S.simBox()[1], y1 = y0 + S.simBox()[3], lo = Math.max(a, y0), hi = Math.min(b, y1), k = Math.min(1, TR.v / 7); if (hi > lo) for (let i = 0; i < 2; i++) S.drop((view.w === "dead" ? -2.6 : -.9) + (Math.random() - .5) * (view.w === "dead" ? 3.4 : .5), lo + Math.random() * (hi - lo), .16, .11 * k); if (a > y0 && a < y1) S.drop(-2.6 + (Math.random() - .5) * 2.4, a, .34, .20 * k); } }
    A.railAt && A.railAt(TR.dy, TR.mode === "moving" ? TR.v : 0);
  }
  S.legNow = () => [leg, legT];
  /* what the boards say: b = the train you can see (or will), then two behind it */
  const LINE = ["About", "Now", "Horloge", "Sparrows", "Logs"]; let run_ = 0;
  const due = () => leg === "parked" ? "BRD" : leg === "in" ? "ARR" : leg === "out" ? "" : DUR.away - legT < 12 ? "ARR" : "1";

  // ---------------------------------------------------------------- pictures that change
  const css = "'Helvetica Neue', Helvetica, Arial, sans-serif", canvas = (w, h) => { const c = doc.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; };
  const mid = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const dec = (d) => { const f = (d - mid(d)) / (new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1) - mid(d)); const t = Math.min(Math.floor(f * 1e5), 99999); return { h: Math.floor(t / 1e4), m: Math.floor(t / 100) % 100, s: t % 100, f }; };
  function rep(d) { const t = mid(d), an = (y) => new Date(y, 8, 22); let y = d.getFullYear(); if (t < an(y)) y--; const n = Math.round((t - an(y)) / 864e5); const M = ["Vendémiaire", "Brumaire", "Frimaire", "Nivôse", "Pluviôse", "Ventôse", "Germinal", "Floréal", "Prairial", "Messidor", "Thermidor", "Fructidor"]; return n < 360 ? `${n % 30 + 1} ${M[Math.floor(n / 30)]}` : `jour complémentaire ${n - 359}`; }
  const [ck, kx] = canvas(512, 512);
  function drawClock() {
    const d = dec(new Date()), x = kx, T = Math.PI * 2; x.clearRect(0, 0, 512, 512); x.save(); x.translate(256, 256); x.fillStyle = "#f4ecd9"; x.beginPath(); x.arc(0, 0, 252, 0, T); x.fill(); x.fillStyle = x.strokeStyle = "#241812"; x.textAlign = "center"; x.textBaseline = "middle"; x.font = "bold 54px " + css;
    for (let i = 0; i < 100; i++) { const a = i / 100 * T, L = i % 10 ? (i % 5 ? 10 : 18) : 30; x.lineWidth = i % 10 ? 3 : 9; x.beginPath(); x.moveTo(Math.sin(a) * 240, -Math.cos(a) * 240); x.lineTo(Math.sin(a) * (240 - L), -Math.cos(a) * (240 - L)); x.stroke(); }
    for (let i = 0; i < 10; i++) { const a = i / 10 * T; x.fillText(i || 10, Math.sin(a) * 176, -Math.cos(a) * 176 + 3); }
    x.font = "italic 21px Georgia, serif"; x.fillText(rep(new Date()), 0, 88); const hand = (f, l, w, c, b = 34) => { x.strokeStyle = c; x.lineWidth = w; x.lineCap = "butt"; const a = f * T; x.beginPath(); x.moveTo(-Math.sin(a) * b, Math.cos(a) * b); x.lineTo(Math.sin(a) * l, -Math.cos(a) * l); x.stroke(); };
    hand(d.f, 128, 17, "#241812"); hand((d.m + d.s / 100) / 100, 206, 11, "#241812"); hand(d.s / 100, 216, 4, "#a3222c", 52); x.fillStyle = "#a3222c"; x.beginPath(); x.arc(0, 0, 11, 0, T); x.fill(); x.restore(); return ck;
  }
  const FONT = "A0E11111F111111B1E11111E11111EC0E11101010110ED1C12111111121CE1F10101E10101FF1F10101E101010G0E11101711110FH1111111F111111I0E04040404040EJ0702020202120CK11121418141211L1010101010101FM111B1515111111N11111915131111O0E11111111110EP1E11111E101010Q0E11111115120DR1E11111E141211S0F10100E01011ET1F040404040404U1111111111110EV11111111110A04W1111111515150AX11110A040A1111Y1111110A040404Z1F01020408101F00E11131519110E1040C040404040E20E11010204081F31F02040201110E402060A121F020251F101E0101110E60608101E11110E71F01020408080880E11110E11110E90E11110F01020C-0000001F000000:000C0C000C0C00.00000000000C0C'0C040800000000/00010204081000,00000000000C04 00000000000000".match(/.{15}/g).reduce((o, s) => ((o[s[0]] = s.slice(1).match(/../g).map((h) => parseInt(h, 16))), o), {});
  const DW = 154, DH = 32, PX = 7, [cp, px] = canvas(DW * PX, DH * PX);
  function led(lines) { px.fillStyle = "#000"; px.fillRect(0, 0, cp.width, cp.height); lines.forEach((l, r) => { px.fillStyle = l.c || "#ff9a1c"; for (const [txt, col, right] of l.t) { const s = txt.toUpperCase(); let c0 = right ? DW - s.length * 6 - 1 : col * 6 + 1; for (const ch of s) { const g = FONT[ch] || FONT[" "]; g.forEach((b, y) => { for (let i = 0; i < 5; i++) if (b & (16 >> i)) { px.beginPath(); px.arc((c0 + i + .5) * PX, (r * 8 + y + .5) * PX, PX * .46, 0, 7); px.fill(); } }); c0 += 6; } } }); return cp; }
  const head = { c: "#ff4a24", t: [["LN", 0], ["CAR", 3], ["DEST", 7], ["MIN", 0, 1]] }, row = (l, c, d, m) => ({ t: [[l, 0], [c, 4], [d, 7], [m, 0, 1]] });
  let pidsT = 0;
  function drawPids(dt) {
    pidsT += dt; const p6 = Math.floor(pidsT / 6), now = new Date(), t2 = dec(now), pad = (n) => String(n).padStart(2, "0"), at = LINE[run_ % 5], at1 = LINE[(run_ + 1) % 5], at2 = LINE[(run_ + 2) % 5];
    if (view.w === "dead") return leg === "in" || leg === "parked" && legT < 5 ? led([head, row("--", "8", "-----", Math.floor(pidsT / .86) % 2 ? "ARR" : "")]) : p6 % 4 === 3 ? led([{ t: [] }, { t: [["DUCKS DO NOT COUNT", 3]] }, { t: [["AS PASSENGERS", 6]] }]) : p6 % 3 === 0 ? led([{ t: [] }, { t: [["NO PASSENGERS", 6]] }]) : p6 % 3 === 1 ? led([{ t: [] }, { t: [["TRAINS ARE RUNNING", 4]] }, { t: [["ON THE OTHER SIDE", 4]] }]) : led([head, row("--", "-", "-----", "--")]);
    if (p6 % 4 === 3 && leg !== "in") return led([{ t: [] }, { t: [["TIME " + t2.h + ":" + pad(t2.m) + " DECIMAL", 4]] }, { t: [[["STAND CLEAR OF THE SEA", 1], ["THE HERON IS IN LINE", 2], ["LET THE BIRDS OFF FIRST", 1]][(p6 >> 2) % 3]] }]);
    return leg === "out" ? led([head, row("HZ", "8", at1, "1"), row("HZ", "6", at2, "3")]) : led([head, row("HZ", "8", at, due()), row("HZ", "6", at1, "3"), row("HZ", "8", at2, "5")]);
  }
  function drawPaper() { const [c, x] = canvas(420, 490); x.fillStyle = "#efeadc"; x.fillRect(0, 0, 420, 490); x.fillStyle = "#1c1713"; x.textAlign = "center"; x.font = "900 40px Georgia, serif"; x.fillText("lost in the haze", 210, 56); x.fillRect(18, 74, 384, 3); x.fillRect(18, 80, 384, 1); x.font = "13px Georgia, serif"; x.fillText("FREE  ·  TAKE ONE  ·  " + new Date().toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" }), 210, 98); x.fillRect(18, 107, 384, 1); x.font = "bold 44px Georgia, serif"; const posts = DATA.posts, h = posts.length ? posts[0].title : "posts forthcoming, eventually"; let w = [], y = 158; for (const k of h.split(" ")) { if (x.measureText([...w, k].join(" ")).width > 380) { x.fillText(w.join(" "), 210, y); y += 48; w = []; } w.push(k); } x.fillText(w.join(" "), 210, y); y += 24; x.fillStyle = "#8d8578"; for (let col = 0; col < 3; col++) for (let l = 0; l < 26; l++) { const yy = y + l * 11; if (yy > 470) break; if (col === 1 && l < 13) continue; x.fillRect(18 + col * 131, yy, l % 9 === 8 ? 60 : 118 - (l * 7 % 9), 4); } x.fillStyle = "#6f6a60"; x.fillRect(149, y, 118, 134); x.fillStyle = "#e8b7c4"; x.beginPath(); x.arc(208, y + 62, 34, 0, 7); x.arc(186, y + 74, 22, 0, 7); x.arc(232, y + 74, 24, 0, 7); x.fill(); x.fillStyle = "#2a221c"; x.fillRect(205, y + 84, 7, 40); return c; }
  function drawNotes() { const [c, x] = canvas(900, 640); x.fillStyle = "#efe8d3"; x.fillRect(0, 0, 900, 640); x.strokeStyle = "rgba(80,120,150,.28)"; for (let y = 60; y < 630; y += 34) { x.beginPath(); x.moveTo(0, y); x.lineTo(900, y); x.stroke(); } x.fillStyle = "rgba(90,60,40,.22)"; x.fillRect(436, 0, 28, 640); x.fillStyle = "#2c3a5a"; x.font = "italic 34px 'Bradley Hand', 'Segoe Print', 'Comic Sans MS', cursive"; ["white-throated:", "“old sam peabody", "   peabody peabody”", "", "song sp. — central spot", "", "is that a LINCOLN’S??", "(no.)"].forEach((l, i) => x.fillText(l, 30, 88 + i * 68)); x.save(); x.translate(690, 250); x.strokeStyle = "#4a3426"; x.lineWidth = 5; x.lineJoin = "round"; x.beginPath(); x.moveTo(-118, 30); x.bezierCurveTo(-60, -10, -20, -60, 40, -74); x.bezierCurveTo(50, -112, 108, -112, 112, -68); x.lineTo(138, -58); x.lineTo(110, -48); x.bezierCurveTo(112, 20, 60, 84, -20, 80); x.bezierCurveTo(-60, 78, -80, 56, -118, 30); x.lineTo(-176, 66); x.lineTo(-168, 84); x.lineTo(-92, 56); x.stroke(); x.beginPath(); x.moveTo(-70, 20); x.bezierCurveTo(-20, 40, 30, 20, 42, -30); x.stroke(); for (let i = 0; i < 9; i++) { x.beginPath(); x.moveTo(40 + i % 3 * 18, -10 + Math.floor(i / 3) * 24); x.lineTo(34 + i % 3 * 18, 6 + Math.floor(i / 3) * 24); x.stroke(); } x.beginPath(); x.arc(86, -74, 5, 0, 7); x.fillStyle = "#4a3426"; x.fill(); for (const k of [-4, 26]) { x.beginPath(); x.moveTo(k, 80); x.lineTo(k + 6, 132); x.lineTo(k + 26, 136); x.moveTo(k + 6, 132); x.lineTo(k - 14, 138); x.stroke(); } x.restore(); x.fillStyle = "#2c3a5a"; x.font = "italic 28px 'Bradley Hand', 'Segoe Print', 'Comic Sans MS', cursive"; x.fillText("streaky!!", 745, 455); x.fillText("small brown job", 580, 560); return c; }
  function drawTag() { const [c, x] = canvas(170, 260); x.fillStyle = "#d9c9a0"; x.fillRect(0, 0, 170, 260); x.fillStyle = "#30241a"; x.beginPath(); x.arc(85, 26, 10, 0, 7); x.fill(); x.font = "bold 40px Georgia, serif"; x.textAlign = "center"; x.fillText("hazel", 85, 128); x.fillRect(20, 142, 130, 2); x.font = "italic 20px Georgia, serif"; x.fillText("if found,", 85, 178); x.fillText("say hi", 85, 204); return c; }
  const place = (o, rz, rx = 0) => (p) => { const c = Math.cos(rx), s = Math.sin(rx), y = p[1] * c - p[2] * s, z = p[1] * s + p[2] * c, C = Math.cos(rz), Z = Math.sin(rz); return [o[0] + p[0] * C - y * Z, o[1] + p[0] * Z + y * C, o[2] + z]; };
  const nrm = (rz, v) => [v[0] * Math.cos(rz) - v[1] * Math.sin(rz), v[0] * Math.sin(rz) + v[1] * Math.cos(rz), 0];
  const qClock = [], qPids = [];
  for (const f of [-1, 1]) { const y = 34.4 + f * .087, r = .402, z = 3.12, k = -f; qClock.push(S.quad({ corners: [[6.35 - k * r, y, z + r], [6.35 + k * r, y, z + r], [6.35 + k * r, y, z - r], [6.35 - k * r, y, z - r]], normal: [0, f, 0], centre: [6.35, y, z], gain: 1 })); }
  for (const [cx, cy] of [[6.4, 24], [-6.4, 40]]) for (const f of [-1, 1]) { const y = cy + f * .093, k = -f; qPids.push(S.quad({ corners: [[cx - k * .90, y, 2.962], [cx + k * .90, y, 2.962], [cx + k * .90, y, 2.588], [cx - k * .90, y, 2.588]], normal: [0, f, 0], centre: [cx, y, 2.78], glow: 1, gain: 1.15, worlds: ["dead", "live"], alphaFn: (w, t) => w === "live" ? 1 : (Math.sin(t * 1.7) * Math.sin(t * 13.1) * Math.sin(t * 4.3) > .28 ? .08 : .62) })); }
  { const m = place([4.35, 7.05, 4.16], -.62), y = -.030; S.qMap = S.quad({ corners: [[-.72, y, 1.84], [.72, y, 1.84], [.72, y, .80], [-.72, y, .80]].map(m), normal: nrm(-.62, [0, -1]), centre: m([0, y, 1.3]) }); }
  { const X = (z) => 1.52 - .1383 * (z - .14); S.qCarMap = S.quad({ corners: [[X(1.83), 1.55, 1.83], [X(1.83), .87, 1.83], [X(1.34), .87, 1.34], [X(1.34), 1.55, 1.34]], normal: [-1, 0, 0], centre: [X(1.6), 1.21, 1.6], worlds: ["ride"] }); S.qCarMap.set(canvas(4, 4)[0]); } // the one by the doors
  for (const [w, rz, rx] of [["live", -.12, 0], ["dead", .25, .05]]) { const m = place([7.95, 18.6, 0], rz, rx), x = -.2585; S.quad({ corners: [[x, .172, 1.022], [x, -.172, 1.022], [x, -.172, .618], [x, .172, .618]].map(m), normal: nrm(rz, [-1, 0]), centre: m([x, 0, .8]), worlds: [w] }).set(drawPaper()); }
  { const m = place([7.4, 30.35, .472], .10), x = -.1215; S.quad({ corners: [[x, .149, .344], [x, .066, .344], [x, .066, .216], [x, .149, .216]].map(m), normal: nrm(.1, [-1, 0]), centre: m([x, .1, .28]), worlds: ["dead", "live"] }).set(drawTag()); }
  { const m = place([4.62, 39.0, .006], -1.25), v = [], n = 14, H = (t) => .0055 + .018 * Math.pow(Math.max(0, Math.sin(Math.min(1, t * 1.25) * Math.PI)), .8) * (1 - t * .55); for (const s of [-1, 1]) for (let i = 0; i < n; i++) { const a = i / n, b = (i + 1) / n, P = (t, y) => [...m([s * t * .155, y, H(t)]), .5 + s * t * .5, y > 0 ? 0 : 1]; v.push(...P(a, .115), ...P(b, .115), ...P(b, -.115), ...P(a, .115), ...P(b, -.115), ...P(a, -.115)); } S.quad({ verts: v, worlds: ["dead", "live"], normal: [0, 0, 1], centre: [4.62, 39, .02] }).set(drawNotes()); }
  for (const q of qPids) q.set(led([head])); for (const q of qClock) q.set(drawClock());
  { const svg = $("#st-map svg").cloneNode(true); svg.setAttribute("xmlns", "http://www.w3.org/2000/svg"); svg.setAttribute("width", 1440); svg.setAttribute("height", 1040); const i = new Image(); i.onload = () => { const [c, x] = canvas(1440, 1040); x.fillStyle = "#fff"; x.fillRect(0, 0, 1440, 1040); x.drawImage(i, 0, 0, 1440, 1040); S.qMap.set(c); const [c2, x2] = canvas(1024, 740); x2.fillStyle = "#6f6a62"; x2.fillRect(0, 0, 1024, 740); x2.fillStyle = "#2a2622"; x2.fillRect(14, 14, 996, 712); x2.drawImage(c, 22, 22, 980, 696); S.qCarMap.set(c2); }; i.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(svg)); S.qMap.set(canvas(4, 4)[0]); }
  { const [c, x] = canvas(230, 420), P = [-2.99, 31.60, 1.20], h = 1.7308; x.fillStyle = "#f3d9dc"; x.fillRect(0, 0, 230, 420); x.fillStyle = "#7c1f2c"; x.fillRect(0, 0, 230, 62); x.fillStyle = "#fff"; x.textAlign = "center"; x.font = "bold 30px " + css; x.fillText("PARKING", 115, 42); x.fillStyle = "#2b1a1c"; x.textAlign = "left"; x.font = "bold 21px " + css; ["vehicle", "swan", "", "color", "white", "", "where", "track 1", "", "fine", "1 fish"].forEach((l, i) => { x.globalAlpha = i % 3 ? 1 : .55; x.fillText(l, 22, 100 + i * 27); }); x.globalAlpha = 1; const t = S.setTex(S.gl.createTexture(), c), X = Math.cos(h) * .10, Y = Math.sin(h) * .10; Z.props = [{ w: "dead", t, q: [[P[0] - X, P[1] - Y, P[2]], [P[0] + X, P[1] + Y, P[2]], [P[0] + X * 1.1, P[1] + Y * 1.1, P[2] - .36], [P[0] - X * .9, P[1] - Y * .9, P[2] - .36]], f0: [0, 0, 1, 1], f1: [0, 0, 1, 1], k: 1, a: 1, tint: [.52, .55, .55] }]; }
  const setAll = (qs, c) => { qs[0].set(c); for (const q of qs.slice(1)) q.tex = qs[0].tex; };
  let clockT = 0; function pictures(dt) { clockT -= dt; if (clockT <= 0) { clockT = .43; setAll(qClock, drawClock()); setAll(qPids, drawPids(.43)); } }

  // ---------------------------------------------------------------- things you can touch, as real focusable elements
  const spots = $("#st-spots"), walkL = []; let shown = [];
  function buildSpots() {
    spots.textContent = ""; shown = []; const n = view.a.n;
    for (const t of THINGS) { if (!t.in.includes(n) || (t.w && t.w !== view.w) || (t.when && !t.when())) continue; const c = CARDS[t.id], b = doc.createElement("button"); b.type = "button"; b.className = "st-spot" + (t.bare ? " bare" : "") + (t.id === "dive" || t.id === "stepout" ? " wet" : ""); b.innerHTML = t.label ? "<i></i><span></span>" : "<i></i>"; if (t.label) b.lastChild.textContent = t.label; else b.setAttribute("aria-label", t.quiet); const s = { b, at: t.at, t }; b.onclick = (e) => { e.stopPropagation(); A.tick(); s.tapped = performance.now() + 2600; t.go ? t.go() : openCard(t.id, t); }; b.onpointerenter = () => A.tick(); spots.append(b); shown.push(s); }
    if (view.w !== "ride") for (const m of WAYS[n]) { const p = NODES[m], at = n === "mezz" ? [5.2, 16, 0] : m === "mezz" ? [6.5, 11.4, .75] : [p[0], p[1], 0]; const d = Math.hypot(at[0] - cam.p[0], at[1] - cam.p[1]), k = d > 9 ? 9 / d : 1, q = m === "mezz" || n === "mezz" ? at : [cam.p[0] + (at[0] - cam.p[0]) * k, cam.p[1] + (at[1] - cam.p[1]) * k, n === "water" ? -.4 : 0]; const b = doc.createElement("button"); b.type = "button"; b.className = "st-walk"; b.setAttribute("aria-label", "walk to " + NAMES[m]); b.innerHTML = '<svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="17"/><path d="M12 24l8-9 8 9"/></svg>'; b.onclick = (e) => { e.stopPropagation(); walk(m); }; spots.append(b); shown.push({ b, at: q, walk: 1 }); }
  }
  function placeSpots() {
    const w = el.clientWidth, h = el.clientHeight; for (const s of shown) { const p = S.project(s.at); if (!p || p[0] < -.05 || p[0] > 1.05 || p[1] < -.05 || p[1] > 1.05 || moving) { if (!s.off) { s.off = 1; s.b.classList.add("off"); s.b.tabIndex = -1; } continue; } if (s.off !== 0) { s.off = 0; s.b.classList.remove("off"); s.b.tabIndex = 0; }
      const x = p[0] * w, y = p[1] * h; if (s.walk) { const d = [s.at[0] - cam.p[0], s.at[1] - cam.p[1], s.at[2] - cam.p[2]], L = Math.hypot(...d), sq = clamp(Math.abs(d[2]) / L + .16, .36, 1), k = clamp(5 / L, .82, 1.25), rot = wrap(Math.atan2(d[0], d[1]) - cam.yaw); s.b.style.transform = `translate(${x}px,${y}px) translate(-50%,-50%) scale(${k},${k * sq}) rotate(${rot * .6}rad)`; } else { s.b.style.transform = `translate(${x}px,${y}px)`; s.b.classList.toggle("near", coarse && (s.t.bare ? performance.now() < (s.tapped || 0) : Math.hypot(p[0] - .5, (p[1] - .5) * .8) < .2)); s.b.classList.toggle("flip", p[0] > .72); } }
  }

  // ---------------------------------------------------------------- moving
  let moving = false, tween = null, drag = null, vx = 0, vy = 0, sway = 0, mouse = null, lastDrop = null;
  const anim = (sec, fn) => new Promise((r) => { tween = { t: 0, sec, fn, r }; });
  const busy = (v) => { moving = v; el.classList.toggle("moving", v); };
  function remember() { store.set("st", JSON.stringify([view.w === "ride" ? "live" : view.w, view.a.n === "ride" ? "bench" : view.a.n, +cam.yaw.toFixed(2)])); }
  function arrive() { busy(false); buildSpots(); S.simCentre(cam.p[1]); S.dustAround(cam.p); remember(); tidy(); warm(view.w, WAYS[view.a.n].filter((n) => n !== "water")); if (view.w === "live" && !save) { if (["edge", "bench"].includes(view.a.n)) tex("live_water_e1", { repeat: true }); } }
  async function walk(n) {
    if (moving || !NODES[n]) return; closeCard(); busy(true); say(""); let v; try { v = await spot(view.w, n); } catch (e) { busy(false); say("the way’s blocked. try again?"); return; }
    const from = [...cam.p], to = NODES[n], L = LOOK[n], y0 = cam.yaw, p0 = cam.pitch, stairs = from[2] > 4 || to[2] > 4, dist = Math.hypot(from[0] - to[0], from[1] - to[1]); const dir = Math.atan2(to[0] - from[0], to[1] - from[1]), y1 = y0 + wrap(L[0] + (Math.abs(wrap(dir)) > 2 && n !== "water" ? Math.PI : 0) - y0);
    const path = [from, to]; const seg = path.slice(1).map((p, i) => Math.hypot(...p.map((c, k) => c - path[i][k]))), tot = seg.reduce((a, b) => a + b);
    if (calm) { await anim(.35, (t) => (view.fade = 1 - t)); view.a = v; cam.p = [...to]; cam.yaw = L[0]; cam.pitch = L[1]; await anim(.45, (t) => (view.fade = t)); arrive(); return; }
    if (stairs) { // too much would slide past itself on the way, so: start walking, a dark beat with footsteps, arrive walking
      const down = from[2] > 4, a1 = down ? [from[0] + .7, from[1] - .1, from[2]] : [from[0] + .15, from[1] - 1.1, from[2]], a2 = down ? [to[0] + .22, to[1] - 2.3, to[2] + .32] : [to[0] + .95, to[1] - .35, to[2]], turn = clamp(wrap((down ? .95 : Math.PI) - y0), -.8, .8); for (let i = 0; i < 8; i++) setTimeout(A.step, 180 + i * 330);
      await anim(1.0, (t) => { const e = t * t * (1.6 - .6 * t); cam.p = from.map((c, i) => lerp(c, a1[i], e)); cam.yaw = y0 + turn * smooth(t); cam.pitch = lerp(p0, -.16, smooth(t)); view.fade = 1 - smooth(clamp((t - .3) / .7, 0, 1)); });
      view.a = v; cam.p = [...a2]; cam.yaw = L[0]; S.simCentre(to[1]); await anim(.3, () => { view.fade = 0; });
      await anim(2.0, (t) => { const e = 1 - Math.pow(1 - t, 2.6); cam.p = a2.map((c, i) => lerp(c, to[i], e)); cam.p[2] += Math.sin(t * 13) * .012 * (1 - t); cam.yaw = L[0] + (down ? -.22 : .45) * (1 - e); cam.pitch = L[1] - .10 * (1 - e); view.fade = smooth(Math.min(1, t * 1.7)); });
      view.fade = 1; cam.p = [...to]; arrive(); return;
    }
    view.b = v; view.mix = 0; const sec = clamp(1.1 + dist * .085, 1.5, 3.6); let stepAt = .1; if (n === "water") A.plop(.7);
    await anim(sec, (t) => { const e = smooth(t); let d = e * tot, i = 0; while (i < seg.length - 1 && d > seg[i]) d -= seg[i++]; const k = d / seg[i]; cam.p = path[i].map((c, j) => lerp(c, path[i + 1][j], k)); cam.p[2] += Math.sin(e * tot * 4.2) * .018 * Math.sin(t * Math.PI); const turn = smooth(clamp(t * 1.15, 0, 1)); cam.yaw = lerp(y0, y1, turn); cam.pitch = lerp(p0, L[1], turn); view.mix = smooth(clamp((t - .30) / .42, 0, 1)); if (t > stepAt && t < .95) { stepAt += .62 / sec; if (n !== "water" && view.a.n !== "water") A.step(); else { S.drop(cam.p[0], cam.p[1], .3, .35); A.drip(1.6); } } });
    view.a = v; view.b = null; view.mix = 0; cam.p = [...to]; arrive();
  }
  async function dive(hit) {
    if (moving || view.w === "ride") return; closeCard(); busy(true); say(""); const n = view.a.n, w = view.w, nw = other(w), to = nw === "dead" && n === "water" ? "edge" : n; const job = spot(nw, to); job.catch(() => {}); S.loadGeo(nw); photos(nw);
    const p0 = [...cam.p], tx = hit ? clamp(hit[0], -3.6, 3.7) : clamp(p0[0] - 3, -3, 2.6), ty = hit ? clamp(hit[1], p0[1] - 7, p0[1] + 7) : p0[1] + 2.4, y0 = cam.yaw, q0 = cam.pitch, face = y0 + wrap(Math.atan2(tx - p0[0], ty - p0[1]) - y0), drop = p0[2] > 4;
    if (!calm) await anim(drop ? 1.5 : 1.15, (t) => { const e = smooth(t), g = t * t; cam.p = [lerp(p0[0], tx, e), lerp(p0[1], ty, e), lerp(p0[2] + Math.sin(Math.min(1, t * 1.6) * Math.PI) * .35, S.W + .12, g)]; cam.yaw = lerp(y0, face, smooth(Math.min(1, t * 1.8))); cam.pitch = lerp(q0, -1.45, smooth(clamp(t * 1.25, 0, 1))); if (t > .8) view.white = (t - .8) * 1.6; });
    A.dive(); S.scare(tx, ty); Z.fuss(); const y1 = cam.yaw; let v; const t0 = performance.now(); view.wet = 1; const hold = anim(1e9, () => { const k = (performance.now() - t0) / 1000; view.wet = 1; view.white = Math.max(0, .34 - k * .5); cam.p[2] = S.W + .10; cam.roll = Math.min(Math.PI * .5, k * 1.7); view.fade = Math.max(.25, 1 - k * .5); }); try { [v] = await Promise.all([job, S.loadGeo(nw), new Promise((r) => setTimeout(r, calm ? 200 : 750))]); } catch (e) { tween = null; view.wet = view.white = 0; view.fade = 1; cam.p = p0; cam.roll = 0; cam.pitch = q0; busy(false); return; }
    tween = null; view.w = nw; view.a = v; view.b = null; const L = LOOK[to], dst = NODES[to]; A.world(nw, 2.2); A.surface(); el.dataset.world = nw; const r0 = cam.roll - Math.PI * .5 - .9, y2 = y1 + wrap(L[0] - y1);
    if (calm) { cam.p = [...dst]; cam.yaw = L[0]; cam.pitch = L[1]; cam.roll = 0; view.wet = view.white = 0; await anim(.5, (t) => (view.fade = t)); } else { S.simCentre(dst[1]); await anim(2.1, (t) => { const e = 1 - Math.pow(1 - t, 3); cam.p = [lerp(tx, dst[0], smooth(t)), lerp(ty, dst[1], smooth(t)), lerp(S.W + .1, dst[2], e)]; cam.pitch = lerp(1.35, L[1], smooth(clamp(t * 1.15, 0, 1))); cam.yaw = lerp(y1, y2, smooth(t)); cam.roll = r0 * Math.pow(1 - t, 2.4); view.wet = Math.pow(1 - t, 2.2); view.white = Math.max(0, .5 - t * 3); view.fade = Math.min(1, .3 + t * 2.4); }); for (let i = 0; i < 3; i++) S.drop(tx + i * .2, ty, .35, .5); }
    cam.roll = 0; view.wet = view.white = 0; view.fade = 1; cam.p = [...dst]; arrive();
  }
  async function board() {
    if (moving || leg !== "parked") return; hold = true; closeCard(); busy(true); A.chime(); say("doors closing. mind the heron."); const job = Promise.all([spot("ride", "ride"), S.loadGeo("ride")]); const p0 = [...cam.p], y0 = cam.yaw, y1 = y0 + wrap(-Math.PI / 2 - y0);
    await anim(calm ? .4 : 1.7, (t) => { const e = smooth(t); if (!calm) { cam.p = [lerp(p0[0], -.55, e), lerp(p0[1], 34.35, e), lerp(p0[2], 1.35, e)]; cam.yaw = lerp(y0, y1, smooth(Math.min(1, t * 1.6))); } view.fade = 1 - smooth(clamp((t - .55) / .45, 0, 1)); }); A.train(); let v; try { [v] = await job; } catch (e) { hold = false; view.fade = 1; cam.p = p0; busy(false); return; } await new Promise((r) => setTimeout(r, calm ? 100 : 1500));
    view.w = "ride"; view.a = v; view.b = null; el.dataset.world = "ride"; cam.p = [...NODES.ride]; cam.yaw = calm ? LOOK.ride[0] : .55; cam.pitch = LOOK.ride[1]; A.world("ride", 3); say(""); await anim(calm ? 1 : 5.2, (t) => { view.fade = smooth(Math.min(1, t * 2.2)); if (!calm) cam.yaw = lerp(.55, LOOK.ride[0], smooth(clamp((t - .28) / .72, 0, 1))); }); arrive(); // doors and map first, then the moon
  }
  async function alight() { if (moving) return; closeCard(); busy(true); A.chime(); const job = Promise.all([spot("live", "bench"), S.loadGeo("live")]); await anim(1.1, (t) => (view.fade = 1 - smooth(t))); let v; try { [v] = await job; } catch (e) { view.fade = 1; busy(false); return; } view.w = "live"; view.a = v; el.dataset.world = "live"; hold = false; setLeg("parked", 26); cam.p = [...NODES.bench]; [cam.yaw, cam.pitch] = LOOK.bench; A.world("live", 2); await anim(1.4, (t) => (view.fade = smooth(t))); arrive(); }

  // ---------------------------------------------------------------- looking
  const cv = $("#st-view"), rel = (e) => { const r = cv.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
  cv.addEventListener("pointerdown", (e) => { if (e.button) return; drag = { x: e.clientX, y: e.clientY, far: 0, t: performance.now() }; try { cv.setPointerCapture(e.pointerId); } catch (x) {} vx = vy = 0; el.classList.add("drag"); });
  cv.addEventListener("pointermove", (e) => {
    const [nx, ny] = rel(e); mouse = [nx, ny]; const w = moving ? null : S.onWater(nx, ny);
    if (w && w[2] < 24) { if (!lastDrop || Math.hypot(w[0] - lastDrop[0], w[1] - lastDrop[1]) > .07) { const dx = lastDrop ? w[0] - lastDrop[0] : 0, dy = lastDrop ? w[1] - lastDrop[1] : 0, sp = Math.min(1, Math.hypot(dx, dy) * 2); if (lastDrop && Math.hypot(dx, dy) < 3) { const n = Math.min(5, Math.ceil(Math.hypot(dx, dy) / .16)); for (let i = 1; i <= n; i++) S.drop(lastDrop[0] + dx * i / n, lastDrop[1] + dy * i / n, .11, .05 + .11 * sp); if (view.w === "dead") { S.pushPetals(w[0], w[1], dx, dy); Z.lure(w); } } lastDrop = w; } } else lastDrop = null;
    if (!drag) { cv.style.cursor = w && w[2] < 24 && view.w !== "ride" ? "pointer" : "grab"; return; } const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.far += Math.abs(dx) + Math.abs(dy); if (moving) return; const k = cam.fov / el.clientHeight * (coarse ? 1.35 : 1.05); cam.yaw -= dx * k; cam.pitch = clamp(cam.pitch + dy * k, -1.35, 1.35); vx = lerp(vx, -dx * k * 60, .4); vy = lerp(vy, dy * k * 60, .4);
  });
  const up = (e) => { if (!drag) return; const tap = drag.far < 7 && performance.now() - drag.t < 450; drag = null; el.classList.remove("drag"); if (tap) { vx = vy = 0; const [nx, ny] = rel(e), w = S.onWater(nx, ny); if (card.classList.contains("on")) return closeCard(); if (w && w[2] < 24 && view.w !== "ride" && !moving && masked(nx, ny, w)) { S.drop(w[0], w[1], .22, .7); S.scare(w[0], w[1]); A.plop(); dive(w); } } };
  cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", () => { drag = null; el.classList.remove("drag"); }); cv.addEventListener("pointerleave", () => { lastDrop = null; });
  const masked = (nx, ny, w) => Math.abs(w[0]) < 4.25 && w[1] < 74 && !(view.w === "live" && w[0] < -1.0 && leg !== "away") && Math.hypot(w[0] - .6, (w[1] - 42) * .8) > (view.w === "dead" ? 1.4 : 0);
  cv.addEventListener("wheel", (e) => { e.preventDefault(); zoom = clamp(zoom + e.deltaY * .0006, -.42, .16); }, { passive: false }); let zoom = 0;
  const keys = {}; addEventListener("keydown", (e) => { if (!root.classList.contains("station-on") || e.metaKey || e.ctrlKey || e.altKey) return; if (e.key === "Escape") { if (mapEl.open) mapEl.close(); else closeCard(); return; } if (mapEl.open) return; if (/^Arrow|^[wasd]$/i.test(e.key)) { keys[e.key.toLowerCase()] = 1; if (/^Arrow/.test(e.key)) e.preventDefault(); } else if (e.key === "m") openMap(); }); addEventListener("keyup", (e) => { delete keys[e.key.toLowerCase()]; }); addEventListener("blur", () => { for (const k in keys) delete keys[k]; });
  function forward(sign) { if (moving) return; let best = null, bd = .75; for (const n of WAYS[view.a.n]) { const p = NODES[n], t = view.a.n === "mezz" ? [5.2, 16] : n === "mezz" ? [6.5, 11.4] : p, a = Math.abs(wrap(Math.atan2(t[0] - cam.p[0], t[1] - cam.p[1]) - cam.yaw - (sign < 0 ? Math.PI : 0))); if (a < bd) { bd = a; best = n; } } if (best) walk(best); }

  // ---------------------------------------------------------------- words
  const sayEl = $("#st-say"); let sayT; function say(t, quiet) { clearTimeout(sayT); sayEl.textContent = t || ""; sayEl.classList.toggle("on", !!t); if (t && !quiet) sayT = setTimeout(() => sayEl.classList.remove("on"), 5200); }
  const card = $("#st-card"); let cardFor = null;
  function openCard(id, t) { const c = CARDS[id]; if (!c) return; cardFor = t; $("h2", card).textContent = c.title; const p = $("p", card); p.textContent = id === "horloge" ? `it’s ${(() => { const d = dec(new Date()); return d.h + ":" + String(d.m).padStart(2, "0"); })()}, ${rep(new Date())}. ten hours in a day, a hundred minutes in each.` : c.text; const a = $("a", card); a.hidden = !c.href; a.href = c.href || "#"; a.textContent = c.go; a.target = c.out ? "_blank" : ""; a.rel = c.out ? "noopener" : ""; card.classList.add("on"); card.inert = false; if (id === "now") A.pick(); if (id === "ticket") A.honk(); if (id === "sparrows") A.bird(1.2); setTimeout(() => (c.href ? a : $("button", card)).focus({ preventScroll: true }), 60); }
  function closeCard() { if (!card.classList.contains("on")) return; card.classList.remove("on"); card.inert = true; cardFor = null; }
  card.inert = true; $("button", card).onclick = closeCard;
  const mapEl = $("#st-map"); function openMap() { closeCard(); A.tick(); mapEl.showModal(); } $("#st-mapbtn").onclick = openMap; $("button", mapEl).onclick = () => mapEl.close(); mapEl.addEventListener("click", (e) => { if (e.target === mapEl) mapEl.close(); });
  const sndB = $("#st-sound"); function snd(on) { sndB.setAttribute("aria-pressed", on); $("span", sndB).textContent = on ? "sound on" : "sound off"; if (on) A.start(); else A.stop(); try { localStorage.setItem("station-sound", on ? "1" : "0"); } catch (e) {} } sndB.onclick = () => { snd(sndB.getAttribute("aria-pressed") !== "true"); };
  let want = false; try { want = localStorage.getItem("station-sound") === "1"; } catch (e) {} if (want) { const go = () => { removeEventListener("pointerdown", go); removeEventListener("keydown", go); if (sndB.getAttribute("aria-pressed") !== "true") snd(true); }; addEventListener("pointerdown", go); addEventListener("keydown", go); }
  // leaving for a page: let it go dark first
  el.addEventListener("click", (e) => { const a = e.target.closest("a[href]"); if (!a || a.target || e.metaKey || e.ctrlKey || e.shiftKey) return; if (a.origin !== location.origin) return; e.preventDefault(); remember(); A.stop(); el.classList.add("leaving"); setTimeout(() => (location.href = a.href), calm ? 0 : 420); });
  addEventListener("pageshow", (e) => { if (e.persisted) { el.classList.remove("leaving"); if (sndB.getAttribute("aria-pressed") === "true") A.start(); } });

  // ---------------------------------------------------------------- loop
  let scale = Math.min(devicePixelRatio || 1, coarse ? 1.6 : 1.75), slow = 0, fast = 0;
  function fit() { const w = el.clientWidth, h = el.clientHeight; if (!w || !h) return; S.size(Math.round(w * scale), Math.round(h * scale)); }
  addEventListener("resize", fit); fit(); let last = 0, raf = 0;
  function loop(ms) {
    raf = requestAnimationFrame(loop); const raw = (ms - last) / 1000, dt = Math.min(.05, raw); last = ms; if (doc.hidden || !root.classList.contains("station-on")) return;
    if (raw < .2) { if (raw > .030) { if (++slow > 50 && scale > .7) { scale = Math.max(.7, scale * .82); slow = 0; fit(); } } else slow = Math.max(0, slow - .5); }
    if (tween) { const T = tween; T.t += dt; const k = Math.min(1, T.t / T.sec); T.fn(k); if (k >= 1 && tween === T) { tween = null; T.r(); } }
    if (!moving) { if (!drag) { cam.yaw += vx * dt; cam.pitch = clamp(cam.pitch + vy * dt, -1.35, 1.35); const f = Math.pow(.02, dt); vx *= f; vy *= f; } const kx = (keys.arrowright || keys.d ? 1 : 0) - (keys.arrowleft || keys.a ? 1 : 0); if (kx) vx = lerp(vx, kx * 1.25, .12); if (keys.arrowup || keys.w) { delete keys.arrowup; delete keys.w; forward(1); } if (keys.arrowdown || keys.s) { delete keys.arrowdown; delete keys.s; forward(-1); } }
    const asp = el.clientWidth / el.clientHeight, base = asp < .8 ? 1.32 : asp < 1.2 ? 1.12 : .94; cam.fov = lerp(cam.fov, clamp(base + zoom, .42, 1.45), 1 - Math.pow(.001, dt));
    const keep = [cam.yaw, cam.pitch, cam.p[2], cam.p[0], cam.roll]; if (!calm && !moving) { sway += dt; if (view.w === "ride") { cam.roll = Math.sin(sway * 1.1) * .006 + Math.sin(sway * 2.7) * .003; cam.p[0] += Math.sin(sway * 1.3) * .008; cam.p[2] += Math.sin(sway * 5.3) * .0025; } else { cam.yaw += Math.sin(sway * .23) * .004; cam.pitch += Math.sin(sway * .31) * .003; cam.p[2] += Math.sin(sway * .9) * .004; } }
    timetable(dt); pictures(dt); S.frame(ms); placeSpots(); if (A.on) A.listener(cam.p, [Math.sin(cam.yaw) * Math.cos(cam.pitch), Math.cos(cam.yaw) * Math.cos(cam.pitch), Math.sin(cam.pitch)]); [cam.yaw, cam.pitch, cam.p[2], cam.p[0], cam.roll] = keep;
    if (view.w === "dead" && !moving && Math.random() < dt * .5) { const x = .6 + (Math.random() - .5) * 5, y = 42 + (Math.random() - .5) * 6; S.drop(x, y, .09, .16); }
  }

  // ---------------------------------------------------------------- switching to the regular site and back
  const plain = () => { A.stop(); root.classList.remove("station-on"); cancelAnimationFrame(raf); };

  (async function () {
    let w = "dead", n = "mezz", yaw = null; try { const s = JSON.parse(store.get("st")); if (s && NODES[s[1]] && (s[0] === "dead" || s[0] === "live") && !(s[0] === "dead" && s[1] === "water")) [w, n, yaw] = s; } catch (e) {}
    const q = new URLSearchParams(location.search); if (S.debug) { w = q.get("w") || w; n = q.get("n") || n; yaw = q.has("yaw") ? +q.get("yaw") : null; }
    TR.mode = "away"; if (S.debug && q.has("leg")) { leg = q.get("leg"); legT = +(q.get("t") || 0); TR.mode = leg === "parked" ? leg : leg === "away" ? leg : "moving"; }
    const bar = $("#st-load"); try { const [sh, tiles] = await Promise.all(["shots", "tiles"].map(async (f) => (await fetch(S.base + "pano/" + f + ".json" + S.v)).json())); SHOTS = sh; Z.meta(tiles); for (const c of Z.cast()) THINGS.push({ id: c.id, at: c.at, in: Object.keys(tiles).filter((k) => k.startsWith(c.w + "_" + c.id + "_") && !/_m$/.test(k)).map((k) => k.split("_")[2]), w: c.w, label: c.name, bare: 1, when: () => c.seen > .5, go: () => Z.poke(c.id) }); const [v] = await Promise.all([spot(w, n), S.loadGeo(w)]); view.w = w; view.a = v; el.dataset.world = w; cam.p = [...NODES[n]]; [cam.yaw, cam.pitch] = LOOK[n]; if (yaw != null) cam.yaw = yaw; if (S.debug && q.has("pitch")) cam.pitch = +q.get("pitch"); } catch (e) { console.error(e); plain(); return; }
    busy(true); raf = requestAnimationFrame(loop); bar.classList.add("gone"); await anim(calm || S.debug ? .3 : 1.8, (t) => (view.fade = smooth(t))); arrive(); el.classList.add("ready"); S.loadGeo("train"); photos(w).then(() => setTimeout(() => { S.loadGeo(other(w)); photos(other(w)); }, 1200));
    Object.assign(S, { setLeg, leg: () => [leg, +legT.toFixed(2), +TR.dy.toFixed(1), !!(sets[view.w] && sets[view.w].ok)], walk, dive, board, alight, THINGS, state: () => ({ moving, w: view.w, n: view.a && view.a.n, spots: shown.map((s) => [s.b.textContent || s.b.getAttribute("aria-label"), !s.off]) }) });
  })();
})();
