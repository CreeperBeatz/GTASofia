"""c42_03: the business-park edge between the tower, the service hall and the parking lot.

Street life the generic modules leave empty: a barrier booth at the mapped parking
entrance, worn desire lines from the bus stop and the booth across the grass, and a
pair of benches + bin at the tower's plaza side. The hall and tower themselves are
left to the archetypes (the hall roof is switched to a shallow gable in the override).
The Synergy tower (w672403519, cell c43_03) straddles the cell border, so its mapped
Food Lab terrace and the INSAIT research-office door on the west face are built here.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, Wall, roads

BLOCK = ("carriageway", "pavement", "building", "parking", "playground", "steps", "tram_bed")
WALK = ("carriageway", "pavement", "building", "parking", "steps", "tram_bed")

HALL = "w224324410"
TOWER = "w505679378"
SYNERGY = "w672403519"


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0):
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _walkable(sf, x, y):
    return not any(sf.get(k) is not None and sf[k].covers(Point(x, y)) for k in WALK)


def _road_dir(cell, x, y):
    """direction (deg) of the nearest vehicle road at (x, y)"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "service") or len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd = d
            loc = shapely.line_locate_point(g, q)
            a = shapely.line_interpolate_point(g, max(0, loc - 2))
            b = shapely.line_interpolate_point(g, min(g.length, loc + 2))
            best = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    return best


def _toward_path(sf, x, y):
    g = sf.get("path_paved")
    if g is None:
        return None
    q = nearest_points(Point(x, y), g)[1]
    L = math.hypot(q.x - x, q.y - y)
    if L < 0.6:
        return None
    return math.degrees(math.atan2(q.y - y, q.x - x))


def _desire(m, sf, B, x, y, ang, r, width=0.9):
    """worn dirt ribbon walking out across the grass until it runs out"""
    pts = [(x, y)]
    a = math.radians(ang)
    for k in range(12):
        x += 1.3 * math.cos(a)
        y += 1.3 * math.sin(a)
        if not (B.bounds[0] + 1 <= x <= B.bounds[2] - 1 and B.bounds[1] + 1 <= y <= B.bounds[3] - 1):
            break
        if not _walkable(sf, x, y):
            break
        pts.append((x, y))
        a += math.radians(r.uniform(-12, 12))
    if len(pts) > 3:
        m.ribbon("soil", pts, width + r.uniform(-0.1, 0.25),
                 lambda xs, ys: ground(xs, ys) + 0.03, color="#a39377")


def _edge_frame(b, edge, at):
    """(x, y, outward normal deg) at 'at' metres along ring edge 'edge'"""
    R = b.ring
    p, q = R[edge], R[(edge + 1) % len(R)]
    L = math.dist(p, q)
    if L < 0.2:
        return None
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0])                       # ring is ccw -> n points out
    return p[0] + d[0] * at, p[1] + d[1] * at, math.degrees(math.atan2(n[1], n[0]))


def _poi_xy(b, kind, name=None):
    for p in (b.pois or []):
        if p["kind"] == kind and (name is None or (p.get("name") or "") == name):
            return _edge_frame(b, p["edge"], p["at"])
    return None


def _fits(B, x, y, nrm, mat):
    """True when the whole terrace footprint stays inside the cell with 1.5 m to spare"""
    ang = math.radians(nrm - 90)
    ta, ts = math.cos(ang), math.sin(ang)
    ca, sa = math.cos(math.radians(nrm)), math.sin(math.radians(nrm))
    for u in (-(mat[0] / 2 + 1.5), 0.0, mat[0] / 2 + 1.5):
        for v in (-0.6, 1.6, 3.0, 4.5):
            px, py = x + u * ta + v * ca, y + u * ts + v * sa
            if not (B.bounds[0] + 1.5 <= px <= B.bounds[2] - 1.5 and B.bounds[1] + 1.5 <= py <= B.bounds[3] - 1.5):
                return False
    return True


