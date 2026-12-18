"""c00_18 — the village side of Diagito: low houses with gardens on 308-ма, 309-та,
Венци Такев, Баня, Книжовник and the service lanes. What the generic modules leave
empty, this fills:
  * a gravel footpath through the roadside wood west of Баня, with benches and a bin,
  * the church forecourt (paving, flower beds, bench) and a dirt link to the service lane,
  * a footpath with benches and a picnic table in the north garden,
  * a paved forecourt for the social centre,
  * gravel aprons in front of the garages and sheds on the service lanes,
  * clothes lines and shrub clumps in the yards, worn grass in the wood.
Sizes in metres; everything deterministic (rng seeded from the cell name).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c00_18"
GRAVEL_DZ = 0.105        # footpaths and garage aprons above terrain (grass/yard lie at .06/.08)
PAVE_DZ = 0.125          # church and social-centre forecourts, just under the pavement .13
PATH_W = 1.7             # main footpath width
BRANCH_W = 1.4           # branch and church link width

# footpaths, drawn to pass between the mapped trees
PARK_A = LineString([(-1722.5, 2141.0), (-1731.0, 2145.0), (-1741.0, 2147.0),
                     (-1746.0, 2158.0), (-1752.0, 2168.0), (-1758.0, 2164.0), (-1762.5, 2163.5)])
PARK_B = LineString([(-1741.0, 2147.0), (-1744.0, 2136.0), (-1748.0, 2124.0), (-1748.5, 2122.0)])
CHURCH_LINK = LineString([(-1766.0, 2160.0), (-1769.0, 2152.0), (-1770.5, 2149.5)])
GARDEN_PATH = LineString([(-1666.0, 2161.0), (-1657.0, 2164.0), (-1648.0, 2169.0), (-1642.0, 2183.0)])

CHURCH_YARD = Point(-1766.5, 2162.0).buffer(4.3, quad_segs=10)      # paved forecourt south of the church
SOC_EDGE = LineString([(-1748.22, 2166.89), (-1735.68, 2170.43)])   # south face of the social centre
BLOOM = ["#9a5a48", "#b99a55", "#cfc9bd", "#7d6a80", "#6f7d4a", "#8d9a58"]     # muted flower-bed colours
CLOTH = ["#e8e4da", "#b9c3c9", "#c9b896", "#a8b0bc", "#d3c7b2"]


def _blob(cx, cy, r, rr, n=10, wob=.45):
    """One wobbly patch, like the worn-grass blobs of ground/areas."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rad = np.array([r * (1 + rr.uniform(-wob, wob)) for _ in range(n)])
    return shapely.Polygon(np.column_stack([cx + rad * np.cos(a), cy + rad * np.sin(a)]))


def _site(cell):
    sf = surfaces(cell)
    cb = cell_box(cell)
    cut = unary_union([sf[k] for k in ("building", "carriageway") if k in sf and sf[k] is not None])
    return sf, cb, cut


def _clip(g, cb, cut):
    if g is None or g.is_empty:
        return None
    g = g.intersection(cb).difference(cut)
    return g if not g.is_empty else None


def _path(g, w, cb, cut):
    return _clip(g.buffer(w / 2, cap_style=2, join_style=2), cb, cut)


