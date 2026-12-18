"""c58_00: the green belt along buл. Iskarsko shose - tram line, footway, the
Academy of Sciences research centre (six skillion sheds) and old paths through
the trees. A small paved entry with flower beds south of the centre door, a
worn earth path to the paved footway, old worn traces on the old path, benches
behind the lamp posts looking at the boulevard."""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, surfaces, rng
from ks import roads as R

SF = {}


def _sf(cell):
    if cell not in SF:
        SF[cell] = surfaces(cell)
    return SF[cell]


def _cls(cell, x, y):
    for k, g in _sf(cell).items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _box(cell, margin=1.5):
    b = D.cells[cell]["bounds"]
    return b[0] + margin, b[1] + margin, b[2] - margin, b[3] - margin


def ok_spot(cell, x, y, kinds=("grass", "yard", "wood"), w=0.0, margin=1.5):
    b = D.cells[cell]["bounds"]
    x0, y0, x1, y1 = b[0] + margin, b[1] + margin, b[2] - margin, b[3] - margin
    return (x0 <= x <= x1 and y0 <= y <= y1 and _cls(cell, x, y) in kinds
            and not R.in_lane(x, y, w / 2 + .3))


def clip(cell, pts, kinds, w=0.0):
    out, run = [], []
    for i in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        n = max(2, int(math.dist((ax, ay), (bx, by)) / .4))
        for k in range(n + 1):
            t = k / n
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            if ok_spot(cell, x, y, kinds, w):
                run.append((x, y))
            elif len(run) >= 2:
                out.append(run); run = []
    if len(run) >= 2:
        out.append(run)
    return out


def worn_path(m, cell, pts, w):
    """Worn earth on whatever it crosses: 15 cm over the paved paths (so it is
    visible on them), 8 cm over grass and yard."""
    def z(xs, ys):
        return ground(xs, ys) + [.15 if _cls(cell, x, y) in ("path_paved", "pavement", "cycleway") else .08
                                 for x, y in zip(xs, ys)]
    for seg in clip(cell, pts, ("grass", "yard", "wood", "path_paved", "pavement"), w):
        m.ribbon("gravel", seg, w, z, color="#c6bba8")


def clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump (as in areas.py)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        A = (x - dx, y - dy, z); B = (x + dx, y + dy, z)
        C = (x + dx, y + dy, z + h); D = (x - dx, y - dy, z + h)
        m.tri("plastic", [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


def build(cell, m, lod):
    r = rng(cell, "detail")
    # ---- entry plaza of the BAS centre: outside edge 0, on the grass side
    # poi (9806.9,-1499.95) on edge 0 (9783.94,-1491.28)->(9829.3,-1508.38),
    # outward normal (-0.353,-0.936)
    px, py = 9806.9, -1499.95
    ux, uy = .936, -.353          # along the edge
    nx, ny = -.353, -.936         # outward from the building
    def P(s, t):
        return px + s * ux + t * nx, py + s * uy + t * ny
    ring = [P(-4, .8), P(8, .8), P(8, 6.8), P(-4, 6.8)]
    if all(ok_spot(cell, x, y, ("grass", "yard"), margin=.5) for x, y in ring):
        m.drape("paving_slab", Polygon(ring), .14, 2)
        if lod == 0:
            # flower beds at both ends of the plaza
            for s in (10.5, -6.0):
                fx, fy = P(s, 3.8)
                if not ok_spot(cell, fx, fy, ("grass", "yard"), margin=.5):
                    continue
                bed = [(fx + 1.8 * math.cos(a) * ux - 1.2 * math.sin(a) * nx,
                        fy + 1.8 * math.cos(a) * uy - 1.2 * math.sin(a) * ny)
                       for a in [i * math.pi / 5 for i in range(10)]]
                m.drape("soil", Polygon(bed), .10, 2)
                for k in range(16):
                    a = r.uniform(0, 2 * math.pi); rad = r.uniform(0, 1.4)
                    x = fx + rad * math.cos(a); y = fy + rad * math.sin(a) * .8
                    clump(m, x, y, ground(x, y) + .10, r.uniform(.35, .6), r.uniform(.22, .35),
                          r.choice(FLOWERS))
        # worn path from the plaza round the shed to the paved footway
        worn_path(m, cell, [P(6, 6.0), P(12, 7.5), P(17, 8.5), (9826.5, -1512.5),
                            (9828.5, -1519.0), (9830.7, -1523.9)], 1.6)
    # ---- old worn traces along the paved path through the trees
    worn_path(m, cell, [(9830.7, -1523.9), (9836.0, -1530.6), (9839.1, -1539.1),
                        (9842.6, -1559.8)], 1.2)


def place(cell):
    # benches behind the lamp posts, facing the boulevard
    for p in D.points["light_pole"]:
        if p.get("cell") != "c58_00":
            continue
        ad = p.get("arm_dir", -110)
        x = p["x"] - math.cos(math.radians(ad)) * 4.0
        y = p["y"] - math.sin(math.radians(ad)) * 4.0
        if not ok_spot(cell, x, y, ("grass", "yard", "wood"), .5):
            continue
        yield "furniture/bench_iron", x, y, ground(x, y) + .06, ad, 1.0
    for (x, y, rot) in [(9836, -1531, 120), (9842, -1559, 200), (9820, -1566, 90)]:
        if ok_spot(cell, x, y, ("grass", "yard", "wood", "path_paved"), .5):
            c = _cls(cell, x, y)
            yield "furniture/bench_iron", x, y, ground(x, y) + (.15 if c == "path_paved" else .06), rot, 1.0