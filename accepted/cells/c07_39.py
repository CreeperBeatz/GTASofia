"""Courtyard details of c07_39 (west end of ж.к. Връбница 1): worn gravel paths from the
staircase doors of бл. 508-510, the old-village house cluster south of Крумов камък with
small fenced gardens, clothes lines and spurs to the lane, and the gravel yard among the
garage rows and halls of the old commercial zone in the north-west.
Standalone file: helpers are copied here, nothing is imported from other cell files."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, roads

CELL = "c07_39"
CLOTH = ["#c9ccd1", "#b7c2ba", "#cdbfae", "#a3b2c2", "#d8d4c6", "#b0a49a", "#8fa3b8"]


# ---------------------------------------------------------------- small helpers
def _blds():
    global _BLD
    if _BLD is None:
        _BLD = [(b.poly(), b.poly().bounds) for b in D.buildings]
    return _BLD

_BLD = None


def _free(x, y, m=1.0):
    """True where something tall may stand: inside the cell, out of traffic lanes, out of buildings."""
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    if not (x0 + m <= x <= x1 - m and y0 + m <= y <= y1 - m):
        return False
    if roads.in_lane(x, y, m):
        return False
    p = Point(x, y)
    for poly, (x0, y0, x1, y1) in _blds():
        if x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m and poly.buffer(.4).contains(p):
            return False
    return True


def _rect(x, y, w, d, ang=0.0):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def _box():
    global _BX
    if _BX is None:
        _BX = shapely.box(*D.cells[CELL]["bounds"])
    return _BX

_BX = None


def path(m, pts, w=1.5, dz=.12, mat="gravel"):
    """A worn flat path laid on the terrain, clipped to this cell."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(_box())
    if not g.is_empty:
        m.drape(mat, g, dz, 2)


def apron(m, x, y, w, d, ang=0.0, dz=.12, mat="gravel"):
    g = Polygon(_rect(x, y, w, d, ang)).intersection(_box())
    if not g.is_empty:
        m.drape(mat, g, dz, 2)


def entry_paths(m, b, w=1.4, off=4.5):
    """A straight worn walk parallel to the doors plus a short spur from each staircase."""
    poly = b.poly()
    ring = list(poly.exterior.coords)
    pts = []                                                # (door point, outward unit, wall unit)
    for e in b.entrances or []:
        i = e["edge"]
        p0, p1 = ring[i], ring[i + 1]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L < .5:
            continue
        t = min(1.0, e.get("at", 0) / L)
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        wx, wy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L   # along the wall
        nx, ny = wy, -wx                                    # normal, flipped to point away from the block
        cx, cy = poly.centroid.x, poly.centroid.y
        if nx * (x - cx) + ny * (y - cy) < 0:
            nx, ny = -nx, -ny
        ln = off
        while ln > 2.0 and roads.in_lane(x + nx * ln, y + ny * ln, .4):
            ln -= .75
        pts.append(((x, y), (nx, ny), (wx, wy), ln))
    if not pts:
        return
    pts.sort(key=lambda p: p[0][0] * p[2][0] + p[0][1] * p[2][1])   # order along the wall
    aprons = []
    for (x, y), (nx, ny), _, ln in pts:
        ex, ey = x + nx * ln, y + ny * ln
        path(m, [(x, y), (ex, ey)], 1.2)                    # spur from the door
        apron(m, x + nx * .9, y + ny * .9, 3.0, 1.6, math.degrees(math.atan2(ny, nx)))
        aprons.append((ex, ey))
    if len(aprons) > 1:                                     # one straight walk along the doors
        path(m, [aprons[0], aprons[-1]], w)


