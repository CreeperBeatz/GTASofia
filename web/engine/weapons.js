// Guns for the walker: a pistol and a rifle (Quaternius "50 Lowpoly Guns", CC0), muzzle flash, tracer, sparks, dust,
// bullet holes that fade, ammunition and reloading. Bullets hit only the city (buildings, ground, walls), never people.
// Sounds are made in the browser (Web Audio): no sound files. three.js: (x, z, -y).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const ASSETS = new URL('../assets/walker/', import.meta.url).href, clamp = (v, a, b) => v < a ? a : v > b ? b : v, rnd = (a = 1) => (Math.random() - .5) * 2 * a;
// len: real length (m); grip: where the hand holds it, as parts of the length from the back and of the height from the top
export const GUNS = {
  pistol: { file: 'pistol.glb', len: .2, grip: [.2, .42], mag: 12, spare: 96, rate: .16, auto: false, reload: 1.35, spread: [.02, .0035], kick: .028, bloom: .006, vol: .55, fp: [.2, -.19, -.5] },
  rifle: { file: 'rifle.glb', len: .86, grip: [.33, .5], mag: 30, spare: 240, rate: .1, auto: true, reload: 2.1, spread: [.028, .003], kick: .016, bloom: .0035, vol: .5, fp: [.19, -.22, -.55] },
};
export const ORDER = ['pistol', 'rifle'];
const HOLES = 64, SPARKS = 240, DUST = 160;

function canvasTex(draw, n = 64) { const c = document.createElement('canvas'); c.width = c.height = n; draw(c.getContext('2d'), n); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
const soft = (rgb) => canvasTex((g, n) => { const r = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); r.addColorStop(0, `rgba(${rgb},1)`); r.addColorStop(.4, `rgba(${rgb},.6)`); r.addColorStop(1, `rgba(${rgb},0)`); g.fillStyle = r; g.fillRect(0, 0, n, n); });

/** Turns a loaded gun so that it points along -z with +y up and its grip at the origin; adds a 'muzzle' point. */
function rig(scene, spec) {
  scene.updateMatrixWorld(true); const P = [], v = new THREE.Vector3();
  scene.traverse(o => { if (!o.isMesh) return; const p = o.geometry.attributes.position; for (let i = 0; i < p.count; i++) P.push(v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld).toArray()); o.castShadow = true; o.material = o.material.clone(); o.material.color.multiplyScalar(2.6); o.material.metalness = .35; o.material.roughness = .5; });
  const lo = [0, 1, 2].map(k => Math.min(...P.map(p => p[k]))), hi = [0, 1, 2].map(k => Math.max(...P.map(p => p[k]))), size = hi.map((h, k) => h - lo[k]), ax = [0, 1, 2].sort((a, b) => size[b] - size[a]), A = ax[0], U = ax[1];
  // up: the top of a gun is long (slide, barrel), the bottom short (grip, magazine)
  const ext = (sel) => { const q = P.filter(sel).map(p => p[A]); return q.length ? Math.max(...q) - Math.min(...q) : 0; }, hU = size[U];
  const upSign = ext(p => p[U] > hi[U] - hU * .15) >= ext(p => p[U] < lo[U] + hU * .15) ? 1 : -1;
  // front: the muzzle end is thin, the back (stock, grip) is tall
  const L = size[A], tall = (sel) => { const q = P.filter(sel).map(p => p[U]); return q.length ? Math.max(...q) - Math.min(...q) : 0; };
  const fSign = tall(p => p[A] > hi[A] - L * .08) <= tall(p => p[A] < lo[A] + L * .08) ? 1 : -1;
  const F = new THREE.Vector3().setComponent(A, fSign), Up = new THREE.Vector3().setComponent(U, upSign), X = new THREE.Vector3().crossVectors(Up, F.clone().negate());
  const M = new THREE.Matrix4().makeBasis(X, Up, F.clone().negate()).transpose(), s = spec.len / L;      // model -> gun frame
  const back = fSign > 0 ? lo[A] : hi[A], top = upSign > 0 ? hi[U] : lo[U], grip = new THREE.Vector3().setComponent(A, back + fSign * L * spec.grip[0]).setComponent(U, top - upSign * hU * spec.grip[1]);
  const mid = (lo[3 - A - U] + hi[3 - A - U]) / 2; grip.setComponent(3 - A - U, mid);
  const front = fSign > 0 ? hi[A] : lo[A], tip = P.filter(p => Math.abs(p[A] - front) < L * .03), muzzle = new THREE.Vector3(...[0, 1, 2].map(k => tip.reduce((a, p) => a + p[k], 0) / Math.max(1, tip.length)));
  const inner = new THREE.Group(); inner.add(scene); inner.quaternion.setFromRotationMatrix(M); inner.scale.setScalar(s); inner.position.copy(grip).applyMatrix4(M).multiplyScalar(-s);
  const gun = new THREE.Group(); gun.add(inner); const m = new THREE.Object3D(); m.position.copy(muzzle).sub(grip).applyMatrix4(M).multiplyScalar(s); m.position.z -= .01; gun.add(m); gun.userData.muzzle = m; return gun;
}

