// What is here: a click in fly mode shows the address (street and number, else the nearest street, and the quarter) and the WGS84 coordinates
// at the clicked point. The camera never moves. Data: where/rI_J.json beside the page (tools/where_build.py, from OpenStreetMap), read on the first need.
// For other modules: describe(x, z) and toLatLon(x, z) take engine coordinates as the camera has them (three.js: x east, z = -north).
import { bg, nice, onLang } from './text.js';
const S = { close: ['Close', 'Затвори'], copy: ['Copy coordinates', 'Копирай координатите'], copied: ['Copied', 'Копирано'], look: ['Looking up the address…', 'Търси се адресът…'], none: ['No address known here', 'Няма известен адрес тук'], near: ['near {s}', 'до {s}'], here: ['This spot', 'Това място'] };
const say = (k, v) => { let s = S[k][bg() ? 1 : 0]; if (v) for (const [a, b] of Object.entries(v)) s = s.replace(`{${a}}`, b); return s; };
const DATA = new URL('../where/', import.meta.url).href, CITY = new URL('../../city/', import.meta.url).href, STEP = 25, N = 80, NEAR = 250;
const region = (x, y) => `r${Math.floor((x + 1800) / 2000)}_${Math.floor((y + 1600) / 2000)}`;
const inside = (R, x, y) => { let c = false; for (let i = 0, j = R.length - 1; i < R.length; j = i++) if (R[i][1] > y !== R[j][1] > y && x < (R[j][0] - R[i][0]) * (y - R[i][1]) / (R[j][1] - R[i][1]) + R[i][0]) c = !c; return c; };

// ---- local transverse Mercator (origin 42.6775 N 23.2885 E, WGS84, k = 1) back to latitude and longitude; under 1 mm off within 30 km
const A = 6378137, F = 1 / 298.257223563, E2 = F * (2 - F), EP2 = E2 / (1 - E2), RAD = Math.PI / 180, LAT0 = 42.6775 * RAD, LON0 = 23.2885 * RAD;
const M = p => A * ((1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256) * p - (3 * E2 / 8 + 3 * E2 ** 2 / 32 + 45 * E2 ** 3 / 1024) * Math.sin(2 * p) + (15 * E2 ** 2 / 256 + 45 * E2 ** 3 / 1024) * Math.sin(4 * p) - 35 * E2 ** 3 / 3072 * Math.sin(6 * p)), M0 = M(LAT0);
export function latLonXY(x, y) {
  const mu = (M0 + y) / (A * (1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256)), e1 = (1 - Math.sqrt(1 - E2)) / (1 + Math.sqrt(1 - E2));
  const p1 = mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * Math.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * Math.sin(4 * mu) + 151 * e1 ** 3 / 96 * Math.sin(6 * mu) + 1097 * e1 ** 4 / 512 * Math.sin(8 * mu);
  const s = Math.sin(p1), c = Math.cos(p1), C = EP2 * c * c, T = Math.tan(p1) ** 2, W = 1 - E2 * s * s, Nn = A / Math.sqrt(W), R = A * (1 - E2) / W ** 1.5, D = x / Nn;
  const lat = p1 - Nn * Math.tan(p1) / R * (D ** 2 / 2 - (5 + 3 * T + 10 * C - 4 * C * C - 9 * EP2) * D ** 4 / 24 + (61 + 90 * T + 298 * C + 45 * T * T - 252 * EP2 - 3 * C * C) * D ** 6 / 720);
  const lon = LON0 + (D - (1 + 2 * T + C) * D ** 3 / 6 + (5 - 2 * C + 28 * T - 3 * C * C + 8 * EP2 + 24 * T * T) * D ** 5 / 120) / c;
  return { lat: lat / RAD, lon: lon / RAD };
}
export const toLatLon = (x, z) => latLonXY(x, -z);

