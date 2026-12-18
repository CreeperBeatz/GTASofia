"""c11_09: the Хиподрум rows of бл. 7-20 (1956-77, three to eight floors), the long 139 m
бл. 108, бл. 15 on Булаир, the kindergarten to the west and the restaurant at Булаир 13.

What the generic modules leave empty and this adds (lod 0):
  - worn gravel desire paths from the block entrances across the courts to the service
    road and the shops, stopping where the pavement begins;
  - clothes lines in the back courts of the three-storey brick rows (бл. 7 / 14 / 19 / 20);
  - small fenced vegetable plots behind those rows, where the old garages were;
  - a timber deck + awning terrace for the restaurant at Булаир 13;
  - place(): benches by the block entrances and the kindergarten gate.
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
    """timber deck + awning in front of the entrance (or the road side) of a restaurant."""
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
    # posts at the outer edge + a fabric awning sloping down to the street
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
    m.quad("fabric", aw[0], aw[1], aw[2], aw[3], r.choice(("#c8bfa8", "#9aa08e", "#b06a4e")))


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}

    # ---- desire paths from the blocks toward the service road / shop side
    for bid in ("w166217937", "w166218172", "w166218164", "w166218267",
                "w166218281", "w166218206", "w166219260", "w166219184"):
        b = bs.get(bid)
        if not b:
            continue
        r = rng(bid, "path")
        for (x, y, n) in _entrance_pts(b):
            if r.random() < .3:
                continue
            _path(m, sf, cell, (x, y), n, ("pavement", "path_paved"), 40)

    # ---- clothes lines in the courts of the low brick rows (бл. 7 / 14 / 19 / 20)
    for bid, ang in (("w166219184", 15), ("w166218138", -20), ("w166218416", 0), ("w166218477", 80)):
        b = bs.get(bid)
        if not b:
            continue
        r = rng(bid, "cl")
        eps = _front(b)
        if not eps:
            continue
        (x, y, n) = eps
        base = np.array([x, y]) + n * 6.0
        if not _free(sf, *base):
            continue
        for k in range(2):
            a = math.radians(ang + 90 * k + r.uniform(-8, 8))
            d = np.array([math.cos(a), math.sin(a)]) * r.uniform(4.5, 6.5)
            p, q = base - d / 2, base + d / 2
            if _free(sf, *p) and _free(sf, *q):
                _clothes_line(m, tuple(p), tuple(q), r)

    # ---- little fenced vegetable plots behind the low rows (where the old garages stood)
    for bid, (w, d, rot) in (("w166218267", (7, 5, 10)), ("w166219260", (6, 4.5, 70)), ("w166218281", (7.5, 5, -15))):
        b = bs.get(bid)
        if not b:
            continue
        r = rng(bid, "garden")
        eps = _entrance_pts(b)
        if not eps:
            continue
        (x, y, n) = eps[0]
        base = np.array([x, y]) + n * r.uniform(7, 11)
        if _free(sf, *base):
            _garden(m, sf, r, base[0], base[1], w, d, rot + r.uniform(-6, 6))

    # ---- restaurant terrace at Булаир 13
    b = bs.get("w1308738308")
    if b:
        _terrace(m, sf, rng("w1308738308", "terrace"), b)


def place(cell):
    sf = _sf(cell)
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}

    # ---- a bench by each block entrance, facing the court
    for bid in ("w166217937", "w166218172", "w166218164", "w166218267", "w166218281", "w166218206"):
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

    # ---- benches by the kindergarten gate
    b = bs.get("w166217751")
    if b:
        for (x, y, n) in ([_front(b)] if _front(b) else []):
            xx, yy = x + n[0] * 4.0, y + n[1] * 4.0
            if not _free(sf, xx, yy):
                continue
            rot = math.degrees(math.atan2(n[1], n[0]))
            yield "furniture/bench", xx, yy, _z(sf, xx, yy), rot, 1.0