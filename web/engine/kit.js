// Shader additions for the materials of the kit (materials.json: "kit": {"type": ...}). Called last by materials.js.
// leaf: the same light on both sides of a leaf card (its normals describe the crown, not the card), light shining through, no thinning out with distance, cards seen edge-on vanish, wind.
export const LEAF_ALPHA = `
#ifdef USE_MAP
{ vec2 dx = dFdx(vMapUv * 1024.), dy = dFdy(vMapUv * 1024.); diffuseColor.a *= 1. + max(0., .5 * log2(max(dot(dx, dx), dot(dy, dy)))) * .22; vec3 g = normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition))); diffuseColor.a *= smoothstep(.06, .32, abs(dot(g, normalize(vViewPosition)))); }
#endif`;
export const LEAF_NORMAL = `
normal = normalize(normalize(vNormal) + (viewMatrix * vec4(uSun, 0.)).xyz * .45);`;
// car: texture alpha 1 = paint (takes a colour of the palette by position, or the vertex colour if that is not white), .25 = glass, 0 = the rest.
const lin = h => { const c = [1, 3, 5].map(i => Math.pow(parseInt(h.slice(i, i + 2), 16) / 255, 2.2).toFixed(4)); return `vec3(${c})`; };
function car(s, d) {
  const P = d.palette || [['#ffffff', 1]], sum = P.reduce((a, p) => a + p[1], 0); let a = 0; const pick = P.map((p, i) => { a += p[1] / sum; return `${i ? 'else ' : ''}${i < P.length - 1 ? `if (h < ${a.toFixed(4)}) ` : ''}c = ${lin(p[0])};`; }).join(' ');
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPaint;').replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec3 c = vec3(1.);
#if defined(USE_COLOR) || defined(USE_COLOR_ALPHA)
c = color.rgb; vColor.rgb = vec3(1.);
#endif
if (min(c.r, min(c.g, c.b)) > .99) { vec3 o = modelMatrix[3].xyz;
#ifdef USE_INSTANCING
o = instanceMatrix[3].xyz;
#endif
float h = fract(sin(dot(floor(o.xz * 4.), vec2(12.9898, 78.233))) * 43758.5453), g = fract(h * 91.7); ${pick} c *= .9 + .2 * g; } else c = pow(c, vec3(2.2)); vPaint = c; }`);
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPaint; float kP, kG;').replace('#include <map_fragment>', '#include <map_fragment>\nkP = smoothstep(.3, .8, diffuseColor.a); kG = clamp(1.6 - abs(diffuseColor.a - .25) * 11., 0., 1.); diffuseColor.rgb = max(diffuseColor.rgb * vPaint, diffuseColor.rgb - diffuseColor.a * (1. - vPaint)); diffuseColor.a = 1.;')
    .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(mix(.62, .26, kP), .06, kG);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = .3 * kP + .55 * kG;')
    .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n#if defined( RE_IndirectSpecular ) && defined( USE_ENVMAP )\nradiance *= 1. + 1.6 * kG + .6 * kP;\n#endif');
}
export function kitPatch(s, m, d) {
  if (d.kit.type === 'car') return car(s, d);
  if (d.kit.type === 'leaf') {
    s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>' + LEAF_ALPHA).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>' + LEAF_NORMAL);
    const k = d.sway ?? .5; if (k) s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n{ vec3 o = position;\n#ifdef USE_INSTANCING\no += instanceMatrix[3].xyz;\n#endif\nfloat w = uTime * 1.3 + o.x * .31 + o.z * .27; transformed.xz += vec2(sin(w) + .4 * sin(w * 2.7 + o.y), cos(w * .8) + .4 * sin(w * 3.1 + o.y)) * ${(k * .009).toFixed(4)} * uSway * min(position.y, 9.); }`);
  }
}
