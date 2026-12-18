"""c25_-8 (Vitosha NE): the garage co-op quarter.
Sheet-steel fencing around the construction sites, gravel aprons around the
garage blocks, worn dirt paths from the two gates into the yards, a site
container with spoil bags, and benches and bins under the courtyard trees."""
import math
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, roads, cell_box

Z_PATH = 0.05                    # worn dirt above the yard (0.06 is the yard surface)
Z_GRAVEL = 0.09                  # gravel apron above the yard
FENCE_H = 2.2                    # site fence height
SHEET = ["#5f7482", "#8d9094", "#7a6a52", "#68767e", "#8f9294"]   # faded site sheets
BLOCK = ("building", "cut", "carriageway", "water", "tram_bed")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06}


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _ok(sf, x, y):
    return _cls(sf, x, y) not in BLOCK and not roads.in_lane(x, y)


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _apron(m, sf, box, bid, reach):
    """gravel around one garage block, minus road, buildings and the block itself"""
    poly = Polygon(D.by_id[bid]["ring"])
    g = poly.buffer(reach, join_style=1).difference(poly)
    for k in ("carriageway", "building", "pavement"):
        q = sf.get(k)
        if q is not None: g = g.difference(q)
    g = g.intersection(box)
    if g.is_empty or g.area < 4: return
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        if q.area > 4: m.drape("gravel", q, dz=Z_GRAVEL, step=2)


def _path(m, sf, pts, w=1.5):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    for k in ("building", "carriageway"):
        q = sf.get(k)
        if q is not None: g = g.difference(q)
    if g.is_empty: return
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        if q.area > 1: m.drape("soil", q, dz=Z_PATH, step=2)


def _fence(m, sf, ring, box, lod, r):
    """Posts and sheet panels along one closed ring; a panel whose middle stands in
    a traffic lane, inside a building, or within 1.3 m of the cell border is left
    open (the site drive, wall corners, and the border the neighbour cell fences)."""
    b = sf.get("building")
    bx0, by0, bx1, by1 = box.bounds
    pts = list(ring)
    if pts and pts[0] != pts[-1]: pts = pts + [pts[0]]
    for i in range(len(pts) - 1):
        a = np.asarray(pts[i], float); b_ = np.asarray(pts[i + 1], float)
        L = float(np.linalg.norm(b_ - a))
        if L < 0.2: continue
        n = max(1, int(round(L / 2.5)))
        for k in range(n):
            p0 = a + (b_ - a) * (k / n); p1 = a + (b_ - a) * ((k + 1) / n)
            mid = (p0 + p1) / 2
            if any(roads.in_lane(q[0], q[1], 0.1) for q in (p0, p1, mid)): continue
            if min(mid[0] - bx0, bx1 - mid[0], mid[1] - by0, by1 - mid[1]) < 1.3: continue
            if b is not None and (shapely.covers(b, Point(mid[0], mid[1])) or shapely.covers(b, Point(p0[0], p0[1]))): continue
            z0 = float(ground(p0[0], p0[1])); z1 = float(ground(p1[0], p1[1]))
            if lod == 0:
                m.box("metal_dark", (p0[0], p0[1], z0 + FENCE_H / 2 - 0.05),
                      (0.09, 0.09, FENCE_H + 0.1), color="#4a4d50")
            col = SHEET[r.randrange(len(SHEET))]
            m.quad("metal", (p0[0], p0[1], z0 + 0.06), (p1[0], p1[1], z1 + 0.06),
                   (p1[0], p1[1], z1 + FENCE_H), (p0[0], p0[1], z0 + FENCE_H), color=col)
            m.quad("metal", (p1[0], p1[1], z0 + 0.06), (p0[0], p0[1], z1 + 0.06),
                   (p0[0], p0[1], z1 + FENCE_H), (p1[0], p1[1], z1 + FENCE_H), color=col)


