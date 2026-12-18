"""c11_08: the Кюстендил street shop-front row, the big Хиподрум courts (бл. 101, 106, 107,
142А, 146), the old village houses along Проф. д-р Димитър Атанасов and the Видлич 48 cafe.

What the generic modules leave empty and this adds (lod 0):
  - worn gravel desire paths from the slab and 1990s-block entrances across the courts,
    stopping where the pavement begins (people never walk on the flagged path);
  - clothes lines in the back courts of бл. 106 / 107;
  - small fenced vegetable plots by the 1930s-60s houses on Атанасов / Искърски пролом;
  - a timber deck + awning terrace for the cafe at Видлич 48;
  - place(): benches by the big entrances and at the playground, fruit trees in the
    old-house gardens.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

_PATH_DZ = 0.09          # gravel above the terrain; grass surface is at +0.06
_PATH_W = 1.4
_CL_H = 2.1              # clothes-line post height
_CLOTH = ["#c8c2b4", "#7a8894", "#a4543e", "#d8d2c0", "#5f7465", "#b9b4a9", "#8a6a42"]


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    """surface class at x, y ('grass', 'yard', 'pavement', None, ...)"""
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, p):
            return k
    return None


def _free(sf, x, y):
    """True where a person/object may stand: not a road, not a building, not water."""
    if R.in_lane(x, y):
        return False
    c = _cls(sf, x, y)
    return c in ("grass", "yard", "wood", "path_paved", "path_unpaved", "pavement", "bare", "playground", "parking")


_RAISED = ("pavement", "path_paved", "cycleway", "steps")


def _z(sf, x, y):
    """top of the surface an object stands on."""
    return ground(x, y) + (.13 if _cls(sf, x, y) in _RAISED else .06)


def _entrance_pts(b):
    """(x, y, outward normal) of every mapped entrance of a building."""
    ring, out = b["ring"], []
    for e in b.get("entrances", []):
        i = e.get("edge")
        if i is None or i >= len(ring):
            continue
        p, q = np.array(ring[i], float), np.array(ring[(i + 1) % len(ring)], float)
        t = float(e.get("at") or 0) / max(1e-6, math.dist(p, q))
        x, y = p + (q - p) * min(max(t, 0), 1)
        d = q - p
        n = np.array([d[1], -d[0]])
        n /= np.linalg.norm(n) or 1
        c = np.array([x, y])
        # outward = away from the centroid
        cen = np.array(Polygon(b["ring"]).centroid.coords[0])
        if np.dot(n, c - cen) < 0:
            n = -n
        out.append((x, y, n))
    return out


def _path(m, sf, cell, p0, n, stop_at, max_len=45.0):
    """gravel desire path from p0 along n until it reaches a traffic lane or one of `stop_at`."""
    pts = [(p0[0] + n[0] * 1.2, p0[1] + n[1] * 1.2)]
    for s in np.arange(2.0, max_len, 2.0):
        x, y = p0[0] + n[0] * s, p0[1] + n[1] * s
        if R.in_lane(x, y) or (stop_at and _cls(sf, x, y) in stop_at):
            break
        c = _cls(sf, x, y)
        if c in ("carriageway", "building", "water", "tram_bed", "parking"):
            return
        pts.append((x, y))
    if len(pts) < 2:
        return
    r = rng(pts[0][0], pts[0][1], "desire")
    # slight wander so it is not a ruler line
    jit = np.array([-n[1], n[0]])
    pts = [(x + jit[0] * r.uniform(-.5, .5) * (i % 2), y + jit[1] * r.uniform(-.5, .5) * (i % 2)) for i, (x, y) in enumerate(pts)]
    bx = D.cells[cell]["bounds"]
    g = shapely.intersection(LineString(pts).buffer(_PATH_W / 2, cap_style=2, join_style=2),
                             shapely.box(bx[0] - 2, bx[1] - 2, bx[2] + 2, bx[3] + 2))
    if g.is_empty:
        return
    m.drape("gravel", g, dz=_PATH_DZ, step=2.0)


def _clothes_line(m, a, b, r, n_cloth=3):
    """two posts + two lines + a few hanging cloths between a=(x,y) and b=(x,y)."""
    za, zb = ground(*a) + .06, ground(*b) + .06
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + _CL_H)], .035, 5)
    for h in (1.55, 1.95):
        m.tube("metal", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .008, 4, caps=False)
    L = math.dist(a, b)
    for k in range(n_cloth):
        if r.random() < .35:
            continue
        t = .15 + .7 * r.random()
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 1.55
        w, hgt = r.uniform(.5, .9), r.uniform(.6, 1.1)
        m.quad("fabric", (x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z - hgt), (x - w / 2, y, z - hgt),
               r.choice(_CLOTH))


def _garden(m, sf, r, cx, cy, w, d, rot):
    """small fenced vegetable plot: low wooden fence + soil bed inside."""
    a = math.radians(rot)
    C, S = math.cos(a), math.sin(a)
    corners = [(cx + u * C - v * S, cy + u * S + v * C) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    if not all(_free(sf, x, y) for x, y in corners):
        return
    z = ground(cx, cy)
    top = z + .12
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        n = max(2, int(math.dist(p, q) / 1.5))
        for k in range(n + 1):
            x, y = p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n
            m.tube("wood", [(x, y, z + .02), (x, y, top + .55)], .03, 4)
        for h in (.3, .55):
            m.tube("metal", [(p[0], p[1], top + h), (q[0], q[1], top + h)], .006, 4, caps=False)
    m.drape("soil", shapely.geometry.Polygon(corners), dz=.14, step=2.0)


def _front(b):
    """(anchor_x, anchor_y, outward dir): first entrance, else the wall side facing the
    nearest road (some shops/kindergartens have no mapped entrance)."""
    eps = _entrance_pts(b)
    if eps:
        return eps[0]
    cen = np.array(Polygon(b["ring"]).centroid.coords[0])
    best, bp = 1e9, None
    for r in R.drivable():
        for p in r["pts"]:
            d = math.dist((cen[0], cen[1]), (p[0], p[1]))
            if d < best:
                best, bp = d, (p[0], p[1])
    if bp is None:
        return None
    v = np.array(bp) - cen
    v /= np.linalg.norm(v) or 1
    ring = np.array(b["ring"], float)
    k = int(np.argmin(np.linalg.norm(ring - np.array(bp), axis=1)))
    return ring[k][0], ring[k][1], v


def _terrace(m, sf, r, b, depth=3.6, width=7.0):
    """timber deck + awning in front of the entrance (or the road side) of a cafe."""
    eps = _front(b)
    if not eps:
        return
    (x, y, n) = eps
    cx, cy = x + n[0] * (depth / 2 + .4), y + n[1] * (depth / 2 + .4)
    t = np.array([-n[1], n[0]])
    corners = [(cx + n[0] * u * depth / 2 + t[0] * v * width / 2,
                cy + n[1] * u * depth / 2 + t[1] * v * width / 2)
               for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if not all(_free(sf, px, py) for px, py in corners):
        return
    z = ground(cx, cy) + .08
    m.drape("wood", shapely.geometry.Polygon(corners), dz=.08, step=2.0)
    # four posts at the outer edge + a fabric awning sloping down to the street
    for s in (-1, 1):
        px, py = cx + n[0] * depth / 2 * .92 + t[0] * s * width * .42, cy + n[1] * depth / 2 * .92 + t[1] * s * width * .42
        m.tube("metal", [(px, py, z), (px, py, z + 2.6)], .05, 5)
    for s in (-1, 1):
        a = (cx + n[0] * depth / 2 * .92 + t[0] * s * width * .46, cy + n[1] * depth / 2 * .92 + t[1] * s * width * .46, z + 2.6)
        bpt = (cx - n[0] * depth / 2 * .95 + t[0] * s * width * .46, cy - n[1] * depth / 2 * .95 + t[1] * s * width * .46, z + 2.15)
        m.tube("metal", [a, bpt], .03, 4, caps=False)
    aw = [(cx + n[0] * depth / 2 * .92 - t[0] * width * .46, cy + n[1] * depth / 2 * .92 - t[1] * width * .46, z + 2.6),
          (cx + n[0] * depth / 2 * .92 + t[0] * width * .46, cy + n[1] * depth / 2 * .92 + t[1] * width * .46, z + 2.6),
          (cx - n[0] * depth / 2 * .95 + t[0] * width * .46, cy - n[1] * depth / 2 * .95 + t[1] * width * .46, z + 2.15),
          (cx - n[0] * depth / 2 * .95 - t[0] * width * .46, cy - n[1] * depth / 2 * .95 - t[1] * width * .46, z + 2.15)]
    m.quad("fabric", aw[0], aw[1], aw[2], aw[3], r.choice(("#c8bfa8", "#9aA08e", "#b06a4e")))


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}

    # ---- desire paths from the big blocks toward the courts / street side
    for bid in ("w166217928", "w166217933", "w166218165", "w166218159",
                "w166217906", "w1057389978", "w166215882", "w166216883", "w166217171"):
        b = bs.get(bid)
        if not b:
            continue
        r = rng(bid, "path")
        for (x, y, n) in _entrance_pts(b):
            if r.random() < .3:
                continue
            _path(m, sf, cell, (x, y), n, ("pavement", "path_paved"), 40)

    # ---- clothes lines in the courts of бл. 106 / 107 (the long slabs)
    for bid, ang in (("w166217928", 25), ("w166217933", -10), ("w166218165", 60)):
        b = bs.get(bid)
        if not b:
            continue
        r = rng(bid, "cl")
        eps = _front(b)
        if eps:
            (x, y, n) = eps
            base = np.array([x, y]) + n * 6.5
            if not _free(sf, *base):
                continue
            for k in range(2):
                a = math.radians(ang + 90 * k + r.uniform(-8, 8))
                d = np.array([math.cos(a), math.sin(a)]) * r.uniform(4.5, 6.5)
                p, q = base - d / 2, base + d / 2
                if _free(sf, *p) and _free(sf, *q):
                    _clothes_line(m, tuple(p), tuple(q), r)

    # ---- little fenced gardens by the old detached houses (Атанасов / Искърски пролом)
    for bid, (w, d, rot) in (("w1329565698", (7, 5, 12)), ("w338973711", (6, 4.5, 75)),
                             ("w988392677", (8, 5, -20)), ("w1329563803", (6, 5, 40))):
        b = bs.get(bid)
        if not b:
            continue
        r = rng(bid, "garden")
        eps = _entrance_pts(b)
        if eps:
            (x, y, n) = eps[0]
            base = np.array([x, y]) + n * r.uniform(5, 8)
        else:
            cen = np.array(Polygon(b["ring"]).centroid.coords[0])
            base = cen + np.array([r.uniform(-4, 4), -r.uniform(5, 8)])
        if _free(sf, *base):
            _garden(m, sf, r, base[0], base[1], w, d, rot + r.uniform(-6, 6))

    # ---- cafe terrace at Видлич 48
    b = bs.get("w312452340")
    if b:
        _terrace(m, sf, rng("w312452340", "terrace"), b)


def place(cell):
    sf = _sf(cell)
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}

    # ---- a bench by each big-block entrance, facing the court
    for bid in ("w166217928", "w166217933", "w166218165", "w166218159", "w166217906"):
        b = bs.get(bid)
        if not b:
            continue
        r = rng(bid, "bench")
        for (x, y, n) in _entrance_pts(b):
            xx, yy = x + n[0] * 3.2, y + n[1] * 3.2
            if not _free(sf, xx, yy):
                continue
            rot = math.degrees(math.atan2(n[1], n[0]))            # bench faces away from the wall
            yield "furniture/bench", xx, yy, _z(sf, xx, yy), rot, 1.0
            break

    # ---- a bench by the playground (mapped point, no OSM bench there)
    for p in D.points.get("playground", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        r = rng(x, y, "playbench")
        for a in range(0, 360, 45):
            aa = math.radians(a)
            xx, yy = x + math.cos(aa) * 8, y + math.sin(aa) * 8
            if _free(sf, xx, yy):
                yield "furniture/bench", xx, yy, _z(sf, xx, yy), a + 180, 1.0
                break

    # ---- fruit trees in the gardens of the old houses (every yard here has one)
    bx = D.cells[cell]["bounds"]
    for bid in ("w1329565698", "w338973711", "w988392677", "w1329563803", "w312452340"):
        b = bs.get(bid)
        if not b:
            continue
        r = rng(bid, "tree")
        cen = np.array(Polygon(b["ring"]).centroid.coords[0])
        for k in range(2):
            a = r.uniform(0, 2 * math.pi)
            rad = r.uniform(.95, 1.4)                    # just outside the walls, in the yard
            x = cen[0] + math.cos(a) * b["box"][0] / 2 * rad
            y = cen[1] + math.sin(a) * b["box"][1] / 2 * rad
            if not (bx[0] - 2 <= x <= bx[2] + 2 and bx[1] - 2 <= y <= bx[3] + 2):
                continue
            if not _free(sf, x, y):
                continue
            yield "trees/fruit", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(.8, 1.15)