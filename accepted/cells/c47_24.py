"""c47_24 - the old village strip of Vasil Levski East, between Летоструй,
Станислав Доспевски and the Хранова lanes: 1950-70s single-storey houses with
small orchard yards, garage colonies on the dirt lanes, a row of shops where
Летоструй bends, two bus stops on Dospevski.

What the shared modules leave empty here:
  - the garage colonies get a gravel apron, worn dirt paths to the street,
    a water standpipe, tyre stacks and a few parked cars between the rows;
  - backyards get clothes lines with laundry;
  - the two restaurants get a terrace of tables under parasols;
  - benches and bins at the bus stops.
All heights from ground(x, y); nothing in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c47_24"

# ------------------------------------------------------------------ helpers
_S = {}
def _sf(cell):
    if cell not in _S:
        _S[cell] = surfaces(cell)
    return _S[cell]


def _open_ground(cell):
    """yard + grass + bare: where a village detail may stand (no road, no pavement, no building)."""
    s = _sf(cell)
    g = [s[k] for k in ("yard", "grass", "bare") if k in s and not s[k].is_empty]
    u = unary_union(g) if g else Polygon()
    shapely.prepare(u)
    return u


def _bldgs(cell):
    s = _sf(cell)
    g = s.get("building")
    if g is not None:
        shapely.prepare(g)
    return g


def _free(cell, poly, og=None, bd=None, margin=0.0):
    """True when poly stands on open ground, clear of buildings and of any traffic lane."""
    if og is None:
        og = _open_ground(cell)
    if bd is None:
        bd = _bldgs(cell)
    if not og.contains(poly.buffer(-0.05) if poly.area > 1 else poly):
        return False
    if bd is not None and not bd.is_empty and bd.intersects(poly.buffer(margin)):
        return False
    c = poly.centroid
    if R.in_lane(c.x, c.y, margin=0.5):
        return False
    return True


def _drape_open(m, mat, g, cell, dz, step=2.0, color=None):
    og = _open_ground(cell)
    g = g.intersection(og)
    if g.is_empty:
        return
    box = cell_box(cell)
    g = g.intersection(box)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, color)


def _tube_path(m, cell, pts, width=1.6, dz=0.085):
    line = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    _drape_open(m, "soil", line, cell, dz)


# ------------------------------------------------------------------ clothes line
_CLOTH = ["#d8d4c8", "#8b96ad", "#a86a62", "#c9bd92", "#7d8a77", "#b9b3a4"]


def _clothes_line(m, x, y, ang, r):
    """Two steel poles, a sagging wire and a few pieces of laundry. ang: wire direction deg."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    z = ground(x, y)
    L = 2.3
    for s in (-1, 1):
        px, py = x + ux * L * s, y + uy * L * s
        pz = ground(px, py)
        m.tube("metal", [(px, py, pz), (px, py, pz + 2.35)], 0.024, 5, "#82868a")
    # sagging wire: 5 points, middle 0.22 lower
    wire = []
    for t in np.linspace(-1, 1, 5):
        px, py = x + ux * L * t, y + uy * L * t
        wire.append((px, py, z + 2.28 - 0.22 * (1 - t * t)))
    m.tube("metal_dark", wire, 0.007, 4, "#3f4245")
    # laundry
    n = r.randint(3, 5)
    for k in range(n):
        t = -0.8 + 1.6 * (k + 0.5) / n + r.uniform(-0.06, 0.06)
        px, py = x + ux * L * t, y + uy * L * t
        top = z + 2.28 - 0.22 * (1 - t * t)
        w = r.uniform(0.7, 1.1)
        h = r.uniform(0.9, 1.35)
        col = _CLOTH[r.randrange(len(_CLOTH))]
        sway = r.uniform(-0.06, 0.06)
        p0 = (px - uy * w / 2, py + ux * w / 2, top)
        p1 = (px + uy * w / 2, py - ux * w / 2, top)
        p2 = (px + uy * w / 2 + sway, py - ux * w / 2 + sway, top - h)
        p3 = (px - uy * w / 2 + sway, py + ux * w / 2 + sway, top - h)
        m.quad("fabric", p0, p1, p2, p3, col)


# ------------------------------------------------------------------ small props of the yard
def _tyre_stack(m, x, y, r):
    z = ground(x, y)
    n = r.randint(2, 4)
    for k in range(n):
        m.revolve("rubber", [(0.0, k * 0.17), (0.33, k * 0.17), (0.34, k * 0.17 + 0.15), (0.0, k * 0.17 + 0.15)],
                  (x + r.uniform(-0.03, 0.03), y + r.uniform(-0.03, 0.03), z), 10, "#2b2c2e")


def _standpipe(m, x, y):
    """Village water standpipe: a post with a tap and a concrete trough."""
    z = ground(x, y)
    m.tube("metal_dark", [(x, y, z), (x, y, z + 1.15)], 0.045, 6, "#4a5550")
    m.tube("metal_dark", [(x, y, z + 1.05), (x + 0.35, y, z + 1.05)], 0.02, 5, "#4a5550")
    m.box("concrete", (x + 0.7, y, z + 0.18), (0.9, 0.6, 0.36), 0, "#a5a296")


def _parasol(m, x, y, col, r):
    z = ground(x, y)
    a = r.uniform(0, 6.28)
    m.tube("wood", [(x, y, z), (x, y, z + 2.45)], 0.028, 6, "#6d5f4d")
    m.revolve("fabric", [(0.03, 2.5), (1.35, 1.92)], (x, y, z), 10, col)
    m.revolve("wood", [(0.0, 2.5), (0.05, 2.56)], (x, y, z), 6, "#6d5f4d")


