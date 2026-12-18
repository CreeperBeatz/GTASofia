"""c-1_-6 (Boyana NW, Sofia): courtyard life on the pushkin boulevard side.

What this cell lacks without it:
  - a paved court and a bench in front of the 1980 four-flats at (−1941,−2768),
    the one block with a real entrance on Стоил Слатински;
  - concrete aprons at the three garage rows and the little hall;
  - worn gravel paths from the house doors to the street edge (clipped at
    pavement, lanes and walls; dz .09, above the yard patches, below pavement);
  - vegetable patches, clotheslines, fruit trees and thuja in the free yards,
    from sampled yard spots;
  - two wire garden fences with gates along the blank south fronts north of
    Стоил Слатински — the long wall the street cameras kept photographing.
lod 1 keeps only the draped sheets: under 2500 tris.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, kit
from ks import roads as RO

PATH_DZ = .09          # worn gravel: above yard patches, below pavement
APRON_DZ = .10
COURT_DZ = .10
SOIL_DZ = .075
FENCE_H = 1.25
POST_STEP = 2.6
GATE_W = 3.0
CAP = "#b5b1a8"


def _ccw(ring):
    r = [tuple(p[:2]) for p in ring]
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


def _front(b):
    """(p, q, outward n, road_dist, road name, edge length) of the free edge facing the nearest road."""
    R = _ccw(b.ring)
    E = {e["i"]: e for e in (b.get("edges") or [])}
    best = None
    for i, e in E.items():
        rd = e.get("road_dist")
        if rd is None or rd > 60 or i >= len(R): continue
        if best is None or rd < best[0]: best = (rd, i)
    if best is None: return None
    rd, i = best
    p, q = R[i], R[(i + 1) % len(R)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1e-9
    return p, q, (dy / L, -dx / L), rd, E[i].get("road"), L


def _strip(p, q, n, d0, d1, w):
    """Rectangle d0..d1 outwards from the edge p-q, w wide, centred on the edge."""
    cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    return Polygon([(cx + n[0] * d0 - n[1] * w / 2, cy + n[1] * d0 + n[0] * w / 2),
                    (cx + n[0] * d1 - n[1] * w / 2, cy + n[1] * d1 + n[0] * w / 2),
                    (cx + n[0] * d1 + n[1] * w / 2, cy + n[1] * d1 - n[0] * w / 2),
                    (cx + n[0] * d0 + n[1] * w / 2, cy + n[1] * d0 - n[0] * w / 2)])


def _diff(g, cut):
    if cut is None or cut.is_empty or g.is_empty: return g
    try: return g.difference(cut)
    except shapely.errors.GEOSException:
        return shapely.difference(g.buffer(0), cut.buffer(0), grid_size=.01)


def _cuts(cell):
    """Everything a worn path must not cover: pavement, traffic lanes, buildings."""
    S = surfaces(cell)
    cut = [S[k] for k in ("pavement", "path_paved") if k in S and S[k] is not None and not S[k].is_empty]
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    cut += [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
            if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(bx)]
    cut += [Polygon(b.ring) for b in D.buildings if b.poly().intersects(bx)]
    return shapely.union_all(cut) if cut else None


def _spots(cell, S, excl, rad, want, sep, seed):
    """Free yard spots: on yard/grass, rad clear of houses, pavement and lanes, sep apart."""
    parts = [S[k] for k in ("yard", "grass") if k in S and S[k] is not None and not S[k].is_empty]
    if not parts: return []
    g = shapely.union_all(parts)
    x0, y0, x1, y1 = g.bounds
    r = rng(cell, "spots", seed)
    near = excl.buffer(rad)
    out = []
    for x in np.arange(x0 + rad, x1 - rad, 3.):
        for y in np.arange(y0 + rad, y1 - rad, 3.):
            p = Point(x + r.uniform(-1.2, 1.2), y + r.uniform(-1.2, 1.2))
            if not g.contains(p) or excl.contains(p) or near.contains(p): continue
            if RO.in_lane(p.x, p.y, .5): continue
            if any(math.hypot(p.x - q[0], p.y - q[1]) < sep for q in out): continue
            out.append((p.x, p.y))
            if len(out) >= want: return out
    return out


def _fence(m, p, q, h=FENCE_H):
    """Wire fence: concrete posts every POST_STEP, two rails; a gate gap in the middle."""
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
    if L < 2.5: return
    ux, uy = dx / L, dy / L
    g0, g1 = (L - GATE_W) / 2, (L + GATE_W) / 2
    us = sorted(set([0., L, g0, g1, *[u for u in np.arange(POST_STEP, L, POST_STEP) if not g0 < u < g1]]))
    at = lambda u: (p[0] + ux * u, p[1] + uy * u)
    for u in us:
        x, y = at(u); zb = ground(x, y)
        m.box("concrete", (x, y, zb + h / 2 - .06), (.09, .09, h), color=CAP)
    for a, b in zip(us, us[1:]):
        if a >= g0 - 1e-6 and b <= g1 + 1e-6: continue
        ax, ay = at(a); bx, by = at(b)
        za, zb2 = ground(ax, ay), ground(bx, by)
        for v in (h * .45, h * .85):
            m.tube("metal_dark", [(ax, ay, za + v), (bx, by, zb2 + v)], .015, sides=4, caps=False)


def _south_fence(m, b, off=1.0):
    """Fence along the south-facing edge of a building, off metres out, gate in the middle."""
    R = _ccw(b.ring)
    best = None
    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
        if L < 3: continue
        n = (dy / L, -dx / L)
        if best is None or n[1] < best[0]: best = (n[1], p, q, n)
    if best is None: return
    _, p, q, n = best
    _fence(m, (p[0] + n[0] * off, p[1] + n[1] * off), (q[0] + n[0] * off, q[1] + n[1] * off))


def _clothesline(m, x, y, ang, h=2.0):
    dx, dy = math.cos(ang) * 2.5, math.sin(ang) * 2.5
    x0, y0, x1, y1 = x - dx, y - dy, x + dx, y + dy
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for (px, py, pz) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("metal", [(px, py, pz - .05), (px, py, pz + h)], .035, sides=5)
    m.tube("metal_dark", [(x0, y0, z0 + h), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + h - .22), (x1, y1, z1 + h)], .012, sides=3, caps=False)


def _veg(m, cell, x, y, ang, w=7.0, d=4.5, hedge=True):
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.drape("soil", Polygon(ring), SOIL_DZ, 2.0)
    if hedge:
        r = rng(cell, "veg", round(x, 1), round(y, 1))
        for s in (-1, 1):
            a = (x - w / 2 * ca - s * d / 2 * sa, y - w / 2 * sa + s * d / 2 * ca)
            b = (x + w / 2 * ca - s * d / 2 * sa, y + w / 2 * sa + s * d / 2 * ca)
            kit.hedge(m, [a, b], [ground(*a) + .02, ground(*b) + .02], .55, 0, r)


GARAGES = {"w171185392": 3.5, "w484820099": 4.5, "w484820101": 4.0, "w484820097": 3.5}
DOORS = ["w484817536", "w170718687", "w484817531", "w484817519", "w484817521", "w484817532",
         "w171185277", "w208375064", "w484820096", "w171185399", "w171185314", "w171185311",
         "w171185383", "w484820094", "w171185298", "w171185407", "w171185318", "w484820103",
         "w171185413", "w171185292", "w171185332"]


def build(cell, m, lod):
    S = surfaces(cell)
    cut = _cuts(cell)
    far = lod > 0
    step = 8. if far else 2.
    for bid, depth in GARAGES.items():
        b = D.by_id.get(bid)
        if not b or b["cell"] != cell: continue
        f = _front(b)
        if not f: continue
        p, q, n, rd, road, L = f
        g = _diff(_strip(p, q, n, .2, depth, L + 2.), cut)
        for part in shapely.get_parts(g):
            if part.geom_type == "Polygon" and part.area > 1: m.drape("concrete", part, APRON_DZ, step, "#98958d")
    for bid in DOORS:
        b = D.by_id.get(bid)
        if not b or b["cell"] != cell: continue
        f = _front(b)
        if not f: continue
        p, q, n, rd, road, L = f
        g = _diff(_strip(p, q, n, .3, min(rd, 24.) + 1., 2.2), cut)
        for part in shapely.get_parts(g):
            if part.geom_type == "Polygon" and part.area > .5:
                m.drape("gravel", part, PATH_DZ, step, "#d8d5ce")
    b = D.by_id.get("w484817536")                       # paved court at the 1980 block
    f = _front(b)
    if f:
        p, q, n, rd, road, L = f
        g = _diff(_strip(p, q, n, .2, 6.0, L + 4.), cut)
        for part in shapely.get_parts(g):
            if part.geom_type == "Polygon" and part.area > .5: m.drape("paving_slab", part, COURT_DZ, step)
    if far: return
    r = rng(cell, "detail")
    spots = _spots(cell, S, cut, 3.0, 9, 9.0, "veg")
    for i, (x, y) in enumerate(spots[:3]):
        _veg(m, cell, x, y, r.uniform(0, math.pi), hedge=(i < 2))
    for (x, y) in spots[3:6]:
        _clothesline(m, x, y, r.uniform(0, math.pi))
    _south_fence(m, D.by_id["w484817519"])             # the blank fronts north of Слатински
    _south_fence(m, D.by_id["w484817532"], off=.8)


def place(cell):
    S = surfaces(cell)
    cut = _cuts(cell)
    bx = shapely.box(*D.cells[cell]["bounds"])
    hs = shapely.union_all([Polygon(b.ring) for b in D.buildings if b.poly().intersects(bx.buffer(30))])
    spots = _spots(cell, S, cut, 2.5, 14, 7.0, "trees")
    ok = lambda x, y: not hs.buffer(.6).contains(Point(x, y)) and not RO.in_lane(x, y, .5)
    out = []
    names = ["trees/fruit", "trees/fruit", "trees/thuja", "trees/maple", "trees/fruit", "trees/shrub",
             "trees/thuja", "trees/fruit", "trees/maple", "trees/shrub_b"]
    for (x, y), nm in zip(spots[:10], names):
        if ok(x, y): out.append((nm, round(x, 2), round(y, 2), round(ground(x, y), 2), round(rng(cell, "rot", x, y).uniform(0, 360), 1), 1.0))
    for bid, nm, d in (("w484817536", "furniture/bench", 3.0), ("w171185332", "furniture/bin_steel", 2.5),
                       ("w484820099", "furniture/container", 3.0)):
        f = _front(D.by_id[bid])
        if not f: continue
        p, q, n, rd, road, L = f
        x, y = (p[0] + q[0]) / 2 + n[0] * d, (p[1] + q[1]) / 2 + n[1] * d
        if not ok(x, y): continue
        out.append((nm, round(x, 2), round(y, 2), round(ground(x, y) + .10, 2), round(math.degrees(math.atan2(n[1], n[0])) - 90, 1), 1.0))
    return out