def build(cell, m, lod):
    if cell != "c25_-8": return
    sf = surfaces(cell)
    box = cell_box(cell)
    r = rng(cell, "ground")

    # ---- sheet-steel fencing around the construction sites ------------------------
    # (w1459340295 straddles the c25_-7 border: buffer-then-clip leaves only the
    # half that stands here, left open at the border for the neighbour's panels;
    # panels also stay open where a drive or a house crosses the ring)
    for a in D.areas:
        if (a.get("kind") or "") != "landuse=construction": continue
        poly = Polygon(a["ring"]).buffer(3.0, join_style=1).intersection(box)
        if poly.is_empty: continue
        polys = poly.geoms if hasattr(poly, "geoms") else [poly]
        for q in polys:
            if q.area < 40 or q.length < 25: continue
            _fence(m, sf, q.exterior.coords, box, lod, r)

    # ---- gravel aprons at the two garage blocks ---------------------------------
    _apron(m, sf, box, "w461241726", 6.0)
    _apron(m, sf, box, "m2337816887", 4.0)
    _apron(m, sf, box, "w461992154", 4.0)

    # ---- worn paths from the gates into the quarter ------------------------------
    _path(m, sf, [(3287.96, -3184.66), (3289.5, -3175), (3291, -3166)])          # north gate
    _path(m, sf, [(3349.45, -3021.17), (3345, -3032), (3342, -3044)])            # lift gate
    _path(m, sf, [(3351.01, -3089.36), (3360, -3096), (3370, -3104), (3376, -3110)])   # garage gate
    _path(m, sf, [(3310, -3060), (3322, -3068), (3332, -3078)])                  # through the middle

    # ---- a couple of flat stones where the paths meet the gates -------------------
    r = rng(cell, "stones")
    if lod == 0:
        for x, y in ((3288.5, -3183.0), (3350.0, -3088.0)):
            for _ in range(3):
                sx = x + r.uniform(-1.2, 1.2); sy = y + r.uniform(-1.2, 1.2)
                if not _ok(sf, sx, sy): continue
                s = r.uniform(0.5, 0.8)
                m.box("concrete", (sx, sy, float(ground(sx, sy)) + 0.05), (s * 1.6, s, 0.09),
                      rot=r.uniform(0, 180), color="#a9a49a", bottom=False)


def place(cell):
    if cell != "c25_-8": return
    sf = surfaces(cell)
    r = rng(cell, "props")
    box = cell_box(cell)

    # ---- benches and bins under the mapped trees in the courtyards ---------------
    trees = [p for p in D.points.get("tree", [])
             if box.contains(Point(p["x"], p["y"])) and (p.get("crown") or 0) >= 6]
    r.shuffle(trees)
    n = 0
    for p in trees:
        if n >= 3: break
        x, y = p["x"], p["y"]
        if not _ok(sf, x, y): continue
        for a in [r.uniform(0, 2 * math.pi) for _ in range(4)]:
            bx, by = x + math.cos(a) * 1.9, y + math.sin(a) * 1.9
            if not _ok(sf, bx, by): continue
            rot = r.uniform(0, 360)
            yield "furniture/bench", bx, by, _z(sf, bx, by), rot, 1.0
            tx, ty = bx + math.cos(a + 1.9) * 1.1, by + math.sin(a + 1.9) * 1.1
            if _ok(sf, tx, ty):
                yield "furniture/bin_steel", tx, ty, _z(sf, tx, ty), rot, 1.0
            n += 1
            break

    # ---- a site container and spoil bags inside the fenced site --------------------
    for x, y in ((3276.0, -3150.0), (3272.0, -3146.0), (3290.0, -3144.0)):
        if box.contains(Point(x, y)) and _ok(sf, x, y):
            yield "furniture/container", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0
            break
    for x, y in ((3270.5, -3163.0), (3257.0, -3163.5), (3300.0, -3125.0)):
        if box.contains(Point(x, y)) and _ok(sf, x, y):
            yield "furniture/trashbag", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.85, 1.1)

    # ---- a bench by the garage gate where the co-op members meet ------------------
    x, y = 3352.6, -3087.6
    if _ok(sf, x, y):
        yield "furniture/bench", x, y, _z(sf, x, y), 300.0, 1.0