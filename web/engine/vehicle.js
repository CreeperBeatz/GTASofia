// The physics of the car alone, without graphics: used by drive.js and by tools/drivetest.mjs. Rigid body on four ray-cast springs, combined-slip tyres, engine, automatic gearbox.
// Frame: x east, y north, z up. One step = 1/240 s.
import { SURF } from './ground.js';
const G = 9.81, clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t;
export const dt = 1 / 240;
export const CAR = {                                        // a compact five-door hatchback
  m: 1340, I: [430, 1750, 2050], a: 1.16, b: 1.46, track: .765, cg: .5, R: .315, Iw: 1.15, hl: 2.12, hw: .91, ox: .13,
  rest: .34, travel: .2, k: [27500, 25500], bump: [1900, 1800], rebound: [3300, 3100], arb: [13000, 9000],
  mu: 1.02, load: .13, peakK: .105, peakA: .135, drive: [.65, .35], brake: [2500, 1250], hand: 3000,
  idle: 850, red: 6400, gears: [3.62, 2.12, 1.43, 1.06, .84, .69], rev: 3.4, final: 3.95, eff: .91, area: .68,
};
const TORQUE = [[0, 90], [850, 130], [1500, 205], [2200, 248], [3500, 252], [4500, 240], [5500, 212], [6200, 180], [6500, 120], [6800, 0]];
const torque = r => { for (let i = 1; i < TORQUE.length; i++) if (r < TORQUE[i][0]) { const [a, b] = TORQUE[i - 1], [c, d] = TORQUE[i]; return b + (d - b) * (r - a) / (c - a); } return 0; };
const shape = p => p < 1 ? p * (1.5 - .5 * p * p) : 1 - .24 * (1 - Math.exp(-(p - 1) * .55));      // tyre force over slip, 1 = peak grip
const rough = (x, y, s) => { const q = SURF[s] || SURF.asphalt, k = 6.283 / q[3]; return q[2] * (Math.sin(x * k + 1.7 * Math.sin(y * k * .61)) + Math.sin(y * k * 1.13 + 2.1 * Math.sin(x * k * .47))) * .5; };

