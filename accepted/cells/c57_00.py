"""c57_00: the service yard west of bl.199 - warehouses, workshops, offices on
small plots. Worn gravel pads and paths from each door to the service road,
a bench by the bus stop, a transformer hut by the big hall. Pads are clipped
at the asphalt, at other buildings and at the cell border."""
import math
from shapely.geometry import Point
from ks import D, ground, surfaces, rng
from ks import roads as R

SF = {}
PAD_W = 2.2
PAD_DZ = .08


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


def ok_spot(cell, x, y, kinds=("grass", "yard", "wood", "industrial", "parking"), w=0.0):
    x0, y0, x1, y1 = _box(cell)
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


def gravel_path(m, cell, pts, w=PAD_W):
    for seg in clip(cell, pts, ("grass", "yard", "wood", "industrial", "parking"), w):
        m.ribbon("gravel", seg, w, lambda xs, ys: ground(xs, ys) + PAD_DZ)


def door_pad(m, b, cell, reach=8.0):
    """A gravel path from the wall towards the open yard, stopped at the lane,
    at another building or at the cell border. Doors that face the service road
    across less than 2 m get no pad (it would land on the asphalt)."""
    E = [e for e in b["edges"] if e.get("party", 0) < .5] or b["edges"]
    def open_run(e):
        i = e["i"]; ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
        nx, ny = dy / L, -dx / L
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        return sum(ok_spot(cell, mid[0] + nx * t, mid[1] + ny * t) for t in range(2, 9))
    e = max(E, key=open_run)
    if open_run(e) < 3:
        return
    i = e["i"]; ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    nx, ny = dy / L, -dx / L                      # ring is ccw -> outward
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    gravel_path(m, cell, [(mid[0] + nx * .9, mid[1] + ny * .9),
                          (mid[0] + nx * reach, mid[1] + ny * reach)])


def substation(m, x, y, rot=0.0):
    z = ground(x, y)
    r = math.radians(rot)
    m.box("concrete", (x, y, z + 1.1), (2.4, 1.5, 2.2), rot=rot, color="#a8a49a")
    m.box("metal_dark", (x, y, z + 2.28), (2.6, 1.7, .12), rot=rot, color="#5c5f63")
    dx, dy = -math.sin(r) * .78, math.cos(r) * .78
    m.box("metal", (x + dx, y + dy, z + .95), (1.0, .06, 1.7), rot=rot, color="#8a8f8c")


def build(cell, m, lod):
    for b in D.buildings:
        if b["cell"] == cell:
            door_pad(m, b, cell)
    if lod == 0 and ok_spot(cell, 9628, -1468, ("grass", "yard", "industrial")):
        substation(m, 9628, -1468, 115)


def place(cell):
    for (nm, x, y, rot) in [("furniture/bench_iron", 9637, -1407, 150),
                            ("furniture/bench_iron", 9621, -1465, 120)]:
        if ok_spot(cell, x, y, ("grass", "yard", "pavement", "path_paved"), .5):
            c = _cls(cell, x, y)
            yield nm, x, y, ground(x, y) + (.13 if c in ("pavement", "path_paved") else .06), rot, 1.0