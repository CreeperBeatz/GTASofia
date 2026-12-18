// Vehicle types for Drive mode: measures, driving profile, names, and the models: assets/vehicles/KEY.glb (own car) and KEY.bin (cars of others), made by tools/kit_vehicle.py from the city's free car models (CC-BY).
// Type 0 is the detailed hatchback of car.js (assets/car.glb, ui/cars.bin for the others). No three.js at the top: tools/drivetest.mjs imports this file in node.
// Frame of the models: x forward, y up, z right, origin on the ground below the centre of gravity. Numbers on the wire: the type id (0..31), never the key.
import { CAR, GLB_CAR } from './vehicle.js';

// d: measures from tools/kit_vehicle.py (a, b axles from the centre of gravity, track of the drawn wheels, R wheel, hl hw ox collision box, len width (without mirrors) height, eye, bonnet, beam: x of the head lights, cabin: inside view shows the model)
// p: profile. m kg, cg m, sag static spring travel m (more = softer), damp, arb anti-roll, mu grip, drive [front, rear], tq torque scale, red rpm, gears, final, area drag (CdA m2), brk brakes, lock steering angle rad, srate steering speed, vmax m/s, snd [pitch, brightness], track m (physics)
export const TYPES = [
  { id: 0, key: 'compact', name: ['Compact', 'Компактна'], about: ['The detailed hatchback', 'Подробният хечбек'] },
  { id: 1, key: 'city', name: ['City car', 'Градска кола'], about: ['Light and nimble, easy to park', 'Лека и пъргава, паркира се лесно'], paint: true,
    d: { a: .951, b: 1.488, track: .7, R: .281, hl: 1.865, hw: .792, ox: -.148, len: 3.77, width: 1.623, height: 1.46, eye: [-.135, 1.28, -.315], bonnet: [1.051, 1.23, 0], beam: 1.713, cabin: true },
    p: { m: 1060, cg: .48, sag: .115, damp: 1, arb: 1, mu: 1.0, drive: [.8, .2], tq: .55, red: 6300, gears: [3.55, 2.05, 1.35, 1.03, .82], final: 4.1, area: .66, brk: 1, lock: .68, srate: 1.15, track: .73, snd: [1.25, 1.1] } },
  { id: 2, key: 'sedan', name: ['Family sedan', 'Седан'], about: ['Comfortable all-rounder', 'Удобен за всичко'], paint: true,
    d: { a: 1.042, b: 1.563, track: .743, R: .294, hl: 2.155, hw: .854, ox: -.324, len: 4.35, width: 1.749, height: 1.519, eye: [-.077, 1.124, -.409], bonnet: [1.142, 1.224, 0], beam: 1.723, cabin: true },
    p: { m: 1380, cg: .52, sag: .125, damp: .95, arb: .95, mu: 1.0, drive: [.75, .25], tq: .8, red: 6200, gears: [3.62, 2.12, 1.43, 1.06, .84, .69], final: 3.8, area: .66, brk: 1, lock: .6, srate: 1, track: .77, snd: [1, 1] } },
  { id: 3, key: 'taxi', name: ['Taxi', 'Такси'], about: ['Soft ride, diesel, yellow', 'Мек ход, дизел, жълто'],
    d: { a: 1.047, b: 1.57, track: .73, R: .312, hl: 2.105, hw: .851, ox: -.277, len: 4.25, width: 1.741, height: 1.72, eye: [-.145, 1.337, -.329], bonnet: [1.147, 1.287, 0], beam: 1.718, cabin: true },
    p: { m: 1430, cg: .54, sag: .14, damp: .85, arb: .85, mu: .98, drive: [.8, .2], tq: 1.05, red: 4700, gears: [3.78, 2.12, 1.27, .87, .66, .53], final: 3.6, area: .7, brk: 1, lock: .6, srate: .95, track: .77, snd: [.72, .8] } },
  { id: 4, key: 'sports', name: ['Sports car', 'Спортна кола'], about: ['Fast, stiff and grippy', 'Бърза, твърда, държи пътя'], paint: true,
    d: { a: 1.22, b: 1.219, track: .729, R: .326, hl: 2.125, hw: .866, ox: .082, len: 4.29, width: 1.772, height: 1.269, eye: [-.136, 1.087, -.328], bonnet: [1.32, 1.412, 0], beam: 2.031, cabin: false },
    p: { m: 1330, cg: .45, sag: .085, damp: 1.25, arb: 1.6, mu: 1.17, drive: [.35, .65], tq: 1.45, red: 7600, gears: [3.3, 2.2, 1.6, 1.25, 1.0, .82], final: 3.7, area: .6, brk: 1.35, lock: .58, srate: 1.25, vmax: 72, track: .8, snd: [1.35, 1.35], peakA: .12 } },
  { id: 5, key: 'suv', name: ['SUV', 'SUV'], about: ['Heavy and tall, four-wheel drive', 'Тежък и висок, 4x4'], paint: true,
    d: { a: 1.35, b: 1.65, track: .826, R: .394, hl: 2.505, hw: .967, ox: -.208, len: 5.05, width: 1.974, height: 1.752, eye: [-.19, 1.498, -.474], bonnet: [1.45, 1.491, 0], beam: 2.152, cabin: true },
    p: { m: 1980, cg: .66, sag: .13, damp: 1, arb: 1.15, mu: .99, drive: [.5, .5], tq: 1.3, red: 6000, gears: [4.0, 2.4, 1.55, 1.15, .86, .69], final: 3.7, area: 1.0, brk: 1.25, lock: .58, srate: .9, track: .82, snd: [.9, .95] } },
  { id: 6, key: 'van', name: ['Van', 'Бус'], about: ['Big diesel, slow to turn', 'Голям дизел, бавно завива'], paint: true,
    d: { a: 1.251, b: 1.728, track: .891, R: .348, hl: 2.46, hw: 1.01, ox: -.279, len: 4.96, width: 2.059, height: 2.228, eye: [.368, 1.8, -.55], bonnet: [1.351, 1.933, 0], beam: 1.976, cabin: true },
    p: { m: 1950, cg: .74, sag: .125, damp: .9, arb: 1.2, mu: .95, drive: [.85, .15], tq: 1.25, red: 4500, gears: [4.1, 2.3, 1.4, 1.0, .77, .62], final: 3.9, area: 1.05, brk: 1.2, lock: .56, srate: .82, vmax: 42, track: .82, snd: [.62, .75] } },
  { id: 7, key: 'police', name: ['Police', 'Полиция'], about: ['Quick, lights and siren (B)', 'Бърза, лампи и сирена (B)'],
    d: { a: 1.269, b: 1.682, track: .763, R: .325, hl: 2.355, hw: .861, ox: -.284, len: 4.75, width: 1.762, height: 1.7, eye: [-.164, 1.394, -.344], bonnet: [1.369, 1.325, 0], beam: 1.981, cabin: true },
    p: { m: 1520, cg: .5, sag: .1, damp: 1.15, arb: 1.35, mu: 1.1, drive: [.5, .5], tq: 1.3, red: 6600, gears: [3.62, 2.12, 1.43, 1.06, .84, .69], final: 3.9, area: .68, brk: 1.3, lock: .6, srate: 1.15, vmax: 66, track: .78, snd: [1.1, 1.15] } },
  { id: 8, key: 'jeep', name: ['Old 4x4', 'Стар джип'], about: ['Old, slow and soft, goes anywhere', 'Стар, бавен и мек, минава навсякъде'], paint: true,
    d: { a: .99, b: 1.21, track: .752, R: .341, hl: 1.721, hw: .88, ox: -.208, len: 3.483, width: 1.8, height: 1.739, eye: [-.122, 1.442, -.338], bonnet: [1.09, 1.392, 0], beam: 1.516, cabin: false },
    p: { m: 1380, cg: .62, sag: .16, damp: .8, arb: .7, mu: .97, drive: [.5, .5], tq: .55, red: 5400, gears: [3.67, 2.1, 1.36, 1.0, .82], final: 4.3, area: .86, brk: .95, lock: .62, srate: .78, vmax: 37, track: .72, snd: [.85, .7] } },
  { id: 9, key: 'truck', name: ['Box truck', 'Камионче'], about: ['Heavy, rear-wheel drive', 'Тежко, задно предаване'], paint: true,
    d: { a: 1.851, b: 1.848, track: .737, R: .313, hl: 3.08, hw: .933, ox: -.57, len: 6.2, width: 1.906, height: 2.062, eye: [-.206, 1.882, -.332], bonnet: [1.951, 2.009, 0], beam: 2.435, cabin: false },
    p: { m: 3300, cg: .9, sag: .12, damp: 1, arb: 1.4, mu: .92, drive: [0, 1], tq: 1.75, red: 3800, gears: [4.9, 2.9, 1.8, 1.3, 1.0, .78], final: 4.1, area: 2.6, brk: 2.0, lock: .55, srate: .75, vmax: 31, track: .86, snd: [.5, .65] } },
];
export const byKey = k => TYPES.find(t => t.key === k), byId = i => TYPES[i] || TYPES[0];