def _terrace(m, x, y, nrm, r, tables=3, mat=(7.0, 4.6)):
    """cafe terrace on the paved apron in front of a mapped cafe door"""
    z = float(ground(x, y))
    ang = nrm - 90.0                        # box x-axis along the wall
    ca, sa = math.cos(math.radians(nrm)), math.sin(math.radians(nrm))
    ta, ts = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def P(u, v):
        return (x + u * ta + v * ca, y + u * ts + v * sa)

    mx, my = P(0.0, mat[1] / 2 - 0.4)
    m.box("concrete", (mx, my, z + 0.05), (mat[0], mat[1], 0.1), rot=ang, color="#b7b1a5")
    for k, u in enumerate((-2.2, 0.0, 2.2)[:tables]):
        tx, ty = P(u, 2.3)
        tz = z + 0.05
        m.box("metal", (tx, ty, tz + 0.37), (0.1, 0.1, 0.74), rot=ang, color="#6d6a64")     # leg
        m.box("wood", (tx, ty, tz + 0.76), (0.78, 0.78, 0.05), rot=ang, color="#9c8a70")     # top
        for s in (-1, 1):
            cx, cy = P(u + 0.75 * s, 2.3)
            m.box("metal", (cx, cy, tz + 0.23), (0.4, 0.4, 0.05), rot=ang, color="#7c7870")  # seat
            m.box("metal", (cx - 0.19 * ta * s, cy - 0.19 * ts * s, tz + 0.45), (0.05, 0.4, 0.42), rot=ang, color="#7c7870")
        if k == tables // 2:                                                        # one parasol
            px, py = P(u, 2.9)
            m.tube("metal", [(px, py, tz), (px, py, tz + 2.45)], 0.035, color="#6d6a64")
            m.revolve("fabric", [(0.0, 2.6), (1.25, 2.15)], (px, py, tz), sides=8, color=r.choice(("#a86e4d", "#7d8a6f", "#a59a83")))
    for s in (-1, 1):                                                                # planters at the ends
        px, py = P(s * (mat[0] / 2 + 0.7), 1.6)
        m.box("concrete", (px, py, z + 0.28), (1.3, 1.3, 0.56), rot=ang, color="#9d968a")
        m.revolve("leaf", [(0.0, 0.5), (0.42, 0.66), (0.5, 0.95), (0.26, 1.2), (0.0, 1.28)], (px, py, z), sides=8, color="#5d6b48")


