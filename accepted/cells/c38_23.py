"""c38_23 - Suhata reka NW: sporten centr Levski forecourt, blk 8/9 courtyard (zh.k. Hadji
Dimitar), metro "Georgi Asparuhov" forecourt, canal-side promenade benches, public elevator.
All sizes in metres; heights from ground(x, y)."""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box, Wall
from ks import roads as R

PATH_DZ = .18          # worn paving sits clearly above the yard patches (grass .06, apron .08)
PAVE_DZ = .13          # formal pavement level


def _cls(sf, x, y):
    for c, g in sf.items():
        if g.contains(Point(x, y)):
            return c
    return None


def _free(sf, x, y):
    """Where a person or a bench may stand: out of the traffic lanes and off built ground."""
    if R.in_lane(x, y, .5):
        return False
    return _cls(sf, x, y) not in ("building", "carriageway", "tram_bed", "water", "cut", "pitch", "playground")


def _spot(sf, x, y, want=7.0):
    """Nearest standable spot within `want` m of (x, y)."""
    if _free(sf, x, y):
        return (x, y)
    for r in np.arange(1.0, want, .75):
        for a in range(0, 360, 30):
            xx, yy = x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
            if _free(sf, xx, yy):
                return (xx, yy)
    return None


def _line_pts(p, q, n, off):
    """Two points offset `off` m outwards (along the wall normal n) from wall p->q."""
    return [(p[0] + n[0] * off, p[1] + n[1] * off), (q[0] + n[0] * off, q[1] + n[1] * off)]


