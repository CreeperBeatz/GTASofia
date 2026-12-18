"""c17_29 — the tram-depot yard (СПА ТРЛ): workshop halls, the long garage row, two small
substations, a repair shop at the south gate. No houses, no benches for lounging — the
"streets" here are worn gravel between the halls, a tube-post fence around each
substation, a row of oil drums by the workshop and a couple of waste containers.

What the generic modules leave empty: the gravel tracks the depot staff actually walk,
the fenced substations, the drums, the aprons in front of the south-gate shop. Nothing
stands in a traffic lane, nothing inside a building, everything sits on ground(x, y).
"""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng
from ks import roads as R

# ---------------------------------------------------------------- helpers (copied, standalone)

def _cell_box(cell):
    return box(*D.cells[cell]["bounds"])


def _lane(cell, pad=.3):
    """Traffic lanes + tram beds + building footprints near the cell: places my geometry must not stand in."""
    near = _cell_box(cell).buffer(40)
    parts = []
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        g = R.line(r)
        if g.intersects(near):
            parts.append(g.buffer(r["width"] / 2 + pad, cap_style=2))
    for r in D.in_cell("roads", cell):
        if r["kind"].startswith("rail") and len(r["pts"]) > 1:
            parts.append(R.line(r).buffer(r.get("width", 3) / 2 + pad, cap_style=2))
    hs = [b.poly() for b in D.buildings if b.poly().intersects(near)]
    return shapely.union_all(parts + hs) if parts else None


def _keep(g, avoid):
    if avoid is None:
        return g
    return g.difference(avoid)


def _path(m, cell, avoid, pts, w, dz=.10, mat="gravel", color=None):
    # clipped at bounds+1 so nothing crosses the ±2 m rule
    g = _keep(LineString(pts).buffer(w / 2, cap_style=2, join_style=2), avoid)
    g = g.intersection(_cell_box(cell).buffer(1.0))
    if g.is_empty:
        return
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        if q.area > .5:
            m.drape(mat, q, dz, 4.0, color)


def _dz_on(cell, x, y):
    """Height of the surface a prop stands on (pavement .13, industrial .04, grass .06)."""
    from ks import surfaces
    try:
        sf = surfaces(cell)
    except Exception:
        return .06
    p = Point(x, y)
    for k, d in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                 ("grass", .06), ("wood", .06), ("pitch", .06), ("playground", .06),
                 ("flowerbed", .06), ("yard", .06), ("bare", .04), ("industrial", .04),
                 ("parking", .0)):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return d
    return .06


def _fence(m, poly, h=1.8):
    """Tube-post fence around a small polygon: steel posts every ~2.6 m, three dark rails."""
    ring = list(poly.exterior.coords)[:-1]
    n_side = len(ring)
    posts = []
    for i in range(n_side):
        p, q = ring[i], ring[(i + 1) % n_side]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, math.ceil(L / 2.6))
        for k in range(n):
            t = k / n
            posts.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    for x, y in posts:
        z = ground(x, y)
        m.tube("metal_dark", [(x, y, z - .05), (x, y, z + h)], .026, sides=5, color="#5b5f63")
    for i in range(n_side):
        p, q = ring[i], ring[(i + 1) % n_side]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, math.ceil(L / 2.6))
        for zr, rr in ((.42, .014), (.95, .014), (1.5, .018)):
            pts = []
            for k in range(n + 1):
                t = k / n
                x = p[0] + (q[0] - p[0]) * t
                y = p[1] + (q[1] - p[1]) * t
                pts.append((x, y, ground(x, y) + zr))
            m.tube("metal_dark", pts, rr, sides=4, color="#4e5256")