class Sound {
  get ctx() { if (!this.c) { const C = window.AudioContext || window.webkitAudioContext; if (!C) return null; const c = this.c = new C(), out = this.out = c.createGain(), d = c.createDelay(), fb = c.createGain(), lp = c.createBiquadFilter(), wet = c.createGain(); out.gain.value = .6; d.delayTime.value = .13; fb.gain.value = .3; lp.type = 'lowpass'; lp.frequency.value = 1600; wet.gain.value = .3; out.connect(c.destination); out.connect(d); d.connect(lp); lp.connect(fb); fb.connect(d); lp.connect(wet); wet.connect(c.destination); const b = this.noise = c.createBuffer(1, c.sampleRate, c.sampleRate), a = b.getChannelData(0); for (let i = 0; i < a.length; i++) a[i] = Math.random() * 2 - 1; } if (this.c.state === 'suspended') this.c.resume(); return this.c; }
  burst(t, { vol, f0, f1, len, type = 'lowpass', q = .7 }) { const c = this.c, n = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); n.buffer = this.noise; f.type = type; f.Q.value = q; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + len); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + .002); g.gain.exponentialRampToValueAtTime(.0008, t + len); n.connect(f); f.connect(g); g.connect(this.out); n.start(t, Math.random() * .6); n.stop(t + len + .05); }
  shot(kind, vol) { const c = this.ctx; if (!c) return; const t = c.currentTime, r = kind === 'rifle'; this.burst(t, { vol, f0: r ? 6000 : 4600, f1: 300, len: r ? .2 : .28 }); this.burst(t, { vol: vol * .5, f0: 2500, f1: 1800, len: .03, type: 'bandpass', q: 1.2 });
    const o = c.createOscillator(), g = c.createGain(); o.frequency.setValueAtTime(r ? 160 : 130, t); o.frequency.exponentialRampToValueAtTime(40, t + .13); g.gain.setValueAtTime(vol * .9, t); g.gain.exponentialRampToValueAtTime(.0008, t + .17); o.connect(g); g.connect(this.out); o.start(t); o.stop(t + .2); }
  click(at = 0, vol = .25, f = 3200) { const c = this.ctx; if (!c) return; this.burst(c.currentTime + at, { vol, f0: f, f1: f * .7, len: .035, type: 'bandpass', q: 3 }); }
  reload(dur) { this.click(.05, .22, 2200); this.click(dur * .55, .3, 1700); this.click(dur * .85, .3, 3000); }
  impact(dist, hard) { const c = this.ctx; if (!c || dist > 160) return; const v = .22 * clamp(8 / (dist + 4), .05, 1); this.burst(c.currentTime + dist / 340, { vol: v, f0: hard ? 3800 : 1400, f1: hard ? 900 : 300, len: hard ? .06 : .09, type: 'bandpass', q: 1.4 }); }
}

