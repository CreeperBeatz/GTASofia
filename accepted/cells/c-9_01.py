"""c-9_01 Karpuzitsa: the villa quarter between Rusokastro, Polk. St. Bachiyiski and Sedyanka.
1-2 floor houses of the 1920s-80s with deep gardens, garage rows, one 4-floor block.
The generic modules leave the plots open lawn: this adds what a person from here would see -
garden front fences with a gate and a worn path to the door, concrete aprons, clothes lines in
the side yards, small fenced vegetable beds, fruit trees, benches and waste containers by the street.
"""
import math
from shapely.geometry import Point, LineString, box as shbox
from ks import D, ground, rng, surfaces

CELL = "c-9_01"

# ---- named constants
FENCE_H = {"metal": 1.7, "panel": 1.6, "brick": 0.85, "hedge": 1.15}     # fence heights, m
GATE_W = 2.6                                                            # gate opening, m
PATH_W = 1.2                                                            # worn path width, m
PATH_DZ = 0.09                                                          # path stands above the terrain
PANEL_SEAM = 2.0                                                        # concrete fence panel width, m
SHEET_SEAM = 2.4                                                        # metal sheet panel width, m
METAL = ["#7b8484", "#6f7c78", "#868c8a", "#5e6a62", "#7a5040", "#67756b"]   # faded profnastil greens/greys/rust
PANEL = ["#a8a49a", "#9d9a92", "#b0aca0", "#96928a", "#a29e94"]         # concrete panels, dusty
BRICKW = ["#6f5b49", "#665243", "#755e4b", "#5f4c40"]                   # garden brick walls, sun-faded grey-brown
POST = "#7f7b71"                                                        # gate posts, weathered concrete
RAIL = "#6d7a76"                                                        # weathered rail metal
WOOD = "#8a7458"
OPEN_OK = ("grass", "yard", "bare", "wood")
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved", "parking", "steps")

_SF = None
_BOX = None


def _surfaces(cell):
    global _SF
    if _SF is None:
        _SF = surfaces(cell)
    return _SF


def surf_at(cell, x, y):
    """ground class at a point, '' if none"""
    sf = _surfaces(cell)
    for k in ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved",
              "path_unpaved", "parking", "steps", "cycleway", "flowerbed", "playground", "pitch",
              "wood", "grass", "yard", "bare", "industrial"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return k
    return ""





def _fence_line(b, e, off):
    """start/end of a fence segment parallel to edge e, pushed out by off"""
    n = e["normal"]
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    a = (p[0] + n[0] * off, p[1] + n[1] * off)
    c = (q[0] + n[0] * off, q[1] + n[1] * off)
    return a, c


def _ok_line(cell, box, a, c, trees=(), n=5):
    """true when the fence line stands on open ground inside the cell box and clear of tree trunks"""
    if not (box.contains(Point(a)) and box.contains(Point(c))):
        return False
    good = 0
    for i in range(n):
        t = i / (n - 1)
        x = a[0] + (c[0] - a[0]) * t
        y = a[1] + (c[1] - a[1]) * t
        if any((x - tx) ** 2 + (y - ty) ** 2 < 1.2 for tx, ty in trees):
            return False
        s = surf_at(cell, x, y)
        if s in OPEN_OK:
            good += 1
        elif s in BLOCK:
            return False
    return good >= n - 1


def _box_between(m, mat, a, c, h, t, z0, color=None):
    """a thin wall/box from a to c, height h, thickness t, base z0"""
    L = math.dist(a, c)
    if L < .3:
        return
    ang = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
    mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
    m.box(mat, (mx, my, z0 + h / 2), (L, t, h), rot=ang, color=color)


