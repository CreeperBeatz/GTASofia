"""c06_17 — Krasno Pole, blk 40/47 rows and the blk 41 slab along бул. Никола Мушанов.
What the generic modules leave empty, this fills:
  * worn dirt desire-lines from every mapped entrance: a stub from each door to a
    parallel path that runs along the facade (the way residents actually walk),
  * a hand-walked gravel-worn line along the blk 41 facade towards the boulevard,
  * the ДГ №126 „Тинтява" compound: solid coloured panels along the mapped ring,
    a gate on the south-east side, a worn path from the gate, shrubs inside,
  * the little playground by blk 47: a sand bed and the equipment (props below),
  * benches and bins by the busiest entrances.
Sizes in metres; everything deterministic (rng seeded from the cell name).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CELL = "c06_17"
WORN_DZ = 0.085          # worn dirt over the yard (yard lies at .06)
STUB_W = 1.5             # path from a door to the parallel line
PAR_W = 2.2              # the parallel path along the facade
PAR_OFF = 3.4            # its distance from the facade
K_H = 1.8                # kindergarten fence height (solid panels)
K_GATE = (-503.9, 1921.9)   # gate on the south-east side of the ring
K_GATE_W = 3.0
PLAY = (-534.8, 1845.6)     # the little playground by blk 47
PLAY_W, PLAY_H = 11.0, 8.0

# =====================================================================
#  helpers (standalone: nothing is imported from other cell files)
# =====================================================================
def _clip(g, cb, cut):
    if g is None or g.is_empty:
        return None
    g = g.intersection(cb).difference(cut)
    return g if not g.is_empty and g.area > 0.5 else None


def _path(g, w, cb, cut):
    return _clip(g.buffer(w / 2, cap_style=2, join_style=2), cb, cut)


def _z(x, y, dz=0.0):
    return float(ground(x, y)) + dz


def _worn_soil(m, worn, sf, step):
    """Worn paths must not vanish under the pavement slabs (.13): the part over
    yard/grass is drawn at .085, the part crossing paving at .155 (2 cm clear)."""
    hi = unary_union([sf[k] for k in ("pavement", "path_paved", "cycleway", "steps")
                      if k in sf and sf[k] is not None]) if any(k in sf for k in ("pavement", "path_paved")) else None
    lo = worn.difference(hi) if hi is not None else worn
    if not lo.is_empty and lo.area > .5:
        m.drape("soil", lo, WORN_DZ, step, "#c8b79c")
    up = worn.intersection(hi) if hi is not None else None
    if up is not None and not up.is_empty and up.area > .5:
        m.drape("soil", up, .155, step, "#c8b79c")


def _lane():
    """The traffic-lane area the checker uses: drivable roads near this cell."""
    near = cell_box(CELL).buffer(30)
    polys = [RO.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2)
             for rd in RO.drivable()
             if not rd.get("tunnel") and not rd.get("bridge") and RO.line(rd).intersects(near)]
    return unary_union(polys) if polys else Point(1e7, 1e7)


def _doors():
    """(door point, outward normal) for every mapped entrance of the cell."""
    out = []
    for b in D.in_cell("buildings", CELL):
        ring = b.ring
        cx = sum(p[0] for p in ring) / len(ring)
        cy = sum(p[1] for p in ring) / len(ring)
        for e in (b.entrances or []):
            i, at = e["edge"], e["at"]
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 1e-6:
                continue
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            n = (d[1], -d[0])
            mx, my = p[0] + d[0] * at, p[1] + d[1] * at
            if (mx + n[0] - cx) ** 2 + (my + n[1] - cy) ** 2 < (mx - cx) ** 2 + (my - cy) ** 2:
                n = (-n[0], -n[1])
            out.append(((mx + n[0] * .5, my + n[1] * .5), n))
    return out


def _door_paths(cb, cut):
    """Worn paths: a stub from each door out to a parallel line along the facade."""
    out = []
    for b in D.in_cell("buildings", CELL):
        ring = b.ring
        cx = sum(p[0] for p in ring) / len(ring)
        cy = sum(p[1] for p in ring) / len(ring)
        for e in (b.entrances or []):
            i, at = e["edge"], e["at"]
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 1e-6:
                continue
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            n = (d[1], -d[0])
            mx, my = p[0] + d[0] * at, p[1] + d[1] * at
            if (mx + n[0] - cx) ** 2 + (my + n[1] - cy) ** 2 < (mx - cx) ** 2 + (my - cy) ** 2:
                n = (-n[0], -n[1])
            par = LineString([(p[0] + n[0] * PAR_OFF, p[1] + n[1] * PAR_OFF),
                              (q[0] + n[0] * PAR_OFF, q[1] + n[1] * PAR_OFF)])
            g = _path(par, PAR_W, cb, cut)
            if g is not None:
                out.append(g)
            dx, dy = mx + n[0] * .5, my + n[1] * .5
            stub = LineString([(dx, dy), (dx + n[0] * (PAR_OFF + .3), dy + n[1] * (PAR_OFF + .3))])
            g = _path(stub, STUB_W, cb, cut)
            if g is not None:
                out.append(g)
    return out


def _bush(m, x, y, r):
    """One shrub: two crossed hedge cards, low."""
    z = _z(x, y, .05)
    w, h = r.uniform(.8, 1.3), r.uniform(.55, .95)
    tint = r.choice(["#eef2e2", "#e4ecd4", "#f2f4e8"])
    for rot in (r.uniform(0, math.pi), r.uniform(0, math.pi)):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.quad("hedge", (x - ca, y - sa, z), (x + ca, y + sa, z),
               (x + ca, y + sa, z + h), (x - ca, y - sa, z + h), tint,
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _kindergarten_poly():
    for a in D.in_cell("areas", CELL):
        if a["kind"] == "amenity=kindergarten":
            return Polygon(a["ring"])
    return None


# =====================================================================
#  geometry
# =====================================================================
def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "detail")
    sf, cb = surfaces(cell), cell_box(cell)
    cut = unary_union([sf[k] for k in ("building", "carriageway", "tram_bed", "water", "cut")
                       if k in sf and sf[k] is not None])
    step = 4 if lod == 0 else 8

    # ---- worn desire-lines from the entrances
    worn = [g for g in _door_paths(cb, cut) ]
    # blk 41 (w167325881): a walk along its boulevard facade (no entrances mapped)
    blk41 = [(-468, 1850), (-384, 1927)]
    n = (0.68, -0.74)                              # out towards the boulevard
    line = LineString([(blk41[0][0] + n[0] * 6, blk41[0][1] + n[1] * 6),
                       (blk41[1][0] + n[0] * 6, blk41[1][1] + n[1] * 6)])
    g = _path(line, 1.8, cb, cut)
    if g is not None:
        worn.append(g)
    if worn:
        _worn_soil(m, unary_union(worn), sf, step)

    # ---- the playground bed by blk 47 (equipment comes from place())
    cx, cy = PLAY
    bed = sbox(cx - PLAY_W / 2 + 2, cy - PLAY_H / 2 + 1.5,
               cx + PLAY_W / 2 - 2, cy + PLAY_H / 2 - 1.5).buffer(2.4, quad_segs=6)
    bed = _clip(bed, cb, cut)
    if bed is not None:
        m.drape("sand", bed, .09, 4, "#dde2e0")

    if lod:
        return

    # ---- kindergarten compound: solid coloured panels along the mapped ring
    K = _kindergarten_poly()
    if K is not None:
        lane = _lane().buffer(1.0)
        ring = list(K.exterior.coords)
        gate = Point(K_GATE)
        segs, cur = [], []
        n_seg = len(ring) - 1
        for i in range(n_seg):
            a, b = ring[i], ring[i + 1]
            ls = LineString([a, b])
            k = max(1, int(ls.length / 2.4))
            for t in np.linspace(0, 1, k + 1)[:-1]:
                s0 = t * ls.length
                p = ls.interpolate(s0)
                q = ls.interpolate(min(s0 + .5, ls.length))
                mid = ls.interpolate(min(s0 + 1.2, ls.length))
                skip = (K.contains(Point(mid.x, mid.y)) or        # through the building
                        mid.distance(gate) < K_GATE_W / 2 or      # the gate itself
                        lane.contains(Point(mid.x, mid.y)))      # across a drive
                if skip:
                    if len(cur) > 1:
                        segs.append(cur)
                    cur = []
                    continue
                cur.append((mid.x, mid.y, math.degrees(math.atan2(q.y - p.y, q.x - p.x)), ls.length))
        if len(cur) > 1:
            segs.append(cur)
        cols = ["#7d8f80", "#87987f", "#75897c", "#8b9a86"]
        for run in segs:
            for k2, (x, y, ang, _) in enumerate(run):
                z0 = _z(x, y, .06)
                m.box("metal", (x, y, z0 + K_H / 2), (2.45, .05, K_H), ang,
                      cols[(k2 + int(x * 7 + y * 3)) % 4])
        # worn path from the gate out to the south-east
        out = (K_GATE[0] - sum(p[0] for p in ring) / len(ring), K_GATE[1] - sum(p[1] for p in ring) / len(ring))
        ol = math.hypot(*out)
        gp = LineString([K_GATE, (K_GATE[0] + out[0] / ol * 9, K_GATE[1] + out[1] / ol * 9)])
        g = _path(gp, 1.8, cb, cut)
        if g is not None:
            _worn_soil(m, g, sf, 2)
        # shrubs inside the compound, along the fence
        e = K.exterior
        for t in np.linspace(0, 1, 14, endpoint=False):
            q = e.interpolate(t, normalized=True)
            x = q.x + (K.centroid.x - q.x) * .06
            y = q.y + (K.centroid.y - q.y) * .06
            p = Point(x, y)
            if K.contains(p) and not cut.contains(p) and not RO.in_lane(x, y, 1.0):
                _bush(m, x, y, r)

    # ---- a few shrubs by the blk 40 facade path and the playground
    for (x, y) in ((-545.0, 1806.0), (-531.0, 1819.0), (-518.0, 1832.0), (-505.0, 1845.0),
                   (-528.0, 1852.0), (-541.0, 1856.0), (-524.0, 1888.0), (-536.0, 1900.0)):
        p = Point(x, y)
        if cut.contains(p) or RO.in_lane(x, y, 1.2):
            continue
        _bush(m, x, y, r)


# =====================================================================
#  props
# =====================================================================
def _ok(x, y, margin=.5):
    if RO.in_lane(x, y, margin):
        return False
    for b in D.in_cell("buildings", CELL):
        if Polygon(b.ring).buffer(.3).contains(Point(x, y)):
            return False
    return True


def place(cell):
    # benches and bins by the busiest entrances (blk 40 middle, blk 47, blk 41 corner)
    for (x, y, rot) in ((-522.6, 1816.0, 315.0), (-509.6, 1828.3, 315.0), (-496.5, 1840.7, 315.0),
                        (-543.0, 1870.5, 315.0), (-557.3, 1856.8, 315.0), (-526.1, 1886.9, 45.0),
                        (-549.8, 1914.9, 45.0)):
        if _ok(x, y, .6):
            yield "furniture/bench", x, y, _z(x, y, .07), rot, 0.95
    for (x, y) in ((-521.5, 1813.0), (-549.5, 1854.5), (-524.5, 1883.5), (-548.0, 1911.0),
                   (-495.0, 1837.0), (-555.5, 1868.0)):
        if _ok(x, y, .6):
            yield "furniture/bin_steel", x, y, _z(x, y, .07), 20.0, 1.0
    # the playground by blk 47: a full little set on the sand
    cx, cy = PLAY
    for (nm, dx, dy, rot) in (("furniture/swing", -3.2, .3, 15.0), ("furniture/slide", 3.0, 1.2, 190.0),
                              ("furniture/climbing_frame", 1.2, -2.2, 80.0),
                              ("furniture/spring_rider", -1.6, 2.4, 250.0)):
        x, y = cx + dx, cy + dy
        if _ok(x, y, .4):
            yield nm, x, y, _z(x, y, .09), rot, 1.0
    # bin at the kindergarten gate
    if _ok(-501.5, 1919.5, .6):
        yield "furniture/bin_steel", -501.5, 1919.5, _z(-501.5, 1919.5, .07), 130.0, 1.0