export class Weapons {
  constructor({ scene, world, city, ks }) {
    Object.assign(this, { scene, world, city, ks }); this.cur = null; this.last = 'pistol'; this.guns = {}; this.ammo = {}; this.fill(); this.next = 0; this.shot = 9; this.reloading = null; this.bloom = 0; this.trig = false; this.kickT = 0; this.sound = new Sound(); this.ray = new THREE.Raycaster();
    this.holder = new THREE.Group(); this.holder.name = 'guns'; this.kick = new THREE.Group(); this.holder.add(this.kick); this.view = new THREE.Group(); this.view.visible = false; scene.add(this.view);
    this.fx(); this.loaded = null;
  }
  fill() { for (const k of ORDER) this.ammo[k] = { mag: GUNS[k].mag, spare: GUNS[k].spare }; }
  load() {
    return this.loaded ||= (async () => { const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); await Promise.all(ORDER.map(async k => { const g = await L.loadAsync(ASSETS + GUNS[k].file), r = rig(g.scene, GUNS[k]); r.visible = false; r.name = k; this.guns[k] = r; this.kick.add(r); })); this.show(); return this; })();
  }
  /** Puts the guns into the walker's right hand (again after a new look). */
  attach(walker) { this.walker = walker; const m = walker?.mount; if (!m || this.inView) return; m.bone.add(this.holder); this.holder.position.copy(m.pos); this.holder.quaternion.copy(m.quat); this.holder.scale.setScalar(m.scale); }
  get armed() { return !!this.cur; }
  select(k) { if (!GUNS[k]) return; if (this.cur === k) return; this.cur = k; this.last = k; this.reloading = null; this.next = Math.max(this.next, .25); this.trig = false; this.sound.click(0, .12, 1500); this.show(); }
  holster() { if (!this.cur) return; this.cur = null; this.reloading = null; this.trig = false; this.show(); }
  toggle() { this.cur ? this.holster() : this.select(this.last); }
  show() { for (const k of ORDER) if (this.guns[k]) this.guns[k].visible = this.cur === k; }
  reload() { const k = this.cur; if (!k || this.reloading) return; const a = this.ammo[k], g = GUNS[k]; if (a.mag >= g.mag || a.spare <= 0) return; this.reloading = { t: 0, dur: g.reload }; this.trig = false; this.sound.reload(g.reload); }
  get reload01() { return this.reloading ? this.reloading.t / this.reloading.dur : -1; }
  trigger(down) { this.trig = down; if (down) this.pull = true; }
  // ---------------------------------------------------------------- every frame (ctx from the walk mode: camera, aim, ...)
  update(dt, c) {
    this.shot += dt; this.next = Math.max(0, this.next - dt); this.bloom = Math.max(0, this.bloom - dt * .06); this.kickT = Math.max(0, this.kickT - dt * 9); this.kick.position.z = this.kickT * .05; this.kick.rotation.x = this.kickT * .12;
    if (this.reloading) { const r = this.reloading; r.t += dt; if (r.t >= r.dur) { const a = this.ammo[this.cur], g = GUNS[this.cur], n = Math.min(g.mag - a.mag, a.spare); a.mag += n; a.spare -= n; this.reloading = null; } }
    if (this.cur && c && c.can && (this.pull || (this.trig && GUNS[this.cur].auto)) && this.next <= 0) this.fire(c); this.pull = false;
    // first person: the gun in front of the camera
    if (c) { const fp = !!(c.fp && this.cur); if (fp !== !!this.inView) { this.inView = fp; if (fp) { this.view.add(this.holder); this.holder.position.set(0, 0, 0); this.holder.quaternion.identity(); this.holder.scale.setScalar(1); } else this.attach(this.walker); this.view.visible = fp; }
      if (fp) { const g = GUNS[this.cur].fp; this.view.position.copy(c.cam.position); this.view.quaternion.copy(c.cam.quaternion); this.holder.position.set(...g); } }
    this.effects(dt);
  }
  fire(c) {
    const k = this.cur, g = GUNS[k], a = this.ammo[k]; if (this.reloading) return;
    if (a.mag <= 0) { this.next = .3; this.sound.click(0, .3, 2600); if (a.spare > 0) this.reload(); return; }
    a.mag--; this.next = g.rate; this.shot = 0; this.kickT = 1; const sp = (c.aim > .5 ? g.spread[1] : g.spread[0]) + this.bloom; this.bloom = Math.min(.035, this.bloom + g.bloom);
    const d = c.dir.clone(), r = new THREE.Vector3().crossVectors(d, new THREE.Vector3(0, 1, 0)).normalize(), u = new THREE.Vector3().crossVectors(r, d), ang = Math.random() * Math.PI * 2, m = sp * Math.sqrt(Math.random()); d.addScaledVector(r, Math.cos(ang) * m).addScaledVector(u, Math.sin(ang) * m).normalize();
    const hit = this.cast(c.from, d, c.near, 400), end = hit ? hit.point : c.from.clone().addScaledVector(d, 400);
    const mz = this.muzzle(new THREE.Vector3()); this.tracer(mz, end); this.flash(mz, d); this.sound.shot(k, g.vol);
    if (hit) { this.hole(hit.point, hit.normal, d); this.burst(hit.point, hit.normal, hit.soft); this.sound.impact(hit.point.distanceTo(c.from), !hit.soft); }
    c.recoil?.(g.kick * (.7 + Math.random() * .5), rnd(g.kick * .35)); if (a.mag === 0 && a.spare > 0) setTimeout(() => this.cur === k && this.reload(), 250);
    this.onShot?.(k);
  }
  muzzle(out) { const g = this.guns[this.cur]; if (!g) return out; g.updateWorldMatrix(true, false); return g.userData.muzzle.getWorldPosition(out); }
  /** City meshes along the ray up to far: only the boxes the ray really meets within that distance, nearest first (world.pick would test every tile along the endless ray). */
  pick(R, far) {
    const W = this.world; if (!W.live) return W.pick?.(R) || null; const b = this.box ||= new THREE.Box3(), v = this.bv ||= new THREE.Vector3(), L = [];
    for (const n of W.live) if (n.eff > 0 && n.cur && n.type !== 'R' && n.type !== 'Q' && n.type !== 'F') for (const m of n.cur.meshes) { if (!m.visible || !m.geometry?.boundingBox) continue; const p = R.ray.intersectBox(b.copy(m.geometry.boundingBox).applyMatrix4(m.matrix), v); if (!p) continue; const t = p.distanceTo(R.ray.origin); if (t <= far) L.push([t, m]); }
    L.sort((a, c) => a[0] - c[0]); let best = null; for (const [t, m] of L) { if (best && t > best.distance) break; const h = R.intersectObject(m, false)[0]; if (h && (!best || h.distance < best.distance)) best = h; } return best;
  }
  /** The first solid thing along the ray: a coarse march through buildings and ground first (cheap, and right where tiles have no detail yet), then the city meshes up to just behind that. */
  cast(o, d, near, far) {
    const R = this.ray; R.set(o, d); R.near = near; let best = null;
    const G = this.ks.ground, C = this.city, p = new THREE.Vector3(), solid = (q) => { const x = q.x, y = -q.z, z = q.y; if (G?.ready?.(x, y)) return G.solid(x, y, z); const b = C.at(x, y); return z < C.z(x, y) || !!(b && z < (b.z ?? C.z(x, y)) + (b.h || 0)); };
    const lim = Math.min(far, 220); let prev = near;
    for (let t = near; t < lim; t += .4 + t * .02) {
      if (!solid(p.copy(o).addScaledVector(d, t))) { prev = t; if (d.y > 0 && p.y - o.y > 160) break; continue; }      // high above every roof: nothing more to meet
      let a = prev, b = t; for (let i = 0; i < 6; i++) { const m = (a + b) / 2; if (solid(p.copy(o).addScaledVector(d, m))) b = m; else a = m; }
      p.copy(o).addScaledVector(d, a); const x = p.x, y = -p.z, gz = G?.ready?.(x, y) ? G.z(x, y, p.y + .5) : C.z(x, y), ground = p.y < gz + .25;
      let n; if (ground) { const e = .6, zx = (G?.ready?.(x + e, y) ? G.z(x + e, y, p.y + .5) : C.z(x + e, y)) - gz, zy = (G?.ready?.(x, y + e) ? G.z(x, y + e, p.y + .5) : C.z(x, y + e)) - gz; n = new THREE.Vector3(-zx, e, zy).normalize(); } else n = new THREE.Vector3(-d.x, 0, -d.z).normalize();
      best = { point: p.clone(), normal: n, t: a, soft: ground }; break;
    }
    R.far = Math.min(far, best ? best.t + 3 : lim);
    try { const h = this.pick(R, R.far); if (h && (!best || h.distance < best.t + 1.5)) { const n = (h.face?.normal || new THREE.Vector3(0, 1, 0)).clone().transformDirection(h.object.matrixWorld); if (n.dot(d) > 0) n.negate(); best = { point: h.point.clone(), normal: n, t: h.distance, soft: false }; } } catch (e) { console.warn('pick', e); }
    return best;
  }
  // ---------------------------------------------------------------- effects
  fx() {
    const S = this.scene;
    // tracers
    this.tracers = []; const tg = new THREE.BoxGeometry(1, 1, 1).translate(0, 0, .5); for (let i = 0; i < 6; i++) { const m = new THREE.Mesh(tg, new THREE.MeshBasicMaterial({ color: '#ffd9a0', transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); m.visible = false; m.frustumCulled = false; m.life = 0; S.add(m); this.tracers.push(m); }
    // muzzle flash: two crossed cards with a star
    const star = canvasTex((g, n) => { g.translate(n / 2, n / 2); for (let k = 0; k < 7; k++) { g.rotate(Math.PI * 2 / 7); const r = g.createLinearGradient(0, 0, n / 2, 0); r.addColorStop(0, 'rgba(255,240,200,1)'); r.addColorStop(1, 'rgba(255,150,40,0)'); g.fillStyle = r; g.beginPath(); g.moveTo(0, -n * .05); g.lineTo(n / 2 * (.6 + Math.random() * .4), 0); g.lineTo(0, n * .05); g.fill(); } const c = g.createRadialGradient(0, 0, 0, 0, 0, n * .22); c.addColorStop(0, 'rgba(255,255,230,1)'); c.addColorStop(1, 'rgba(255,190,90,0)'); g.fillStyle = c; g.fillRect(-n / 2, -n / 2, n, n); }, 128);
    const fm = new THREE.MeshBasicMaterial({ map: star, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, toneMapped: false }), pg = new THREE.PlaneGeometry(1, 1);
    this.flashM = new THREE.Group(); for (const r of [[0, Math.PI / 2, 0], [Math.PI / 2, 0, Math.PI / 2]]) { const m = new THREE.Mesh(pg, fm); m.rotation.set(...r); m.position.z = .45; this.flashM.add(m); } const face = new THREE.Mesh(pg, fm); face.scale.setScalar(.7); this.flashM.add(face); this.flashM.face = face; this.flashM.visible = false; this.flashM.life = 0; S.add(this.flashM);
    // sparks (glowing) and dust (soft grey), each one points cloud
    const cloud = (n, rgb, add, size) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 4), 4).setUsage(THREE.DynamicDrawUsage)); g.setDrawRange(0, 0);
      const m = new THREE.PointsMaterial({ size, map: soft(rgb), vertexColors: true, transparent: true, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, toneMapped: !add }); const p = new THREE.Points(g, m); p.frustumCulled = false; S.add(p); return { p, n, v: new Float32Array(n * 3), life: new Float32Array(n), max: new Float32Array(n), base: new Float32Array(n * 3), i: 0 }; };
    this.sparks = cloud(SPARKS, '255,255,255', true, .07); this.dust = cloud(DUST, '255,255,255', false, .42);
    // bullet holes: one instanced card, fading by shrinking
    const hole = canvasTex((g, n) => { const r = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); r.addColorStop(0, 'rgba(8,8,8,1)'); r.addColorStop(.22, 'rgba(20,18,16,.95)'); r.addColorStop(.38, 'rgba(60,55,50,.55)'); r.addColorStop(1, 'rgba(90,85,80,0)'); g.fillStyle = r; g.fillRect(0, 0, n, n); });
    this.holes = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: hole, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }), HOLES); this.holes.count = 0; this.holes.frustumCulled = false; this.holes.instanceMatrix.setUsage(THREE.DynamicDrawUsage); S.add(this.holes); this.holeData = [];
  }
  tracer(a, b) { const m = this.tracers.find(t => !t.visible) || this.tracers[0], L = a.distanceTo(b); if (L < .5) return; m.position.copy(a); m.lookAt(b); m.scale.set(.018, .018, L); m.life = .07; m.visible = true; m.material.opacity = .9; }
  flash(p, d) { const f = this.flashM, s = this.cur === 'rifle' ? .32 : .24; f.position.copy(p); f.lookAt(p.clone().add(d)); f.rotateZ(Math.random() * Math.PI); f.scale.setScalar(s * (.8 + Math.random() * .4)); f.visible = true; f.life = .05; }
  hole(p, n, d) {
    const H = this.holeData, M = new THREE.Matrix4(), q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), n), s = (this.cur === 'rifle' ? .085 : .075) * (.85 + Math.random() * .3);
    q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.random() * 6.3));
    const e = { p: p.clone().addScaledVector(n, .012), q, s, t: 0 }; if (H.length >= HOLES) H.shift(); H.push(e); this.holesDirty = true;
  }
  burst(p, n, soft) {
    const put = (C, k, pos, vel, life, rgba) => { const i = C.i; C.i = (C.i + 1) % C.n; C.base.set(pos, i * 3); C.v.set(vel, i * 3); C.life[i] = C.max[i] = life; C.col ||= C.p.geometry.attributes.color.array; C.p.geometry.attributes.color.array.set(rgba, i * 4); C.pos ||= C.p.geometry.attributes.position.array; C.pos.set(pos, i * 3); C.used = Math.max(C.used || 0, i + 1); };
    const P = p.clone().addScaledVector(n, .03).toArray();
    if (!soft) for (let k = 0; k < 10; k++) { const v = n.clone().multiplyScalar(2 + Math.random() * 3).add(new THREE.Vector3(rnd(2.4), rnd(2.4) + 1, rnd(2.4))); put(this.sparks, k, P, v.toArray(), .18 + Math.random() * .25, [1, .75 + Math.random() * .2, .4, 1]); }
    const dc = soft ? [.45, .38, .28] : [.62, .6, .56]; for (let k = 0; k < (soft ? 7 : 5); k++) { const v = n.clone().multiplyScalar(.5 + Math.random() * 1.2).add(new THREE.Vector3(rnd(.5), rnd(.3) + .25, rnd(.5))); put(this.dust, k, P, v.toArray(), .6 + Math.random() * .6, [...dc, .55]); }
  }
  effects(dt) {
    for (const m of this.tracers) if (m.visible) { m.life -= dt; m.material.opacity = Math.max(0, m.life / .07) * .9; if (m.life <= 0) m.visible = false; }
    const f = this.flashM; if (f.visible) { f.life -= dt; if (f.life <= 0) f.visible = false; }
    for (const [C, g, drag] of [[this.sparks, -9.8, .4], [this.dust, .35, 2.2]]) {
      if (!C.used) continue; const pos = C.p.geometry.attributes.position, col = C.p.geometry.attributes.color, A = pos.array, B = col.array; let any = 0;
      for (let i = 0; i < C.used; i++) { if (C.life[i] <= 0) continue; any = 1; C.life[i] -= dt; const k = i * 3, r = Math.max(0, C.life[i] / C.max[i]); C.v[k + 1] += g * dt; const fr = Math.exp(-drag * dt); C.v[k] *= fr; C.v[k + 1] *= fr; C.v[k + 2] *= fr; A[k] += C.v[k] * dt; A[k + 1] += C.v[k + 1] * dt; A[k + 2] += C.v[k + 2] * dt; if (C === this.sparks) { B[i * 4 + 3] = r; B[i * 4] = r; B[i * 4 + 1] = r * .8; B[i * 4 + 2] = r * .45; } else B[i * 4 + 3] = .5 * r * Math.min(1, (1 - r) * 8); }
      C.p.geometry.setDrawRange(0, any ? C.used : 0); if (!any) C.used = 0; pos.needsUpdate = col.needsUpdate = true;
    }
    const H = this.holeData; if (H.length) { const M = new THREE.Matrix4(), S = new THREE.Vector3(); let n = 0; for (const e of H) { e.t += dt; const k = e.t < 22 ? 1 : Math.max(0, 1 - (e.t - 22) / 4); if (k <= 0) continue; M.compose(e.p, e.q, S.setScalar(e.s * k)); this.holes.setMatrixAt(n++, M); } while (H.length && H[0].t > 26) H.shift(); this.holes.count = n; this.holes.instanceMatrix.needsUpdate = true; }
    else if (this.holes.count) this.holes.count = 0;
  }
  clear() { this.holeData.length = 0; this.holes.count = 0; for (const C of [this.sparks, this.dust]) { C.life.fill(0); C.used = 0; C.p.geometry.setDrawRange(0, 0); } }
}
