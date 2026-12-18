// Plain, coarse landscape around the model: the basin of the city, Vitosha, Lyulin and the Balkan foothills from real elevation data.
import * as THREE from 'three';
// covered(x, y): true where real tiles lie; the landscape dips below them. only(x, y): build just these parts
export function surround(city, mats, covered, only) {
  const G = new THREE.Group(); G.name = 'surround'; if (!city.far) return G; const C = new THREE.Color(), c2 = new THREE.Color(), inner = city.far[1].T, ib = [inner.x0, inner.y0, inner.x0 + (inner.cols - 1) * inner.step, inner.y0 + (inner.rows - 1) * inner.step];
  const mat = new THREE.MeshLambertMaterial({ vertexColors: true }); mat.name = 'surround'; mat.polygonOffset = true; mat.polygonOffsetFactor = mat.polygonOffsetUnits = 2; mats.patchPlain(mat);
  city.far.forEach(({ T, Z }, n) => {
    const pos = new Float32Array(T.cols * T.rows * 3), col = new Float32Array(pos.length), idx = [], h = (i, j) => Z[Math.min(Math.max(j, 0), T.rows - 1) * T.cols + Math.min(Math.max(i, 0), T.cols - 1)];
    for (let j = 0, k = 0; j < T.rows; j++) for (let i = 0; i < T.cols; i++, k++) {
      const x = T.x0 + i * T.step, y = T.y0 + j * T.step, z = Z[k], abs = z + 580, sl = Math.hypot(h(i + 1, j) - h(i - 1, j), h(i, j + 1) - h(i, j - 1)) / (2 * T.step), r = Math.abs(Math.sin(i * 12.9898 + j * 78.233) * 43758.5453) % 1;
      C.set('#7f8a68').lerp(c2.set('#979674'), r * .7); C.lerp(c2.set('#3f5a37'), THREE.MathUtils.smoothstep(sl + (abs - 780) / 1800, .10, .24)); C.lerp(c2.set('#7f8560'), THREE.MathUtils.smoothstep(abs, 1720, 1980)); C.lerp(c2.set('#8c8a80'), THREE.MathUtils.smoothstep(sl, .55, .8) * .5); C.offsetHSL(0, 0, (r - .5) * .025);
      const hid = n === 0 && x > ib[0] + 1 && x < ib[2] - 1 && y > ib[1] + 1 && y < ib[3] - 1, c0 = covered?.(x, y), c1 = c0 && [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]].every(([a, b]) => covered(x + a * T.step, y + b * T.step)); pos.set([x, hid ? z - 130 : c1 ? z - 60 : c0 ? z - 8 : z - 1.5, -y], k * 3); col.set([C.r, C.g, C.b], k * 3);
    }
    for (let j = 0; j < T.rows - 1; j++) for (let i = 0; i < T.cols - 1; i++) { const x = T.x0 + i * T.step, y = T.y0 + j * T.step; if (n === 0 && x > ib[0] && x + T.step < ib[2] && y > ib[1] && y + T.step < ib[3]) continue; if (only && !only(x, y) && !only(x + T.step, y) && !only(x, y + T.step) && !only(x + T.step, y + T.step)) continue; /* the finer grid lies here; the outer one dips below its edge */ const a = j * T.cols + i, b = a + 1, c = a + T.cols, d = c + 1; idx.push(a, b, d, a, d, c); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); const m = new THREE.Mesh(g, mat); m.receiveShadow = false; m.matrixAutoUpdate = false; m.raycast = () => {}; G.add(m);
  });
  return G;
}
