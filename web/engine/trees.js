// All trees beyond the reach of the real models: pictures (8 directions x 2 heights, blended) in one draw call per tile.
// Far away only a part of the trees is drawn, a little larger; every tree shrinks away by itself with the distance, so nothing pops.
import * as THREE from 'three';
import { patchLook } from './materials.js';
export const TINT = 'mix(vec3(.84, .9, .78), vec3(1.12, 1.07, 1.03), textureLod(uNoise, %.xz / 290., 0.).r)';
const VERT = `
attribute vec4 aP; attribute vec4 aQ; uniform sampler2D tKind; uniform vec3 uEye; uniform float uFar, uN, uGrow; varying vec4 vR0, vR1, vR2, vR3; varying vec2 vQ; varying vec4 vMix; varying vec3 vRt, vUp, vTo; float vCrown = 0.;
vec4 kt(int i) { return texelFetch(tKind, ivec2(i, int(aQ.x + .5)), 0); }
vec3 tree(vec3 toLight, float useLight) {
  vec3 c = (modelMatrix * vec4(aP.xyz, 1.)).xyz; vec4 a = kt(0), b = kt(1); float dist = distance(uEye, c), near = b.z, keep = clamp(pow(uFar / max(dist, 1.), 1.05), .2, 1.), r = float(gl_InstanceID) / uN;
  float sc = aP.w * .001 * pow(keep, -uGrow) * (keep >= 1. ? 1. : smoothstep(0., .14 * keep, keep - r)); vMix = vec4(near <= 0. ? 0. : 1. - clamp((dist - near * .93) / (near * .14), 0., 1.), 0., 0., 0.);
  if (vMix.x >= 1. || sc <= .001 || b.w < .5) { vMix.x = 1.; return vec3(0., -1e5, 0.); }
  vec3 to = useLight > .5 ? toLight : normalize(uEye - c - vec3(0., a.y * .5 * sc, 0.)); float el = asin(clamp(to.y, 0., 1.)), t = clamp(el / .7854, 0., 1.), az = atan(-to.z, to.x), q = mod((az - aQ.y * .0245437) / .7853982, 8.), f = floor(q); vMix.y = smoothstep(.25, .75, q - f); vMix.z = smoothstep(0., .14, t - .3 - .5 * aQ.z / 255.);
  int i = int(f), j = int(mod(f + 1., 8.)); vR0 = kt(2 + i); vR1 = kt(2 + j); vR2 = kt(10 + i); vR3 = kt(10 + j); float w = mix(a.x, a.w, t), h = mix(a.y, b.x, t), z = mix(a.z, b.y, t), se = sin(el), ce = cos(el);
  vCrown = w * .6 * sc; vRt = vec3(-sin(az), 0., -cos(az)); vUp = vec3(-cos(az) * se, ce, sin(az) * se); vTo = to; vQ = vec2(position.x + .5, position.y); return c + (vRt * position.x * w + vUp * (z + position.y * h) + to * h * .42 * se) * sc;
}`;
const FRAG = `uniform sampler2D tPic; varying vec4 vR0, vR1, vR2, vR3; varying vec2 vQ; varying vec4 vMix; float ign() { return fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); }
vec4 pic(sampler2D s, bool top) { vec4 a = top ? vR2 : vR0, b = top ? vR3 : vR1; return mix(texture2D(s, mix(a.xy, a.zw, vQ)), texture2D(s, mix(b.xy, b.zw, vQ)), vMix.y); }
vec4 both(sampler2D s) { return vMix.z <= 0. ? pic(s, false) : vMix.z >= 1. ? pic(s, true) : mix(pic(s, false), pic(s, true), vMix.z); }`;
export class Trees {
  constructor(world) {
    Object.assign(this, { w: world, kinds: new Map(), near: new Map(), tiles: new Map(), ready: false }); const d = this.data = new THREE.DataTexture(new Float32Array(20 * 64 * 4), 20, 64, THREE.RGBAFormat, THREE.FloatType); d.needsUpdate = true;
    this.u = { tKind: { value: d }, tPic: { value: null }, tNrm: { value: null }, uEye: { value: new THREE.Vector3() } };
    const g = this.quad = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-.5, 0, 0, .5, 0, 0, .5, 1, 0, -.5, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.load();
  }
  async load() {
    const B = this.w.base; try {
      const j = await (await fetch(B + 'assets/kit/impostors.json', { cache: 'no-cache' })).json(), get = (f, mode, srgb) => this.w.L.get({ tex: mode, url: `${B}assets/tex/${f}?${j.v || 1}`, size: j.size, srgb }, -1), [a, n] = await Promise.all([get(j.tex, 3, true), get(j.normal, 1, false)]);
      this.u.tPic.value = this.w.uber.texture(a, true, 2); this.u.tNrm.value = this.w.uber.texture(n, false, 1); this.items = j.items; this.ready = true; for (const t of this.tiles.values()) this.number(t); this.w.propsDirty = true;
    } catch (e) { console.warn('trees', e); }
  }
  has(n) { return !!this.items?.[n]; }
  kind(n) { // row of the table
    let k = this.kinds.get(n); if (k !== undefined) return k; k = this.kinds.size; this.kinds.set(n, k); const i = this.items?.[n], T = this.data.image.data, o = k * 80; if (i) { T.set([i.w, i.h, i.z, i.topw, i.toph, i.topz, 0, 1], o); i.views.forEach((r, q) => T.set(r, o + 8 + 4 * q)); i.top.forEach((r, q) => T.set(r, o + 40 + 4 * q)); } this.data.needsUpdate = true; return k;
  }
  number(t) { if (!this.ready || t.ok) return; const m = t.names.map(n => this.kind(n)), q = t.q; for (let i = 0; i < q.length; i += 4) q[i] = m[q[i]] ?? 63; t.mesh.geometry.attributes.aQ.needsUpdate = true; t.ok = true; }
  material() {
    const m = new THREE.MeshLambertMaterial({ alphaTest: .4, side: THREE.DoubleSide }), mats = this.w.mats; m.alphaToCoverage = true; m.name = 'trees'; m.userData = { uFade: { value: 1 }, uHide: { value: new Float32Array(4) }, uFar: { value: 800 }, uN: { value: 1 }, uGrow: { value: .42 } };
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, this.u, m.userData); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vW, vTint; varying float vKid; uniform sampler2D uNoise; uniform vec3 uSun; ${VERT}`).replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(0., 1., 0.);').replace('#include <begin_vertex>', `vec3 wp = tree(vec3(0.), 0.), transformed = vec3(0.); vW = wp; vec3 c0 = (modelMatrix * vec4(aP.xyz, 1.)).xyz; vTint = ${TINT.replace('%', 'c0')}; vKid = (aP.x > 32767.5 ? 1. : 0.) + (aP.z < 32767.5 ? 2. : 0.);`)
        .replace('#include <project_vertex>', 'vec4 mvPosition = viewMatrix * vec4(wp, 1.); gl_Position = projectionMatrix * mvPosition;').replace('#include <worldpos_vertex>', 'vec4 worldPosition = vec4(wp + uSun * vCrown, 1.);');       // light is looked up in front of the crown, so a picture is not cut in two by its own shadow
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW, vTint, vRt, vUp, vTo; varying float vKid; uniform sampler2D tNrm; uniform float uFade, uHide[4]; ${FRAG}`).replace('#include <clipping_planes_fragment>', '{ float q = ign(); if (q >= uFade || q < uHide[int(vKid + .5)] || q < vMix.x) discard; }')
        .replace('#include <map_fragment>', 'diffuseColor = both(tPic); { vec2 dx = dFdx(vQ * 128.), dy = dFdy(vQ * 128.); diffuseColor.a *= 1. + max(0., .5 * log2(max(dot(dx, dx), dot(dy, dy)))) * .3; } diffuseColor.rgb *= vTint;')
        .replace('#include <alphatest_fragment>', '{ float w = min(fwidth(diffuseColor.a), .25) + .001; diffuseColor.a = smoothstep(.36 - w * .5, .36 + w * .5, diffuseColor.a); } if (diffuseColor.a <= 0.) discard;')
        .replace('#include <normal_fragment_begin>', 'const float mLit = 0., mGlow = 0., mGlass = 0., mGround = 0.;\n#include <normal_fragment_begin>')
        .replace('#include <normal_fragment_maps>', '{ vec3 n = both(tNrm).xyz * 2. - 1.; normal = normalize((viewMatrix * vec4(normalize(vRt * n.x + vUp * n.y + vTo * n.z), 0.)).xyz + (viewMatrix * vec4(uSun, 0.)).xyz * .45); }\n#include <normal_fragment_maps>'); patchLook(s, mats);
    }; m.customProgramCacheKey = () => 'trees'; return m;
  }
  get depth() {
    if (this._d) return this._d; const m = this._d = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }); m.onBeforeCompile = s => {
      Object.assign(s.uniforms, this.u, { uSunL: this.w.mats.look.uSun, uFar: { value: 1e5 }, uN: { value: 1e6 }, uGrow: { value: 0 } }); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nuniform vec3 uSunL; ${VERT}`).replace('#include <begin_vertex>', 'vec3 wp = tree(normalize(uSunL), 1.), transformed = vec3(0.);').replace('#include <project_vertex>', 'vec4 mvPosition = viewMatrix * vec4(wp, 1.); gl_Position = projectionMatrix * mvPosition;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${FRAG}`).replace('#include <map_fragment>', 'if (pic(tPic, vMix.z > .5).a < .4) discard;');
    }; m.customProgramCacheKey = () => 'treesd'; return m;
  }
  attach(n, t) {
    this.detach(n); if (!t) return; const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', this.quad.attributes.position); g.setIndex(this.quad.index); g.setAttribute('aP', new THREE.InstancedBufferAttribute(t.p, 4)); g.setAttribute('aQ', new THREE.InstancedBufferAttribute(t.q, 4)); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(32768, 800, 32768), 50000);
    const m = new THREE.Mesh(g, this.material()), o = { mesh: m, names: t.names, q: t.q, n: t.n, bytes: t.n * 12 }; m.name = 'trees'; m.matrixAutoUpdate = false; m.matrix.makeScale(...t.s).setPosition(...t.o); m.receiveShadow = true; m.castShadow = n.type === 'T'; m.customDepthMaterial = this.depth; m.raycast = () => {}; m.visible = false; this.w.root.add(m); m.updateMatrixWorld(true); this.tiles.set(n, o); this.w.mem += o.bytes; this.number(o);
  }
  detach(n) { const o = this.tiles.get(n); if (!o) return; this.tiles.delete(n); this.w.root.remove(o.mesh); o.mesh.geometry.dispose(); o.mesh.material.dispose(); this.w.mem -= o.bytes; }
  /** reach of the real models per kind; moves smoothly towards the wanted value */
  reach(name, want) { const was = this.near.get(name) || 0, v = want < was ? want : Math.min(want, was + 18); if (v !== was) { this.near.set(name, v); this.data.image.data[this.kind(name) * 80 + 6] = v; this.data.needsUpdate = true; } return v !== was; }
  update(cam) {
    const k = this.w.k; this.u.uEye.value.copy(cam.position); if (!this.ready) return;
    for (const [n, o] of this.tiles) {
      const Q = n.type === 'Q', R = n.type === 'R' || Q, m = o.mesh, u = m.material.userData; let full = 0; if (Q) { const a = n.kids[0], e = a && (this.tiles.get(a)?.ok || a.eff >= 1) ? a.eff : 0; u.uHide.value.fill(e); if (e >= 1) full = 4; } else if (R) { u.uHide.value.fill(0); for (const a of n.kids) { const e = this.tiles.get(a)?.ok || a.eff >= 1 ? a.eff : 0; u.uHide.value[a.kid] = e; if (e >= 1) full++; } }
      m.visible = !!o.ok && n.eff > 0 && full < 4; if (!m.visible) continue; const d = Math.max(1, this.w.dist(n.box)); u.uFar.value = (Q ? 9000 : R ? 2900 : 760) * k; u.uGrow.value = R ? .25 : .42; u.uFade.value = n.eff; u.uN.value = o.n; m.geometry.instanceCount = Math.ceil(o.n * Math.min(1, Math.max(.2, (u.uFar.value / d) ** 1.05)));
    }
  }
}
