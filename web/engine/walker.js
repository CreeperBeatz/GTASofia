// The walker's body: a rigged person (Quaternius Universal Base Characters, CC0) with clothes painted on by the shader,
// moved by the Universal Animation Library clips (Quaternius, CC0). Loaded only when someone walks. three.js: (x, z, -y).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const ASSETS = new URL('../assets/walker/', import.meta.url).href;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, ease = (v, t, k, dt) => v + (t - v) * (1 - Math.exp(-k * dt));
let loader = null; const files = new Map();
const get = u => { if (!files.has(u)) files.set(u, (loader ||= new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)).loadAsync(ASSETS + u)); return files.get(u); };
const tex = new Map(), picture = u => { if (!tex.has(u)) tex.set(u, new THREE.TextureLoader().loadAsync(ASSETS + u).then(t => { t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; return t; })); return tex.get(u); };

// clothes: 0 skin, 1 forearm, 2 shirt, 3 trousers, 4 shoes (neighbours on the body are neighbours in this list, so blending between two never shows a third)
const PART = n => /^(foot|ball)/.test(n) ? 4 : /^(thigh|calf|pelvis|root)/.test(n) ? 3 : /^(spine|clavicle|upperarm)/.test(n) ? 2 : /^lowerarm/.test(n) ? 1 : 0;
/** The looks: body, hair, skin and clothes. */
export const LOOKS = [
  { body: 'male', hair: ['hair-simpleparted'], tint: '#4a3426', dark: 0, shirt: '#30343c', pants: '#2d4a6b', shoes: '#e4e2dc', sleeves: 1 },
  { body: 'male', hair: ['hair-buzzed', 'hair-beard'], tint: '#1c1612', dark: 1, shirt: '#a3262c', pants: '#1d1e22', shoes: '#26262a', sleeves: 0 },
  { body: 'female', hair: ['hair-long'], tint: '#b08a5a', dark: 0, shirt: '#ece6d6', pants: '#35517c', shoes: '#c4513b', sleeves: 0 },
  { body: 'female', hair: ['hair-buns'], tint: '#221813', dark: 1, shirt: '#3d5b3b', pants: '#8a795b', shoes: '#efede6', sleeves: 1 },
];
const UPPER = /^(spine_0[123]|neck_01|Head|clavicle|upperarm|lowerarm|hand|index|middle|pinky|ring|thumb)/;
const LOCO = { idle: 'Idle_Loop', walk: 'Walk_Loop', jog: 'Jog_Fwd_Loop', sprint: 'Sprint_Loop', cidle: 'Crouch_Idle_Loop', cwalk: 'Crouch_Fwd_Loop', air: 'Jump_Loop', start: 'Jump_Start', land: 'Jump_Land' };
const ARMED = { hold: 'Pistol_Idle_Loop', aim: 'Pistol_Aim_Neutral', up: 'Pistol_Aim_Up', down: 'Pistol_Aim_Down', shoot: 'Pistol_Shoot', reload: 'Pistol_Reload' };
// speed (m/s) at which each moving clip looks right
const NATURAL = { walk: 1.45, jog: 3.5, sprint: 5.6, cwalk: 1.1 };

