// The few materials of the streaming engine. "near": every surface of materials.json in one shader (texture array + table, material number per vertex).
// "far": baked pictures or plain vertex colours. Levels of detail are exchanged by exact complementary dithering, see FADE.
import * as THREE from 'three';
import { patchLook } from './materials.js';
import { TINT } from './trees.js';
const SIZE = 1024, GROUND = /^(asphalt|asphalt_old|cobble|paving|paving_slab|gravel|soil|grass|grass_dry|leaves_ground|sand|ballast)$/, GLASS = /^(glass|glass_curtain|glass_shop)$/;
const NOISE = 'float ign() { return fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); }';
// Flat shading of varyings is avoided everywhere: on Windows (ANGLE on D3D11) it costs a geometry shader, ten times slower.
// near tiles: shown where noise < uFade. Parents: shown where uHide[child] <= noise < uFade
const FADE = { near: ['uniform float uFade;', 'if (ign() >= uFade) discard;'], far: ['uniform float uFade; uniform float uHide[25]; varying float vKid;', '{ float q = ign(); if (q >= uFade || q < uHide[int(vKid + .5)]) discard; }'], lod: ['varying vec2 vLod;', '{ float q = ign(); if (q < vLod.x || q >= vLod.y) discard; }'] };
// instanced objects: aLod = (from, to) distance of this level; neighbours use the same formula, so they complement each other
export const LODV = `{ float d = distance(cameraPosition, (modelMatrix * vec4(instanceMatrix[3].xyz, 1.)).xyz); vLod = vec2(aLod.x <= 0. ? 0. : 1. - clamp((d - aLod.x * .93) / (aLod.x * .14), 0., 1.), 1. - clamp((d - aLod.y * .93) / (aLod.y * .14), 0., 1.)); if (vLod.x >= 1. || vLod.y <= 0.) gl_Position = vec4(2., 2., 2., 1.); }`;
const common = s => { // shiny surfaces reflect the sky, dull ones skip the costly lookups
  s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularColor *= mShiny; material.specularF90 *= mShiny;')
    .replace('#include <lights_fragment_maps>', `#if defined( RE_IndirectDiffuse ) && defined( USE_ENVMAP )\niblIrradiance += getIBLIrradiance(geometryNormal);\n#endif\n#if defined( RE_IndirectSpecular ) && defined( USE_ENVMAP )\nif (mShiny > .01) radiance += getIBLRadiance(geometryViewDir, geometryNormal, mRough) * mShiny * mEnv * mix(1., .4, smoothstep(30., 260., length(vViewPosition)));\n#endif\n`);
};
export class Uber {
  constructor(renderer, mats, loader) {
    Object.assign(this, { r: renderer, mats, loader, ids: [], layers: { a: 1, n: 1 }, ready: false, pool: new Map(), lod: new Map() });
    this.tab = new THREE.DataTexture(new Float32Array(32 * 256 * 4), 32, 256, THREE.RGBAFormat, THREE.FloatType); this.u = { tMat: { value: this.tab }, tAlb: { value: null }, tNor: { value: null }, tCut: { value: null } };
    const ex = n => renderer.extensions.has(n); this.s3 = ex('WEBGL_compressed_texture_s3tc') && ex('WEBGL_compressed_texture_s3tc_srgb') && ex('EXT_texture_compression_rgtc'); this.caps = { s3tc: this.s3 };
  }
  texture(i, srgb, aniso = 4) { // image from the worker -> three texture
    let t; if (i.mips) { t = new THREE.CompressedTexture(i.mips, i.w, i.h, i.mode === 3 ? THREE.RGBA_S3TC_DXT5_Format : i.mode === 5 ? THREE.RED_GREEN_RGTC2_Format : THREE.RGB_S3TC_DXT1_Format); t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; }
    else { t = i.bitmap ? new THREE.Texture(i.bitmap) : new THREE.DataTexture(i.data, i.w, i.h); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.premultiplyAlpha = false; t.flipY = false; }
    if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; t.onUpdate = () => { if (i.mips) t.mipmaps = []; i.bitmap?.close?.(); t.onUpdate = null; }; t.needsUpdate = true; return t;
  }
  /** Reads mats.defs and the list of material numbers, loads all textures into two arrays. */
  async load(ids) {
    const D = {}; for (const n of ids) D[n] = this.mats.defs[n.split('#')[0]]; /* "NAME#m": the same material, texture coordinates in 1/128 m */ this.ids = ids; const A = ['', ...new Set(ids.map(n => D[n]?.tex).filter(Boolean))], N = ['', ...new Set(ids.map(n => D[n]?.normal).filter(Boolean))], T = this.tab.image.data, c = new THREE.Color(), own = n => D[n].kit || D[n].sway || D[n].orm;
    const use = (L, k, cut) => L.filter(f => !f || ids.some(n => D[n]?.[k] === f && !own(n) && !!D[n].alphaTest === cut)), AA = use(A, 'tex', false), CC = use(A, 'tex', true), NN = use(N, 'normal', false);
    ids.forEach((n, i) => {
      const d = D[n] || { color: '#b9b4aa' }, o = i * 128, met = n.endsWith('#m') || d.size && !(d.size[0] === 1 && d.size[1] === 1), sc = met ? [1 / 128 / d.size[0], 1 / 128 / d.size[1]] : [1 / 8192, 1 / 8192]; c.set(d.color || '#ffffff');
      T.set([c.r, c.g, c.b, Math.max(0, (d.alphaTest ? CC : AA).indexOf(d.tex || ''))], o); T.set([d.rough ?? .85, d.metal ?? 0, d.env ?? 1, Math.max(0, NN.indexOf(d.normal || ''))], o + 4); T.set([...sc, d.normal ? d.normalScale ?? 1 : 0, d.offset || 0], o + 8); T.set([Math.min(d.glow || 0, 3), d.lit ? 1 : 0, d.alphaTest || 0, (GLASS.test(n) ? 1 : 0) + (GROUND.test(n) ? 2 : 0) + (d.palette ? 4 : 0)], o + 12);
      if (d.palette) { const P = d.palette.slice(0, 24), sum = P.reduce((a, p) => a + (p[1] ?? 1), 0); let a = 0; P.forEach((p, k) => { c.set(p[0]); a += (p[1] ?? 1) / sum; T.set([c.r, c.g, c.b, k === P.length - 1 ? 2 : a], o + 32 + 4 * k); }); }
    });
    this.tab.needsUpdate = true; const key = JSON.stringify([AA, NN, CC]); if (key === this.key) return; this.key = key; this.ready = false; const size = this.s3 ? SIZE : 512;
    const build = async (L, srgb, mode) => {
      const n = L.length, M = []; for (let a = size; a >= 1; a >>= 1) { const bl = this.s3 ? Math.ceil(a / 4) ** 2 * (mode === 1 ? 8 : 16) : a * a * 4; M.push({ width: a, height: a, bl, data: new Uint8Array(bl * n) }); }
      const fill = (k, q) => { if (q.mips) q.mips.forEach((m, i) => M[i].data.set(m.data, k * M[i].bl)); else { let w = size, s = q.data; for (const m of M) { m.data.set(s, k * m.bl); if (w > 1) { const h = w / 2, o = new Uint8Array(h * h * 4); for (let y = 0; y < h; y++) for (let x = 0; x < h; x++) for (let c = 0; c < 4; c++) o[4 * (y * h + x) + c] = (s[4 * (2 * y * w + 2 * x) + c] + s[4 * (2 * y * w + 2 * x + 1) + c] + s[4 * ((2 * y + 1) * w + 2 * x) + c] + s[4 * ((2 * y + 1) * w + 2 * x + 1) + c]) >> 2; s = o; w = h; } } } };
      if (this.s3) { if (mode !== 5) M.forEach(m => { m.data.fill(255, 0, m.bl); if (mode === 1) for (let i = 4; i < m.bl; i += 8) m.data.fill(0, i, i + 4); }); else M.forEach(m => { for (let i = 0; i < m.bl; i += 8) { m.data[i] = 128; m.data[i + 1] = 127; } }); } else M.forEach(m => m.data.fill(mode === 5 ? 128 : 255, 0, m.bl));
      await Promise.all(L.map((f, k) => f && this.loader({ tex: mode, url: `${this.mats.base}assets/tex/${f}`, size, srgb }, -1).then(q => fill(k, q)).catch(e => console.warn('texture', f, e))));
      let t; if (this.s3) { t = new THREE.CompressedArrayTexture(M.map(m => ({ data: m.data, width: m.width, height: m.height })), size, size, n, mode === 5 ? THREE.RED_GREEN_RGTC2_Format : mode === 3 ? THREE.RGBA_S3TC_DXT5_Format : THREE.RGB_S3TC_DXT1_Format); } else { t = new THREE.DataArrayTexture(M[0].data, size, size, n); t.generateMipmaps = true; }
      t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = this.mats.aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; this.r.initTexture(t); if (this.s3) t.mipmaps.forEach(m => { m.data = null; }); return t;
    };
    const [a, n, c3] = await Promise.all([build(AA, true, 1), build(NN, false, 5), CC.length > 1 ? build(CC, true, 3) : null]);
    for (const [k, t] of [['tAlb', a], ['tNor', n], ['tCut', c3 || a]]) { if (this.u[k].value !== t) this.u[k].value?.dispose(); this.u[k].value = t; }
    this.ready = true;
  }
  /** Builds every shader variant before it is needed, so that the first fade does not stop the picture. */
  async warm(scene, cam, more = []) {
    const G = this.dummies = new THREE.Group(), geo = ext => { const g = new THREE.BufferGeometry(), z = (n, k, t = Float32Array) => new THREE.BufferAttribute(new t(n * k), n, t !== Float32Array); g.setAttribute('position', z(3, 3)); g.setAttribute('normal', z(4, 3, Int8Array)); g.setAttribute('uv', z(2, 3)); g.setAttribute('color', z(4, 3, Uint8Array)); if (ext) g.setAttribute('aLod', new THREE.InstancedBufferAttribute(new Float32Array(2), 2)); return g; }, a = geo(), b = geo(true), white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.colorSpace = THREE.SRGBColorSpace; white.needsUpdate = true;
    const add = (m, lod) => { const o = lod ? new THREE.InstancedMesh(b, m, 1) : new THREE.Mesh(a, m); o.receiveShadow = true; G.add(o); }; for (const k of 'oct') { add(this.near(k)); add(this.near(k, 'near')); add(this.near(k, 'lod'), true); } for (const k of ['fa', 'fg', 'fv', 'fr']) for (const f of [false, true]) add(this.far(k, k[1] === 'a' || k[1] === 'g' ? white : null, f)); for (const n of this.ids) { const d = this.mats.defs[n]; if (d?.kit || d?.sway || d?.orm) add(this.own(n, 'lod'), true); } for (const m of more) { const g = new THREE.InstancedBufferGeometry(); for (const [k, n] of [['position', 3]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(9), n)); g.setAttribute('aP', new THREE.InstancedBufferAttribute(new Uint16Array(4), 4)); g.setAttribute('aQ', new THREE.InstancedBufferAttribute(new Uint8Array(4), 4)); const o = new THREE.Mesh(g, m); o.receiveShadow = true; G.add(o); }
    try { await this.r.compileAsync(G, cam, scene); } catch (e) { console.warn('warm', e); }
  }
  /** kind o | c | t, mode '' (plain) | 'near' (fading tile) | 'lod' (instances) */
  near(kind, mode = '') {
    const key = kind + mode; if (mode !== 'near' && this.lod.has(key)) return this.lod.get(key);
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, side: kind === 'c' ? THREE.DoubleSide : THREE.FrontSide }), U = this.u, mats = this.mats; m.name = 'near-' + key; m.userData.uFade = { value: 1 }; if (kind === 't') { m.transparent = true; m.depthWrite = false; m.opacity = .5; }
    if (kind === 'c') { m.alphaTest = .4; m.alphaToCoverage = true; }
    const F = FADE[mode];
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, U, { uFade: m.userData.uFade });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vW; varying vec2 vT; uniform highp sampler2D tMat; varying vec4 vA, vB, vC, vD;${mode === 'lod' ? ' varying vec2 vLod; attribute vec2 aLod;' : ''}`)
        .replace('#include <color_vertex>', `#include <color_vertex>
{ int id = int(color.a * 255. + .5); vA = texelFetch(tMat, ivec2(0, id), 0); vB = texelFetch(tMat, ivec2(1, id), 0); vC = texelFetch(tMat, ivec2(2, id), 0); vD = texelFetch(tMat, ivec2(3, id), 0); vT = uv * vC.xy; vColor.rgb = pow(color.rgb, vec3(2.2)) * vA.rgb;
#ifdef USE_INSTANCING
float hh = fract(sin(dot(floor(instanceMatrix[3].xz * 4.), vec2(12.9898, 78.233))) * 43758.5453); if (vD.w > 3.5) for (int i = 8; i < 32; i++) { vec4 p = texelFetch(tMat, ivec2(i, id), 0); if (hh < p.a) { vColor.rgb *= p.rgb; break; } }
#endif
}`).replace('#include <project_vertex>', '#include <project_vertex>\nif (vC.w > 0.) gl_Position = projectionMatrix * vec4(mvPosition.xyz * (1. - .0007 * vC.w), 1.);' + (mode === 'lod' ? '\n' + LODV : ''))
        .replace('#include <fog_vertex>', '#include <fog_vertex>\nvec4 wq = vec4(transformed, 1.);\n#ifdef USE_INSTANCING\nwq = instanceMatrix * wq;\n#endif\nvW = (modelMatrix * wq).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW; varying vec2 vT; uniform sampler2DArray tAlb, tNor;${kind === 'c' ? ' uniform sampler2DArray tCut;' : ''} varying vec4 vA, vB, vC, vD; ${NOISE} ${F ? F[0] : ''}`)
        .replace('#include <clipping_planes_fragment>', F ? F[1] : '')
        .replace('#include <map_fragment>', `float mKind = mod(floor(vD.w + .5), 4.), mGlass = mod(mKind, 2.), mGround = step(1.5, mKind); vec4 tc = texture(tAlb, vec3(vT, vA.w)); ${kind === 'c' ? 'if (vD.z > 0.) tc = texture(tCut, vec3(vT, vA.w));' : ''} diffuseColor *= tc; if (mGround > .5) diffuseColor.rgb = mix(diffuseColor.rgb, sqrt(diffuseColor.rgb * texture(tAlb, vec3(vT * .173 + .37, vA.w)).rgb), .55);`)
        .replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.rgb;')
        .replace('#include <alphatest_fragment>', kind === 'c' ? 'if (vD.z > 0.) { diffuseColor.a = smoothstep(vD.z, vD.z + fwidth(diffuseColor.a) + .001, diffuseColor.a); if (diffuseColor.a <= 0.) discard; } else diffuseColor.a = 1.;' : '')
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vB.x, mRough = vB.x, mShiny = max(1. - smoothstep(.4, .7, vB.x), smoothstep(.1, .3, vB.y)), mEnv = vB.z;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vB.y;')
        .replace('#include <normal_fragment_begin>', 'float mLit = vD.y, mGlow = vD.x;\n#include <normal_fragment_begin>')
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
if (vC.z > 0.) { vec3 p1 = dFdx(-vViewPosition), p2 = dFdy(-vViewPosition); vec2 t1 = dFdx(vT), t2 = dFdy(vT); vec3 a = cross(p2, normal), b = cross(normal, p1), T = a * t1.x + b * t2.x, B = a * t1.y + b * t2.y; float l = max(dot(T, T), dot(B, B)), k = l == 0. ? 0. : inversesqrt(l) * faceDirection; vec2 q = (texture(tNor, vec3(vT, vB.w)).xy * 2. - 1.) * vC.z; normal = normalize(T * q.x * k + B * q.y * k + normal * sqrt(max(.05, 1. - dot(q, q)))); }`);
      patchLook(s, mats); common(s);
    };
    m.customProgramCacheKey = () => `near-${key}`; if (mode !== 'near') this.lod.set(key, m); return m;
  }
  /** Shadow material of cut-out surfaces */
  get depthCut() {
    if (this._dc) return this._dc; const m = this._dc = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }), U = this.u;
    m.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 color; uniform highp sampler2D tMat; varying vec2 vT; varying vec2 vQ;').replace('#include <project_vertex>', '#include <project_vertex>\n{ int id = int(color.a * 255. + .5); vT = uv * texelFetch(tMat, ivec2(2, id), 0).xy; vQ = vec2(texelFetch(tMat, ivec2(0, id), 0).w, texelFetch(tMat, ivec2(3, id), 0).z); }'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2DArray tCut; varying vec2 vT; varying vec2 vQ;').replace('#include <map_fragment>', 'if (vQ.y > 0. && texture(tCut, vec3(vT, vQ.x)).a < vQ.y) discard;'); }; return m;
  }
  /** kind fa (atlas), fg (ground picture), fv (vertex colours), fr (vertex colours, gloss in alpha); fade: own uFade / uHide */
  far(kind, map, fade) {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, map: map || null }), mats = this.mats; m.name = 'far-' + kind; const F = fade && FADE.far; if (fade) { m.userData.uFade = { value: 1 }; m.userData.uHide = { value: new Float32Array(25) }; }
    m.onBeforeCompile = s => {
      if (fade) { s.uniforms.uFade = m.userData.uFade; s.uniforms.uHide = m.userData.uHide; }
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vW;${kind === 'fr' ? ' varying float vGl;' : ''}${fade ? ' varying float vKid;' : ''}`).replace('#include <color_vertex>', `#include <color_vertex>\nvColor.rgb = pow(color.rgb, vec3(2.2)); ${kind === 'fr' ? 'int ca = int(color.a * 255. + .5); vGl = float(ca / 4) / 63.;' : ''} ${fade ? `vKid = ${kind === 'fr' ? 'float(ca % 4)' : 'floor(color.a * 255. + .5)'};` : ''}`).replace('#include <fog_vertex>', '#include <fog_vertex>\nvW = (modelMatrix * vec4(transformed, 1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW;${kind === 'fr' ? ' varying float vGl;' : ''} ${NOISE} ${F ? F[0] : ''}`).replace('#include <clipping_planes_fragment>', F ? F[1] : '')
        .replace('#include <map_fragment>', '#include <map_fragment>\nfloat mGl = ' + (kind === 'fa' ? '(1. - diffuseColor.a) / .784' : kind === 'fr' ? 'vGl' : '0.') + '; diffuseColor.a = 1.;').replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.rgb;')
        .replace('#include <roughnessmap_fragment>', 'float mRough = .12, mShiny = mGl, mEnv = 3., roughnessFactor = mix(.92, .12, mGl);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = .55 * mGl;')
        .replace('#include <normal_fragment_begin>', `float mLit = mGl, mGlow = 0., mGlass = mGl, mGround = ${kind === 'fg' ? '1.' : '0.'};\n#include <normal_fragment_begin>`);
      patchLook(s, mats); common(s);
    };
    m.customProgramCacheKey = () => `far-${kind}-${!!fade}`; return m;
  }
  /** One of the site's own materials (special shaders), with distance fading for instances */
  own(name, mode) {
    const key = `own-${name}-${mode}`; let m = this.lod.get(key); if (m) return m; m = this.mats.make ? this.mats.make(name) : this.mats.get(name).clone(); const b = m.onBeforeCompile, k = m.customProgramCacheKey?.() || name, leaf = this.mats.defs[name]?.kit?.type === 'leaf';
    if (mode === 'lod') { m.onBeforeCompile = (s, r) => { b.call(m, s, r); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vLod; attribute vec2 aLod; varying vec3 vTint; uniform sampler2D uNoise;').replace('#include <project_vertex>', '#include <project_vertex>\nvTint = ' + (leaf ? TINT.replace('%', '(modelMatrix * vec4(instanceMatrix[3].xyz, 1.))') : 'vec3(1.)') + ';\n' + LODV); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${NOISE} ${FADE.lod[0]} varying vec3 vTint;`).replace('#include <clipping_planes_fragment>', FADE.lod[1]).replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= vTint;'); }; m.customProgramCacheKey = () => k + '-lod' + leaf; }
    this.lod.set(key, m); return m;
  }
}
