// Vehicle picker for Drive mode and ks.vehicles. Loaded by engine/drive.js; own texts (English, Bulgarian) and CSS. The choice is kept in localStorage.vehicle (key of engine/vehicles.js).
// Opens when Drive is pressed and with V (or the button by the speed); B: lights and siren of the police car. The camera never moves by itself.
import { TYPES, byId, byKey } from '../engine/vehicles.js';
import { bg, onLang } from './text.js';
import { COLOURS } from './live.js';
const $ = i => document.getElementById(i);
const S = { title: ['Vehicle', 'Превозно средство'], pick: ['Vehicle (V)', 'Превозно средство (V)'], pickS: ['Vehicle', 'Кола'], close: ['Close', 'Затвори'], siren: ['Siren (B)', 'Сирена (B)'], kmh: ['{n} km/h', '{n} км/ч'], to100: ['0–100 in {n} s', '0–100 за {n} с'], loading: ['loading…', 'зарежда се…'] };
const tx = (k, v) => { let q = S[k][bg() ? 1 : 0]; if (v) for (const [a, b] of Object.entries(v)) q = q.replace(`{${a}}`, b); return q; }, nm = T => T.name[bg() ? 1 : 0];
// measured with tools/vehicle_track.mjs on flat asphalt (top speed, 0-100 km/h)
const STATS = { compact: [221, 8.1], city: [184, 10.7], sedan: [206, 9.7], taxi: [202, 10], sports: [259, 4.6], suv: [208, 8.9], van: [151, 12], police: [238, 6.3], jeep: [133, 16.6], truck: [112, 18.2] };
const CSS = `#garage{position:fixed;z-index:4;left:50%;transform:translateX(-50%);bottom:calc(74px + var(--safe, 0px));width:min(720px,calc(100vw - 16px));max-height:min(56vh,460px);display:flex;flex-direction:column;font-size:13px}#garage[hidden]{display:none}
#garage header{display:flex;align-items:center;gap:8px;padding:4px 4px 4px 12px;border-bottom:1px solid var(--line)}#garage h2{font-size:13px;font-weight:600;margin:0;flex:1}#garage header button{width:30px;min-height:30px}
#garage ol{list-style:none;margin:0;padding:6px;display:grid;grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:6px;overflow-y:auto;overscroll-behavior:contain}
#garage li button{width:100%;min-height:0;text-align:left;padding:7px 9px;display:flex;flex-direction:column;gap:2px;background:rgba(255,255,255,.05);border-radius:8px}#garage li button:hover,#garage li button:focus-visible{background:rgba(255,255,255,.13)}
#garage li button[aria-pressed=true]{background:rgba(255,255,255,.2);box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.75)}#garage b{font-weight:600}#garage i{font-style:normal;color:var(--ink2);font-size:12px;line-height:1.3}#garage small{color:var(--ink2);font-size:11px;font-variant-numeric:tabular-nums}
#garage .sw{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;box-shadow:0 0 0 1px rgba(0,0,0,.5)}
#vehbar{display:contents}#vehbar[hidden]{display:none}#vehsir[aria-pressed=true]{background:rgba(40,90,220,.6)}`;
const LIVERY = { taxi: '#f2b632', police: '#e9ebf2' };

