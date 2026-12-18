"""c00_42 - Obelya 1 old village (Krasno Selo, Sofia), west of 25-ta street.

Single-storey/two-storey houses of 1945-2000 with gardens, rows of family garages,
shed barns, two corner shops, and at the north-west a fenced construction plot.
The district's west boundary here is the old military ground (Бивша казарма на
Строителни войски, landuse=military): a concrete-post fence with a gap where the
gravel service road enters the base.

Details added here (build, lod 0): worn dirt paths from every house door to the
street, the construction-site hoarding with soil heaps and a site container, and
the military fence with its gate gap. place(): a few benches on 25-ta, bins by the
shops, a waste container by the garage row.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng

# ---- constants ---------------------------------------------------------------
PATH_W = 1.5              # worn garden path, metres
FENCE_X = -1604.7         # military-ground fence line (from the landuse ring)
FENCE_Y = 6893.4          # its corner, turning east
GATE_Y0, GATE_Y1 = 6823.0, 6831.5     # service-road gap in the west fence
POST_STEP = 3.0
HOUSE_KINDS = ("house", "detached", "semidetached_house", "bungalow", "apartments", "yes", "residential")


def _paths(cell, m):
    """Worn dirt path from the street-facing side of each house to the nearest road."""
    roads = [LineString([p[:2] for p in r["pts"]]) for r in D.roads
             if r["kind"] in ("residential", "service", "footway", "path")]
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in HOUSE_KINDS or b["area"] < 50:
            continue
        poly = Polygon(b["ring"])
        c = poly.centroid
        best, bq = None, None
        for rl in roads:
            q = rl.interpolate(rl.project(c))
            d = c.distance(q)
            if best is None or d < best:
                best, bq = d, q
        if best is None or not (2.5 < best < 30):
            continue
        # door point: where the centroid->road line leaves the building
        cut = LineString([(c.x, c.y), (bq.x, bq.y)]).intersection(poly.boundary)
        if cut.is_empty:
            continue
        pts = list(getattr(cut, "geoms", [cut]))
        door = min((g.coords[0] for g in pts if hasattr(g, "coords")),
                   key=lambda p: math.hypot(p[0] - bq.x, p[1] - bq.y))
        L = math.hypot(bq.x - door[0], bq.y - door[1])
        if L < 2.0:
            continue
        ux, uy = (bq.x - door[0]) / L, (bq.y - door[1]) / L
        nx, ny = -uy, ux
        hw = PATH_W / 2
        r = rng(b["id"], "path")
        strip = Polygon([(door[0] + nx * hw, door[1] + ny * hw),
                         (bq.x + ux * 1.2 + nx * hw, bq.y + uy * 1.2 + ny * hw),
                         (bq.x + ux * 1.2 - nx * hw, bq.y + uy * 1.2 - ny * hw),
                         (door[0] - nx * hw, door[1] - ny * hw)])
        if not shapely.is_valid(strip):
            continue
        strip = strip.intersection(SBox(-1800, 6800, -1600, 7000))   # keep inside the cell
        if strip.is_empty or strip.area < 1.0:
            continue
        m.drape("soil", strip, 0.035, step=1.2)


def _post_rail(m, x0, y0, x1, y1, post_h=2.4, kick=True):
    """Concrete-post fence with three steel rails and a low sheet kick-plate."""
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, round(L / POST_STEP))
    for i in range(n + 1):
        t = i / n
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = ground(px, py)
        m.box("concrete", (px, py, z + post_h / 2 - 0.25), (0.14, 0.14, post_h))
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
        bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
        za, zb = ground(ax, ay), ground(bx, by)
        zm = (za + zb) / 2
        seg = math.hypot(bx - ax, by - ay)
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        for vz in (0.5, 1.2, 1.9):
            m.box("metal_dark", (cx, cy, zm + vz), (seg, 0.05, 0.07), rot=ang, color="#4b5350")
        if kick:
            m.box("metal", (cx, cy, zm + 0.38), (seg, 0.04, 0.55), rot=ang, color="#7e868c")


def _military_fence(cell, m):
    """Fence along the military-ground boundary that crosses this cell."""
    if cell == "c00_42":
        _post_rail(m, FENCE_X, 6800.0, FENCE_X, GATE_Y0)
        _post_rail(m, FENCE_X, GATE_Y1, FENCE_X, FENCE_Y)
        _post_rail(m, FENCE_X, FENCE_Y + 0.1, -1600.0, FENCE_Y + 0.1)
    else:  # c01_42 lives in its own file; kept here only so nothing is missed
        pass


def _construction(cell, m):
    """Hoarding, soil heaps and a site container on the landuse=construction plot."""
    a = next((a for a in D.in_cell("areas", cell)
              if a.get("kind") == "landuse=construction"
              or (a.get("tags") or {}).get("landuse") == "construction"), None)
    if a is None:
        return
    plot = Polygon(a["ring"]).intersection(SBox(-1800, 6800, -1600, 7000))
    if plot.is_empty:
        return
    ring = list(plot.exterior.coords)
    for i in range(len(ring) - 1):
        x0, y0 = ring[i]; x1, y1 = ring[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.6:
            continue
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if -1763 < mx < -1751.5 and my < 6979.5:
            continue                          # the site gate on the south edge
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        n = max(1, round(L / 2.5))
        for k in range(n):                    # hoarding boards, 2.2 m, dusty steel
            t = (k + 0.5) / n
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            col = ("#6e7a84", "#79858d", "#8b949a", "#7d7466")[int(rng(px, py, "hoard").random() * 4)]
            m.box("metal", (px, py, ground(px, py) + 1.0), (L / n - 0.06, 0.05, 2.1), rot=ang, color=col)
            m.box("metal_dark", (px, py, ground(px, py) + 1.1), (0.07, 0.09, 2.25), rot=ang, color="#4c5459")
    r = rng("a42_construction", "site")
    for _ in range(3):                        # soil heaps inside the plot
        p = plot.representative_point()
        gx = r.uniform(plot.bounds[0] + 4, plot.bounds[2] - 4)
        gy = r.uniform(plot.bounds[1] + 4, min(plot.bounds[3], 6996) - 4)
        gp = Point(gx, gy)
        if not plot.contains(gp):
            continue
        rad = r.uniform(2.2, 3.6); h = r.uniform(1.0, 1.7)
        m.revolve("soil", [(rad, 0.0), (rad * 0.55, h * 0.7), (0.06, h)], (gx, gy, ground(gx, gy)), sides=10)
    # site container near the west edge of the plot, angled with the site
    cx, cy = -1762.0, 6991.0
    if plot.contains(Point(cx, cy)):
        z = ground(cx, cy)
        m.box("metal", (cx, cy, z + 1.3), (6.0, 2.4, 2.6), rot=55, color="#57685c")
        m.box("metal_dark", (cx, cy, z + 2.63), (6.1, 2.5, 0.08), rot=55, color="#4c5459")


def build(cell, m, lod):
    if lod != 0:
        return
    _paths(cell, m)
    _military_fence(cell, m)
    _construction(cell, m)


def place(cell):
    """A handful of things the data has no points for (no benches/bins mapped here)."""
    z = lambda x, y: ground(x, y) + 0.05
    # benches on 25-ta street, east kerb, facing the road (west)
    for i, y in enumerate((6874.0, 6906.0, 6938.0)):
        yield "furniture/bench", -1660.9, y, z(-1660.9, y), 180.0 + (i - 1) * 3, 1.0
    # bins by the two shops
    for x, y in ((-1668.9, 6943.2), (-1654.5, 6806.5)):
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    # waste container at the east end of the garage row, off the service road
    yield "furniture/container_green", -1620.5, 6822.3, z(-1620.5, 6822.3), 0.0, 1.0
    # two refuse bags beside it
    for dx, dy in ((1.7, 0.4), (2.2, -0.5)):
        yield "furniture/trashbag", -1620.5 + dx, 6822.3 + dy, z(-1620.5 + dx, 6822.3 + dy), 0.0, 1.0
    # hydrant at the corner of 25-ta and the service road
    yield "furniture/hydrant", -1663.0, 6822.0, z(-1663.0, 6822.0), 0.0, 1.0