def build(cell, m, lod):
    if lod > 0:
        return
    global _BOX
    box = shbox(*D.cells[cell]["bounds"])
    _BOX = box
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == CELL]
    blds = [b for b in D.in_cell("buildings", cell)]
    polys = [b["ring"] for b in blds]

    for b in blds:
        if b["kind"] not in ("house", "yes", "apartments") or (b["levels"] or 1) > 2:
            continue
        if (b["area"] or 0) > 420:
            continue
        # street edge first, then any other free long edge (side yard fence) so plots read enclosed
        edges = sorted([e2 for e2 in (b["edges"] or []) if e2["party"] < .5 and e2.get("len", 0) >= 4],
                       key=lambda e2: e2.get("road_dist", 99))
        if not edges:
            continue
        r = rng(b["id"], "plot")
        style = r.choices(["metal", "panel", "brick", "hedge"], [.34, .26, .24, .16])[0]

        # find an offset that puts the fence on open ground in front of the plot:
        # prefer the plot edge (far from the house), fall back inwards
        line = None
        for e in edges[:2]:
            for off in (5.0, 4.2, 3.4, 2.6):
                a, c = _fence_line(b, e, off)
                if _ok_line(cell, box, a, c, trees):
                    line = (a, c, off, e)
                    break
            if line:
                break
        if not line:
            continue
        a, c, off, e = line
        L = math.dist(a, c)
        if L < 3:
            continue
        n = e["normal"]
        ang = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
        zg = ground((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)

        # gate: opening in the middle, a little off-centre
        gt = 0.35 + r.random() * 0.3
        gp = (a[0] + (c[0] - a[0]) * gt, a[1] + (c[1] - a[1]) * gt)
        g0 = (gp[0] - math.cos(math.radians(ang)) * GATE_W / 2, gp[1] - math.sin(math.radians(ang)) * GATE_W / 2)
        g1 = (gp[0] + math.cos(math.radians(ang)) * GATE_W / 2, gp[1] + math.sin(math.radians(ang)) * GATE_W / 2)

        h = FENCE_H[style]
        t = .06 if style in ("metal", "hedge") else .24
        if style == "hedge":
            _box_between(m, "hedge", a, g0, h, t, zg, color=None)
            _box_between(m, "hedge", g1, c, h, t, zg, color=None)
        elif style == "brick":
            _box_between(m, "brick", a, g0, h, t, zg, color=r.choice(BRICKW))
            _box_between(m, "brick", g1, c, h, t, zg, color=r.choice(BRICKW))
            # rail on top: two tubes and posts
            for pp in (a, g0, g1, c):
                m.tube("metal_dark", [(pp[0], pp[1], zg + h), (pp[0], pp[1], zg + h + .7)], .03, 4)
            for s0, s1 in ((a, g0), (g1, c)):
                m.tube("metal_dark", [(s0[0], s0[1], zg + h + .65), (s1[0], s1[1], zg + h + .65)], .02, 4)
        elif style == "panel":
            seam = PANEL_SEAM
            seg = [(a, g0), (g1, c)]
            for s0, s1 in seg:
                ln = math.dist(s0, s1)
                k = max(1, round(ln / seam))
                for i in range(k):
                    p0 = (s0[0] + (s1[0] - s0[0]) * i / k, s0[1] + (s1[1] - s0[1]) * i / k)
                    p1 = (s0[0] + (s1[0] - s0[0]) * (i + 1) / k, s0[1] + (s1[1] - s0[1]) * (i + 1) / k)
                    _box_between(m, "concrete", p0, p1, h, .12, zg, color=r.choice(PANEL))
        else:  # metal sheet
            for s0, s1 in ((a, g0), (g1, c)):
                ln = math.dist(s0, s1)
                k = max(1, round(ln / SHEET_SEAM))
                col = r.choice(METAL)
                for i in range(k):
                    p0 = (s0[0] + (s1[0] - s0[0]) * i / k, s0[1] + (s1[1] - s0[1]) * i / k)
                    p1 = (s0[0] + (s1[0] - s0[0]) * (i + 1) / k, s0[1] + (s1[1] - s0[1]) * (i + 1) / k)
                    _box_between(m, "metal", p0, p1, h, .05, zg, color=col)
        # gate posts + concrete apron under the gate
        for pp in (g0, g1):
            m.box("concrete", (pp[0], pp[1], zg + .6), (.22, .22, 1.2), rot=ang, color=POST)
        m.box("paving_slab", (gp[0], gp[1], zg + .05), (GATE_W + .4, 1.6, .1), rot=ang, color="#b7b3ab")

        # worn path from the gate to the front door
        pm = ((b["ring"][e["i"]][0] + b["ring"][(e["i"] + 1) % len(b["ring"])][0]) / 2,
              (b["ring"][e["i"]][1] + b["ring"][(e["i"] + 1) % len(b["ring"])][1]) / 2)
        pts = [gp, ((gp[0] + pm[0]) / 2 + (r.random() - .5) * .8, (gp[1] + pm[1]) / 2 + (r.random() - .5) * .8), pm]
        m.ribbon("gravel", pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ)

        # clothes line in the side yard (opposite the street edge)
        if r.random() < .4:
            opp = [e2 for e2 in (b.edges or []) if e2["party"] < .5 and e2 is not e and e2["len"] >= 4]
            if opp:
                e2 = max(opp, key=lambda e2: e2["len"])
                n2 = e2["normal"]
                p2, q2 = b["ring"][e2["i"]], b["ring"][(e2["i"] + 1) % len(b["ring"])]
                m2 = ((p2[0] + q2[0]) / 2 + n2[0] * 2.2, (p2[1] + q2[1]) / 2 + n2[1] * 2.2)
                if surf_at(cell, m2[0], m2[1]) in OPEN_OK and box.contains(Point(m2)):
                    z2 = ground(m2[0], m2[1])
                    u = math.degrees(math.atan2(q2[1] - p2[1], q2[0] - p2[0]))
                    w = min(4.0, math.dist(p2, q2) - 1)
                    pa = (m2[0] - math.cos(math.radians(u)) * w / 2, m2[1] - math.sin(math.radians(u)) * w / 2)
                    pb = (m2[0] + math.cos(math.radians(u)) * w / 2, m2[1] + math.sin(math.radians(u)) * w / 2)
                    for pp in (pa, pb):
                        m.tube("wood", [(pp[0], pp[1], z2), (pp[0], pp[1], z2 + 2.2)], .07, 5, color=WOOD)
                    # wires thick enough to read as hairlines from the street, plus a top crossbar
                    m.tube("metal_dark", [(pa[0], pa[1], z2 + 2.18), (pb[0], pb[1], z2 + 2.18)], .02, 4)
                    for zz in (1.8, 1.45):
                        m.tube("metal_dark", [(pa[0], pa[1], z2 + zz), (pb[0], pb[1], z2 + zz)], .018, 4)

    # small fenced vegetable beds in the open ground by the garages and the side yards
    for gx, gy in ((-3506, -1316), (-3462, -1352), (-3592, -1287),
                   (-3452, -1288), (-3478, -1283), (-3551, -1262)):
        w, d = 3.5, 2.5
        corners = [(gx - w / 2, gy - d / 2), (gx + w / 2, gy - d / 2), (gx + w / 2, gy + d / 2), (gx - w / 2, gy + d / 2)]
        if not all(box.contains(Point(*c)) for c in corners):
            continue
        if any(surf_at(cell, *c) not in OPEN_OK for c in corners):
            continue
        z0 = ground(gx, gy)
        for i in range(4):
            p, q = corners[i], corners[(i + 1) % 4]
            m.tube("metal_dark", [(p[0], p[1], z0), (p[0], p[1], z0 + .8)], .03, 4)
            m.tube("metal_dark", [(p[0], p[1], z0 + .7), (q[0], q[1], z0 + .7)], .012, 4)
            m.tube("metal_dark", [(p[0], p[1], z0 + .4), (q[0], q[1], z0 + .4)], .012, 4)
        m.drape("soil", shbox(gx - w / 2 + .1, gy - d / 2 + .1, gx + w / 2 - .1, gy + d / 2 - .1), .06, 1.0)


def place(cell):
    box = shbox(*D.cells[cell]["bounds"])
    blds = D.in_cell("buildings", cell)

    # benches on the pavement near the two corners where people wait
    for (bx, by), rot in (((-3467.5, -1262.0), 200), ((-3541.0, -1332.0), 25)):
        s = surf_at(cell, bx, by)
        if s not in ("pavement", "path_paved", "grass", "yard"):
            continue
        if s in ("pavement", "path_paved"):
            z = ground(bx, by) + .13
        else:
            z = ground(bx, by) + .06
        yield "furniture/bench_iron", bx, by, z, rot, 1.0

    # waste containers in groups by the garage rows and the 4-floor block
    for wx, wy, rot in ((-3508.5, -1318.5, 0), (-3457.5, -1362.0, 90), (-3563.0, -1216.5, 20)):
        s = surf_at(cell, wx, wy)
        if s in ("pavement", "grass", "yard", "bare", "parking"):
            z = ground(wx, wy) + (.13 if s in ("pavement", "path_paved") else .06)
            yield "furniture/container_green", wx, wy, z, rot, 1.0
            yield "furniture/bin_steel", wx + 1.2, wy + .4, z, rot + 90, 1.0

    # fruit trees in the gardens: old village plots always have them
    r = rng("c-9_01", "orchard")
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == CELL]
    from shapely.geometry import Polygon
    placed = 0
    tries = 0
    while placed < 10 and tries < 400:
        tries += 1
        x = r.uniform(box.bounds[0] + 6, box.bounds[2] - 6)
        y = r.uniform(box.bounds[1] + 6, box.bounds[3] - 6)
        if surf_at(cell, x, y) not in ("grass", "yard"):
            continue
        if any(math.hypot(x - tx, y - ty) < 4 for tx, ty in trees):
            continue
        if any(Polygon(p).distance(Point(x, y)) < 2.5 for p in (b["ring"] for b in blds)):
            continue
        z = ground(x, y) + .06
        yield "trees/fruit", x, y, z, r.uniform(0, 360), r.uniform(.8, 1.15)
        placed += 1