# =====================================================================
#  geometry
# =====================================================================
def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "c18")
    sf, cb, cut = _site(cell)
    step = 4 if lod == 0 else 8

    # ---- one gravel network: park paths, church link, garden path, garage aprons
    grav = [_path(PARK_A, PATH_W, cb, cut), _path(PARK_B, BRANCH_W, cb, cut),
            _path(CHURCH_LINK, BRANCH_W, cb, cut), _path(GARDEN_PATH, PATH_W, cb, cut)]
    for g in _aprons(sf, cb, cut, r):
        grav.append(g)
    grav = [g for g in grav if g is not None]
    if grav:
        m.drape("gravel", unary_union(grav), GRAVEL_DZ, step)

    # ---- paved forecourts
    for g in (_clip(CHURCH_YARD, cb, cut), _clip(SOC_EDGE.buffer(2.4, cap_style=2), cb, cut)):
        if g is not None:
            m.drape("paving", g, PAVE_DZ, step)

    if lod:
        return

    # ---- flower beds against the church wall
    for (bx, by) in ((-1769.6, 2163.6), (-1763.6, 2164.9)):
        bed = _clip(Point(bx, by).buffer(1.05, quad_segs=8), cb, cut)
        if bed is None:
            continue
        m.drape("soil", bed, GRAVEL_DZ + .02, 2)
        x0, y0, x1, y1 = bed.bounds
        for _ in range(int(bed.area * 4)):
            fx, fy = r.uniform(x0, x1), r.uniform(y0, y1)
            if not bed.contains(Point(fx, fy)):
                continue
            z = ground(fx, fy) + GRAVEL_DZ + .02
            _clump(m, fx, fy, z, r.uniform(.15, .28), r.uniform(.18, .32), r.choice(BLOOM))

    # ---- worn grass and shrubs in the roadside wood
    wood = sf.get("wood")
    if wood is not None:
        for _ in range(6):
            c = wood.representative_point()
            p = _clip(_blob(c.x + r.uniform(-24, 14), c.y + r.uniform(-30, 30),
                            r.uniform(2.5, 5), r), cb, cut)
            if p is not None and p.area > 12:
                m.drape("grass_dry", p, .085, 4, r.choice(["#c4dddf", "#b7d2cc"]))
        polys = list(wood.geoms) if wood.geom_type == "MultiPolygon" else [wood]
        for _ in range(16):
            q = r.choice(polys).exterior.interpolate(r.random(), normalized=True)
            x, y = q.x, q.y
            if not cb.buffer(-.5).covers(Point(x, y)) or R.in_lane(x, y, 1.2):
                continue
            x += r.uniform(-1.5, 1.5); y += r.uniform(-1.5, 1.5)
            if not cb.buffer(-.5).covers(Point(x, y)) or R.in_lane(x, y, 1.2):
                continue
            _bush(m, x, y, r)

    # ---- shrubs along the garden's south edge
    garden = _garden(cell)
    if garden is not None:
        garden = garden.intersection(cb)
        for _ in range(9):
            q = garden.exterior.interpolate(r.random() * .38, normalized=True)
            x, y = q.x, q.y
            if not cb.buffer(-.5).covers(Point(x, y)) or R.in_lane(x, y, 1.2) or cut is not None and cut.contains(Point(x, y)):
                continue
            _bush(m, x, y, r)

    # ---- clothes lines in the yards
    for (x, y, ang) in _lines(sf, cb, cut, r):
        _clothesline(m, x, y, ang, r)


def _garden(cell):
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=garden":
            return shapely.Polygon(a["ring"])
    return None


def _aprons(sf, cb, cut, r):
    """Gravel pads in front of the garages and sheds that face a lane."""
    out = []
    for b in D.buildings:
        if b.cell != CELL or b.kind not in ("garage", "shed") and not (b.kind == "yes" and b.area < 46 and b.height < 3.1):
            continue
        bx, by = b.centre
        best = None
        for road in D.in_cell("roads", CELL):
            g = LineString(road["pts"])
            d = g.distance(Point(bx, by))
            if best is None or d < best[0]:
                q = nearest_points(Point(bx, by), g)[1]
                best = (d, q.x, q.y)
        if best is None or best[0] > 30:
            continue
        d, qx, qy = best
        ux, uy = (qx - bx), (qy - by)
        n = math.hypot(ux, uy)
        if n < 1e-6:
            continue
        ux, uy = ux / n, uy / n
        # pad centre: partway between the building and the lane
        cx, cy = bx + ux * (n * .55 + 1.6), by + uy * (n * .55 + 1.6)
        pad = Point(cx, cy).buffer(2.6, quad_segs=4).intersection(
            shapely.box(cx - 3.4, cy - 3.4, cx + 3.4, cy + 3.4))
        g = _clip(pad, cb, cut)
        if g is not None and g.area > 6:
            out.append(g)
    return out


def _lines(sf, cb, cut, r):
    """Clothes-line spots: inside yard surfaces, clear of buildings, roads and each other."""
    yard = sf.get("yard")
    if yard is None:
        return []
    cand = []
    x0, y0, x1, y1 = yard.bounds
    for gx in np.arange(x0 + 3, x1 - 3, 5.0):
        for gy in np.arange(y0 + 3, y1 - 3, 5.0):
            x, y = gx + r.uniform(-1.5, 1.5), gy + r.uniform(-1.5, 1.5)
            p = Point(x, y)
            if not yard.contains(p) or (cut is not None and cut.distance(p) < 2.6):
                continue
            if R.in_lane(x, y, 1.5):
                continue
            cand.append((x, y, r.uniform(0, 180)))
    r.shuffle(cand)
    out = []
    for c in cand:
        if all(math.dist(c[:2], o[:2]) > 14 for o in out):
            out.append(c)
        if len(out) >= 6:
            break
    return out


