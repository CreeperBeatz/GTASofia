// The cars of the other visitors, and the list of everyone on the map. One WebSocket (/live) carries positions only: no names, nothing stored. Loaded after the map is visible; without a connection everything else works as before.
import * as THREE from 'three';
import { t, onLang, bg, nice } from './text.js';
import { readBin, binUrl, lookPatch, byId } from '../engine/vehicles.js';
const $ = i => document.getElementById(i), clamp = (v, a, b) => v < a ? a : v > b ? b : v, TAU = 2 * Math.PI, wrap = a => a - TAU * Math.round(a / TAU), DEL = Math.PI / 32767;
export const COLOURS = ['#c8202a', '#1f5fc4', '#e9b217', '#1d8a4e', '#f2f2ee', '#e8681c', '#7a3fa8', '#19a3b5', '#d94f8a', '#8fb81f', '#a9b0b6', '#6b4226'];
const VERSION = 1, TYPED = 2, LATE = 200, AHEAD = 400, MOST = 40, AX = [[1.36, -.8025], [1.36, .8025], [-1.507, -.8025], [-1.507, .8025]], R = .33, LOD = [20, 75];      // shown 200 ms in the past; at most 400 ms guessed
const S = {                                                                // own texts: English, Bulgarian
  players: ['Players', 'Играчи'], alone: ['Just you on the map', 'Само ти си на картата'], you: ['You', 'Ти'], playersL: ['Everyone on the map (L)', 'Всички на картата (L)'], onmap: ['On the map now', 'На картата сега'], nobody: ['Nobody else is on the map right now.', 'В момента няма никой друг на картата.'], close: ['Close', 'Затвори'],
  w1: ['flying', 'лети'], w2: ['walking', 'пеша'], w3: ['driving', 'кара'], flying: ['{n} flying', 'летят: {n}'], flying1: ['1 flying', 'лети: 1'], walking: ['{n} walking', 'пеша: {n}'], walking1: ['1 walking', 'пеша: 1'],
  car: ['car', 'кола'], guest: ['guest', 'гост'], seek: ['finding the place…', 'търси се мястото…'], m: ['{n} m', '{n} м'], km: ['{n} km', '{n} км'], flyto: ['Fly there', 'Полет дотам'] };
const NAMES = [['Red', 'червен', 'червена'], ['Blue', 'син', 'синя'], ['Yellow', 'жълт', 'жълта'], ['Green', 'зелен', 'зелена'], ['White', 'бял', 'бяла'], ['Orange', 'оранжев', 'оранжева'], ['Purple', 'лилав', 'лилава'], ['Teal', 'тюркоазен', 'тюркоазена'], ['Pink', 'розов', 'розова'], ['Lime', 'светлозелен', 'светлозелена'], ['Grey', 'сив', 'сива'], ['Brown', 'кафяв', 'кафява']];
const tx = (k, v) => { let q = S[k][bg() ? 1 : 0]; if (v) for (const [a, b] of Object.entries(v)) q = q.replace(`{${a}}`, b); return q; }, up = q => q[0].toUpperCase() + q.slice(1);
const CSS = `#plist{position:fixed;z-index:4;width:min(340px,calc(100vw - 16px));display:flex;flex-direction:column;font-size:13px;overflow:hidden}#plist[hidden]{display:none}
#plist header{display:flex;align-items:center;gap:8px;padding:4px 4px 4px 12px;border-bottom:1px solid var(--line)}#plist h2{font-size:13px;font-weight:600;margin:0;flex:1;font-variant-numeric:tabular-nums}#plist header button{width:30px;min-height:30px}
#plist ol{list-style:none;margin:0;padding:4px;overflow-y:auto;overscroll-behavior:contain}#plist li.none{padding:10px 8px;color:var(--ink2)}
#plist li button{display:grid;grid-template-columns:12px minmax(0,1fr) auto;column-gap:9px;width:100%;text-align:left;padding:5px 8px;background:none;min-height:0;align-items:center}#plist li button:hover,#plist li button:focus-visible{background:rgba(255,255,255,.11)}
#plist .sw{width:12px;height:12px;grid-row:span 2;box-shadow:0 0 0 1px rgba(0,0,0,.6),inset 0 0 0 1px rgba(255,255,255,.55);border-radius:3px}#plist .sw.g{border-radius:50%}
#plist .nm{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#plist .nm b{font-weight:600}#plist .nm i{font-style:normal;color:var(--ink2)}#plist .dd{font-variant-numeric:tabular-nums;color:var(--ink2);text-align:right}
#plist .wh{grid-column:2/4;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12px}`;
const URL_ = location.protocol === 'https:' ? `wss://${location.host}/live` : 'wss://maps.karaoke.rodeo/live';

