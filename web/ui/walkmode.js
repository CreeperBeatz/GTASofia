// Walk mode in third person: a person you can see, a camera over the shoulder that does not go into walls, and guns.
// install(ks) only adds the hooks and the small interface; the person, the clips and the guns load the first time someone walks.
// Keys while walking: V first/third person, Space jump, C crouch, 1 pistol, 2 rifle, Q or 0 put away, R reload, N another person, H keys.
// Mouse: right button aims, left button fires, wheel brings the camera nearer or farther. Bullets hit the city only, never people.
import { bg, onLang } from './text.js';

const S = {
  pistol: ['Pistol', 'Пистолет'], rifle: ['Rifle', 'Автомат'], reload: ['Reloading…', 'Презареждане…'], empty: ['Empty: press R', 'Празно: натиснете R'], loading: ['Loading the walker…', 'Зарежда се пешеходецът…'],
  keys: ['Keys', 'Клавиши'], kView: ['first / third person', 'от първо / трето лице'], kJump: ['jump', 'скок'], kCrouch: ['crouch', 'клякане'], kRun: ['run', 'бягане'],
  kGuns: ['pistol, rifle', 'пистолет, автомат'], kAway: ['put the gun away', 'прибери оръжието'], kAim: ['aim', 'прицел'], kFire: ['fire', 'стрелба'], kReload: ['reload', 'презареждане'], kLook: ['another person', 'друг човек'], kZoom: ['camera nearer, farther', 'камера по-близо, по-далеч'], kHelp: ['show or hide this list', 'покажи или скрий този списък'], kExit: ['back to flying', 'обратно към полета'], kCar: ['get into your parked car', 'качи се в паркираната си кола'], getIn: ['F: get into the car', 'F: качи се в колата'],
  mouseR: ['right button', 'десен бутон'], mouseL: ['left button', 'ляв бутон'], wheel: ['wheel', 'колелце'],
  only: ['Bullets hit only the city, never other people.', 'Куршумите удрят само града, никога други хора.'],
};
const say = k => S[k][bg() ? 1 : 0];
const CSS = `
#wk-cross { position: fixed; left: 50%; top: 50%; width: 0; height: 0; pointer-events: none; z-index: 3; opacity: 0; transition: opacity .15s; }
#wk-cross.on { opacity: .92; }
#wk-cross i { position: absolute; background: #fff; box-shadow: 0 0 0 1px rgba(0,0,0,.55); border-radius: 1px; }
#wk-cross i:nth-child(1), #wk-cross i:nth-child(2) { width: 2px; height: 7px; left: -1px; }
#wk-cross i:nth-child(3), #wk-cross i:nth-child(4) { height: 2px; width: 7px; top: -1px; }
#wk-cross b { position: absolute; left: -1.5px; top: -1.5px; width: 3px; height: 3px; border-radius: 50%; background: #fff; box-shadow: 0 0 0 1px rgba(0,0,0,.5); }
#wk-cross.hit b { background: #ffb44d; }
#wk-ammo { position: fixed; right: var(--gap); bottom: calc(40px + var(--safe)); padding: 7px 12px 8px; min-width: 132px; text-align: right; z-index: 3; pointer-events: none; display: none; }
#wk-ammo.on { display: block; }
#wk-ammo small { display: block; color: var(--ink2); font-size: 12px; letter-spacing: .02em; }
#wk-ammo b { font: 600 26px/1.05 system-ui, sans-serif; font-variant-numeric: tabular-nums; }
#wk-ammo span { color: var(--ink2); font: 500 15px system-ui, sans-serif; font-variant-numeric: tabular-nums; }
#wk-ammo em { display: block; height: 3px; margin-top: 5px; border-radius: 2px; background: rgba(255,255,255,.14); overflow: hidden; font-style: normal; }
#wk-ammo em i { display: block; height: 100%; width: 0; background: var(--amber); }
#wk-ammo.low b { color: #ff8a6a; }
#wk-keys { position: fixed; right: var(--gap); bottom: calc(118px + var(--safe)); padding: 9px 13px 10px; z-index: 3; font-size: 13px; display: none; max-width: 320px; pointer-events: none; }
#wk-keys.on { display: block; }
#wk-keys h4 { margin: 0 0 5px; font-size: 13px; color: var(--ink2); font-weight: 600; }
#wk-keys dl { display: grid; grid-template-columns: auto 1fr; gap: 3px 10px; margin: 0; }
#wk-keys dt { text-align: right; white-space: nowrap; }
#wk-keys dd { margin: 0; color: var(--ink2); }
#wk-keys kbd { display: inline-block; min-width: 18px; padding: 0 5px; border: 1px solid rgba(255,255,255,.25); border-radius: 4px; font: 600 11px/17px system-ui, sans-serif; text-align: center; margin-left: 2px; }
#wk-keys p { margin: 6px 0 0; font-size: 12px; color: var(--ink2); }
#wk-wait { position: fixed; left: 50%; top: 58%; transform: translateX(-50%); padding: 6px 12px; font-size: 13px; z-index: 3; pointer-events: none; display: none; }
#wk-wait.on { display: block; }
body.touch #wk-keys, body.touch #wk-ammo, body.touch #wk-cross { display: none; }
`;