export function install(drive) {
  const ks = window.ks || {}, store = { get: k => { try { return localStorage[k]; } catch { return undefined; } }, set: (k, v) => { try { localStorage[k] = v; } catch {} } };
  let open = false, el = null, list = null, bar = null, sir = null, pb = null, shown = 0, gas = 0, parked = null;
  const colour = () => { let c; try { c = +sessionStorage.colour; } catch {} if (!(c >= 0 && c < COLOURS.length)) { c = Math.random() * COLOURS.length | 0; try { sessionStorage.colour = c; } catch {} } return COLOURS[ks.live?.colour ?? c]; };
  const want = () => (byKey(store.get('vehicle')) || TYPES[0]).id;
  const ui = () => {
    if (el) return; const st = document.createElement('style'); st.textContent = CSS; document.head.append(st);
    el = document.createElement('div'); el.id = 'garage'; el.className = 'p'; el.hidden = true; el.setAttribute('role', 'dialog'); el.setAttribute('aria-labelledby', 'garageh'); const h = document.createElement('header'), t = Object.assign(document.createElement('h2'), { id: 'garageh' }), x = document.createElement('button'); x.className = 'ic'; x.innerHTML = '<svg><use href="#i-x"/></svg>'; x.onclick = () => show(false); h.append(t, x); list = document.createElement('ol'); el.append(h, list); document.body.append(el);
    bar = document.createElement('span'); bar.id = 'vehbar'; bar.hidden = true; pb = document.createElement('button'); pb.id = 'vehpick'; pb.onclick = () => show(!open); sir = document.createElement('button'); sir.id = 'vehsir'; sir.hidden = true; sir.onclick = () => siren(); bar.append(pb, sir); const md = $('m-drive'); if (md) md.after(bar); else document.body.append(bar);      // in the row of Fly, Walk, Drive
    for (const T of TYPES) { const li = document.createElement('li'), b = document.createElement('button'); b.dataset.k = T.key; b.onclick = () => { choose(T.id); show(false); }; li.append(b); list.append(li); }
    paint(); onLang(paint);
  };
  const paint = () => {
    if (!el) return; el.querySelector('h2').textContent = tx('title'); el.querySelector('header button').setAttribute('aria-label', tx('close')); const lab = (b, k, i) => { b.replaceChildren(); b.insertAdjacentHTML('beforeend', `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${i}</svg>`); b.append(Object.assign(document.createElement('span'), { textContent: tx(k === 'pick' ? 'pickS' : k).replace(' (B)', '') })); b.title = tx(k); }; lab(pb, 'pick', '<path d="M4 9h16M7 5h10l3 4v8H4V9z"/><circle cx="8" cy="17" r="1.6"/><circle cx="16" cy="17" r="1.6"/>'); lab(sir, 'siren', '<path d="M7 17v-5a5 5 0 0 1 10 0v5M5 17h14M12 3v2M4.5 6.5 6 8M19.5 6.5 18 8"/>');
    const c = colour(); for (const b of list.querySelectorAll('button')) { const T = byKey(b.dataset.k), s = STATS[T.key], sw = Object.assign(document.createElement('span'), { className: 'sw' }); sw.style.background = LIVERY[T.key] || (T.paint ? c : '#9c1f24'); const n = document.createElement('b'); n.append(sw, nm(T)); b.replaceChildren(n, Object.assign(document.createElement('i'), { textContent: T.about[bg() ? 1 : 0] }), Object.assign(document.createElement('small'), { textContent: s ? `${tx('kmh', { n: s[0] })} · ${tx('to100', { n: bg() ? String(s[1]).replace('.', ',') : s[1] })}` : '' })); b.setAttribute('aria-pressed', drive.type === T.id); }
  };
  const show = o => { ui(); if (o && ks.ctl?.mode !== 'drive') o = false; open = o; el.hidden = !o; pb.setAttribute('aria-expanded', o); if (o) { shown = performance.now(); gas = 0; paint(); (list.querySelector('[aria-pressed=true]') || list.querySelector('button')).focus({ preventScroll: true }); } else if (el.contains(document.activeElement)) ks.renderer?.domElement.focus({ preventScroll: true }); };
  const choose = async id => { store.set('vehicle', byId(id).key); drive.siren = false; await set(id); paint(); };
  const set = async id => { try { const ok = await drive.setType(id, colour()); state(); return ok; } catch (e) { console.warn('vehicle', e); drive.setType(0); state(); return false; } };
  const state = () => { if (!bar) return; const d = ks.ctl?.mode === 'drive'; bar.hidden = !d; sir.hidden = !d || drive.type !== 7; sir.setAttribute('aria-pressed', !!drive.siren); if (list) for (const b of list.querySelectorAll('button')) b.setAttribute('aria-pressed', drive.type === byKey(b.dataset.k).id); };
  const siren = () => { if (drive.type !== 7 || !drive.active) return false; drive.siren = !drive.siren; state(); };
  // ---- into Drive: the chosen type, the picker; out of Drive into Walk: the car stays parked where it is
  const enter = drive.enter.bind(drive), exit = drive.exit.bind(drive);
  drive.enter = (...a) => { parked = null; const r = enter(...a); ui(); const id = want(); if (drive.type !== id) set(id); state(); show(true); return r; };
  drive.exit = () => { const q = exit(); show(false); queueMicrotask(() => { state(); if (ks.ctl?.mode === 'walk' && q) { parked = { ...q, type: drive.type }; drive.group.visible = true; drive.model.lamps?.(0, 0, 0, 0); } }); return q; };
  const sc = ks.ctl?.shortcuts; if (sc) { if (!('KeyV' in sc)) sc.KeyV = () => ks.ctl.mode === 'drive' ? show(!open) : false; if (!('KeyB' in sc)) sc.KeyB = () => ks.ctl.mode === 'drive' ? siren() : false; }
  addEventListener('keydown', e => { if (e.code === 'Escape' && open) { show(false); e.stopImmediatePropagation(); e.preventDefault(); } }, true);      // capture: main.js would otherwise also leave Drive
  (function tick() { if (open) { const I = drive.input || {}; gas = (I.throttle || I.brake) > .2 ? gas + 1 : 0; if (gas > 20 && performance.now() - shown > 600) show(false); if (ks.ctl?.mode !== 'drive') show(false); } if (bar && !bar.hidden !== (ks.ctl?.mode === 'drive')) state(); requestAnimationFrame(tick); })();      // driving off closes the picker
  // ---- for other modules (engine/walker.js may let the walker get into a car)
  ks.vehicles = {
    list: TYPES.map(T => ({ id: T.id, key: T.key, name: T.name, about: T.about, paint: !!T.paint, size: T.d ? [T.d.len, T.d.width, T.d.height] : [4.06, 1.75, 1.46] })),
    get current() { return drive.type; },
    /** Chooses the type (id or key) without driving; kept for next time. */
    set: t => choose((typeof t === 'string' ? byKey(t) : byId(t))?.id ?? 0),
    /** Gets into a car of this type at (x, y) looking along yaw (0 = north, counter-clockwise): Drive mode starts there on the nearest lane. */
    async spawnAt(x, y, yaw = 0, type = want()) { const id = (typeof type === 'string' ? byKey(type) : byId(type))?.id ?? 0; store.set('vehicle', byId(id).key); await set(id); const c = ks.ctl; if (!c) return false; if (c.mode === 'drive') return drive.enter(x, y, yaw); c.cam.position.x = x; c.cam.position.z = -y; c.yaw = yaw; c.setMode('drive'); return c.mode === 'drive'; },
    /** The parked own car (left in Walk mode) within r metres: {x, y, yaw, type, d} or null. */
    nearest(x, y, r = 6) { if (!parked) return null; const d = Math.hypot(parked.x - x, parked.y - y); return d <= r ? { ...parked, d } : null; },
  };
}
