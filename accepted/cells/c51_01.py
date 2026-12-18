"""c51_01 - Druzhba 1 south: tower bl.2 (18 fl), slab bl.8 (6 fl, 8 stairwells),
bl.13 (8 fl), the Fantastico row by Tirana st. and the impound parking under the
viaduct. Own geometry: slab walkways from the mapped entrances, worn gravel desire
lines through the courtyards. Props: forecourt bollards, benches, bins.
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

    # ---- slab walkways from the mapped entrances of bl.8 and bl.13
    for bid in ("w15241889", "w16299029"):
        _walk(m, bid, r, cb)

    # ---- worn gravel desire lines through the courtyards
    for a, b in (((8548, -1244), (8522, -1226)),     # bl.8 <-> bl.13 walkways
                 ((8534, -1358), (8553, -1344)),     # tower -> retail row
                 ((8514, -1292), (8503, -1263)),     # bl.8 west end -> tower side
                 ((8560, -1210), (8548, -1236))):    # NE corner -> courtyard
        pts = _wobble(a, b, r, n=8, amp=1.4)
        _ribbon(m, "gravel", pts, 1.1, "#c9c2b0")


# forecourt of Fantastico: its long shop edge runs (8541.8,-1410) -> (8555.5,-1389.6),
# outward normal (0.83,-0.56) towards the service lane; bollards keep cars off the apron
_FF0 = np.array([8541.8, -1410.0]); _FF1 = np.array([8555.5, -1389.6])
_ffu = (_FF1 - _FF0); _ffu /= np.hypot(*_ffu)
_ffn = np.array([_ffu[1], -_ffu[0]])
BOLLARDS = [tuple(_FF0 + _ffu * (2.0 + k * 3.4) + _ffn * 4.6) for k in range(7)]
BENCHES = [(8546.6, -1393.0, 320), (8552.0, -1385.0, 320),     # Fantastico apron
           (8540, -1240, 210), (8524, -1224, 210),             # courtyard bl.8/13
           (8549, -1338, 300),                                 # retail row
           (8437, -1297, 90)]                                  # extra by the bus stop
BINS = [(8549.5, -1384.5), (8527, -1237), (8537, -1336), (8434, -1302)]


def place(cell):
    sf = surfaces(cell); cb = sbox(*D.cells[cell]["bounds"])
    for x, y in BOLLARDS:
        if not cb.buffer(-2).contains(Point(x, y)) or R.in_lane(x, y, .3): continue
        if _cls(sf, x, y) in BLOCK: continue
        yield "furniture/bollard", x, y, _zc(sf, x, y, .06, .13), 0, 1.0
    for x, y, rot in BENCHES:
        if not cb.buffer(-2).contains(Point(x, y)) or R.in_lane(x, y, .4): continue
        if _cls(sf, x, y) in BLOCK: continue
        yield "furniture/bench_iron", x, y, _zc(sf, x, y, .06, .13), rot + rng(x, y, "br").uniform(-6, 6), 1.0
    for x, y in BINS:
        if not cb.buffer(-2).contains(Point(x, y)) or R.in_lane(x, y, .4): continue
        if _cls(sf, x, y) in BLOCK: continue
        yield "furniture/bin_steel", x, y, _zc(sf, x, y, .06, .13), rng(x, y, "bn").uniform(0, 360), 1.0