export function install(ks) { if (ks.walk) return ks.walk; const k = new WalkMode(ks); ks.walk = k; ks.ctl.walker = k; if (ks.ctl.mode === 'walk') k.mode('walk', 'fly'); return k; }

class WalkMode {
  constructor(ks) {
    const { THREE } = ks; this.ks = ks; this.T = THREE; this.V = () => new THREE.Vector3();
    const st = (k, v) => { try { if (v === undefined) return localStorage[k]; localStorage[k] = v; } catch {} };
    this.store = st; this.third = st('walkView') !== '1'; this.zoom = clamp(+st('walkZoom') || 3.4, 1.6, 8); this.look = st('walkLook') != null ? +st('walkLook') : Math.floor(Math.random() * 4);
    this.aimBtn = false; this.aimW = 0; this.crouch = false; this.dist = null; this.pivotY = null; this.heading = 0; this.hold = 0; this.back = 0; this.seen = false; this.shotAt = -9;
    this.cam = this.V(); this.pivot = this.V(); this.dir = this.V(); this.tmp = this.V();
    const css = document.createElement('style'); css.textContent = CSS; document.head.append(css);
    const el = (tag, id, cls, html) => { const e = document.createElement(tag); e.id = id; if (cls) e.className = cls; if (html) e.innerHTML = html; document.body.append(e); return e; };
    this.cross = el('div', 'wk-cross', '', '<i></i><i></i><i></i><i></i><b></b>'); this.ammo = el('div', 'wk-ammo', 'p', '<small></small><b></b> <span></span><em><i></i></em>'); this.keys = el('div', 'wk-keys', 'p'); this.wait = el('div', 'wk-wait', 'p');
    this.ammo.setAttribute('aria-live', 'off'); this.keys.setAttribute('role', 'note');
    onLang(() => { this.paintKeys(); this.wait.textContent = say('loading'); this.hudAt = 0; });
    document.addEventListener('pointerlockchange', () => { if (!this.locked) { this.G?.trigger(false); this.freed = performance.now(); } });
  }
  get locked() { return document.pointerLockElement === this.ks.renderer.domElement; }
  get armed() { return !!this.G?.cur; }
  /** controls.js: Esc that only lets the mouse go must not also end the walk */
  escape() { if (this.locked) { document.exitPointerLock?.(); return true; } return performance.now() - (this.freed || -1e4) < 400; }
  /** controls.js: a left click on the picture opens nothing while a gun is out */
  get blocksPick() { return this.armed; }
  get aiming() { return this.armed && this.aimBtn; }
  paintKeys() {
    const r = (keys, t) => `<dt>${keys.map(k => `<kbd>${k}</kbd>`).join('')}</dt><dd>${say(t)}</dd>`;
    this.keys.innerHTML = `<h4>${say('keys')}</h4><dl>${r(['Shift'], 'kRun')}${r(['Space'], 'kJump')}${r(['C'], 'kCrouch')}${r(['V'], 'kView')}${r(['1', '2'], 'kGuns')}${r(['Q', '0'], 'kAway')}<dt><kbd>${say('mouseR')}</kbd></dt><dd>${say('kAim')}</dd><dt><kbd>${say('mouseL')}</kbd></dt><dd>${say('kFire')}</dd>${r(['R'], 'kReload')}<dt><kbd>${say('wheel')}</kbd></dt><dd>${say('kZoom')}</dd>${r(['F'], 'kCar')}${r(['N'], 'kLook')}${r(['H'], 'kHelp')}${r(['Esc'], 'kExit')}</dl><p>${say('only')}</p>`;
  }
  // ---- loading, only when walking
  ensure() {
    if (this.loading) return this.loading; const ks = this.ks;
    this.loading = Promise.all([import('../engine/walker.js'), import('../engine/weapons.js')]).then(async ([a, b]) => {
      this.W = new a.Walker({ scene: ks.scene }); this.G = new b.Weapons({ scene: ks.scene, world: ks.world, city: ks.city, ks }); this.W.onLook = w => this.G.attach(w); this.G.onShot = () => { this.shotAt = performance.now(); };
      await Promise.all([this.W.load(this.look), this.G.load()]); this.G.attach(this.W); this.ready = true;
    }).catch(e => { console.warn('walker', e); this.failed = true; });
    return this.loading;
  }
  // ---- hooks called by controls.js
  mode(m, old) {
    if (m === 'walk') { this.ensure(); this.dist = null; this.pivotY = null; this.heading = this.ks.ctl.yaw; if (this.W) this.W.heading = this.heading; if (!this.seen && !document.body.classList.contains('touch')) { this.seen = true; this.keys.classList.add('on'); clearTimeout(this.keysT); this.keysT = setTimeout(() => this.keys.classList.remove('on'), 12000); } }
    else if (old === 'walk') { this.G?.holster(); this.G?.trigger(false); this.W?.show(false); this.aimBtn = false; this.crouch = false; if (this.locked) document.exitPointerLock?.(); this.keys.classList.remove('on'); this.wait.classList.remove('on'); this.paint(true); if (this.G) this.G.update(0, { cam: this.ks.cam, fp: false }); }
  }
  key(code) {
    const G = this.G, phone = document.body.classList.contains('touch');
    switch (code) {
      case 'KeyV': this.third = !this.third; this.store('walkView', this.third ? '0' : '1'); this.dist = null; return true;
      case 'KeyC': this.crouch = !this.crouch; return true;
      case 'KeyH': this.keys.classList.toggle('on'); clearTimeout(this.keysT); return true;
      case 'KeyN': if (!this.W?.ready) return true; this.look = (this.look + 1) % 4; this.store('walkLook', this.look); this.W.load(this.look).then(() => this.G.attach(this.W)); return true;
      case 'Digit1': case 'Digit2': if (phone) return false; this.ensure(); G?.select(code === 'Digit1' ? 'pistol' : 'rifle'); return true;
      case 'Digit0': G?.holster(); if (this.locked) document.exitPointerLock?.(); return true;
      case 'KeyQ': if (phone) return false; this.ensure(); G?.toggle(); if (!G?.cur && this.locked) document.exitPointerLock?.(); return true;
      case 'KeyR': G?.reload(); return true;
      case 'KeyF': { const c = this.car(); if (!c) return false; const ctl = this.ks.ctl; ctl.body.x = c.x; ctl.body.z = -c.y; ctl.yaw = c.yaw; ctl.setMode('drive'); return true; }      // the parked car of ui/garage.js (ks.vehicles)
    }
    return false;
  }
  button(b, down) {
    if (!this.G) return false;
    if (b === 2) { this.aimBtn = down && this.armed; return this.armed; }
    if (b === 0) { if (!this.armed) return false; this.G.trigger(down); if (down && !this.locked && matchMedia('(pointer: fine)').matches) { try { const p = this.ks.renderer.domElement.requestPointerLock?.(); p?.catch?.(() => {}); } catch {} } return true; }
    return false;
  }
  /** the own parked car within reach, from the vehicles helper (ks.vehicles.nearest) */
  car() { const b = this.ks.ctl.body; try { return this.ks.drive && this.ks.vehicles?.nearest?.(b.x, -b.z, 4.5) || null; } catch { return null; } }
  wheel(dy) { if (!this.third) return false; this.zoom = clamp(this.zoom * Math.exp(dy * .0011), 1.6, 8); this.store('walkZoom', this.zoom.toFixed(2)); return true; }
  /** every frame, every mode: effects that are still flying, and the gun's timers */
  frame(dt) { if (this.ks.ctl.mode !== 'walk' && this.G) this.G.effects(dt); }
  /** every frame while walking, after the step: moves the person and places the camera. s from controls.js. Returns true: the camera is placed. */
  place(dt, s) {
    const { ctl, cam } = this.ks, W = this.W, G = this.G, b = ctl.body, feet = b.y - ctl.eye - (s.air || 0), air = s.air || 0, sp = Math.hypot(s.vel.x, s.vel.z);
    if (s.pad) { const t = s.pad.rt > .5; if (t !== this.padT) { this.padT = t; if (this.armed) G.trigger(t); } const a = s.pad.lt > .5; if (a !== this.padA) { this.padA = a; this.aimBtn = a && this.armed; } }
    if (this.back) { const r = this.back * (1 - Math.exp(-dt * 7)); ctl.pitch -= r; this.back -= r; if (Math.abs(this.back) < 1e-4) this.back = 0; }      // the kick of a shot comes back down by itself, most of it
    if (!this.armed) this.aimBtn = false; this.aimW += ((this.aiming ? 1 : 0) - this.aimW) * (1 - Math.exp(-dt * 12));
    const recent = performance.now() - this.shotAt < 900, aimPose = this.aiming || (this.armed && recent);
    if (aimPose) this.heading = ctl.yaw; else if (sp > .25) this.heading = Math.atan2(-s.vel.x, -s.vel.z);
    // ---- camera
    const third = this.third && W?.ready, yaw = ctl.yaw; if (third) ctl.pitch = clamp(ctl.pitch, -1.2, 1.05);
    const pitch = ctl.pitch, d = this.dir.set(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)), r = this.tmp.set(Math.cos(yaw), 0, -Math.sin(yaw));
    let near = 0;
    if (third) {
      const py = feet + (this.crouch ? 1.12 : 1.58) + air; this.pivotY = this.pivotY == null || Math.abs(py - this.pivotY) > 2.5 ? py : this.pivotY + (py - this.pivotY) * (1 - Math.exp(-dt * 14));
      const P = this.pivot.set(b.x, this.pivotY, b.z), a = this.aimW, want = lerp(this.zoom, 1.25, a), side = lerp(.42, .55, a) * Math.min(1, want / 1.4), lift = lerp(.22, .1, a);
      const end = this.cam.copy(P).addScaledVector(r, side).addScaledVector(d, -want); end.y += lift; const free = this.clearance(P, end);
      const L = P.distanceTo(end), allow = Math.max(.15, free - .22), f = L > 0 ? allow / L : 1; this.dist = this.dist == null || f < this.dist ? Math.min(1, f) : this.dist + (Math.min(1, f) - this.dist) * (1 - Math.exp(-dt * 3.5));
      cam.position.lerpVectors(P, end, this.dist); const gz = this.groundAt(cam.position.x, -cam.position.z, cam.position.y); if (cam.position.y < gz + .25) cam.position.y = gz + .25;
      near = cam.position.distanceTo(P) * Math.max(0, d.dot(this.tmp.copy(P).sub(cam.position).normalize())) * .98;
      W.show(cam.position.distanceTo(P) > .6);
    } else { cam.position.set(b.x, b.y - (this.crouch ? .55 : 0), b.z); W?.show(false); }
    // ---- the person
    if (W?.ready) W.update(dt, { x: b.x, y: feet + air, z: b.z, heading: this.heading, speed: sp, air, vy: s.vy, crouch: this.crouch && !air, arm: this.armed ? 1 : 0, aim: aimPose ? 1 : 0, pitch, shot: G ? G.shot : 9, reload: G ? G.reload01 : -1, jumped: s.jumped, landed: s.landed, aimAt: (this.aimAt ||= this.V()).copy(cam.position).addScaledVector(d, 40) });
    // ---- guns
    if (G) { const c = { cam, fp: !third, dir: (this._cd ||= this.V()).copy(d), from: (this._cf ||= this.V()).copy(cam.position), near: Math.max(.2, near), aim: this.aimW, can: !!(W?.ready && G.guns[G.cur]), recoil: (p, y) => { ctl.pitch = clamp(ctl.pitch + p, -1.45, 1.3); ctl.yaw += y; this.back += p * .65; } }; cam.rotation.set(ctl.pitch, ctl.yaw, 0, 'YXZ'); cam.updateMatrixWorld(); G.update(dt, c); }
    const now = performance.now(); if (now - (this.carAt || 0) > 400) { this.carAt = now; this.near = !document.body.classList.contains('touch') && !!this.car(); }
    this.wait.classList.toggle('on', (!!this.loading && !this.ready && !this.failed) || this.near); const wt = this.near && this.ready ? say('getIn') : say('loading'); if (this.wait.textContent !== wt) this.wait.textContent = wt;
    this.paint(false); return true;
  }
  /** How far the camera can go from the pivot towards the wanted spot before it meets a wall, a roof or the ground. */
  clearance(a, b) {
    const L = a.distanceTo(b), n = Math.max(2, Math.ceil(L / .12)), p = this._cp ||= this.V(), g = this.ks.ground, C = this.ks.city;
    const solid = (x, y, z) => { if (g?.ready?.(x, y)) return g.solid(x, y, z); const o = C.at(x, y); return z < C.z(x, y) + .1 || !!(o && z < C.z(x, y) + (o.h || 0)); };
    for (let i = 1; i <= n; i++) { p.lerpVectors(a, b, i / n); const x = p.x, y = -p.z, z = p.y; if (solid(x, y, z) || solid(x, y, z - .18) || solid(x, y, z + .18)) return L * (i - 1) / n; }
    return L + .22;
  }
  groundAt(x, y, z) { const g = this.ks.ground; return g?.ready?.(x, y) ? g.z(x, y, z) : this.ks.city.z(x, y); }
  paint(off) {
    const G = this.G, on = !off && this.ks.ctl.mode === 'walk' && !!G?.cur, now = performance.now();
    this.cross.classList.toggle('on', on && (this.aiming || !this.third || performance.now() - this.shotAt < 900 || this.locked)); this.ammo.classList.toggle('on', on);
    if (!on || now - (this.hudAt || 0) < 80) return; this.hudAt = now; const k = G.cur, a = G.ammo[k], g = (this.gunInfo ||= {}), rl = G.reload01;
    const txt = [say(k) + (rl >= 0 ? ' · ' + say('reload') : a.mag === 0 ? ' · ' + say('empty') : ''), String(a.mag), '/ ' + a.spare];
    if (g.t !== txt.join()) { g.t = txt.join(); const [s, b, sp] = this.ammo.children; s.textContent = txt[0]; b.textContent = txt[1]; sp.textContent = txt[2]; this.ammo.classList.toggle('low', a.mag < 4); }
    this.ammo.querySelector('em i').style.width = rl >= 0 ? Math.round(rl * 100) + '%' : '0';
    const gap = 4 + Math.round((G.bloom || 0) * 260 + (1 - this.aimW) * 5), [t, bt, l, rr] = this.cross.children; t.style.top = -(gap + 7) + 'px'; bt.style.top = gap + 'px'; l.style.left = -(gap + 7) + 'px'; rr.style.left = gap + 'px';
  }
}
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lerp = (a, b, t) => a + (b - a) * t;
