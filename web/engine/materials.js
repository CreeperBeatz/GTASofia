// Shared material library. Names come from the model files, looks come from materials.json.
// patchLook() holds everything that shapes the picture (daylight response, haze, night), so other shaders can use the same look.
import * as THREE from 'three';

// AgX tone curve with a little more contrast and colour than the stock version
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(/vec3 CustomToneMapping\([^}]*\}/, `
vec3 CustomToneMapping( vec3 color ) {
  const mat3 inM = mat3(vec3(.856627153315983,.137318972929847,.11189821299995),vec3(.0951212405381588,.761241990602591,.0767994186031903),vec3(.0482516061458583,.101439036467562,.811302368396859));
  const mat3 outM = mat3(vec3(1.1271005818144368,-.1413297634984383,-.14132976349843826),vec3(-.11060664309660323,1.157823702216272,-.11060664309660294),vec3(-.016493938717834573,-.016493938717834257,1.2519364065950405));
  color = inM * (LINEAR_SRGB_TO_LINEAR_REC2020 * (color * toneMappingExposure));
  color = clamp((log2(max(color, 1e-10)) + 12.47393) / 16.5, 0., 1.);
  color = agxDefaultContrastApprox(color);
  float l = dot(color, vec3(.2126, .7152, .0722)); color = pow(max(color, 0.), vec3(1.2)); color = max(mix(vec3(pow(max(l, 0.), 1.2)), color, 1.12), 0.);
  return clamp(LINEAR_REC2020_TO_LINEAR_SRGB * pow(max(outM * color, 0.), vec3(2.2)), 0., 1.);
}`);

const GROUND = /^(asphalt|asphalt_old|cobble|paving|paving_slab|gravel|soil|grass|grass_dry|leaves_ground|sand|ballast)$/, GLASS = /^(glass|glass_curtain|glass_shop)$/;

// haze in front of everything; the sky uses the same colours, so far things melt into the horizon
export const HAZE = `
uniform vec3 uSun, uHor, uHorSun, uHazeBlue; uniform vec2 uHaze;
vec3 hazeCol(vec3 d) { return mix(uHor, uHorSun, .8 * pow(max(dot(d, uSun), 0.), 5.)); }
vec3 haze(vec3 c, vec3 p) {
  vec3 v = p - cameraPosition; float L = length(v), k = v.y / uHaze.y, q = abs(k) < .001 ? 1. : (1. - exp(-k)) / k;
  float a = 1. - exp(-uHaze.x * L * q * exp(-max(cameraPosition.y, 0.) / uHaze.y)); vec3 h = hazeCol(v / max(L, .001));
  return mix(c, mix(uHazeBlue, h, a), a);
}`;

// soft glow on every surface along the border of the current work area, and a short one around tiles that were just renewed
const MARKS = `
uniform vec4 uArea, uPulse[4]; uniform float uAreaOn, uPulseOn; uniform sampler2D uCells;
float edge(vec4 b, vec2 p, float w) { vec2 q = min(p - b.xy, b.zw - p); float d = min(q.x, q.y); return d < 0. ? 0. : .75 * exp(-d * d / (w * w)) + .25 * exp(-d / (w * 7.)); }
vec3 marks(vec3 c) {
  if (uAreaOn + uPulseOn < .004) return c; float w = clamp(length(vW - cameraPosition) * .0034, .5, 9.), g = 0.; if (uAreaOn > .004) g = edge(uArea, vW.xz, w) * uAreaOn;
  if (uPulseOn > .004) for (int i = 0; i < 4; i++) { vec4 b = uPulse[i]; if (b.w > .004) g = max(g, b.w * (edge(vec4(b.xy - b.z, b.xy + b.z), vW.xz, w * .6) * .55 + .05 * step(max(abs(vW.x - b.x), abs(vW.z - b.y)), b.z))); }
  if (uAreaOn > .004) { float L = length(vW - cameraPosition); vec2 a = (vW.xz - uArea.xy) / (uArea.zw - uArea.xy); if (L > 700. && a.x > 0. && a.y > 0. && a.x < 1. && a.y < 1.) { vec4 s = texture2D(uCells, a); c = mix(c, s.rgb * mix(1., .10, uNight), s.a * uAreaOn * .75 * smoothstep(700., 2600., L)); } }     // cells by state, only from afar
  return mix(c, vec3(1., .55, .12) * mix(1.25, .12, uNight), g * mix(.95, .6, uNight));
}`;