// ---- data of a region: streets, address points, quarter of each 25 m square
const got = new Map();
const data = k => {
  const I = window.ks?.city?.index?.regions; if (I && !I[k]) return Promise.resolve(null);              // outside the city: nothing to ask for
  if (!got.has(k)) got.set(k, fetch(DATA + k + '.json').then(r => r.ok ? r.json() : null).then(d => {
    if (!d) return null; const s = d.s.map(l => { const p = new Float64Array(l.length - 1); let x = 0, y = 0; for (let i = 1; i < l.length; i += 2) { x += l[i]; y += l[i + 1]; p[i - 1] = x; p[i] = y; } return { n: l[0], p }; });
    const q = new Int16Array(N * N); for (let i = 0, o = 0; i < d.q.length; i += 2) { q.fill(d.q[i + 1], o, o + d.q[i]); o += d.q[i]; } return { b: d.b, n: d.n, s, a: d.a, q };
  }).catch(() => null));
  return got.get(k);
};
// outlines of buildings, when the engine has none loaded there (the click went far away)
const lite = new Map();
const outlines = k => {
  if (!lite.has(k)) { if (lite.size > 3) lite.delete(lite.keys().next().value); lite.set(k, fetch(CITY + k + '/lite.json').then(r => r.ok ? r.json() : null).then(d => { const g = new Map(); for (const b of d?.buildings || []) { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y] of b.r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } for (let i = Math.floor(x0 / 40); i <= x1 / 40; i++) for (let j = Math.floor(y0 / 40); j <= y1 / 40; j++) { const c = i + ',' + j; g.has(c) ? g.get(c).push(b) : g.set(c, [b]); } } return g; }).catch(() => null)); }
  return lite.get(k);
};
async function building(x, y) {
  const ks = window.ks, k = region(x, y); let b = ks?.city?.at?.(x, y); if (b?.r) return b;
  const G = ks?.ground, R = G?.regions?.get?.(k); if (R && R.state === 2) return null;                  // the engine knows this region: no building here
  if (ks?.city?.index && !ks.city.index.regions?.[k]) return null;
  const g = await outlines(k); return g?.get(Math.floor(x / 40) + ',' + Math.floor(y / 40))?.find(q => inside(q.r, x, y)) || null;
}

// ---- names as people write them
const PRE = /^(ул\.|бул\.|пл\.|ж\.к\.|жк|кв\.|м\.|в\.з\.|местност|район)\s*/i, ROAD = /път|шосе|магистрала|алея|мост|площад|парк|градина|околовръст/i;
const street = n => { if (!n) return null; const m = PRE.exec(n), body = m ? n.slice(m[0].length) : n, pre = m ? m[1].toLowerCase() : ROAD.test(n) ? '' : 'ул.';
  if (bg()) return m || !pre ? n : 'ул. ' + n; return ({ 'ул.': 'ul. ', 'бул.': 'bul. ', 'пл.': 'pl. ' }[pre] || '') + nice(body); };
const quarter = n => { if (!n) return null; if (bg()) return n; const m = /^район\s+(.*)$/i.exec(n); return m ? nice(m[1]) + ' district' : nice(n.replace(PRE, '')); };
const bare = n => (n || '').toLowerCase().replace(PRE, '').replace(/\s*[-–]\s*.*$/, '').trim();
const split = a => { const m = /^(.*?)[\s,]+((?:бл\.\s*)?\d+[^\s,]*(?:\s*[-–]\s*\d+\S*)?)$/.exec(a || ''); return m ? [m[1], m[2]] : [a, null]; };

