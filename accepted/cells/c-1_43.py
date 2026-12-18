"""c-1_43 - Obelya South (Обеля-юг), the low villa quarter between Ефрем Чучков,
18-та, 24-та and the old 5-та/3-та lanes.  1-2 floor houses of the 1950s-80s with
garden yards, small 2-3 floor apartment blocks, rows of private garages, a few
eateries on the corner of Ефрем Чучков and the 1975 post office / chitalishte.

Added here on top of the map data (build, lod 0 only):
  - trodden earth paths from every front door to the pavement / kerb, with a
    small concrete apron at the door;
  - low metal garden fences with a gate gap where the path crosses, on the
    houses that keep their front yards;
  - clothes lines in the side yards between houses;
  - gravel yards around the garage clusters with worn drives to the street;
  - one transformer hut (ТП) beside the west garage cluster;
  - two flower beds in the grass verge of 18-та by the post office.

Standing objects (place): cars parked in front of the garage doors, benches by
the street trees and at the post office, a bin and a post box on the footway.
"""

import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox

from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-1_43"
BOX = sbox(*D.cells[CELL]["bounds"])                  # x0, y0, x1, y1
INNER = sbox(BOX.bounds[0] + 1.0, BOX.bounds[1] + 1.0, BOX.bounds[2] - 1.0, BOX.bounds[3] - 1.0)

DRIVE = ("primary", "secondary", "tertiary", "residential", "service", "unclassified", "living_street")
HOUSEY = ("house", "detached", "semidetached_house", "apartments")

# colours: worn earth, gravel, fence metal, laundry
PATH_COL = "#ab9f87"
PATH_MID = "#9d9077"
GRAVEL_COL = "#bfb6a6"
FENCE_COL = ["#5d6b62", "#66706a", "#757a72", "#5f6a70"]
CL_POST = "#8a6f52"
CL_SHEET = ["#c9c2b2", "#aab6bd", "#d6cfc0", "#9fb0a8", "#c2a89e", "#b9c4cf", "#cbb9a8"]

PATH_W = 1.15          # trodden path width, m
PATH_DZ = 0.05         # above the terrain
APRON = (2.3, 1.5)     # concrete apron at the door, along x depth
FENCE_H = (1.15, 1.45)     # garden fence height range
FENCE_STEP = 2.4           # post spacing
GATE_W = 2.4             # gate gap where the path crosses
CL_POST_H = 1.55
CL_SAG = 0.22

_bpolys = None
_sf = None
_roads = None


def _data():
    """cached building polygons, surfaces and drivable road lines of this cell"""
    global _bpolys, _sf, _roads
    if _bpolys is None:
        _bpolys = [(b["id"], b.poly()) for b in D.buildings if b["cell"] == CELL]
        _sf = surfaces(CELL)
        _roads = [(r, LineString(r["pts"])) for r in D.in_cell("roads", CELL)
                  if r["kind"] in DRIVE and not r.get("bridge") and not r.get("tunnel")]
    return _bpolys, _sf, _roads


_allb = None


def _nbh():
    """union of every building footprint near the cell, the way the checker sees them"""
    global _allb
    if _allb is None:
        near = BOX.buffer(30)
        gs = [b.poly() for b in D.buildings if b.poly().intersects(near)]
        _allb = shapely.union_all(gs) if gs else Polygon()
    return _allb


def _free(g, margin=.3):
    """True where a footprint stands out of the traffic lanes and any building"""
    if R.in_lane(g.centroid.x, g.centroid.y, margin):
        return False
    for part in getattr(g, "geoms", [g]):
        if any(R.in_lane(px, py, margin) for px, py in part.exterior.coords):
            return False
    _, _, roads = _data()
    if any(ln.buffer(r["width"] / 2 + margin).intersects(g) for r, ln in roads):
        return False
    bp, _, _ = _data()
    return not any(p.intersects(g) for _, p in bp) and not _nbh().intersects(g)


