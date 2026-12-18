// What people and cars stand on and bump into. Loads terrain, surface classes, bridges, underpasses, passages, walls, posts and outlines per 2 km region.
// Coordinates: x east, y north, z up. Works with city/rI_J/* or, if city/index.json does not exist, with the single sample in data/*.
const CELL = 16, KERB = .13, OFF = { pavement: .13, path_paved: .13, cycleway: .13, steps: .13, flowerbed: .06, grass: .06, yard: .06, wood: .06, path_unpaved: .02, pitch: .06, playground: .06, water: -.6 };
// grip, rolling resistance, roughness (m), wave length of the roughness (m)
export const SURF = { asphalt: [1, .013, .0012, 1.1], concrete: [.95, .014, .0016, 1.4], cobble: [.82, .02, .006, .42], tram: [.86, .016, .004, .8], paving: [.9, .018, .004, .5], gravel: [.62, .04, .008, .7], dirt: [.56, .05, .016, 1.6], grass: [.52, .07, .014, 1.3], water: [.3, .5, 0, 1] };
const CLASS = { building: 'concrete', cut: 'asphalt', carriageway: 'asphalt', tram_bed: 'tram', water: 'water', steps: 'paving', cycleway: 'asphalt', pavement: 'paving', path_paved: 'paving', path_unpaved: 'gravel', parking: 'asphalt', pitch: 'grass', playground: 'grass', flowerbed: 'dirt', wood: 'dirt', grass: 'grass', bare: 'dirt', industrial: 'concrete', yard: 'dirt', none: 'grass' };
const inside = (R, x, y) => { let c = false; for (let i = 0, j = R.length - 1; i < R.length; j = i++) if (R[i][1] > y !== R[j][1] > y && x < (R[j][0] - R[i][0]) * (y - R[i][1]) / (R[j][1] - R[i][1]) + R[i][0]) c = !c; return c; };
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;

