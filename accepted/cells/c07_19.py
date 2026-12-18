"""c07_19 - Krasno Polyana 1 middle: the long block 26 and 16B, panels 35A / 36A with
towers 35B / 36B, kindergarten DG 196 "Charles Perrault" to the north, a car park by
Odorovtsi street, ERP Zapad substation.

Adds: worn desire-lines from the panel and tower doors, the kindergarten yard with a
sand bed, play equipment, benches and a bin, a bin and bench at the car park,
waste-container groups at the ends of block 26.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAVE = ("pavement", "path_paved", "cycleway", "steps")
SOFT = ("grass", "yard", "bare", "wood", "playground", "pitch", "flowerbed")
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
      "grass": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}
WORN = "#b09d7e"


def _cls(S, x, y):
    p = Point(x, y)
    for k, g in S.items():
        if g is not None and shapely.covers(g, p): return k
    return None


def _z(S, x, y):
    return float(ground(x, y)) + DZ.get(_cls(S, x, y), 0.0)


def _ok_spot(S, x, y):
    return _cls(S, x, y) not in ("building", "cut", "carriageway", "tram_bed", "water", None)


def entrance_pts(b, off=0.7):
    """a point just outside every entrance; when no entrances are mapped,
    synthetic doors on the non-party walls (every ~6 m). Returns (x, y, nrm)."""
    out, ring, edges = [], b["ring"], b["edges"]
    n = len(ring)
    poly = shapely.Polygon(ring)
    for e in b.get("entrances") or []:
        i = e.get("edge")
        if i is None or not 0 <= i < n: continue
        p, q = np.array(ring[i], float), np.array(ring[(i + 1) % n], float)
        L = float(np.hypot(*(q - p)))
        t = min(1.0, float(e.get("at") or L / 2) / max(L, 1e-6))
        pt = p + (q - p) * t
        nrm = None
        if i < len(edges):
            v = edges[i].get("normal")
            if v and math.hypot(*v) > 1e-6: nrm = np.array(v, float)
        if nrm is None:
            nrm = np.array([-(q - p)[1], (q - p)[0]]) / max(L, 1e-6)
        if poly.contains(Point(pt[0] + nrm[0] * off, pt[1] + nrm[1] * off)):
            nrm = -nrm                      # mapped normal pointed inside: flip
        out.append((float(pt[0] + nrm[0] * off), float(pt[1] + nrm[1] * off), nrm))
    if out: return out
    for i in range(n):
        e = edges[i] if i < len(edges) else {}
        if (e.get("party") or 0) > 0.35: continue
        p, q = np.array(ring[i], float), np.array(ring[(i + 1) % n], float)
        L = float(np.hypot(*(q - p)))
        if L < 6.0: continue
        nrm = np.array([(q - p)[1], -(q - p)[0]]) / L       # right of a CCW edge
        if poly.contains(Point(*((p + q) / 2) + nrm * 0.6)): nrm = -nrm
        nd = max(1, round(L / 6.0))
        for k in range(nd):
            t = L * (k + 1) / (nd + 1)
            pt = p + (q - p) * t / L
            x, y = float(pt[0] + nrm[0] * off), float(pt[1] + nrm[1] * off)
            if poly.contains(Point(x, y)): continue
            out.append((x, y, nrm))
    return out


def walk_target(S, src, nrm, far=60.0):
    """first point straight out along nrm on pavement; on a hard obstacle keep
    the last walkable point (the path ends at the kerb, it never crosses)."""
    last_soft = None
    for s in np.arange(1.0, far, 0.7):
        x, y = src[0] + nrm[0] * s, src[1] + nrm[1] * s
        c = _cls(S, x, y)
        if c in PAVE: return (float(x), float(y))
        if c in SOFT: last_soft = (float(x), float(y))
        if s > 3 and c in ("carriageway", "tram_bed", "building", "cut"):
            return last_soft
    return last_soft


def desire_line(m, S, free, src, nrm, w=1.7, dz=0.10):
    """a worn earth path from the door to the pavement it really connects to"""
    dst = walk_target(S, src, nrm)
    if dst is None: return None
    if math.dist(src, dst) < 2.5: return None
    mid = (src[0] + (dst[0] - src[0]) * .25, src[1] + (dst[1] - src[1]) * .25)
    g = (LineString([src, mid]).buffer(1.15, cap_style=1).union(
         LineString([mid, dst]).buffer(w / 2, cap_style=1))).intersection(free)
    if g.is_empty or g.area < 2: return None
    m.drape("soil", g, dz, 6, WORN)
    return dst


def build(cell, m, lod):
    cb = cell_box(cell)
    S = surfaces(cell)
    free = unary_union([g for k, g in S.items() if k in SOFT + PAVE]).intersection(cb)
    blocks = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 1) >= 4]

    if lod <= 1:
        # ---- desire-lines from panels and towers
        for b in blocks:
            r = rng(b["id"], "paths")
            dz = 0.09 + 0.025 * r.random()          # never two buildings share a plane
            for (ex, ey, nrm) in entrance_pts(b):
                if r.random() < 0.2: continue
                desire_line(m, S, free, (ex, ey), nrm, w=1.5 + r.uniform(-0.2, 0.4), dz=dz)

        # ---- kindergarten yard: sand bed under the play equipment, path to the door side
        if lod == 0:
            kg = shapely.Polygon(D.by_id["w167326042"]["ring"])
            yard = unary_union([g for k, g in S.items() if k in ("yard", "grass", "playground")]).intersection(cb)
            sand = sbox(-364, 2363, -352, 2371).intersection(yard).difference(kg)
            if not sand.is_empty: m.drape("sand", sand, 0.10, 4, "#cfa87b")   # above the +.06 grass
            path = LineString([(-356, 2388), (-356, 2372), (-362, 2366)]).buffer(1.1).intersection(yard)
            if not path.is_empty: m.drape("soil", path, 0.10, 6, WORN)


def place(cell):
    S = surfaces(cell)

    def put(name, x, y, rot=0.0, sc=1.0):
        if not _ok_spot(S, x, y): return
        if R.in_lane(x, y, 0.3): return
        yield name, float(x), float(y), _z(S, x, y) + 0.02, rot, sc

    # ---- benches and bins at the entrances
    for bid in ("w167325579", "w167325338", "w167325817", "w167325826", "w167325818", "w167325829"):
        b = D.by_id.get(bid)
        if not b: continue
        for k, (ex, ey, nrm) in enumerate(entrance_pts(b, off=1.6)):
            bx, by = ex + nrm[0] * 1.4, ey + nrm[1] * 1.4
            rot = math.degrees(math.atan2(-nrm[1], -nrm[0]))
            if rng(bid, k, "seat").random() < 0.5:
                yield from put("furniture/bench_iron", bx, by, rot)
            if rng(bid, k, "bin").random() < 0.65:
                yield from put("furniture/bin_steel", bx + nrm[1] * 2.2, by - nrm[0] * 2.2, rot)

    # ---- kindergarten yard: equipment, benches, bins, a picnic table in the shade
    yield from put("furniture/slide", -356.0, 2366.0, 160)
    yield from put("furniture/swing", -362.5, 2364.5, 10)
    yield from put("furniture/climbing_frame", -353.5, 2370.0, 250)
    yield from put("furniture/bench_iron", -358.5, 2374.0, 200)
    yield from put("furniture/bench_iron", -350.0, 2364.0, 20)
    yield from put("furniture/picnic_table", -364.0, 2372.0, 30)
    yield from put("furniture/bin_steel", -355.0, 2378.0)
    yield from put("furniture/bin_steel", -360.0, 2360.0)

    # ---- car park by Odorovtsi: a bench and a bin at its south edge
    yield from put("furniture/bench_iron", -344.0, 2330.0, 0)
    yield from put("furniture/bin_steel", -338.0, 2331.0)

    # ---- waste-container groups at the ends of block 26 and 36A
    for x, y, rot in [(-416, 2252, 4), (-296, 2344, 88)]:
        if _ok_spot(S, x, y) and not R.in_lane(x, y, 1.0):
            n = 2 + (1 if rng(x, y, "n").random() < 0.5 else 0)
            for i in range(n):
                yield "furniture/container", x + i * 2.7 * math.cos(math.radians(rot)), \
                      y + i * 2.7 * math.sin(math.radians(rot)), float(ground(x, y)) + 0.06, rot, 1.0