def _ccw(ring):
    a = np.asarray(ring, float)
    d1 = a[1] - a[0]; d2 = a[2] - a[0]
    if d1[0] * d2[1] - d1[1] * d2[0] < 0:
        return list(reversed(ring))
    return ring


def _rect(x, y, rot, hl, hw):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return Polygon([(x + ca * u - sa * v, y + sa * u + ca * v)
                    for u, v in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))])


def _houses():
    """(id, poly, door point, outward unit, edge unit) of the residential buildings"""
    out = []
    for b in D.buildings:
        if b["cell"] != CELL or b["kind"] not in HOUSEY:
            continue
        ed = b.get("entrances") or []
        i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
        if i is None:
            continue
        ring = b["ring"]
        p, q = np.asarray(ring[i % len(ring)], float), np.asarray(ring[(i + 1) % len(ring)], float)
        u = q - p; L = float(np.hypot(*u)); u = u / L
        n = np.array([u[1], -u[0]])                    # outward for a ccw ring
        c = np.asarray(b["centre"], float)
        if (Point(*((p + q) / 2 + n)).distance(Point(*c)) < Point(*((p + q) / 2)).distance(Point(*c))):
            n = -n
        out.append((b["id"], Polygon(_ccw(ring)), (p + q) / 2, n, u, L, b))
    return out


def _landing(door, n, u, L):
    """where a front path meets the pavement / kerb: first pavement edge on the way
    to the nearest road, else the road edge itself. Returns (point, road) or None."""
    _, sf, roads = _data()
    best = None
    for r, ln in roads:
        s = ln.project(Point(*door))
        q = np.asarray(ln.interpolate(s).coords[0], float)
        v = q - door; d = float(np.hypot(*v))
        if d < 3.0 or d > 60.0:
            continue
        if best is None or d < best[0]:
            best = (d, r, ln, v / d, q)
    if best is None:
        return None
    d, r, ln, vhat, q = best
    seg = LineString([door, tuple(q)])
    pav = sf.get("pavement")
    land = None
    if pav is not None and not pav.is_empty and pav.intersects(seg):
        xs = seg.intersection(pav.boundary)
        pts = [np.asarray(g.coords[0], float) for g in getattr(xs, "geoms", [xs]) if g.geom_type == "Point"]
        if pts:
            p = min(pts, key=lambda p: float(np.hypot(*(p - np.asarray(door)))))
            if float(np.hypot(*(p - np.asarray(door)))) < d:
                land = p
    if land is None:
        land = q - vhat * (r["width"] / 2 + .4)
    if not INNER.contains(Point(*land)):
        return None
    return land, r


# ---------------------------------------------------------------- build

def build(cell, m, lod):
    if lod != 0:
        return
    _front_paths(m)
    _garden_fences(m)
    _clotheslines(m)
    _garage_yards(m)
    _transformer(m)
    _flowerbeds(m)


def _front_paths(m):
    """trodden earth from the front door to the pavement, concrete apron at the door"""
    zf = lambda x, y: ground(x, y) + PATH_DZ
    for hid, poly, door, n, u, L, b in _houses():
        got = _landing(door, n, u, L)
        if not got:
            continue
        land, r = got
        door = np.asarray(door, float)
        v = np.asarray(land, float) - door
        d = float(np.hypot(*v))
        if d < 3.5:
            continue
        vhat = v / d
        mid = door + v * .5 + np.array([-vhat[1], vhat[0]]) * (.5 if d > 12 else .2)
        pts = [tuple(door), tuple(mid), tuple(land)]
        if not all(INNER.contains(Point(*p)) for p in pts):
            continue
        m.ribbon("gravel", pts, PATH_W, zf, PATH_COL)
        if d > 8:                                             # trodden centre line
            z2 = lambda x, y: ground(x, y) + PATH_DZ + .02
            m.ribbon("soil", pts, PATH_W * .45, z2, PATH_MID)
        # concrete apron at the door
        a = math.degrees(math.atan2(u[1], u[0]))
        c0 = door + n * (APRON[1] / 2 - .15)
        m.drape("paving_slab", _rect(c0[0], c0[1], a, APRON[0] / 2, APRON[1] / 2), .10, 2.0, "#b7b2a6")