class Region {
  constructor(name, url) { this.name = name; this.url = url; this.state = 0; this.ctl = new AbortController(); }
  async load() {
    this.state = 1; const g = (f, t) => fetch(this.url + f, { signal: this.ctl.signal }).then(r => { if (!r.ok) throw new Error(f + ' ' + r.status); return r[t](); });
    const [lite, zb, sb, dr] = await Promise.all([g('lite.json', 'json'), g('terrain.f32', 'arrayBuffer'), g('surf.bin', 'arrayBuffer').catch(() => null), g('drive.json', 'json').catch(() => ({ decks: [], holes: [], walls: [], posts: [], roads: [] }))]);
    this.lite = lite; const T = this.T = lite.terrain; this.Z = new Float32Array(zb); this.S = lite.surf || { cols: 0, rows: 0, step: 1, x0: 0, y0: 0, classes: ['none'] }; this.A = sb ? new Uint8Array(sb) : null;
    this.off = new Float32Array(32); this.kind = []; (this.S.classes || []).forEach((c, i) => { this.off[i] = OFF[c] || 0; this.kind[i] = CLASS[c] || 'asphalt'; }); this.cut = (this.S.classes || []).indexOf('cut'); this.road = (this.S.classes || []).indexOf('carriageway');
    this.x0 = T.x0; this.y0 = T.y0; this.x1 = T.x0 + (T.cols - 1) * T.step; this.y1 = T.y0 + (T.rows - 1) * T.step; this.B = lite.buildings || []; this.roads = dr.roads || [];
    this.grid = new Map(); await null; this.index(dr); this.state = 2;
  }
  cell(x, y) { return (Math.floor(x / CELL) + 4096) * 8192 + Math.floor(y / CELL) + 4096; }
  put(kind, v, x0, y0, x1, y1) { for (let i = Math.floor(x0 / CELL); i <= Math.floor(x1 / CELL); i++) for (let j = Math.floor(y0 / CELL); j <= Math.floor(y1 / CELL); j++) { const k = (i + 4096) * 8192 + j + 4096; let c = this.grid.get(k); if (!c) this.grid.set(k, c = { d: [], u: [], s: [], p: [], b: [], r: [], pass: [] }); c[kind].push(v); } }
  z(x, y) { const T = this.T, u = clamp((x - T.x0) / T.step, 0, T.cols - 1.0001), v = clamp((y - T.y0) / T.step, 0, T.rows - 1.0001), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * T.cols + i, Z = this.Z; return (Z[k] * (1 - a) + Z[k + 1] * a) * (1 - b) + (Z[k + T.cols] * (1 - a) + Z[k + T.cols + 1] * a) * b; }
  index(dr) {
    const P = [], byB = new Map(), D = (dr.decks || []).filter(d => d.kind === 'bridge'), alone = (d, q) => !D.some(o => o !== d && [o.pts[0], o.pts[o.pts.length - 1]].some(e => Math.hypot(e[0] - q[0], e[1] - q[1]) < 1.5) || o !== d && o.pts.some((a, i) => { const b = o.pts[i + 1]; if (!b) return false; const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, u = clamp(((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / l, 0, l); return Math.hypot(q[0] - a[0] - (b[0] - a[0]) / l * u, q[1] - a[1] - (b[1] - a[1]) / l * u) < o.w / 2 + 1; }));      // true end of a deck: no other deck goes on there
    for (const d of dr.decks || []) {
      const p = d.pts, kl = d.k ? d.k[0] : 0, kr = d.k ? d.k[1] : 0;
      for (let i = 0; i < p.length - 1; i++) {
        const [ax, ay, az] = p[i], [bx, by, bz] = p[i + 1], L = Math.hypot(bx - ax, by - ay); if (L < .01) continue; const e = d.kind === 'passage' ? 0 : .25;
        const turn = k => { const a = Math.atan2(p[k][1] - p[k - 1][1], p[k][0] - p[k - 1][0]), b = Math.atan2(p[k + 1][1] - p[k][1], p[k + 1][0] - p[k][0]), t = Math.abs(Math.atan2(Math.sin(b - a), Math.cos(b - a))); return Math.min(1.5, (d.w / 2 + Math.max(kl, kr)) * Math.tan(Math.min(1.2, t) / 2)); };      // closes the wedge on the outer side of a bend
        const s = { id: d.id, kind: d.kind, ax, ay, az, dx: (bx - ax) / L, dy: (by - ay) / L, L, gz: (bz - az) / L, w: d.w / 2, kl, kr, e0: i ? .05 + turn(i) : e, e1: i < p.length - 2 ? .05 + turn(i + 1) : e, f: !i && d.kind === 'bridge' && alone(d, p[0]), t: i === p.length - 2 && d.kind === 'bridge' && alone(d, p[p.length - 1]), top: d.c ?? 99, b: d.b, car: d.car !== 0 }, m = d.w / 2 + Math.max(kl, kr) + (d.kind === 'underpass' ? 7 : .5);
        this.put(d.kind === 'underpass' ? 'u' : d.kind === 'passage' ? 'pass' : 'd', s, Math.min(ax, bx) - m, Math.min(ay, by) - m, Math.max(ax, bx) + m, Math.max(ay, by) + m); if (d.b) { let q = byB.get(d.b); if (!q) byB.set(d.b, q = []); q.push(s); }
      }
    }
    for (const w of dr.walls || []) { const L = Math.hypot(w[2] - w[0], w[3] - w[1]); if (L < .02) continue; const s = { ax: w[0], ay: w[1], dx: (w[2] - w[0]) / L, dy: (w[3] - w[1]) / L, L, z0: w[5] - .4, z1: w[5] + w[4], one: 0, t: 'wall' }; this.put('s', s, Math.min(w[0], w[2]) - 1, Math.min(w[1], w[3]) - 1, Math.max(w[0], w[2]) + 1, Math.max(w[1], w[3]) + 1); }
    for (const [x, y, rot, hl, hw, z, h] of dr.cars || []) {                     // parked vehicles: four outward walls
      const a = rot * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), P = [[-hl, -hw], [hl, -hw], [hl, hw], [-hl, hw]].map(([u, v]) => [x + u * c - v * s, y + u * s + v * c]), m = hl + 1;
      P.forEach((p, i) => { const q = P[(i + 1) % 4], L = Math.hypot(q[0] - p[0], q[1] - p[1]); this.put('s', { ax: p[0], ay: p[1], dx: (q[0] - p[0]) / L, dy: (q[1] - p[1]) / L, L, z0: z - .1, z1: z + h, one: 1, t: 'car' }, x - m, y - m, x + m, y + m); });
    }
    for (const q of dr.posts || []) { const g = this.z(q[0], q[1]), s = { x: q[0], y: q[1], r: q[2], z0: g - 1.2, z1: q[3] ?? g + 4.5 }; this.put('p', s, q[0] - 1, q[1] - 1, q[0] + 1, q[1] + 1); }
    this.byId = new Map(); const wall = (b, ps, s) => { let w = this.byId.get(b.id); if (!w) this.byId.set(b.id, w = { n: ps ? ps.length : 0, s: [] }); w.s.push(s); return s; };
    const open = new Set(dr.open || []);                       // canopies on posts: one drives under them
    for (const b of this.B) {
      if (open.has(b.id)) b.m = Math.max(2.7, b.h - .5);
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, a = 0; const R = b.r; R.forEach((p, i) => { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); const q = R[(i + 1) % R.length]; a += p[0] * q[1] - q[0] * p[1]; });
      b.z = this.z((x0 + x1) / 2, (y0 + y1) / 2); b.z0 = b.m ? b.z + b.m : b.z - 2.5; this.put('b', b, x0, y0, x1, y1); const s = a > 0 ? 1 : -1, ps = byB.get(b.id); if (b.m > 2.6) continue;
      for (let i = 0; i < R.length; i++) {
        const p = R[i], q = R[(i + 1) % R.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]); if (L < .03) continue; const dx = (q[0] - p[0]) / L, dy = (q[1] - p[1]) / L; let iv = [[0, L]];
        for (const t of ps || []) {                       // the opening of a passage is no wall: cut the strip out of the edge
          let u0 = 0, u1 = L; const cl = (o, d, lo, hi) => { if (Math.abs(d) < 1e-6) { if (o < lo || o > hi) u1 = -1; return; } let a = (lo - o) / d, b = (hi - o) / d; if (a > b) [a, b] = [b, a]; u0 = Math.max(u0, a); u1 = Math.min(u1, b); }, ox = p[0] - t.ax, oy = p[1] - t.ay;
          cl(ox * t.dx + oy * t.dy, dx * t.dx + dy * t.dy, -.6 - t.w, t.L + .6 + t.w); cl(-ox * t.dy + oy * t.dx, -dx * t.dy + dy * t.dx, -t.w, t.w); if (u1 - u0 > .05) iv = iv.flatMap(([a, b]) => u1 <= a || u0 >= b ? [[a, b]] : [[a, u0], [u1, b]].filter(v => v[1] - v[0] > .05));
        }
        for (const [a, b_] of iv) this.put('s', wall(b, ps, { ax: p[0] + dx * a, ay: p[1] + dy * a, dx, dy, L: b_ - a, z0: b.z0, z1: b.z + b.h, one: s, t: b.id }), Math.min(p[0], q[0]) - .6, Math.min(p[1], q[1]) - .6, Math.max(p[0], q[0]) + .6, Math.max(p[1], q[1]) + .6);
      }
    }
    this.roads.forEach((r, n) => { for (let i = 0; i + 3 < r.p.length; i += 2) { const ax = r.p[i], ay = r.p[i + 1], bx = r.p[i + 2], by = r.p[i + 3], L = Math.hypot(bx - ax, by - ay); if (L > .05) this.put('r', { ax, ay, dx: (bx - ax) / L, dy: (by - ay) / L, L, r }, Math.min(ax, bx) - 8, Math.min(ay, by) - 8, Math.max(ax, bx) + 8, Math.max(ay, by) + 8); } });
  }
}

