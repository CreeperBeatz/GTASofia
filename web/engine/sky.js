// Sun, sky, clouds, haze, light of the surroundings, shadows and street lamps for any hour of the day.
import * as THREE from 'three';
import { SunLight } from 'three/addons/lights/SunLight.js';
import { HAZE } from './materials.js';
const D = Math.PI / 180, LAT = 42.68 * D, DECL = 17.5 * D, NOON = 13.4, clamp = THREE.MathUtils.clamp;       // a clear day in early August, local time

// colours by height of the sun (degrees): sunlight, its strength, top of the sky, horizon, horizon below the sun, light thrown back by the sunlit streets, exposure, night
const KEY = [
  [-12, '#8fa8dd', .0, [.008, .013, .030], [.030, .038, .056], [.034, .038, .054], .045, 2.0, 1],
  [-5, '#ff8a50', .0, [.018, .034, .085], [.10, .095, .12], [.34, .17, .10], .07, 1.75, 1],
  [-1, '#ff8848', .25, [.05, .095, .22], [.30, .24, .24], [.95, .48, .22], .15, 1.5, .75],
  [4, '#ffa868', 2.5, [.10, .20, .42], [.52, .46, .42], [1.25, .78, .42], .28, 1.4, .18],
  [12, '#ffcd98', 3.9, [.12, .255, .56], [.62, .64, .64], [1.15, .92, .66], .40, 1.36, 0],
  [28, '#ffe7c8', 4.7, [.115, .27, .62], [.60, .74, .88], [.95, .95, .90], .48, 1.2, 0],
  [65, '#fff1dc', 4.9, [.10, .255, .62], [.58, .75, .93], [.80, .90, .98], .54, 1.15, 0]];
const C = c => new THREE.Color(c), mix = (a, b, t) => a + (b - a) * t;
function look(el) { let i = 0; while (i < KEY.length - 2 && el > KEY[i + 1][0]) i++; const a = KEY[i], b = KEY[i + 1], t = clamp((el - a[0]) / (b[0] - a[0]), 0, 1), v = k => a[k].map((x, j) => mix(x, b[k][j], t)); return { sun: C(a[1]).lerp(C(b[1]), t), I: mix(a[2], b[2], t), zen: v(3), hor: v(4), horSun: v(5), bounce: mix(a[6], b[6], t), exp: mix(a[7], b[7], t), night: mix(a[8], b[8], t) }; }

const SKY = env => `varying vec3 vD; uniform vec3 uZen, uDisc, uMoon; uniform float uTime, uStars, uCloud; uniform sampler2D uNoise; ${HAZE}
float fbm(vec2 p) { float a = .5, s = 0.; for (int i = 0; i < 5; i++) { vec2 q = p * 128., f = fract(q); f = f * f * (3. - 2. * f); s += a * textureLod(uNoise, (floor(q) + f + .5) / 128., 0.).r; p = p * 2.03 + .17; a *= .5; } return s; }
void main() {
  vec3 d = normalize(vD); float h = max(d.y, 0.), s = max(dot(d, uSun), 0.);
  vec3 c = mix(hazeCol(d), uZen, 1. - exp(-h * 3.4)); c += uDisc * (.10 * pow(s, 24.) + .5 * pow(s, 400.)) * step(-.02, uSun.y);
  ${env ? `c = mix(c, mix(uHor * .55 + uBounceE * .55, uHor * .30 + uBounceE * .5, smoothstep(.0, -.05, d.y)), smoothstep(.10, .0, d.y)); c = mix(c, uGroundE, smoothstep(-.02, -.35, d.y)); float l = dot(c, vec3(.2126, .7152, .0722)); c = mix(c, vec3(l) * vec3(1.06, 1., .95), uSoft);` : `
  if (d.y > .015) {
    vec2 p = d.xz / (d.y + .16) * .035 + uTime * .000012; float n = fbm(p) + .25 * (textureLod(uNoise, p * .31, 0.).g - .5), m = fbm(p + normalize(uSun.xz + 1e-4) * .0035);
    float k = smoothstep(uCloud, uCloud + .22, n), lit = clamp(.62 + (n - m) * 3.6 - k * .22, 0., 1.);
    vec3 cc = mix(uHor * .62 + uZen * .35, uHor * .55 + uDisc * .22 + uHorSun * .18, lit); c = mix(c, cc, k * smoothstep(.015, .16, d.y) * .9);
    if (uStars > .01) { vec3 g = floor(d * 190.); float r = fract(sin(dot(g, vec3(12.9898, 78.233, 37.719))) * 43758.5453); c += uStars * (1. - k) * smoothstep(.9965, 1., r) * smoothstep(.05, .3, d.y) * smoothstep(.5, .1, length(fract(d * 190.) - .5)) * .55; }
  }
  c += uDisc * 14. * smoothstep(.99986, .99994, s) * step(0., d.y); float mo = dot(d, uMoon); c += uStars * vec3(.9, .95, 1.1) * (smoothstep(.99990, .99994, mo) * 1.6 + .04 * pow(max(mo, 0.), 300.));`}
  gl_FragColor = vec4(c, 1.);
  ${env ? '' : `#include <tonemapping_fragment>
  #include <colorspace_fragment>
  gl_FragColor.rgb += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5) / 200.;`}
}`;

