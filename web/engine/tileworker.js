// Downloads and unpacks tiles off the main thread: gzip -> meshopt -> typed arrays, webp -> block-compressed mipmaps.
let D, W, caps = {}; const jobs = new Map(), dec = new TextDecoder();
const ready = new Promise(r => { self.ok = r; });
onmessage = async e => {
  const m = e.data;
  if (m.init) { caps = m.caps; D = (await import(m.meshopt)).MeshoptDecoder; await D.ready; if (caps.s3tc) try { W = (await WebAssembly.instantiate(await (await fetch(m.bc)).arrayBuffer(), {})).instance.exports; } catch { W = null; } self.ok(); return; }
  if (m.abort) { jobs.get(m.abort)?.abort(); return; }
  const c = new AbortController(); jobs.set(m.id, c);
  try { await ready; const t = [], r = m.tex ? await texture(m, c.signal, t) : m.json ? await get(m.url, c.signal, 'json') : await tile(m, c.signal, t); postMessage({ id: m.id, r }, t); } catch (x) { postMessage({ id: m.id, err: x.name === 'AbortError' ? 'abort' : String(x.message || x) }); }
  jobs.delete(m.id);
};
// returns the whole body; lost connections are tried again (some proxies drop single downloads)
const get = async (u, signal, as = 'arrayBuffer') => { for (let k = 0; ; k++) { try { const r = await fetch(u, { signal, cache: k ? 'reload' : 'default' }); if (!r.ok) { const e = Error(r.status + ' ' + u); e.hard = r.status === 404; throw e; } return await r[as](); } catch (e) { if (e.name === 'AbortError' || e.hard || k >= 4) throw e; await new Promise(q => setTimeout(q, 250 * 2 ** k + Math.random() * 200)); if (signal.aborted) throw new DOMException('', 'AbortError'); } } };
async function tile(m, signal, T) {
  let b = await get(m.url, signal); const z = new Uint8Array(b); if (z[0] === 31 && z[1] === 139) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const v = new DataView(b), n = v.getUint32(4, true), h = JSON.parse(dec.decode(new Uint8Array(b, 8, n))), o0 = 8 + n, sec = ([o, l]) => new Uint8Array(b, o0 + o, l);
  for (const g of h.m || []) {
    for (const k of 'pntc') { const [o, l, s] = g.v[k], u = new Uint8Array(g.n * s); D.decodeVertexBuffer(u, g.n, s, sec([o, l])); g[k === 'n' ? 'nor' : k] = k === 'p' ? new Uint16Array(u.buffer) : k === 'n' ? new Int8Array(u.buffer) : k === 't' ? (g.k[0] === 'f' ? new Uint16Array(u.buffer) : new Int16Array(u.buffer)) : u; }
    const s = g.n < 65536 ? 2 : 4, u = new Uint8Array(Math.ceil(g.i * s / 4) * 4); D.decodeIndexBuffer(u.subarray(0, g.i * s), g.i, s, sec(g.x)); g.x = s === 2 ? new Uint16Array(u.buffer, 0, g.i) : new Uint32Array(u.buffer); delete g.v;
    if (g.k[0] === 'm') { const f = new Float32Array(g.n * 2), q = m.uv?.[g.k.slice(2)] || 1 / 8192; for (let i = 0; i < f.length; i++) f[i] = g.t[i] * q; g.t = f; for (let i = 3; i < g.c.length; i += 4) g.c[i] = 255; }                    // own materials want plain metres / 0..1
    T.push(g.p.buffer, g.nor.buffer, g.t.buffer, g.c.buffer, g.x.buffer);
  }
  if (h.trees) { const t = h.trees; t.p = new Uint16Array(sec(t.p).slice().buffer); t.q = sec(t.q).slice(); T.push(t.p.buffer, t.q.buffer); }
  for (const k in h.img || {}) { const [o, l, w, H] = h.img[k]; h.img[k] = await image(new Blob([sec([o, l])], { type: 'image/webp' }), w, H, k === 'a' ? 3 : 1, true, m.half, T); }
  return h;
}
async function texture(m, signal, T) { const b = await get(m.url, signal, 'blob'); b.leaf = m.tex === 3; return image(b, m.size[0] || m.size, m.size[1] || m.size, m.tex, m.srgb, false, T); }
// colour of the empty parts of leaf pictures = mean of the rest, so that small mipmaps get no dark rim
function bleed(d) { let r = 0, g = 0, b = 0, n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200) { r += d[i]; g += d[i + 1]; b += d[i + 2]; n++; } if (!n) return; r /= n; g /= n; b /= n; for (let i = 0; i < d.length; i += 4) if (d[i + 3] < 100) { d[i] = r; d[i + 1] = g; d[i + 2] = b; } }
// mode 1 colour, 3 colour + alpha, 5 two channels (normals)
async function image(blob, w, h, mode, srgb, half, T) {
  const k = half && Math.max(w, h) > 512 ? 2 : 1, opt = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
  if (!W) { const b = await createImageBitmap(blob, { ...opt, resizeWidth: w / k, resizeHeight: h / k, resizeQuality: 'medium' }); if (mode === 5 || caps.raw) { const c = new OffscreenCanvas(w / k, h / k), x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(b, 0, 0); const d = x.getImageData(0, 0, w / k, h / k).data; T.push(d.buffer); return { w: w / k, h: h / k, data: new Uint8Array(d.buffer) }; } T.push(b); return { w: w / k, h: h / k, bitmap: b }; }
  const b = await createImageBitmap(blob, opt); w /= k; h /= k; const c = new OffscreenCanvas(w, h), x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(b, 0, 0, w, h); b.close(); const d = x.getImageData(0, 0, w, h).data; if (mode === 3 && !half && srgb === true && blob.leaf) bleed(d); W.reset(); let s = W.alloc(w * h * 4); new Uint8Array(W.memory.buffer, s, d.length).set(d); const mips = [], bs = mode === 1 ? 8 : 16;
  for (let a = w, e = h; ;) { const l = Math.ceil(a / 4) * Math.ceil(e / 4) * bs, o = W.alloc(l); W.enc(s, a, e, o, mode); const u = new Uint8Array(W.memory.buffer, o, l).slice(); mips.push({ data: u, width: a, height: e }); T.push(u.buffer); if (a === 1 && e === 1) break; const q = W.alloc(a * e * 2 + 16); W.half(s, a, e, q, srgb ? 1 : 0); s = q; a = Math.max(1, a >> 1); e = Math.max(1, e >> 1); }
  return { w, h, mips, mode };
}
