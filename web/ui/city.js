// Height of the ground, outlines of buildings and the far surroundings. Works with one sample district (data/) or the whole city in regions (city/).
const J = async u => { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }, B = async u => { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r.arrayBuffer(); };
const inside = (R, x, y) => { let c = false; for (let i = 0, j = R.length - 1; i < R.length; j = i++) if (R[i][1] > y !== R[j][1] > y && x < (R[j][0] - R[i][0]) * (y - R[i][1]) / (R[j][1] - R[i][1]) + R[i][0]) c = !c; return c; };
const height = (T, Z, x, y) => { const u = Math.min(Math.max((x - T.x0) / T.step, 0), T.cols - 1.001), v = Math.min(Math.max((y - T.y0) / T.step, 0), T.rows - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * T.cols + i; return (Z[k] * (1 - a) + Z[k + 1] * a) * (1 - b) + (Z[k + T.cols] * (1 - a) + Z[k + T.cols + 1] * a) * b; };
const within = (T, x, y) => x >= T.x0 && y >= T.y0 && x <= T.x0 + T.step * (T.cols - 1) && y <= T.y0 + T.step * (T.rows - 1);
class Part {                                                                            // one region: terrain + buildings in a 40 m grid
  constructor(lite, buf) { this.T = lite.terrain; this.Z = new Float32Array(buf); this.b = lite.buildings; this.g = new Map(); this.b.forEach((b, n) => { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y] of b.r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } for (let i = Math.floor(x0 / 40); i <= x1 / 40; i++) for (let j = Math.floor(y0 / 40); j <= y1 / 40; j++) { const k = i + ',' + j; this.g.has(k) ? this.g.get(k).push(n) : this.g.set(k, [n]); } }); }
  at(x, y) { for (const n of this.g.get(Math.floor(x / 40) + ',' + Math.floor(y / 40)) || []) if (inside(this.b[n].r, x, y)) return this.b[n]; }
}
export class City {
  constructor(base) { this.base = base; this.parts = new Map(); this.busy = new Map(); this.index = null; this.far = null; this.bounds = [-1800, -1600, 2400, 2400]; this.ext = null; }
  async start() {
    const far = (async () => { const [h, b] = await Promise.all([J(this.base + 'data/far.json'), B(this.base + 'data/far.bin')]), a = new Int16Array(b); let o = 0; this.far = h.grids.map(g => { const n = g.cols * g.rows, Z = Float32Array.from(a.subarray(o, o + n), v => v * h.unit); o += n; return { T: g, Z }; }); })().catch(() => {});
    const whole = window.wholeCity ?? await fetch(this.base + 'world.json', { method: 'HEAD' }).then(r => r.ok).catch(() => false); this.index = whole ? await J(this.base + 'city/index.json').catch(() => null) : null;      // the city-wide data is used together with the city-wide tiles
    if (this.index?.regions && Object.keys(this.index.regions).length) { const R = Object.values(this.index.regions).map(r => r.bounds).filter(Boolean); if (R.length) this.bounds = [0, 1, 2, 3].map(i => Math[i < 2 ? 'min' : 'max'](...R.map(b => b[i]))); await far; }
    else { this.index = null; const [l, t] = await Promise.all([J(this.base + 'data/lite.json'), B(this.base + 'data/terrain.f32')]); this.parts.set('all', new Part(l, t)); const T = l.terrain; this.bounds = [T.x0, T.y0, T.x0 + T.step * (T.cols - 1), T.y0 + T.step * (T.rows - 1)]; await far; }
    return this;
  }
  region(x, y) { return `r${Math.floor((x + 1800) / 2000)}_${Math.floor((y + 1600) / 2000)}`; }
  part(x, y) { return this.parts.get(this.index ? this.region(x, y) : 'all'); }
  async load(k) { if (!this.index?.regions[k] || this.parts.has(k)) return; if (this.busy.has(k)) return this.busy.get(k); const u = `${this.base}city/${k}/`, p = Promise.all([J(u + 'lite.json'), B(u + 'terrain.f32')]).then(([l, t]) => this.parts.set(k, new Part(l, t))).catch(() => {}).finally(() => this.busy.delete(k)); this.busy.set(k, p); return p; }
  near(x, y) { const e = this.ext?.near?.(x, y); if (!this.index || this.ext) return e; const want = new Set(); for (const [a, b] of [[0, 0], [260, 0], [-260, 0], [0, 260], [0, -260]]) want.add(this.region(x + a, y + b)); for (const k of want) this.load(k); if (this.parts.size > 12) for (const k of this.parts.keys()) if (!want.has(k) && this.parts.size > 9) this.parts.delete(k); return Promise.all([...this.busy.values()]); }
  farZ(x, y) { if (this.far) for (let i = this.far.length - 1; i >= 0; i--) if (within(this.far[i].T, x, y)) return height(this.far[i].T, this.far[i].Z, x, y); return 0; }
  z(x, y, now) { if (this.ext?.ready?.(x, y)) { const v = this.ext.z(x, y, now); if (Number.isFinite(v)) return v; } const p = this.part(x, y); return p && within(p.T, x, y) ? height(p.T, p.Z, x, y) : this.farZ(x, y); }
  /** The exact ground of this place exists, but is still on its way. Never true outside the city: nothing will arrive there. */
  waits(x, y) { return !!this.ext?.ready && !this.ext.ready(x, y) && !!this.index?.regions?.[this.region(x, y)]; }
  at(x, y) { return this.part(x, y)?.at(x, y) || this.ext?.at?.(x, y); }
  /** Pushes a walker of radius r out of walls: returns the corrected position. */
  walk(x0, y0, x, y, r, z) {
    if (this.ext?.hit && this.ext.ready?.(x, y)) { for (let i = 0; i < 4; i++) { const h = this.ext.hit(x, y, r, z); if (!h) return [x, y]; x += h.nx * h.d; y += h.ny * h.d; } return [x0, y0]; }
    const ok = (a, b) => [[r, 0], [-r, 0], [0, r], [0, -r]].every(([i, j]) => !this.at(a + i, b + j)); if (ok(x, y)) return [x, y]; if (ok(x, y0)) return [x, y0]; if (ok(x0, y)) return [x0, y]; return ok(x0, y0) ? [x0, y0] : [x, y];
  }
  /** Nearest free spot for a person. */
  free(x, y) { let a = x, b = y; for (let k = 0; k < 240 && this.at(a, b); k++) { const w = k * 2.4, d = 2 + k * .6; a = x + Math.cos(w) * d; b = y + Math.sin(w) * d; } return [a, b]; }
}