def _booth(m, sf, x, y, ang):
    """parking entrance: concrete pedestal, barrier arm, two bollards - beside the lane"""
    z = float(ground(x, y))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("concrete", (x, y, z + 0.5), (0.35, 0.35, 1.0), rot=ang, color="#b8b4aa")
    arm = 3.4
    for k in range(1, 9):
        if _blocked(sf, x + ca * arm * k / 8, y + sa * arm * k / 8):
            arm = arm * (k - 1) / 8
            break
    if arm > 1.0:
        m.box("metal", (x + ca * arm / 2, y + sa * arm / 2, z + 1.02), (arm, 0.1, 0.1), rot=ang, color="#d9d5cc")
        m.box("metal", (x + ca * (arm - 0.3), y + sa * (arm - 0.3), z + 1.02), (0.5, 0.11, 0.11), rot=ang, color="#b04a3a")
    for s in (-1.3, 1.3):
        bx, by = x - sa * s, y + ca * s
        if not _blocked(sf, bx, by, 0.2):
            m.tube("metal", [(bx, by, float(ground(bx, by)) - 0.1), (bx, by, float(ground(bx, by)) + 0.85)], 0.06, color="#8a8f93")


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    hall, tower = D.by_id[HALL], D.by_id[TOWER]

    # ---- the service hall: pilaster ribs on the long walls the band/weathering leaves flat
    R = hall.ring
    for e in (hall.edges or []):
        i = e["i"]
        L = e["len"]
        if L < 10 or e["party"] > 0.5:
            continue
        w = Wall(R[i], R[(i + 1) % len(R)], hall.z0, hall.z1)
        n = max(2, int(L // 8.0))
        for k in range(1, n):
            m.panel("concrete", w, k * L / n - 0.15, hall.zg - hall.z0 + 0.2, 0.3,
                    (hall.z1 - hall.z0) - 0.6, 0.07, "#9b978d")

    # ---- barrier booth at the mapped parking entrance, stood beside the lane
    for p in D.points.get("parking_entrance", ()):
        if p.get("cell") != cell:
            continue
        ang = _road_dir(cell, p["x"], p["y"])
        if ang is None:
            continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        bx = by = None
        for sgn in (1, -1):
            tx, ty = p["x"] - sa * sgn * 2.6, p["y"] + ca * sgn * 2.6
            if not _blocked(sf, tx, ty, 0.3):
                bx, by = tx, ty
                break
        if bx is None:
            continue
        _booth(m, sf, bx, by, ang)
        t = _toward_path(sf, p["x"], p["y"])
        if t is not None:
            _desire(m, sf, B, p["x"], p["y"], t, rng(p["x"], p["y"], "park_path"))

    # ---- worn lines: bus stop to the tower side, memorial to the path
    bus = [p for p in D.points.get("bus_stop", ()) if p.get("cell") == cell]
    for p in bus:
        t = _toward_path(sf, p["x"], p["y"])
        if t is not None and _walkable(sf, p["x"] + 2 * math.cos(math.radians(t)), p["y"] + 2 * math.sin(math.radians(t))):
            _desire(m, sf, B, p["x"], p["y"], t, rng(p["x"], p["y"], "bus_path"), width=0.7)
    mem = [p for p in D.points.get("memorial", ()) if p.get("cell") == cell]
    for p in mem:
        t = _toward_path(sf, p["x"], p["y"])
        if t is not None:
            _desire(m, sf, B, p["x"], p["y"], t, rng(p["x"], p["y"], "mem_path"), width=0.7)

    # ---- the Synergy tower straddles the cell border: its mapped Food Lab terrace and the
    # INSAIT research-office door on the west face stand here (c43_03 clips them out)
    syn = D.by_id[SYNERGY]
    f = _poi_xy(syn, "amenity=restaurant")
    if f:
        x, y, nrm = f
        ca, sa = math.cos(math.radians(nrm)), math.sin(math.radians(nrm))
        x, y = x + ca * 0.4, y + sa * 0.4
        if _fits(B, x, y, nrm, (7.0, 4.6)):
            _terrace(m, x, y, nrm, rng(SYNERGY, "terrace_rest"))
            t = _toward_path(sf, x, y)
            if t is not None:
                _desire(m, sf, B, x + ca * 3.0, y + sa * 3.0, t, rng(SYNERGY, "path_rest"))
    ins = _poi_xy(syn, "office=research")
    if ins and B.bounds[0] + 1.2 <= ins[0] <= B.bounds[2] - 1.2 and B.bounds[1] + 1.2 <= ins[1] <= B.bounds[3] - 1.2:
        x, y, nrm = ins
        e = [p for p in syn.pois if p["kind"] == "office=research"][0]["edge"]
        at = [p for p in syn.pois if p["kind"] == "office=research"][0]["at"]
        w = Wall(syn.ring[e], syn.ring[(e + 1) % len(syn.ring)], syn.z0, syn.z1)
        vg = syn.zg - syn.z0
        m.panel("glass", w, at - 1.3, vg, 2.6, 2.7, 0.07, "#33424c")
        m.panel("metal", w, at - 1.45, vg, 0.15, 2.85, 0.08, "#5a5e63")
        m.panel("metal", w, at + 1.3, vg, 0.15, 2.85, 0.08, "#5a5e63")


def place(cell):
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    tower = D.by_id[TOWER]
    z = lambda x, y: float(ground(x, y)) + 0.06

    def ok(x, y):
        return (B.bounds[0] + 1.5 <= x <= B.bounds[2] - 1.5 and B.bounds[1] + 1.5 <= y <= B.bounds[3] - 1.5
                and not _blocked(sf, x, y) and not roads.in_lane(x, y, .25))

    # two benches on the tower's plaza side, facing the parking lot
    e = max((e for e in tower.edges if e["party"] < .5), key=lambda e: e["len"])
    R = tower.ring
    p, q = R[e["i"]], R[(e["i"] + 1) % len(R)]
    L = math.dist(p, q)
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0])
    nrm = math.degrees(math.atan2(n[1], n[0]))
    for s in (-2.5, 2.5):
        bx = p[0] + d[0] * L / 2 + d[0] * s + n[0] * 4.5
        by = p[1] + d[1] * L / 2 + d[1] * s + n[1] * 4.5
        if ok(bx, by):
            yield "furniture/bench", bx, by, z(bx, by), nrm + 180, 1.0
    for p in D.points.get("parking_entrance", ()):
        if p.get("cell") != cell:
            continue
        bx, by = p["x"] + 1.8, p["y"] + 1.8
        if ok(bx, by):
            yield "furniture/bin_steel", bx, by, z(bx, by), 0, 1.0

    # Food Lab terrace on the Synergy west face: benches facing the tables, bin at the door
    syn = D.by_id[SYNERGY]
    f = _poi_xy(syn, "amenity=restaurant")
    if f:
        x, y, nrm = f
        a = math.radians(nrm - 90)
        for s in (-1, 1):
            bx = x + math.cos(a) * s * 4.6 + math.cos(math.radians(nrm)) * 2.2
            by = y + math.sin(a) * s * 4.6 + math.sin(math.radians(nrm)) * 2.2
            if ok(bx, by):
                yield "furniture/bench", bx, by, z(bx, by), nrm + 180, 1.0
        bx = x + math.cos(math.radians(nrm)) * 1.6 - math.cos(a) * 3.4
        by = y + math.sin(math.radians(nrm)) * 1.6 - math.sin(a) * 3.4
        if ok(bx, by):
            yield "furniture/bin_steel", bx, by, z(bx, by), 0, 1.0