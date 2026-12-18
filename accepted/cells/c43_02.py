"""c43_02: the NAP office / Инкубатор complex on the Мургаш side of the office park.

The map carries the complex twice (w363479361 outline swallows w505679369), so every
wall of the zigzag wing and the long north-east facade reads as a party wall and the
office module leaves them blank. What this cell adds:
  - joint ribs + a plinth band on those blank walls, so 130 m of plaster is not flat;
  - the mapped "The Venue" door on the north-east facade: glass door, canopy, worn path;
  - the mapped cafe terrace on the zigzag south-east face: mat, tables, parasols;
  - the two mapped vending machines and a stone basin on the mapped fountain area;
  - worn desire lines from the doors and machines to the paved paths.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, Wall, roads

BLOCK = ("carriageway", "pavement", "building", "parking", "playground", "steps", "tram_bed")
WALK = ("carriageway", "pavement", "building", "parking", "steps", "tram_bed")

NAP = "w363479361"
INK = "w505679369"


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
    """worn dirt ribbon walking out of the door across the grass until it runs out"""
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


def _plinth_band(m, w, u0, u1, p, q, Le, z0, color):
    """plinth band that follows the ground: flat chunks <=4 m, bottom buried 0.5 m, top 1.05 m up"""
    nch = max(1, int(math.ceil((u1 - u0) / 4.0)))
    for k in range(nch):
        a = u0 + (u1 - u0) * k / nch
        bq = u0 + (u1 - u0) * (k + 1) / nch
        t = ((a + bq) / 2) / Le
        g = float(ground(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        m.panel("concrete", w, a, g - z0 - 0.5, bq - a, 1.55, 0.05, color)


def _relief(m, b, bounds, party_only=True, step=6.0, skip=None, rib="#b5afa1", plinth="#918d84"):
    """joint ribs + plinth on the blank (party) walls the office module leaves flat.
    Outlines are not clipped per cell, so every panel run is cut back to the cell
    (bounds) - the south and east walls of this complex hang over into the neighbours.
    skip: {edge index: [u metres]} - door bays that must stay clear of ribs."""
    skip = skip or {}
    R = b.ring
    vg = b.zg - b.z0
    hh = (b.z1 - b.z0) - 0.9
    x0, y0, x1, y1 = bounds[0] + 1.2, bounds[1] + 1.2, bounds[2] - 1.2, bounds[3] - 1.2
    for e in (b.edges or []):
        i = e["i"]
        L = e["len"]
        if L < 8:
            continue
        if party_only and e["party"] <= 0.5:
            continue
        p, q = R[i], R[(i + 1) % len(R)]
        t0, t1 = 0.0, 1.0                               # clip the wall span to the cell box
        for (pa, da, a0, a1) in ((p[0], q[0] - p[0], x0, x1), (p[1], q[1] - p[1], y0, y1)):
            if abs(da) < 1e-9:
                if not (a0 <= pa <= a1):
                    t0, t1 = 1.0, 0.0
                    break
                continue
            u0, u1 = (a0 - pa) / da, (a1 - pa) / da
            t0, t1 = max(t0, min(u0, u1)), min(t1, max(u0, u1))
        lo, hi = t0 * L, t1 * L
        if hi - lo < 1.0:
            continue
        w = Wall(p, q, b.z0, b.z1)
        if plinth:                                      # plinth band, broken at door bays
            cuts = sorted((s - 2.6, s + 2.6) for s in skip.get(i, ()))
            u0 = max(lo, 0.2)
            for (a, bq) in cuts + [(hi, hi)]:
                a = min(a, hi)
                if a - u0 > 0.5:
                    _plinth_band(m, w, u0, a, p, q, L, b.z0, plinth)
                u0 = max(u0, bq)
        n = max(2, int((hi - lo) // step))
        for k in range(1, n):
            u = lo + k * (hi - lo) / n
            if any(abs(u - s) < 2.6 for s in skip.get(i, ())):
                continue
            t = u / L
            g = float(ground(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            v0 = g - b.z0 + 0.9                              # rib starts on the plinth head
            m.panel("plaster", w, u - 0.17, v0, 0.34, (b.z1 - 0.55) - (g + 0.9), 0.12, rib)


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
    """cafe terrace on the paved/grass apron in front of a mapped cafe door"""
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
    # two planters closing the terrace ends
    for s in (-1, 1):
        px, py = P(s * (mat[0] / 2 + 0.7), 1.6)
        m.box("concrete", (px, py, z + 0.28), (1.3, 1.3, 0.56), rot=ang, color="#9d968a")
        m.revolve("leaf", [(0.0, 0.5), (0.42, 0.66), (0.5, 0.95), (0.26, 1.2), (0.0, 1.28)], (px, py, z), sides=8, color="#5d6b48")


def _vending(m, x, y, ang, kind):
    z = float(ground(x, y))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    body = "#8a4a38" if kind == "food" else "#41586a"
    m.box("metal", (x, y, z + 1.0), (0.95, 0.85, 2.0), rot=ang + 90, color=body)
    m.box("glass", (x + ca * 0.44, y + sa * 0.44, z + 1.25), (0.68, 0.05, 1.15), rot=ang + 90, color="#2d3b44")
    m.box("metal", (x + ca * 0.44, y + sa * 0.44, z + 0.4), (0.5, 0.06, 0.28), rot=ang + 90, color="#26221e")


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    nap, ink = D.by_id[NAP], D.by_id[INK]

    # ---- joint ribs + plinth on the blank party walls, skipping the Venue door bay
    venue = _poi_xy(ink, "amenity=events_venue")
    skip, door = {}, None
    if venue:
        vx, vy, vnrm = venue
        # the same physical edge on the NAP outline: find it and the distance along it
        for e in nap.edges:
            i = e["i"]
            g = LineString([nap.ring[i], nap.ring[(i + 1) % len(nap.ring)]])
            if g.distance(Point(vx, vy)) < 0.6:
                loc = shapely.line_locate_point(g, Point(vx, vy))
                skip[i] = [loc]
                door = (i, loc, vnrm)
    _relief(m, nap, B.bounds, step=6.0, skip=skip, rib="#a59f91")
    if door:
        # the mapped events-venue door on the long north-east facade: glass, canopy, step
        i, at, nrm = door
        x, y, _ = venue
        R = nap.ring
        w = Wall(R[i], R[(i + 1) % len(R)], nap.z0, nap.z1)
        g = float(ground(x, y))
        vd = g - nap.z0                                    # the door stands at grade, not at the floor line
        m.panel("glass", w, at - 1.7, vd, 3.4, 2.75, 0.07, "#33424c")
        m.panel("metal", w, at - 1.85, vd, 0.15, 2.9, 0.08, "#5a5e63")
        m.panel("metal", w, at + 1.7, vd, 0.15, 2.9, 0.08, "#5a5e63")
        ca, sa = math.cos(math.radians(nrm)), math.sin(math.radians(nrm))
        m.box("concrete", (x + ca * 1.05, y + sa * 1.05, g + 0.06), (4.6, 1.9, 0.12),
              rot=nrm - 90, color="#b0aa9e")               # landing step at the door
        m.box("metal", (x + ca * 1.1, y + sa * 1.1, g + 3.1), (4.4, 2.2, 0.14),
              rot=nrm - 90, color="#4b5055")
        _desire(m, sf, B, x + ca * 1.5, y + sa * 1.5, nrm, rng(NAP, "venue"))

    # ---- mapped cafe terrace on the zigzag south-east face: that face hangs 5 m over the
    # cell border into the neighbour, so the terrace only stands where it fits inside
    cafe = _poi_xy(ink, "amenity=cafe")
    if cafe:
        x, y, nrm = cafe
        x += math.cos(math.radians(nrm)) * 0.4
        y += math.sin(math.radians(nrm)) * 0.4
        if _fits(B, x, y, nrm, (7.0, 4.6)):
            _terrace(m, x, y, nrm, rng(INK, "terrace"))
            t = _toward_path(sf, x, y)
            if t is not None:
                _desire(m, sf, B, x + math.cos(math.radians(nrm)) * 2.5, y + math.sin(math.radians(nrm)) * 2.5, t, rng(INK, "cafe_path"))

    # ---- the two mapped vending machines, front to the path side
    for p in D.points.get("vending_machine", ()):
        if p.get("cell") != cell or _blocked(sf, p["x"], p["y"], 0.4):
            continue
        t = _toward_path(sf, p["x"], p["y"])
        ang = t if t else (_road_dir(cell, p["x"], p["y"]) or 0.0)
        _vending(m, p["x"], p["y"], ang, p["tags"].get("vending", "drinks"))
        _desire(m, sf, B, p["x"], p["y"], (ang + 180.0) % 360.0, rng(p["x"], p["y"], "vend"))

    # ---- stone basin on the mapped fountain area
    for a in D.in_cell("areas", cell):
        if a["kind"] != "amenity=fountain":
            continue
        poly = Polygon(a["ring"], a.get("holes") or ())
        c = poly.centroid
        if not poly.covers(c):
            continue
        z = float(ground(c.x, c.y))
        ring = [(c.x + 2.6 * math.cos(t), c.y + 2.6 * math.sin(t)) for t in [k * math.tau / 16 for k in range(16)]]
        hole = [(c.x + 2.1 * math.cos(t), c.y + 2.1 * math.sin(t)) for t in [k * math.tau / 16 for k in range(16)]]
        m.prism("stone", ring, z - 0.1, z + 0.5, holes=[hole], color="#a9a294")
        m.polygon("water", hole, z + 0.38, color="#5d7482")


def place(cell):
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    ink = D.by_id[INK]
    z = lambda x, y: float(ground(x, y)) + 0.06

    def ok(x, y):
        return (B.bounds[0] + 1.5 <= x <= B.bounds[2] - 1.5 and B.bounds[1] + 1.5 <= y <= B.bounds[3] - 1.5
                and not _blocked(sf, x, y) and not roads.in_lane(x, y, .25))

    cafe = _poi_xy(ink, "amenity=cafe")
    if cafe:
        x, y, nrm = cafe
        a = math.radians(nrm - 90)
        for s in (-1, 1):
            bx, by = x + math.cos(a) * s * 4.6 + math.cos(math.radians(nrm)) * 2.0, \
                     y + math.sin(a) * s * 4.6 + math.sin(math.radians(nrm)) * 2.0
            if ok(bx, by):
                yield "furniture/bench", bx, by, z(bx, by), nrm - 90 + (180 if s > 0 else 0), 1.0
    for p in D.points.get("vending_machine", ()):
        if p.get("cell") != cell:
            continue
        bx, by = p["x"] + 1.4, p["y"] + 1.4
        if ok(bx, by):
            yield "furniture/bin_steel", bx, by, z(bx, by), 0, 1.0