def _garden_fences(m):
    """low metal fences across the front of the yards that keep one, gate gap at the path"""
    made = 0
    for hid, poly, door, n, u, L, b in _houses():
        if made >= 11 or L < 6:
            continue
        rr = rng(hid, "fence")
        if rr.random() > .55:
            continue
        got = _landing(door, n, u, L)
        if not got:
            continue
        land, r = got
        land = np.asarray(land, float)
        back = -n                                            # from kerb towards the house
        # fence sits 1 m inside the kerb line, parallel to the front edge
        base = land + back * .8
        half = L / 2 + 1.2
        gate_c = float(np.dot(land - np.asarray(door), u))   # gate centred on the path
        h = rr.uniform(*FENCE_H)
        col = rr.choice(FENCE_COL)
        thin = rr.random() < .35                             # a few are just wire on posts
        # post positions along the fence, skipping the gate gap
        posts = []
        s = -half
        while s <= half + .01:
            if not (gate_c - GATE_W / 2 - .1 < s < gate_c + GATE_W / 2 + .1):
                posts.append(s)
            s += FENCE_STEP
        if half - gate_c < GATE_W:                           # house close to the kerb: no fence
            continue
        keep = []
        nb = _nbh()
        for s in posts:
            p = base + u * s
            if not INNER.contains(Point(*p)) or R.in_lane(p[0], p[1], .4) or nb.distance(Point(*p)) < .30:
                continue
            keep.append(p)
        if len(keep) < 2:
            continue
        gz = [float(ground(*p)) for p in keep]
        for p, z0 in zip(keep, gz):
            m.tube("metal", [(p[0], p[1], z0 - .05), (p[0], p[1], z0 + h)], .04 if thin else .05, 6, col)
        for (p0, z0), (p1, z1) in zip(zip(keep[:-1], gz[:-1]), zip(keep[1:], gz[1:])):
            if float(np.hypot(*(p1 - p0))) > FENCE_STEP * 1.8:      # gap where the gate was
                continue
            if LineString([tuple(p0), tuple(p1)]).intersects(nb):   # a shed or garage stands in the way
                continue
            if thin:
                for hh in (.45, .85, 1.25):
                    m.tube("metal", [(p0[0], p0[1], z0 + hh), (p1[0], p1[1], z1 + hh)], .012, 5, col)
            else:
                for hh in (.35, h - .12):
                    m.tube("metal", [(p0[0], p0[1], z0 + hh), (p1[0], p1[1], z1 + hh)], .022, 6, col)
        made += 1


