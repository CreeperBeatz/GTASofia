"""c43_22: the quiet end of Prof. Benyo Zonev / Konstantin Fotinov / 548ta street, Suhata
rekа bl. 71 at the corner, the old 1950s house rows, the workshop and warehouse yard to the
east and the sports pitch by the Vitinya canal. The generic modules leave the yards bare:
this adds worn paths from the bl. 71 staircases and from house front doors to the street,
a worn track through the workshop yard, benches by the pitch and the parking, clothes lines
and kitchen gardens in the house yards.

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
    Rr = b.ring; i = e["edge"]; p = np.asarray(Rr[i], float); q = np.asarray(Rr[(i + 1) % len(Rr)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return None
    d /= L; n = np.array([d[1], -d[0]])
    pos = p + d * min(e.get("at", 0.0), L)
    return (pos[0] + n[0] * .9, pos[1] + n[1] * .9), (n[0], n[1])

def _front_path(m, sf, cell, bx, b, r):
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

    # ---- worn paths from the three staircases of bl. 71 to Konstantin Fotinov
    b = D.by_id.get("w166930898")
    if b is not None and b.entrances:
        r = rng("w166930898", "paths")
        for e in b.entrances:
            got = _entrance_pt(b, e)
            if not got: continue
            p0, n = got
            if not _in_box(bx, *p0): continue
            _walk_path(m, sf, cell, bx, p0, n, r.uniform(5, 9), r, w=r.uniform(1.3, 1.7))

    # ---- house front paths on Benyo Zonev / 548ta / Fotinov
    for bid in ("w178267373", "w673463756", "w673463752", "w407076706", "w178267325", "w178267432",
                "w301549250", "w407075288", "w178267381", "w301549244", "w407075291", "w407075286",
                "w253222334", "w253223430", "w407076725", "w301549241", "m2681322994", "w253223460"):
        bb = D.by_id.get(bid)
        if bb is None: continue
        r = rng(bid, "front")
        if r.random() < .75: _front_path(m, sf, cell, bx, bb, r)

    # ---- workshop yard: worn track from the retail corner round to the warehouses
    r = rng("c43_22", "yard")
    _walk_path(m, sf, cell, bx, (6946, 2888), (1, .15), 24, r, w=2.2)
    _walk_path(m, sf, cell, bx, (6962, 2900), (.2, 1), 18, r, w=2.0)

    # ---- from the parking and the pitch towards bl. 71
    _walk_path(m, sf, cell, bx, (6812, 2856), (1, .35), 22, r, w=1.5)

    if lod > 0: return

    # ---- kitchen gardens and clothes lines in the house yards (548ta / Benyo Zonev row)
    rr = rng("c43_22", "garden")
    for (x, y, ang) in ((6903, 2966, 0), (6912, 2962, 90), (6930, 2974, 0), (6944, 2972, 0),
                        (6962, 2982, 90), (6985, 2966, 0), (6995, 2953, 90), (6978, 2990, 0),
                        (6866, 2812, 0), (6870, 2822, 90), (6831, 2948, 0), (6822, 2975, 90)):
        _garden_patch(m, sf, cell, x, y, rr.uniform(5, 8), rr.uniform(3.5, 5), ang, rr)
    for (x, y, ang, L) in ((6907, 2963, 10, 7), (6935, 2973, -5, 8), (6952, 2977, 80, 6),
                           (6988, 2962, 20, 7), (6975, 2987, 0, 8), (6868, 2817, 0, 7),
                           (6827, 2952, 90, 6), (6919, 2985, 0, 7)):
        _clothesline(m, sf, cell, x, y, ang, L, rr)

    # ---- worn soil spots in the trampled yards
    _worn_patch(m, sf, cell, bx, 6820, 2845, 10, 5, 20)
    _worn_patch(m, sf, cell, bx, 6925, 2955, 12, 5, 10)
    _worn_patch(m, sf, cell, bx, 6970, 2940, 6, 12, 80)
    _worn_patch(m, sf, cell, bx, 6845, 2810, 10, 4, 0)

def place(cell):
    """Benches by the pitch, the parking and the bl. 71 entrances."""
    sf = surfaces(cell)
    bu = _blocked_union(sf, cell)
    spots = []
    b = D.by_id.get("w166930898")
    if b is not None:
        for e in (b.entrances or []):
            got = _entrance_pt(b, e)
            if got: spots.append((got[0], 14.0))
    spots += [((6836, 2870), 6.0), ((6808, 2856), 5.0), ((6856, 2884), 8.0)]   # pitch side, parking, canal foot
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    for (x, y), rad in spots:
        best, bd = None, rad
        for t in trees:
            d = math.hypot(t["x"] - x, t["y"] - y)
            if d < bd: bd, best = d, t
        if best is None: continue
        ang = math.atan2(y - best["y"], x - best["x"])
        bx2, by = best["x"] + math.cos(ang) * 1.8, best["y"] + math.sin(ang) * 1.8
        if shapely.covers(bu, Point(bx2, by)) or R.in_lane(bx2, by, .4): continue
        yield "furniture/bench", bx2, by, ground(bx2, by) + .06, math.degrees(ang) + 180, 1.0