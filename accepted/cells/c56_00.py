"""c56_00: courtyards of bl.194-198 (zh.k. Drewzhya 1, brick blocks 1967-87)
and the old village lane with houses, gardens and clothes lines south of them.
Worn soil paths from every block door to the street, a gravel lane through the
village, a small playground in the courtyard garden, benches, a substation.
Every path is clipped so no dirt touches asphalt and nothing lands in a
building or leaves the cell."""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, surfaces, rng
from ks import roads as R

SF = {}
PATH_W, LANE_W = 1.8, 2.2
PATH_DZ = .09                      # 3 cm over grass/yard (.06), never on asphalt


def _sf(cell):
    if cell not in SF:
        SF[cell] = surfaces(cell)
    return SF[cell]


def _cls(cell, x, y):
    for k, g in _sf(cell).items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _box(cell, margin=1.5):
    b = D.cells[cell]["bounds"]
    return b[0] + margin, b[1] + margin, b[2] - margin, b[3] - margin


def ok_spot(cell, x, y, kinds=("grass", "yard", "wood", "path_unpaved"), w=0.0):
    x0, y0, x1, y1 = _box(cell)
    return (x0 <= x <= x1 and y0 <= y <= y1 and _cls(cell, x, y) in kinds
            and not R.in_lane(x, y, w / 2 + .3))


def clip(cell, pts, kinds=("grass", "yard", "wood", "path_unpaved"), w=0.0):
    """Split a polyline into the stretches that stay clear of lanes, buildings
    and the cell border; sample every 40 cm."""
    out, run = [], []
    for i in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        n = max(2, int(math.dist((ax, ay), (bx, by)) / .4))
        for k in range(n + 1):
            t = k / n
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            if ok_spot(cell, x, y, kinds, w):
                run.append((x, y))
            elif len(run) >= 2:
                out.append(run); run = []
    if len(run) >= 2:
        out.append(run)
    return out


def path(m, cell, pts, w, mat="soil", color=None):
    for seg in clip(cell, pts, w=w):
        m.ribbon(mat, seg, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color=color)


def fence(m, ring, gate=None, h=.95):
    """Low wire fence: steel posts every ~2.5 m, two wires; the edge near `gate` stays open."""
    posts = []
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        k = max(1, int(L / 2.5))
        for j in range(k):
            t = j / k
            posts.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    for (x, y) in posts:
        zz = ground(x, y)
        m.tube("metal_dark", [(x, y, zz - .05), (x, y, zz + h)], .035, 4, "#6e7174")
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if gate and math.dist(mid, gate) < 2.4:
            continue
        for hgt in (.5, h):
            a = (p[0], p[1], ground(*p) + hgt); b = (q[0], q[1], ground(*q) + hgt)
            m.tube("metal_dark", [a, b], .012, 4, "#55585b")


def clothes(m, a, b):
    """Two poles and a wire between them."""
    for (x, y) in (a, b):
        m.tube("metal", [(x, y, ground(x, y) - .05), (x, y, ground(x, y) + 1.8)], .03, 4, "#8a8d90")
    m.tube("metal_dark", [(a[0], a[1], ground(*a) + 1.72), (b[0], b[1], ground(*b) + 1.72)], .008, 3, "#4c4f52")


def substation(m, x, y, rot=0.0):
    z = ground(x, y)
    r = math.radians(rot)
    m.box("concrete", (x, y, z + 1.1), (2.4, 1.5, 2.2), rot=rot, color="#b3aea2")
    m.box("metal_dark", (x, y, z + 2.28), (2.6, 1.7, .12), rot=rot, color="#5c5f63")
    dx, dy = -math.sin(r) * .78, math.cos(r) * .78
    m.box("metal", (x + dx, y + dy, z + .95), (1.0, .06, 1.7), rot=rot, color="#8a8f8c")


