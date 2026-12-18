"""c-4_07 (Овча купел 4, villa district south of Бързарица + the Радоев modern row).

What the generic modules leave empty, filled here:
  - the three 5-floor modern flats on Радоев / west road: paved entrance aprons,
    paths to the pavement, small front flower beds (they have no entrance records,
    so the apron is placed on the facade edge that faces the given target point);
  - Градина Овча купел (the big scrub park east of Бързарица): worn gravel walks
    radiating from the Бързарица/Парашчук junction, benches, a picnic table, a bin;
  - the back-yard playground court: worn gate path + two front flower beds
    (the play equipment itself is placed by props/furniture from the area record);
  - the private parking by the dentist: cars and entrance bollards (props);
  - villa houses that face a mapped road: worn gate paths + front flower beds.
lod 1 keeps only the aprons and the main park walk (flat, cheap)."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng

CELL = SBox(-2600, -200, -2400, 0)
PAV = 0.15          # our paving lies >= 2 cm above yard (0.06) / pavement (0.13)
BED = 0.12          # flower beds on grass
WEAR = 0.03         # worn gravel paths: below the 0.2 m lane threshold

# the named residential roads houses actually front (id list; polylines read from data)
ROAD_IDS = ("w157756014", "w312687589", "w477255381", "w397708510",
            "w1564749145", "w1564750338")
MODERN = ("w174920890", "w174920995", "w174920941")
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


def _clip(g):
    return g.intersection(CELL) if g and not g.is_empty else g


def _strip(m, pts, w, mat="gravel", dz=WEAR):
    g = _clip(LineString(pts).buffer(w / 2, cap_style=2, join_style=2))
    if g is None or g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step=2)


def _pad(m, poly, mat="paving_slab", dz=PAV):
    g = _clip(poly)
    if g is None or g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step=2)


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        m.quad("plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color=color)


def _bed(m, x, y, w, h, r, n=10):
    """small front flower bed: soil, kerb stones, flower clumps"""
    g = SBox(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    if not CELL.contains(g):
        return
    m.drape("soil", g, BED, step=2)
    for k in range(n):
        cx, cy = r.uniform(x - w / 2 + .3, x + w / 2 - .3), r.uniform(y - h / 2 + .3, y + h / 2 - .3)
        _clump(m, cx, cy, ground(cx, cy) + BED, r.uniform(.45, .8), r.uniform(.2, .38), r.choice(FLOWERS))


def _apron(m, bid, tx, ty, w=5.0, d=3.0, path=None, pw=2.0):
    """paved entrance pad on the facade facing (tx, ty) + optional path to it.
    Concave rings can face an edge inwards, so candidate edges are tried in
    score order until the pad centre lands clear of every building."""
    b = D.by_id[bid]
    cands = []
    rp = b["ring"]
    for i in range(len(rp)):
        p, q = rp[i], rp[(i + 1) % len(rp)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 1.5:
            continue
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = uy, -ux                                # outward (ring ccw)
        dx, dy = tx - mx, ty - my
        ddir = math.hypot(dx, dy) or 1
        cands.append(((nx * dx + ny * dy) / ddir, mx, my, nx, ny, math.degrees(math.atan2(uy, ux))))
    cands.sort(key=lambda c: -c[0])
    others = [Polygon(o["ring"]) for o in D.buildings]
    for s, mx, my, nx, ny, rot in cands:
        cx, cy = mx + nx * (d / 2 + 0.2), my + ny * (d / 2 + 0.2)
        if any(pl.covers(Point(cx, cy)) for pl in others):
            continue
        poly = shapely.affinity.rotate(SBox(-w / 2, -d / 2, w / 2, d / 2), rot, origin=(0, 0))
        _pad(m, shapely.affinity.translate(poly, cx, cy))
        if path:
            vx, vy = tx - cx, ty - cy
            dist = math.hypot(vx, vy) or 1
            stop = min(dist - 2.5, dist)
            sx, sy = cx + vx / dist * stop, cy + vy / dist * stop
            _strip(m, [(cx, cy), (sx, sy)], pw, "paving", PAV)
        return (cx, cy)
    return None


def _road_polys():
    out = []
    for rid in ROAD_IDS:
        for rd in D.roads:
            if rd["id"] == rid:
                out.append(LineString(rd["pts"]))
                break
    return out


def _gate_paths(m, r):
    """worn path + bed for houses within 13 m of a mapped residential road"""
    polys = _road_polys()
    skip = set(MODERN)
    for b in D.buildings:
        if b["cell"] != "c-4_07" or b["id"] in skip:
            continue
        if b.get("kind") in ("shed", "garages", "warehouse", "utility"):
            continue
        if b["area"] < 45:
            continue
        cx, cy = b["centre"]
        best, bd = None, 1e9
        for ln in polys:
            # nearest point of this road to the building centre
            d = ln.distance(Point(cx, cy))
            if d < bd:
                bd = d
                best = ln.interpolate(ln.project(Point(cx, cy)))
        if best is None or not (2.5 <= bd <= 13.0):
            continue
        # front = ring edge whose midpoint is nearest the road point
        rp = b["ring"]
        edges = [((rp[i], rp[(i + 1) % len(rp)])) for i in range(len(rp))]
        fp, fq = min(edges, key=lambda pq: math.dist(
            ((pq[0][0] + pq[1][0]) / 2, (pq[0][1] + pq[1][1]) / 2), (best.x, best.y)))
        mid = ((fp[0] + fq[0]) / 2, (fp[1] + fq[1]) / 2)
        # start a step outside the facade, stop short of the carriageway edge
        vx, vy = best.x - mid[0], best.y - mid[1]
        dist = math.hypot(vx, vy) or 1
        sx, sy = mid[0] + vx / dist * 0.8, mid[1] + vy / dist * 0.8
        ex, ey = best.x - vx / dist * 2.8, best.y - vy / dist * 2.8
        _strip(m, [(sx, sy), (ex, ey)], 1.1, "gravel", WEAR)
        # one small bed beside the gate, offset along the facade
        L = math.dist(fp, fq) or 1
        ux, uy = (fq[0] - fp[0]) / L, (fq[1] - fp[1]) / L
        bx, by = mid[0] + ux * 2.6 + vx / dist * 1.2, mid[1] + uy * 2.6 + vy / dist * 1.2
        if r.random() < 0.75:
            _bed(m, bx, by, 3.0, 1.4, r, n=7)


def build(cell, m, lod):
    r = rng(cell, "cells4_07")

    # ---- the three 5-floor flats: aprons + paths + beds
    _apron(m, "w174920995", -2522, -44, w=5, d=3, path=(-2522, -44), pw=2.2)   # Радоев 21Б
    _apron(m, "w174920941", -2589, -20, w=6, d=3, path=(-2589, -20), pw=2.2)   # dentist, front road
    _apron(m, "w174920890", -2549, -60, w=5, d=3)                              # court side, no path
    if not lod:
        for (bx, by) in ((-2528.5, -44), (-2530, -52), (-2596, -16), (-2565, -14), (-2548, -66)):
            _bed(m, bx, by, 3.5, 1.5, r, n=8)

    # ---- Градина Овча купел: gravel walks from the Бързарица/Парашчук junction
    if lod <= 1:
        _strip(m, [(-2450, -145), (-2468, -139), (-2487, -150), (-2499, -163)], 1.6, "gravel", WEAR)
    if not lod:
        _strip(m, [(-2487, -150), (-2481, -170), (-2466, -184)], 1.4, "gravel", WEAR)
        _strip(m, [(-2468, -139), (-2462, -122), (-2455, -108)], 1.4, "gravel", WEAR)

    # ---- back-yard playground: worn gate path + beds on its north/east side
    _strip(m, [(-2503, -182), (-2504.5, -187)], 1.2, "gravel", WEAR)
    if not lod:
        _bed(m, -2501, -183.5, 3.5, 1.4, r, n=7)
        _bed(m, -2496.5, -190, 1.4, 3.0, r, n=6)

    # ---- villa houses facing a mapped road: gate paths + beds
    _gate_paths(m, r)


def place(cell):
    r = rng(cell, "place4_07")
    # park: benches facing the walks, picnic table, bin
    for (x, y, a) in ((-2456, -141.5, 150), (-2489, -152, 300), (-2459, -116, 60)):
        yield "furniture/bench", x, y, ground(x, y), a, 1.0
    yield "furniture/picnic_table", -2488, -160, ground(-2488, -160), 20, 1.0
    yield "furniture/bin_steel", -2453, -142, ground(-2453, -142), r.uniform(0, 360), 1.0
    # playground court: one bench at its north edge
    yield "furniture/bench", -2497.5, -184, ground(-2497.5, -184), 90, 1.0
    # parking by the dentist: three cars + bollards flanking the entry
    for (x, y, a) in ((-2561, -9.5, 90), (-2561, -4.5, 90), (-2567, -9, 90)):
        yield "vehicles/" + r.choice(("hatch", "logan", "compact", "punto", "wagon")), \
            x, y, ground(x, y), a + r.uniform(-3, 3), 1.0
    for (x, y) in ((-2572.5, -3), (-2567, -0.8)):
        yield "furniture/bollard", x, y, ground(x, y), 0, 1.0
    # bins by the modern-flat entrances (clear of the footprints)
    for (x, y) in ((-2529, -49), (-2596.5, -17.5), (-2533, -70)):
        yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0