/** Address of a point in local metres (x east, y north). Fields in the language of the page; any of them may be null. */
export async function describeXY(x, y) {
  const { lat, lon } = latLonXY(x, y), d = await data(region(x, y)), out = { street: null, number: null, area: null, lat, lon, label: null, building: false };
  let st = null, num = null, near = false; const b = await building(x, y).catch(() => null);
  if (b && d) {                                                         // address points inside the clicked building, the nearest one first
    let best = null, bd = 1e18; for (const a of d.a) { const dx = a[2] - x, dy = a[3] - y, q = dx * dx + dy * dy; if (q < bd && Math.abs(dx) < 250 && Math.abs(dy) < 250 && inside(b.r, a[2], a[3])) { bd = q; best = a; } }
    if (best) { st = d.n[best[0]]; num = best[1]; }
  }
  if (b && !st && b.a) [st, num] = split(b.a);
  if (b) out.building = true;
  if (!st && d) {                                                       // the nearest named street
    let bd = NEAR * NEAR; for (const l of d.s) { const p = l.p; for (let i = 0; i + 3 < p.length; i += 2) { const ax = p[i], ay = p[i + 1], vx = p[i + 2] - ax, vy = p[i + 3] - ay, L = vx * vx + vy * vy, t = L ? Math.max(0, Math.min(1, ((x - ax) * vx + (y - ay) * vy) / L)) : 0, ex = ax + vx * t - x, ey = ay + vy * t - y, q = ex * ex + ey * ey; if (q < bd) { bd = q; st = d.n[l.n]; } } }
    if (st) near = true;
  }
  if (d) { const i = Math.floor((x - d.b[0]) / STEP), j = Math.floor((y - d.b[1]) / STEP); if (i >= 0 && j >= 0 && i < N && j < N && d.q[j * N + i] >= 0) out.area = d.n[d.q[j * N + i]]; }
  if (out.area && st && bare(st) === bare(out.area)) out.area = null; // "ж.к. Младост 1 бл. 12" says the quarter already
  out.street = street(st); out.number = num && (bg() ? num : nice(num)); out.area = quarter(out.area); out.near = !!near && !out.number;
  const head = out.street && (out.number ? out.street + ' ' + out.number : out.near ? say('near', { s: out.street }) : out.street);
  out.label = [head, out.area].filter(Boolean).join(', ') || null; return out;
}
/** Address of a point in engine coordinates (camera.position.x, camera.position.z): {street, number, area, lat, lon, label}. */
export const describe = (x, z) => describeXY(x, -z);

