"""c26_24 — the Тимок / Родопи / Козлодуй / Дунав quarter: 1930s brick on Козлодуй, 2000s slabs,
and two green courtyards. Ground: worn slab paths crossing the Родопи–Козлодуй yard and the yard
north of Козлодуй, plus the Милениум café terrace slabs on the pavement at Тимок 30. Props: café
tables and benches on the hotel terrace, benches and a bin under the courtyard trees, two benches
on the Козлодуй shop row. The tram line and its level crossing stay clear."""
import math
import shapely
from shapely.geometry import Point, LineString, box
from ks import D, ground, rng, surfaces, roads

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

TERRACE = box(3449.5, 3222.2, 3466.0, 3226.8)            # café terrace, north of Тимок 30


def build(cell, m, lod):
    if lod: return                                       # far: the terrain patches say enough
    sf = surfaces(cell)

    def uni(*ks):
        gs = [sf[k] for k in ks if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()

    soft = uni("yard", "grass", "wood")
    hard = uni("building", "carriageway", "pavement", "path_paved", "tram_bed", "water", "industrial")

    # worn slabs where the courtyards are crossed on foot
    for pts, wide in [
        (((3418, 3346), (3444, 3349), (3466, 3350), (3487, 3349), (3503, 3346)), 1.1),  # Родопи–Козлодуй yard
        (((3452, 3390), (3476, 3387), (3500, 3386), (3514, 3388)), 1.0),                # north of Козлодуй
    ]:
        g = LineString(pts).buffer(wide, cap_style=2).intersection(soft).difference(hard)
        for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
            if p.is_empty or p.area < 6: continue
            m.drape("paving", p, .08, 4)

    # café terrace slabs on the pavement in front of the hotel (w375459592, cafe Милениум)
    g = TERRACE.intersection(sf.get("pavement") or shapely.Polygon())
    if not g.is_empty and g.area > 4: m.drape("paving_slab", g, .155, 4)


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
        z = float(ground(x, y)) + _DZ.get(c, 0.0)
        if TERRACE.contains(Point(x, y)): z += .025      # stand on the terrace slabs, not in them
        r = rng(x, y, "cellprop")
        out.append(("furniture/" + name, x, y, round(z, 2),
                    round(rot + r.uniform(-4, 4), 1), round(sc * (0.95 + .1 * r.random()), 3)))

    # --- Милениум terrace on the Тимок pavement (edge 3 of the hotel, poi at 6.65 m)
    put("picnic_table", 3456.0, 3224.0, 15, .95)
    put("picnic_table", 3459.0, 3224.5, 350, .95)
    put("bench_iron", 3461.5, 3224.5, 100, 1.0)
    put("bin_steel", 3462.0, 3225.5, 0, .95)

    # --- benches and a bin under the trees of the Родопи–Козлодуй yard
    put("bench_iron", 3458.0, 3350.5, 160, 1.0)
    put("bench", 3468.5, 3341.5, 20, 1.0)
    put("bench_iron", 3484.0, 3349.0, 90, 1.0)
    put("bin_steel", 3471.0, 3354.5, 0, .95)

    # --- Козлодуй shop row: a bench at each end of the mapped pavement
    put("bench_iron", 3404.0, 3345.5, 75, 1.0)
    put("bench", 3519.5, 3350.0, 185, 1.0)
    return out