/** Movement of one other car: short history, curve through the points, short guess when news is late, soft correction after it. */
export class Track {
  constructor() { this.b = []; this.off = null; this.err = [0, 0, 0, 0]; this.spin = 0; this.at = 0; this.born = 0; this.o = { x: 0, y: 0, z: 0, yaw: 0, pitch: 0, roll: 0, speed: 0, steer: 0, flags: 0 }; }
  add(s, now) {
    const raw = s.t, guess = this.off === null ? now : now - this.off; s.t = this.off === null ? now : raw + 65536 * Math.round((guess - raw) / 65536);
    if (this.off === null) { this.off = now - raw; s.t = raw; } else { const o = now - s.t; this.off = o < this.off ? o : this.off + Math.min(o - this.off, 250) * .01; if (o - this.off > 2000) this.off = o; }      // the fastest message tells the true time difference
    const b = this.b, l = b[b.length - 1]; if (l && s.t <= l.t) return; const before = l && this.pose(this.seen ?? s.t - LATE);
    if (l) { const d = Math.hypot(s.x - l.x, s.y - l.y, s.z - l.z), g = (s.t - l.t) / 1000; if (d > 6 + 1.6 * Math.max(Math.abs(l.speed), Math.abs(s.speed)) * Math.min(g, 3)) { b.length = 0; this.err.fill(0); this.jumps = (this.jumps || 0) + 1; } else if (g > .35) b.push({ ...l, t: s.t - 100 }); }      // put back on the road: jump; after a rest: start from the place of the rest
    b.push(s); if (b.length > 12) b.shift(); if (before && b.length > 1) { const p = this.pose(this.seen ?? s.t), e = this.err; e[0] += before.x - p.x; e[1] += before.y - p.y; e[2] += before.z - p.z; e[3] = wrap(e[3] + before.yaw - p.yaw); if (Math.hypot(e[0], e[1], e[2]) > 8) e.fill(0); }
  }
  pose(T) {
    const b = this.b, n = b.length; let i = n - 1; while (i > 0 && b[i].t > T) i--; const p = b[i], q = b[i + 1];
    if (!q || T <= p.t) { const h = q ? 0 : clamp(T - p.t, 0, AHEAD) / 1000, k = h - h * h * .6, a = b[i - 1], g = a && !q && p.t - a.t < 300 && p.t > a.t ? 1000 / (p.t - a.t) : 0; return { ...p, x: p.x + (g ? (p.x - a.x) * g * k : 0), y: p.y + (g ? (p.y - a.y) * g * k : 0), z: p.z + (g ? (p.z - a.z) * g * k : 0), yaw: p.yaw + (g ? wrap(p.yaw - a.yaw) * g * k : 0) }; }
    const u = (T - p.t) / (q.t - p.t), o = b[i - 1] || p, r = b[i + 2] || q, D = q.t - p.t, H = c => { const m = (q[c] - o[c]) / (q.t - o.t) * D, w = (r[c] - p[c]) / (r.t - p.t) * D, v = u * u, s = v * u; return (2 * s - 3 * v + 1) * p[c] + (s - 2 * v + u) * m + (3 * v - 2 * s) * q[c] + (s - v) * w; }, L = c => p[c] + (q[c] - p[c]) * u, A = c => p[c] + wrap(q[c] - p[c]) * u;
    return { x: H('x'), y: H('y'), z: H('z'), yaw: A('yaw'), pitch: A('pitch'), roll: A('roll'), speed: L('speed'), steer: L('steer'), flags: u < .5 ? p.flags : q.flags };
  }
  step(now, dt) { const q = this.off - (this.lag ??= this.off), T = this.seen = now - (this.lag += Math.abs(q) > 600 ? q : clamp(q, -40 * dt, 40 * dt)) - LATE, o = Object.assign(this.o, this.pose(T)), e = this.err, k = Math.exp(-dt / .15); for (let i = 0; i < 4; i++) e[i] *= k; o.x += e[0]; o.y += e[1]; o.z += e[2]; o.yaw += e[3]; if (T > this.b[this.b.length - 1].t + AHEAD) o.speed = 0; this.spin = (this.spin + o.speed * dt / (this.R || R)) % TAU; return o; }
}

