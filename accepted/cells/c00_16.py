"""c00_16 — village edge at the school: ОУ „Тодор Каблешков" with its two football
pitches, the garage co-op and old houses behind the service lane, new houses on the
gravel lane north, and Мирни дни crossing the south-west corner. What the generic
modules leave empty, this fills:
  * a post-and-rail fence round the school compound (gate where Мирни дни comes in),
  * a paved spine from the gate to the school doors, with a paved forecourt,
    flower beds, benches, a bin and the notice board,
  * worn dirt desire-lines across the yard towards the pitches,
  * gravel aprons in front of the garages that face the service lanes,
  * clothes lines, shrubs and worn grass in the village yards,
  * a few extra trees inside the yard and along the lanes.
Sizes in metres; everything deterministic (rng seeded from the cell name).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c00_16"
FENCE_H = 1.95           # school fence: posts and two rails
FENCE_STEP = 2.6
GATE_HALF = 3.4          # half width of the opening where Мирни дни enters
PATH_W = 1.8             # paved spine
BRANCH_W = 1.5           # branches to the side doors
WORN_W = 1.5             # worn dirt desire-lines
PAVE_DZ = 0.125          # paving just under the pavement .13
GRAVEL_DZ = 0.105        # garage aprons and worn gravel (yard lies at .06)
WORN_DZ = 0.085          # worn dirt over the yard
POST = (.07, .07, FENCE_H)
RAIL = (.035, .05, .012)

# ---- school compound (mapped area) and its gate where Мирни дни crosses ----
_SCHOOL = None
_MIRNI = None


def _school():
    global _SCHOOL
    if _SCHOOL is None:
        for a in D.in_cell("areas", CELL):
            if a["kind"] == "amenity=school":
                _SCHOOL = Polygon(a["ring"])
    return _SCHOOL


def _mirni():
    global _MIRNI
    if _MIRNI is None:
        for r in D.in_cell("roads", CELL):
            if (r.get("tags") or {}).get("name") == "Мирни дни":
                _MIRNI = LineString(r["pts"])
    return _MIRNI


def _gate():
    """Point on the compound boundary nearest the street (the fence opening).
    Мирни дни runs along, not through, the boundary; the entrance is where it comes closest."""
    S, M = _school(), _mirni()
    if S is None or M is None:
        return None
    a, b = nearest_points(M, S.exterior)      # b is the point on the fence line
    return b


# =====================================================================
#  helpers
# =====================================================================
def _site(cell):
    sf = surfaces(cell)
    cb = cell_box(cell)
    cut = unary_union([sf[k] for k in ("building", "carriageway", "pavement", "pitch")
                       if k in sf and sf[k] is not None])       # nothing on the marked pitches
    return sf, cb, cut


def _clip(g, cb, cut):
    if g is None or g.is_empty:
        return None
    g = g.intersection(cb).difference(cut)
    return g if not g.is_empty and g.area > 0.5 else None


def _path(g, w, cb, cut):
    return _clip(g.buffer(w / 2, cap_style=2, join_style=2), cb, cut)


def _blob(cx, cy, r, rr, n=10, wob=.45):
    """One wobbly patch, like the worn-grass blobs of ground/areas."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rad = r * (1 + np.array([rr.uniform(-wob, wob) for _ in range(n)]))
    return Point(cx, cy).buffer(0).intersection(
        shapely.Polygon(np.column_stack([cx + rad * np.cos(a), cy + rad * np.sin(a)])))