def _clotheslines(m):
    """wooden poles, a sagging wire and a few sheets in the side yards"""
    bp, _, _ = _data()
    hs = [(i, p) for i, p in bp if D.by_id[i]["kind"] in HOUSEY]
    cands = []
    for a in range(len(hs)):
        for b2 in range(a + 1, len(hs)):
            ia, pa = hs[a]; ib, pb = hs[b2]
            d = pa.distance(pb)
            if 4.0 < d < 13.0:
                q1, q2 = pa.exterior.interpolate(pa.exterior.project(pb.representative_point())), \
                         pb.exterior.interpolate(pb.exterior.project(pa.representative_point()))
                mid = ((q1.x + q2.x) / 2, (q1.y + q2.y) / 2)
                cands.append((ia, ib, mid, d))
    cands.sort(key=lambda c: rng(CELL, "clsort", c[0], c[1]).random())
    r = rng(CELL, "cl")
    made = 0
    for ia, ib, mid, d in cands:
        if made >= 6:
            break
        a = np.asarray(mid, float)
        ang = r.uniform(0, math.pi)
        u = np.array([math.cos(ang), math.sin(ang)])
        p0 = a - u * 2.2; p1 = a + u * 2.2
        if not (INNER.contains(Point(*p0)) and INNER.contains(Point(*p1))):
            continue
        if not _free(Point(*mid).buffer(2.6)):
            continue
        za, zb = float(ground(*p0)), float(ground(*p1))
        for p, gz in ((p0, za), (p1, zb)):
            m.tube("wood", [(p[0], p[1], gz - .05), (p[0], p[1], gz + CL_POST_H)], .05, 6, CL_POST)
        top_a = np.array([p0[0], p0[1], za + CL_POST_H])
        top_b = np.array([p1[0], p1[1], zb + CL_POST_H])
        ts = np.linspace(0.0, 1.0, 5)
        wire = [tuple(top_a + (top_b - top_a) * t - np.array([0, 0, CL_SAG * 4 * t * (1 - t)])) for t in ts]
        m.tube("metal", wire, .016, 5, "#55565a")
        n = r.randint(2, 4)
        perp = np.array([u[1], -u[0]]) * .07
        for k in range(n):
            t = (k + .5) / n + r.uniform(-.06, .06)
            t = min(max(t, .12), .88)
            w = r.uniform(.85, 1.30)
            drop = r.uniform(.62, 1.12)
            c = top_a + (top_b - top_a) * t - np.array([0, 0, CL_SAG * 4 * t * (1 - t)])
            p0s = np.array([c[0], c[1], c[2]])
            p1s = p0s + np.array([u[0], u[1], 0]) * w
            q0 = np.array([p0s[0] + perp[0], p0s[1] + perp[1], p0s[2] - drop * r.uniform(.86, 1.0)])
            q1 = np.array([p1s[0] + perp[0], p1s[1] + perp[1], p1s[2] - drop * r.uniform(.86, 1.0)])
            m.quad("fabric", q0, q1, p1s, p0s, color=r.choice(CL_SHEET))
        made += 1


def _garage_yards(m):
    """gravel in front of and around the garage clusters, worn drives to the street"""
    yards = None
    zf = lambda x, y: ground(x, y) + .035
    for b in D.buildings:
        if b["cell"] != CELL or b["kind"] not in ("garage", "garages", "shed", "roof"):
            continue
        g = b.poly()
        yards = g.buffer(2.2) if yards is None else yards.union(g.buffer(2.2))
    if yards is not None:
        yards = yards.intersection(BOX).difference(_build_geo())
        for part in getattr(yards, "geoms", [yards]):
            if part.geom_type == "Polygon" and part.area > 6 and INNER.contains(part.representative_point()):
                m.drape("gravel", part, .035, 3.0, GRAVEL_COL)
    # worn drive from each garage row to the nearest street
    for b in D.buildings:
        if b["cell"] != CELL or b["kind"] not in ("garage", "garages"):
            continue
        rr = rng(b["id"], "drive")
        if rr.random() > .6:
            continue
        c = np.asarray(b["centre"], float)
        _, _, roads = _data()
        best = None
        for r, ln in roads:
            s = ln.project(Point(*c))
            q = np.asarray(ln.interpolate(s).coords[0], float)
            d = float(np.hypot(*(q - c)))
            if best is None or d < best[0]:
                best = (d, r, q)
        if best is None or best[0] > 30:
            continue
        d, r, q = best
        vhat = (q - c) / d
        land = q - vhat * (r["width"] / 2 + .3)
        p0 = c + vhat * 2.0
        if not (INNER.contains(Point(*land)) and INNER.contains(Point(*p0))):
            continue
        m.ribbon("gravel", [tuple(p0), tuple(land)], 2.6, zf, "#b6ac9c")