/** All cars in a handful of draw calls: per vehicle type (engine/vehicles.js; 0 = ui/cars.bin) three levels of detail, colour, lamps and fading per car. A type is loaded when the first car of it comes near. */
class Fleet {
  constructor(scene) { this.g = new THREE.Group(); this.g.name = 'others'; this.g.visible = false; scene.add(this.g); this.n = 0; this.T = new Map(); this.asked = new Set(); this.time = { value: 0 }; }
  async load(r, cam, scene) {
    this.mat = this.material(); const s = new THREE.PlaneGeometry(1, 1); s.rotateX(-Math.PI / 2); this.shade = this.inst(s, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, vertexShader: 'attribute vec4 iPaint; varying vec3 v; void main() { v = vec3(uv * 2. - 1., iPaint.a); gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec3 v; void main() { vec2 q = max(abs(v.xy) - vec2(.62, .4), 0.) / vec2(.38, .6); float a = 1. - smoothstep(0., 1., length(q)); gl_FragColor = vec4(0., 0., 0., a * .55 * v.z); }' }), MOST);
    await this.type(0, true); const all = this.meshes(); for (const m of all) m.count = 1; this.g.visible = true; await r.compileAsync?.(this.g, cam, scene); for (const m of all) m.count = 0; this.ready = true;
  }
  /** Loads the parts of one type; failures are tried again after 30 s (the car is drawn as type 0 meanwhile). */
  async type(id, must) {
    if (this.T.has(id) || this.asked.has(id)) return; this.asked.add(id);
    try {
      const { head, parts } = await readBin(id ? binUrl(id) : new URL('./cars.bin', import.meta.url)), m = {}, d = id ? byId(id).d : null;
      for (const [k, q] of Object.entries(parts)) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(q.pos, 4)); g.setAttribute('normal', new THREE.BufferAttribute(q.nrm, 4, true)); g.setAttribute('aLook', new THREE.BufferAttribute(q.look, 4, true)); g.setIndex(new THREE.BufferAttribute(q.idx, 1)); g.lod2 = k.endsWith('2'); m[k] = this.inst(g, this.mat, MOST * (k.startsWith('wheel') ? 4 : 1)); }
      this.T.set(id, { m, scale: head.scale, AX: d ? [[d.a, -d.track], [d.a, d.track], [-d.b, -d.track], [-d.b, d.track]] : AX, R: d ? d.R : R, len: d ? d.len / 4.3 : 1, wid: d ? d.width / 1.8 : 1 });
    } catch (e) { if (must) throw e; console.debug('live type', id, e); setTimeout(() => this.asked.delete(id), 30000); }
  }
  meshes() { const o = this.shade ? [this.shade] : []; for (const t of this.T.values()) o.push(...Object.values(t.m)); return o; }
  inst(g, mat, n) { const m = new THREE.InstancedMesh(g, mat, n), a = (k, c) => { const q = new THREE.InstancedBufferAttribute(new Float32Array(n * c), c); q.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, q); return q; }; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.paint = a('iPaint', 4); m.lamp = a('iLamp', 3); m.frustumCulled = false; m.receiveShadow = true; m.raycast = () => {}; m.count = 0; this.g.add(m); return m; }
  material() { const m = new THREE.MeshStandardMaterial({ roughness: .5, metalness: 0 }); m.onBeforeCompile = s => { s.uniforms.uTime = this.time; lookPatch(s, true); }; m.customProgramCacheKey = () => 'ks-fleet'; return m; }
  begin() { for (const m of this.meshes()) m.count = 0; }
  put(m, M, c, f, l) { const i = m.count++; M.toArray(m.instanceMatrix.array, i * 16); m.paint.array.set([c.r, c.g, c.b, f], i * 4); m.lamp.array.set(l, i * 3); }
  end(shadows) { for (const m of this.meshes()) { m.castShadow = shadows && m !== this.shade && !m.geometry.lod2; m.visible = m.count > 0; if (m.count) for (const a of [m.instanceMatrix, m.paint, m.lamp]) { a.clearUpdateRanges(); a.addUpdateRange(0, m.count * a.itemSize); a.needsUpdate = true; } } }
}