/** Optional measures of other vehicles (engine/vehicles.js), all off for CAR and GLB_CAR: lock (most steering angle), srate (steering speed), rs (engine speed scale), tq (torque scale), vmax (m/s), zr (body height range for walls), box (corners against the ground). */
export const GLB_CAR = { ...CAR, m: 1480, I: [520, 2300, 2650], a: 1.36, b: 1.507, track: .8025, R: .33, hl: 2.43, hw: .95, ox: -.216 };      // measures of assets/car.glb (wheelbase 2.867 m)
/** The physics alone (no graphics): used by the website and by the automatic test drives. */
export class Vehicle {
  /** Takes the measures of another car without losing place and speed. */
  fit(c) { this.c = c; this.W.forEach((e, i) => { e.sx = i < 2 ? c.a : -c.b; e.sy = i % 2 ? -c.track : c.track; }); }
  constructor(ground, c = CAR) { this.g = ground; this.c = c; this.p = [0, 0, 0]; this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.q = [0, 0, 0, 1]; this.f = [0, 1, 0]; this.l = [-1, 0, 0]; this.u = [0, 0, 1]; this.W = [0, 1, 2, 3].map(i => ({ front: i < 2, sx: i < 2 ? c.a : -c.b, sy: i % 2 ? -c.track : c.track, x: .12, om: 0, rot: 0, steer: 0, Fz: 0, slip: 0, surf: 'asphalt', z: 0, on: true, tmp: {} })); this.out = []; this.in = { throttle: 0, brake: 0, steer: 0, hand: 0 }; this.st = 0; this.gear = 1; this.rpm = c.idle; this.shift = 0; this.hits = 0; this.maxHit = 0; this.az = 0; this.flip = 0; this.dir = 1; this.still = 0; }
  place(x, y, z, yaw) { const h = yaw + Math.PI / 2, g = this.g, s = (f, o) => g.surface(x + Math.cos(h) * f - Math.sin(h) * o, y + Math.sin(h) * f + Math.cos(h) * o, z, .7).z, zf = (s(1.2, .7) + s(1.2, -.7)) / 2, zb = (s(-1.4, .7) + s(-1.4, -.7)) / 2, pit = -Math.atan2(zf - zb, 2.6); this.p = [x, y, (zf + zb) / 2 + this.c.cg + .02]; this.v = [0, 0, 0]; this.w = [0, 0, 0]; const a = Math.sin(h / 2), b = Math.cos(h / 2), e = Math.sin(pit / 2), d = Math.cos(pit / 2); this.q = [-a * e, b * e, a * d, b * d]; this.st = 0; this.gear = 1; this.rpm = this.c.idle; this.flip = 0; this.dir = 1; for (const w of this.W) { w.om = 0; w.x = .12; w.Fz = 0; } this.axes(); }
  axes() { const [x, y, z, w] = this.q; this.f = [1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)]; this.l = [2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)]; this.u = [2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)]; }
  get speed() { return this.v[0] * this.f[0] + this.v[1] * this.f[1] + this.v[2] * this.f[2]; }
  get yaw() { return Math.atan2(-this.f[0], this.f[1]); }
  step() {
    const c = this.c, { p, v, w, f, l, u, W, in: I } = this, F = [0, 0, -c.m * G], T = [0, 0, 0], push = (fx, fy, fz, rx, ry, rz) => { F[0] += fx; F[1] += fy; F[2] += fz; T[0] += ry * fz - rz * fy; T[1] += rz * fx - rx * fz; T[2] += rx * fy - ry * fx; }, sp = this.speed, as = Math.abs(sp);
    // ---- steering: smooth, less angle at speed
    const lim = Math.min(c.lock ?? .62, Math.atan((c.a + c.b) * 9.2 / Math.max(9, sp * sp)) * 1.25 + .012), goal = clamp(I.steer, -1, 1) * lim, rate = (Math.abs(goal) < Math.abs(this.st) || goal * this.st < 0 ? 2.6 : 1.55) * lerp(1, .42, clamp(as / 38, 0, 1)) * (c.srate ?? 1) * dt; this.st += clamp(goal - this.st, -rate, rate); const tanS = Math.tan(this.st), L = c.a + c.b;
    // ---- gearbox: the brake pedal reverses when the car stands still
    let thr = I.throttle, brk = I.brake; if (this.dir > 0 && brk > .1 && thr < .05 && as < .6) { if ((this.still += dt) > .18) { this.dir = -1; this.still = 0; } } else if (this.dir < 0 && thr > .05 && as < 1.2) { this.dir = 1; this.still = 0; } else this.still = 0; if (this.dir < 0) [thr, brk] = [brk, thr];
    const om = (W[0].om + W[1].om) * .5 * c.drive[0] + (W[2].om + W[3].om) * .5 * c.drive[1]; let ratio = (this.dir < 0 ? -c.rev : c.gears[this.gear - 1]) * c.final; const wr = Math.abs(om * ratio) * 9.549, rs = c.rs ?? 1, launch = lerp(c.idle, 2300 * rs, thr); this.rpm += (Math.max(c.idle, wr, wr < launch ? launch * Math.min(1, .55 + wr / launch * .45) : 0) - this.rpm) * Math.min(1, dt * 14);
    if (this.shift > 0) this.shift -= dt; else if (this.dir > 0) { const n = wr, upAt = lerp(2350, 5950, thr * thr) * rs, dn = lerp(1250, 3300, thr) * rs; if (n > upAt && this.gear < c.gears.length && W[0].on) { this.gear++; this.shift = .22; } else if (this.gear > 1 && n < dn && n * c.gears[this.gear - 2] / c.gears[this.gear - 1] < 5600 * rs) { this.gear--; this.shift = .16; } ratio = c.gears[this.gear - 1] * c.final; }
    let Te = this.shift > .06 ? 0 : (torque(Math.max(this.rpm, 900) / rs) * (c.tq ?? 1) * thr - (1 - thr) * (wr > 1000 ? 18 + wr * .006 : 0)) ; if (wr > c.red) Te = Math.min(Te, -40); if (c.vmax && as > c.vmax) Te = Math.min(Te, 0); const slipD = Math.max(W[0].k || 0, W[1].k || 0, W[2].k || 0, W[3].k || 0) * this.dir; if (slipD > .16 && thr > 0 && as > 1) Te *= clamp(1 - (slipD - .16) * 5, .15, 1); const Td = Te * Math.abs(ratio) * c.eff * this.dir;
    // ---- springs
    let grounded = 0; for (const e of W) {
      const ax = f[0] * e.sx + l[0] * e.sy, ay = f[1] * e.sx + l[1] * e.sy, az = f[2] * e.sx + l[2] * e.sy, hx = p[0] + ax, hy = p[1] + ay, top = p[2] + az - (c.cg - c.R - c.rest + .108) * u[2]; let best = -1e9;                          // highest contact of the round tyre with the profile below it
      for (const o of [0, .21, -.21]) { const g = this.g.surface(hx + f[0] * o, hy + f[1] * o, top - c.rest - c.R + .1, .28, e.tmp), z = g.z + (o ? Math.sqrt(c.R * c.R - o * o) - c.R : 0) + rough(hx + f[0] * o, hy + f[1] * o, g.surf); if (z > best) { best = z; if (!o || e.surf === undefined) { e.surf = g.surf; e.sxg = g.sx; e.syg = g.sy; } } if (!o) { e.surf = g.surf; e.sxg = g.sx; e.syg = g.sy; e.deck = g.deck; } }
      e.z = best; const len = (top - c.R - best) / Math.max(.4, u[2]), x = c.rest - len; e.vx = (x - e.x) / dt; e.x = x; e.on = x > 0; e.ax = ax; e.ay = ay; e.az = az; grounded += e.on; e.hx = hx; e.hy = hy;
    }
    for (let i = 0; i < 4; i++) {
      const e = W[i], o = W[i ^ 1], j = e.front ? 0 : 1; e.Fz = 0; e.k = 0; let drive = Td * c.drive[j] * .5, bt = brk * c.brake[j] + (j && I.hand ? c.hand * I.hand : 0);
      if (e.on) {
        const rv = clamp(e.vx, -6, 6), x = Math.min(e.x, c.travel + .12); let N = c.k[j] * (x + (j ? .02 : .01)) + (rv > 0 ? c.bump[j] * Math.min(rv, 1.2) + (rv > 1.2 ? (rv - 1.2) * 900 : 0) : c.rebound[j] * rv) + c.arb[j] * (clamp(e.x, 0, .3) - clamp(o.x, 0, .3)); if (x > c.travel) N += (x - c.travel) * 160000 + Math.max(0, rv) * 2500; N = clamp(N, 0, 24000); e.Fz = N;
        // contact frame on the ground
        const il = 1 / Math.hypot(e.sxg, e.syg, 1), nx = -e.sxg * il, ny = -e.syg * il, nz = il, st = e.front ? Math.atan(tanS / (1 - tanS * e.sy / L)) : 0, cs = Math.cos(st), sn = Math.sin(st); e.steer = st; let tx = f[0] * cs + l[0] * sn, ty = f[1] * cs + l[1] * sn, tz = f[2] * cs + l[2] * sn; const d = tx * nx + ty * ny + tz * nz; tx -= nx * d; ty -= ny * d; tz -= nz * d; const tl = 1 / Math.hypot(tx, ty, tz); tx *= tl; ty *= tl; tz *= tl; const sx = ny * tz - nz * ty, sy = nz * tx - nx * tz, sz = nx * ty - ny * tx;
        const rx = e.ax, ry = e.ay, rz = e.z - p[2], cx = v[0] + w[1] * rz - w[2] * ry, cy = v[1] + w[2] * rx - w[0] * rz, cz = v[2] + w[0] * ry - w[1] * rx, vl = cx * tx + cy * ty + cz * tz, vs = cx * sx + cy * sy + cz * sz, S = SURF[e.surf] || SURF.asphalt, mu = c.mu * S[0] * (this.wet || 1) * clamp(1 - c.load * (N / 3300 - 1), .6, 1.15), V = Math.max(Math.abs(vl), 2.2);
        const soft = S[0] < .7 ? 1.6 : 1, pk = c.peakK * soft, pa = c.peakA * soft, kf = e.om * c.R - vl, al = -vs / V / pa; let k = kf / V / pk; const Cv = 1.5 * mu * N / (pk * V);
        if (brk > 0 && !(j && I.hand) && k < -1.25 && Math.abs(vl) > 1.5) bt *= .12;                                                  // anti-lock
        const rp = Math.hypot(k, al), g = rp > 1e-6 ? shape(rp) / rp * mu * N : 1.5 * mu * N; let Fx = g * k, Fy = g * al; e.k = k * pk; e.slip = rp;
        const roll = S[1] * N * clamp(vl * 2, -1, 1); push(tx * (Fx - roll) + sx * Fy + nx * N, ty * (Fx - roll) + sy * Fy + ny * N, tz * (Fx - roll) + sz * Fy + nz * N, rx, ry, rz + .06);      // a little less roll than at the ground: suspension geometry
        // wheel spin, implicit so that it stays stable at walking speed
        const acc = (drive - Fx * c.R) / c.Iw * dt, den = 1 + dt / c.Iw * c.R * c.R * Cv; let no = e.om + acc / den; const bm = bt * dt / c.Iw / den; no = Math.abs(no) <= bm ? 0 : no - Math.sign(no) * bm; e.om = no;
      } else { let no = e.om + drive / c.Iw * dt; const bm = (bt + 4) * dt / c.Iw; e.om = Math.abs(no) <= bm ? 0 : no - Math.sign(no) * bm; e.steer = e.front ? this.st : 0; e.slip = 0; }
      e.rot += e.om * dt;
    }
    const V2 = Math.hypot(v[0], v[1], v[2]), dg = .5 * 1.2 * c.area * V2; F[0] -= dg * v[0]; F[1] -= dg * v[1]; F[2] -= dg * v[2];
    // ---- integrate
    const a3 = F[2] / c.m; this.az = this.az * .9 + (a3) * .1; this.acc = [F[0] / c.m, F[1] / c.m, a3]; v[0] += F[0] / c.m * dt; v[1] += F[1] / c.m * dt; v[2] += a3 * dt; const D = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], wl = [D(w, f), D(w, l), D(w, u)], tl = [D(T, f), D(T, l), D(T, u)], [Ix, Iy, Iz] = c.I; wl[0] += (tl[0] - (Iz - Iy) * wl[1] * wl[2]) / Ix * dt; wl[1] += (tl[1] - (Ix - Iz) * wl[2] * wl[0]) / Iy * dt; wl[2] += (tl[2] - (Iy - Ix) * wl[0] * wl[1]) / Iz * dt; for (let i = 0; i < 3; i++) { wl[i] *= 1 - .12 * dt; w[i] = f[i] * wl[0] + l[i] * wl[1] + u[i] * wl[2]; }
    if (grounded === 4 && V2 < .14 && thr < .03 && (brk > .02 || I.hand || I.throttle + I.brake < .03)) { v[0] *= .9; v[1] *= .9; w[2] *= .9; }
    p[0] += v[0] * dt; p[1] += v[1] * dt; p[2] += v[2] * dt; const [x, y, z, q] = this.q, h = dt / 2; let a = x + h * (w[0] * q + w[1] * z - w[2] * y), b = y + h * (w[1] * q + w[2] * x - w[0] * z), e = z + h * (w[2] * q + w[0] * y - w[1] * x), d = q - h * (w[0] * x + w[1] * y + w[2] * z); const n = 1 / Math.hypot(a, b, e, d); this.q = [a * n, b * n, e * n, d * n]; this.axes();
    this.collide(); this.air = grounded === 0 ? (this.air || 0) + dt : 0; this.grounded = grounded; this.flip = this.u[2] < .35 || grounded < 2 && V2 < .5 ? this.flip + dt : 0;
  }
  collide() {
    const c = this.c, { p, v, w, f, u } = this, fl = Math.hypot(f[0], f[1]) || 1, fx = f[0] / fl, fy = f[1] / fl, n = this.g.contacts(p[0] + f[0] * c.ox, p[1] + f[1] * c.ox, fx, fy, c.hl, c.hw, p[2] + (c.zr ? c.zr[0] : -.22), p[2] + (c.zr ? c.zr[1] : .75), this.out); this.touch = n;
    for (let i = 0; i < n; i++) {
      const o = this.out[i], rx = o.px - p[0], ry = o.py - p[1], vx = v[0] - w[2] * ry, vy = v[1] + w[2] * rx, vn = vx * o.nx + vy * o.ny; const s = Math.min(o.d, .4) * .35; p[0] += o.nx * s; p[1] += o.ny * s; if (vn >= 0) continue; const rn = rx * o.ny - ry * o.nx, iz = c.I[2] * 1.2, e = vn < -1.5 ? .18 : 0, J = -(1 + e) * vn / (1 / c.m + rn * rn / iz); const tx = -o.ny, ty = o.nx, vt = vx * tx + vy * ty, rt = rx * ty - ry * tx, Jt = clamp(-vt / (1 / c.m + rt * rt / iz), -.4 * J, .4 * J);
      v[0] += (o.nx * J + tx * Jt) / c.m; v[1] += (o.ny * J + ty * Jt) / c.m; w[2] += (rn * J + rt * Jt) / iz; if (vn < -.8) { this.hits++; this.maxHit = Math.max(this.maxHit, -vn); this.bang = Math.max(this.bang || 0, -vn); }
    }
    if (this.W.filter(q => q.x > .36).length > 2) { p[2] += .012; if (v[2] > 1) v[2] = 1; w[0] *= .9; w[1] *= .9; }      // sunk into the ground: lift it out, never catapult it
    const B = c.box || [1.9, .8, -.28, .85]; let lo = 1e9; if (u[2] < .75 || this.W.some(q => q.x > c.rest - .02)) for (const a of [B[0], -B[0]]) for (const b of [B[1], -B[1]]) for (const h of [B[2], B[3]]) {      // body corners against the ground (rolled over, crest)
      const l = this.l, rx = f[0] * a + l[0] * b + u[0] * h, ry = f[1] * a + l[1] * b + u[1] * h, rz = f[2] * a + l[2] * b + u[2] * h, z = this.g.surface(p[0] + rx, p[1] + ry, p[2] + rz, .6).z - (p[2] + rz); lo = Math.min(lo, -z); if (z <= 0) continue; const vz = v[2] + w[0] * ry - w[1] * rx, J = Math.max(0, (-Math.max(vz, -12) * .6 + Math.min(z, .25) * 12) * c.m * .12) * (v[2] > 3 ? 0 : 1); v[2] += J / c.m; w[0] += ry * J / 1500; w[1] -= rx * J / 1500; const k = Math.min(1, J / c.m * .5 / (Math.hypot(v[0], v[1]) + .01)); v[0] *= 1 - k; v[1] *= 1 - k;
    }
  }
}