function clothe(m, look) {
  const col = [0, 1, 2, 3, 4].map(() => new THREE.Color()), use = [0, look.sleeves, 1, 1, 1];
  col[1].set(look.shirt); col[2].set(look.shirt); col[3].set(look.pants); col[4].set(look.shoes);
  m.onBeforeCompile = s => {
    s.uniforms.uCol = { value: col }; s.uniforms.uUse = { value: use };
    s.vertexShader = 'attribute float cloth;\nvarying float vCloth;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n  vCloth = cloth;');
    s.fragmentShader = 'uniform vec3 uCol[5];\nuniform float uUse[5];\nvarying float vCloth;\n' + s.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
  { float c = clamp(floor(vCloth + .5), 0., 4.); vec3 cc = uCol[0]; float cu = uUse[0];
    if (c > .5 && c < 1.5) { cc = uCol[1]; cu = uUse[1]; } else if (c > 1.5 && c < 2.5) { cc = uCol[2]; cu = uUse[2]; } else if (c > 2.5 && c < 3.5) { cc = uCol[3]; cu = uUse[3]; } else if (c > 3.5) { cc = uCol[4]; cu = uUse[4]; }
    float l = dot(diffuseColor.rgb, vec3(.3, .59, .11)); diffuseColor.rgb = mix(diffuseColor.rgb, cc * (.8 + .45 * l), cu); }`);
  };
  m.customProgramCacheKey = () => 'walker-cloth'; m.roughness = .85; m.metalness = 0; m.needsUpdate = true;
}

export class Walker {
  constructor({ scene }) { this.scene = scene; this.root = new THREE.Group(); this.root.name = 'walker'; this.root.visible = false; scene.add(this.root); this.ready = false; this.w = {}; this.phase = 0; this.t = {}; this.heading = 0; this.look = -1; }
  /** Loads the clips once and the look (number in LOOKS); resolves when the person can be shown. */
  async load(n = 0) {
    n = ((n % LOOKS.length) + LOOKS.length) % LOOKS.length; if (n === this.look && this.ready) return this; this.look = n; const L = LOOKS[n], job = this.job = {};
    const [A, B, ...H] = await Promise.all([get('anims.glb'), get(L.body + '.glb'), ...L.hair.map(h => get(h + '.glb'))]), skin = L.dark ? await picture(L.body + '_dark.jpg') : null;
    if (job !== this.job) return this;
    // ---- body: a fresh copy of the file's nodes, so another look can be built later from the same file
    const model = B.scene.clone(true), bones = {}; let body = null;
    model.traverse(o => { if (o.isBone) bones[o.name] = o; });
    model.traverse(o => { if (!o.isSkinnedMesh) return; o.skeleton = new THREE.Skeleton(o.skeleton.bones.map(b => bones[b.name]), o.skeleton.boneInverses); o.bind(o.skeleton, o.bindMatrix); if (/Superhero/i.test(o.material.name)) body = o; });
    for (const G of H) { const h = G.scene.clone(true); h.traverse(o => { if (o.isSkinnedMesh) { const s = new THREE.Skeleton(o.skeleton.bones.map(b => bones[b.name] || b), o.skeleton.boneInverses), m = o.clone(); m.bind(s, o.bindMatrix); m.material = o.material.clone(); (body?.parent || model).add(m); } }); }
    model.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; if (o !== body) { o.material = o.material.clone(); o.material.metalness = 0; if (/Hair/i.test(o.material.name)) o.material.color.set(L.tint); } } });      // the hair pictures are grey: coloured here
    if (body) {
      const g = body.geometry; if (!g.attributes.cloth) { const si = g.attributes.skinIndex, sw = g.attributes.skinWeight, a = new Float32Array(si.count), names = body.skeleton.bones.map(b => b.name); for (let i = 0; i < si.count; i++) { let b = 0, w = -1; for (let k = 0; k < 4; k++) { const v = sw.getComponent(i, k); if (v > w) { w = v; b = si.getComponent(i, k); } } a[i] = PART(names[b] || ''); } g.setAttribute('cloth', new THREE.BufferAttribute(a, 1)); }
      body.material = body.material.clone(); if (skin) body.material.map = skin; clothe(body.material, L);
    }
    // which way the toes point: the model is turned so that heading 0 looks north like the camera
    model.updateMatrixWorld(true); const f = new THREE.Vector3(), q = new THREE.Vector3(); bones.ball_l?.getWorldPosition(f); bones.foot_l?.getWorldPosition(q); f.sub(q); this.face = Math.atan2(f.x, f.z) || 0;
    const box = new THREE.Box3().setFromObject(model); this.tall = box.max.y - box.min.y || 1.8; this.feet = box.min.y;
    // ---- clips: lower body and upper body apart, so the arms can hold a gun while the legs walk
    const clips = new Map(A.animations.map(c => [c.name, c])), mixer = new THREE.AnimationMixer(model), acts = {};
    const part = (c, up) => new THREE.AnimationClip(c.name + (up ? '|U' : '|L'), c.duration, c.tracks.filter(t => { const b = t.name.split('.')[0]; return b !== 'root' && UPPER.test(b) === up; }));
    const add = (k, name, sides) => { const c = clips.get(name); if (!c) return; for (const up of sides) { const a = mixer.clipAction(part(c, up)); a.play(); a.setEffectiveWeight(0); a.dur = c.duration; acts[k + (up ? 'U' : 'L')] = a; } };
    for (const [k, n] of Object.entries(LOCO)) add(k, n, [false, true]); for (const [k, n] of Object.entries(ARMED)) add(k, n, [true]);
    // where a gun sits in the right hand: taken from the aiming pose, so that there the gun points straight ahead
    for (const a of Object.values(acts)) a.setEffectiveWeight(0); acts.aimU?.setEffectiveWeight(1); acts.idleL?.setEffectiveWeight(1); mixer.update(0); model.updateMatrixWorld(true);
    const hand = bones.hand_r, mid = bones.middle_01_r, idx = bones.index_01_r; this.mount = null;
    if (hand && mid) { const h = hand.getWorldPosition(new THREE.Vector3()), m = mid.getWorldPosition(new THREE.Vector3()), i = idx ? idx.getWorldPosition(new THREE.Vector3()) : m, grip = h.clone().lerp(m, .55).lerp(i, .15), want = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), this.face + Math.PI), hq = hand.getWorldQuaternion(new THREE.Quaternion()), s = hand.getWorldScale(new THREE.Vector3()).x || 1;
      this.mount = { bone: hand, pos: hand.worldToLocal(grip.clone()), quat: hq.invert().multiply(want), scale: 1 / s }; }
    // swap in the new person
    if (this.model) { this.root.remove(this.model); this.mixer?.stopAllAction(); }
    this.model = model; this.bones = bones; this.mixer = mixer; this.acts = acts; this.body = body; this.root.add(model); this.w = {}; this.ready = true; this.onLook?.(this);
    return this;
  }
  /** One frame. s: { x, y, z (feet, three.js), heading, speed, air (m above ground), crouch, arm 0..1, aim 0..1, pitch, shot (s since the last shot), reload (0..1 or -1), jumped, landed } */
  update(dt, s) {
    if (!this.ready) return; const w = this.w, T = {}, k = 9;
    // ---- legs: idle, walk, jog, sprint by speed; crouch; in the air
    const v = s.speed; let moving = 0;
    if (s.air > .05 || s.vy > .5) T.air = 1;
    else if (s.crouch) { const m = clamp(v / .7, 0, 1); T.cidle = 1 - m; T.cwalk = m; moving = m; }
    else if (v < 1.45) { const m = clamp(v / 1.45, 0, 1); T.idle = 1 - m; T.walk = m; moving = m; }
    else if (v < 3.5) { const m = (v - 1.45) / 2.05; T.walk = 1 - m; T.jog = m; moving = 1; }
    else { const m = clamp((v - 3.5) / 2.1, 0, 1); T.jog = 1 - m; T.sprint = m; moving = 1; }
    let sum = 0; for (const n of Object.keys(LOCO)) { if (n === 'start' || n === 'land') continue; w[n] = ease(w[n] || 0, T[n] || 0, s.air > .05 || T.air ? 14 : k, dt); sum += w[n]; } for (const n of Object.keys(LOCO)) if (n !== 'start' && n !== 'land') w[n] /= sum || 1;
    // one step cycle shared by all the moving clips, so feet never slide out of step when the clips blend
    let f = 0, fw = 0; for (const n of ['walk', 'jog', 'sprint', 'cwalk']) { const a = this.acts[n + 'L']; if (!a || !w[n]) continue; f += w[n] * clamp(Math.max(v, .3) / NATURAL[n], .55, 1.7) / a.dur; fw += w[n]; } this.phase = (this.phase + (fw ? f / fw : 1 / 1.1) * dt) % 1;
    for (const n of ['idle', 'cidle', 'air']) this.t[n] = ((this.t[n] || 0) + dt) % (this.acts[n + 'L']?.dur || 1);
    // jump start and landing play once over everything
    if (s.jumped) this.t.start = 0; if (s.landed) this.t.land = 0;
    const once = n => { const a = this.acts[n + 'L']; if (!a || this.t[n] == null) return 0; this.t[n] += dt; const d = Math.min(a.dur, n === 'land' ? .45 : .3); if (this.t[n] > d) { this.t[n] = null; return 0; } return 1 - this.t[n] / d; };
    const ws = once('start'), wl = once('land') * (moving ? .5 : 1), wo = Math.max(ws, wl), rest = 1 - wo;
    // ---- arms: like the legs, or holding / aiming a gun, firing, reloading
    const arm = w.arm = ease(w.arm || 0, s.arm, 8, dt), aim = w.aim = ease(w.aim || 0, s.aim, 12, dt), rl = w.rl = ease(w.rl || 0, s.reload >= 0 ? 1 : 0, 10, dt);
    const up = clamp(s.pitch / .75, 0, 1), down = clamp(-s.pitch / .75, 0, 1), shot = s.shot < .22 ? (1 - s.shot / .22) * .8 : 0;
    const set = (key, wt, t) => { const a = this.acts[key]; if (!a) return; a.setEffectiveWeight(wt); if (t != null) a.time = t; };
    for (const n of Object.keys(LOCO)) {
      if (n === 'start' || n === 'land') continue; const a = this.acts[n + 'L']; if (!a) continue; const t = ['idle', 'cidle', 'air'].includes(n) ? this.t[n] : this.phase * a.dur;
      set(n + 'L', w[n] * rest, t); set(n + 'U', w[n] * rest * (1 - arm), t);
    }
    set('startL', ws * (ws >= wl ? 1 : 0) || 0, this.t.start ?? 0); set('startU', ws >= wl ? ws * (1 - arm) : 0, this.t.start ?? 0); set('landL', wl > ws ? wl : 0, this.t.land ?? 0); set('landU', wl > ws ? wl * (1 - arm) : 0, this.t.land ?? 0);
    const armed = arm * (1 - rl), A = armed * aim * (1 - shot), hold = armed * (1 - aim);
    this.t.hold = ((this.t.hold || 0) + dt) % (this.acts.holdU?.dur || 1);
    set('holdU', hold, this.t.hold); set('aimU', A * (1 - up - down), 0); set('upU', A * up, 0); set('downU', A * down, 0);
    set('shootU', armed * aim * shot, Math.min(s.shot, (this.acts.shootU?.dur || .5) * .5)); set('reloadU', arm * rl, clamp(s.reload, 0, 1) * (this.acts.reloadU?.dur || 1));
    if (!this.acts.aimU) set('holdU', armed, this.t.hold);
    // ---- place and turn: smooth turns
    const d = Math.atan2(Math.sin(s.heading - this.heading), Math.cos(s.heading - this.heading)), turn = clamp(d, -dt * (s.aim > .5 ? 14 : 9), dt * (s.aim > .5 ? 14 : 9)); this.heading += Math.abs(d) < .002 ? d : turn;
    this.root.position.set(s.x, s.y - this.feet, s.z); this.root.rotation.set(0, this.heading + Math.PI - this.face, 0);
    this.mixer.update(0);
    // ---- aiming: turn the chest so that the gun really points at what the crosshair shows
    const k2 = armed * aim; if (k2 > .02 && s.aimAt && this.mount && this.bones.spine_03) {
      const V = this._v ||= [new THREE.Vector3(), new THREE.Vector3(), new THREE.Quaternion(), new THREE.Quaternion(), new THREE.Quaternion()], [f, to, gq, q, pq] = V, chest = this.bones.spine_03;
      this.root.updateMatrixWorld(true); this.mount.bone.getWorldQuaternion(gq).multiply(this.mount.quat); f.set(0, 0, -1).applyQuaternion(gq);
      this.mount.bone.getWorldPosition(to); to.addScaledVector(f, .2); to.subVectors(s.aimAt, to).normalize();
      if (f.dot(to) > .3) { q.setFromUnitVectors(f, to); q.slerp(pq.identity(), 1 - k2); chest.parent.getWorldQuaternion(pq); const w = chest.getWorldQuaternion(gq); chest.quaternion.copy(pq.invert().multiply(q.multiply(w))); }
    }
  }
  show(v) { this.root.visible = !!v && this.ready; }
  /** World position of a bone (for the camera and the hands). */
  at(name, out = new THREE.Vector3()) { const b = this.bones?.[name]; return b ? b.getWorldPosition(out) : out.copy(this.root.position); }
}