def _build_geo():
    """everything already built on the ground here, so gravel does not cover it"""
    keep = []
    for k in ("carriageway", "pavement", "path_paved", "water", "building"):
        g = _data()[1].get(k)
        if g is not None and not g.is_empty:
            keep.append(g)
    return shapely.union_all(keep) if keep else Polygon()


def _transformer(m):
    """one grey concrete TP hut beside the west garage cluster"""
    _, sf, _ = _data()
    spot = None
    for cx, cy in ((-1951, 7121), (-1948, 7124), (-1953, 7118), (-1946, 7120)):
        g = Point(cx, cy).buffer(.9)
        if INNER.contains(Point(cx, cy)) and _free(g, .5) and not R.in_lane(cx, cy, 1.5):
            spot = (cx, cy)
            break
    if spot is None:
        return
    x, y = spot
    z = float(ground(x, y))
    rot = 18.0
    m.box("concrete", (x, y, z + 1.15), (2.3, 1.5, 2.3), rot, "#b0aca2")
    m.box("concrete", (x, y, z + 2.36), (2.6, 1.8, .12), rot, "#9d9a92")
    a = math.radians(rot)
    u = np.array([math.cos(a), math.sin(a)]); nrm = np.array([-u[1], u[0]])
    d0 = np.array([x, y]) + nrm * .76
    m.quad("metal_dark", (d0[0] - u[0] * .45, d0[1] - u[1] * .45, z + .1),
           (d0[0] + u[0] * .45, d0[1] + u[1] * .45, z + .1),
           (d0[0] + u[0] * .45, d0[1] + u[1] * .45, z + 1.9),
           (d0[0] - u[0] * .45, d0[1] - u[1] * .45, z + 1.9), color="#77857b")
    # louvre slits and the yellow warning triangle
    for k in range(3):
        zz = z + 1.95 + k * .12
        m.quad("metal_dark", (d0[0] - u[0] * .5, d0[1] - u[1] * .5, zz),
               (d0[0] + u[0] * .5, d0[1] + u[1] * .5, zz),
               (d0[0] + u[0] * .5, d0[1] + u[1] * .5, zz + .05),
               (d0[0] - u[0] * .5, d0[1] - u[1] * .5, zz + .05), color="#4a4f4c")
    t = d0 + nrm * .012
    s = .16
    m.tri("flat", np.array([[t[0] - u[0] * s, t[1] - u[1] * s, z + 1.30],
                            [t[0] + u[0] * s, t[1] + u[1] * s, z + 1.30],
                            [t[0], t[1], z + 1.30 + s * 1.7]]), None, "#d8b62e")


def _flowerbeds(m):
    """two kerbside flower beds in the grass verge of 18-та, by the post office"""
    spots = [(-1834.6, 7182.0), (-1821.6, 7169.0)]
    for i, (x, y) in enumerate(spots):
        g = Point(x, y).buffer(1.6)
        if not INNER.contains(Point(x, y)) or not _free(g, .3):
            continue
        r = rng(CELL, "bed", i)
        w, h = 2.8, 1.0
        a = math.radians(-45.0)
        u = np.array([math.cos(a), math.sin(a)]); nrm = np.array([-u[1], u[0]])
        c0 = np.array([x, y])
        ring = _ccw([(c0 + u * su + nrm * sn)[:2] for su, sn in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))])
        z = float(ground(x, y))
        m.drape("soil", Polygon(ring), .06, 1.5, "#6f6049")
        for k in range(4):                                    # concrete kerb stones
            su = -w / 2 + (k + .5) * w / 4
            p = c0 + u * su + nrm * (h / 2 + .08)
            m.box("kerb", (p[0], p[1], z + .07), (w / 4 - .05, .14, .14), math.degrees(a), "#a8a49a")
            p = c0 + u * su - nrm * (h / 2 + .08)
            m.box("kerb", (p[0], p[1], z + .07), (w / 4 - .05, .14, .14), math.degrees(a), "#a8a49a")
        for k in range(12):                                   # low bushes, a few in bloom
            su = r.uniform(-w / 2 + .3, w / 2 - .3)
            sn = r.uniform(-h / 2 + .22, h / 2 - .22)
            p = c0 + u * su + nrm * sn
            s = r.uniform(.26, .44)
            hh = r.uniform(.20, .34)
            if r.random() < .30:
                col = r.choice(["#7c6a4a", "#8a4a52", "#96702e", "#6e5a70"])   # dead-head blooms
            else:
                col = r.choice(["#5c6b48", "#66754e", "#55644a", "#6f7a54"])   # dull bush green
            m.box("fabric", (p[0], p[1], z + hh * .5 - .04), (s, s * r.uniform(.8, 1.0), hh), r.uniform(0, 90), col)


