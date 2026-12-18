"""c-15_06: the school block of Gorna banya NE - school, kindergarten, chapel, garage row, house edge.

Cell detail: worn soil traces across the big bare school yard (gates -> chapel -> garage), a
slightly trodden ring around the chapel, and the small furniture a school court collects:
benches and bins by the gates, bike racks at the kindergarten, a waste container and a couple
of bags in the garage yard. Everything sits on grass/yard only, >= 3 cm above the grass drape.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces
from ks.data import cell_box

SOIL_DZ = .09                 # grass/yard drape at 0.06; the trace must stay >= 2 cm clear
TINTS = ("#e6ddc8", "#ded4bc", "#e9e2d2")     # very light tints, soil texture keeps its own colour

# worn traces: gate 1 down the yard past the chapel, gate 2 across, the garage run, chapel door
TRACES = [
    ((-4656, -202), (-4650, -218), (-4644, -238), (-4648, -256), (-4656, -262)),   # north gate -> chapel
    ((-4656, -262), (-4664, -284), (-4666, -306), (-4658, -330), (-4652, -348)),   # chapel -> down the yard
    ((-4620, -383), (-4623, -366), (-4628, -352)),                                  # garage pad -> paved area
    ((-4612, -212), (-4624, -226), (-4638, -240), (-4648, -256)),                   # east gate joins the chapel trace
    ((-4657, -264), (-4666, -268), (-4678, -266)),                                  # chapel door -> west, worn to the footway
]
TRACE_W = (1.3, 1.2, 1.1, 1.2, .9)

# benches / bins / racks: (prop, x, y, rot_deg) - checked to stand on grass or paving, clear of walls
FURNITURE = [
    ("furniture/bench", -4651.5, -243.0, 118),          # by the chapel trace, looking over the yard
    ("furniture/bench", -4641.0, -318.0, 96),           # half way down the garage run
    ("furniture/bench", -4668.0, -205.5, 178),          # kindergarten front, on the paving
    ("furniture/bin_steel", -4653.5, -205.0, 0),        # north gate
    ("furniture/bin_steel", -4679.5, -203.5, 0),        # kindergarten gate
    ("furniture/bin_steel", -4644.5, -268.0, 0),        # where the traces meet, by the chapel
    ("furniture/bike_rack", -4674.0, -202.5, 8),        # kindergarten
    ("furniture/bike_rack", -4657.5, -207.0, 96),       # north gate
    ("furniture/container", -4633.0, -381.0, 4),        # garage yard, mouth to the service side
    ("furniture/trashbag", -4636.5, -379.0, 0),
    ("furniture/trashbag", -4630.5, -378.5, 0),
    ("furniture/trashbag", -4644.0, -376.5, 0),
]


def _wiggly(pts, r, step=6.0, amp=.7):
    """Resample a polyline every ~step m and push each inner point sideways: no ruler lines."""
    line = LineString(pts); out = [tuple(line.coords[0])]
    d = step * .5
    while d < line.length:
        p = line.interpolate(d)
        out.append((p.x, p.y)); d += r.uniform(step * .7, step * 1.4)
    out.append(tuple(line.coords[-1]))
    res = [out[0]]
    for i in range(1, len(out) - 1):
        (ax, ay), (bx, by) = out[i - 1], out[i + 1]
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1.0
        s = r.uniform(-amp, amp)
        res.append((out[i][0] - dy / n * s, out[i][1] + dx / n * s))
    res.append(out[-1])
    return res


def _trace(m, cell, pts, w, tint):
    """One worn trace: wiggled centre line, thin soil ribbon, only where grass/yard is below."""
    r = rng(pts[0], pts[-1], "trace")
    line = LineString(pts)
    if line.length < w * 3: return
    g = LineString(_wiggly(pts, r)).buffer(w / 2 * r.uniform(.85, 1.15), cap_style=1, join_style=1)
    sf = surfaces(cell)
    on = [sf[k] for k in ("grass", "yard", "wood") if sf.get(k) is not None and not sf[k].is_empty]
    if not on: return
    ground_g = shapely.union_all(on)
    shapely.prepare(ground_g)
    piece = g.intersection(ground_g).intersection(cell_box(cell))
    if piece.is_empty: return
    parts = [piece] if piece.geom_type == "Polygon" else list(getattr(piece, "geoms", []))
    for q in parts:
        if q.geom_type != "Polygon" or q.area < .3: continue
        m.drape("soil", q, SOIL_DZ, 2, tint)


def build(cell, m, lod):
    # hard standing in front of the garage doors (the row faces east): gravel, not grass
    e0, e1, n = (-4626.07, -398.47), (-4624.3, -386.64), (.989, -.148)
    pad = [e0, e1, (e1[0] + n[0] * 8.5, e1[1] + n[1] * 8.5), (e0[0] + n[0] * 8.5, e0[1] + n[1] * 8.5)]
    m.drape("gravel", shapely.Polygon(pad), .08, 2, "#e8e2d4")
    for i, (pts, w) in enumerate(zip(TRACES, TRACE_W)):
        _trace(m, cell, pts, w, TINTS[i % len(TINTS)])


def place(cell):
    sf = surfaces(cell)
    bld = [sf[k] for k in ("building",) if sf.get(k) is not None]
    bld = shapely.union_all(bld) if bld else shapely.Polygon()
    shapely.prepare(bld)
    car = [sf[k] for k in ("carriageway",) if sf.get(k) is not None]
    car = shapely.union_all(car) if car else shapely.Polygon()
    shapely.prepare(car)
    pav = [sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None]
    pav = shapely.union_all(pav) if pav else shapely.Polygon()
    shapely.prepare(pav)
    for name, x, y, rot in FURNITURE:
        p = Point(x, y)
        if bld.contains(p) or car.contains(p): continue
        z = ground(x, y) + (.13 if pav.contains(p) else 0.0)
        yield name, x, y, z, rot, 1.0