"""c27_23 — the dispensary cluster, Сточна гара freight station and the warehouses along the
Vladaйска река canal. Ground: a paved courtyard between the two dispensary rows and a loading
apron at the freight station. Props: the restaurant terrace on бул. Конст. Стоилов, two benches
under the willow by the canal bridge, a bench and bin in the clinic yard. The south-side park
plaza (3660-3680, 3005-3025) is already furnished from mapped points — nothing is added there."""
import math
import shapely
from shapely.geometry import Point, box
from ks import D, ground, rng, surfaces, roads

# height of each surface above the terrain (same conventions as props/furniture)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def build(cell, m, lod):
    if lod: return                                       # far: the terrain patches say enough
    sf = surfaces(cell)

    def uni(*ks):
        gs = [sf[k] for k in ks if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()

    soft = uni("yard", "grass")
    hard = uni("building", "carriageway", "pavement", "path_paved", "tram_bed", "water")

    # paved courtyard in the gap between the two dispensary rows (w166920225 / w309092003)
    g = box(3636, 3141.6, 3662, 3147.6).intersection(soft).difference(hard)
    if not g.is_empty and g.area > 4: m.drape("paving", g, .12, 4)

    # loading apron in front of the Сточна гара station (w166927021), west and south of it
    g = box(3762, 3088, 3782, 3112).intersection(uni("industrial", "yard")).difference(hard)
    if not g.is_empty and g.area > 4: m.drape("paving", g, .10, 4)


def place(cell):
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and g.covers(pt): return k
        return None

    out = []

    def put(name, x, y, rot, sc=1.0, want=("pavement", "path_paved", "grass", "yard")):
        c = cls(x, y)
        if c in _BLOCK or c not in want or roads.in_lane(x, y, .3): return
        r = rng(x, y, "cellprop")
        out.append(("furniture/" + name, x, y,
                    round(float(ground(x, y)) + _DZ.get(c, 0.0), 2),
                    round(rot + r.uniform(-4, 4), 1), round(sc * (0.95 + .1 * r.random()), 3)))

    # --- restaurant terrace on the pavement strip east of w538852153 (бул. К. Стоилов)
    put("picnic_table", 3618.0, 3100.0, 12, .95)
    put("picnic_table", 3621.0, 3102.0, 340, .95)
    put("bin_steel", 3622.0, 3101.0, 0, .95)

    # --- two benches by the canal bridge, facing the water (mapped benches are far south)
    put("bench_iron", 3698.0, 3101.0, 150, 1.0)
    put("bench_iron", 3700.0, 3103.0, 165, 1.0)

    # --- clinic yard: one bench facing the hospital, one bin by the courtyard path
    put("bench_iron", 3655.0, 3163.0, 85, 1.0)
    put("bin_steel", 3663.0, 3141.0, 0, .95)
    return out