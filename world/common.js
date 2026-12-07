// Gemeinsame Bausteine für die 3D-Welten (lässiger, runder Cartoon-Look).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/addons/RoomEnvironment.js';
export { THREE };

export const W = 1080, H = 1920;
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const ease = t => { t = clamp(t); return 1 - Math.pow(1 - t, 3); };
export const smooth = t => { t = clamp(t); return t * t * (3 - 2 * t); };
export const lerp = (a, b, k) => a + (b - a) * k;
export const lerp3 = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];

export function setup(bg = '#f3d9c4') {
  const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  r.setSize(W, H);
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
  r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = .92;
  r.outputColorSpace = THREE.SRGBColorSpace;
  document.body.appendChild(r.domElement);
  const S = new THREE.Scene(); S.background = new THREE.Color(bg); S.fog = new THREE.Fog(bg, 16, 34);
  const cam = new THREE.PerspectiveCamera(42, W / H, 0.1, 100);
  // Umgebungslicht aus einem virtuellen Raum: realistische Reflexionen und weiche Aufhellung
  const pm = new THREE.PMREMGenerator(r); S.environment = pm.fromScene(new RoomEnvironment(), .04).texture; S.environmentIntensity = .4;
  S.add(new THREE.HemisphereLight('#fff3e6', '#8a6a5a', .9));
  const sun = new THREE.DirectionalLight('#fff1dc', 2.0);
  sun.position.set(-4, 8, 6); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 14; sun.shadow.blurSamples = 16;
  Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9 });
  S.add(sun);
  return { r, S, cam, sun };
}

export const mat = (c, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: .75, metalness: 0, ...o });
export function box(w, h, d, c, rad = .08) {
  const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 4, Math.min(rad, w / 2.01, h / 2.01, d / 2.01)), mat(c));
  m.castShadow = m.receiveShadow = true; return m;
}
export function mesh(geo, c, o = {}) { const m = new THREE.Mesh(geo, mat(c, o)); m.castShadow = m.receiveShadow = true; return m; }
export function put(parent, m, x, y, z) { m.position.set(x, y, z); parent.add(m); return m; }