# ---------------------------------------------------------------- place

def place(cell):
    """standing objects; skipped where a lane or a building is in the way"""
    r = rng(CELL, "place")
    # cars in front of the garage doors
    for b in D.buildings:
        if b["cell"] != CELL or b["kind"] not in ("garage", "garages"):
            continue
        rr = rng(b["id"], "car")
        ncar = 2 if b["area"] > 50 else 1
        ed = b.main_edge() or {}
        i = ed.get("i")
        if i is None:
            continue
        ring = b["ring"]
        p, q = np.asarray(ring[i % len(ring)], float), np.asarray(ring[(i + 1) % len(ring)], float)
        u = q - p; L = float(np.hypot(*u)); u = u / L
        n = np.array([u[1], -u[0]])
        c = np.asarray(b["centre"], float)
        if Point(*((p + q) / 2 + n)).distance(Point(*c)) < Point(*((p + q) / 2)).distance(Point(*c)):
            n = -n
        for k in range(ncar):
            if rr.random() > .7:
                continue
            s = rr.uniform(-L / 2 + 1.5, L / 2 - 1.5)
            p0 = (p + q) / 2 + u * s + n * rr.uniform(2.6, 4.2)
            rot = math.degrees(math.atan2(*u)) + (180 if rr.random() < .5 else 0)
            if not INNER.contains(Point(*p0)) or not _free(_rect(p0[0], p0[1], rot, 2.15, .95), .3):
                continue
            name = rr.choice(["vaz", "logan", "hatch5", "punto", "compact", "wagon", "saloon"])
            yield "vehicles/" + name, float(p0[0]), float(p0[1]), float(ground(*p0)), rot, 1.0
    # benches under the street trees that stand by a pavement
    pav = _data()[1].get("pavement")
    if pav is not None and not pav.is_empty:
        trees = [p for p in D.points.get("tree", []) if p.get("cell") == CELL]
        for i, t in enumerate(trees):
            if i % 5:
                continue
            p = Point(t["x"], t["y"])
            near = p.buffer(7.0)
            if not pav.intersects(near) or not INNER.contains(p):
                continue
            if any(g is not None and not g.is_empty and g.contains(p) for g in (_data()[1].get(k) for k in ("building", "carriageway"))):
                continue
            x, y = R.push_out(t["x"], t["y"] + 1.6) or (t["x"], t["y"] + 1.6)
            if not _free(Point(x, y).buffer(.6)):
                continue
            rot = r.uniform(0, 360)
            yield "furniture/bench_iron", float(x), float(y), float(ground(x, y)) + .06, rot, 1.0
    # by the post office: bench on the verge, bin and post box on the footway of 18-та
    for name, x, y, dz, rot in (("furniture/bench_iron", -1830.2, 7174.8, .06, 315.0),
                                ("furniture/bin_steel", -1831.9, 7173.1, .06, 300.0),
                                ("furniture/postbox", -1832.4, 7172.6, .06, 225.0)):
        if INNER.contains(Point(x, y)) and not R.in_lane(x, y, .3) and _nbh().distance(Point(x, y)) > .35:
            yield name, x, y, float(ground(x, y)) + dz, rot, 1.0