def door_pad(m, b, cell, reach=9.0):
    """A worn soil path from the door-side wall towards the street, stopped
    where the asphalt, a building or the cell border begins. The edge is chosen
    by how much open ground lies in front of it, so doors facing the road
    directly get no pad on the asphalt."""
    E = [e for e in b["edges"] if e.get("party", 0) < .5] or b["edges"]
    def open_run(e):
        i = e["i"]; ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
        nx, ny = dy / L, -dx / L
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        return sum(ok_spot(cell, mid[0] + nx * t, mid[1] + ny * t,
                           ("grass", "yard", "wood", "path_unpaved")) for t in range(2, 10))
    e = max(E, key=lambda e: (open_run(e), e.get("road_dist", 99) < 40))
    i = e["i"]; ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    nx, ny = dy / L, -dx / L                      # ring is ccw -> outward
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    path(m, cell, [(mid[0] + nx * .9, mid[1] + ny * .9),
                   (mid[0] + nx * reach, mid[1] + ny * reach)], PATH_W, mat="gravel", color="#c9bda6")


def build(cell, m, lod):
    r = rng(cell, "detail")
    # ---- worn paths from every door of the cell
    for b in D.buildings:
        if b["cell"] == cell and b.get("levels", 1) >= 1:
            door_pad(m, b, cell)
    # ---- the village lane: gravel through the open field between the houses
    path(m, cell, [(9492, -1430), (9488, -1438), (9484, -1446), (9482, -1456),
                   (9481, -1466), (9482, -1476), (9483, -1483)], LANE_W, "gravel")
    path(m, cell, [(9481, -1467), (9484, -1476), (9486, -1484)], 1.6, "gravel")   # into the yards
    path(m, cell, [(9508, -1434), (9510.5, -1442), (9510.5, -1450)], 1.6, "gravel")  # east gap
    # ---- courtyard garden: a loop to the playground corner
    path(m, cell, [(9432, -1580), (9444, -1576), (9452, -1570), (9458, -1562)], 1.2, mat="gravel", color="#c9bda6")
    if lod == 0:
        # two village gardens: wire fence + clothes line, south of bl. houses
        fence(m, [(9488, -1471), (9505, -1470), (9506, -1483), (9489, -1484)], gate=(9488.5, -1477))
        clothes(m, (9493, -1476), (9502, -1475))
        fence(m, [(9428, -1463), (9448, -1462), (9449, -1454), (9429, -1455)], gate=(9438, -1463))
        clothes(m, (9433, -1459), (9443, -1458))
        # sand pit in the courtyard garden
        if ok_spot(cell, 9452, -1570, ("grass", "yard", "wood", "playground")):
            cx, cy = 9452, -1570
            ring = [(cx + 2.6 * math.cos(a), cy + 2.2 * math.sin(a)) for a in
                    [i * math.pi / 5 for i in range(10)]]
            m.drape("sand", Polygon(ring), .08, 2)
        # transformer hut between bl.196 and bl.196A
        if ok_spot(cell, 9540, -1566, ("grass", "yard", "industrial")):
            substation(m, 9540, -1566, 20)


def place(cell):
    for (nm, x, y, rot) in [
        ("furniture/bench_iron", 9426, -1526, 200), ("furniture/bench_iron", 9449, -1486, 250),
        ("furniture/bench_iron", 9510, -1452, 20), ("furniture/bench_iron", 9483, -1441, 160),
        ("furniture/bench", 9403, -1498, 90), ("furniture/bench", 9440, -1576, 120),
        ("furniture/picnic_table", 9447, -1578, 30),
    ]:
        if ok_spot(cell, x, y, ("grass", "yard", "wood", "pavement", "path_paved", "playground"), .5):
            c = _cls(cell, x, y)
            yield nm, x, y, ground(x, y) + (.13 if c in ("pavement", "path_paved") else .06), rot, 1.0
    if ok_spot(cell, 9456, -1567, ("grass", "yard", "playground")) and ok_spot(cell, 9461, -1571, ("grass", "yard", "playground")):
        yield "furniture/swing", 9456, -1567, ground(9456, -1567) + .06, 20, 1.0
        yield "furniture/slide", 9461, -1571, ground(9461, -1571) + .06, 200, 1.0