export class Live {
  constructor({ ks, store }) {
    Object.assign(this, { ks, store, cars: new Map(), list: [], players: [], playersAt: 0, feat: 0, total: 0, id: 0, tries: 0, sent: 0, viewAt: 0, own: false, busy: false, line: null, rows: new Map(), places: new Map(), seenAt: new Map(), asking: 0 }); this.colour = this.session(); this.fleet = new Fleet(ks.scene); this.paint = COLOURS.map(c => new THREE.Color(c));
    this.show = store.get('others') !== '0'; this.share = store.get('seen') !== '0'; const sw = (i, k, f) => { $(i).checked = this[k]; $(i).onchange = e => { this[k] = e.target.checked; store.set(f, this[k] ? '1' : '0'); this.viewAt = 0; if (!this[k]) k === 'show' ? this.clear() : this.leave(); this.label(); }; }; sw('others', 'show', 'others'); sw('seen', 'share', 'seen');
    const pb = this.pb = document.createElement('button'); pb.id = 'liveppl'; pb.hidden = true; pb.setAttribute('aria-expanded', 'false'); pb.onclick = () => this.toggle(); $('live').append(pb); if (!('KeyL' in ks.ctl.shortcuts)) ks.ctl.shortcuts.KeyL = () => this.ks.ctl.mode === 'fly' && !pb.hidden && !$('live').hidden ? this.toggle() : false;
    addEventListener('keydown', e => { if (e.code === 'Escape' && this.pl && !this.pl.hidden) this.toggle(false); }); addEventListener('resize', () => this.pl && !this.pl.hidden && this.place());
    $('livego').onclick = () => this.go(); onLang(() => { this.said = ''; this.label(); pb.textContent = tx('players'); pb.title = tx('playersL'); if (this.pl) { this.pl.querySelector('header button').setAttribute('aria-label', tx('close')); this.paintList(); } }); ks.map.extra = (...a) => this.arrows(...a);
    document.addEventListener('visibilitychange', () => { clearTimeout(this.away); if (document.hidden) { this.leave(); this.view(0); this.away = setTimeout(() => { this.drop(); }, 60000); } else { this.viewAt = 0; this.tries = 0; this.next = 0; } });
    addEventListener('online', () => { this.tries = 0; this.next = 0; }); addEventListener('pagehide', () => this.drop()); this.M = new THREE.Matrix4(); this.W = new THREE.Matrix4(); this.T = new THREE.Matrix4(); this.Q = new THREE.Quaternion(); this.E = new THREE.Euler(0, 0, 0, 'YZX'); this.S = new THREE.Vector3(); this.P = new THREE.Vector3(); this.next = 0; setInterval(() => this.care(), 500);
  }
  session() { let c; try { c = sessionStorage.colour; } catch {} if (!(c >= 0 && c < COLOURS.length)) c = Math.random() * COLOURS.length | 0; try { sessionStorage.colour = c; } catch {} return +c; }
  get open() { return this.ws?.readyState === 1; }
  get driving() { const d = this.ks.drive; return !!(d?.active && !d.want && d.group.visible && this.ks.ctl.mode === 'drive'); }
  // ---- connection
  care() {
    const now = performance.now(), want = !document.hidden && (this.show || this.share && this.driving); if (!want && !document.hidden && this.ws) return this.drop(); if (!this.ws && want && now >= this.next && navigator.onLine !== false) this.connect();
    if (this.open && (this.own && now - this.ownAt > 9000 || this.total > 0) && now - this.heard > 9000) this.lose();                       // the line is dead although nobody said so
    if (this.ws && this.ws.readyState === 0 && now - this.began > 12000) this.lose(); if (this.lost && now - this.lost > 3000) { this.lost = 0; if (!this.open) this.clear(); } this.label(); if (this.pl && !this.pl.hidden && now - (this.paintedAt || 0) > 900) this.paintList();
  }
  connect() { const w = this.ws = new WebSocket(URL_); this.began = performance.now(); w.binaryType = 'arraybuffer'; w.onmessage = e => { if (w === this.ws) try { this.read(new DataView(e.data)); } catch (x) { console.debug('live', x); } }; w.onclose = () => { if (w === this.ws) this.lose(); }; w.onerror = () => {}; }
  lose() { const w = this.ws; this.ws = null; try { w?.close(); } catch {} if (performance.now() - (this.since || 1e12) > 20000) this.tries = 0; this.since = 0; this.own = false; this.lost ||= performance.now(); this.next = performance.now() + Math.min(120, 1.5 * 2 ** this.tries++) * (700 + Math.random() * 600); if (this.old) this.next = Infinity; }
  drop() { const w = this.ws; this.ws = null; this.own = false; this.since = 0; try { w?.close(); } catch {} this.clear(); }
  clear() { for (const c of this.cars.values()) c.gone = true; this.list = []; this.players = []; this.total = 0; }
  leave() { if (this.own && this.open) this.ws.send(Uint8Array.of(3)); this.own = false; }
  /** Where this page looks from; the long form (relay with features & 1) also says flying or walking (0 = not shown to others), heading and colour. */
  view(f) { if (!this.open) return; const p = this.me(), n = this.feat & 1 ? 9 : 6, d = new DataView(new ArrayBuffer(n)), c = v => Math.round(clamp(v, -32767, 32767)); d.setUint8(0, 2); d.setInt16(1, c(p.x), true); d.setInt16(3, c(-p.z), true); d.setUint8(5, n === 9 ? f : f & 3); if (n === 9) { d.setUint8(6, f ? this.what() : 0); d.setUint8(7, Math.round(wrap(this.ks.ctl.yaw || 0) / TAU * 256) & 255); d.setUint8(8, this.colour); } this.ws.send(d); }
  what() { const m = this.ks.ctl.mode; return !this.share || document.hidden ? 0 : m === 'fly' ? 1 : m === 'walk' ? 2 : 0; }
  get listing() { return !!(this.feat & 1) && (this.ks.ctl.mode === 'fly' || !!this.pl && !this.pl.hidden); }
  get fresh() { return !!(this.feat & 1) && performance.now() - this.playersAt < 3500; }
  read(d) {
    const now = this.heard = performance.now(), k = d.getUint8(0); let o = 4;
    if (k === 16) { if (d.getUint8(1) !== VERSION) { this.old = true; return this.lose(); } this.id = d.getUint16(2, true); this.feat = d.byteLength > 4 ? d.getUint8(4) : 0; this.mk = ''; this.since = now; this.lost = 0; this.viewAt = 0; this.fresh = now; for (const c of this.cars.values()) c.stale = true; return; }
    if (k === 17) {
      this.total = d.getUint16(1, true); for (let g = d.getUint8(3); g--; o += 2) { const c = this.cars.get(d.getUint16(o, true)); if (c) c.gone = true; } if (!this.show) return;
      for (; o + 27 <= d.byteLength; o += 27) { const i = d.getUint16(o, true); let c = this.cars.get(i); if (!c) { this.cars.set(i, c = new Track()); c.f = 0; } c.gone = c.stale = false; c.colour = d.getUint8(o + 26) % COLOURS.length; c.heard = now; c.type = d.getUint8(o + 25) >> 3; if (c.type) { if (this.fleet.ready) this.fleet.type(c.type); const q = this.fleet.T.get(c.type); c.R = q ? q.R : 0; } c.add({ t: d.getUint16(o + 2, true), x: d.getInt32(o + 4, true) / 1000, y: d.getInt32(o + 8, true) / 1000, z: d.getInt32(o + 12, true) / 1000, yaw: d.getInt16(o + 16, true) * DEL, pitch: d.getInt16(o + 18, true) * DEL, roll: d.getInt16(o + 20, true) * DEL, speed: d.getInt16(o + 22, true) / 100, steer: d.getInt8(o + 24) * .7 / 127, flags: d.getUint8(o + 25) }, now); }
      if (this.cars.size && !this.asked) { this.asked = true; this.fleet.load(this.ks.renderer, this.ks.cam, this.ks.scene).then(() => { for (const c of this.cars.values()) if (c.type) this.fleet.type(c.type); }).catch(e => { console.debug('live', e); setTimeout(() => { this.asked = false; }, 30000); }); }
    }
    if (k === 18) { const L = []; for (o = 1; o + 8 <= d.byteLength; o += 8) { const i = d.getUint16(o, true); if (i !== this.id) L.push({ i, x: d.getInt16(o + 2, true), y: d.getInt16(o + 4, true), yaw: d.getInt8(o + 6) * Math.PI / 128, c: d.getUint8(o + 7) % COLOURS.length, w: 3 }); } this.list = this.show ? L : []; this.ks.map.dirty = true; }
    if (k === 19) { const L = []; for (o = 1; o + 9 <= d.byteLength; o += 9) { const i = d.getUint16(o, true); if (i !== this.id) L.push({ i, x: d.getInt16(o + 2, true), y: d.getInt16(o + 4, true), yaw: d.getInt8(o + 6) * Math.PI / 128, c: d.getUint8(o + 7) % COLOURS.length, w: d.getUint8(o + 8) }); } this.players = this.show ? L : []; this.list = this.players.filter(q => q.w === 3); this.playersAt = now; this.ks.map.dirty = true; }
  }
  /** Own car: at most 10 times per second, every 2 seconds while it stands, nothing after 5 minutes of rest. */
  tell(now) {
    if (!this.open || !this.since) return; if (!this.share || !this.driving) { if (this.own) this.leave(); return; } if (now - this.sent < 97) return; const D = this.ks.drive, g = D.group, c = D.car, q = g.quaternion, p = g.position, l = this.last, moved = !l || Math.abs(c.speed) > .08 || Math.hypot(p.x - l[0], p.y - l[1], p.z - l[2]) > .02, brake = (c.dir > 0 ? c.in.brake : c.in.throttle) > .05 || c.in.hand, f = (brake ? 1 : 0) | (c.dir < 0 ? 2 : 0) | (D.siren && D.type === 7 ? 4 : 0) | (this.feat & TYPED ? (D.type & 31) << 3 : 0);
    if (moved) this.restAt = now; const rest = now - (this.restAt || now); if (rest > 300000) return this.leave(); if (rest > 600 && this.own && f === this.lf && now - this.sent < 2000) return; if (![p.x, p.y, p.z, q.x, q.w].every(Number.isFinite)) return;
    const e = this.E.setFromQuaternion(q, 'YZX'), d = new DataView(new ArrayBuffer(26)), a = v => Math.round(clamp(wrap(v) / DEL, -32767, 32767)), m = v => Math.round(clamp(v * 1000, -4e7, 4e7)); d.setUint8(0, 1); d.setUint16(1, now & 65535, true); d.setInt32(3, m(p.x), true); d.setInt32(7, m(-p.z), true); d.setInt32(11, Math.round(clamp(p.y * 1000, -499000, 2999000)), true); d.setInt16(15, a(e.y - Math.PI / 2), true); d.setInt16(17, a(e.z), true); d.setInt16(19, a(e.x), true); d.setInt16(21, Math.round(clamp(c.speed * 100, -12000, 12000)), true); d.setInt8(23, Math.round(clamp((c.W[0].steer + c.W[1].steer) / 2 / .7, -1, 1) * 127)); d.setUint8(24, f); d.setUint8(25, this.colour);
    this.ws.send(d); this.sent = now; this.lf = f; this.last = [p.x, p.y, p.z]; if (!this.own) { this.own = true; this.ownAt = now; }
  }
  // ---- every frame
  update(dt, now) {                                                         // now: the time of the picture, the same clock that moves the own car
    const f = this.show ? 1 | (this.listing ? 4 : 2) : 0, mk = f + ':' + (this.feat & 1 ? this.what() : 0); if (mk !== this.mk) { this.mk = mk; this.viewAt = 0; }      // a change of mode, list or "let others see me" is told at once
    this.tell(now); if (this.since && now - this.viewAt > (this.viewKey !== this.spot() ? (this.feat & 1 ? 1000 : 2000) : this.total || this.own ? 2000 : 25000)) { this.viewAt = now; this.viewKey = this.spot(); this.view(f); } this.busy = false; if (!this.cars.size) { if (this.fleet.ready && this.drew) { this.fleet.begin(); this.fleet.end(); this.drew = false; } return; }
    const F = this.fleet, K = this.ks, cam = K.cam.position, night = K.mats.night?.value ?? 0, own = this.driving ? K.drive.group : null, hq = document.body.classList.contains('hq') && K.renderer.shadowMap.enabled, { M, W, T, Q, E, S, P } = this; let near = false, oy = 0; if (own) oy = E.setFromQuaternion(own.quaternion, 'YZX').y; if (F.ready) F.begin(); let n = 0;
    F.time.value = now / 1000; for (const [i, c] of this.cars) {
      if (c.stale && now - this.fresh > 1500) c.gone = true; const o = c.step(now, dt); c.f = clamp(c.f + (c.gone ? -dt : F.ready ? dt : 0) / .4, 0, 1); if (c.gone && c.f <= 0 || c.gone && !F.ready) { this.cars.delete(i); continue; } if (!F.ready || n >= MOST) continue;
      const d = Math.hypot(o.x - cam.x, o.z - cam.y, -o.y - cam.z); let f = c.f; if (own) { const x = o.x - own.position.x, z = -o.y - own.position.z, u = x * Math.cos(oy) - z * Math.sin(oy), v = x * Math.sin(oy) + z * Math.cos(oy); if (Math.abs(o.z - own.position.y) < 2.5) f *= clamp((Math.hypot(u / 4.9, v / 2) - .72) / .35, 0, 1); } else f *= clamp((d - 1.2) / 1.5, 0, 1);      // one inside the other: the other car fades
      if (Math.abs(o.speed) > .05 && d < 600 || c.f < 1) this.busy = true; if (hq && d < 130 && Math.abs(o.speed) > .05) near = true; if (f <= .01) continue; n++; const Y = F.T.get(c.type) || F.T.get(0), col = this.paint[c.colour], l = [night, o.flags & 1, (o.flags & 2 ? 1 : 0) + (o.flags & 4 ? 2 : 0)], L = d < LOD[0] * (hq ? 1 : .5) ? 0 : d < LOD[1] * (hq ? 1 : .6) ? 1 : 2, s = Y.scale;
      Q.setFromEuler(E.set(o.roll, o.yaw + Math.PI / 2, o.pitch, 'YZX')); M.compose(P.set(o.x, o.z, -o.y), Q, S.set(1, 1, 1)); F.put(Y.m['body' + L], W.copy(M).scale(S.set(s, s, s)), col, f, l); if (d < 250) { W.copy(M).multiply(T.makeTranslation(-.15, .05, 0)).scale(S.set(6 * Y.len, 1, 3 * Y.wid)); F.put(F.shade, W, col, f, l); }
      if (L < 2) Y.AX.forEach(([x, z], k) => { W.copy(M).multiply(T.makeTranslation(x, Y.R, z)); if (k < 2) W.multiply(T.makeRotationY(o.steer)); W.multiply(T.makeRotationZ(-c.spin)); if (z > 0) W.multiply(T.makeRotationY(Math.PI)); F.put(Y.m['wheel' + L], W.scale(S.set(s, s, s)), col, f, l); });
    }
    if (F.ready) { F.end(hq); this.drew = true; } if (near) K.sky.needsUpdate = true; if (now - (this.mapAt || 0) > 200) { this.mapAt = now; K.map.dirty = true; }
  }
  /** Where the player is: the walker's body in Walk mode (the third-person camera is about 3 m behind it), else the camera. */
  me() { const c = this.ks.ctl; return c?.mode === 'walk' && c.body ? c.body : this.ks.cam.position; }
  spot() { const p = this.me(); return Math.round(p.x / 5) + ',' + Math.round(p.z / 5) + (this.feat & 1 ? ',' + Math.round((this.ks.ctl.yaw || 0) * 2.5) : ''); }
  // ---- map, line of text, flight to a driver
  all() { const o = [], H = new Set(); if (!this.show) return o; for (const [i, c] of this.cars) if (!c.gone && c.b.length) { H.add(i); o.push({ i, x: c.o.x || c.b[0].x, y: c.o.y || c.b[0].y, yaw: c.o.yaw, c: c.colour, w: 3 }); } for (const q of this.fresh ? this.players : this.list) if (!H.has(q.i)) o.push(q); return o; }
  arrows(g, X, Y, w, h, big) { const l = big ? 8 : 6.5; for (const q of this.all()) { const x = X(q.x), y = Y(q.y); if (x < -9 || y < -9 || x > w + 9 || y > h + 9) continue; const a = q.yaw, s = Math.sin(a), c = Math.cos(a);
      if (q.w !== 3) { const r = (q.w === 1 ? 4.2 : 3.2) * (big ? 1.2 : 1); g.beginPath(); g.arc(x, y, r, 0, TAU); g.lineWidth = 2.5; g.strokeStyle = 'rgba(12,15,18,.9)'; g.stroke(); g.fillStyle = COLOURS[q.c]; g.fill(); g.lineWidth = .8; g.strokeStyle = 'rgba(255,255,255,.85)'; g.stroke(); if (q.w === 1) { g.beginPath(); g.moveTo(x - s * r, y - c * r); g.lineTo(x - s * (r + 4), y - c * (r + 4)); g.lineWidth = 2; g.stroke(); } continue; }      // flying: a dot that looks somewhere; walking: a small dot
      const at = (f, r) => [x - s * f * l + c * r * l, y - c * f * l - s * r * l]; g.beginPath(); for (const p of [[1.15, 0], [-.8, .75], [-.4, 0], [-.8, -.75]]) g.lineTo(...at(...p)); g.closePath(); g.lineJoin = 'round'; g.lineWidth = 2.5; g.strokeStyle = 'rgba(12,15,18,.9)'; g.stroke(); g.fillStyle = COLOURS[q.c]; g.fill(); g.lineWidth = .8; g.strokeStyle = 'rgba(255,255,255,.85)'; g.stroke(); } }
  label() {
    const others = this.show && this.open ? this.total - (this.own ? 1 : 0) : 0, now = performance.now(), fly = this.ks.ctl.mode === 'fly', P = this.show && this.open && this.fresh ? this.players : [], nf = P.filter(q => q.w === 1).length, nw = P.filter(q => q.w === 2).length, list = !!this.pl && !this.pl.hidden;
    if (list && !fly) return this.toggle(false); if (others <= 0 && !nf && !nw && !list && !(fly && this.show)) this.some = 0; else this.some ||= now; const on = this.some && now - this.some > 450, k = on ? `${this.total} ${fly} ${nf} ${nw} ${others > 0} ${this.feat}` : ''; if (k === this.said) return; this.said = k; $('live').hidden = !on;
    if (on) $('liven').textContent = [this.total > 0 && (this.total === 1 ? t('driving1') : t('driving', { n: this.total })), nf && (nf === 1 ? tx('flying1') : tx('flying', { n: nf })), nw && (nw === 1 ? tx('walking1') : tx('walking', { n: nw }))].filter(Boolean).join(' · ') || tx('alone'); $('livego').hidden = !fly || others <= 0; this.pb.hidden = !fly;
  }
  go() { const p = this.ks.cam.position, A = this.all().filter(q => q.w === 3).map(q => ({ ...q, d: Math.hypot(q.x - p.x, q.y + p.z) })).sort((a, b) => a.d - b.d); if (!A.length) return; this.been ||= new Set(); let q = A.find(a => !this.been.has(a.i)); if (!q) { this.been.clear(); q = A.length > 1 && A[0].i === this.lastGo ? A[1] : A[0]; } this.been.add(this.lastGo = q.i); this.to(q); }
  /** Flight to one player, only ever on a click: to where a car will be at the end of the flight; behind someone who flies or walks, looking the same way. */
  to(q) { if (q.w === 3) { const c = this.cars.get(q.i), v = c ? c.o.speed * 2.5 : 0; this.ks.ctl.look(q.x - Math.sin(q.yaw) * v, q.y + Math.cos(q.yaw) * v, 48, 26, { yaw: q.yaw }); } else this.ks.ctl.look(q.x, q.y, 70, 40, { yaw: q.yaw }); }
  // ---- the player list
  toggle(o = !this.pl || this.pl.hidden) {
    if (o && this.ks.ctl.mode !== 'fly') return; const p = this.panel(), inside = p.contains(document.activeElement); p.hidden = !o; this.pb.setAttribute('aria-expanded', o); this.pb.setAttribute('aria-pressed', o); this.said = '';
    if (o) { this.place(); this.paintList(); } else if (inside) this.ks.renderer.domElement.focus({ preventScroll: true }); this.label();
  }
  panel() {
    if (this.pl) return this.pl; const st = document.createElement('style'); st.textContent = CSS; document.head.append(st); const p = this.pl = document.createElement('div'), h = document.createElement('header'), x = document.createElement('button'); p.id = 'plist'; p.className = 'p'; p.hidden = true; p.setAttribute('role', 'region'); p.setAttribute('aria-labelledby', 'plisth');
    this.plT = Object.assign(document.createElement('h2'), { id: 'plisth' }); x.className = 'ic'; x.innerHTML = '<svg><use href="#i-x"/></svg>'; x.setAttribute('aria-label', tx('close')); x.onclick = () => this.toggle(false); h.append(this.plT, x); this.plL = document.createElement('ol'); p.append(h, this.plL); document.body.append(p); return p;
  }
  place() { const p = this.pl, r = $('live').getBoundingClientRect(), H = innerHeight; p.style.left = Math.max(8, r.left) + 'px'; if (r.top > H / 2) { p.style.top = ''; p.style.bottom = H - r.top + 6 + 'px'; p.style.maxHeight = Math.max(150, r.top - 70) + 'px'; } else { p.style.bottom = ''; p.style.top = r.bottom + 6 + 'px'; p.style.maxHeight = Math.max(150, H - r.bottom - 90) + 'px'; } }
  far(d) { const n = d < 950 ? String(Math.max(10, Math.round(d / 10) * 10)) : (d / 1000).toFixed(d < 9950 ? 1 : 0); return d < 950 ? tx('m', { n }) : tx('km', { n: bg() ? n.replace('.', ',') : n }); }
  /** Everyone, nearest first, once a second while the list is open. Rows are kept, so a row under the pointer or with the focus stays the same element. */
  paintList() {
    const P = this.pl; if (!P || P.hidden) return; this.paintedAt = performance.now(); const cam = this.me(), mx = cam.x, my = -cam.z, A = this.all().map(q => ({ ...q, d: Math.hypot(q.x - mx, q.y - my) })).sort((a, b) => a.d - b.d || a.i - b.i), G = new Map(), n = new Map();
    for (const q of [...A].sort((a, b) => a.i - b.i)) { const k = q.c * 2 + (q.w === 3), m = (G.get(k) || 0) + 1; G.set(k, m); n.set(q.i, m); }      // the same colour twice: a number, which stays while both are there
    A.unshift({ i: -1, x: mx, y: my, yaw: 0, c: this.colour, w: 1, d: 0, me: true }); this.plT.textContent = `${tx('onmap')} (${A.length})`; const want = [], keep = new Set(); let ask = 0;
    for (const [j, q] of A.entries()) {
      let r = this.rows.get(q.i); if (!r) { r = { li: document.createElement('li'), b: document.createElement('button'), sw: document.createElement('span'), nm: document.createElement('span'), dd: document.createElement('span'), wh: document.createElement('span') }; r.sw.className = 'sw'; r.nm.className = 'nm'; r.dd.className = 'dd'; r.wh.className = 'wh'; r.b.append(r.sw, r.nm, r.dd, r.wh); r.li.append(r.b); const i = q.i; r.b.onclick = () => { const o = this.all().find(a => a.i === i); if (o) this.to(o); this.ks.renderer.domElement.focus({ preventScroll: true }); }; this.rows.set(q.i, r); }
      const car = q.w === 3, N = NAMES[q.c], name = q.me ? tx('you') : (bg() ? up(N[car ? 2 : 1]) : N[0]) + ' ' + tx(car ? 'car' : 'guest') + (G.get(q.c * 2 + car) > 1 ? ' ' + n.get(q.i) : ''), ty = q.w === 3 && !q.me ? this.cars.get(q.i)?.type : 0, w = tx('w' + q.w) + (ty ? ' · ' + byId(ty).name[bg() ? 1 : 0] : ''), d = q.me ? '' : this.far(q.d), at = this.where(q, j < 40 && ask < 8 && ++ask);
      r.sw.style.background = COLOURS[q.c]; r.li.classList.toggle('me', !!q.me); r.sw.classList.toggle('g', !car); if (r.name !== name + w) { r.name = name + w; r.nm.replaceChildren(Object.assign(document.createElement('b'), { textContent: name }), Object.assign(document.createElement('i'), { textContent: ' · ' + w })); } r.dd.textContent = d; r.wh.textContent = at || tx('seek'); r.b.setAttribute('aria-label', `${name}, ${w}, ${at || ''}, ${d}. ${tx('flyto')}`); want.push(r.li); keep.add(q.i);
    }
    for (const [i, r] of this.rows) if (!keep.has(i)) { r.li.remove(); this.rows.delete(i); this.seenAt.delete(i); }
    if (A.length < 2) { want.push(Object.assign(document.createElement('li'), { className: 'none', textContent: tx('nobody') })); }
    const L = this.plL, C = L.children; if (C.length !== want.length || want.some((e, j) => C[j] !== e)) { const f = document.activeElement, top = L.scrollTop; L.replaceChildren(...want); if (f && f !== document.activeElement && f.isConnected) f.focus({ preventScroll: true }); L.scrollTop = top; }
  }
  /** Street and area of a place as text: ui/where.js when it is there, else the nearest quarter, else latitude and longitude. Kept per 50 m square; at most 3 questions at a time. */
  where(q, may) {
    const o = this.seenAt.get(q.i); if (o && Math.hypot(q.x - o.x, q.y - o.y) < 50) return nice(o.s);      // the same text until the player has moved 50 m: no flicker at the edge of a square
    const k = Math.round(q.x / 50) + ',' + Math.round(q.y / 50), e = this.places.get(k), now = performance.now();
    if (e?.s) { this.seenAt.set(q.i, { x: q.x, y: q.y, s: e.s }); return nice(e.s); } if ((!e || e.weak && now - e.t > 15000) && may && this.asking < 3) this.ask(k, q.x, q.y); return o ? nice(o.s) : e?.weak ? nice(e.weak) : '';
  }
  async ask(k, x, y) {
    const e = { s: '', t: performance.now() }; this.places.set(k, e); if (this.places.size > 4000) this.places.delete(this.places.keys().next().value); this.asking++; let r = null;
    try { this.wm ??= fetch(new URL('./where.js', import.meta.url), { method: 'HEAD' }).then(h => h.ok ? import('./where.js') : null).catch(() => null); const W = await this.wm; if (W?.describeXY) r = await W.describeXY(x, y); else if (W?.describe) r = await W.describe(x, -y); } catch (err) { console.debug('live where', err); }
    const a = r && (r.label || [[r.street, r.number].filter(Boolean).join(' '), r.area].filter(Boolean).join(', ')); if (a) e.s = String(a); else { const b = this.quarter(x, y), ll = this.ll(r, x, y); if (b) e.s = b; else e.weak = ll; } this.asking--; if (this.pl && !this.pl.hidden) this.soon ||= setTimeout(() => { this.soon = 0; this.paintList(); }, 120);
  }
  quarter(x, y) { const I = this.ks.search?.items; if (!I) return null; if (this.qn !== I.length) { this.qn = I.length; this.qs = I.filter(e => e.k === 'quarter'); } let b = null, m = 2500; for (const e of this.qs) { const d = Math.hypot(e.x - x, e.y - y); if (d < m) { m = d; b = e.n; } } return b; }
  ll(r, x, y) { const la = Number.isFinite(r?.lat) ? r.lat : 42.6775 + y / 111132.95, lo = Number.isFinite(r?.lon) ? r.lon : 23.2885 + x / (111319.49 * Math.cos(42.6775 * Math.PI / 180)); return `${la.toFixed(5)} N, ${lo.toFixed(5)} E`; }
}