// ---------------------------------------------------------------- Texturen (prozedural, keine fremden Bilder)
function canvasTex(w, h, draw, rx = 1, ry = 1) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const tx = new THREE.CanvasTexture(c); tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.repeat.set(rx, ry);
  tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 4; return tx;
}
let _seed = 7; const rnd = () => (_seed = (_seed * 16807) % 2147483647) / 2147483647;
export const woodTex = (rx, ry, base = [201, 154, 116]) => canvasTex(512, 512, (g, w, h) => {
  const pw = w / 4;
  for (let i = 0; i < 4; i++) { const v = (rnd() - .5) * 24; g.fillStyle = `rgb(${base[0] + v},${base[1] + v * .8},${base[2] + v * .6})`; g.fillRect(i * pw, 0, pw, h);
    for (let k = 0; k < 26; k++) { g.strokeStyle = `rgba(90,55,30,${.05 + rnd() * .08})`; g.lineWidth = 1 + rnd() * 2; g.beginPath();
      const x = i * pw + rnd() * pw; g.moveTo(x, 0); for (let y = 0; y <= h; y += 32) g.lineTo(x + Math.sin(y * .02 + k) * 3, y); g.stroke(); }
    g.fillStyle = 'rgba(60,35,20,.45)'; g.fillRect(i * pw, 0, 2, h); const cut = rnd() * h; g.fillRect(i * pw, cut, pw, 2); }
}, rx, ry);
export const tileTex = (rx, ry, col = '#ffffff', grout = '#d9d2c8') => canvasTex(256, 256, (g, w, h) => {
  g.fillStyle = grout; g.fillRect(0, 0, w, h); const n = 4, s = w / n;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const v = Math.floor(rnd() * 10); g.fillStyle = col; g.globalAlpha = 1; g.fillRect(i * s + 3, j * s + 3, s - 6, s - 6);
    g.fillStyle = `rgba(0,0,0,${v / 400})`; g.fillRect(i * s + 3, j * s + 3, s - 6, s - 6); g.fillStyle = 'rgba(255,255,255,.35)'; g.fillRect(i * s + 6, j * s + 6, s - 12, 4); }
}, rx, ry);
export const speckleTex = (rx, ry, base = '#f4f1ea') => canvasTex(256, 256, (g, w, h) => {
  g.fillStyle = base; g.fillRect(0, 0, w, h); for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(0,0,0,${rnd() * .07})`; g.fillRect(rnd() * w, rnd() * h, 2, 2); }
}, rx, ry);
export const plasterTex = (rx, ry, base = '#f6e7d8') => canvasTex(256, 256, (g, w, h) => {
  g.fillStyle = base; g.fillRect(0, 0, w, h); for (let i = 0; i < 1400; i++) { g.fillStyle = `rgba(${rnd() < .5 ? '0,0,0' : '255,255,255'},${rnd() * .035})`; g.beginPath(); g.arc(rnd() * w, rnd() * h, 1 + rnd() * 3, 0, 7); g.fill(); }
}, rx, ry);
export function texMat(tex, o = {}) { return new THREE.MeshStandardMaterial({ map: tex, roughness: .7, ...o }); }

// weicher Kontaktschatten unter Objekten (wirkt wie Umgebungsverdeckung)
let _blobTex = null;
export function blob(w, d, op = .35) {
  if (!_blobTex) { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
    const gr = g.createRadialGradient(64, 64, 4, 64, 64, 64); gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); _blobTex = new THREE.CanvasTexture(c); }
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({ map: _blobTex, transparent: true, opacity: op, depthWrite: false }));
  m.rotation.x = -Math.PI / 2; m.position.y = .012; m.renderOrder = 1; return m;
}

// ---------------------------------------------------------------- Figur
// Runde, freundliche Figur. pose(): Arme, Gesicht, Laufen, Ducken.
export function makeGuy(shirt = '#ff8c42', pants = '#3d5a80', skin = '#ffcf9e', hairC = '#5b3a29') {
  const g = new THREE.Group(), body = new THREE.Group(); g.add(body);
  const torso = mesh(new THREE.CapsuleGeometry(.55, .9, 8, 24), shirt); torso.position.y = 1.5; body.add(torso);
  const headG = new THREE.Group(); headG.position.y = 2.75; body.add(headG);
  headG.add(mesh(new THREE.SphereGeometry(.55, 32, 24), skin));
  const hair = mesh(new THREE.SphereGeometry(.575, 32, 24, 0, Math.PI * 2, 0, Math.PI / 2.4), hairC); hair.position.y = .1; headG.add(hair);
  const eyeM = mat('#1d1d24', { roughness: .3 });
  const white = mat('#ffffff', { roughness: .2 }), shine = new THREE.MeshBasicMaterial({ color: '#ffffff' });
  const eyes = [-.2, .2].map(x => { const e = new THREE.Group(); e.position.set(x, .03, .47);
    const w = new THREE.Mesh(new THREE.SphereGeometry(.11, 20, 16), white); w.scale.set(1, 1.15, .55); e.add(w);
    const p = new THREE.Mesh(new THREE.SphereGeometry(.07, 16, 12), eyeM); p.position.z = .045; p.scale.set(1, 1.1, .6); e.add(p);
    const s = new THREE.Mesh(new THREE.SphereGeometry(.022, 8, 6), shine); s.position.set(.025, .03, .085); e.add(s); headG.add(e); return e; });
  const blush = mat('#ff9a8a', { roughness: .9, transparent: true, opacity: .55 });
  [-.32, .32].forEach(x => { const c = new THREE.Mesh(new THREE.SphereGeometry(.09, 12, 8), blush); c.scale.set(1, .6, .3); c.position.set(x, -.12, .45); headG.add(c); });
  const nose = new THREE.Mesh(new THREE.SphereGeometry(.07, 12, 10), mat('#f4b98a')); nose.position.set(0, -.07, .55); headG.add(nose);
  [-.55, .55].forEach(x => { const e = new THREE.Mesh(new THREE.SphereGeometry(.12, 12, 10), mat(skin)); e.scale.set(.5, 1, .8); e.position.set(x, 0, 0); headG.add(e); });
  const brows = [-.2, .2].map(x => { const b = new THREE.Mesh(new THREE.CapsuleGeometry(.025, .14, 4, 8), mat(hairC)); b.rotation.z = Math.PI / 2; b.position.set(x, .22, .52); headG.add(b); return b; });
  const smile = new THREE.Mesh(new THREE.TorusGeometry(.12, .03, 8, 20, Math.PI), eyeM); smile.position.set(0, -.24, .5); smile.rotation.z = Math.PI; headG.add(smile);
  const oMouth = new THREE.Mesh(new THREE.SphereGeometry(.09, 16, 12), mat('#7a2230')); oMouth.scale.set(1, 1.3, .4); oMouth.position.set(0, -.26, .5); headG.add(oMouth);
  const arm = (side) => { const a = new THREE.Group(); a.position.set(side * .62, 2.0, 0);
    const m = mesh(new THREE.CapsuleGeometry(.14, .75, 6, 12), shirt); m.position.y = -.45; a.add(m);
    const h = mesh(new THREE.SphereGeometry(.16, 16, 12), skin); h.position.y = -.92; a.add(h); body.add(a); return a; };
  const armL = arm(-1), armR = arm(1);
  const leg = (side) => { const l = new THREE.Group(); l.position.set(side * .25, .95, 0);
    const m = mesh(new THREE.CapsuleGeometry(.17, .55, 6, 12), pants); m.position.y = -.45; l.add(m);
    const s = mesh(new THREE.SphereGeometry(.2, 16, 12), '#2b2b33'); s.scale.set(1, .6, 1.4); s.position.set(0, -.88, .08); l.add(s); g.add(l); return l; };
  const legL = leg(-1), legR = leg(1);
  const sh = blob(1.8, 1.4, .4); g.add(sh);
  // p: {wave, scared, run, duck, look, armsUp, hold}
  g.pose = (t, p = {}) => {
    const sc = p.scared || 0, run = p.run || 0, duck = p.duck || 0;
    const idle = Math.sin(t * 2.4) * .03 * (1 - run);
    body.position.y = idle + Math.abs(Math.sin(t * 9)) * .12 * run - duck * 1.25;
    body.rotation.x = duck * .5 + run * .15;
    armL.rotation.z = -.2 - sc * 2.3 - (p.armsUp || 0) * 2.6 - duck * .8; armR.rotation.z = .2 + sc * 2.3 + (p.armsUp || 0) * 2.6 + duck * .8;
    armL.rotation.x = Math.sin(t * 9) * .9 * run - duck * 1.2 - (p.hold || 0) * 1.3; armR.rotation.x = -Math.sin(t * 9) * .9 * run - duck * 1.2 - (p.hold || 0) * 1.3;
    if (p.wave) armR.rotation.z = .2 + 2.6 * p.wave + Math.sin(t * 10) * .3 * p.wave;
    legL.rotation.x = Math.sin(t * 9) * .8 * run - duck * 1.4; legR.rotation.x = -Math.sin(t * 9) * .8 * run - duck * 1.4;
    legL.position.y = legR.position.y = .95 - duck * .45;
    eyes.forEach(e => e.scale.setScalar(1 + sc * .45));
    brows.forEach((b, i) => { b.position.y = .22 + sc * .08; b.rotation.z = Math.PI / 2 + (i ? -1 : 1) * sc * .35; });
    smile.visible = sc < .5; oMouth.visible = sc >= .5;
    headG.rotation.y = (p.look || 0); headG.rotation.x = sc * -.1;
  };
  g.pose(0);
  return g;
}

// ---------------------------------------------------------------- Feuer & Rauch
export function makeFire() {
  const grp = new THREE.Group();
  const pts = []; for (let i = 0; i <= 24; i++) { const v = i / 24; const rr = Math.sin(Math.PI * Math.pow(v, .75)) * Math.pow(1 - v, .5) * .9; pts.push(new THREE.Vector2(Math.max(rr, .0001) * .32, v)); }
  const geo = new THREE.LatheGeometry(pts, 24);
  const mats = ['#ff4d1a', '#ff9a1f', '#ffe066'].map((c, i) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: [.85, .9, .95][i] }));
  const fl = [];
  for (let i = 0; i < 14; i++) { const l = i < 5 ? 0 : i < 10 ? 1 : 2; const f = new THREE.Mesh(geo, mats[l]);
    f.userData = { a: Math.random() * 6.28, x: (Math.random() - .5) * (.9 - l * .3), z: (Math.random() - .5) * (.6 - l * .2), h: (1.3 - l * .35) * (.7 + Math.random() * .5), l }; grp.add(f); fl.push(f); }
  const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d');
  const gr = x.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,170,60,0.9)'); gr.addColorStop(1, 'rgba(255,120,20,0)'); x.fillStyle = gr; x.fillRect(0, 0, 128, 128);
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  glow.position.set(0, .9, .1); grp.add(glow);
  const sparks = []; const spM = new THREE.MeshBasicMaterial({ color: '#ffd27a' });
  for (let i = 0; i < 24; i++) { const s = new THREE.Mesh(new THREE.SphereGeometry(.025, 6, 4), spM); s.userData = { o: Math.random(), x: (Math.random() - .5) * .8, z: (Math.random() - .5) * .5, v: 1.5 + Math.random() * 2, w: Math.random() * 6 }; grp.add(s); sparks.push(s); }
  const light = new THREE.PointLight('#ff7a1a', 0, 9, 1.6); light.position.set(0, 1, .4); grp.add(light);
  grp.update = (t, k) => {
    fl.forEach(f => { const u = f.userData, n = Math.sin(t * 14 + u.a) * .18 + Math.sin(t * 23 + u.a * 2) * .1;
      f.visible = k > .01; const hh = k * u.h * (1.5 + n * 1.2), ww = k * (1.25 - u.l * .25) * (1 + n * .3);
      f.scale.set(ww, hh, ww); f.position.set(u.x * Math.min(1, k + .3) + Math.sin(t * 9 + u.a) * .05, -.05, u.z + u.l * .06); f.rotation.z = Math.sin(t * 7 + u.a) * .12; });
    glow.visible = k > .01; glow.scale.setScalar(k * (3.2 + .3 * Math.sin(t * 17)));
    sparks.forEach(s => { const u = s.userData, life = (t * .9 + u.o) % 1; s.visible = k > .3; s.position.set(u.x + Math.sin(t * 3 + u.w) * .2 * life, life * u.v * 1.6 * k, u.z); s.scale.setScalar(1 - life); });
    light.intensity = k * (30 + 8 * Math.sin(t * 20));
  };
  grp.update(0, 0);
  return grp;
}

export function makeSmoke(n = 30) {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  for (let i = 0; i < 9; i++) { const x = 40 + Math.random() * 48, y = 40 + Math.random() * 48, r = 22 + Math.random() * 26;
    const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); }
  const tex = new THREE.CanvasTexture(c);
  const grp = new THREE.Group(); const puffs = [];
  for (let i = 0; i < n; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: '#5d5860', transparent: true, depthWrite: false }));
    s.userData = { a: Math.random() * 6.28, s: .8 + Math.random() * .9, o: Math.random(), x: (Math.random() - .5) * 1.0, r: (Math.random() - .5) * 2 }; grp.add(s); puffs.push(s); }
  grp.update = (t, k) => { puffs.forEach(p => { const u = p.userData, life = (t * .3 + u.o) % 1;
    p.visible = k > .01; p.position.set(u.x + Math.sin(t * .8 + u.a) * .6 * life, life * 3.6, Math.cos(t * .6 + u.a) * .4 * life);
    p.scale.setScalar((.6 + life * 2.6) * u.s * Math.min(1, k * 1.2)); p.material.rotation = u.r * life; p.material.opacity = .8 * k * Math.sin(Math.PI * Math.min(1, life * 1.3)); }); };
  grp.update(0, 0); return grp;
}

// ---------------------------------------------------------------- Zeitleiste
// tl: [{start, end, shot, ev:{name: t0-offset}}]. Liefert Beat und absolute Ereigniszeiten.
export function timeline() {
  const T = { beats: [], ev: {} };
  T.set = tl => { T.beats = tl; T.ev = {};
    tl.forEach(b => { for (const [k, v] of Object.entries(b.ev || {})) {
      // Wert: Start-Versatz im Beat (Zahl oder "end") oder [Start, Ende]; Standard-Ende = Beat-Ende.
      const [on, off] = Array.isArray(v) ? v : [v, null];
      const a = b.start + (on === 'end' ? b.end - b.start : on), e = off === null ? b.end : b.start + off;
      const L = (T.ev[k] = T.ev[k] || []), last = L[L.length - 1];
      if (last && a <= last[1] + .5) last[1] = Math.max(last[1], e); else L.push([a, e]); } }); };
  T.beat = t => { let b = T.beats[0] || {}; for (const x of T.beats) if (t >= x.start) b = x; return b; };
  // Fortschritt 0..1 eines Ereignisses (Einblenden über dur Sekunden; Ausblenden ab off)
  T.k = (name, t, dur = .4) => { let v = 0; for (const [on, off] of T.ev[name] || []) {
      const a = ease((t - on) / dur) * (1 - ease((t - off) / dur)); v = Math.max(v, a); } return v; };
  T.on = (name, t) => (T.ev[name] || []).some(([a, e]) => t >= a && t < e);
  T.since = (name, t) => { let s = -1; for (const [on] of T.ev[name] || []) if (t >= on) s = t - on; return s; };
  return T;
}

// Kamera: harter Schnitt je Beat + langsame Fahrt (from -> to) innerhalb des Beats
export function shootCam(cam, shots, b, t, shake = 0) {
  const s = shots[b.shot] || shots.wide;
  const k = smooth((t - b.start) / Math.max(.5, b.end - b.start + .3));
  const p = lerp3(s.from, s.to || s.from, k), l = s.look;
  cam.fov = s.fov || 42; cam.updateProjectionMatrix();
  const j = shake ? [Math.sin(t * 47) * shake, Math.cos(t * 41) * shake * .7, 0] : [0, 0, 0];
  cam.position.set(p[0] + j[0], p[1] + j[1], p[2]); cam.lookAt(l[0] + j[0] * .5, l[1] + j[1] * .5, l[2]);
}