/** The physics measures of one type for vehicle.js (type 0: the measures of assets/car.glb). */
export function config(type) {
  const T = typeof type === 'string' ? byKey(type) : byId(type); if (!T || !T.p) return { ...GLB_CAR }; const { d, p } = T, B = CAR, wb = d.a + d.b, m = p.m, r = m / B.m, g = 9.81;
  const kf = m * g * d.b / wb / 2 / (p.sag + .01), kr = m * g * d.a / wb / 2 / (p.sag + .02), sf = Math.sqrt(kf * m / (B.k[0] * B.m)) * p.damp, sr = Math.sqrt(kr * m / (B.k[1] * B.m)) * p.damp, W = d.width, H = d.height, L = d.len, bw = d.R / B.R;
  return { ...B, m, I: [B.I[0] * r * (W * W + H * H) / (1.8 * 1.8 + 1.45 * 1.45), B.I[1] * r * (L * L + H * H) / (4.1 * 4.1 + 1.45 * 1.45), B.I[2] * r * (L * L + W * W) / (4.1 * 4.1 + 1.8 * 1.8)], a: d.a, b: d.b, track: p.track, cg: p.cg, R: d.R, Iw: B.Iw * bw * bw * (m > 2500 ? 1.8 : 1), hl: d.hl, hw: d.hw, ox: d.ox,
    k: [kf, kr], bump: [B.bump[0] * sf, B.bump[1] * sr], rebound: [B.rebound[0] * sf, B.rebound[1] * sr], arb: [B.arb[0] * kf / B.k[0] * p.arb, B.arb[1] * kr / B.k[1] * p.arb], mu: p.mu, peakA: p.peakA ?? B.peakA, drive: p.drive,
    brake: B.brake.map(v => v * r * bw * p.brk), hand: B.hand * r * bw, red: p.red, rs: p.red / 6400, tq: p.tq, gears: p.gears, final: p.final, area: p.area, lock: p.lock, srate: p.srate, vmax: p.vmax,
    zr: [-(p.cg - .28), Math.min(1.3, H - p.cg - .15)], box: [d.hl * .97, d.hw * .9, -(p.cg - .22), Math.max(.85, H - p.cg - .2)], type: T.id };
}