/** Two shadow pictures as circles around the camera. They do not turn with the view and move in whole steps, so shadows do not swim and stay valid while the camera is still. */
function fitShadow(light, cam, high, state) {
  const sh = light.shadow, W = new THREE.Matrix4(), dir = light.position.clone().normalize().negate(), up = Math.abs(dir.y) > .99 ? new THREE.Vector3(0, 0, 1) : new THREE.Vector3(0, 1, 0); W.lookAt(new THREE.Vector3(), dir, up);
  const q = v => Math.pow(2, Math.round(Math.log2(v) * 2) / 2), R = [q(clamp(64 + high * 1.25, 64, 900)), q(clamp((state.far || 420) + high * 2.2, 200, 2600))], T = W.clone().transpose(), key = []; let fresh = false;
  const pos = cam.getWorldPosition(new THREE.Vector3()); pos.y -= Math.min(high, R[0] * .6);
  for (let i = 0; i < 2; i++) { const c = pos.clone().applyMatrix4(T), st = R[i] / 8; key.push(Math.round(c.x / st), Math.round(c.y / st), Math.round(c.z / (st * 2)), R[i]); }
  const k = key.join() + dir.toArray().map(v => v.toFixed(4)).join(); if (k !== state.key) { state.key = k; state.R = R; state.W = W; state.cells = key; fresh = true; } return fresh;
}
function ownMatrices(sh, state) {
  sh.updateMatrices = function () {
    if (!state.W) return; const R = state.R, px = 3 / this.mapSize.x;
    for (let i = 0; i < 2; i++) {
      this._viewports[i].set(i + px, px, 1 - 2 * px, 1 - 2 * px); const st = R[i] / 8, c = this._cameras[i], K = state.cells, o = i * 4, tall = 900 + R[i];
      const p = new THREE.Vector3(K[o] * st, K[o + 1] * st, K[o + 2] * st * 2 + tall).applyMatrix4(state.W); c.position.copy(p); c.quaternion.setFromRotationMatrix(state.W); c.left = c.bottom = -R[i]; c.right = c.top = R[i]; c.near = 1; c.far = tall * 2 + 600; c.coordinateSystem = this.camera.coordinateSystem; c._reversedDepth = this.camera.reversedDepth; c.updateProjectionMatrix(); c.updateMatrixWorld();
      this._updateMatrix(c, this._matrices[i], this._frustums[i], this._viewports[i]);
    }
    const a = R[0] * .8 / state.wide, b = R[1] * .8 / state.wide; this._cascadeData[0].set(-1e10, a, a * .8, 0); this._cascadeData[1].set(a * .8, b, b * .75, 0);
  };
}

