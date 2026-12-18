"""c50_02 - Druzhba 1 north-west: park edge, courtyards of bl.105/106/109/111/130A,
two unmapped playgrounds and the construction site by 5039-ta.
Own geometry: slab walkways from the mapped entrances, worn gravel desire lines,
a sand bed for the two playground points, a construction-site hoarding.
Props: benches and bins by the entrances and in the park, playground sets.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
DZ = {"pavement": .13, "path_paved": .13, "steps": .13, "parking": .0, "carriageway": .0,
      "grass": .06, "wood": .06, "playground": .06, "path_unpaved": .02, "bare": .02, "yard": .02}
BOX = None          # cell bounds, set in build/place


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


SF = None


def build(cell, m, lod):
    global SF, BOX
    SF = surfaces(cell); BOX = sbox(*D.cells[cell]["bounds"])
    if lod: return
    r = rng(cell, "det")
    cb = BOX

    # ---- slab walkways from every mapped entrance, stopping at the curb
    for bid in ("w16348840", "w16348862", "w224325688", "w16348991", "w353785113"):
        b = D.by_id[bid]; ring = b.ring
        for e in b.get("entrances") or []:
            i = e["edge"]; p0 = np.array(ring[i], float); p1 = np.array(ring[(i + 1) % len(ring)], float)
            u = (p1 - p0); L = np.hypot(*u)
            if L < 1e-6: continue
            u /= L; n = np.array([u[1], -u[0]])                 # outward (ring is CCW)
            s = p0 + u * min(max(e.get("at") or 0, 0), L - .5)
            pts = [tuple(s)]
            for k in range(24):
                q = s + n * (k + 1) * .7
                if not cb.buffer(-1).contains(Point(q)) or R.in_lane(q[0], q[1], .3): break
                pts.append(tuple(q))
            if len(pts) < 4: continue
            pts = _wobble(pts[0], pts[-1], r, n=max(3, len(pts) // 3), amp=.5)
            _ribbon(m, "paving_slab", pts, 1.7, "#b9b6ac")

    # ---- worn gravel desire lines across the courtyard grass
    for a, b in (((8298, -1035), (8317, -1034)),       # bl.105 -> playground
                 ((8317, -1034), (8340, -1042)),       # playground -> bl.106 side
                 ((8262, -1060), (8242, -1098)),       # bl.105 west end -> waste group
                 ((8290, -1102), (8300, -1116)),       # bl.109 -> park corner
                 ((8214, -1049), (8230, -1070))):      # west playground -> park path
        pts = _wobble(a, b, r, n=8, amp=1.6)
        _ribbon(m, "gravel", pts, 1.15, "#c9c2b0")

    # ---- sand beds under the two mapped playground points
    for x, y in ((8317.4, -1034.2), (8214.6, -1049.1)):
        g = Point(x, y).buffer(5.2, 24).intersection(cb)
        if not g.is_empty: m.drape("sand", g, .10, 2, "#d8c9a4")

    # ---- park: a gravel walk through the corner of Par k Druzhba 1 + worn links
    park = Polygon([[8171.1, -1045.2], [8232.4, -1118.5], [8241.8, -1111.5], [8259.3, -1052.7],
                    [8265.9, -1039.5], [8313.2, -976.4], [8304.7, -971.0], [8289.2, -971.0],
                    [8229.9, -957.8], [8224.9, -973.7], [8194.4, -968.6]])
    line = LineString([(8252, -1010), (8232, -1042), (8216, -1072), (8204, -1102)])
    g = line.buffer(1.1).intersection(park).intersection(cb)
    if not g.is_empty: m.drape("gravel", g, .10, 2, "#c9c2b0")

    # (the construction site w1544006875 gets its own hoarding from the utility archetype)


BENCHES = [(8291, -1032, 200), (8306, -1046, 20), (8345, -1046, 320), (8352, -1036, 300),
           (8268, -1108, 130), (8247, -1096, 40), (8224, -1062, 90), (8210, -1084, 60),
           (8296, -1120, 150), (8372, -1152, 300), (8390, -1140, 30), (8219, -1192, 120)]
BINS = [(8216, -1147), (8350, -1187), (8244, -1097), (8315, -1032), (8212, -1046)]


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
    # playground sets on the two unmapped points
    for x, y in ((8317.4, -1034.2), (8214.6, -1049.1)):
        for nm, dx, dy, rot in (("swing", 1.6, .8, 20), ("slide", -1.8, -1.2, 200), ("spring_rider", .4, -2.2, 90)):
            px, py = x + dx, y + dy
            z = ground(px, py) + (.16 if _cls(sf, px, py) in ("pavement", "path_paved") else .10)
            yield "furniture/" + nm, px, py, z, rot, .9
