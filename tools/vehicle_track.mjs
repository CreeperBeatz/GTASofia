// Driving profiles of engine/vehicles.js on a flat test track (no city): 0-100 km/h, top speed, braking 100-0, turning circle, steady cornering, body roll.
// node tools/vehicle_track.mjs [type ...]
import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const { Vehicle, dt } = await import(pathToFileURL(ROOT + '/web/engine/vehicle.js')), { TYPES, config } = await import(pathToFileURL(ROOT + '/web/engine/vehicles.js'));
const flat = { surface: () => ({ z: 0, surf: 'asphalt', sx: 0, sy: 0, deck: null }), contacts: () => 0 };
const fresh = c => { const v = new Vehicle(flat, c); v.place(0, 0, 0, 0); for (let i = 0; i < 480; i++) v.step(); return v; };
const run = (v, s, f) => { for (let i = 0; i < s / dt; i++) { f?.(v); v.step(); } };
const out = [];
for (const T of TYPES.filter(t => process.argv.length < 3 || process.argv.includes(t.key))) {
  const c = config(T.id), r = { type: T.key, mass: c.m };
  let v = fresh(c), t = 0; v.in.throttle = 1; while (v.speed < 27.78 && t < 60) { v.step(); t += dt; } r.to100 = +t.toFixed(1);
  run(v, 120); r.top = Math.round(v.speed * 3.6);
  v = fresh(c); v.in.throttle = 1; t = 0; while (v.speed < 27.78 && t < 60) { v.step(); t += dt; } v.in.throttle = 0; v.in.brake = 1; const x0 = [...v.p]; t = 0; while (v.speed > .3 && t < 20) { v.step(); t += dt; } r.brake100 = +Math.hypot(v.p[0] - x0[0], v.p[1] - x0[1]).toFixed(1);
  v = fresh(c); v.in.throttle = .25; v.in.steer = 1; let mx = [1e9, -1e9], my = [1e9, -1e9]; run(v, 14, q => { if (q.speed > 4) q.in.throttle = 0; mx = [Math.min(mx[0], q.p[0]), Math.max(mx[1], q.p[0])]; my = [Math.min(my[0], q.p[1]), Math.max(my[1], q.p[1])]; }); r.circle = +((mx[1] - mx[0] + my[1] - my[0]) / 2).toFixed(1);
  // steady circle of 40 m: the speed rises slowly; most lateral acceleration while the car still follows the circle
  v = fresh(c); let best = 0, roll = 0, sp = 6; const R0 = 40;
  for (let i = 0; i < 60 / dt; i++) { sp += .25 * dt; const e = sp - v.speed; v.in.throttle = Math.max(0, Math.min(1, e * .6)); v.in.brake = e < -1 ? .3 : 0; const d = Math.hypot(v.p[0] + R0, v.p[1]) - R0; v.in.steer = Math.max(-1, Math.min(1, Math.atan((v.c.a + v.c.b) / R0) / (v.c.lock ?? .62) + d * .4)); v.step();
    if (i > 2 / dt && Math.abs(d) < 3) { const a = v.speed * v.speed / R0; if (a > best) { best = a; roll = Math.asin(Math.max(-1, Math.min(1, v.l[2]))) * 180 / Math.PI; } } if (Math.abs(d) > 8 || v.u[2] < .5) break; }
  r.lat_g = +(best / 9.81).toFixed(2); r.roll_deg = +Math.abs(roll).toFixed(1); r.flipped = v.u[2] < .5; out.push(r); console.log(JSON.stringify(r));
}
