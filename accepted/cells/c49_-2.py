"""c49_-2: the old БНБ printing-plant yard - big prefab halls, a service road between them,
a small house at the south end. Worn gravel paths from every door to the pavement,
informal worker parking in the yard, containers and bins at the plant doors."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "steps")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "yard": .06, "playground": .06, "pitch": .06, "flowerbed": .06}


def cls_at(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k in _BLOCK: continue
        if g is not None and shapely.covers(g, pt): return k
    return None


def z_at(sf, x, y):
    return float(ground(x, y)) + _DZ.get(cls_at(sf, x, y), 0.0)


_RT = {}


def road_dir(x, y):
    """Degrees of the nearest drivable road at this point (for parking / bench orientation)."""
    if "t" not in _RT:
        L = [(R.line(r), r) for r in R.drivable()]
        _RT["t"] = (shapely.STRtree([g for g, _ in L]), L)
    T, L = _RT["t"]
    ln, r = L[T.nearest(Point(x, y))]
    q = nearest_points(Point(x, y), ln)[1]
    r2 = shapely.line_interpolate_point(ln, min(shapely.line_locate_point(ln, q) + 2.0, ln.length))
    return math.degrees(math.atan2(r2.y - q.y, r2.x - q.x))


def door_point(b):
    """(x, y, normal_deg) just outside the most road-facing wall, or at a mapped entrance."""
    E = {e["i"]: e for e in (b.edges or [])}
    ents = b.entrances or []
    if ents:
        e0 = ents[0]; i = e0["edge"]; ed = E.get(i)
        p = b.ring[i]; q = b.ring[(i + 1) % len(b.ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
        at = e0.get("at") or L / 2
        mx, my = p[0] + dx * at / L, p[1] + dy * at / L
        nx, ny = (ed["normal"] if ed else (-dy / L, dx / L))
        return mx + nx * 1.6, my + ny * 1.6, math.degrees(math.atan2(ny, nx))
    best = None
    for i, e in enumerate(b.edges or []):
        if e.get("party", 0) > .5: continue
        p = b.ring[i]; q = b.ring[(i + 1) % len(b.ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        nx, ny = e["normal"]
        rd = e.get("road_dist", 99)
        if best is None or rd < best[0]: best = (rd, mid[0] + nx * 1.6, mid[1] + ny * 1.6, math.degrees(math.atan2(ny, nx)))
    if best is None: return b.centre[0], b.centre[1], 0.0
    return best[1], best[2], best[3]


def worn_path(m, sf, r, a, b, width=2.0, mat="gravel", dz=0.02, jit=0.7,
              ok=("industrial", "yard", "grass", "bare", "pavement", "path_paved")):
    """A trodden line from a to b, broken into runs that stay on the allowed ground."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    if d < 3 or d > 95: return
    n = max(2, int(d / 4))
    pts = []
    for i in range(n + 1):
        t = i / n
        jx, jy = (r.uniform(-jit, jit), r.uniform(-jit, jit)) if 0 < i < n else (0, 0)
        pts.append((a[0] + (b[0] - a[0]) * t + jx, a[1] + (b[1] - a[1]) * t + jy))
    run = []
    for p in list(pts) + [None]:
        if p is not None and cls_at(sf, *p) in ok:
            run.append(p)
        else:
            if len(run) > 1: m.drape(mat, LineString(run).buffer(width / 2), dz, 2.0)
            run = [p] if (p is not None and cls_at(sf, *p) in ok) else []


def pave_union(sf):
    g = [sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None]
    u = shapely.union_all(g) if g else Polygon()
    if u.is_empty:
        g = [sf[k] for k in ("carriageway",) if sf.get(k) is not None]
        u = shapely.union_all(g) if g else Polygon()
    return u


IDS = ("w166109693", "w208386755", "w166109750", "w208386368", "m2811818007")
HALLS = ("w166109693", "w208386755", "w166109750")


def _tint(c, f):
    c = c.lstrip("#"); v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, int(x * f))):02x}" for x in v)