def _bush(m, x, y, r):
    """One shrub: two crossed hedge cards, low."""
    z = ground(x, y) + .05
    w, h = r.uniform(.8, 1.3), r.uniform(.55, .95)
    tint = r.choice(["#eef2e2", "#e4ecd4", "#f2f4e8"])
    for rot in (r.uniform(0, math.pi), r.uniform(0, math.pi)):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.quad("hedge", (x - ca, y - sa, z), (x + ca, y + sa, z),
               (x + ca, y + sa, z + h), (x - ca, y - sa, z + h), tint,
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _clump(m, x, y, z, w, h, color):
    """Two crossed quads: one flower clump (as in ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.quad("plastic", (x - ca, y - sa, z), (x + ca, y + sa, z),
               (x + ca, y + sa, z + h), (x - ca, y - sa, z + h), color)


def _clothesline(m, x, y, ang, r):
    """Two wooden posts, a wire and a few hanging cloths."""
    z = ground(x, y) + .07
    a = math.radians(ang)
    dx, dy = math.cos(a), math.sin(a)
    L = r.uniform(3.6, 4.6)
    for s in (-1, 1):
        px, py = x + dx * L / 2 * s, y + dy * L / 2 * s
        m.box("wood", (px, py, z + 1.0), POST[:2] + (2.0,), ang,
              r.choice(["#7a6248", "#8a7458", "#6e5a42"]))
    m.box("metal_dark", (x, y, z + 1.92), (L, .025, .025), ang, "#4a4640")
    for k in range(r.randint(2, 4)):
        t = (k + .5) / 3.5 - .21
        cx, cy = x + dx * L * t, y + dy * L * t
        w, h = r.uniform(.55, .8), r.uniform(.7, 1.0)
        ex, ey = -dy * w / 2, dx * w / 2
        m.quad("fabric", (cx - ex, cy - ey, z + 1.88), (cx + ex, cy + ey, z + 1.88),
               (cx + ex + dx * .06, cy + ey + dy * .06, z + 1.88 - h),
               (cx - ex + dx * .06, cy - ey + dy * .06, z + 1.88 - h),
               r.choice(["#e8e4da", "#b9c3c9", "#c9b896", "#a8b0bc", "#d3c7b2"]))


def _z(x, y, dz=.0):
    return float(ground(x, y)) + dz


# =====================================================================
#  geometry
# =====================================================================
def _fence_runs(cell, gate):
    """Continuous runs of the compound fence inside the cell, as point lists."""
    S = _school()
    if S is None:
        return []
    ring = list(S.exterior.coords)
    ls = LineString(ring)
    g = gate
    runs, cur = [], []
    n = len(ring) - 1
    for i in range(n):
        a, b = ring[i], ring[i + 1]
        seg = LineString([a, b])
        L = seg.length
        k = max(1, int(L / 1.0))
        for t in np.linspace(0, 1, k + 1)[:-1]:
            p = seg.interpolate(t * L)
            if (g is not None and p.distance(g) < GATE_HALF) or R.in_lane(p.x, p.y, .3):
                if len(cur) > 1:
                    runs.append(cur)
                cur = []
                continue
            cur.append((p.x, p.y))
    if len(cur) > 1:
        runs.append(cur)
    # clip to the cell box, drop runs that leave it
    cb = cell_box(cell)
    out = []
    for run in runs:
        ls2 = LineString(run).intersection(cb)
        for g2 in (ls2.geoms if ls2.geom_type == "MultiLineString" else [ls2]):
            if g2.length > 4:
                out.append([tuple(q) for q in g2.coords])
    return out


def _fence(m, runs, cb, r):
    """Concrete posts and two metal rails along each run."""
    post_col = r.choice(["#a9a29a", "#b3aca2", "#9d968c"])
    rail_col = r.choice(["#5d6f63", "#67727f", "#6b7a80"])
    for run in runs:
        ls = LineString(run)
        n = max(1, int(ls.length / FENCE_STEP))
        pts = [ls.interpolate(i / n * ls.length) for i in range(n + 1)]
        for p in pts:
            x, y = p.x, p.y
            if R.in_lane(x, y, .35):
                continue
            z = ground(x, y)
            m.box("concrete", (x, y, z + FENCE_H / 2), POST, 0.0, post_col)
        for a, b in zip(pts[:-1], pts[1:]):
            if R.in_lane((a.x + b.x) / 2, (a.y + b.y) / 2, .2):
                continue
            dx, dy = b.x - a.x, b.y - a.y
            L = math.hypot(dx, dy)
            ang = math.degrees(math.atan2(dy, dx))
            za, zb = ground(a.x, a.y), ground(b.x, b.y)
            for h in (.45, 1.15, 1.80):
                zm = (za + zb) / 2 + h
                m.box("metal", ((a.x + b.x) / 2, (a.y + b.y) / 2, zm),
                      (L, RAIL[0], RAIL[1]), ang, rail_col)


def _aprons(cell, cut, cb, r):
    """Gravel pads in front of the garages and sheds that face a lane."""
    out = []
    lanes = [LineString(rd["pts"]) for rd in D.in_cell("roads", CELL)
             if rd["kind"] == "service"]
    for b in D.buildings:
        if b.cell != CELL:
            continue
        if not (b.kind == "utility" or (b.kind == "yes" and b.area < 46 and b.height < 3.1)):
            continue
        if b.id == "w312943831":
            continue                                   # the warehouse keeps its own front
        bx, by = b.centre
        best = None
        for g in lanes:
            d = g.distance(Point(bx, by))
            if best is None or d < best[0]:
                q = shapely.ops.nearest_points(Point(bx, by), g)[1]
                best = (d, q.x, q.y)
        if best is None or best[0] > 22:
            continue
        d, qx, qy = best
        ux, uy = (qx - bx), (qy - by)
        nn = math.hypot(ux, uy)
        if nn < 1e-6:
            continue
        ux, uy = ux / nn, uy / nn
        cx, cy = bx + ux * (nn * .55 + 1.5), by + uy * (nn * .55 + 1.5)
        pad = sbox(cx - 3.2, cy - 3.2, cx + 3.2, cy + 3.2)
        g = _clip(pad, cb, cut)
        if g is not None and g.area > 6:
            out.append(g)
    return out


def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "c16")
    sf, cb, cut = _site(cell)
    step = 4 if lod == 0 else 8
    S = _school()

    # ---- paved spine from the gate to the school doors + forecourt
    spine = LineString([(-1783, 1633), (-1768, 1656), (-1752, 1686),
                        (-1741, 1712), (-1730, 1717)])
    br1 = LineString([(-1741, 1712), (-1756, 1731)])
    br2 = LineString([(-1783, 1633), (-1790, 1652)])
    fore = Point(-1728, 1712).buffer(3.1, quad_segs=10)
    paved = [g for g in (_path(spine, PATH_W, cb, cut), _path(br1, BRANCH_W, cb, cut),
                         _path(br2, BRANCH_W, cb, cut), _clip(fore, cb, cut))
             if g is not None]
    if paved:
        m.drape("paving", unary_union(paved), PAVE_DZ, step)

    # ---- worn dirt desire-lines from the gate and the forecourt to the pitches
    worn = [LineString([(-1780, 1636), (-1762, 1642), (-1748, 1638)]),
            LineString([(-1728, 1710), (-1716, 1726), (-1708, 1740)]),
            LineString([(-1752, 1686), (-1758, 1697)])]
    dirt = [g for g in (_path(w, WORN_W, cb, cut) for w in worn) if g is not None]
    if dirt:
        m.drape("soil", unary_union(dirt), WORN_DZ, step, "#c8b79c")

    # ---- garage aprons on the service lanes
    apr = [g for g in _aprons(cell, cut, cb, r) if g is not None]
    if apr:
        m.drape("gravel", unary_union(apr), GRAVEL_DZ, step)

    if lod:
        return

    # ---- the compound fence, gate where the street comes in
    gate = _gate()
    _fence(m, _fence_runs(cell, gate), cb, r)

    # ---- flower beds flanking the school forecourt
    for (bx, by) in ((-1737.5, 1708.5), (-1731.5, 1702.5)):
        bed = _clip(Point(bx, by).buffer(1.05, quad_segs=8), cb, cut)
        if bed is None:
            continue
        m.drape("soil", bed, PAVE_DZ + .02, 2)
        x0, y0, x1, y1 = bed.bounds
        for _ in range(int(bed.area * 1.6)):
            fx, fy = r.uniform(x0, x1), r.uniform(y0, y1)
            if not bed.contains(Point(fx, fy)):
                continue
            z = ground(fx, fy) + PAVE_DZ + .02
            _clump(m, fx, fy, z, r.uniform(.2, .3), r.uniform(.28, .4),
                   r.choice(["#a8503c", "#c9a227", "#d8d3c8", "#8a5a7c", "#b8663f"]))

    # ---- shrubs along the inside of the east fence and in the village yards
    if S is not None:
        e = S.exterior
        for t in (.12, .25, .38, .48):
            q = e.interpolate(t, normalized=True)
            x, y = q.x - 2.5, q.y - 1.5
            if not cb.contains(Point(x, y)) or R.in_lane(x, y, 1.5):
                continue
            if cut is not None and cut.contains(Point(x, y)):
                continue
            _bush(m, x, y, r)
    for (x, y) in ((-1630, 1608), (-1645, 1662), (-1625, 1690), (-1640, 1720),
                   (-1630, 1760), (-1650, 1790), (-1618, 1672), (-1636, 1745)):
        p = Point(x, y)
        if R.in_lane(x, y, 1.5) or (cut is not None and cut.contains(p)):
            continue
        _bush(m, x, y, r)

    # ---- clothes lines in the village yards
    for (x, y, ang) in ((-1633, 1612, 20), (-1627, 1694, 80), (-1642, 1724, -15),
                        (-1620, 1662, -40), (-1645, 1745, 30), (-1620, 1760, 65)):
        p = Point(x, y).buffer(2.4)
        if R.in_lane(x, y, 2.0) or (cut is not None and cut.intersects(p)):
            continue
        _clothesline(m, x, y, ang, r)

    # ---- worn grass in the roadside verge and by the pitches
    for (cx, cy, rad) in ((-1660, 1640, 4.5), (-1652, 1676, 3.5), (-1644, 1712, 4.0),
                          (-1662, 1760, 3.5), (-1712, 1748, 4.0), (-1742, 1662, 3.5)):
        p = _clip(_blob(cx, cy, rad, r), cb, cut)
        if p is not None and p.area > 10:
            m.drape("grass_dry", p, .085, 4, "#cfc6ae")


# =====================================================================
#  props
# =====================================================================
def place(cell):
    # school forecourt: bench, board and flower beds along the paved crescent
    yield "furniture/bench", -1734.5, 1706.0, _z(-1734.5, 1706.0, .13), 95.0, 0.96
    yield "furniture/bin_steel", -1730.0, 1708.0, _z(-1730.0, 1708.0, .13), 30.0, 1.0
    yield "furniture/info_board", -1736.5, 1711.5, _z(-1736.5, 1711.5, .13), 150.0, 1.0
    # by the gate where the street enters the compound
    yield "furniture/bench", -1786.0, 1641.0, _z(-1786.0, 1641.0), 40.0, 0.95
    yield "furniture/bin_steel", -1781.0, 1637.5, _z(-1781.0, 1637.5, .06), 210.0, 1.0
    # service lane: bins where the lane bends by the garages
    for (x, y, rot) in ((-1632.0, 1668.0, 200.0), (-1633.0, 1654.0, 20.0)):
        if not R.in_lane(x, y, .8):
            yield "furniture/bin_steel", x, y, _z(x, y, .06), rot, 1.0
    # trees: inside the compound by the fence and pitches, along the lanes
    trees = (("chestnut", -1745.0, 1700.0, 14.0), ("lime", -1737.0, 1745.0, 13.0),
             ("poplar", -1722.0, 1757.0, 19.0), ("chestnut", -1793.0, 1643.0, 12.0),
             ("lime", -1658.0, 1642.0, 12.0), ("chestnut", -1668.0, 1788.0, 13.0),
             ("poplar", -1682.0, 1797.0, 18.0))
    nom = {"chestnut": 15.4, "lime": 16.2, "poplar": 24.3}
    for (n, x, y, h) in trees:
        if R.in_lane(x, y, 2.0):
            continue
        yield "trees/" + n, x, y, _z(x, y, .06), 0.0, round(h / nom[n], 3)