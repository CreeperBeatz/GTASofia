"""c25_22 — Centre / Oborishte NW, Sofia.

Between bul. Сливница (N, along the Perlovska river), бул. "Георги С. Раковски" (E),
ул. "Поп Богомил" (mid-cell, E-W) and бул. "Св. Св. Кирил и Методий" (S).

Place details this file adds:
  * worn gravel paths: the courtyard between the 1980s panel and the 1930s villa
    row, the river-bank promenade under the poplars, and the two working yards
  * the old villas' kitchen gardens: soil beds, low plank fence with a gate
  * two clotheslines with (occasionally) laundry, a picnic table under the trees
  * the south yard's corrugated sheds, pallet stacks, a transformer cabinet
  * benches, bins, bike racks; a container corner and two vans in the east yard
Nothing in a traffic lane, nothing inside a building; everything inside the cell.
"""
import math

from shapely.geometry import Point, box as sbox

from ks import D, ground, rng, surfaces

# ----------------------------------------------------------------- small helpers
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "industrial": 0.0,
       "bare": 0.0, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


class _Site:
    """surface lookup + height for one cell (small copy, cells must stand alone)"""

    def __init__(self, cell):
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and g.covers(pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and g.covers(pt): return k
        return None

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y) or "yard", 0.0)


def _rot(x, y, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return lambda u, v: (x + u * c - v * s, y + u * s + v * c)


def _shed(m, x, y, rot, w, d, h, wall_c, roof_c, door=True):
    """one storey yard shed: prism walls, flat sheet-metal roof slab, plain door"""
    P = _rot(x, y, rot)
    z = float(ground(x, y)) + 0.06
    ring = [P(-w / 2, -d / 2), P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2)]
    m.prism("clinker", ring, z, z + h, color=wall_c)
    ov = 0.22
    roof = [P(-w / 2 - ov, -d / 2 - ov), P(w / 2 + ov, -d / 2 - ov),
            P(w / 2 + ov, d / 2 + ov), P(-w / 2 - ov, d / 2 + ov)]
    m.prism("roof_metal", roof, z + h, z + h + 0.16, color=roof_c)
    if door:
        a, b = P(-0.55, -d / 2 - 0.03), P(0.55, -d / 2 - 0.03)
        c, e = P(0.55, -d / 2 - 0.03), P(-0.55, -d / 2 - 0.03)
        m.quad("door", (*a, z + 0.02), (*b, z + 0.02), (*b, z + 2.02), (*e, z + 2.02), color="#4a4f52")


def _fence_run(m, x0, x1, y, z, h=0.95, gate=None, r=None):
    """low plank fence: posts + two rails, optional gate gap (x0g, x1g)"""
    n = max(2, round((x1 - x0) / 1.6))
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    segs = []
    for a, b in zip(xs, xs[1:]):
        if gate and a > gate[0] - 0.4 and b < gate[1] + 0.4: continue
        segs.append((a, b))
    for xx in xs:
        if gate and gate[0] - 0.2 < xx < gate[1] + 0.2: continue
        m.box("wood", (xx, y, z + h / 2), (0.09, 0.09, h), color="#6e5136")
    for a, b in segs:
        for zz in (0.42, 0.8):
            m.box("wood", ((a + b) / 2, y, z + zz), (b - a, 0.05, 0.14), color="#7d5f42")


def _clothesline(m, x0, y, x1, z, r, cloths=True):
    for xx in (x0, x1):
        m.box("wood", (xx, y, z + 0.95), (0.1, 0.1, 1.9), color="#5d4a33")
    m.box("metal_dark", ((x0 + x1) / 2, y, z + 1.82), (x1 - x0, 0.025, 0.025), color="#33363a")
    if cloths:                                        # a faded sheet and a towel, not always both
        m.box("fabric", (x0 + (x1 - x0) * 0.3, y, z + 1.25), (0.9, 0.03, 1.05), color="#8b97a0")
        if r.random() < 0.6:
            m.box("fabric", (x0 + (x1 - x0) * 0.72, y, z + 1.42), (0.6, 0.03, 0.7), color="#c9c2b2")


