"""Cell c16_31 (Triagalnika-Nadezhda, the old Boarska mahala edge by the railway):
concrete driveways from the village streets to the house gates, worn dirt shortcuts
through the gardens, gravel tracks and concrete aprons through the workshop yard
south of Stefanson, oil stains by the depot doors, clothes lines in the garden gaps,
and a bench / bins at the panel block and the civic corner on Boljarska.
Nothing tall goes near a carriageway or into a building footprint."""
import math
import functools
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng
from ks import roads as R

# ------------------------------------------------------------------ constants
PAVE_Z = 0.15     # driveway slab over the pavement (pavement is 0.13)
YARD_Z = 0.10     # concrete apron over yard / industrial ground
NPATH_Z = 0.10    # gravel footpath in the north gardens: above grass 0.06 and apron 0.08
PATH_Z = 0.06     # worn gravel track over the old asphalt yard (slab patches are 0.04)
LINE_Z = 1.9      # clothes line height above ground

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
CONC = "#a9a59d"
CONC_DARK = ("#8f8b83", "#b6b2aa", "#96928a")
GRAVEL = "#b3a88f"
GRAVEL_DARK = ("#a2977e", "#9c9179", "#bcb298")
OIL = ("#57534b", "#4c4941", "#605c53")

# driveway: (building, road id, width)
DRIVES = [
    ("w442969073", "w673427997", 3.0),   # Dumbralakov -> house at 4738
    ("w442969161", "w673427997", 3.0),
    ("w442969110", "w673427995", 3.0),   # house at 4792 by the crossroads
    ("w442969081", "w23977077", 2.8),    # Eltepe 16
    ("w442969129", "w23977077", 2.8),
    ("w442969058", "w23977073", 3.0),    # Peshtera
    ("w442969109", "w23977073", 2.6),
    ("w442969119", "w1233827881", 2.8),  # Stefanson 18
    ("w442969101", "w1233827881", 3.0),  # corner Eltepe x Stefanson
]

# worn gravel shortcuts through the north gardens: polyline, width. They start and end at
# the pavement edge (never in a carriageway) and run at NPATH_Z, 2 cm above the terrain's
# 0.7 m concrete apron (0.08) and 4 cm above the yard grass patches (0.06).
FOOTPATHS = [
    ([(1436.5, 4773.0), (1428.0, 4771.0), (1420.0, 4768.0)], 1.6),
    ([(1410.0, 4735.0), (1414.0, 4740.0), (1417.0, 4746.0)], 1.6),
]

# workshop-yard tracks south of Stefanson (gravel over the old asphalt at 0.06: 2 cm above
# the paving_slab patches, 2 cm below the concrete apron). Start just south of the pavement
# band, never on the carriageway.
TRACKS = [
    ([(1491.5, 4676.0), (1490.0, 4664.0), (1488.0, 4652.0), (1486.5, 4643.0)], 2.6),
    ([(1520.6, 4690.3), (1521.5, 4686.0), (1523.0, 4675.0)], 2.4),
    ([(1554.0, 4687.1), (1557.0, 4680.0), (1561.0, 4671.0)], 2.4),
    ([(1573.0, 4685.3), (1580.0, 4681.0), (1587.0, 4672.0)], 2.4),
]

# concrete apron in front of a door wall: (p0, p1, offset away from the wall, width)
APRONS = [
    ((1588.7, 4645.5), (1590.8, 4667.3), 1.9, 3.4),    # depot w442969464, west doors
    ((1469.5, 4639.9), (1498.4, 4626.9), 1.7, 3.0),    # hall w166922374, yard side
    ((1496.0, 4683.1), (1504.5, 4682.3), -1.3, 3.0),   # workshop w442969449
]