def fence(m, pts, h=1.05, post=2.2, rails=3, color="#6e6b64"):
    """Low wire fence on wooden-steel posts, following the ground."""
    P = [Point(p) for p in pts]
    S = []
    for a, bq in zip(P, P[1:]):
        n = max(1, int(math.ceil(a.distance(bq) / post)))
        S += [Point(a.x + (bq.x - a.x) * i / n, a.y + (bq.y - a.y) * i / n) for i in range(n)]
    S.append(P[-1])
    z = [ground(p.x, p.y) for p in S]
    for p, zz in zip(S, z):
        m.tube("metal_dark", [(p.x, p.y, zz), (p.x, p.y, zz + h)], .028, 5, color)
    for k in range(rails):
        vv = h * (k + 1) / (rails + 1)
        m.tube("metal_dark", [(p.x, p.y, zz + vv) for p, zz in zip(S, z)], .011, 4, color)


def clothesline(m, a, bq, h=1.85, sag=.22, cloths=3, seed="cl"):
    """Two poles, a sagging wire and a few sun-faded sheets."""
    r = rng(a[0], a[1], seed)
    za, zb = ground(*a), ground(*bq)
    for p, zz in ((a, za), (bq, zb)):
        m.tube("wood", [(p[0], p[1], zz - .05), (p[0], p[1], zz + h)], .045, 6, "#7d6c54")
    az, bz = za + h, zb + h
    mid = ((a[0] + bq[0]) / 2, (a[1] + bq[1]) / 2, (az + bz) / 2 - sag)
    m.tube("metal_dark", [(a[0], a[1], az), mid, (bq[0], bq[1], bz)], .008, 4, "#5c5952")
    ang = math.degrees(math.atan2(bq[1] - a[1], bq[0] - a[0]))
    for k in range(cloths):
        t = r.uniform(.18, .82)
        cx = a[0] + (bq[0] - a[0]) * t
        cy = a[1] + (bq[1] - a[1]) * t
        zt = az + (bz - az) * t - sag * math.sin(math.pi * t)
        w, hh = r.uniform(.6, 1.1), r.uniform(.7, 1.05)
        dx, dy = math.cos(math.radians(ang + 90)) * w / 2, math.sin(math.radians(ang + 90)) * w / 2
        col = r.choice(CLOTH)
        x0, y0, x1, y1 = cx - dx, cy - dy, cx + dx, cy + dy
        m.quad("fabric", (x0, y0, zt), (x1, y1, zt), (x1, y1, zt - hh), (x0, y0, zt - hh), col)
        m.quad("fabric", (x1, y1, zt), (x0, y0, zt), (x0, y0, zt - hh), (x1, y1, zt - hh), col)


def garden(m, x, y, w=8, d=10, ang=0.0, gate=-1, seed="g"):
    """A small fenced family plot: wire fence with a gate gap, a gravel cross, a shed."""
    r = rng(x, y, seed)
    corners = _rect(x, y, w, d, ang)
    ring = corners + [corners[0]]
    segs = [ring[i:i + 2] for i in range(4)]
    if 0 <= gate < 4:                                     # drop the middle of one side for the gate
        a, bq = segs[gate]
        q = lambda t: (a[0] + (bq[0] - a[0]) * t, a[1] + (bq[1] - a[1]) * t)
        segs = segs[:gate] + [[a, q(.32)], [q(.68), bq]] + segs[gate + 1:]
    for s in segs:
        fence(m, s, .95)
    path(m, [(x - math.cos(math.radians(ang)) * w / 2, y - math.sin(math.radians(ang)) * w / 2),
             (x + math.cos(math.radians(ang)) * w / 2, y + math.sin(math.radians(ang)) * w / 2)], 1.0)
    sx = x + r.uniform(-.25, .25) * w
    sy = y + r.uniform(-.25, .25) * d
    if _free(sx, sy, 1.2):
        shed(m, sx, sy, r.uniform(2.0, 2.6), r.uniform(1.6, 2.0), r.uniform(1.9, 2.3), ang + r.uniform(-8, 8))


