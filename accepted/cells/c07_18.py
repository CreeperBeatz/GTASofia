"""c07_18 - Krasno Polyana 1/2 north end: blocks 234/24/25, towers 32/33/238,
school 28 SU "Aleko Konstantinov" with its yards, the west strip of Pazar Rosica
along bul. Vardar, tram bed at the south corner.

What this file adds on top of the generic modules:
 - worn desire-lines from every block/entrance to the pavement people actually use
 - school yard: crossing paths, benches, bins, bike racks by the fence
 - market strip: hard gravel yard, a few trading tents, bins
 - benches and bins under the trees at the tower entrances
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
WORN = "#b09d7e"        # packed earth, a shade lighter than the dry-grass yard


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
            d = np.array([-(q - p)[1], (q - p)[0]]) / max(L, 1e-6); nrm = d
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


def stall(m, x, y, rot_deg, awning):
    """one market tent: 4 poles, pyramid canopy, a table with crates"""
    z = float(ground(x, y)) + 0.06
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    def P(u, v, h): return (x + u * c - v * s, y + u * s + v * c, z + h)
    HW, HD, H = 1.7, 1.3, 2.55
    for u, v in ((-HW, -HD), (HW, -HD), (HW, HD), (-HW, HD)):
        m.box("metal", P(u, v, H / 2), (0.06, 0.06, H), rot=rot_deg)
    # pyramid canopy: ridge along u
    R0 = P(-HW - .15, -HD - .15, H - .25); R1 = P(HW + .15, -HD - .15, H - .25)
    R2 = P(HW + .15, HD + .15, H - .25); R3 = P(-HW - .15, HD + .15, H - .25)
    T0 = P(0, -HD - .3, H + .25); T1 = P(0, HD + .3, H + .25)
    m.tri("fabric", [R0, R1, T1, R0, T1, T0], color=awning)
    m.tri("fabric", [R3, T0, T1, R3, T1, R2], color=awning)
    m.tri("fabric", [R0, T0, R3], color=awning)
    m.tri("fabric", [R1, R2, T1], color=awning)
    # table + crates
    m.box("wood", P(0, 0, 0.78), (2.6, 1.0, 0.06), rot=rot_deg)
    for u in (-HW + .3, HW - .3):
        for v in (-HD + .25, HD - .25):
            m.box("metal", P(u, v, 0.39), (0.05, 0.05, 0.78), rot=rot_deg)
    r = rng(x, y, "crate")
    for i in range(4):
        u = r.uniform(-1.0, 1.0); v = r.uniform(-0.3, 0.3)
        col = r.choice(["#a4543e", "#5f7465", "#c9b896", "#8a5a44"])
        m.box("plastic", P(u, v, 0.93), (0.42, 0.32, 0.24), rot=rot_deg, color=col)


def build(cell, m, lod):
    cb = cell_box(cell)
    S = surfaces(cell)
    free = unary_union([g for k, g in S.items() if k in SOFT + PAVE]).intersection(cb)
    blocks = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 1) >= 4]

    if lod <= 1:
        # ---- desire-lines from the big blocks and the school
        for b in blocks:
            r = rng(b["id"], "paths")
            dz = 0.09 + 0.025 * r.random()          # never two buildings share a plane
            for (ex, ey, nrm) in entrance_pts(b):
                if r.random() < 0.25: continue                    # not every door gets its own line
                desire_line(m, S, free, (ex, ey), nrm, w=1.5 + r.uniform(-0.2, 0.4), dz=dz)

        # ---- school yard: two crossing paths and a strip to the busier side
        school = D.by_id.get("w167325602")
        if school:
            g = shapely.Polygon(school["ring"])
            yd = unary_union([S.get("yard"), S.get("path_paved"), S.get("grass")]).intersection(cb)
            for a, bpt in [((-300, 2085), (-252, 2078)), ((-352, 2070), (-300, 2085)), ((-300, 2085), (-268, 2052))]:
                p = LineString([a, bpt]).buffer(1.1).intersection(yd)
                if not p.is_empty: m.drape("soil", p, 0.10, 6, WORN)

        # ---- market strip west of the shop row: hard yard and tents
        if lod == 0:
            strip = sbox(-232, 2002, -201, 2053)
            yard = unary_union([g for k, g in S.items() if k in ("yard", "bare", "grass", "industrial")]).intersection(strip)
            if not yard.is_empty:
                m.drape("gravel", yard, 0.09, 8, "#b7ab93")   # above the +.06 yard/grass
            r = rng(cell, "market")
            for x, y in [(-225.0, 2047.5), (-216.5, 2047.0), (-208.0, 2048.5),
                         (-226.0, 2007.0), (-217.0, 2006.0)]:
                x += r.uniform(-1.0, 1.0); y += r.uniform(-0.6, 0.6)
                if not _ok_spot(S, x, y): continue
                if R.in_lane(x, y, 2.0): continue
                stall(m, x, y, r.uniform(80, 100), r.choice(["#9a4f3a", "#5f7465", "#8a5a44", "#7a8894"]))


def place(cell):
    S = surfaces(cell)
    cb = cell_box(cell)
    r = rng(cell, "place")

    def put(name, x, y, rot=0.0, sc=1.0):
        if not _ok_spot(S, x, y): return
        if R.in_lane(x, y, 0.3): return
        yield name, float(x), float(y), _z(S, x, y) + 0.02, rot, sc

    # ---- benches and bins at the tower / block entrances
    for bid in ("w167325717", "w167325745", "w167325561", "w167325569", "w167325576", "w167325559"):
        b = D.by_id.get(bid)
        if not b: continue
        for k, (ex, ey, nrm) in enumerate(entrance_pts(b, off=1.6)):
            bx, by = ex + nrm[0] * 1.4, ey + nrm[1] * 1.4
            rot = math.degrees(math.atan2(-nrm[1], -nrm[0]))       # faces the door
            if rng(bid, k, "seat").random() < 0.55:
                yield from put("furniture/bench_iron", bx, by, rot)
            if rng(bid, k, "bin").random() < 0.7:
                yield from put("furniture/bin_steel", bx + nrm[1] * 2.2, by - nrm[0] * 2.2, rot)

    # ---- school yard: benches along the paths, bike racks at the fence
    for x, y, rot in [(-306, 2081, 200), (-296, 2082, 160), (-345, 2072, 90), (-262, 2075, 270)]:
        yield from put("furniture/bench_iron", x, y, rot)
    for x, y in [(-256, 2062), (-258, 2066)]:
        yield from put("furniture/bike_rack", x, y, 90)
    yield from put("furniture/bin_steel", -260, 2078)
    yield from put("furniture/bin_steel", -300, 2088)

    # ---- market: bins and a bench by the tents
    for x, y in [(-221.0, 2049.5), (-212.0, 2045.6), (-204.5, 2050.5)]:
        yield from put("furniture/bin_steel", x, y)
    yield from put("furniture/bench", -215.0, 2044.6, 90)

    # ---- waste-container groups at the ends of the long blocks
    for x, y, rot in [(-372, 2155, 5), (-314, 2175, 15)]:
        if _ok_spot(S, x, y) and not R.in_lane(x, y, 1.0):
            for i in range(2 + (1 if rng(x, y, "n").random() < 0.5 else 0)):
                yield "furniture/container", x + i * 2.7 * math.cos(math.radians(rot)), y + i * 2.7 * math.sin(math.radians(rot)), \
                      float(ground(x, y)) + 0.06, rot, 1.0