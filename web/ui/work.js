// Progress of the whole city and of the area the AI agents are improving right now. It never moves the camera, except when the visitor asks for it.
import * as THREE from 'three';
import { t, nice, onLang, bg, say } from './text.js';
const $ = i => document.getElementById(i), J = u => fetch(`${u}?${Date.now()}`, { cache: 'no-store' }).then(r => r.ok ? r.json() : null).catch(() => null), store = { get: k => { try { return localStorage[k]; } catch {} }, set: (k, v) => { try { localStorage[k] = v; } catch {} } };
const num = v => new Intl.NumberFormat(bg() ? 'bg' : 'en', { maximumFractionDigits: v < 10 ? 1 : 0 }).format(v < 10 ? Math.round(v * 10) / 10 : Math.floor(v)), pct = v => v == null ? '' : `${num(v)} %`;
const bar = (b, v) => { v = Math.max(0, Math.min(100, v || 0)); b.style.setProperty('--p', v + '%'); b.dataset.v = v > 0 ? 1 : 0; b.setAttribute('aria-valuenow', Math.round(v * 10) / 10); b.setAttribute('aria-valuetext', pct(v)); };
const line = (tag, cls) => { const l = document.createElement(tag); l.className = cls; l.innerHTML = '<div class="tl"><span></span><em></em></div><div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax="100"><i></i></div>'; return l; };
const STATE = { done: [[110, 205, 150, 34], 'rgba(120,205,150,.42)'], working: [[255, 170, 60, 20], 'rgba(255,180,77,.34)'], waiting: [[0, 0, 0, 0], 'rgba(255,255,255,.07)'] };
export class Work {
  constructor({ base, mats, ctl, map, city, world }) {
    Object.assign(this, { base, mats, ctl, map, city, world, area: null, outline: store.get('outline') !== '0', stay: false, pulses: [], agents: [], online: true, rows: new Map() }); this.vis = 0;
    $('goto').onclick = () => this.go(); $('stay').onclick = () => { this.stay = !this.stay; $('stay').setAttribute('aria-pressed', this.stay); if (this.stay) this.go(1.6); }; $('outline').checked = this.outline; $('outline').onchange = e => { this.outline = e.target.checked; store.set('outline', this.outline ? '1' : '0'); this.map.showArea = this.outline; this.map.dirty = true; }; map.showArea = this.outline;
    $('workmore').onclick = () => this.open(!this.isOpen); this.open(false); onLang(() => this.paint());
  }
  open(o) { this.isOpen = o; $('work').classList.toggle('open', o); $('workmore').setAttribute('aria-expanded', o); if (o) this.paint(); }
  go(slow = 1) { if (this.area) this.ctl.area(this.area, { slow }); }
  async poll() {
    const [f, p, a] = await Promise.all([J(this.base + 'focus.json'), J(this.base + 'progress.json'), J(this.base + 'agents.json')]); if (!f && !p) { this.online = false; this.paint(); return null; } this.online = true; this.p = p; this.agents = Array.isArray(a) ? a : a?.agents || [];
    if (f) { const old = this.f; this.f = f; if (f.bounds && (!this.area || f.area !== old?.area || f.bounds.join() !== this.area.join())) { const first = !this.area; this.area = f.bounds; this.map.area = f.bounds; this.map.dirty = true; this.next = f.bounds; if (!first && this.stay && this.ctl.mode === 'fly') this.go(2.2); } this.cells(f); }
    this.paint(); return p;
  }
  /** State of every 200 m cell of the area: shown on the map and, from afar, on the ground. */
  cells(f) {
    const S = new Map((f.cells || []).map(c => [c, f.state === 'done' ? 'done' : 'waiting'])); for (const k of f.tasks || []) for (const c of k.cells || []) S.set(c, k.state); const key = [...S].join(); if (key === this.cellKey || !f.bounds) return; this.cellKey = key; const b = f.bounds, nx = Math.max(1, Math.round((b[2] - b[0]) / 200)), ny = Math.max(1, Math.round((b[3] - b[1]) / 200)), A = new Uint8Array(nx * ny * 4), out = [];
    for (const [c, s] of S) { const m = /c([-0-9]+)_([-0-9]+)/.exec(c); if (!m) continue; const x = -1800 + 200 * m[1], y = -1600 + 200 * m[2], i = Math.floor((x - b[0]) / 200 + .5), j = Math.floor((b[3] - y - 200) / 200 + .5), v = STATE[s] || STATE.waiting; if (i < 0 || j < 0 || i >= nx || j >= ny) continue; A.set(v[0], (j * nx + i) * 4); out.push([x, y, v[1]]); }
    const T = new THREE.DataTexture(A, nx, ny); T.colorSpace = THREE.SRGBColorSpace; T.needsUpdate = true; this.tex?.dispose(); this.tex = this.mats.look.uCells.value = T; this.map.cells = out; this.map.dirty = true;
  }
  /** How many 200 m squares of the city are in full detail, from the list of tiles. */
  squares() { let a = 0, b = 0; for (const r of Object.values(this.world?.man?.regions || {})) if (Array.isArray(r.q)) { b += r.q[0]; a += r.q[1]; } return b ? t('squares', { a: num(a), b: num(b) }) : ''; }
  row(box, id, cls) { let l = this.rows.get(id); if (!l || l.parentNode !== box) { l = line(box.tagName === 'UL' ? 'li' : 'div', cls); this.rows.set(id, l); } if (l.className !== cls) l.className = cls; return l; }
  fill(box, list) { const L = list.map(q => { const l = this.row(box, box.id + q.id, 's-' + q.state), [a, b] = l.firstChild.children; if (a.textContent !== q.name) { a.textContent = q.name; a.title = q.name; l.children[1].setAttribute('aria-label', q.name); } b.textContent = q.val; bar(l.children[1], q.pct); let s = l.querySelector('small'); if (q.act) { if (!s) l.append(s = document.createElement('small')); s.textContent = q.act; } else s?.remove(); return l; }); if (L.length !== box.childElementCount || L.some((l, i) => box.children[i] !== l)) box.replaceChildren(...L); }
  paint() {
    const f = this.f, p = this.p; if (!p && !f) { $('workstate').textContent = this.online ? '' : t('noconn'); return; } const idle = p?.state?.startsWith('paused'), fin = p?.state === 'finished', all = p?.pct ?? 100 * (p?.done || 0) / Math.max(1, p?.total || 1);
    $('work').dataset.state = !this.online ? 'off' : idle ? 'idle' : 'on'; $('allpct').textContent = `${pct(all)} ${t('done')}`; bar($('bar-all'), all); const h = p?.eta ? (p.eta - Date.now() / 1000) / 3600 : null; $('allleft').textContent = h == null || h <= 0 || !this.online || idle ? '' : h < 1 ? t('eta1') : h < 48 ? t('eta', { n: Math.round(h) }) : t('etaDays', { n: Math.round(h / 24) }); $('allsub').textContent = p?.areas ? t('areas', { a: num(p.areas.done), b: p.areas.total }) : '';
    $('allcells').textContent = this.squares();
    const name = f ? (bg() && f.name_bg ? f.name_bg.replace(/^(ж\.к\.|кв\.)\s*/, '') : nice(f.name || '')) : t('preparing'); $('workname').textContent = name; const ap = f?.pct ?? (f ? 100 * f.done / Math.max(1, f.total) : 0); $('areapct').textContent = f ? t('about', { n: pct(ap) }) : ''; bar($('bar-area'), ap);
    $('workstate').textContent = !this.online ? t('noconn') : idle ? t('paused') : fin ? t('finished') : [f && (f.agents === 1 ? t('agent1') : t('agents', { n: f.agents ?? 0 })), f?.total ? t('steps', { a: f.done, b: f.total }) : ''].filter(Boolean).join(' · ');
    if (!this.isOpen) return; const G = p?.groups || {}; this.fill($('groups'), ['shared', 'streets', 'landmark'].filter(k => G[k]).map(k => ({ id: k, name: t('g' + k), val: `${pct(G[k].pct)} · ${G[k].done}/${G[k].total}`, pct: G[k].pct, state: 'group' })));
    const act = new Map(this.agents.map(a => [a.id, a])), order = { working: 0, waiting: 1, done: 2 }; let n = 0; const T = (f?.tasks || []).map(k => ({ ...k, i: k.kind === 'streets' ? ++n : 0 })).sort((a, b) => order[a.state] - order[b.state]);
    const val = k => k.state === 'done' ? t('done') : k.state === 'waiting' ? t('waiting') : t('about', { n: pct(k.pct) });
    this.fill($('tasks'), T.map(k => ({ id: k.id, name: k.kind === 'streets' ? `${t('gstreets')} ${k.i}` : nice((k.title || '').replace(/^Landmarks?:\s*/, '')), val: val(k), pct: k.state === 'done' ? 100 : k.pct, state: k.state, act: k.state === 'working' && act.has(k.id) ? say(act.get(k.id).act) : '' })));
    const ids = new Set(T.map(k => k.id)), sh = this.agents.filter(a => !ids.has(a.id) && (!a.area || /^All of/.test(a.area))); $('sharedbox').hidden = !sh.length; this.fill($('shared'), sh.map(a => ({ id: a.id, name: say(a.title), val: t('about', { n: pct(a.pct) }), pct: a.pct, state: 'working', act: say(a.act) })));
    const nx = (f?.next || []).map(x => typeof x === 'string' ? x : x.name).filter(Boolean).slice(0, 3); $('worknext').hidden = !nx.length; $('worknext').textContent = nx.length ? `${t('nextUp')}: ${nx.map(nice).join(', ')}` : '';
  }
  /** Cells that were just replaced by a newer version: a short soft glow, nothing else. */
  changed(cells, box) { if (this.mats.reducedMotion || !this.outline) return; const p = this.ctl.cam.position; const L = cells.map(box).filter(Boolean).map(b => ({ x: (b[0] + b[2]) / 2, z: -(b[1] + b[3]) / 2, r: (b[2] - b[0]) / 2, t: 0 })).sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z)); this.pulses = [...L.slice(0, 4), ...this.pulses].slice(0, 4); }
  frame(dt) {
    const U = this.mats.look, want = this.area && this.outline ? .85 : 0; if (this.next) { this.vis = Math.max(0, this.vis - dt * 1.2); if (this.vis === 0 || !this.shown) { const b = this.next; U.uArea.value.set(b[0], -b[3], b[2], -b[1]); this.next = null; this.shown = true; } } else this.vis += (want - this.vis) * Math.min(1, dt * 1.6); U.uAreaOn.value = this.vis < .004 ? 0 : this.vis;
    let on = 0; for (let i = 0; i < 4; i++) { const q = this.pulses[i], v = U.uPulse.value[i]; if (!q) { v.w = 0; continue; } q.t += dt / 3.2; const a = q.t >= 1 ? 0 : Math.sin(Math.PI * Math.sqrt(q.t)) ** 2 * .55; v.set(q.x, q.z, q.r, a); on = Math.max(on, a); } this.pulses = this.pulses.filter(q => q.t < 1); U.uPulseOn.value = on;
  }
}