# ------------------------------------------------------------------ cafe terrace
def _terrace_spots(b_id, offs, out=3.0):
    """Parasol/table spots: out metres in front of the facade edge that faces the street."""
    b = D.by_id[b_id]
    cx, cy = b["centre"]
    e = min(b["edges"], key=lambda e: e.get("road_dist") or 99)
    nx, ny = e["normal"]
    tx, ty = -ny, nx                       # tangent along the wall
    i = e["i"]
    p0, p1 = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    d = ((p0[0] + p1[0]) / 2 - cx) * nx + ((p0[1] + p1[1]) / 2 - cy) * ny   # centre -> edge, along the normal
    return [(cx + nx * (d + out) + tx * ox, cy + ny * (d + out) + ty * oy) for ox, oy in offs]


# ------------------------------------------------------------------ main build
def build(cell, m, lod):
    if lod > 0:
        return                                   # far away: the colony reads as plain blocks anyway
    r = rng(cell, "details")
    og = _open_ground(cell)
    bd = _bldgs(cell)

    # ---- gravel apron around every garage and shed of the two colonies
    for b in D.buildings:
        if b.cell != cell or b.kind not in ("garage", "garages", "shed", "carport", "roof"):
            continue
        apron = Polygon(b.ring).buffer(2.4, join_style=1).difference(Polygon(b.ring).buffer(0.2))
        _drape_open(m, "gravel", apron, cell, 0.09, 2.0)

    # ---- worn dirt paths: colony lanes and crossings to the street
    _tube_path(m, cell, [(7652, 3247), (7656, 3256), (7661, 3264)])       # colony 1 to Летоструй
    _tube_path(m, cell, [(7686, 3252), (7691, 3259)])                     # shed to the street
    _tube_path(m, cell, [(7618, 3303), (7642, 3308), (7666, 3313)])       # colony 2 lane
    _tube_path(m, cell, [(7670, 3313), (7682, 3322), (7690, 3328)])       # colony 2 east
    _tube_path(m, cell, [(7648, 3388), (7646, 3376), (7648, 3366)])       # from Малинова lane into the yards

    # ---- water standpipes in the colonies
    for x, y in [(7655, 3250), (7668, 3316)]:
        p = Point(x, y)
        if _free(cell, p.buffer(1.2), og, bd):
            _standpipe(m, x, y)

    # ---- tyre stacks at the colony corners and garden edges
    for x, y in [(7645, 3243), (7673, 3320), (7613, 3326), (7688, 3247)]:
        p = Point(x, y)
        if _free(cell, p.buffer(0.6), og, bd):
            _tyre_stack(m, x, y, r)

    # ---- clothes lines in the back yards (verified free ground)
    spots = [(7612, 3302, 10), (7628, 3298, -35), (7655, 3290, 15), (7700, 3272, 60),
             (7762, 3222, 125), (7745, 3238, 125), (7620, 3252, -30), (7683, 3338, 20)]
    for x, y, ang in spots:
        p = Point(x, y)
        if _free(cell, p.buffer(2.8), og, bd, margin=0.3):
            _clothes_line(m, x, y, ang, rng(cell, "line", x, y))

    # ---- cafe terraces of the two restaurants: parasols (tables come from place())
    for b_id, offs in [("w399328036", [(-1.6, 0), (1.6, 0)]), ("w178169010", [(-1.4, 0.3)])]:
        for px, py in _terrace_spots(b_id, offs):
            if _free(cell, Point(px, py).buffer(1.0), og, bd):
                _parasol(m, px, py, r.choice(["#a85f52", "#b0a488", "#77808b"]), rng(b_id, "parasol", px, py))


# ------------------------------------------------------------------ placed props
def place(cell):
    r = rng(cell, "place")
    z_pave = 0.13

    # ---- bus stops on Dospevski: a bench facing the road (and a bin at the
    #      sheltered stop; the unsheltered one gets its sign + bin from furniture)
    for bx, by, rot, bin in [(7771.8, 3342.2, 148.5, True), (7720.6, 3275.2, -31.7, False)]:
        yield "furniture/bench", bx, by, ground(bx, by) + z_pave, rot, 1.0
        if bin:
            yield "furniture/bin_steel", 7771.0, 3340.6, ground(7771.0, 3340.6) + z_pave, 148.5, 1.0

    # ---- waste container at the mouth of colony 1, bags beside it (in the yard, off the pavement)
    cx, cy = 7661, 3261
    yield "furniture/container_green", cx, cy, ground(cx, cy) + 0.06, 70, 1.0
    yield "furniture/trashbag", 7662.4, 3260.2, ground(7662.4, 3260.2) + 0.06, 0, 1.0

    # ---- picnic tables under the parasols of the two restaurants
    for b_id, offs in [("w399328036", [(-1.6, 0), (1.6, 0)]), ("w178169010", [(-1.4, 0.3)])]:
        for px, py in _terrace_spots(b_id, offs):
            if R.in_lane(px, py):
                continue
            yield "furniture/picnic_table", px, py, ground(px, py) + 0.06, r.uniform(0, 180), 1.0

    # ---- cars parked between the garage rows (spots verified on yard, out of lanes)
    cars = [("vaz", 7649.5, 3241.5, -15), ("punto", 7651, 3252, 160),
            ("wagon", 7637.5, 3309.5, 12), ("hatch", 7663.5, 3313.5, 12),
            ("compact", 7667, 3318.5, 62)]
    for name, x, y, rot in cars:
        if R.in_lane(x, y):
            continue
        yield "vehicles/" + name, x, y, ground(x, y) + 0.05, rot, 1.0