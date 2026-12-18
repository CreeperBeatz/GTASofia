"""c42_19 — the old village end of Suhata reka (ul. Batunya, Pastirna, Momina Klisura, Vacha, Vershets).
Small pre-1975 houses with big garden plots, paved-stone streets, the DG №110 kindergarten yard.
What the generic modules leave empty here:
  - worn dirt paths from each front door to the pavement (people do not walk on grass),
  - clothes lines in the side gardens,
  - the kindergarten boundary wall with a gate, its playground and a bench,
  - a couple of benches under the big street trees.
All sizes in metres; everything placed from the map data, deterministic via rng(b.id, ...)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
FENCE_H = 1.55          # kindergarten boundary wall
FENCE_T = 0.16          # wall thickness
POST = 0.20             # concrete post width
POST_STEP = 2.6         # post spacing
PATH_W = 1.15           # worn village path
CLOT_H = 2.15           # clothes-line pole
CLOT_LEN = 6.0          # clothes line length
GATE_W = 4.0            # kindergarten gate opening

# kindergarten DG №110 (area w245182624): fence just inside the plot, south side pulled
# back to the edge of the pavement along Batunya (the mapped area runs onto the carriageway)
# west side follows the Pastirna carriageway edge (lane probe: max x 6625 at y2212 → 6628 at y2258) + ~1.2 m
KG_FENCE = [(6627.0, 2211.5), (6703.4, 2211.5), (6703.5, 2251.4), (6629.5, 2257.8)]
KG_GATE_X = 6652.0      # gate centre on the south wall, in line with the main entrance
KG_BLDG = Polygon(D.by_id["w166204884"].ring)

WALL_C, POST_C = "#ddd5c0", "#b6b0a4"       # sun-faded plaster wall, dusty concrete posts
BLOCKERS = ("building", "carriageway", "tram_bed", "water", "cycleway")


def _cls(sf, x, y):
    """ground-surface class at a point, or None"""
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.contains(p):
            return k
    return None


def _free(sf, x, y):
    """true where a person-sized object may stand: no car, no building, real ground"""
    if R.in_lane(x, y):
        return False
    return _cls(sf, x, y) in ("grass", "yard", "pavement", "path_paved", "path_unpaved", "parking", "bare")


def _fence(m, p, q, mat, color):
    """plaster wall p->q following the terrain, with concrete posts"""
    L = math.dist(p, q)
    if L < 0.4:
        return
    a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    zp, zq = float(ground(*p)), float(ground(*q))
    zlo, zhi = min(zp, zq) - 0.25, max(zp, zq) + FENCE_H
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    m.box(mat, (mx, my, (zlo + zhi) / 2), (L, FENCE_T, zhi - zlo), rot=a, color=color)
    n = max(1, round(L / POST_STEP))
    for i in range(n + 1):
        t = i / n
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        z = float(ground(x, y))
        m.box("concrete", (x, y, z + (FENCE_H + 0.10) / 2 - 0.15), (POST, POST, FENCE_H + 0.25), rot=a, color=POST_C)


def build(cell, m, lod):
    if lod > 0:
        return                      # far away: paths and fences are noise
    sf = surfaces(cell)
    r = rng(cell, "cell")
    bx = D.cells[cell]["bounds"]
    inside = shapely.box(bx[0] - 1, bx[1] - 1, bx[2] + 1, bx[3] + 1)

    # ---- worn paths from the front door to the pavement -------------------------
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("residential", "house") or b.area > 420:
            continue
        cands = [e for e in b.edges if e["party"] < 0.35 and e.get("road_dist", 99) < 30]
        if not cands:
            continue
        e = min(cands, key=lambda e: e["road_dist"])
        i = e["i"]
        p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        n = e["normal"]
        pts = [(mid[0] + n[0] * 0.25, mid[1] + n[1] * 0.25)]
        for s in np.arange(0.8, 13.0, 0.8):
            x, y = mid[0] + n[0] * s, mid[1] + n[1] * s
            if not inside.contains(Point(x, y)):
                break
            c = _cls(sf, x, y)
            if c in BLOCKERS:
                break
            pts.append((x, y))
            if c == "pavement":
                break
        if len(pts) > 1:
            m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + 0.09,
                     color=r.choice([None, "#e8e0d2", "#d9d2c4"]))

    # ---- clothes lines in side gardens ------------------------------------------
    near = [b for b in D.buildings if inside.buffer(40).covers(b.poly()) or shapely.box(*bx).intersects(b.poly())]
    nearpoly = [(Polygon(b.ring).buffer(-0.3), b) for b in near]
    for b in D.in_cell("buildings", cell):
        if b.kind != "residential" or b.area > 420:
            continue
        r2 = rng(b.id, "clothes")
        if r2.random() > 0.34:
            continue
        cands = [e for e in b.edges if e["party"] < 0.3]
        if not cands:
            continue
        e = r2.choice(cands)
        i = e["i"]
        p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        L = math.dist(p0, p1)
        if L < 6:
            continue
        ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        nx, ny = e["normal"]
        cx, cy = (p0[0] + p1[0]) / 2 + nx * 2.6, (p0[1] + p1[1]) / 2 + ny * 2.6
        a = (cx - ux * CLOT_LEN / 2, cy - uy * CLOT_LEN / 2)
        c2 = (cx + ux * CLOT_LEN / 2, cy + uy * CLOT_LEN / 2)
        if not (_free(sf, *a) and _free(sf, *c2)):
            continue
        if any(g.covers(Point(*a)) or g.covers(Point(*c2)) for g, _ in nearpoly):
            continue
        za, zb = float(ground(*a)), float(ground(*c2))
        for (x, y, z) in ((a[0], a[1], za), (c2[0], c2[1], zb)):
            m.tube("metal_dark", [(x, y, z - 0.05), (x, y, z + CLOT_H)], 0.028, sides=5)
        m.tube("rail", [(a[0], a[1], za + CLOT_H), (cx, cy, (za + zb) / 2 + CLOT_H - 0.12),
                        (c2[0], c2[1], zb + CLOT_H)], 0.012, sides=4)

    # ---- kindergarten DG №110: boundary wall, gate, worn path to the door -------
    ring = KG_FENCE
    for k in range(len(ring)):
        p, q = ring[k], ring[(k + 1) % len(ring)]
        if k == 0:      # south wall with the gate gap
            g0, g1 = KG_GATE_X - GATE_W / 2, KG_GATE_X + GATE_W / 2
            _fence(m, p, (g0, p[1]), "plaster", WALL_C)
            _fence(m, (g1, q[1]), q, "plaster", WALL_C)
            z = float(ground(KG_GATE_X, p[1]))
            for s in (-1, 1):      # two framed metal gate leaves, closed
                m.box("metal_dark", (KG_GATE_X + s * GATE_W / 4, p[1], z + 0.72),
                      (GATE_W / 2 - 0.08, 0.06, 1.44), color="#5d6a63")
            m.box("metal_dark", (KG_GATE_X, p[1], z + 1.47), (GATE_W, 0.08, 0.08), color="#5d6a63")
        else:
            _fence(m, p, q, "plaster", WALL_C)
    m.ribbon("gravel", [(KG_GATE_X, 2211.5), (KG_GATE_X, 2209.2)], PATH_W,
             lambda xs, ys: ground(xs, ys) + 0.15)


def place(cell):
    """playground and benches; z from ground(), +0.13 on the pavement"""
    sf = surfaces(cell)
    z = lambda x, y: float(ground(x, y)) + (0.13 if _cls(sf, x, y) == "pavement" else 0.0)
    # kindergarten yard (fenced plot, building to the north)
    for name, x, y, rot in (
        ("furniture/slide", 6640.5, 2220.0, 90),
        ("furniture/swing", 6651.0, 2218.5, 0),
        ("furniture/climbing_frame", 6663.0, 2220.5, 90),
        ("furniture/spring_rider", 6657.0, 2226.0, 40),
        ("furniture/bench", 6630.0, 2214.0, 90),
        ("furniture/info_board", 6647.5, 2212.6, -90),
        ("furniture/bin_steel", 6656.5, 2212.6, 0),
    ):
        if _free(sf, x, y) and not KG_BLDG.buffer(-0.3).covers(Point(x, y)):
            yield name, x, y, round(z(x, y), 2), rot, 1.0
    # benches under the big street trees (first two valid spots, deterministic order)
    trees = sorted([p for p in D.points.get("tree", []) if p.get("cell") == cell and p.get("crown", 0) >= 9],
                   key=lambda p: (p["x"], p["y"]))
    placed = 0
    for t in trees:
        if placed >= 2:
            break
        for ang in range(0, 360, 45):
            x = t["x"] + 2.6 * math.cos(math.radians(ang))
            y = t["y"] + 2.6 * math.sin(math.radians(ang))
            if _free(sf, x, y):
                yield "furniture/bench", round(x, 2), round(y, 2), round(z(x, y), 2), \
                    round(math.degrees(math.atan2(t["y"] - y, t["x"] - x)), 1), 1.0
                placed += 1
                break