def shed(m, x, y, w=2.2, d=1.8, h=2.0, ang=0.0, color=None):
    z = ground(x, y)
    col = color or "#9a8f7c"
    m.box("plaster", (x, y, z + h / 2), (w, d, h), ang, col)
    m.box("roof_metal", (x, y, z + h + .04), (w + .3, d + .3, .08), ang, "#6f7a76")
    m.box("door", (x + math.cos(math.radians(ang)) * (w / 2 + .02), y + math.sin(math.radians(ang)) * (w / 2 + .02), z + .95),
          (.06, min(1.5, d * .6), 1.9), ang, "#7a6a52")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:
        return
    # worn paths from the staircase doors of the three blocks
    for bid in ("w146985348", "w146985342", "w146985344"):
        b = D.by_id.get(bid)
        if b:
            entry_paths(m, b)
    # apron in front of the old substation / kiosk by the playground
    apron(m, -268, 6298, 8, 5, 40)
    # house cluster south of the winding lane: worn spurs to the doors
    path(m, [(-305.5, 6356.5), (-304.5, 6362.5)], 1.2)     # m1969326353 -> lane
    path(m, [(-309.5, 6374.5), (-311.0, 6368.0)], 1.2)     # m1969126372 -> lane
    path(m, [(-322.5, 6376.5), (-325.0, 6371.0)], 1.2)     # m1967726379 -> lane
    path(m, [(-328.0, 6382.0), (-333.0, 6377.0)], 1.2)     # m1967226384 -> lane
    path(m, [(-336.0, 6378.0), (-341.0, 6374.0)], 1.2)     # m1965726382 -> lane
    # clothes lines in the house yards (validated, skipped when in the way)
    for a, bq, seed in [((-316.0, 6350.0), (-311.5, 6348.5), "cl1"),
                        ((-318.0, 6374.0), (-314.0, 6377.5), "cl2"),
                        ((-331.0, 6377.0), (-335.5, 6373.5), "cl3")]:
        if all(_free(p[0], p[1], 1.4) for p in (a, bq)) and _free((a[0] + bq[0]) / 2, (a[1] + bq[1]) / 2, 1.4):
            clothesline(m, a, bq, seed=seed, cloths=3)
    # small fenced gardens around the cluster
    for x, y, w, d, ang, gate in [(-312.0, 6345.0, 7, 8, 15, 0), (-303.0, 6344.0, 8, 9, -20, 2),
                                  (-317.0, 6379.5, 8, 8, 5, 0), (-326.0, 6387.5, 7, 7, 30, 1),
                                  (-337.0, 6377.0, 8, 9, -10, 3), (-349.0, 6384.0, 8, 8, 20, 1)]:
        cs = _rect(x, y, w, d, ang)
        if all(_free(px, py, 1.2) for px, py in cs) and _free(x, y, 1.2):
            garden(m, x, y, w, d, ang, gate, seed=(x, y))
    # gravel yard among the garage rows and halls of the old commercial zone
    path(m, [(-388.0, 6341.0), (-372.0, 6350.0), (-365.0, 6362.0), (-366.5, 6374.0)], 2.2)
    path(m, [(-372.0, 6350.0), (-383.0, 6352.0)], 1.6)
    apron(m, -390.0, 6344.0, 10, 6, -35)
    apron(m, -360.0, 6330.0, 8, 6, 45)


# ---------------------------------------------------------------- props
def place(cell):
    out = []

    def add(name, x, y, rot, sc=1.0, dz=.06):
        if _free(x, y, 1.0):
            out.append((name, x, y, ground(x, y) + dz, rot, sc))

    # benches by the бл.509 door path (looking over the yard to the lane)
    add("furniture/bench", -316.0, 6256.0, 180)
    add("furniture/bench_iron", -322.0, 6230.0, 200)
    # bins by the staircase doors of бл.508 / бл.510
    add("furniture/bin_steel", -246.5, 6295.5, 30)
    add("furniture/bin_stone", -243.0, 6298.5, 210)
    add("furniture/bin_steel", -252.5, 6361.5, 60)
    # a table where the old houses meet
    add("furniture/picnic_table", -318.5, 6367.0, 15)
    add("furniture/bench", -313.5, 6346.5, 120)
    # concrete blocks and a cabinet in the industrial yard
    add("furniture/block", -378.0, 6348.0, 20)
    add("furniture/block", -376.5, 6349.5, 65)
    add("furniture/cabinet_s", -364.0, 6366.0, 130)
    return out