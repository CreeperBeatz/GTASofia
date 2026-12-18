"""c06_19 - Krasno Polyana 1 west end: blocks 23 / 26A-26B-26B and towers 20 / 20A
among the old village streets (Радичевци, Одоровци, Братин дол) with 1940-50s houses,
90s-2000s low apartments, sheds and gardens.

Adds: worn desire-lines from the panel doors, worn earth shoulders along the village
streets, clothes lines in the back gardens, a small playground, benches, bins,
waste-container groups at the block ends.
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


def clothes_line(m, x0, y0, x1, y1, h=2.1, cloth=None):
    """two steel poles with a wire strung between, one hanging cloth at most"""
    z0 = float(ground(x0, y0)); z1 = float(ground(x1, y1))
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.box("metal", (x, y, z + h / 2), (0.05, 0.05, h), color="#7e8286")
    n = 4
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        a = (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, z0 + (z1 - z0) * t0 + h - 0.08)
        b = (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1, z0 + (z1 - z0) * t1 + h - 0.08)
        sag = 0.12 * math.sin(math.pi * (t0 + t1) / 2)
        m.tube("metal", [(a[0], a[1], a[2] - sag * .5), (b[0], b[1], b[2] - sag * .5)], 0.012, sides=4)
    if cloth:
        t = 0.3 + 0.4 * rng(x0, y0, "cloth").random()
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t + h - 0.12
        wdt = 0.7
        m.quad("fabric", (cx - wdt / 2, cy, cz), (cx + wdt / 2, cy, cz),
               (cx + wdt / 2, cy + 0.02, cz - 0.9), (cx - wdt / 2, cy + 0.02, cz - 0.9), color=cloth)


def build(cell, m, lod):
    cb = cell_box(cell)
    S = surfaces(cell)
    free = unary_union([g for k, g in S.items() if k in SOFT + PAVE]).intersection(cb)
    blocks = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 1) >= 4]

    if lod <= 1:
        # ---- desire-lines from the panel blocks and towers
        for b in blocks:
            r = rng(b["id"], "paths")
            dz = 0.09 + 0.025 * r.random()          # never two buildings share a plane
            for (ex, ey, nrm) in entrance_pts(b):
                if r.random() < 0.2: continue
                desire_line(m, S, free, (ex, ey), nrm, w=1.5 + r.uniform(-0.2, 0.4), dz=dz)

        # ---- worn earth shoulders along the village streets (houses face them)
        if lod == 0:
            soft = unary_union([g for k, g in S.items() if k in SOFT]).intersection(cb)
            for rd in D.in_cell("roads", cell):
                if rd["kind"] not in ("residential", "service") or len(rd.get("pts", [])) < 2: continue
                ln = LineString([p[:2] for p in rd["pts"]])
                w = float(rd.get("width") or 5.0)
                band = ln.buffer(w / 2 + 3.2).difference(ln.buffer(w / 2 + 0.4)).intersection(soft)
                if band.is_empty: continue
                m.drape("soil", band, 0.09, 8, WORN)

        # ---- small playground by block 26A
        if lod == 0:
            px, py = -471.0, 2363.0
            if _ok_spot(S, px, py):
                g = sbox(px - 5, py - 4, px + 5, py + 4).intersection(
                    unary_union([g for k, g in S.items() if k in ("playground", "grass", "yard")]))
                if not g.is_empty: m.drape("sand", g, 0.10, 4, "#cfa87b")   # above the +.06 grass

        # ---- clothes lines in the back gardens of the old houses
        if lod == 0:
            for x0, y0, x1, y1, cloth in [(-579, 2312, -573, 2312.6, "#b8c4cc"),
                                          (-564, 2313, -558.5, 2312.4, None),
                                          (-552, 2318, -546, 2318.6, "#c9b896"),
                                          (-548, 2367, -542, 2366.4, "#a4543e")]:
                if all(_ok_spot(S, x, y) for x, y in ((x0, y0), (x1, y1))) \
                        and not R.in_lane((x0 + x1) / 2, (y0 + y1) / 2, .5):
                    clothes_line(m, x0, y0, x1, y1, cloth=cloth)


def place(cell):
    S = surfaces(cell)
    r = rng(cell, "place")

    def put(name, x, y, rot=0.0, sc=1.0):
        if not _ok_spot(S, x, y): return
        if R.in_lane(x, y, 0.3): return
        yield name, float(x), float(y), _z(S, x, y) + 0.02, rot, sc

    # ---- benches and bins at the entrances of 26A/B/B, 23, towers 20/20A
    for bid in ("w167325587", "w167325583", "w167325589", "w167325552", "w167325476", "w167325477"):
        b = D.by_id.get(bid)
        if not b: continue
        for k, (ex, ey, nrm) in enumerate(entrance_pts(b, off=1.6)):
            bx, by = ex + nrm[0] * 1.4, ey + nrm[1] * 1.4
            rot = math.degrees(math.atan2(-nrm[1], -nrm[0]))
            if rng(bid, k, "seat").random() < 0.5:
                yield from put("furniture/bench_iron", bx, by, rot)
            if rng(bid, k, "bin").random() < 0.65:
                yield from put("furniture/bin_steel", bx + nrm[1] * 2.2, by - nrm[0] * 2.2, rot)

    # ---- playground: slide, swing, bench, bin
    yield from put("furniture/slide", -469.5, 2362.0, 200)
    yield from put("furniture/swing", -473.0, 2364.0, 20)
    yield from put("furniture/bench_iron", -470.0, 2366.5, 180)
    yield from put("furniture/bin_steel", -467.5, 2365.0)

    # ---- clothes lines are geometry: built in build(), nothing to place here

    # ---- waste-container groups at the ends of blocks 26B / 23
    for x, y, rot in [(-417, 2352, 90), (-458, 2214, 8)]:
        if _ok_spot(S, x, y) and not R.in_lane(x, y, 1.0):
            n = 2 + (1 if rng(x, y, "n").random() < 0.5 else 0)
            for i in range(n):
                yield "furniture/container", x + i * 2.7 * math.cos(math.radians(rot)), \
                      y + i * 2.7 * math.sin(math.radians(rot)), float(ground(x, y)) + 0.06, rot, 1.0