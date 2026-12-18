"""c51_02 - Druzhba 1 middle: bl.112 (6 fl), tower bl.7 (11 fl), brick co-op bl.108,
bl.107, renovated bl.15 (2007), the "5028" retail corner and the impound parking
under the viaduct. Own geometry: slab walkways from the mapped entrances, worn
gravel desire lines, a sand bed for the unmapped playground point by bl.112.
Props: benches and bins by the entrances and the retail corner.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
BOX = None          # cell bounds, set in build/place
SF = None
BPOLY = []          # building footprints in this cell


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _zc(sf, x, y, on_path=.10, on_pave=.16):
    c = _cls(sf, x, y)
    if c in ("pavement", "path_paved"): return ground(x, y) + on_pave
    return ground(x, y) + on_path


def _ribbon(m, mat, pts, w, color=None):
    """flat strip following the ground; height adapts where it meets the pavement"""
    sf = SF
    m.ribbon(mat, pts, w, lambda xs, ys: [_zc(sf, x, y) for x, y in zip(xs, ys)], color)


def _wobble(p0, p1, r, n=6, amp=1.2):
    """organic line between two points"""
    a, b = np.array(p0, float), np.array(p1, float)
    d = b - a; L = np.hypot(*d)
    if L < 1e-6: return [tuple(a)]
    u = np.array([-d[1], d[0]]) / L
    out = [tuple(a)]
    for i in range(1, n):
        t = i / n
        out.append(tuple(a + d * t + u * r.uniform(-amp, amp) * math.sin(math.pi * t)))
    out.append(tuple(b))
    return out


def _walk(m, bid, r, cb):
    """slab walkway from every mapped entrance of bid, stopping at curb/building/edge"""
    b = D.by_id[bid]; ring = b.ring
    for e in b.get("entrances") or []:
        i = e["edge"]; p0 = np.array(ring[i], float); p1 = np.array(ring[(i + 1) % len(ring)], float)
        u = (p1 - p0); L = np.hypot(*u)
        if L < 1e-6: continue
        u /= L; n = np.array([u[1], -u[0]])                 # outward (ring is CCW)
        s = p0 + u * min(max(e.get("at") or 0, 0), L - .5)
        if not cb.buffer(-1).contains(Point(s)): continue
        pts = [tuple(s)]
        for k in range(24):
            q = s + n * (k + 1) * .7
            if not cb.buffer(-1).contains(Point(q)) or R.in_lane(q[0], q[1], .3): break
            if any(poly.covers(Point(q)) and i != bid for poly, i in BPOLY): break
            pts.append(tuple(q))
        if len(pts) < 4: continue
        pts = _wobble(pts[0], pts[-1], r, n=max(3, len(pts) // 3), amp=.5)
        _ribbon(m, "paving_slab", pts, 1.7, "#b9b6ac")


def build(cell, m, lod):
    global SF, BOX, BPOLY
    SF = surfaces(cell); BOX = sbox(*D.cells[cell]["bounds"])
    cb = BOX
    BPOLY[:] = [(Polygon(b.ring), b.id) for b in D.buildings if b.cell == cell]
    if lod: return
    r = rng(cell, "det")

    # ---- slab walkways from the mapped entrances
    for bid in ("w16351914", "w16348915", "w16348893", "w16299055"):
        _walk(m, bid, r, cb)

    # ---- worn gravel desire lines through the courtyards
    for a, b in (((8418, -1152), (8436, -1128)),     # playground point -> bl.112 yard
                 ((8425, -1092), (8442, -1066)),     # playground area -> bl.108 walkway
                 ((8545, -1122), (8551, -1101)),     # "5028" retail -> tower/waste corner
                 ((8460, -1040), (8448, -1024))):    # bl.15 -> bl.107 side
        pts = _wobble(a, b, r, n=8, amp=1.4)
        _ribbon(m, "gravel", pts, 1.1, "#c9c2b0")

    # ---- sand bed under the unmapped playground point by bl.112
    x, y = 8408.1, -1153.2
    g = Point(x, y).buffer(5.2, 24).intersection(cb)
    if not g.is_empty: m.drape("sand", g, .10, 2, "#d8c9a4")


# the mapped playground AREA (w469577017) gets its sets from the furniture module;
# only the point above is ours
BENCHES = [(8414, -1147, 180), (8438, -1130, 200), (8447, -1090, 300),
           (8474, -1096, 150), (8541, -1121, 20), (8522, -1030, 200),
           (8452, -1052, 330), (8560, -1040, 260)]
BINS = [(8412.5, -1150), (8476, -1112), (8543.5, -1123), (8524.5, -1028.5), (8444, -1068)]


def place(cell):
    sf = surfaces(cell); cb = sbox(*D.cells[cell]["bounds"])
    for x, y, rot in BENCHES:
        if not cb.buffer(-2).contains(Point(x, y)) or R.in_lane(x, y, .4): continue
        if _cls(sf, x, y) in BLOCK: continue
        yield "furniture/bench_iron", x, y, _zc(sf, x, y, .06, .13), rot + rng(x, y, "br").uniform(-6, 6), 1.0
    for x, y in BINS:
        if not cb.buffer(-2).contains(Point(x, y)) or R.in_lane(x, y, .4): continue
        if _cls(sf, x, y) in BLOCK: continue
        yield "furniture/bin_steel", x, y, _zc(sf, x, y, .06, .13), rng(x, y, "bn").uniform(0, 360), 1.0
    # playground sets on the unmapped point
    for nm, dx, dy, rot in (("swing", 1.6, .8, 20), ("slide", -1.8, -1.2, 200), ("spring_rider", .4, -2.2, 90)):
        px, py = 8408.1 + dx, -1153.2 + dy
        z = ground(px, py) + (.16 if _cls(sf, px, py) in ("pavement", "path_paved") else .10)
        yield "furniture/" + nm, px, py, z, rot, .9