# oil / stain blobs on the apron slabs: (x, y, size). All sit on the strips above so the
# 0.12 drape never floats over open ground.
STAINS = [
    (1587.0, 4650.0, 0.9), (1587.2, 4660.0, 0.7), (1588.3, 4663.5, 0.5),
    (1487.0, 4633.8, 0.8), (1492.5, 4631.5, 0.6), (1481.0, 4636.3, 0.5),
    (1500.0, 4681.2, 0.6), (1503.0, 4680.8, 0.4),
]

CLOTHESLINES = [
    ((1466.5, 4771.5), (1471.0, 4769.0)),
    ((1502.0, 4741.0), (1506.5, 4738.5)),
    ((1528.0, 4726.0), (1532.0, 4724.0)),
]


# ------------------------------------------------------------------ helpers
@functools.lru_cache(maxsize=1)
def _roads():
    return {r["id"]: r for r in D.roads}


@functools.lru_cache(maxsize=1)
def _obstacles():
    """All building footprints near the cell, for clipping aprons and paths."""
    from shapely.geometry import box as SBox
    area = SBox(1370, 4570, 1630, 4830)
    out = []
    for b in D.buildings:
        x0, y0, x1, y1 = b["ring"][0][0], b["ring"][0][1], b["ring"][0][0], b["ring"][0][1]
        xs = [p[0] for p in b["ring"]]; ys = [p[1] for p in b["ring"]]
        if max(xs) < 1370 or min(xs) > 1630 or max(ys) < 4570 or min(ys) > 4830:
            continue
        p = Polygon(b["ring"])
        if not p.is_valid:
            p = p.buffer(0)
        out.append(p.buffer(0.25))
    return shapely.union_all(out)


def _drive(m, bid, rid, w, r, dz=PAVE_Z, col=CONC):
    """A concrete driveway from the street edge to the gate of one house."""
    b = D.by_id[bid]
    poly = Polygon(b["ring"])
    road = _roads().get(rid)
    if road is None:
        return
    line = LineString([p[:2] for p in road["pts"]])
    c = poly.centroid
    t = line.project(c)
    p = line.interpolate(t)
    a = line.interpolate(max(0.0, t - 0.5))
    bpt = line.interpolate(min(line.length, t + 0.5))
    d = np.array([bpt.x - a.x, bpt.y - a.y])
    if np.linalg.norm(d) < 1e-6:
        return
    d = d / np.linalg.norm(d)
    n = np.array([-d[1], d[0]])
    pc = np.array([c.x, c.y]) - np.array([p.x, p.y])
    side = 1.0 if pc @ n >= 0 else -1.0
    n = n * side                                  # normal pointing at the house
    q = poly.exterior.interpolate(poly.exterior.project(Point(p.x, p.y)))
    hw = road.get("width", 6.0) / 2.0
    e = np.array([p.x, p.y]) + n * (hw + 0.55)    # stop at the kerb / pavement edge
    qq = np.array([q.x, q.y]) + n * 0.3
    tan = d * (w / 2.0)
    g = Polygon([e - tan, qq - tan, qq + tan, e + tan])
    g = g.difference(_obstacles())
    if g.is_empty:
        return
    for part in getattr(g, "geoms", [g]):
        if part.geom_type != "Polygon" or part.area < 0.5:
            continue
        m.drape("concrete", part, dz, 3, col)
        if r is not None:                         # a couple of darker pours, kept inside the drive
            for _ in range(2):
                cx = part.centroid.x + r.uniform(-1.2, 1.2)
                cy = part.centroid.y + r.uniform(-1.2, 1.2)
                s = r.uniform(0.4, 0.9)
                pour = shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7).intersection(part)
                if pour.is_empty or pour.area < 0.2:
                    continue
                m.drape("concrete", pour, dz + 0.02, 2, r.choice(CONC_DARK))


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    g = g.difference(_obstacles())
    m.drape(mat, g, dz, step, tint)
    if not patches or r is None:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.35), (-0.15, -0.5), (0.35, -0.45),
                            (0.5, -0.05), (0.4, 0.4), (0.0, 0.5), (-0.4, 0.42), (-0.5, 0.0))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _apron_along(m, p0, p1, off, w, dz, col):
    """Concrete slab alongside a wall: push the wall line `off` m along its normal."""
    a = np.array(p0, dtype=float)
    b = np.array(p1, dtype=float)
    d = b - a
    L = np.linalg.norm(d)
    if L < 0.5:
        return
    d = d / L
    n = np.array([-d[1], d[0]])
    s = 1.0 if (off >= 0) else -1.0
    n = n * s
    a2 = a + n * abs(off)
    b2 = b + n * abs(off)
    t = d * (w / 2.0)
    g = Polygon([a2 - t, b2 - t, b2 + t, a2 + t]).difference(_obstacles())
    for part in getattr(g, "geoms", [g]):
        if part.geom_type == "Polygon" and part.area > 0.5:
            m.drape("concrete", part, dz, 3, col)


