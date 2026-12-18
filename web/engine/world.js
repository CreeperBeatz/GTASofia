// Streams the city: 2 km tiles (two forms: Q very light, R) -> 1 km tiles -> 200 m cells (pictures) -> quarters of cells with full detail. Files are made by ks/live2.py, see ks/tile.py.
// A finer tile replaces its part of the coarser one by exact complementary dithering, and only once it is loaded, so nothing pops and nothing is ever missing.
import * as THREE from 'three';
import { Uber } from './uber.js';
import { Trees } from './trees.js';
const THR = { R: 4500, T: 2600, L: 780, B: 215, G: 270 }, HY = 1.12, FADE = .45, PROP = [60, 160, 420];
const up4 = (a, n) => new THREE.BufferAttribute(a, n), I4 = new THREE.Matrix4();
class Loader { // small pool of workers; every job has a priority (lower first) and can be cancelled
  constructor(caps, n) {
    this.q = []; this.run = new Map(); this.id = 0; this.max = n * 2; const mo = import.meta.resolve('three/addons/libs/meshopt_decoder.module.js');
    this.W = Array.from({ length: n }, () => { const w = new Worker(new URL('./tileworker.js', import.meta.url), { type: 'module' }); w.n = 0; w.postMessage({ init: 1, caps, meshopt: mo, bc: new URL('./bc.wasm', import.meta.url).href }); w.onmessage = e => this.done(w, e.data); w.onerror = e => console.error('worker', e.message); return w; });
  }
  get(m, prio = 0) { return new Promise((ok, no) => { const j = { m, prio: () => typeof prio === 'function' ? prio() : prio, ok, no, id: ++this.id }; m.id = j.id; this.q.push(j); m.cancel = () => this.cancel(j); this.pump(); }); }
  pump() { while (this.run.size < this.max && this.q.length) { let b = 0, p = Infinity; this.q.forEach((j, i) => { const v = j.prio(); if (v < p) { p = v; b = i; } }); const [j] = this.q.splice(b, 1), w = this.W.reduce((a, c) => c.n < a.n ? c : a); w.n++; j.w = w; this.run.set(j.id, j); const { cancel, ...m } = j.m; w.postMessage(m); } }
  done(w, d) { const j = this.run.get(d.id); this.run.delete(d.id); w.n--; if (j) d.err ? j.no(Error(d.err)) : j.ok(d.r); this.pump(); }
  cancel(j) { const i = this.q.indexOf(j); if (i >= 0) { this.q.splice(i, 1); j.no(Error('abort')); } else if (j.w) j.w.postMessage({ abort: j.id }); }
}
let NID = 0;
class Node { // one tile of any level
  constructor(type, key, box, parent, kid) { Object.assign(this, { type, key, box, parent, kid, kids: [], rec: null, st: 0, f: 0, eff: 0, want: false, used: 0, g: null, meshes: null, ghost: null, bytes: 0, d: 1e9, id: NID++, fails: 0, sig: '' }); }
}
export class World {
  constructor(scene, mats, base) {
    Object.assign(this, { scene, mats, base, cells: new Map(), regions: new Map(), v: -1, quality: 1, stats: { tris: 0, calls: 0, mem: 0, queue: 0, tiles: 0 }, onChange: null, focus: null, shadowRange: 320, changed: true, hasFar: false, budget: matchMedia('(pointer: coarse)').matches ? 420e6 : 1200e6, root: new THREE.Group(), live: new Set(), loadingN: new Set(), inbox: [], mem: 0, pos: new THREE.Vector3(), vel: new THREE.Vector3(), eye: new THREE.Vector3(), dir: new THREE.Vector3(), auto: 1, frame: 0, t: 0 });
    this.root.name = 'world'; this.root.matrixWorldAutoUpdate = false; this.thr = THR; scene.add(this.root); this.farN = new Map(); this.props = new Map(); this.pools = new Map(); this.frozen = false;
  }
  set renderer(r) { this.r = r; r.domElement.style.background = '#000'; /* soft leaf edges leave alpha below 1 in the canvas: the page behind it would shine through as white specks */ const caps = { s3tc: !!(r.extensions.has('WEBGL_compressed_texture_s3tc') && r.extensions.has('WEBGL_compressed_texture_s3tc_srgb') && r.extensions.has('EXT_texture_compression_rgtc')) }; this.L = new Loader(caps, Math.min(4, Math.max(2, (navigator.hardwareConcurrency || 4) >> 1))); this.uber = new Uber(r, this.mats, (m, p) => this.L.get(m, p)); this.trees = new Trees(this); const old = this.mats.onload; this.mats.onload = () => { old?.(); if (this.ids) this.uber.load(this.ids); }; this.half = !caps.s3tc; }
  get renderer() { return this.r; }
  setBudget(mb) { this.budget = mb * 1e6; }
  // ------------------------------------------------------------ index files
  async sync() {
    const get = async f => { const r = await fetch(this.base + f, { cache: 'no-cache' }); if (!r.ok) throw Error(f + ' ' + r.status); return r.json(); }, w = await get('world.json'); this.man = w; if (w.focus) this.focus = w.focus;
    if (!this.ids || w.v !== this.v && !this.frozen) { const m = await get('mats.json'); if (JSON.stringify(m.mats) !== JSON.stringify(this.ids)) { this.ids = m.mats; this.uvq = {}; for (const n of m.mats) { const d = this.mats.defs[n]; this.uvq[n] = d?.size && !(d.size[0] === 1 && d.size[1] === 1) ? 1 / 128 : 1 / 8192; } this.uber.load(this.ids); } }
    this.v = w.v; for (const [k, r] of Object.entries(w.regions)) {
      let s = this.regions.get(k); if (!s) { const b = r.b; s = { k, rec: r, v: -1, box: [b[0], b[1], b[2], b[3], -50, 60], kids: new Map() }; s.top = new Node('Q', k + 'q', [b[0], b[1], b[2], b[3], -40, 60], null, 0); s.node = new Node('R', k, [b[0], b[1], b[2], b[3], -40, 60], s.top, 0); s.top.kids.push(s.node); this.regions.set(k, s); }
      s.rec = r; if (!this.frozen) { this.setRec(s.node, r.R); this.setRec(s.top, r.Q); } if (s.v >= 0 && s.v !== r.v && !s.busy) this.region(s);
    }
    const F = w.far?.tiles || []; if (!this.frozen) { for (const t of F) if (!this.farN.has(t.f[0])) { const n = new Node('F', t.f[0], t.b, null, 0); n.rec = t.f; this.farN.set(t.f[0], n); } for (const [k, n] of this.farN) if (!F.some(t => t.f[0] === k)) { n.want = false; n.gone = true; } }
    return w;
  }
  async region(s) { // fills the tree below a 2 km tile
    s.busy = true; const ver = s.rec.v; try {
      const r = await this.L.get({ json: 1, url: `${this.base}w/${s.k}.json?v=${ver}` }, -2), first = s.v < 0, ch = [], b = s.box; s.v = ver;
      for (const [k, p] of Object.entries(r.props)) { const o = this.props.get(k), q = JSON.stringify(p); if (!o || o.q !== q) this.props.set(k, { q, files: p[0], lod: p[1] }); } s.props = r.props;
      for (const [c, q] of Object.entries(r.cells)) {
        const [i, j] = c.slice(1).split('_').map(Number), A = Math.floor(i / 5), B = Math.floor(j / 5), ak = `a${A}_${B}`, x = -1800 + 200 * i, y = -1600 + 200 * j, z0 = q.z?.[0] ?? 0, z1 = q.z?.[1] ?? 30; let a = s.kids.get(ak);
        if (!a) { const ax = -1800 + 1000 * A, ay = -1600 + 1000 * B; a = new Node('T', ak, [ax, ay, ax + 1000, ay + 1000, 1e9, -1e9], s.node, (A - Math.round((b[0] + 1800) / 1000)) + 2 * (B - Math.round((b[1] + 1600) / 1000))); a.cells = new Map(); s.kids.set(ak, a); s.node.kids.push(a); }
        a.box[4] = Math.min(a.box[4], z0); a.box[5] = Math.max(a.box[5], z1); let n = a.cells.get(c); if (!n) { n = new Node('L', c, [x, y, x + 200, y + 200, z0, z1], a, (i - 5 * A) + 5 * (j - 5 * B)); n.region = s; a.cells.set(c, n); a.kids.push(n); this.cells.set(c, { k: c, cx: x + 100, cy: y + 100, node: n }); for (let k = 0; k < 4; k++) { const u = x + 100 * (k & 1), v = y + 100 * (k >> 1); n.kids.push(new Node('B', c + k, [u, v, u + 100, v + 100, z0, z1], n, k)); } n.kids.push(new Node('G', c + 'g', [x, y, x + 200, y + 200, z0, z0 + 10], n, 4)); }
        n.q = q.q; let d = this.setRec(n, q.L1); for (let k = 0; k < 4; k++) d = this.setRec(n.kids[k], q.B?.[k]) || d; d = this.setRec(n.kids[4], q.G) || d; if (n.irec !== q.I?.[0]) { n.irec = q.I?.[0]; n.inst = null; n.iload = false; } if (d && !first) ch.push(c);
      }
      for (const [k, n] of s.kids) { this.setRec(n, r.areas[k]); n.box[4] = Math.min(n.box[4], 1e8); } this.propsDirty = true; if (ch.length) this.onChange?.(ch);
    } catch (e) { if (e.message !== 'abort') console.warn('region', s.k, e.message); s.retry = performance.now() + 4000; } finally { s.busy = false; }
  }
  setRec(n, r) { const f = r?.[0] || null, o = n.rec?.[0] || null; if (f === o) return false; n.rec = r || null; n.fails = 0; if (n.st === 2) n.stale = true; if (n.st === 1) { n.job?.cancel?.(); } return !!o; }
  regionOf(x, y) { return `r${Math.floor((x + 1800) / 2000)}_${Math.floor((y + 1600) / 2000)}`; }
  cellOf(x, y) { const p = v => String(Math.abs(v)).padStart(v < 0 ? 1 : 2, '0'), i = Math.floor((x + 1800) / 200), j = Math.floor((y + 1600) / 200); return `c${i < 0 ? '-' : ''}${p(i)}_${j < 0 ? '-' : ''}${p(j)}`; }
  regionState() { const o = {}; for (const [k, s] of this.regions) o[k] = s.v >= 0 && s.node.kids.some(t => t.st === 2) ? 2 : s.node.st === 2 || s.top.st === 2 ? 1 : 0; return o; }
  ready(x, y) { const n = this.cells.get(this.cellOf(x, y))?.node; return !!n && (n.kids[4].st === 2 || !n.kids[4].rec && n.st === 2); }
  loading() { let d = 0, t = 0; for (const n of this.wanted || []) { if (!n.rec || !this.inView(n.box)) continue; t++; if (n.st === 2 || n.fails > 1) d++; } return { done: d, total: Math.max(t, this.man ? 1 : 9) }; }
  get busy() { return !!(this.loadingN.size || this.inbox.length || this.L?.q.length || !this.uber?.ready || [...this.regions.values()].some(s => s.busy)); }
  // ------------------------------------------------------------ every frame
  update(cam, dt = .016) {
    if (!this.man || !this.r) return; this.frame++; this.t += dt; const now = performance.now(), p = cam.position; if (dt > 0) { this.vel.lerp(this.eye.copy(p).sub(this.pos).divideScalar(Math.max(dt, .004)), Math.min(1, dt * 5)); if (this.vel.length() > 900) this.vel.set(0, 0, 0); } this.pos.copy(p); this.eye.copy(p).addScaledVector(this.vel, .9); cam.getWorldDirection(this.dir);
    if (!this.warm && this.uber.ready && this.scene.environment) this.warm = this.uber.warm(this.scene, cam, [this.trees.material()]);
    const h = this.r.domElement.height || 900, fov = Math.tan((cam.fov || 60) * Math.PI / 360), s = Math.min(1.35, Math.max(.6, h / 900 * .6 / fov)); this.k = this.quality * this.auto * s; this.half2 = Math.atan(fov * (cam.aspect || 1.6));
    if (this.frame % 3 === 1 || this.last === undefined) this.plan(now); this.fade(dt); this.install(); if (this.frame % 2) { this.placeProps(); this.trees.update(cam); } if (this.frame % 30 === 0) this.evict(now);
    this.stats.queue = this.loadingN.size + this.inbox.length; this.stats.tiles = this.live.size; this.stats.mem = Math.round(this.mem / 1e6); this.stats.calls = this.r.info.render.calls; this.stats.tris = this.r.info.render.triangles;
  }
  dist(b) { const f = (px, py, pz) => { const x = Math.max(b[0] - px, 0, px - b[2]), y = Math.max(b[1] - py, 0, py - b[3]), z = Math.max(b[4] - pz, 0, pz - b[5]); return Math.sqrt(x * x + y * y + z * z); }; const a = f(this.pos.x, -this.pos.z, this.pos.y); return Math.min(a, f(this.eye.x, -this.eye.z, this.eye.y) + .02 * a); }
  plan(now) {
    this.last = now; const W = [], k = this.k, visit = (n) => { n.used = now; W.push(n); for (const c of n.kids) { const t = c.type === 'R' && !n.rec ? 13000 : THR[c.type] * k * (c.want ? HY : 1); c.d = this.dist(c.box); const w = c.d < t && !!c.rec; c.want = w; if (w) visit(c); else if (c.st) this.unwant(c); } };
    for (const s of this.regions.values()) { const n = s.top; n.d = this.dist(s.box); n.want = n.d < 60000; if (n.want) { if (n.d < THR.T * k * 1.35 && s.v < 0 && !s.busy && !(s.retry > now)) this.region(s); visit(n); } else if (n.st) this.unwant(n); }
    for (const [k, n] of this.farN) { n.d = this.dist(n.box); if (n.gone) { if ([...this.farN.values()].every(o => o.gone || o.st === 2)) { this.unload(n); this.farN.delete(k); } continue; } n.want = true; n.used = now; W.push(n); }
    this.hasFar = this.farN.size > 0 && [...this.farN.values()].every(n => n.st === 2);
    // what to load: coarse tiles of the whole view, then detail from near to far, then objects, then everything behind the camera
    const pr = n => (n.type === 'Q' || n.type === 'F' ? n.d / 6e4 : n.type === 'R' ? .9 + n.d / 2e4 : n.type === 'T' ? 1 + n.d / 2e4 : 2 + n.d / THR.L) + (this.inView(n.box) ? 0 : 10) + (n.st === 2 ? 3 : 0);
    this.wanted = W; for (const n of W) if (n.rec && (n.st === 0 || n.stale) && !n.job && !(n.wait > now) && (n.type === 'R' || n.type === 'Q' || n.type === 'F' || this.uber.key)) this.load(n, pr);
    for (const n of this.loadingN) if (!n.want && n.job) n.job.cancel();
    this.ask(now);
  }
  inView(b) { const x = (b[0] + b[2]) / 2 - this.pos.x, z = -(b[1] + b[3]) / 2 - this.pos.z, r = (b[2] - b[0]) * .75, l = Math.hypot(x, z); if (l < r * 1.3) return true; const h = Math.hypot(this.dir.x, this.dir.z); if (h < .35) return true; const a = Math.acos(Math.max(-1, Math.min(1, (x * this.dir.x + z * this.dir.z) / (l * h)))); return a < this.half2 + Math.asin(Math.min(1, r / l)); }
  /** coarse tiles that are needed for a picture without holes */
  coarse() { let d = 0, t = 0; if (!this.man) return { done: 0, total: 1 }; for (const s of this.regions.values()) if (s.top.d < 1e9 && (s.top.rec || s.node.rec) && this.inView(s.top.box)) { t++; if (s.top.st === 2 || s.node.st === 2) d++; } for (const n of this.farN.values()) if (this.inView(n.box)) { t++; if (n.st === 2) d++; } return { done: d, total: Math.max(t, 1) }; }
  /** Somebody stands in a place that has no full detail yet: ask the builder to take it next (public page only; the request carries nothing but the cell name). */
  ask(now) {
    if (location.protocol !== 'https:' || now - (this.asked ||= { t: 0, c: new Set() }).t < 4000 || this.asked.c.size > 30) return; this.asked.t = now;
    let best = null; for (const n of this.wanted || []) if (n.type === 'L' && n.q === 0 && n.st === 2 && n.d < 60 && !this.asked.c.has(n.key) && (!best || n.d < best.d)) best = n;
    if (best) { this.asked.c.add(best.key); fetch('./want/' + best.key, { cache: 'no-store' }).catch(() => {}); }
  }
  unwant(n) { n.want = false; for (const c of n.kids) if (c.want || c.st === 1) this.unwant(c); }
  load(n, pr) {
    const rec = n.rec, m = { url: this.base + rec[0], uv: this.uvq, half: this.half && n.type !== 'B' && n.type !== 'G' }; n.job = m; if (!n.st) n.st = 1; n.stale = false; this.loadingN.add(n);
    this.L.get(m, () => pr(n)).then(h => { this.inbox.push({ n, h, rec, m }); }, e => { n.job = null; this.loadingN.delete(n); if (n.st === 1) n.st = 0; else if (n.st === 2) n.stale = true; if (e.message !== 'abort') { n.fails++; n.wait = performance.now() + 1500 * 2 ** Math.min(n.fails, 5); console.warn('tile', rec[0], e.message); } });
  }
  install() { // a limited amount of graphics upload per frame
    let left = this.busyStart ? 12e6 : 3.2e6; const t0 = performance.now(); this.inbox.sort((a, b) => a.n.d - b.n.d); while (this.inbox.length && left > 0 && performance.now() - t0 < 5) { const { n, h, rec } = this.inbox.shift(); n.job = null; this.loadingN.delete(n); if (!n.want && n.st !== 2) { n.st = 0; this.freeImages(h); continue; } left -= rec[3] || 1e5; this.attach(n, h, rec); }
  }
  freeImages(h) { for (const k in h.img || {}) h.img[k].bitmap?.close(); }
  attach(n, h, rec) {
    const g = new THREE.Group(), M = []; g.name = n.key; g.matrixAutoUpdate = false; const tex = {}; let bytes = 0, near = n.type === 'B' || n.type === 'G';
    for (const k in h.img || {}) { const i = h.img[k]; tex[k] = this.uber.texture(i, true, near ? 4 : n.type === 'L' ? this.mats.aniso : 4); this.r.initTexture(tex[k]); bytes += i.mips ? i.mips.reduce((a, m) => a + (m.data?.length || 0), 0) || i.w * i.h * (i.mode === 1 ? .67 : 1.33) : i.w * i.h * 5.33; }
    for (const q of h.m) {
      const geo = new THREE.BufferGeometry(), far = q.k[0] === 'f', own = q.k[0] === 'm'; geo.setAttribute('position', up4(q.p, 4)); geo.setAttribute('normal', new THREE.BufferAttribute(q.nor, 4, true)); geo.setAttribute('uv', new THREE.BufferAttribute(q.t, 2, far)); geo.setAttribute('color', new THREE.BufferAttribute(q.c, 4, true)); geo.setIndex(new THREE.BufferAttribute(q.x, 1)); bytes += q.p.byteLength + q.nor.byteLength + q.t.byteLength + q.c.byteLength + q.x.byteLength;
      const s = h.s, lo = h.lo, hi = h.hi, e = [(hi[0] - lo[0]) / s, (hi[1] - lo[1]) / s, (hi[2] - lo[2]) / s]; geo.boundingBox = new THREE.Box3(new THREE.Vector3(), new THREE.Vector3(...e)); geo.boundingSphere = geo.boundingBox.getBoundingSphere(new THREE.Sphere());
      const map = q.k === 'fa' ? tex.a : q.k === 'fg' ? tex.g : null, base = far ? this.uber.far(q.k, map, false) : own ? this.uber.own(q.k.slice(2), '') : this.uber.near(q.k), mesh = new THREE.Mesh(geo, base); mesh.matrixAutoUpdate = false; mesh.matrix.makeScale(s, s, s).setPosition(...h.o); mesh.userData = { q, base, fade: null, far, map, ranges: q.g, ground: q.k === 'fg' || n.type === 'G' }; mesh.castShadow = !mesh.userData.ground && (near || n.type === 'L'); mesh.receiveShadow = true; if (q.k === 'c') mesh.customDepthMaterial = this.uber.depthCut; mesh.name = q.k; g.add(mesh); M.push(mesh);
    }
    const o = { g, meshes: M, bytes, tex, sig: '' }; if (n.cur) { this.drop(n.ghost); n.ghost = n.cur; n.x = 0; } else { n.x = 1; } n.cur = o; if (n.st !== 2) { n.st = 2; n.f = 0; } n.shown = rec[0]; if (n.rec && n.rec[0] !== rec[0]) n.stale = true; this.mem += bytes; this.root.add(g); g.updateMatrixWorld(true); this.live.add(n); this.trees.attach(n, h.trees); n.dirty = true;
  }
  drop(o) { if (!o) return; this.root.remove(o.g); for (const m of o.meshes) { m.geometry.dispose(); if (m.userData.far) m.userData.base.dispose(); m.userData.fade?.dispose(); } for (const k in o.tex) o.tex[k].dispose(); this.mem -= o.bytes; }
  unload(n) { this.drop(n.cur); this.drop(n.ghost); n.cur = n.ghost = null; n.st = 0; n.f = 0; n.eff = 0; n.stale = false; this.live.delete(n); this.trees.detach(n); }
  evict(now) {
    const over = this.mem > this.budget, soft = this.mem > this.budget * .7; if (!soft) { if (this.auto < 1) this.auto = Math.min(1, this.auto + .01); return; } const L = [...this.live].filter(n => !n.want && n.eff <= 0 && now - n.used > (over ? 500 : 15000)).sort((a, b) => a.used - b.used);
    for (const n of L) { if (this.mem < this.budget * .65) break; this.unload(n); } if (this.mem > this.budget) this.auto = Math.max(.35, this.auto * .97);
  }
  fade(dt) { // f: how much of a tile has taken over from its parent, eff: limited by the parents' own state
    const step = this.mats.reducedMotion ? 1 : dt / FADE, go = (n, up) => {
      const on = n.st === 2 && n.want && n.cur; n.f = Math.min(1, Math.max(0, n.f + (on ? step : -step))); if (n.st !== 2) n.f = 0; const e = !n.rec ? up : n.parent ? Math.min(n.f, up) : n.f; if (e !== n.eff) { n.eff = e; n.dirty = true; if (n.parent) n.parent.dirty = true; if ((n.type === 'B' || n.type === 'L') && (e === 1 || e === 0)) this.changed = true; }
      if (n.ghost) { n.x = Math.min(1, n.x + step); n.dirty = true; if (n.x >= 1) { this.drop(n.ghost); n.ghost = null; this.changed = true; } } for (const c of n.kids) if (c.st === 2 || c.eff > 0 || c.want) go(c, e); if (n.dirty && n.cur) { n.dirty = false; this.ranges(n); } };
    for (const s of this.regions.values()) if (s.top.want || s.top.st === 2) go(s.top, 1); for (const n of this.farN.values()) if (n.st === 2) go(n, 1);
  }
  ranges(n) { // which index ranges of the tile are drawn, and with which material
    const eff = n.eff, kid = []; for (const c of n.kids) kid[c.kid] = c.eff; const set = (o, lo0, hi0) => {
      for (const m of o.meshes) {
        const u = m.userData, G = m.geometry; let st = false, fd = false; G.clearGroups(); const add = (s, c, i) => { const l = G.groups[G.groups.length - 1]; if (l && l.materialIndex === i && l.start + l.count === s) l.count += c; else G.addGroup(s, c, i); };
        for (const [k, s, c] of u.far ? u.ranges : [[0, 0, u.q.i]]) { const lo = Math.max(lo0, u.far ? kid[k] || 0 : 0), hi = Math.min(hi0, eff); if (hi <= lo) continue; if (lo <= 0 && hi >= 1) { add(s, c, 0); st = true; } else { add(s, c, 1); fd = true; } }
        m.visible = st || fd; if (!m.visible) continue;
        if (fd) { if (!u.fade) { u.fade = u.far ? this.uber.far(u.q.k, u.map, true) : u.q.k[0] === 'm' ? u.base : this.uber.near(u.q.k, 'near'); } const f = u.fade.userData; if (f.uFade) f.uFade.value = Math.min(hi0, eff); if (f.uHide) for (let i = 0; i < 25; i++) f.uHide.value[i] = Math.max(lo0, kid[i] || 0); }
        m.material = fd ? [u.base, u.fade] : u.base; if (!fd) { G.clearGroups(); if (this.partial(u, kid)) { this.regroup(G, u, kid); m.material = u.one ||= [u.base]; } }          // three.js looks at the groups only when the material is a list
      } };
    if (n.ghost) { set(n.cur, 0, n.x); set(n.ghost, n.x, 1); } else set(n.cur, 0, 1);
  }
  partial(u, kid) { return u.far && u.ranges.some(([k]) => kid[k] > 0); }
  regroup(G, u, kid) { for (const [k, s, c] of u.ranges) if (!(kid[k] > 0)) { const l = G.groups[G.groups.length - 1]; if (l && l.start + l.count === s) l.count += c; else G.addGroup(s, c, 0); } }
  // ------------------------------------------------------------ instanced objects: level chosen per object
  placeProps() {
    const moved = this.pp ? this.pp.distanceTo(this.pos) : 1e9; if (!this.propsDirty && moved < 2.5 && !(this.frame % 40 === 1)) return; const t = performance.now(); if (t - (this.ptime || 0) < (this.propsDirty ? 120 : 90)) return; this.ptime = t; this.propsDirty = false; (this.pp ||= new THREE.Vector3()).copy(this.pos);
    const k = Math.min(1.2, this.k), x = this.pos.x, y = -this.pos.z, z = this.pos.y, B = new Map(), near = [], kinds = new Set(), cr = 760 * k, pad = 6 + Math.min(60, this.vel.length() * .25);
    for (const s of this.regions.values()) { if (s.v < 0) continue; for (const a of s.kids.values()) { if (this.dist(a.box) > cr) continue; for (const n of a.cells.values()) { if (!n.irec || this.dist(n.box) > cr) continue; near.push(n); if (!n.inst) { this.wantInst(n); continue; } for (const [name, q] of n.inst) { const p = this.props.get(name); if (!p) continue; const L = p.lod || PROP, imp = this.trees.has(name), far = imp ? this.trees.near.get(name) || 0 : 0; if (imp) kinds.add(name); for (let i = 0; i < q.length; i += 5) { const dx = q[i] - x, dy = q[i + 1] - y, dz = q[i + 2] - z, d = Math.sqrt(dx * dx + dy * dy + dz * dz); let lo = 0; for (let l = 0; l < (imp ? 2 : 3); l++) { const hi = imp ? Math.min(L[l] * k, far) : L[l] * k; if (d > lo * .93 - pad && d < hi * 1.07 + pad && p.files[l]) { const key = name + '|' + l; let b = B.get(key); if (!b) B.set(key, b = { p, l, lo, hi, a: [] }); b.a.push(q, i); } lo = hi; } } } } } }
    // real tree models replace their pictures only where everything needed is loaded
    let cap = 1e4; for (const n of near) if (!n.inst) cap = Math.min(cap, Math.max(0, this.dist(n.box) - 2)); for (const name of kinds) { const p = this.props.get(name), ok = p && [0, 1].every(l => !p.files[l] || this.proto(p.files[l][0]).parts); if (this.trees.reach(name, ok ? Math.min((p.lod || PROP)[1] * k, cap) : 0)) this.propsDirty = true; }
    for (const [key, b] of B) this.pool(key, b); for (const [key, P] of this.pools) if (!B.has(key)) { for (const m of P.im) m.count = 0, m.visible = false; if (t - P.used > 40000) { for (const m of P.im) { this.root.remove(m); m.dispose(); } this.pools.delete(key); } } const sg = [...B].filter(([, b]) => b.l < 2).reduce((a, [, b]) => a + b.a.length, B.size * 1e5); if (Math.abs(sg - (this.psig || 0)) > 40) { this.psig = sg; this.changed = true; }
  }
  wantInst(n) { if (n.iload) return; n.iload = true; const f = n.irec; this.L.get({ url: this.base + f }, () => 4 + this.dist(n.box) / 400 + (this.inView(n.box) ? 0 : 10)).then(h => { if (n.irec === f) { n.inst = this.instances(h); this.propsDirty = this.lampsDirty = true; } }, () => { n.iload = false; }); }
  instances(h) { const o = [], [x0, y0] = h.at; for (const [n, L] of Object.entries(h.inst)) { const q = new Float32Array(L); for (let i = 0; i < q.length; i += 5) { q[i] += x0; q[i + 1] += y0; } o.push([n, q]); } return o; }
  proto(file) { return (this.protos ||= new Map()).get(file) || (() => { const p = { parts: null }; this.protos.set(file, p); this.L.get({ url: this.base + file, uv: this.uvq }, 4.2).then(h => { const e = (a, b) => Math.abs(a) > Math.abs(b) ? a : b; p.head = [e(h.lo[0], h.hi[0]) * .85, -e(h.lo[2], h.hi[2]) * .85, h.hi[1]]; this.lampsDirty = true; p.parts = h.m.map(q => { const g = new THREE.BufferGeometry(); g.setAttribute('position', up4(q.p, 4)); g.setAttribute('normal', new THREE.BufferAttribute(q.nor, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(q.t, 2)); g.setAttribute('color', new THREE.BufferAttribute(q.c, 4, true)); g.setIndex(new THREE.BufferAttribute(q.x, 1)); return { g, k: q.k, m: I4.clone().makeScale(h.s, h.s, h.s).setPosition(...h.o) }; }); this.propsDirty = true; }, () => { this.protos.delete(file); }); return p; })(); }
  pool(key, b) {
    const n = b.a.length / 2, file = b.p.files[b.l][0], pr = this.proto(file); if (!pr.parts) return; let P = this.pools.get(key); const now = performance.now();
    if (P && (P.cap < n || P.file !== file)) { for (const m of P.im) { this.root.remove(m); m.dispose(); } P = null; }
    if (!P) { P = { file, cap: Math.ceil(Math.max(n * 1.4, 8)), im: [] }; for (const q of pr.parts) { const g = new THREE.BufferGeometry(); for (const a in q.g.attributes) g.setAttribute(a, q.g.attributes[a]); g.setIndex(q.g.index); g.setAttribute('aLod', new THREE.InstancedBufferAttribute(new Float32Array([b.lo, b.hi]), 2, false, 1e7)); const m = new THREE.InstancedMesh(g, q.k[0] === 'm' ? this.uber.own(q.k.slice(2), 'lod') : this.uber.near(q.k, 'lod'), P.cap); m.frustumCulled = false; m.castShadow = b.l < 2; m.receiveShadow = true; m.userData.m = q.m; m.name = q.k[0] === 'm' ? q.k.slice(2) : 'prop'; m.matrixAutoUpdate = false; if (q.k === 'c') m.customDepthMaterial = this.uber.depthCut; this.root.add(m); m.updateMatrixWorld(true); P.im.push(m); } this.pools.set(key, P); }
    P.used = now; const A = P.im[0].instanceMatrix.array; let o = 0;
    for (let k = 0; k < b.a.length; k += 2) { const q = b.a[k], i = b.a[k + 1], r = q[i + 3] * Math.PI / 180, s = q[i + 4], c = Math.cos(r) * s, d = Math.sin(r) * s; A[o] = c; A[o + 1] = 0; A[o + 2] = -d; A[o + 3] = 0; A[o + 4] = 0; A[o + 5] = s; A[o + 6] = 0; A[o + 7] = 0; A[o + 8] = d; A[o + 9] = 0; A[o + 10] = c; A[o + 11] = 0; A[o + 12] = q[i]; A[o + 13] = q[i + 2]; A[o + 14] = -q[i + 1]; A[o + 15] = 1; o += 16; }
    for (const m of P.im) { if (m !== P.im[0]) m.instanceMatrix.array.set(A.subarray(0, o)); this.local(m, o); m.count = n; m.visible = true; m.instanceMatrix.clearUpdateRanges(); m.instanceMatrix.addUpdateRange(0, o); m.instanceMatrix.needsUpdate = true; m.geometry.attributes.aLod.array.set([b.lo, b.hi]); m.geometry.attributes.aLod.needsUpdate = true; }
  }
  local(m) { if (m.userData.ok) return; m.userData.ok = true; const s = m.userData.m.elements, g = m.geometry, p = g.attributes.position, f = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { f[3 * i] = p.array[4 * i] * s[0] + s[12]; f[3 * i + 1] = p.array[4 * i + 1] * s[0] + s[13]; f[3 * i + 2] = p.array[4 * i + 2] * s[0] + s[14]; } g.setAttribute('position', new THREE.BufferAttribute(f, 3)); }
  /** street lamps within r metres: flat list x, y, z of the lamp heads */
  lamps(x, y, r) {
    const o = []; this.lampsDirty = false; for (const s of this.regions.values()) for (const a of s.kids.values()) for (const n of a.cells.values()) { const b = n.box; if (!n.irec || b[2] < x - r || b[0] > x + r || b[3] < y - r || b[1] > y + r) continue; if (!n.inst) { this.wantInst(n); continue; }
      for (const [name, q] of n.inst) if (name.startsWith('lights/lamp')) { const p = this.props.get(name), h = p && this.proto((p.files[1] || p.files[0])[0]); if (!h?.head) continue; const [hx, hy, hz] = h.head; for (let i = 0; i < q.length; i += 5) { const t = q[i + 3] * Math.PI / 180, c = Math.cos(t) * q[i + 4], d = Math.sin(t) * q[i + 4]; o.push(q[i] + hx * c - hy * d, q[i + 1] + hx * d + hy * c, q[i + 2] + hz * q[i + 4]); } } } return o;
  }
  // ------------------------------------------------------------ picking
  pick(rc) {
    const T = [], b = new THREE.Box3(), v = new THREE.Vector3(); for (const n of this.live) if (n.eff > 0 && n.cur && n.type !== 'R' && n.type !== 'Q' && n.type !== 'F') for (const m of n.cur.meshes) if (m.visible && rc.ray.intersectBox(b.copy(m.geometry.boundingBox).applyMatrix4(m.matrix), v)) T.push(m); const h = rc.intersectObjects(T, false)[0]; return h || null;
  }
}
