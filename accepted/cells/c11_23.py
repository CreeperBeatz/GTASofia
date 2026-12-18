"""c11_23 — the west end of парк Света Троица and the row of buildings along
ул. Зографски манастир: 127А, the two towers, Чайка and Family Garden cafés,
Park Residence by the tram.

Park lawns with flowerbeds, picnic tables, worn desire lines between the mapped
benches, small café terraces on the grass in front of the two eateries.
"""
import math
from shapely.geometry import LineString, Point, box as Box
from ks import rng, ground, roads as R
from ks.data import D, surfaces

WORN = "#e6e4e0"
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


# ---------------------------------------------------------------- helpers (self-contained)
def _sf(cell):
    d = _sf.__dict__
    if d.get("cell") != cell:
        d["sf"], d["cell"] = surfaces(cell), cell
    return d["sf"]


def _z(cell, x, y, on_pave=True):
    z = float(ground(x, y))
    if on_pave:
        sf = _sf(cell)
        for c in ("pavement", "path_paved", "steps"):
            g = sf.get(c)
            if g is not None and g.contains(Point(x, y)):
                return z + 0.13
    return z


def worn(m, pts, w=1.6, step=1.0):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape("soil", g, 0.02, step=step, color=WORN)


def _dbl(m, mat, A, B, C, D_, color=None):
    m.tri(mat, [A, B, C, A, C, D_, C, B, A, D_, C, A], None, color)


def flowerbed(m, cx, cy, r, seed, lod=0):
    """Round soil bed with a kerb ring and flower clumps (like gen/ground/areas)."""
    rr = rng(seed)
    g = Point(cx, cy).buffer(r, 18)
    m.drape("soil", g, 0.06, step=2.0 if not lod else 4.0)
    if lod: return
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .18), (-.06, .18)],
            list(g.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(max(8, min(26, int(g.area / 2.2)))):
        for _ in range(6):
            px, py = rr.uniform(x0, x1), rr.uniform(y0, y1)
            if inner.contains(Point(px, py)): break
        else: continue
        w = rr.uniform(.5, .9); h = rr.uniform(.22, .4); col = rr.choice(FLOWERS)
        z = float(ground(px, py)) + .06
        for rot in (0, math.pi / 2):
            ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
            _dbl(m, "plastic", (px - dx, py - dy, z), (px + dx, py + dy, z),
                 (px + dx, py + dy, z + h), (px - dx, py - dy, z + h), col)


def terrace(m, x0, y0, x1, y1):
    """Warm paving apron in front of a café, one cm above the regular pavement."""
    g = Box(x0, y0, x1, y1)
    m.drape("paving_slab", g, 0.14, step=2.0, color="#d9cfba")


# ---------------------------------------------------------------- ground details
def build(cell, m, lod):
    r = rng(cell, "park")
    st = 4.0 if lod else 1.0

    # flowerbeds on the park lawns (not on the café terrace)
    for cx, cy, rr_, seed in ((494, 3042, 2.2, "fb1"), (450, 3092, 1.8, "fb2"),
                              (447, 3033, 1.7, "fb3"), (534, 3147, 2.0, "fb4"),
                              (521, 3069, 1.5, "fb5")):
        flowerbed(m, cx, cy, rr_, seed, lod)

    # worn desire lines: between the mapped benches, and across the lawn to the playground
    worn(m, [(450, 3020), (462, 3042), (466, 3062), (469, 3086)], step=st)
    worn(m, [(466, 3062), (480, 3066), (492, 3068)], step=st)
    worn(m, [(534, 3140), (530, 3147), (524, 3152)], step=st)
    if lod: return

    # café terraces on the grass: Family Garden (south side) and Чайка (south-east corner)
    terrace(m, 456.0, 3091.5, 469.0, 3098.5)
    terrace(m, 415.5, 3037.5, 427.5, 3045.0)
    # a few stepping slabs from the terrace to the path
    for k in range(3):
        m.drape("paving_slab", Box(460.0 + k * 3.2, 3089.6, 461.6 + k * 3.2, 3091.2), 0.13, step=1.0, color="#d4d0c8")


# ---------------------------------------------------------------- props
def place(cell):
    box = Box(400, 3000, 600, 3200)
    polys = [b.poly() for b in D.in_cell("buildings", cell)]
    items = [
        # picnic area by the playground's west edge
        ("furniture/picnic_table", 488.0, 3016.0, 15, 1),
        ("furniture/picnic_table", 497.0, 3013.5, -70, 1),
        ("furniture/bin_steel", 492.5, 3018.5, 0, 1),
        # extra benches on the lawns (the mapped ones stay as they are)
        ("furniture/bench", 490.0, 3068.0, 250, 1),
        ("furniture/bench_iron", 545.0, 3036.0, 200, 1),
        ("furniture/bin_steel", 546.5, 3038.0, 0, 1),
        # café tables on the Family Garden terrace
        ("furniture/picnic_table", 460.0, 3094.5, 90, 1),
        ("furniture/picnic_table", 465.5, 3094.5, 90, 1),
        # Чайка apron
        ("furniture/picnic_table", 419.0, 3041.0, 0, 1),
        ("furniture/bench", 424.5, 3041.5, 270, 1),
        # bar kiosk by the park's east edge
        ("furniture/bench", 555.5, 3085.0, 265, 1),
        ("furniture/bin_steel", 556.5, 3082.0, 0, 1),
        # shade trees on the lawns
        ("trees/fruit", 475.0, 3035.0, 0, 1),
        ("trees/fruit", 555.0, 3050.0, 0, 1),
        ("trees/maple", 441.0, 3021.0, 0, 1),
    ]
    for name, x, y, rot, sc in items:
        p = Point(x, y)
        if not box.buffer(1.0).contains(p): continue
        if R.in_lane(x, y, .3): continue
        if any(q.contains(p) for q in polys): continue
        yield name, x, y, _z(cell, x, y), rot, sc