def plug_hall_doors(m, b, lod, box):
    """On a sloping site the hall's loading doors are cut at v = zg - z0, where the shared
    builder only fits a shutter leaf when v < 1: the openings stay open holes with the roof
    teeth showing through. Fit the shutter leaves here, same bays as the builder cuts.
    Only bays fully inside `box` (the cell + a margin) are built - these buildings hang
    over the cell edge and the check keeps cell geometry inside the cell."""
    if lod > 0: return
    z0, zg = b.z0, b.zg; z1 = zg + b.height; H = z1 - zg
    ring = b.ring
    cand = [e for e in (b.edges or []) if e.get("party", 0) < .5]
    if not cand: return
    i_w = min(cand, key=lambda e: e.get("road_dist", 99))["i"]
    p0, p1 = ring[i_w], ring[(i_w + 1) % len(ring)]
    wl = LineString([p0, p1])
    inter = wl.intersection(box)
    parts = [g for g in getattr(inter, "geoms", [inter]) if g.geom_type == "LineString" and g.length > .5]
    if not parts: return
    seg = max(parts, key=lambda g: g.length)
    u0 = shapely.line_locate_point(wl, shapely.Point(seg.coords[0])); u1 = u0 + seg.length
    w = Wall(p0, p1, z0, z1)
    if w.L < 1.2: return
    col = "#77857b"
    n = max(1, round(w.L / 8)); s = w.L / n
    for k in range(n):
        wd = min(3.6, s - 1.5)
        if wd < 1.0: continue
        u = k * s + (s - wd) / 2
        if u - .12 < u0 or u + wd + .12 > u1: continue
        v = zg - z0; h = min(3.6, H - 1.6)
        if h < 1.0: continue
        m.block("concrete", w, u - .1, v, wd + .2, .12, -.16, .02, "#a19d93")
        m.block("concrete", w, u - .1, v, .1, h, -.16, .02, "#a19d93")
        m.block("concrete", w, u + wd, v, .1, h, -.16, .02, "#a19d93")
        m.panel("pvc", w, u, v, wd, h, -.14, _tint(col, .8))
        kk = max(4, int(h / .4)); bh = h / kk
        for i in range(kk):
            m.panel("pvc", w, u, v + i * bh + bh * .06, wd, bh * .82, -.12,
                    _tint(col, 1.12 if i % 2 else .86))
        m.block("metal_dark", w, u, v, wd, .12, -.13, -.05, "#43474a")


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell); r = rng(cell, "a9paths")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    box = shapely.box(x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5)
    for i in HALLS: plug_hall_doors(m, D.by_id[i], lod, box)
    U = pave_union(sf)
    for i in IDS:
        b = D.by_id[i]
        ax, ay, ang = door_point(b)
        # worn work apron in front of every plant door: gravel, tangent to the wall
        a = math.radians(ang)
        nx, ny = math.cos(a), math.sin(a); tx, ty = -ny, nx
        w = 5.0 if i in HALLS else 3.0
        ln = LineString([(ax - tx * w + nx * .8, ay - ty * w + ny * .8),
                         (ax + tx * w + nx * .8, ay + ty * w + ny * .8)])
        g = ln.buffer(2.2, cap_style=2).intersection(box)
        if not g.is_empty: m.drape("gravel", g, .02, 2.0)
    # worn gravel patches where trucks turn and stand: breaks up the flat yard
    bldu = shapely.union_all([D.by_id[i].poly() for i in IDS])
    for _ in range(7):
        gx = r.uniform(x0 + 6, x1 - 6); gy = r.uniform(y0 + 6, y1 - 6)
        if cls_at(sf, gx, gy) not in ("industrial", "yard", "bare"): continue
        if shapely.distance(bldu, Point(gx, gy)) < 4.0: continue
        rad = r.uniform(4.0, 9.0)
        g = Point(gx, gy).buffer(rad, resolution=8).intersection(box)
        if not g.is_empty: m.drape("gravel", g, .015, 4.0)
        if U.is_empty: continue
        q = nearest_points(Point(ax + nx * 1.2, ay + ny * 1.2), U)[1]
        worn_path(m, sf, r, (ax + nx * 1.2, ay + ny * 1.2), (q.x, q.y), 2.6 if i == "w166109693" else 2.0)


def place(cell):
    sf = surfaces(cell); r = rng(cell, "a9place")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    trees = [Point(p["x"], p["y"]) for p in D.points.get("tree", [])
             if x0 - 6 < p["x"] < x1 + 6 and y0 - 6 < p["y"] < y1 + 6]
    bld = sf.get("building")
    out = []
    # informal worker parking: gravel yard, out of the lanes, not on the mapped pavement
    CAR = ["compact", "hatch", "logan", "saloon", "wagon", "punto", "tucson", "merc", "minivan", "ducato"]
    kept = []
    cand = []
    for gx in np.arange(x0 + 5, x1 - 3, 5.0):
        for gy in np.arange(y0 + 5, y1 - 3, 5.0):
            c = cls_at(sf, gx, gy)
            if c not in ("industrial", "yard", "bare"): continue
            if R.in_lane(gx, gy, 2.5): continue
            if bld is not None and shapely.distance(bld, Point(gx, gy)) < 2.5: continue
            if trees and min(shapely.distance(t, Point(gx, gy)) for t in trees) < 2.6: continue
            cand.append((float(gx), float(gy)))
    for gx, gy in r.sample(cand, min(len(cand), 40)):
        if len(kept) >= 10: break
        if any(math.hypot(gx - kx, gy - ky) < 8.0 for kx, ky in kept): continue
        kept.append((gx, gy))
        out.append(("vehicles/" + r.choice(CAR), gx, gy, float(ground(gx, gy)), road_dir(gx, gy) + r.uniform(-4, 4), 1.0))
    # bins, a waste container and a bench where people actually stand
    for i, n in (("w166109693", 2), ("w208386755", 1), ("w208386368", 1), ("w166109750", 1)):
        b = D.by_id[i]
        ax, ay, ang = door_point(b)
        a = math.radians(ang)
        nx, ny = math.cos(a), math.sin(a); sx, sy = -ny, nx
        for k in range(n):
            bx, by = ax + nx * (3.0 + 2.2 * k) + sx * (2.5 - 5.0 * k), ay + ny * (3.0 + 2.2 * k) + sy * (2.5 - 5.0 * k)
            if cls_at(sf, bx, by) in (None, "building", "carriageway") or R.in_lane(bx, by, 1.0): continue
            nm = "furniture/container_green" if (i == "w166109693" and k == 0) else "furniture/bin_steel"
            out.append((nm, bx, by, z_at(sf, bx, by), ang + 90, 1.0))
    b = D.by_id["w208386368"]
    ax, ay, ang = door_point(b)
    a = math.radians(ang)
    bx, by = ax + math.cos(a) * 5.0 - math.sin(a) * 4.0, ay + math.sin(a) * 5.0 + math.cos(a) * 4.0
    if cls_at(sf, bx, by) not in (None, "building", "carriageway"):
        out.append(("furniture/bench", bx, by, z_at(sf, bx, by), ang, 1.0))
        out.append(("furniture/bike_rack", bx - math.cos(a) * 1.2 - math.sin(a) * 2.0, by - math.sin(a) * 1.2 + math.cos(a) * 2.0,
                    z_at(sf, bx, by), ang, 1.0))
    return out