def _stain(m, x, y, s, r):
    """Oil stain: an irregular 8-gon, never a crisp rectangle (sharp quads read as holes)."""
    a0 = r.uniform(0, math.pi)
    pts = []
    for k in range(8):
        a = a0 + k * math.pi / 4 + r.uniform(-.25, .25)
        rad = s * r.uniform(.75, 1.15)
        pts.append((x + rad * math.cos(a), y + rad * math.sin(a) * .8))
    poly = shapely.Polygon(pts).difference(_obstacles())
    if poly.is_empty or poly.area < 0.1:
        return
    for part in getattr(poly, "geoms", [poly]):
        if part.geom_type == "Polygon" and part.area >= 0.1:
            m.drape("asphalt_old", part, YARD_Z + 0.02, 2, r.choice(OIL))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + LINE_Z)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + LINE_Z - 0.10 - 0.22 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.25, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for o in (0.015, -0.015):                 # two faces 3 cm apart, no flicker
            ox, oy = nx * o, ny * o
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for bid, rid, w in DRIVES:
        _drive(m, bid, rid, w, r if fine else None)
    for pts, w in FOOTPATHS:
        _ribbon(m, pts, w, "gravel", GRAVEL, NPATH_Z, step, r if fine else None,
                fine, GRAVEL_DARK)
    for pts, w in TRACKS:
        _ribbon(m, pts, w, "gravel", "#a89d87", PATH_Z, step, r if fine else None,
                fine, GRAVEL_DARK)
    if fine:
        for p0, p1, off, w in APRONS:
            _apron_along(m, p0, p1, off, w, YARD_Z, CONC)
        for x, y, s in STAINS:
            _stain(m, x, y, s, r)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ------------------------------------------------------------------ place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        # panel block w442969085: bench at the entrance on Dumbralakov, bin by the yard gate
        ("furniture/bench_iron", 1444.6, 4746.5, 180, .13),
        ("furniture/bin_steel", 1445.5, 4731.5, 40, .06),
        # civic corner Eltepe x Boljarska (all on the yard, not the pavement)
        ("furniture/bench", 1549.3, 4751.6, 205, .06),
        ("furniture/bike_rack", 1553.6, 4752.6, 90, .06),
        ("furniture/bin_steel", 1546.0, 4753.0, 0, .06),
        # shop front on Stefanson, south pavement
        ("furniture/bin_steel", 1477.0, 4695.6, 180, .13),
        # workshop yard
        ("furniture/container", 1503.5, 4676.0, 90, .04),
        ("furniture/container_green", 1448.5, 4661.5, 0, .06),
        ("furniture/bin_steel", 1522.5, 4674.0, 0, .04),
        ("furniture/bin_steel", 1584.5, 4649.5, 0, .04),
        ("furniture/trashbag", 1505.0, 4677.0, 0, .04),
        ("furniture/bench_iron", 1441.6, 4682.6, 140, .06),   # under the west-yard tree
        # bollards closing the yard track a few metres inside the street
        ("furniture/bollard", 1520.3, 4688.5, 0, .04),
        ("furniture/bollard", 1523.0, 4688.2, 0, .04),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()