// ---- the little window at the click
const css = `.where{position:fixed;left:0;top:0;z-index:12;padding:9px 38px 9px 12px;max-width:min(330px,calc(100vw - 16px));min-width:190px;pointer-events:auto}
.where h3{font-size:14px;margin:0 0 1px}.where .wa{margin:0;color:var(--ink2);font-size:13px}.where .wc{display:flex;align-items:center;gap:4px;margin-top:5px}
.where code{font:12.5px/1.3 ui-monospace,Consolas,monospace;color:var(--ink);user-select:all;-webkit-user-select:all}.where .wx{position:absolute;top:3px;right:3px;width:30px;min-height:30px}
.where .wk{width:28px;min-height:28px;margin-left:auto}.where .wk.ok{color:var(--amber)}.where:after{content:"";position:absolute;left:var(--ax,50%);bottom:-6px;width:10px;height:10px;margin-left:-5px;background:inherit;border:inherit;border-width:0 1px 1px 0;transform:rotate(45deg)}
.where.below:after{bottom:auto;top:-6px;border-width:1px 0 0 1px}.where-dot{position:fixed;left:0;top:0;z-index:11;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:var(--amber);border:2px solid #15191d;pointer-events:none}`;
let pop = null, dot = null, at = null, info = null, job = 0, raf = 0;
const el = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s != null) e.textContent = s; return e; };
function close() { if (!pop) return; pop.remove(); dot.remove(); pop = dot = at = info = null; cancelAnimationFrame(raf); job++; }
function paint() {
  if (!pop) return; const h = el('h3', null, info ? info.street ? (info.number ? info.street + ' ' + info.number : info.near ? say('near', { s: info.street }) : info.street) : info.area ? info.area : say('none') : say('look')), a = el('p', 'wa', info && info.street ? info.area || '' : ''), c = el('div', 'wc'), q = el('code', null, `${at.lat.toFixed(6)}, ${at.lon.toFixed(6)}`), k = el('button', 'ic wk'), x = el('button', 'ic wx');
  if (!a.textContent) a.hidden = true; k.title = say('copy'); k.setAttribute('aria-label', say('copy')); k.innerHTML = '<svg viewBox="0 0 24 24"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/></svg>';
  k.onclick = () => copy(q.textContent, k); x.setAttribute('aria-label', say('close')); x.title = say('close'); x.innerHTML = '<svg><use href="#i-x"/></svg>'; x.onclick = close;
  c.append(q, k); pop.setAttribute('aria-label', say('here')); pop.replaceChildren(h, a, c, x); place(true);
}
async function copy(s, k) {
  let ok = false; try { await navigator.clipboard.writeText(s); ok = true; } catch { const t = el('textarea'); t.value = s; t.style.cssText = 'position:fixed;opacity:0'; document.body.append(t); t.select(); try { ok = document.execCommand('copy'); } catch {} t.remove(); }
  if (ok) { k.classList.add('ok'); k.title = say('copied'); k.setAttribute('aria-label', say('copied')); setTimeout(() => { k.classList.remove('ok'); k.title = say('copy'); }, 1600); }
}
// keeps the window on its spot while the view moves (keys, wheel), hidden while the spot is behind the camera
function place(force) {
  if (!pop) return; const ks = window.ks; if (ks.ctl.mode !== 'fly') return close(); const v = at.v.clone().project(ks.cam), sx = (v.x + 1) / 2 * innerWidth, sy = (1 - v.y) / 2 * innerHeight, off = v.z > 1 || sx < -20 || sy < -20 || sx > innerWidth + 20 || sy > innerHeight + 20;
  pop.style.visibility = dot.style.visibility = off ? 'hidden' : ''; if (off || (!force && Math.abs(sx - at.sx) < .3 && Math.abs(sy - at.sy) < .3)) return; at.sx = sx; at.sy = sy;
  const w = pop.offsetWidth, h = pop.offsetHeight, left = Math.max(8, Math.min(innerWidth - w - 8, sx - w / 2)), below = sy - h - 14 < 64, top = below ? sy + 14 : sy - h - 14;
  pop.classList.toggle('below', below); pop.style.setProperty('--ax', Math.max(12, Math.min(w - 12, sx - left)) + 'px'); pop.style.transform = `translate(${Math.round(left)}px,${Math.round(top)}px)`; dot.style.transform = `translate(${sx}px,${sy}px)`;
}
const loop = () => { place(false); if (pop) raf = requestAnimationFrame(loop); };
async function open(p) {
  close(); const ll = latLonXY(p.x, -p.z); at = { v: p.clone(), sx: -1, sy: -1, wx: p.wx, wy: p.wy, ...ll }; pop = el('div', 'p where'); pop.setAttribute('role', 'dialog'); dot = el('div', 'where-dot'); document.body.append(dot, pop); paint(); raf = requestAnimationFrame(loop);
  const n = ++job, q = await describeXY(p.wx, p.wy).catch(e => { console.warn('where', e); return null; }); if (n !== job) return; info = q || { street: null, area: null }; paint();
}
// a click with little movement (controls.js decides that) on the picture in fly mode
function pick(x, y, dbl) {
  const ks = window.ks; if (dbl || ks.ctl.mode !== 'fly') return close(); const { THREE, cam, world, city } = ks, ray = new THREE.Raycaster(); ray.far = 4000;
  ray.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), cam); let h = null; try { h = world.pick ? world.pick(ray) : ray.intersectObjects(world.root.children, true).find(q => !q.object.isInstancedMesh); } catch {}
  let p, wx, wy; if (h) { p = h.point; const n = h.normal || h.face?.normal.clone().transformDirection(h.object.matrixWorld) || new THREE.Vector3(); wx = p.x - n.x * .4; wy = -(p.z - n.z * .4); }      // just inside the wall that was hit
  else { const o = ray.ray.origin, d = ray.ray.direction; if (d.y > -.02) return close(); for (let k = 4; k < 6000; k += 4) if (o.y + d.y * k < city.z(o.x + d.x * k, -(o.z + d.z * k))) { p = o.clone().addScaledVector(d, k); break; } if (!p) return close(); wx = p.x; wy = -p.z; }      // ground that has no tile yet
  p = p.clone(); p.wx = wx; p.wy = wy; open(p);
}
let done = false;
/** Called once by main.js when the map is ready. */
export function install(ks) {
  if (done) return; done = true; document.head.append(Object.assign(document.createElement('style'), { id: 'where-css', textContent: css }));
  const prev = ks.ctl.onPick; ks.ctl.onPick = (x, y, dbl) => { prev?.(x, y, dbl); try { pick(x, y, dbl); } catch (e) { console.warn('where', e); } };
  addEventListener('pointerdown', e => { if (pop && !pop.contains(e.target)) close(); }, true);
  addEventListener('keydown', e => { if (pop && e.code === 'Escape' && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) { close(); e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  addEventListener('resize', () => place(true)); onLang(() => { if (!pop) return; const n = ++job; info = null; paint(); describeXY(at.wx, at.wy).then(q => { if (n === job && pop) { info = q; paint(); } }, () => {}); });
}