export class Daylight {
  constructor(renderer, scene, mats) {
    Object.assign(this, { renderer, scene, mats, lamps: null, clock: 0 }); renderer.toneMapping = THREE.CustomToneMapping; scene.fog = null; const L = mats.look;
    const V = () => ({ value: new THREE.Vector3() }), uniforms = this.u = { ...L, uZen: V(), uDisc: V(), uMoon: { value: new THREE.Vector3(.5, .62, -.6).normalize() }, uStars: { value: 0 }, uCloud: { value: .52 }, uGroundE: V(), uBounceE: V(), uSoft: { value: .5 } };
    const dome = (env) => { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthWrite: false, depthTest: !env, toneMapped: !env, uniforms, vertexShader: 'varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); gl_Position.z = gl_Position.w * .999999; }', fragmentShader: (env ? 'uniform vec3 uGroundE, uBounceE; uniform float uSoft;' : '') + SKY(env) })); m.frustumCulled = false; m.renderOrder = 1000; m.name = 'sky'; m.raycast = () => {}; return m; };
    this.sky = dome(false); scene.add(this.sky); this.envScene = new THREE.Scene(); this.envScene.add(dome(true)); this.pm = new THREE.PMREMGenerator(renderer);
    this.sun = new SunLight('#fff', 3); this.sun.castShadow = true; this.sun.shadow.mapSize.set(2048, 2048); this.sun.shadow.bias = -.0005; this.sun.shadow.normalBias = .05; this.sun.shadow.radius = 1.3; this.sun.target = new THREE.Object3D(); this.state = { wide: 1.35, far: 420 }; ownMatrices(this.sun.shadow, this.state); scene.add(this.sun);
    renderer.shadowMap.type = THREE.PCFShadowMap; renderer.shadowMap.autoUpdate = false; this.needsUpdate = true; this.range = 170; this.set(17);
  }
  /** quality: 0 low, 1 medium, 2 high */
  quality(q) { const n = [1024, 2048, 3072][q], s = this.sun.shadow; if (s.mapSize.x !== n) { s.mapSize.set(n, n); s.map?.dispose(); s.map = null; } this.state.far = [220, 380, 560][q]; this.sun.shadow.radius = [1, 1.3, 1.5][q]; this.needsUpdate = true; }
  get shadowRange() { return this.state.R?.[1] || this.state.far; }
  set(hour) {
    this.hour = hour; const H = (hour - NOON) * 15 * D, sl = Math.sin(LAT) * Math.sin(DECL) + Math.cos(LAT) * Math.cos(DECL) * Math.cos(H), el = Math.asin(sl), east = -Math.cos(DECL) * Math.sin(H), north = Math.cos(LAT) * Math.sin(DECL) - Math.sin(LAT) * Math.cos(DECL) * Math.cos(H); this.elevation = el / D;
    const K = look(el / D), L = this.mats.look, u = this.u; this.dir = new THREE.Vector3(east, sl, -north).normalize(); L.uSun.value.copy(this.dir); L.uHor.value.fromArray(K.hor); L.uHorSun.value.fromArray(K.horSun); u.uZen.value.fromArray(K.zen); L.uHazeBlue.value.set(mix(K.hor[0], K.zen[0], .55), mix(K.hor[1], K.zen[1], .42), mix(K.hor[2], K.zen[2], .3)); L.uHaze.value.set(mix(9.5e-5, 5.6e-5, clamp(el / D / 30, 0, 1)), 1300); L.uNight.value = K.night;
    const moon = el / D < -5; this.sun.color.copy(moon ? C('#9db6ea') : K.sun); this.sun.intensity = moon ? .16 * clamp((-5 - el / D) / 5, 0, 1) : K.I; this.sun.position.copy(moon ? u.uMoon.value : this.dir).multiplyScalar(1); if (!moon && this.dir.y < .035) { this.sun.position.y = .035; } this.sun.updateMatrixWorld();
    const sc = this.sun.color, up = Math.max(sl, 0) * K.I / Math.PI; u.uDisc.value.set(sc.r, sc.g, sc.b).multiplyScalar(moon ? 0 : K.I); u.uSoft.value = .5 * clamp((el / D + 4) / 12, 0, 1) + .12; u.uStars.value = clamp((-el / D - 3) / 6, 0, 1);
    L.uBounce.value.set(sc.r * 1.02, sc.g * .97, sc.b * .88).multiplyScalar(moon ? .03 : K.bounce * 1.15); u.uBounceE.value.copy(L.uBounce.value).multiplyScalar(.5); u.uGroundE.value.set(.27 * (sc.r * up + K.zen[0] + K.hor[0] * .35), .255 * (sc.g * up + K.zen[1] + K.hor[1] * .35), .225 * (sc.b * up + K.zen[2] + K.hor[2] * .35));
    this.renderer.toneMappingExposure = K.exp; const old = this.env; this.env = this.pm.fromScene(this.envScene, 0, .1, 10); old?.dispose(); this.scene.environment = this.env.texture; this.scene.environmentIntensity = 1 + 2.2 * K.night; this.needsUpdate = true;
  }
  /** Every frame before drawing. ground = height of the terrain below the camera. */
  follow(cam, range, ground = 0) {
    const high = Math.max(0, cam.position.y - ground), hf = Math.tan(cam.fov * D / 2); this.state.wide = Math.hypot(1, hf, hf * cam.aspect); this.mats.look.uTime.value = performance.now() / 1000 % 10000;
    if (fitShadow(this.sun, cam, Math.min(high, 700), this.state) || this.needsUpdate) { this.renderer.shadowMap.needsUpdate = true; this.needsUpdate = false; this.redraws = (this.redraws || 0) + 1; }
    this.sun.shadow.normalBias = .03 + (this.state.R?.[0] || 60) / 2600;
  }
  // ---- street lamps: their light is drawn once as soft spots on a map around the camera, materials look it up
  lampMap(x, z, L, size = 640) {
    const n = L.length / 3, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(L), 3));
    if (!this.lm) { this.lm = { rt: new THREE.WebGLRenderTarget(1024, 1024, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false }), scene: new THREE.Scene(), cam: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1) }; this.lm.mat = new THREE.ShaderMaterial({ uniforms: { o: { value: new THREE.Vector3() } }, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, transparent: true, toneMapped: false, vertexShader: 'uniform vec3 o; varying float y; void main() { y = position.y; gl_Position = vec4((position.xz - o.xy) * o.z * 2. - 1., 0., 1.); gl_PointSize = 40. * o.z * 1024.; }', fragmentShader: 'varying float y; void main() { float d = length(gl_PointCoord - .5) * 2.; float w = pow(max(0., 1. - d * d), 2.) * .55 + .6 * exp(-d * d * 14.) * step(d, 1.); gl_FragColor = vec4(w, w * y, 0., 1.); }' }); this.lm.pts = new THREE.Points(g, this.lm.mat); this.lm.pts.frustumCulled = false; this.lm.scene.add(this.lm.pts); }
    const p = this.lm; p.pts.geometry.dispose(); p.pts.geometry = g; p.mat.uniforms.o.value.set(x - size / 2, z - size / 2, 1 / size); const r = this.renderer, t = r.getRenderTarget(), c = r.getClearColor(new THREE.Color()), a = r.getClearAlpha(); r.setRenderTarget(p.rt); r.setClearColor(0, 0); r.clear(); if (n) r.render(p.scene, p.cam); r.setRenderTarget(t); r.setClearColor(c, a);
    this.mats.look.uLampMap.value = p.rt.texture; this.mats.look.uLampO.value.copy(p.mat.uniforms.o.value);
  }
  /** Looks for lamps below an object and lights them. Cheap enough for once a second; only needed in the dark. */
  findLamps(root, cam, given) {
    if (this.mats.night.value < .01) return; const X = cam.position.x, Z = cam.position.z, size = clamp(cam.position.y * 9, 640, 2560), far = size / 2 + 20; let L = [];
    if (given) for (let i = 0; i < given.length; i += 3) L.push(given[i], given[i + 2] - 6, -given[i + 1]);
    else { const M = new THREE.Matrix4(), v = new THREE.Vector3(); root.traverse(o => { if (!o.isMesh || o.material.name !== 'lamp') return; if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); const c = o.geometry.boundingSphere.center; if (o.isInstancedMesh) for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, M); v.copy(c).applyMatrix4(M); if (Math.abs(v.x - X) < far && Math.abs(v.z - Z) < far) L.push(v.x, v.y - 6, v.z); } else { v.copy(c).applyMatrix4(o.matrixWorld); if (Math.abs(v.x - X) < far && Math.abs(v.z - Z) < far) L.push(v.x, v.y - 6, v.z); } }); }
    this.lampMap(Math.round(X / 40) * 40, Math.round(Z / 40) * 40, L, size); this.lampCount = L.length / 3;
  }
}