# ----------------------------------------------------------------- the cell itself
def build(cell, m, lod):
    r = rng(cell, "cell")
    S = _Site(cell)

    # --- worn paths (all under 0.2 m so they just follow the terrain)
    if lod < 2:
        # river-bank promenade under the trees, panel frontage to the villa gardens
        m.drape("gravel", sbox(3202, 2975.5, 3292, 2982.5), dz=0.11, step=4)
        # the courtyard: main E-W strip between the panel and the villa row
        m.drape("gravel", sbox(3208, 2944.3, 3264, 2948.5), dz=0.11, step=4)
        # N-S branch from Поп Богомил up to the courtyard, past the tree group
        m.drape("gravel", sbox(3250.5, 2913, 3259.5, 2944.3), dz=0.11, step=4)
    if lod == 0:
        # small paved plaza at the panel's entrance, with the bins and the racks
        m.drape("paving_slab", sbox(3238, 2946.8, 3257, 2949.4), dz=0.14, step=2)
        # kitchen garden soil behind the villa at 3266.9,2924.2 (w166216853)
        m.drape("soil", sbox(3267.5, 2939.4, 3279.3, 2943.0), dz=0.13, step=2)
        # worn yard around the south sheds
        m.drape("gravel", sbox(3240, 2835, 3262.5, 2852), dz=0.1, step=4)
        # trodden strip by the transformer in the west corner
        m.drape("gravel", sbox(3200.8, 2896.5, 3205.6, 2910), dz=0.1, step=4)
        # vehicle tracks in the east working yard
        m.drape("gravel", sbox(3370, 2914.5, 3398, 2921.5), dz=0.09, step=4)

    if lod: return m

    # --- villa kitchen-garden fence (north edge of the bed, gate in the middle)
    z = S.z(3273, 2943.4)
    _fence_run(m, 3267, 3279.5, 2943.4, z, gate=(3272.8, 3274.6), r=r)

    # --- clotheslines in the gap between w166217026 and w166216853
    _clothesline(m, 3250.8, 2936.0, 3259.2, S.z(3255, 2936), r)
    if r.random() < 0.5:
        _clothesline(m, 3219.5, 2927.6, 3224.2, S.z(3222, 2927.6), r, cloths=False)

    # --- the two sheds of the south working yard
    _shed(m, 3255, 2844, 18, 5.5, 3.4, 2.55, "#9a9c98", "#8d9294")
    _shed(m, 3245.5, 2838.5, 18, 4.2, 3.0, 2.3, "#a89a8c", "#7f8688")

    # --- pallet stack + a few boards by the big shed
    for i, (px, py, a) in enumerate(((3257.8, 2848.2, 18), (3258.9, 2847.4, -12), (3258.3, 2848.0, 30))):
        m.box("wood", (px, py, S.z(px, py) + 0.08 + i * 0.16), (1.2, 1.0, 0.15), rot=a,
              color="#8a7250" if i != 1 else "#7a6547")

    # --- transformer cabinet on its concrete pad, west corner of the south yard
    tx, ty = 3203.2, 2901.5
    tz = S.z(tx, ty)
    m.box("concrete", (tx, ty, tz + 0.09), (2.6, 1.8, 0.18), color="#9d9d97")
    m.box("metal_dark", (tx, ty, tz + 0.18 + 0.85), (1.7, 1.0, 1.7), color="#788073")
    m.box("metal", (tx, ty - 0.52, tz + 1.35), (1.5, 0.04, 0.7), color="#6b7367")




def place(cell):
    """furniture and parked vehicles for the yards and the promenade"""
    S = _Site(cell)
    r = rng(cell, "props")

    def put(name, x, y, rot=0.0, scale=1.0, dz=None):
        yield name, x, y, (float(ground(x, y)) + dz) if dz is not None else S.z(x, y), rot, scale

    # --- courtyard: benches on the worn path, bins and racks at the panel entrance
    yield from put("furniture/bench_iron", 3231.0, 2945.7, 270)
    yield from put("furniture/bench_iron", 3245.5, 2945.7, 270)
    yield from put("furniture/bench", 3218.5, 2946.6, 270, 0.95)
    yield from put("furniture/bin_steel", 3243.0, 2948.3, 0)
    yield from put("furniture/bike_rack", 3249.0, 2948.6, 90)
    yield from put("furniture/picnic_table", 3255.6, 2941.2, 15)
    # --- river-bank promenade: benches face the water
    yield from put("furniture/bench_iron", 3212.0, 2979.4, 90)
    yield from put("furniture/bench_iron", 3231.0, 2979.9, 90)
    yield from put("furniture/bench", 3226.5, 2979.6, 90, 0.95)
    yield from put("furniture/bin_steel", 3222.5, 2978.0, 0)
    yield from put("furniture/bike_rack", 3239.0, 2978.2, 90)
    yield from put("furniture/hydrant", 3205.5, 2977.3, 0)
    # --- south working yard
    yield from put("furniture/bin_steel", 3249.3, 2842.6, 0)
    yield from put("furniture/trashbag", 3258.6, 2845.9, 0, r.uniform(0.85, 1.1))
    yield from put("furniture/trashbag", 3259.4, 2846.5, 0, r.uniform(0.8, 1.05))
    yield from put("furniture/block", 3256.0, 2850.4, 20)
    # --- east working yard: container corner and the vans that use it
    yield from put("furniture/container_green", 3385.0, 2917.5, 4, 1.0)
    yield from put("furniture/block", 3388.0, 2913.4, 90)
    yield from put("vehicles/ducato", 3382.5, 2922.0, 187, 1.0, dz=0.06)
    yield from put("vehicles/minivan", 3390.5, 2914.8, 95, 1.0, dz=0.06)