def _clump(m, x, y, z, w, h, color):
    """Two crossed quads: one flower clump (as in ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.quad("plastic", (x - ca, y - sa, z), (x + ca, y + sa, z),
               (x + ca, y + sa, z + h), (x - ca, y - sa, z + h), color)


def _bush(m, x, y, r):
    """One shrub: two crossed hedge cards, low."""
    z = ground(x, y) + .05
    w, h = r.uniform(.8, 1.3), r.uniform(.55, .95)
    tint = r.choice(["#cdd8b8", "#c2cfae", "#d5dcc2"])
    for rot in (r.uniform(0, math.pi), r.uniform(0, math.pi)):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.quad("hedge", (x - ca, y - sa, z), (x + ca, y + sa, z),
               (x + ca, y + sa, z + h), (x - ca, y - sa, z + h), tint,
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _clothesline(m, x, y, ang, r):
    """Two wooden posts, a wire and a few hanging cloths."""
    z = ground(x, y) + .07
    a = math.radians(ang)
    dx, dy = math.cos(a), math.sin(a)
    L = r.uniform(3.6, 4.6)
    for s in (-1, 1):                                  # no post may stand in a traffic lane
        px, py = x + dx * L / 2 * s, y + dy * L / 2 * s
        if R.in_lane(px, py, .6):
            return
    for s in (-1, 1):
        px, py = x + dx * L / 2 * s, y + dy * L / 2 * s
        m.box("wood", (px, py, z + 1.0), (.08, .08, 2.0), ang, r.choice(["#7a6248", "#8a7458", "#6e5a42"]))
    m.box("metal_dark", (x, y, z + 1.92), (L, .025, .025), ang, "#4a4640")
    for k in range(r.randint(2, 4)):
        t = (k + .5) / 3.5 - .21
        cx, cy = x + dx * L * t, y + dy * L * t
        w, h = r.uniform(.55, .8), r.uniform(.7, 1.0)
        ex, ey = -dy * w / 2, dx * w / 2
        m.quad("fabric", (cx - ex, cy - ey, z + 1.88), (cx + ex, cy + ey, z + 1.88),
               (cx + ex + dx * .06, cy + ey + dy * .06, z + 1.88 - h),
               (cx - ex + dx * .06, cy - ey + dy * .06, z + 1.88 - h),
               r.choice(CLOTH))


# =====================================================================
#  props
# =====================================================================
def _z(x, y, dz=.11):
    return float(ground(x, y)) + dz


def place(cell):
    # park by Баня: benches beside the footpath, a bin at the bend
    yield "furniture/bench_iron", -1736.0, 2143.8, _z(-1736.0, 2143.8), 75.0, 1.0
    yield "furniture/bench", -1750.1, 2166.6, _z(-1750.1, 2166.6), 145.0, 0.96
    yield "furniture/bench_iron", -1746.0, 2126.8, _z(-1746.0, 2126.8), -126.0, 1.0
    yield "furniture/bin_steel", -1753.0, 2165.8, _z(-1753.0, 2165.8, .06), 30.0, 1.0
    # church forecourt
    yield "furniture/bench", -1765.0, 2161.4, _z(-1765.0, 2161.4, .13), -15.0, 0.95
    yield "furniture/bin_steel", -1768.9, 2160.4, _z(-1768.9, 2160.4, .13), 210.0, 1.0
    # north garden
    yield "furniture/bench", -1655.3, 2166.0, _z(-1655.3, 2166.0), -130.0, 1.0
    yield "furniture/bench_iron", -1646.2, 2172.2, _z(-1646.2, 2172.2), 68.0, 0.95
    yield "furniture/picnic_table", -1660.5, 2168.5, _z(-1660.5, 2168.5, .06), 25.0, 1.0
    yield "furniture/bin_steel", -1651.5, 2162.0, _z(-1651.5, 2162.0, .06), 120.0, 1.0
    # social centre forecourt
    yield "furniture/bench", -1743.0, 2167.4, _z(-1743.0, 2167.4, .13), -90.0, 1.0
    yield "furniture/bin_steel", -1739.3, 2168.6, _z(-1739.3, 2168.6, .13), 0.0, 1.0
    # street: an electric cabinet and a hydrant where the lanes bend
    for (x, y, rot) in ((-1712.2, 2039.7, 200.0), (-1665.4, 2050.5, 20.0)):
        if not R.in_lane(x, y, .4):
            yield "furniture/cabinet", x, y, _z(x, y, .08), rot, 1.0
    if not R.in_lane(-1699.5, 2039.0, .4):
        yield "furniture/hydrant", -1699.5, 2039.0, _z(-1699.5, 2039.0, .06), 45.0, 1.0