// ---- the models (browser only)
const cache = new Map();
/** Reads one baked file: {head, parts: {name: {V, I, pos Int16 x4, nrm Int8 x4, look Uint8 x4, idx Uint16}}}. */
export async function readBin(url) {
  const b = await fetch(url).then(q => { if (!q.ok) throw new Error(q.status + ' ' + url); return q.arrayBuffer(); }), n = new DataView(b).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))); let o = 4 + n; const parts = {};
  const cut = (T, k) => { const a = new T(b, o, k); o += Math.ceil(a.byteLength / 4) * 4; return a; };
  for (const [k, [V, I]] of Object.entries(head.parts)) parts[k] = { V, I, pos: cut(Int16Array, V * 4), nrm: cut(Int8Array, V * 4), look: cut(Uint8Array, V * 4), idx: cut(Uint16Array, I) }; return { head, parts };
}
/** Next to this module: engine/../assets/vehicles/KEY.bin (works for the test copy in /next/ as well). */
export const binUrl = id => new URL(`../assets/vehicles/${byId(id).key}.bin`, import.meta.url).href;
export function readType(id) { const u = binUrl(id); if (!cache.has(u)) cache.set(u, readBin(u).catch(e => { cache.delete(u); throw e; })); return cache.get(u); }

/** The shader of the cars of others (KEY.bin): colour and kind per vertex (kind 1 paint, 2 glass, 3 head, 4 tail, 5 reverse, 6 metal, 7/8 red/blue beacons). Own car: uniforms; others (ui/live.js): instance attributes. */
export function lookPatch(s, inst) {
  const head = inst ? 'attribute vec4 aLook, iPaint; attribute vec3 iLamp; varying vec4 vLook, vPaint; varying vec3 vLamp;\n' : 'attribute vec4 aLook; varying vec4 vLook;\n';
  s.vertexShader = head + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvLook = aLook;' + (inst ? ' vPaint = iPaint; vLamp = iLamp;' : ''));
  const pre = inst ? 'varying vec4 vLook, vPaint; varying vec3 vLamp; uniform float uTime;\n' : 'varying vec4 vLook; uniform vec4 vPaint; uniform vec3 vLamp; uniform float uTime, uBeacon;\n';
  const beacon = inst ? 'float bc = step(1.5, vLamp.z);' : 'float bc = uBeacon;', rev = inst ? 'mod(vLamp.z, 2.)' : 'vLamp.z';
  s.fragmentShader = pre + 'bool kind(float k) { return abs(vLook.a * 255. - k) < .5; }\n' + s.fragmentShader
    .replace('#include <color_fragment>', '#include <color_fragment>\nif (vPaint.a < .995 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) >= vPaint.a) discard;\ndiffuseColor.rgb = pow(vLook.rgb, vec3(2.2)) * (kind(1.) ? vPaint.rgb : vec3(1.));')
    .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = kind(1.) ? .3 : kind(2.) ? .05 : kind(6.) ? .28 : kind(0.) ? .75 : .3;')
    .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = kind(1.) ? .3 : kind(2.) ? .3 : kind(6.) ? .85 : 0.;')
    .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${beacon} float ph = fract(uTime * 2.2); if (kind(3.)) totalEmissiveRadiance += vec3(1., .9, .7) * 3. * vLamp.x; if (kind(4.)) totalEmissiveRadiance += vec3(1., .02, .01) * max(vLamp.y * 3.2, vLamp.x * .9); if (kind(5.)) totalEmissiveRadiance += vec3(2. * ${rev}); if (kind(7.)) totalEmissiveRadiance += vec3(1., .04, .02) * 5. * bc * step(ph, .5); if (kind(8.)) totalEmissiveRadiance += vec3(.06, .18, 1.) * 6. * bc * step(.5, ph);`);
}

/** The drivable model of a type (not 0), assets/vehicles/KEY.glb made by tools/kit_vehicle.py, in the form of car.js: {root, body, wheels, fit, eye, bonnet, turn, lamps(), cam, track}.
 * The model's origin is on the ground below the centre of gravity. colour: '#rrggbb' for paintable types (materials car_body*). */
export const glbUrl = id => new URL(`../assets/vehicles/${byId(id).key}.glb`, import.meta.url).href;
export async function buildVehicle(id, colour = '#c8202a') {
  const THREE = await import('three'), { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js'), T = byId(id), d = T.d, g = (await new GLTFLoader().loadAsync(glbUrl(id))).scene, root = new THREE.Group(), body = new THREE.Group(), find = n => g.getObjectByName(n), M = [];
  g.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material)) if (!M.includes(m)) M.push(m); }); g.updateMatrixWorld(true);
  const wheels = ['wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr'].map(n => { const w = find(n), o = new THREE.Group(), s = new THREE.Group(), q = w.clone(); w.removeFromParent(); q.position.set(0, 0, 0); s.add(q); o.add(s); o.userData.spin = s; root.add(o); return o; }); body.add(g); root.add(body);
  const of = p => M.filter(m => m.name.startsWith(p)), paints = of('car_body'), head = of('car_head'), tail = of('car_tail'), rev = of('car_reverse'), br = of('car_beacon_r'), bb = of('car_beacon_b'), sn = find('steering_wheel'), sq = sn?.quaternion.clone(), ax = new THREE.Vector3(0, 1, 0), tq = new THREE.Quaternion();
  const set = (L, c, v) => { for (const m of L) { m.emissive.set(c); m.emissiveIntensity = v; } }, paint = c => { if (T.paint) for (const m of paints) m.color.set(c); }; paint(colour);
  for (const m of M) if (m.transparent) m.depthWrite = false;
  const L = d.len, H = d.height, t0 = performance.now();
  return { root, body, wheels, fit: config(id), cabin: d.cabin, hoodBody: true, type: id, eye: d.eye, bonnet: d.bonnet, track: d.track, paint, beam: d.beam, cam: { near: Math.max(4.4, L + .3), R: 5.8 * Math.pow(L / 4.3, .8) + Math.max(0, H - 1.5) * 1.6, h: .95 + Math.max(0, H - 1.5) * .75 }, snd: T.p.snd,
    turn: sn ? a => sn.quaternion.copy(sq).multiply(tq.setFromAxisAngle(ax, a)) : null,
    lamps(n, b, r, bc) { set(head, '#fff3da', n * 3); set(tail, '#ff1a12', b ? 3.2 : n * .9); set(rev, '#ffffff', r ? 2 : 0); const ph = ((performance.now() - t0) / 1000 * 2.2) % 1; set(br, '#ff2a1a', bc && ph < .5 ? 5 : 0); set(bb, '#2a50ff', bc && ph >= .5 ? 6 : 0); } };
}
