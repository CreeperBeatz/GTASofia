"""c42_23: ж.к. Сухата река bl. 86/87/90/91/92/93 and the old house row along Vitinya /
Drushlyavitsa / Letostruy. The generic modules leave the block courtyards as bare lawn:
this adds the worn concrete paths the residents actually walk from every staircase to the
service road and to Todori kukli, benches by the entrances, clothes lines and little
kitchen gardens in the house yards, and worn soil where the lawn is trampled away.

Standalone: no imports from other gen/cells files.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# --------------------------------------------------------------- helpers (copied, cells stand alone)
_BLOCKED = ("building", "cut", "carriageway", "tram_bed", "water", "pitch")
_bu = {}

def _blocked_union(sf, cell):
    """One geometry of everything a detail must not stand on or over."""
    g = _bu.get(cell)
    if g is None:
        parts = [sf[k] for k in _BLOCKED if sf.get(k) is not None and not sf[k].is_empty]
        g = _bu[cell] = shapely.union_all(parts) if parts else Point(1e9, 1e9)
        shapely.prepare(g)
    return g

def _poly_ok(sf, cell, ring, pad=.4, lane=0.0):
    """True when the whole polygon plus a pad is clear of buildings, roads, water and lanes."""
    p = Polygon(ring).buffer(pad)
    x0, y0, x1, y1 = p.bounds
    if lane and R.in_lane((x0 + x1) / 2, (y0 + y1) / 2, lane): return False
    return p.intersection(_blocked_union(sf, cell)).is_empty

def _in_box(bx, x, y, pad=1.0):
    x0, y0, x1, y1 = bx.bounds
    return x0 + pad <= x <= x1 - pad and y0 + pad <= y <= y1 - pad

def _rot(x, y, a, pts):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in pts]

def _ribbon_path(m, pts, w=1.5, dz=.04, color=None):
    """Worn concrete path on the terrain."""
    if len(pts) < 2: return
    m.ribbon("paving", pts, w, lambda xs, ys: ground(xs, ys) + dz, color=color)

def _walk_path(m, sf, cell, bx, p0, n, max_len, r, w=1.5):
    """Path from p0 along direction n; only where the full strip stays clear."""
    pts = []
    d = 0.0
    while d < max_len:
        x, y = p0[0] + n[0] * d, p0[1] + n[1] * d
        if not _in_box(bx, x, y): break
        side = (-n[1], n[0])
        ring = [(x - side[0] * w / 2, y - side[1] * w / 2), (x + side[0] * w / 2, y + side[1] * w / 2),
                (x + side[0] * w / 2 + n[0], y + side[1] * w / 2 + n[1]), (x - side[0] * w / 2 + n[0], y - side[1] * w / 2 + n[1])]
        if not _poly_ok(sf, cell, ring, pad=.1, lane=.2): break
        pts.append((x, y))
        d += 1.0
    if len(pts) >= 3:
        _ribbon_path(m, pts, w)
    return pts

def _entrance_pt(b, e):
    """World point of a mapped entrance: at metres along its edge, plus the outward normal."""
    Rr = b.ring; i = e["edge"]; p = np.asarray(Rr[i], float); q = np.asarray(Rr[(i + 1) % len(Rr)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return None
    d /= L; n = np.array([d[1], -d[0]])
    pos = p + d * min(e.get("at", 0.0), L)
    return (pos[0] + n[0] * .9, pos[1] + n[1] * .9), (n[0], n[1])

def _front_path(m, sf, cell, bx, b, r):
    """Worn path from the front door area of a house towards the street it faces."""
    e = b.main_edge()
    if e is None: return
    p = np.asarray(b.ring[e["i"]], float); q = np.asarray(b.ring[(e["i"] + 1) % len(b.ring)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 3: return
    d /= L; n = np.array([d[1], -d[0]])
    mid = (p + q) / 2 + n * 1.0 + np.array([d[0], d[1]]) * L * r.uniform(.35, .65)
    _walk_path(m, sf, cell, bx, (mid[0], mid[1]), (n[0], n[1]), r.uniform(5, 11), r, w=r.uniform(1.1, 1.5))

def _clothesline(m, sf, cell, x, y, ang, L, r):
    """Two wooden posts and 2-3 wires; a few cloths hanging."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ax, ay = x - ca * L / 2, y - sa * L / 2
    bx2, by = x + ca * L / 2, y + sa * L / 2
    strip = _rot(x, y, ang, [(-L / 2 - .3, -.4), (L / 2 + .3, -.4), (L / 2 + .3, .4), (-L / 2 - .3, .4)])
    if not _poly_ok(sf, cell, strip, pad=.1, lane=.2): return
    za, zb = ground(ax, ay), ground(bx2, by)
    h = 1.9
    for (px, py, pz) in ((ax, ay, za), (bx2, by, zb)):
        m.tube("wood", [(px, py, pz - .05), (px, py, pz + h)], .035, 5)
    for hh in (h - .15, h - .75):
        m.tube("metal_dark", [(ax, ay, za + hh), (bx2, by, zb + hh)], .007, 4)
    if r.random() < .8:                                    # cloths on the upper wire
        cols = ["#ccd2cc", "#d9d2c0", "#b9c4cc", "#cbb6a8", "#aebfae", "#d6c9b4"]
        for k in range(r.randrange(1, 4)):
            t = .15 + .7 * r.random()
            px, py = ax + (bx2 - ax) * t, ay + (by - ay) * t
            pz = za + (zb - za) * t + h - .15
            w, hh2 = r.uniform(.7, 1.3), r.uniform(.8, 1.1)
            m.quad("fabric", (px - ca * w / 2, py - sa * w / 2, pz), (px + ca * w / 2, py + sa * w / 2, pz),
                   (px + ca * w / 2 - sa * .06, py + sa * w / 2 + ca * .06, pz - hh2),
                   (px - ca * w / 2 - sa * .06, py - sa * w / 2 + ca * .06, pz - hh2),
                   color=r.choice(cols))

