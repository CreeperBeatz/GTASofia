// Camera: fly, walk, drive; keyboard, mouse, touch and gamepad. The camera only moves when the visitor does something.
import * as THREE from 'three';
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), wrap = a => ((a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI, $ = i => document.getElementById(i), V = () => new THREE.Vector3();
const typing = e => /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName);
export class Controls {
  constructor({ cam, el, city, reduced }) {
    Object.assign(this, { cam, el, city, reduced, yaw: 0, pitch: -.35, mode: 'fly', key: new Set(), vel: V(), flight: null, active: 0, sense: -1, drive: null, onMode: null, onPick: null, onHome: null, shortcuts: {}, stick: { x: 0, y: 0 }, pedal: { gas: 0, brake: 0, steer: 0 }, push: 0, pan: [0, 0], eye: 1.7, limit: [-30000, -30000, 34000, 30000], body: V(), jump: { h: 0, v: 0 }, hop: 0, walker: null });      // body: the walker's eyes (the camera can be behind him); walker: third person and guns (ui/walkmode.js)
    this.input = { throttle: 0, brake: 0, steer: 0, handbrake: false, horn: false, lookX: 0, lookY: 0, view: 0, reset: 0 };
    addEventListener('keydown', e => {
      if (e.code === 'Escape') { if (this.mode === 'walk' && this.walker?.escape()) e.stopImmediatePropagation(); return; } if (typing(e) || e.ctrlKey || e.metaKey || e.altKey) return; if (this.mode === 'walk' && this.walker && !e.repeat && !document.querySelector('dialog[open]') && this.walker.key(e.code)) { e.preventDefault(); return; } const f = this.shortcuts[e.code]; if (f && !e.repeat) { if (f() !== false) e.preventDefault(); return; }
      if (e.target.tagName === 'BUTTON' && (e.code === 'Space' || e.code === 'Enter')) return; if (document.querySelector('dialog[open]')) return;
      if (!this.key.has(e.code)) { if (e.code === 'KeyC') this.input.view++; if (e.code === 'KeyR') this.input.reset++; if (e.code === 'Space' && this.mode === 'walk') this.hop = performance.now(); } this.key.add(e.code); if (/^(Arrow|Space|Page)/.test(e.code)) e.preventDefault(); if (/^(Key[WASDQE]|Arrow|Space)/.test(e.code)) this.stop();
    });
    addEventListener('keyup', e => this.key.delete(e.code)); addEventListener('blur', () => this.key.clear()); this.pointer(); this.touchPads();
  }
  stop() { this.flight = null; this.active = performance.now(); }
  get busy() { return !!this.flight || performance.now() - this.active < 2500; }
  // ---- mouse and fingers on the picture
  pointer() {
    const el = this.el, P = new Map(); let moved = 0, two = null, last = 0;
    el.addEventListener('pointerdown', e => { try { el.setPointerCapture(e.pointerId); } catch {} P.set(e.pointerId, [e.clientX, e.clientY]); if (P.size === 1) moved = 0; else moved = 99; two = null; el.focus({ preventScroll: true }); });
    el.addEventListener('pointermove', e => {
      const p = P.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; moved += Math.abs(dx) + Math.abs(dy); if (moved < 4) return;
      if (P.size > 1) { const [a, b] = [...P.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; if (two) { this.push += (d - two[0]) * .9; this.pan[0] -= m[0] - two[1]; this.pan[1] += m[1] - two[2]; } two = [d, ...m]; this.stop(); return; }
      this.stop(); if (this.mode === 'drive') { this.input.lookX = clamp(this.input.lookX - dx * .006, -1, 1); this.input.lookY = clamp(this.input.lookY + dy * .006, -1, 1); return; }
      const k = (e.pointerType === 'touch' ? .0046 : .0032) * this.cam.fov / 60 * -this.sense; if ((e.buttons & 6) && this.mode === 'fly') { this.pan[0] -= dx; this.pan[1] += dy; } else { this.yaw += dx * k; this.pitch = clamp(this.pitch + dy * k, -1.5, 1.35); }
    });
    const up = e => { if (!P.delete(e.pointerId)) return; two = null; if (e.type === 'pointerup' && moved < 6 && !P.size && e.button === 0 && !(this.mode === 'walk' && this.walker?.blocksPick)) { const now = performance.now(), dbl = now - last < 320; last = dbl ? 0 : now; this.onPick?.(e.clientX, e.clientY, dbl); } if (this.mode === 'drive' && !P.size) this.input.lookX = this.input.lookY = 0; };
    el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('contextmenu', e => e.preventDefault());
    el.addEventListener('mousedown', e => { if (this.mode === 'walk') this.walker?.button(e.button, true); }); addEventListener('mouseup', e => { if (this.mode === 'walk') this.walker?.button(e.button, false); });      // mouse events, not pointer events: a second button pressed while one is held (aim, then fire) only comes this way
    addEventListener('mousemove', e => { if (this.mode !== 'walk' || document.pointerLockElement !== el) return; const k = .0021 * this.cam.fov / 60; this.yaw -= e.movementX * k; this.pitch = clamp(this.pitch + e.movementY * k * this.sense, -1.5, 1.35); this.stop(); });      // a gun out: the mouse is caught and turns the view like in games
    el.addEventListener('wheel', e => { e.preventDefault(); if (this.mode === 'drive') return; if (this.mode === 'walk' && this.walker?.wheel(e.deltaY * (e.deltaMode ? 30 : 1))) return; this.stop(); this.push -= clamp(e.deltaY * (e.deltaMode ? 30 : 1), -240, 240) * .55; }, { passive: false });
  }
  // ---- thumb stick and pedals for phones
  touchPads() {
    const st = $('stick'), kn = $('knob'); let id = null; const set = e => { const r = st.getBoundingClientRect(), R = r.width / 2 - 8; let x = e.clientX - r.left - r.width / 2, y = e.clientY - r.top - r.height / 2; const l = Math.hypot(x, y), k = l > R ? R / l : 1; x *= k; y *= k; kn.style.transform = `translate(${x}px,${y}px)`; this.stick.x = x / R; this.stick.y = -y / R; this.stop(); };
    st.addEventListener('pointerdown', e => { id = e.pointerId; st.setPointerCapture(id); set(e); }); st.addEventListener('pointermove', e => { if (e.pointerId === id) set(e); }); const end = e => { if (e.pointerId !== id) return; id = null; this.stick.x = this.stick.y = 0; kn.style.transform = ''; }; st.addEventListener('pointerup', end); st.addEventListener('pointercancel', end);
    for (const [i, k] of [['gas', 'gas'], ['brk', 'brake']]) { const b = $(i), f = v => e => { e.preventDefault(); this.pedal[k] = v; this.active = performance.now(); }; b.addEventListener('pointerdown', f(1)); for (const n of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(n, f(0)); b.addEventListener('contextmenu', e => e.preventDefault()); }
  }
  pad() { const g = [...(navigator.getGamepads?.() || [])].find(p => p?.connected && p.mapping === 'standard'); if (!g) return null; const d = v => Math.abs(v) < .14 ? 0 : (v - Math.sign(v) * .14) / .86, b = i => g.buttons[i]?.value || 0, pr = i => g.buttons[i]?.pressed; const now = [pr(3), pr(1), pr(8)], old = this.padOld || []; this.padOld = now; const hit = i => now[i] && !old[i]; return { x: d(g.axes[0]), y: -d(g.axes[1]), lx: d(g.axes[2]), ly: d(g.axes[3]), rt: b(7), lt: b(6), a: pr(0), lb: pr(4), rb: pr(5), run: pr(10), view: hit(0), reset: hit(1) }; }
  // ---- modes
  setMode(m) {
    if (m === 'drive' && !this.drive) m = 'fly'; const old = this.mode, p = this.cam.position; if (m === old && this.ready) return; this.flight = null; this.vel.set(0, 0, 0); this.ready = true;
    if (old === 'walk' && m !== 'walk') { if (m === 'drive') p.copy(this.body); this.jump.h = this.jump.v = 0; }
    if (old === 'drive' && m !== 'drive') { const q = this.drive.exit?.(); if (q) { p.set(q.x, this.city.z(q.x, q.y, p.y) + this.eye, -q.y); this.yaw = q.yaw ?? this.yaw; } else { const r = new THREE.Euler().setFromQuaternion(this.cam.quaternion, 'YXZ'); this.yaw = r.y; } this.pitch = -.12; }
    this.mode = m;
    // out of a car with the walker: beside the driver's door, not inside the car
    if (m === 'walk') { const a = old === 'fly' && this.high > 60 ? this.ahead() : [p.x, -p.z], [x, y] = old === 'drive' && this.walker ? this.city.walk(a[0], a[1], a[0] - Math.cos(this.yaw) * 1.9, a[1] - Math.sin(this.yaw) * 1.9, .35) : this.city.free(...a); p.x = x; p.z = -y; this.body.copy(p); this.walkZ = null; this.jump.h = this.jump.v = 0; this.pitch = clamp(this.pitch, -.15, .5); }
    this.walker?.mode(m, old);
    if (m === 'fly' && old !== 'fly' && this.high < 12) { const z = this.city.z(p.x, -p.z, p.y); this.fly({ x: p.x + Math.sin(this.yaw) * 45, y: -p.z - Math.cos(this.yaw) * 45, z: z + 42, yaw: this.yaw, pitch: -.42 }, { dur: 1.3, arch: 0 }); }
    if (m === 'drive') this.drive.enter(p.x, -p.z, this.yaw); this.onMode?.(m);
  }
  /** Point on the ground in the middle of the picture (for walking down from high above). */
  ahead() { const p = this.cam.position, d = this.cam.getWorldDirection(V()); if (d.y > -.12) return [p.x + d.x * 120, -(p.z + d.z * 120)]; for (let k = 5; k < 3000; k += 5) if (p.y + d.y * k < this.city.z(p.x + d.x * k, -(p.z + d.z * k))) return [p.x + d.x * k, -(p.z + d.z * k)]; return [p.x, -p.z]; }
  get high() { return this.cam.position.y - this.city.z(this.cam.position.x, -this.cam.position.z, this.cam.position.y); }
  // ---- flights
  /** One smooth flight. Any key or drag stops it. */
  fly(to, { dur, arch = 1, slow = 1 } = {}) {
    if (this.mode !== 'fly') this.setMode('fly'); const a = this.cam.position.clone(), b = new THREE.Vector3(to.x, to.z, -to.y), d = a.distanceTo(b); this.vel.set(0, 0, 0);
    if (this.reduced()) { const f = $('fade'); f.classList.add('on'); setTimeout(() => { this.cam.position.copy(b); this.yaw = to.yaw; this.pitch = to.pitch; f.classList.remove('on'); }, 220); return; }
    this.flight = { t: 0, a, b, y0: this.yaw, dy: wrap(to.yaw - this.yaw), p0: this.pitch, p1: to.pitch, dur: (dur || clamp(1.1 + Math.log2(1 + d / 120) * .85, 1.2, 7)) * slow, arch: arch * Math.min(700, Math.max(0, d - 400) * .13), to };
  }
  /** Good view of a spot: from the south, sun from behind or the side. */
  look(x, y, dist = 150, high = 80, opt = {}) { const a = opt.yaw ?? this.yaw, z = this.city.z(x, y); this.fly({ x: x + Math.sin(a) * dist, y: y - Math.cos(a) * dist, z: z + high, yaw: a, pitch: -Math.atan2(high - 6, dist) }, opt); }
  area(b, opt = {}) { const s = Math.max(b[2] - b[0], b[3] - b[1]); this.look((b[0] + b[2]) / 2, (b[1] + b[3]) / 2 - s * .03, s * .92, s * .52, { yaw: 0, ...opt }); }
  // ---- every frame
  update(dt) {
    this.walker?.frame(dt); const k = c => this.key.has(c) ? 1 : 0, g = this.pad(), p = this.cam.position, I = this.input; if (g && (g.x || g.y || g.lx || g.ly || g.rt || g.lt || g.a)) this.stop();
    let s = clamp(k('KeyD') + k('ArrowRight') - k('KeyA') - k('ArrowLeft') + this.stick.x + (g?.x || 0), -1, 1), f = clamp(k('KeyW') + k('ArrowUp') - k('KeyS') - k('ArrowDown') + this.stick.y + (g?.y || 0), -1, 1);
    if (this.mode === 'drive') {
      const tr = this.stick.x; I.steer = clamp(k('KeyD') + k('ArrowRight') - k('KeyA') - k('ArrowLeft') + tr + (g?.x || 0), -1, 1); I.throttle = Math.max(k('KeyW'), k('ArrowUp'), this.pedal.gas, g?.rt || 0); I.brake = Math.max(k('KeyS'), k('ArrowDown'), this.pedal.brake, g?.lt || 0); I.handbrake = !!(k('Space') || g?.a); I.horn = !!(k('KeyH')); if (g) { I.lookX = -g.lx; I.lookY = g.ly; if (g.view) I.view++; if (g.reset) I.reset++; }
      if (this.cam.near > .16) { this.cam.near = .15; this.cam.updateProjectionMatrix(); } this.drive.update(dt); return;      // from a high flight straight into the car: the near limit of the flight would cut the car open
    }
    if (g) { this.yaw -= g.lx * dt * 2; this.pitch = clamp(this.pitch - g.ly * dt * 1.6, -1.5, 1.35); }
    const F = this.flight; if (F) {
      F.t = Math.min(1, F.t + dt / F.dur); const t = F.t, e = t * t * t * (t * (t * 6 - 15) + 10); p.lerpVectors(F.a, F.b, e); p.y += F.arch * Math.sin(Math.PI * e); const gz = this.city.z(p.x, -p.z) + 14; if (p.y < gz && t < .97) p.y = gz; this.yaw = F.y0 + F.dy * e; this.pitch = F.p0 + (F.p1 - F.p0) * e - .10 * Math.sin(Math.PI * e) * Math.min(1, F.arch / 200); if (t === 1) this.flight = null;
    } else if (this.mode === 'walk') {
      const W = this.walker, J = this.jump, air = J.h > 0 || J.v > 0, slow = (W?.aiming ? .6 : 1) * (W?.crouch ? .5 : 1), run = (k('ShiftLeft') || k('ShiftRight') || g?.run || g?.a) && !W?.aiming ? 2.6 : 1, sp = 1.9 * run * (this.stick.y > .9 ? 1.6 : 1) * slow, l = Math.max(1, Math.hypot(s, f)); s /= l; f /= l; const c = Math.cos(this.yaw), n = Math.sin(this.yaw), q = 1 - Math.exp(-dt * (air ? 1.5 : 9)); this.vel.x += ((s * c - f * n) * sp - this.vel.x) * q; this.vel.z += ((-s * n - f * c) * sp - this.vel.z) * q; this.vel.y = 0;
      let jumped = false, landed = false; if (this.hop && performance.now() - this.hop < 600 && !air && this.walkZ != null) { J.v = 4.3; jumped = true; } this.hop = 0;      // a jump: about 0.75 m high
      if (J.v || J.h > 0) { J.v -= 11.5 * dt; J.h += J.v * dt; if (J.h <= 0) { J.h = 0; landed = J.v < -2; J.v = 0; } }
      let mx = this.vel.x * dt, mz = this.vel.z * dt; if (this.push) { const w = clamp(this.push * .02, -1.2, 1.2) * Math.min(1, dt * 10); mx -= n * w; mz -= c * w; this.push *= Math.exp(-dt * 10); if (Math.abs(this.push) < .5) this.push = 0; } this.pan[0] = this.pan[1] = 0;
      this.step(mx, -mz, dt); const b = this.body;
      if (!W?.place(dt, { vel: this.vel, air: J.h, vy: J.v, jumped, landed, pad: g })) p.copy(b);
    } else {
      const h = Math.max(2, this.high), run = k('ShiftLeft') || k('ShiftRight') || g?.run || g?.rb ? 3.2 : 1, sp = (9 + Math.min(h, 900) * .62) * run, u = k('KeyE') + k('Space') + k('PageUp') - k('KeyQ') - k('PageDown') + (g ? g.rt - g.lt : 0), l = Math.max(1, Math.hypot(s, f, u)), E = new THREE.Euler(this.pitch, this.yaw, 0, 'YXZ');
      const w = new THREE.Vector3(s, 0, -f).applyEuler(E).multiplyScalar(sp / l); w.y += u * sp * .7 / l; this.vel.lerp(w, 1 - Math.exp(-dt * (w.lengthSq() ? 5 : 7))); if (this.vel.lengthSq() < 1e-4) this.vel.set(0, 0, 0); p.addScaledVector(this.vel, dt);
      if (this.push) { const q = this.push * (1 - Math.exp(-dt * 9)); this.push -= q; if (Math.abs(this.push) < .3) this.push = 0; p.add(new THREE.Vector3(0, 0, -q * (.04 + h * .0042)).applyEuler(E)); }
      if (this.pan[0] || this.pan[1]) { const m = .02 + h * .0019, c = Math.cos(this.yaw), n = Math.sin(this.yaw); p.x += (this.pan[0] * c - this.pan[1] * n) * m; p.z += (-this.pan[0] * n - this.pan[1] * c) * m; this.pan[0] = this.pan[1] = 0; }
      p.y = clamp(p.y, this.city.z(p.x, -p.z, p.y) + 1.6, 5200);
    }
    p.x = clamp(p.x, this.limit[0], this.limit[2]); p.z = clamp(p.z, -this.limit[3], -this.limit[1]); this.cam.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
    const near = clamp(this.high * .012, .12, 6); if (Math.abs(near - this.cam.near) > this.cam.near * .2) { this.cam.near = near; this.cam.updateProjectionMatrix(); }
  }
  /** One step of the walker. He waits where the ground is still loading, never ends up below it, stops at an edge of more than 2 m, and goes back to his last good place when a number is broken. */
  step(mx, my, dt) {
    const p = this.body, C = this.city; if (![p.x, p.z, mx, my, this.walkZ ?? 0].every(Number.isFinite)) { this.vel.set(0, 0, 0); if (!this.good) return; [p.x, p.z, this.walkZ] = this.good; mx = my = 0; this.blink(); }
    if (C.waits(p.x, -p.z)) { this.vel.set(0, 0, 0); p.y = (this.walkZ ?? C.z(p.x, -p.z)) + this.eye + this.jump.h; return; }
    const fresh = this.walkZ == null, z0 = fresh ? C.z(p.x, -p.z, p.y - this.eye) : this.walkZ; let z = C.z(p.x, -p.z, z0);
    if (mx || my) { const [x, y] = C.walk(p.x, -p.z, p.x + mx, -p.z + my, .35, z0), q = C.waits(x, y) ? NaN : C.z(x, y, z0); if (q >= z0 - 2) { p.x = x; p.z = -y; z = q; } else this.vel.set(0, 0, 0); }
    if (z0 < z - .4) { if (z0 < z - 1 && !fresh) this.blink(); this.walkZ = z; } else this.walkZ = fresh || z0 - z > 6 ? z : z0 + (z - z0) * Math.min(1, dt * 12);
    p.y = this.walkZ + this.eye + this.jump.h; if (Number.isFinite(p.x + p.y + p.z)) this.good = [p.x, p.z, this.walkZ];
  }
  blink() { const f = $('fade'); f.style.transition = 'none'; f.classList.add('on'); void f.offsetWidth; f.style.transition = ''; f.classList.remove('on'); }
  get state() { const p = this.mode === 'walk' ? this.body : this.cam.position, r = this.mode === 'drive' ? new THREE.Euler().setFromQuaternion(this.cam.quaternion, 'YXZ') : { y: this.yaw, x: this.pitch }; return [p.x.toFixed(1), (-p.z).toFixed(1), p.y.toFixed(1), wrap(r.y).toFixed(3), r.x.toFixed(3)].map(Number); }
  set state([x, y, z, yaw = 0, pitch = -.35]) { this.cam.position.set(x, z, -y); this.body.set(x, z, -y); this.yaw = yaw; this.pitch = clamp(pitch, -1.5, 1.35); this.walkZ = null; this.flight = null; }
}
