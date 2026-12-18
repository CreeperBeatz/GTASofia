"""Cell c-3_05 (Ovcha kupel South west edge): the 66th SU school yard gets its
standard metal-bar fence with gates where the footways cross and a flag pole by
the entrance; the Любляна park keeps benches under its mapped trees; worn dirt
through the scrub path and the Naroden geroi yard; bins and a bike rack by the
16Б shops.  Nothing stands in a traffic lane or inside a building."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ground import barriers as BR

# 66. СУ yard, w437510359 (the ring continues into c-2_05; clipped to this cell)
SCHOOL_RING = [(-2223.7, -490.6), (-2253.1, -480.5), (-2364.9, -511.3), (-2365.4, -515.0),
               (-2349.0, -546.5), (-2350.0, -552.6), (-2306.9, -540.5), (-2304.4, -557.9),
               (-2190.6, -545.6), (-2131.0, -472.0), (-2140.3, -469.2), (-2223.7, -490.6)]
FENCE_H = 1.8                   # school yard fence
FLAG_H = 8.0                    # flag pole
FLAG_W, FLAG_L = 0.62, 0.95     # hanging tricolour

FLAT_COL = {"bars": "#84898e", "sheet": "#787f85", "mesh": "#9aa0a4", "picket": "#8fae94"}
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
      "wood": .06, "path_unpaved": .02, "bare": .02, "parking": 0.0, "carriageway": 0.0}
WEAR = ("#b0a48e", "#a89c86", "#cfc4ac", "#9d9480", "#c3b7a0")


def _lane(cell):
    from ks import roads as RO
    bx = D.cells[cell]["bounds"]
    near = sbox(*bx).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
          if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else None


def _clear(line, blockers):
    """Parts of the line that stay out of the blockers."""
    if blockers is None or blockers.is_empty:
        return [line]
    out = line.difference(blockers)
    geoms = out.geoms if hasattr(out, "geoms") else [out]
    return [g for g in geoms if g.geom_type == "LineString" and g.length > 0.8]


def _fence(m, line, h, kind, r, lod):
    """Fence along a line, resampled to the terrain, cut by the blockers already applied."""
    for g in line.geoms if hasattr(line, "geoms") else [line]:
        n = max(2, int(g.length / BR.STEP))
        P = np.array([[g.interpolate(g.length * k / n).x, g.interpolate(g.length * k / n).y] for k in range(n + 1)])
        z = BR._gz(P)
        if lod:
            BR._faces(m, "flat", P, z, 0, h, FLAT_COL[kind])
        elif kind == "bars":
            BR._bar_fence(m, P, z, h, lod, r)
        elif kind == "sheet":
            BR._sheet_fence(m, P, z, h, lod, r)
        elif kind == "mesh":
            BR._mesh_fence(m, P, z, h, lod, r)


def _gate(m, x, y, ang, w, r):
    BR._gate_leaf(m, x, y, float(ground(x, y)), ang, min(w, 4.0), "metal", r, 0)


def _flagpole(m, x, y, r):
    z = float(ground(x, y))
    m.drape("concrete", Point(x, y).buffer(1.4), 0.13, 2, "#b5b1a8")
    m.tube("metal", [(x, y, z + 0.1), (x, y, z + FLAG_H)], 0.055, 8, "#8d9296")
    m.tube("metal", [(x, y, z + FLAG_H), (x, y, z + FLAG_H + 0.12)], 0.075, 8, "#8d9296")
    # limp tricolour hanging from a short halyard: white / green / red
    top = z + FLAG_H - 0.25
    for i, col in enumerate(("#dcd8cd", "#3e7c4f", "#b23a30")):
        zt, zb = top - i * FLAG_W / 3, top - (i + 1) * FLAG_W / 3
        sag = 0.06 * (1 + i)
        m.quad("fabric", (x + 0.03, y, zt), (x + FLAG_L, y, zt - sag),
               (x + FLAG_L, y, zb - sag * 1.3), (x + 0.03, y, zb), col)
        m.quad("fabric", (x + 0.03, y + 0.02, zt), (x + FLAG_L, y + 0.02, zt - sag),
               (x + FLAG_L, y + 0.02, zb - sag * 1.3), (x + 0.03, y + 0.02, zb), col)


def _wear(m, poly, r, n, step):
    """Worn patches inside a mapped surface (dirt pours on an old path)."""
    for _ in range(n):
        cx = r.uniform(*poly.bounds[0::2])
        cy = r.uniform(*poly.bounds[1::2])
        s = r.uniform(0.8, 2.4)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(cx + s * (dx * ca - dy * sa), cy + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        p = shapely.Polygon(q).intersection(poly)
        if p.is_empty or p.area < 0.5:
            continue
        m.drape(r.choice(("soil", "gravel")), p, 0.04, 2, r.choice(WEAR))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    sf = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    cellbox = sbox(bx[0] + .15, bx[1] + .15, bx[2] - .15, bx[3] - .15)   # posts stay inside

    # ---- school yard fence: the area ring inside the cell, minus lanes and footways
    ring = LineString(SCHOOL_RING).intersection(cellbox)
    lane = _lane(cell)
    paths = [g for k in ("path_paved", "pavement") if (g := sf.get(k)) is not None and not g.is_empty]
    pathg = shapely.union_all(paths).buffer(1.1) if paths else None
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(sbox(*bx).buffer(30))])
    for g in (ring.geoms if hasattr(ring, "geoms") else [ring]):
        if g.geom_type != "LineString" or g.length < 3:
            continue
        free = g.difference(hs)
        for piece in _clear(LineString(free.coords) if free.geom_type == "LineString" else free, lane):
            _fence(m, piece, FENCE_H, "bars", r, lod)
        # gates where a footway crosses the ring
        if pathg is not None:
            for hit in (g.intersection(pathg).geoms if hasattr(g.intersection(pathg), "geoms") else [g.intersection(pathg)]):
                if hit.is_empty or hit.length < 0.8:
                    continue
                c = hit.centroid
                p0 = g.interpolate(max(0, g.project(c) - 1.2))
                p1 = g.interpolate(min(g.length, g.project(c) + 1.2))
                if not lod:
                    _gate(m, c.x, c.y, math.atan2(p1.y - p0.y, p1.x - p0.x), max(hit.length, 1.6), r)

    # ---- flag pole in the open yard in front of the school entrance
    yardpoly = shapely.Polygon(SCHOOL_RING)
    for fx, fy in ((-2268.0, -532.5), (-2276.0, -531.0), (-2260.0, -534.0)):
        if not hs.contains(Point(fx, fy)) and yardpoly.contains(Point(fx, fy)):
            _flagpole(m, fx, fy, r)
            break

    # ---- worn pours on the old scrub path south of the school
    pu = sf.get("path_unpaved")
    if pu is not None and not pu.is_empty and lod == 0:
        _wear(m, pu, r, 22, 4)
    # ---- worn dirt in the Naroden geroi yard between 16 / 16А / 16В
    yardbox = sbox(-2386, -446, -2362, -424)
    if lod == 0:
        _wear(m, yardbox.intersection(sf.get("yard", shapely.Polygon())), r, 10, 4)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", -2280.5, -570.5, 200),      # park, under tree (-2278,-572)
        ("furniture/bench", -2313.0, -579.5, 150),      # park, under tree (-2315,-581)
        ("furniture/bench", -2246.5, -576.5, 320),      # park, under tree (-2245,-575)
        ("furniture/bin_steel", -2283.0, -573.0, 0),    # park path corner
        ("furniture/bin_steel", -2243.5, -573.0, 60),
        ("furniture/picnic_table", -2263.0, -589.0, 35),
        ("furniture/bin_steel", -2382.0, -404.0, 0),    # 16Б shops
        ("furniture/bike_rack", -2382.5, -400.5, 90),
        ("furniture/bin_steel", -2377.0, -428.0, 20),   # 16 / 16В entrance
    ):
        yield n, x, y, float(ground(x, y)) + 0.06, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()