const noiseTexture = () => { const n = 128, a = new Uint8Array(n * n * 4); let s = 7; for (let i = 0; i < a.length; i++) { s = (s * 1103515245 + 12345) & 0x7fffffff; a[i] = s >> 16; } const t = new THREE.DataTexture(a, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t; };

/** Adds the common look to a Standard or Lambert shader. Needs in the fragment shader: vec3 vW (world position), diffuseColor,
 *  and before <normal_fragment_begin> the floats mLit, mGlow, mGlass, mGround (0..1). */
export function patchLook(s, mats, { far = false } = {}) {
  Object.assign(s.uniforms, mats.look);
  s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
uniform float uNight, uTime; uniform sampler2D uNoise, uLampMap; uniform vec3 uLampO, uBounce; ${HAZE} 
float h31(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }`)
    .replace('#include <normal_fragment_begin>', `
{ vec2 q = vW.xz + vW.y * vec2(.37, .61); vec4 n1 = texture2D(uNoise, q / 1500.); ${far ? '' : 'vec4 n2 = texture2D(uNoise, q / 210.);'}
  float v = ${far ? 'n1.r - .5' : 'n1.r * .55 + n2.g * .45 - .5'}; diffuseColor.rgb *= 1. + v * mix(.13, .42, mGround); diffuseColor.rgb *= mix(vec3(1.), vec3(1.05, 1., .9), (n1.b - .35) * mGround); }
#include <normal_fragment_begin>`)
    .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
if (mGlass > .5) { vec3 c = floor(vW / vec3(1.35, 2.85, 1.35)); float r = h31(c); diffuseColor.rgb = mix(diffuseColor.rgb * (.7 + .6 * r), vec3(.5, .48, .43), step(.82, r) * .45); normal = normalize(normal + (vec3(r, fract(r * 17.), fract(r * 31.)) - .5) * .05); }`)
    .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance += diffuseColor.rgb * mGlow * uNight;
if (uNight > .01) {
  if (mLit > .01) { vec3 c = floor(vW / vec3(2.6, 2.85, 2.6)); float r = h31(c), k = fract(r * 37.); totalEmissiveRadiance += mLit * step(.64, r) * uNight * mix(vec3(1., .6, .27), vec3(.8, .88, 1.), step(.94, r)) * (.16 + .5 * k * k); }
  vec2 lu = (vW.xz - uLampO.xy) * uLampO.z, li = min(lu, 1. - lu); vec4 lp = texture2D(uLampMap, lu); float w = min(lp.r, 1.4) * smoothstep(0., .06, min(li.x, li.y)), dy = vW.y - lp.g / max(lp.r, .001);
  float up = dot(normal, (viewMatrix * vec4(0., 1., 0., 0.)).xyz); totalEmissiveRadiance += diffuseColor.rgb * (1. - mGlow) * vec3(1., .74, .46) * w * uNight * .85 * (.45 + .55 * max(up, 0.)) * exp(-max(dy - 5., 0.) * .3) * smoothstep(-9., -2., dy);
}`)
    .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
#if defined( RE_IndirectDiffuse )
{ vec3 nW = normalize((vec4(geometryNormal, 0.) * viewMatrix).xyz); irradiance += uBounce * (1. - .75 * abs(nW.y)) * (.4 + .6 * max(0., -dot(nW, normalize(vec3(uSun.x, 0., uSun.z) + 1e-4)))); }
#endif`)
    .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = haze(marks(gl_FragColor.rgb), vW);').replace('void main() {', MARKS + '\nvoid main() {');
}

const sleep = ms => new Promise(r => setTimeout(r, ms)), plains = new Map(), plain = c => { let k = plains.get(c); if (!k) { k = document.createElement('canvas'); k.width = k.height = 4; const g = k.getContext('2d'); g.fillStyle = c; g.fillRect(0, 0, 4, 4); plains.set(c, k); } return k; };
async function picture(u) { for (let n = 0; ; n++) try { const r = await fetch(u); if (r.status === 404) throw Object.assign(new Error(u), { gone: true }); if (!r.ok) throw new Error(u + ' ' + r.status); return await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); } catch (e) { if (e.gone || n > 7) throw e; await sleep(400 * 2 ** Math.min(n, 5)); } }
let busy = 0; const waiting = [], queue = f => new Promise((ok, no) => { const go = () => { busy++; f().then(ok, no).finally(() => { busy--; waiting.shift()?.(); }); }; busy < 6 ? go() : waiting.push(go); });

let kitPatch = null, kitAsked = null; const loadKit = () => kitAsked ||= fetch(new URL('./kit.js', import.meta.url), { method: 'HEAD' }).then(r => r.ok ? import('./kit.js') : null).then(m => { kitPatch = m?.kitPatch || null; }).catch(() => {});

export class Materials {
  constructor(renderer, base) {
    this.base = base; this.cache = new Map(); this.defs = {}; this.onload = null; this.aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy()); this.tl = new THREE.TextureLoader(); this.missing = new Set(); this.reducedMotion = false; this.sway = { value: 1 };
    const V = (...a) => ({ value: new THREE.Vector3(...a) }), dark = new THREE.DataTexture(new Uint8Array(4), 1, 1); dark.needsUpdate = true;
    this.look = { uNight: { value: 0 }, uTime: { value: 0 }, uNoise: { value: noiseTexture() }, uLampMap: { value: dark }, uLampO: V(0, 0, 0), uBounce: V(.3, .28, .24), uSun: V(0, 1, 0), uHor: V(.6, .7, .8), uHorSun: V(.8, .8, .75), uHazeBlue: V(.35, .5, .7), uHaze: { value: new THREE.Vector2(8e-5, 1100) },
      uArea: { value: new THREE.Vector4() }, uAreaOn: { value: 0 }, uPulse: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) }, uPulseOn: { value: 0 }, uCells: { value: dark } }; this.night = this.look.uNight;
  }
  async load(v = '') { const d = await (await fetch(`${this.base}materials.json?${v}`)).json(); if (Object.values(d).some(x => x.kit)) await loadKit(); this.defs = d; for (const [n, m] of this.cache) this.apply(m, n); this.onload?.(); return this; }
  /** A texture that shows a plain colour until its picture is there, and tries again when the connection fails. Never black. */
  tex(file, size, srgb, clear = false) {
    const t = new THREE.Texture(plain(srgb ? (clear ? '#0000' : '#c9c6bf') : '#8080ff')); t.wrapS = t.wrapT = THREE.RepeatWrapping; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = this.aniso; if (size) t.repeat.set(1 / size[0], 1 / size[1]); t.flipY = false; t.needsUpdate = true;
    const u = `${this.base}assets/tex/${file}`, M = this.tl.manager; M.itemStart(u); queue(() => picture(u)).then(i => { t.dispose(); t.source = new THREE.TextureSource(i); t.needsUpdate = true; }).catch(() => M.itemError(u)).finally(() => M.itemEnd(u)); return t;
  }
  apply(m, name) {
    const d = this.defs[name]; if (!d) { if (!this.missing.has(name)) { this.missing.add(name); console.warn('MISSING MATERIAL ' + name); } m.color.set('#b9b4aa'); return; }
    m.color.set(d.color || '#ffffff'); if (m.isMeshStandardMaterial) { m.roughness = d.rough ?? .85; m.metalness = d.metal ?? 0; } m.side = d.double ? THREE.DoubleSide : THREE.FrontSide;
    const key = JSON.stringify([d.tex, d.normal, d.size, d.orm]); if (m.userData.key !== key) {
      m.userData.key = key; for (const k of ['map', 'normalMap', 'roughnessMap']) m[k]?.dispose(); m.map = d.tex ? this.tex(d.tex, d.size, true, !!d.alphaTest) : null; m.normalMap = d.normal ? this.tex(d.normal, d.size, false) : null; if (d.normalScale) m.normalScale.setScalar(d.normalScale);
      if (m.isMeshStandardMaterial) { m.roughnessMap = m.metalnessMap = d.orm ? this.tex(d.orm, d.size, false) : null; if (d.orm) { m.roughness = 1; m.metalness = 1; } }
    }
    if (d.alphaTest) { m.alphaTest = d.alphaTest; m.alphaToCoverage = true; } if (d.opacity < 1) { m.transparent = true; m.opacity = d.opacity; m.depthWrite = false; }
    if (d.offset) { m.polygonOffset = true; m.polygonOffsetFactor = m.polygonOffsetUnits = -d.offset; }        // decals such as road markings
    m.userData.glow.value = Math.min(d.glow || 0, 3); m.userData.lit.value = d.lit ? 1 : 0; m.needsUpdate = true;      // glow: emissive at night; lit: random windows glow at night
  }
  make(name, fade = null) {
    const d = this.defs[name] || {}, cheap = (d.rough ?? .85) > .55 && !(d.metal > .2) && !d.orm, m = cheap ? new THREE.MeshLambertMaterial({ vertexColors: true }) : new THREE.MeshStandardMaterial({ vertexColors: true }); m.name = name; m.userData.glow = { value: 0 }; m.userData.lit = { value: 0 }; this.apply(m, name);
    const ground = GROUND.test(name), glass = GLASS.test(name), leaf = !d.kit && (d.sway ?? (/^(leaf|hedge)/.test(name) ? (name === 'hedge' ? .3 : 1) : 0)), type = `${cheap ? 'L' : 'S'}${+ground}${+glass}${leaf ? leaf : 0}${fade ? 'f' : ''}${d.kit?.type || ''}`;
    m.onBeforeCompile = s => {
      s.uniforms.uGlow = m.userData.glow; s.uniforms.uLit = m.userData.lit; s.uniforms.uTime = this.look.uTime; s.uniforms.uSway = this.sway; if (fade) s.uniforms.uFade = fade;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform float uTime, uSway;').replace('#include <color_vertex>', '#include <color_vertex>\n#ifdef USE_COLOR_ALPHA\nvColor.rgb = pow(color.rgb, vec3(2.2));\n#elif defined(USE_COLOR)\nvColor.rgb = pow(color.rgb, vec3(2.2));\n#endif')
        .replace('#include <fog_vertex>', '#include <fog_vertex>\nvec4 wq = vec4(transformed, 1.);\n#ifdef USE_INSTANCING\nwq = instanceMatrix * wq;\n#endif\nvW = (modelMatrix * wq).xyz;');
      if (leaf) s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n{ vec3 o = position;\n#ifdef USE_INSTANCING\no += instanceMatrix[3].xyz;\n#endif\nfloat w = uTime * 1.3 + o.x * .31 + o.z * .27; transformed.xz += vec2(sin(w) + .4 * sin(w * 2.7 + o.y), cos(w * .8) + .4 * sin(w * 3.1 + o.y)) * ${(leaf * .009).toFixed(4)} * uSway * min(position.y, 9.); }`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW; uniform float uGlow, uLit;${fade ? ' uniform float uFade;' : ''}`)
        .replace('#include <normal_fragment_begin>', `float mLit = uLit, mGlow = uGlow, mGlass = ${glass ? '1.' : '0.'}, mGround = ${ground ? '1.' : '0.'};\n#include <normal_fragment_begin>`);
      if (fade) s.fragmentShader = s.fragmentShader.replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n{ float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); if (uFade >= 0. ? n >= uFade : n < -uFade) discard; }');
      patchLook(s, this);
      if (ground) s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n#ifdef USE_MAP\ndiffuseColor.rgb = mix(diffuseColor.rgb, sqrt(diffuseColor.rgb * texture2D(map, vMapUv * .173 + .37).rgb), .55);\n#endif');   // a second, larger scale hides the tiling
      if (leaf) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(mix(normal, (viewMatrix * vec4(0., 1., 0., 0.)).xyz, .55));');
      if (d.kit && kitPatch) kitPatch(s, m, d);
    };
    m.customProgramCacheKey = () => d.kit ? `kit-${d.kit.type}-${type}-${d.sway ?? ''}-${JSON.stringify(d.palette || '')}` : type; return m;
  }
  /** For simple extra meshes (landscape around the city): same daylight and haze. */
  patchPlain(m) {
    m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvW = (modelMatrix * vec4(transformed, 1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <normal_fragment_begin>', 'const float mLit = 0., mGlow = 0., mGlass = 0., mGround = 1.;\n#include <normal_fragment_begin>'); patchLook(s, this, { far: true }); }; m.customProgramCacheKey = () => 'plain'; return m;
  }
  get(name) { let m = this.cache.get(name); if (!m) this.cache.set(name, m = this.make(name)); return m; }
  /** Dithered appearing (dir 1) or disappearing (dir -1) of everything below an object. */
  fader(obj, dir = 1) {
    const f = { value: dir > 0 ? 0 : -.0001 }, own = new Map(), L = []; obj.traverse(o => { if (o.isMesh && this.cache.get(o.material.name) === o.material) { const n = o.material.name; if (!own.has(n)) own.set(n, this.make(n, f)); L.push([o, o.material]); o.material = own.get(n); } });
    for (const [n, m] of own) { const b = this.cache.get(n); for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap']) if (m[k] && m[k] !== b[k]) { m[k].dispose(); m[k] = b[k]; } }
    return { set: t => { t = Math.min(1, Math.max(0, t)); f.value = dir > 0 ? t : -Math.max(t, .0001); }, end: () => { for (const [o, m] of L) o.material = m; for (const m of own.values()) m.dispose(); } };
  }
}