def _drum(m, x, y, r=.29, h=.88, color="#7d5238"):
    """One steel oil drum, rusty: body tube, rim tube, dusty lid."""
    g = ground(x, y)
    m.tube("metal", [(x, y, g - .02), (x, y, g + h)], r, sides=7, color=color)
    m.tube("metal_dark", [(x, y, g + h - .05), (x, y, g + h + .01)], r + .012, sides=7)
    m.polygon("metal", [(x + r * .92 * math.cos(a), y + r * .92 * math.sin(a))
                        for a in [i * math.tau / 7 for i in range(7)]], g + h + .005, color="#8a6a4a")


# ---------------------------------------------------------------- the cell

def build(cell, m, lod):
    if lod > 0:
        return
    avoid = _lane(cell)
    r = rng(cell, "depot")

    # ---- main gravel track north–south along the east side of the workshop halls
    _path(m, cell, avoid, [(1688, 4292), (1694, 4312), (1690, 4330), (1685, 4344), (1686, 4356)], 2.2)
    # worn branch west to the garage row, passing between the two substations
    _path(m, cell, avoid, [(1685, 4344), (1672, 4338), (1658, 4338), (1645, 4344), (1636, 4352), (1626, 4357)], 1.6)
    # spur back east along the workshop fronts
    _path(m, cell, avoid, [(1690, 4330), (1697, 4327), (1700, 4322)], 1.4)

    # ---- south gate: the repair shop and its little garage, dirt between them
    _path(m, cell, avoid, [(1698, 4208), (1688, 4206), (1679, 4205)], 1.6, mat="soil")
    # short dirt from the gate towards the workshop entrance
    _path(m, cell, avoid, [(1698, 4208), (1694, 4222), (1690, 4238)], 1.6, mat="soil")

    # ---- fenced substations (tube posts + rails, no gate — nobody walks in)
    for bid in ("m2163224332", "m2172024391"):
        b = D.by_id[bid]
        f = shapely.Polygon(b.ring).buffer(1.3, join_style=2)
        _fence(m, f.intersection(_cell_box(cell).buffer(1.5)), h=1.75)

    # ---- a row of oil drums by the workshop's east wall, one on its side
    dx, dy = 1697.0, 4324.0
    for i in range(4):
        x = dx + .75 * (i % 2) + .12 * r.random()
        y = dy - 1.6 * i + .3 * r.random()
        if not avoid.contains(Point(x, y)):
            _drum(m, x, y, color=("#7d5238", "#6e4630", "#8a5a3a", "#75503a")[i % 4])
    _drum(m, dx + 1.1, dy - 6.6, color="#6e4630")

    # ---- pallet / debris corner behind the south garage: two stacked wooden crates
    px, py = 1683.0, 4200.5
    if not avoid.contains(Point(px, py)):
        gz = ground(px, py)
        m.prism("wood", [(px, py), (px + 1.0, py), (px + 1.0, py + .8), (px, py + .8)], gz + .02, gz + .62)
        m.prism("wood", [(px + .08, py + .06), (px + .92, py + .06), (px + .92, py + .74), (px + .08, py + .74)],
                gz + .62, gz + 1.14, color="#8f7452")


def place(cell):
    avoid = _lane(cell, pad=.4)
    blds = shapely.union_all([b.poly().buffer(.3) for b in D.buildings
                              if b.poly().intersects(_cell_box(cell).buffer(30))])
    shapely.prepare(avoid)
    shapely.prepare(blds)

    def ok(x, y):
        p = Point(x, y)
        return not (avoid.contains(p) or blds.contains(p))

    # name, x, y, rotation — a working yard gets containers, not garden benches
    items = [
        ("furniture/bin_steel", 1688, 4300, 0),
        ("furniture/bin_steel", 1670, 4353, 346),
        ("furniture/container", 1668, 4357, 346),
        ("furniture/container_green", 1655, 4346, 346),
        ("furniture/trashbag", 1689, 4301, 0),
        ("furniture/trashbag", 1671.5, 4354.5, 0),
    ]
    for name, x, y, rot in items:
        if not ok(x, y):
            continue
        yield name, x, y, ground(x, y) + _dz_on(cell, x, y), rot, 1.0