/** Offset to the right (metres) of the lane to drive in, for direction dir (+1 along the line): the one next to the middle of the road. */
export function laneOffset(r, dir) { if (!r.a) { const w = r.w; return r.o ? (w > 5.6 ? w / 4 : 0) : w >= 4.6 ? w / 4 : 0; } let b = null; for (const [o, d] of r.a) if (d === dir || r.o) { const v = -o * dir; if (b === null || (r.o ? v > b : v < b)) b = v; } return b ?? 0; }
export class Ground {
  constructor(base = '/') { this.base = base; this.regions = new Map(); this.list = []; this.index = null; this.sample = false; this.tmp = { z: 0, nx: 0, ny: 0, nz: 1, surf: 'asphalt', deck: null, sx: 0, sy: 0 }; this.boot = this.init(); this.err = new Map(); }
  async init() {
    try { const r = await fetch(`${this.base}city/index.json`); if (!r.ok) throw 0; const j = await r.json(); this.index = j.regions || j; if (!Object.keys(this.index).length) throw 0; } catch { this.sample = true; const R = new Region('sample', this.base + 'data/'); this.regions.set('sample', R); await this.start(R); }
  }
  async start(R) { try { await R.load(); this.list = [...this.regions.values()].filter(r => r.state === 2); this.twins(); } catch (e) { if (e.name !== 'AbortError') { console.warn('ground', R.name, e.message); this.err.set(R.name, performance.now() + 15000); } this.regions.delete(R.name); } }
  /** Call it every frame or so: loads what is near, forgets what is far. The returned promise resolves when everything near is ready. */
  near(x, y, r = 450) {
    this.px = x; this.py = y; if (this.sample) return this.boot; if (!this.index) return this.boot.then(() => this.near(x, y, r)); const I = v => Math.floor((v + 1800) / 2000), J = v => Math.floor((v + 1600) / 2000);
    for (let i = I(x - r); i <= I(x + r); i++) for (let j = J(y - r); j <= J(y + r); j++) { const n = `r${i}_${j}`; if (this.index[n] && !this.regions.has(n) && !(this.err.get(n) > performance.now())) { const v = this.index[n].v ?? this.index[n].version, R = new Region(n, `${this.base}city/${n}/`); this.regions.set(n, R); this.wait = Promise.all([this.wait, this.start(R)]); } }
    for (const [n, R] of this.regions) if (R.state === 2) { const d = Math.max(R.x0 - x, x - R.x1, R.y0 - y, y - R.y1); if (d > r + 900) { this.regions.delete(n); this.list = this.list.filter(q => q !== R); this.twins(); } }
    return this.wait;
  }
  /** The regions overlap by 300 m: the one in which the point lies deepest counts, at the very rim the surface map has no values. */
  region(x, y) { let b = null, m = 0; for (const R of this.list) { const d = Math.min(x - R.x0, R.x1 - x, y - R.y0, R.y1 - y); if (d > m) { m = d; b = R; } } return b; }
  ready(x, y) { return !!this.region(x, y); }
  each(x, y, kind, f) { for (const R of this.list) { if (x < R.x0 - 60 || x > R.x1 + 60 || y < R.y0 - 60 || y > R.y1 + 60) continue; const c = R.grid.get(R.cell(x, y)); if (c) for (const s of c[kind]) if (!s.off) f(s, R); } }
  /** Buildings near a border are in both regions, but their passages only in one: the walls with the most openings count, the double is switched off. */
  twins() { const M = new Map(); for (const R of this.list) for (const [id, w] of R.byId || []) { const o = M.get(id), off = (w, v) => { for (const s of w.s) s.off = v; }; off(w, false); if (!o) M.set(id, w); else if (w.n > o.n) { off(o, true); M.set(id, w); } else off(w, true); } }
  /** Surface below a wheel or foot: the highest one that is not more than `up` above zNow. Returns a shared object {z, sx, sy (slopes), surf, deck}. */
  surface(x, y, zNow = 1e9, up = .7, out = this.tmp) {
    let R = this.region(x, y), side = -1e9, sideD = null, best = -1e9, low = 1e9, lowS = 'asphalt', lowD = null; out.deck = null; out.surf = 'asphalt'; out.sx = out.sy = 0; const lim = zNow + up, take = (z, surf, deck, sx, sy) => { if (z <= lim && z > best) { best = z; out.surf = surf; out.deck = deck; out.sx = sx; out.sy = sy; } if (z < low) { low = z; lowS = surf; lowD = deck; } };
    if (R) {
      const S = R.S; let h = 0, c = 0;
      if (R.A) { const u = (x - S.x0) / S.step - .5, v = (y - S.y0) / S.step - .5, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, q = (i, j) => i < 0 || j < 0 || i >= S.cols || j >= S.rows ? 0 : R.A[j * S.cols + i]; c = q(Math.round(u), Math.round(v)); h = (R.off[q(i, j)] * (1 - a) + R.off[q(i + 1, j)] * a) * (1 - b) + (R.off[q(i, j + 1)] * (1 - a) + R.off[q(i + 1, j + 1)] * a) * b; }
      if (c !== R.cut || !R.A) { const z = R.z(x, y), e = .6; take(z + h, R.kind[c] || 'asphalt', null, (R.z(x + e, y) - R.z(x - e, y)) / (2 * e), (R.z(x, y + e) - R.z(x, y - e)) / (2 * e)); if (c === R.road && out.deck === null) { const s = this.roadSurf(x, y); if (s) out.surf = s; } }
    }
    this.each(x, y, 'd', s => { const u = (x - s.ax) * s.dx + (y - s.ay) * s.dy; if (u < -s.e0 || u > s.L + s.e1) return; const o = -(x - s.ax) * s.dy + (y - s.ay) * s.dx, a = Math.abs(o), k = o > 0 ? s.kl : s.kr; if (a > s.w + k) { const z = s.az + s.gz * u; if (a < s.w + k + 2.2 && z - zNow < .3 && z - zNow > -.8 && z > side) { side = z; sideD = s; } return; } if (a <= s.w && s.car && out.deck === null && best > s.az + s.gz * u && best < s.az + s.gz * u + .45) best = -1e9;      // a tuft of the bank must not stick out of the roadway
      let zd = s.az + s.gz * u; const up_ = zd - best; if (s.car && up_ > .03 && up_ < .4 && out.deck === null) zd = best + .001 + up_ * clamp(Math.min(k < .3 ? (s.w + k - a) / 1.4 : 1, (s.f ? u + s.e0 : 9) / 5, (s.t ? s.L + s.e1 - u : 9) / 5), 0, 1);      // the rim of a deck a hand above the street beside it is a ramp, not a kerb
      take(zd + (k > .25 ? KERB * clamp((a - s.w) / .12, 0, 1) : 0), a > s.w ? 'paving' : 'asphalt', s, s.gz * s.dx, s.gz * s.dy); });
    let n = 0, d = 0, gx = 0, gy = 0, hit = null; const M = this.um ||= new Map(); M.clear();       // underpass floors blend where ramps run side by side (same rule as ks/roads.py floor_z)
    this.each(x, y, 'u', s => { const u = (x - s.ax) * s.dx + (y - s.ay) * s.dy, uc = clamp(u, 0, s.L), o = Math.hypot(x - s.ax - s.dx * uc, y - s.ay - s.dy * uc), m = M.get(s.id); if (!m || o < m.o) M.set(s.id, { o, z: s.az + s.gz * uc, s, on: o <= s.w + .03 && u > -.6 && u < s.L + .6 }); });
    for (const m of M.values()) { const w = 1 / (m.o / Math.max(.5, m.s.w - .6) + .12) ** 5; n += w * m.z; gx += w * m.s.gz * m.s.dx; gy += w * m.s.gz * m.s.dy; d += w; if (m.on) hit = m.s; } if (hit) { const z = n / d; if (Math.abs(zNow - z) < 1.1) best = -1e9; take(z, 'asphalt', hit, gx / d, gy / d); }      // on the ramp the floor wins over the ground beside it
    if (side > -1e8 && best < side - .35) take(side, 'paving', sideD, sideD.gz * sideD.dx, sideD.gz * sideD.dy);      // a wheel just beside a bridge deck where a street joins it: there is no railing, so carry it instead of letting the car drop onto the road below
    if (R && best < -1e8) {                                                                                           // the opening in the ground starts a few cm before the ramp floor does: take the nearer of the two
      let z = R.z(x, y), o = 2; for (const m of M.values()) if (m.o < m.s.w + o) { o = Math.max(0, m.o - m.s.w); if (Math.abs(m.z - zNow) < Math.abs(z - zNow)) z = m.z; }
      if (Math.abs(z - zNow) < 1.5) take(Math.min(z, lim), 'asphalt', null, 0, 0);
    }
    if (!R && best < -1e8 && low > 1e8) { const z = this.terrain(x, y); take(Math.min(z, lim), 'asphalt', null, 0, 0); }      // just past the loaded data: the last known height goes on
    if (best > -1e8) { this.each(x, y, 'pass', s => { if (!out.deck && this.on(s, x, y, 0)) { out.surf = 'asphalt'; out.deck = s; } }); out.z = best; return out; }
    out.z = low < 1e8 ? low : 0; out.surf = lowS; out.deck = lowD; return out;
  }
  on(s, x, y, m = 0) { const u = (x - s.ax) * s.dx + (y - s.ay) * s.dy; return u >= -s.e0 - m && u <= s.L + s.e1 + m && Math.abs(-(x - s.ax) * s.dy + (y - s.ay) * s.dx) <= s.w + m; }
  roadSurf(x, y) { let b = null, d = 1e9; this.each(x, y, 'r', s => { if (s.r.l) return; const u = clamp((x - s.ax) * s.dx + (y - s.ay) * s.dy, 0, s.L), o = Math.hypot(x - s.ax - s.dx * u, y - s.ay - s.dy * u) / (s.r.w / 2); if (o < d) { d = o; b = s.r; } }); return b && d < 1.6 ? b.s || 'asphalt' : null; }
  z(x, y, zNow) { return this.surface(x, y, zNow ?? 1e9, zNow === undefined ? 0 : .7).z; }
  terrain(x, y) { let R = this.region(x, y); if (!R) { let m = -80; for (const q of this.list) { const d = Math.min(x - q.x0, q.x1 - x, y - q.y0, q.y1 - y); if (d > m) { m = d; R = q; } } } return R ? R.z(x, y) : 0; }
  /** Lowest ceiling (z) above the point when it is inside a passage or tunnel, else Infinity. */
  ceiling(x, y, z) { let c = Infinity; const f = s => { if (s.top < 90 && this.on(s, x, y, .2)) { const u = clamp((x - s.ax) * s.dx + (y - s.ay) * s.dy, 0, s.L), t = s.az + s.gz * u + s.top; if (z < t + .5 && z > t - s.top - 1) c = Math.min(c, t); } }; this.each(x, y, 'pass', f); this.each(x, y, 'u', f); this.each(x, y, 'd', s => { if (this.on(s, x, y, .5)) { const u = clamp((x - s.ax) * s.dx + (y - s.ay) * s.dy, 0, s.L), t = s.az + s.gz * u - 1.1; if (t > z - .5) c = Math.min(c, t); } }); return c; }
  at(x, y) { let r = null; this.each(x, y, 'b', b => { if (!r && inside(b.r, x, y)) r = b; }); return r; }
  /** Is this point of the air inside something solid? (cameras) */
  solid(x, y, z) { const b = this.at(x, y); if (b && z > b.z0 && z < b.z + b.h + .4) { let p = false; this.each(x, y, 'pass', s => { if (!p && s.b === b.id && this.on(s, x, y, -.15)) p = z < s.az + s.top - .1; }); if (!p) return true; } const R = this.region(x, y); if (!R) return false; let cut = false; if (R.A) { const S = R.S, i = Math.floor((x - S.x0) / S.step), j = Math.floor((y - S.y0) / S.step); cut = R.A[j * S.cols + i] === R.cut; } if (z < R.z(x, y) + .15 && !cut) { let u = false; this.each(x, y, 'u', s => { if (!u && this.on(s, x, y, -.2)) u = z < s.az + s.top && z > s.az - 2; }); if (!u) return true; } return false; }
  /** Circle against walls, outlines and posts: null or the push that frees it {nx, ny, d}. */
  hit(x, y, r = .35, z = this.z(x, y)) {
    let px = 0, py = 0, h = false; const zz = z + .5;
    for (let it = 0; it < 3; it++) {
      let D = 1e-4, nx = 0, ny = 0; const X = x + px, Y = y + py;
      this.each(X, Y, 's', s => { if (zz < s.z0 || zz > s.z1) return; const rx = X - s.ax, ry = Y - s.ay, u = rx * s.dx + ry * s.dy, uc = clamp(u, 0, s.L); let ox = rx - s.dx * uc, oy = ry - s.dy * uc, d = Math.hypot(ox, oy); const side = (rx * s.dy - ry * s.dx) * s.one;        // > 0 outside
        if (s.one && side < 0 && u > 0 && u < s.L && d < 1.2) { if (r + d > D) { D = r + d; nx = s.dy * s.one; ny = -s.dx * s.one; } } else if (d < r && r - d > D) { D = r - d; if (d < 1e-5) { ox = s.dy; oy = -s.dx; d = 1; } nx = ox / d; ny = oy / d; } });
      this.each(X, Y, 'p', p => { if (zz < p.z0 || zz > p.z1) return; const ox = X - p.x, oy = Y - p.y, d = Math.hypot(ox, oy), o = r + p.r - d; if (o > D) { D = o; nx = d ? ox / d : 1; ny = d ? oy / d : 0; } });
      if (!nx && !ny) break; px += nx * D; py += ny * D; h = true;
    }
    if (!h) return null; const d = Math.hypot(px, py); return d < 1e-5 ? null : { nx: px / d, ny: py / d, d };
  }
  /** Car box (centre, forward unit vector, half length, half width) against everything; fills out with {nx, ny, d, px, py}: push direction, depth, contact point. */
  contacts(cx, cy, fx, fy, hl, hw, z0, z1, out) {
    let n = 0; const seen = this.seen ||= new Set(); seen.clear(); const add = (nx, ny, d, px, py) => { const o = out[n] ||= {}; o.nx = nx; o.ny = ny; o.d = d; o.px = px; o.py = py; n++; }, lx = -fy, ly = fx, k = hl * .7;
    for (const t of [0, k, -k]) {
      const qx = cx + fx * t, qy = cy + fy * t;
      this.each(qx, qy, 's', s => {
        if (seen.has(s) || z1 < s.z0 || z0 > s.z1) return; seen.add(s); const rx = s.ax - cx, ry = s.ay - cy, a0 = rx * fx + ry * fy, b0 = rx * lx + ry * ly, da = s.dx * fx + s.dy * fy, db = s.dx * lx + s.dy * ly; let t0 = 0, t1 = s.L;      // clip the segment to the box
        const c = (o, d, h) => { if (Math.abs(d) < 1e-9) { if (Math.abs(o) > h) t1 = -1; return; } let a = (-h - o) / d, b = (h - o) / d; if (a > b) [a, b] = [b, a]; t0 = Math.max(t0, a); t1 = Math.min(t1, b); }; c(a0, da, hl); c(b0, db, hw); if (t1 <= t0) return;
        const wx = s.dy, wy = -s.dx, dist = (cx - s.ax) * wx + (cy - s.ay) * wy, sg = s.one || (dist >= 0 ? 1 : -1), ext = hl * Math.abs(fx * wx + fy * wy) + hw * Math.abs(lx * wx + ly * wy); let d = ext - dist * sg, nx = wx * sg, ny = wy * sg; if (d <= 0) return; const tm = (t0 + t1) / 2; let px = s.ax + s.dx * tm, py = s.ay + s.dy * tm;
        if (t1 - t0 < Math.min(hw, s.L) && (t0 === 0 || t1 === s.L)) {     // the end of a wall pokes into the box: shortest way out along the box axes
          const e = t0 === 0 ? 0 : s.L, a = a0 + da * e, b = b0 + db * e; if (Math.abs(a) <= hl && Math.abs(b) <= hw) { const pa = hl - Math.abs(a), pb = hw - Math.abs(b), v = pa < pb ? pa : pb; if (v < d) { d = v; const g = pa < pb ? -Math.sign(a) : -Math.sign(b); nx = (pa < pb ? fx : lx) * g; ny = (pa < pb ? fy : ly) * g; px = cx + fx * a + lx * b; py = cy + fy * a + ly * b; } } }
        add(nx, ny, Math.min(d, 1.5), px, py);
      });
      this.each(qx, qy, 'p', p => { if (seen.has(p) || z1 < p.z0 || z0 > p.z1) return; seen.add(p); const rx = p.x - cx, ry = p.y - cy, a = rx * fx + ry * fy, b = rx * lx + ry * ly, ca = clamp(a, -hl, hl), cb = clamp(b, -hw, hw), ox = ca - a, oy = cb - b, d = Math.hypot(ox, oy); if (d > p.r) return; let na, nb, e; if (d > 1e-4) { na = ox / d; nb = oy / d; e = p.r - d; } else { const pa = hl - Math.abs(a), pb = hw - Math.abs(b); if (pa < pb) { na = -Math.sign(a) || 1; nb = 0; e = pa + p.r; } else { na = 0; nb = -Math.sign(b) || 1; e = pb + p.r; } } add(fx * na + lx * nb, fy * na + ly * nb, e, cx + fx * ca + lx * cb, cy + fy * ca + ly * cb); });
    }
    return n;
  }
  /** Nearest traffic lane: {x, y, z, yaw (camera convention: 0 = north, counter-clockwise), name, kind, d}. heading (same convention) chooses the direction on two-way streets. */
  laneFree(cx, cy, fx, fy, off, w, z, half = 1.05) {
    const m = Math.max(0, w / 2 - half), o = this.lf ||= [], ok = v => !this.contacts(cx + fy * v, cy - fx * v, fx, fy, 1.2, half, z + .28, z + 1.25, o); if (ok(off)) return off;
    for (let k = .15; k <= m + Math.abs(off); k += .15) for (const s of Math.abs(off) < .3 ? [1, -1] : [-Math.sign(off)]) { const v = off + s * k; if (Math.abs(v) <= m && ok(v)) return v; }
    for (let v = m + .1; v <= m + 2.2; v += .15) for (const s of [1, -1]) if (ok(s * v)) return s * v; return off;      // the street was shifted beside a house: its old width no longer holds here
  }
  lane(x, y, heading, max = 250) {
    let b = null; const bx = Math.round(max / CELL), try_ = (s, R) => { if (s.r.l < 0) return; const u = clamp((x - s.ax) * s.dx + (y - s.ay) * s.dy, 0, s.L), d = Math.hypot(x - s.ax - s.dx * u, y - s.ay - s.dy * u) + (s.r.k === 'service' ? 6 : 0); if (!b || d < b.d) b = { d, s, u, R }; };
    for (const R of this.list) for (let ring = 0; ring <= bx; ring++) { if (b && b.d < (ring - 1) * CELL) break; const ci = Math.floor(x / CELL), cj = Math.floor(y / CELL); for (let i = -ring; i <= ring; i++) for (let j = -ring; j <= ring; j++) if (Math.max(Math.abs(i), Math.abs(j)) === ring) { const c = R.grid.get((ci + i + 4096) * 8192 + cj + j + 4096); if (c) for (const s of c.r) try_(s, R); } }
    if (!b) return null; const { s, u } = b; let dir = 1; if (!s.r.o && heading !== undefined) { const hx = -Math.sin(heading), hy = Math.cos(heading); if (hx * s.dx + hy * s.dy < 0) dir = -1; } let off = laneOffset(s.r, dir); const cx = s.ax + s.dx * u, cy = s.ay + s.dy * u, zc = this.surface(cx, cy, s.r.l ? this.z(cx, cy) : this.terrain(cx, cy), .3).z; off = this.laneFree(cx, cy, s.dx * dir, s.dy * dir, off, s.r.w, zc); const X = cx + s.dy * dir * off, Y = cy - s.dx * dir * off;
    let z = this.terrain(X, Y); if (s.r.l) z = this.z(X, Y); return { x: X, y: Y, z: this.surface(X, Y, z, .3).z, yaw: Math.atan2(-s.dx * dir, s.dy * dir), name: s.r.n, kind: s.r.k, d: b.d, road: s.r };
  }
  street(x, y) { let b = null, d = 1e9; this.each(x, y, 'r', s => { const u = clamp((x - s.ax) * s.dx + (y - s.ay) * s.dy, 0, s.L), o = Math.hypot(x - s.ax - s.dx * u, y - s.ay - s.dy * u) - s.r.w / 2 + (s.r.n ? 0 : 3); if (o < d) { d = o; b = s.r; } }); return b && d < 8 ? b.n : ''; }
}