def _garden_patch(m, sf, cell, x, y, w, d, ang, r):
    """A little kitchen garden: dug soil with 2-3 raised rows."""
    ring = _rot(x, y, ang, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)])
    if not _poly_ok(sf, cell, ring, pad=.3, lane=.2): return
    m.drape("soil", Polygon(ring), .05, step=2.0, color=r.choice(("#c9b48e", "#bfa87f", "#c4ad86")))
    for k in range(r.randrange(2, 4)):
        v = -d / 2 + (k + .5) * d / 3
        a = _rot(x, y, ang, [(-w / 2 + .3, v)])[0]
        b = _rot(x, y, ang, [(w / 2 - .3, v)])[0]
        m.tube("soil", [(*a, ground(*a) + .16), (*b, ground(*b) + .16)], .09, 5)

def _worn_patch(m, sf, cell, bx, x, y, w, d, a, color="#c7b596"):
    ring = _rot(x, y, a, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)])
    if not all(_in_box(bx, px, py) for px, py in ring): return
    if not _poly_ok(sf, cell, ring, pad=.2): return
    m.drape("soil", Polygon(ring), .045, step=2.0, color=color)

# --------------------------------------------------------------- the cell
def build(cell, m, lod):
    bx = cell_box(cell)
    sf = surfaces(cell)
    if lod > 1: return

    # ---- worn paths from every mapped staircase entrance of the slab blocks
    for bid in ("w166931056", "w166931057", "w166931201", "w166931205"):
        b = D.by_id.get(bid)
        if b is None or not b.entrances: continue
        r = rng(bid, "paths")
        for e in b.entrances:
            got = _entrance_pt(b, e)
            if not got: continue
            p0, n = got
            if not _in_box(bx, *p0): continue
            _walk_path(m, sf, cell, bx, p0, n, r.uniform(7, 13), r, w=r.uniform(1.3, 1.8))

    # ---- courtyard links across the middle yard (retail corner -> service road)
    r = rng("c42_23", "yard")
    _walk_path(m, sf, cell, bx, (6676, 3072), (0.15, -1), 26, r, w=1.4)
    _walk_path(m, sf, cell, bx, (6668, 3095), (1, 0.1), 30, r, w=1.3)

    # ---- front paths for the old houses to the south
    for bid in ("w253223433", "w301549212", "w301549213", "w301549214", "w253223457",
                "w178267329", "w178267399", "w448576228", "w448576232", "w448576223", "w178267398"):
        b = D.by_id.get(bid)
        if b is None: continue
        r = rng(bid, "front")
        if r.random() < .8: _front_path(m, sf, cell, bx, b, r)

    if lod > 0: return

    # ---- kitchen gardens and clothes lines in the house yards
    r = rng("c42_23", "garden")
    for (x, y, ang) in ((6717, 3104, 90), (6736, 3100, 0), (6753, 3052, 0), (6772, 3057, 90),
                        (6771, 3193, 0), (6786, 3172, 90), (6795, 3163, 0)):
        _garden_patch(m, sf, cell, x, y, r.uniform(5, 8), r.uniform(3.5, 5), ang, r)
    for (x, y, ang, L) in ((6722, 3100, 0, 7), (6745, 3055, 20, 8), (6766, 3053, -10, 7),
                           (6777, 3172, 80, 6), (6756, 3192, 0, 8), (6789, 3157, 30, 6)):
        _clothesline(m, sf, cell, x, y, ang, L, r)

    # ---- worn soil where lawns are trampled between the slabs
    _worn_patch(m, sf, cell, bx, 6645, 3030, 10, 5, 30)
    _worn_patch(m, sf, cell, bx, 6620, 3062, 12, 4, 80)
    _worn_patch(m, sf, cell, bx, 6674, 3160, 6, 12, 20)
    _worn_patch(m, sf, cell, bx, 6610, 3180, 10, 4, 100)

def place(cell):
    """Benches under the trees by the entrances; a table by the shop."""
    sf = surfaces(cell)
    bu = _blocked_union(sf, cell)
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    spots = []
    for bid in ("w166931056", "w166931057", "w166931201", "w166931205", "w253223456"):
        b = D.by_id.get(bid)
        if b is None: continue
        for e in (b.entrances or [])[:3]:
            got = _entrance_pt(b, e)
            if got: spots.append(got[0])
    for (x, y) in spots:
        # nearest tree within 22 m, bench between trunk and entrance, facing the block
        best, bd = None, 1e9
        for t in trees:
            d = math.hypot(t["x"] - x, t["y"] - y)
            if d < bd: bd, best = d, t
        if best is None or bd > 22: continue
        tx, ty = best["x"], best["y"]
        ang = math.atan2(y - ty, x - tx)
        bx2, by = tx + math.cos(ang) * 2.0, ty + math.sin(ang) * 2.0
        pt = Point(bx2, by)
        if shapely.covers(bu, pt) or R.in_lane(bx2, by, .4): continue
        z = ground(bx2, by) + .06
        yield "furniture/bench", bx2, by, z, math.degrees(ang) + 180, 1.0