def build(cell, m, lod):
    if lod:
        return                                        # nothing but near detail here
    sf = surfaces(cell)
    cb = cell_box(cell)
    r = rng(cell, "c38_23")

    def pave(pts, w, mat="paving_slab", dz=PATH_DZ, color="#d8d5cd"):
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(cb)
        if g.is_empty or g.area < .5:
            return
        m.drape(mat, g, dz, 2, color)

    def post(x, y, h, w=.06, mat="metal", color="#8e9094"):
        z = float(ground(x, y))
        m.box(mat, (x, y, z + h / 2), (w, w, h), 0, color)

    # ------------------------------------------------------------------ Levski centre
    # paved walk along the facades that face a close road (service lane / parking side)
    b = D.by_id["w166920301"]
    n = len(b["ring"])
    for e in b["edges"]:
        rd, L = e.get("road_dist"), e["len"]
        if rd is None or rd > 14 or L < 12 or e["party"] > .5:
            continue
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % n]
        mid = ((p[0] + q[0]) / 2 + e["normal"][0] * 3.5, (p[1] + q[1]) / 2 + e["normal"][1] * 3.5)
        if not cb.contains(Point(mid)) or _cls(sf, *mid) == "carriageway":
            continue
        pave(_line_pts(p, q, e["normal"], 3.2), 2.8, color="#cfcbc2")

    # public elevator by the footway junction (D.points "elevator"): a glass shaft in a
    # concrete frame - four corner posts, glass between, bands at each landing
    ex, ey = 5831.4, 3064.4
    if _free(sf, ex, ey):
        z = float(ground(ex, ey))
        h = 5.2                                                                     # two storeys + roof
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box("concrete", (ex + sx * 1.05, ey + sy * 1.05, z + h / 2), (.3, .3, h), 0, "#b5b1a6")
        for lvl in (0, 2.6):                                                        # floor band + glass on all four faces
            m.box("concrete", (ex, ey, z + lvl + .12), (2.4, 2.4, .24), 0, "#a9a59a")
            for k, (a, b) in enumerate((((ex - .9, ey - .9), (ex + .9, ey - .9)), ((ex + .9, ey - .9), (ex + .9, ey + .9)),
                                        ((ex + .9, ey + .9), (ex - .9, ey + .9)), ((ex - .9, ey + .9), (ex - .9, ey - .9)))):
                m.panel("glass", Wall(a, b, z + lvl + .24, z + lvl + 2.45), 0, 0, 1.8, 2.21, -.02, "#54636d")
        m.box("concrete", (ex, ey, z + h + .1), (2.7, 2.7, .2), 0, "#8f8c86")     # roof cap, slight overhang
        m.panel("glass", Wall((ex - .45, ey - 1.21), (ex + .45, ey - 1.21), z + .3, z + 2.4),
                0, 0, .9, 2.1, .015, "#3f4d57")                                    # door leaf on the south face

    # ------------------------------------------------------------------ blk 8 / blk 9 street between them
    # both blocks face the diagonal street; walk along every facade that fronts ground
    # (close road or yard strip), benches and the clothes line stand on that walk
    for bid, off, w in (("w166931102", 3.0, 3.0), ("w166930927", 2.6, 2.6)):      # blk 9 (Sv. Ginev side), blk 8
        bb = D.by_id[bid]
        n = len(bb["ring"])
        for e in bb["edges"]:
            rd = e.get("road_dist")
            if rd is not None and rd > 30:
                continue
            if e["len"] < 10 or e["party"] > .5:
                continue
            p, q = bb["ring"][e["i"]], bb["ring"][(e["i"] + 1) % n]
            nx, ny = e["normal"]
            mid = ((p[0] + q[0]) / 2 + nx * off, (p[1] + q[1]) / 2 + ny * off)
            if not cb.contains(Point(mid)) or _cls(sf, *mid) in ("carriageway", "building"):
                continue
            pave(_line_pts(p, q, e["normal"], off), w, color="#d2cec5")
    # clothes line 5.5 m out from the long south facade of blk 9 (faces the lawn strip)
    bb = D.by_id["w166931102"]
    for e in bb["edges"]:
        if e["len"] < 30 or e["normal"][1] > -.3 or e["party"] > .5:
            continue
        p, q = bb["ring"][e["i"]], bb["ring"][(e["i"] + 1) % len(bb["ring"])]
        d = ((q[0] - p[0]) / e["len"], (q[1] - p[1]) / e["len"])
        nx, ny = e["normal"]
        a = (p[0] + d[0] * 10 + nx * 5.5, p[1] + d[1] * 10 + ny * 5.5)
        bq = (p[0] + d[0] * 21 + nx * 5.5, p[1] + d[1] * 21 + ny * 5.5)
        midc = ((a[0] + bq[0]) / 2, (a[1] + bq[1]) / 2)
        if not all(_free(sf, x, y) for x, y in (a, bq, midc)):
            continue
        z0, z1 = float(ground(*a)), float(ground(*bq))
        for pt in (a, bq):
            post(pt[0], pt[1], 1.9, .05, color="#9a9c9e")
        m.tube("metal", [(a[0], a[1], z0 + 1.75), (bq[0], bq[1], z1 + 1.75)], .012, 4, "#77787a", caps=False)
        cl = rng(cell, "laundry")
        for t in np.arange(.12, .92, .16):
            if cl.random() < .62:
                x = a[0] + (bq[0] - a[0]) * t; y = a[1] + (bq[1] - a[1]) * t
                zz = z0 + (z1 - z0) * t + 1.72
                h2 = cl.uniform(.55, .8); wd = cl.uniform(.4, .62)
                col = cl.choice(["#d8d3c4", "#a8b8c8", "#c8b0a0", "#93a890", "#dcd6c8"])
                m.quad("fabric", (x - wd / 2, y + .015, zz - h2), (x + wd / 2, y + .015, zz - h2),
                       (x + wd / 2, y + .015, zz), (x - wd / 2, y + .015, zz), color=col)
        break

    # ------------------------------------------------------------------ benches & bins (props)
    return None


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y, dz=.06: float(ground(x, y)) + dz
    rot_to = lambda x, y, tx, ty: math.degrees(math.atan2(ty - y, tx - x))

    # street between blk 8/9: benches on the facade walk, sitting with their backs to the wall
    for (x, y) in ((5873.2, 3176.3), (5880.5, 3179.6)):
        s = _spot(sf, x, y, 4.0)
        if s:
            yield "furniture/bench_iron", s[0], s[1], z(*s, .18), 294, 1.0
    s = _spot(sf, 5866.5, 3175.0, 4.0)
    if s:
        yield "furniture/bin_steel", s[0], s[1], z(*s, .18), 20, 1.0

    # Levski forecourt: benches and a bike rack near the walk
    for (x, y, tx, ty) in ((5880, 3090, 5900, 3060), (5905, 3098, 5885, 3070)):
        s = _spot(sf, x, y)
        if s:
            yield "furniture/bench", s[0], s[1], z(*s, .18), rot_to(*s, tx, ty), 1.0
    s = _spot(sf, 5872, 3094)
    if s:
        yield "furniture/bike_rack", s[0], s[1], z(*s, .18), 115, 1.0
        yield "furniture/bin_steel", s[0] + 1.6, s[1] - .8, z(s[0] + 1.6, s[1] - .8, .18), 0, 1.0

    # metro forecourt (Ст. Георги Аспарухов): bench + bin + rack by the entrance
    mx, my = 5806.5, 3055.5
    for nm, dx, dy, rot in (("furniture/bench_iron", 2.6, 1.2, 200), ("furniture/bin_steel", 3.6, -.6, 0),
                            ("furniture/bike_rack", -1.5, 2.4, 65)):
        s = _spot(sf, mx + dx, my + dy, 4.0)
        if s:
            yield nm, s[0], s[1], z(*s, .13), rot, 1.0

    # canal promenade: benches along the Vazov footway looking at the water
    bl = [r for r in D.in_cell("roads", cell) if (r.get("tags") or {}).get("name") == "бул. Владимир Вазов" and r.get("width", 0) > 9]
    if bl:
        line = LineString(bl[0]["pts"][:3])
        for t in (.18, .38, .58, .78):
            p = line.interpolate(t, normalized=True)
            for side in (1, -1):
                q = line.interpolate(min(t + .01, 1), normalized=True)
                ang = math.atan2(q.y - p.y, q.x - p.x) + math.pi / 2 * side
                x, y = p.x + 3.2 * math.cos(ang), p.y + 3.2 * math.sin(ang)
                if _cls(sf, x, y) in ("pavement", "path_paved") and not R.in_lane(x, y, .5):
                    yield "furniture/bench_iron", x, y, z(x, y, .13), math.degrees(ang + math.pi), 1.0
                    break