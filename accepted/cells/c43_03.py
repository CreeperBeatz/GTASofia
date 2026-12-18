"""c43_03: the Synergy Tower plaza and its two mapped cafes on the business-park side.

The office module builds the tower and its entrance halls but leaves the apron bare:
this cell adds the LaCoquette and The Food Lab terrace furniture on their mapped door
bays, a glass door + canopy for the mapped INSAIT research office, the mapped public
toilet block, planters closing the terraces, and worn lines from the terraces and the
parking to the paved paths.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, Wall, roads

BLOCK = ("carriageway", "pavement", "building", "parking", "playground", "steps", "tram_bed")
WALK = ("carriageway", "pavement", "building", "parking", "steps", "tram_bed")

TOWER = "w672403519"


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


def _poi_xy(b, kind, name=None):
    for p in (b.pois or []):
        if p["kind"] == kind and (name is None or (p.get("name") or "") == name):
            e = p["edge"]
            R = b.ring
            q = R[(e + 1) % len(R)]
            L = math.dist(R[e], q)
            if L < 0.2:
                return None
            d = ((q[0] - R[e][0]) / L, (q[1] - R[e][1]) / L)
            n = (d[1], -d[0])                       # ring is ccw -> n points out
            return R[e][0] + d[0] * p["at"], R[e][1] + d[1] * p["at"], math.degrees(math.atan2(n[1], n[0]))
    return None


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


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    tow = D.by_id[TOWER]

    # ---- the two mapped cafe / restaurant terraces
    for kind, name in (("amenity=cafe", None), ("amenity=restaurant", None)):
        f = _poi_xy(tow, kind)
        if not f:
            continue
        x, y, nrm = f
        ca, sa = math.cos(math.radians(nrm)), math.sin(math.radians(nrm))
        x, y = x + ca * 0.4, y + sa * 0.4
        if not _fits(B, x, y, nrm, (7.0, 4.6)):         # the west face hangs over the border
            continue
        _terrace(m, x, y, nrm, rng(TOWER, name or kind))
        t = _toward_path(sf, x, y)
        if t is not None:
            _desire(m, sf, B, x + ca * 3.0, y + sa * 3.0, t, rng(TOWER, "path", kind))

    # ---- mapped INSAIT research office: door + canopy on its bay (the door sits on the
    # cell border, 2.8 m out of this cell - c42_03 builds it where it fits)
    ins = _poi_xy(tow, "office=research")
    if ins and B.bounds[0] + 1.2 <= ins[0] <= B.bounds[2] - 1.2 and B.bounds[1] + 1.2 <= ins[1] <= B.bounds[3] - 1.2:
        x, y, nrm = ins
        e = [p for p in tow.pois if p["kind"] == "office=research"][0]["edge"]
        w = Wall(tow.ring[e], tow.ring[(e + 1) % len(tow.ring)], tow.z0, tow.z1)
        vg = tow.zg - tow.z0
        at = [p for p in tow.pois if p["kind"] == "office=research"][0]["at"]
        m.panel("glass", w, at - 1.3, vg, 2.6, 2.7, 0.07, "#33424c")
        m.panel("metal", w, at - 1.45, vg, 0.15, 2.85, 0.08, "#5a5e63")
        m.panel("metal", w, at + 1.3, vg, 0.15, 2.85, 0.08, "#5a5e63")

    # ---- mapped public toilets: small service block with a flat roof and a door
    wc = _poi_xy(tow, "amenity=toilets")
    if wc:
        x, y, nrm = wc
        ca, sa = math.cos(math.radians(nrm)), math.sin(math.radians(nrm))
        cx, cy = x + ca * 2.6, y + sa * 2.6
        if not _blocked(sf, cx, cy, 1.7):
            z = float(ground(x, y))
            m.box("concrete", (cx, cy, z + 1.5), (3.4, 3.0, 3.0), rot=nrm - 90, color="#b3aea2")
            m.box("door", (cx + ca * 1.53, cy + sa * 1.53, z + 1.05), (0.9, 0.06, 2.1), rot=nrm - 90, color="#6e7a72")
            ta, ts = math.cos(math.radians(nrm - 90)), math.sin(math.radians(nrm - 90))
            m.box("glass", (cx + ta * 1.73, cy + ts * 1.73, z + 1.8), (1.2, 0.06, 0.6), rot=nrm, color="#33424c")
            m.box("roof_metal", (cx, cy, z + 3.1), (3.7, 3.3, 0.2), rot=nrm - 90, color="#7d7466")


def place(cell):
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    tow = D.by_id[TOWER]
    z = lambda x, y: float(ground(x, y)) + 0.06

    def ok(x, y):
        return (B.bounds[0] + 1.5 <= x <= B.bounds[2] - 1.5 and B.bounds[1] + 1.5 <= y <= B.bounds[3] - 1.5
                and not _blocked(sf, x, y) and not roads.in_lane(x, y, .25))

    for kind in ("amenity=cafe", "amenity=restaurant"):
        f = _poi_xy(tow, kind)
        if not f:
            continue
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