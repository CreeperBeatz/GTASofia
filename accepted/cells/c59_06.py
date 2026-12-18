"""c59_06 - workshop row and warehouses on the old refinery grid, NPZ Iskar north.
Drums and pallets along the workshop fronts, a transformer kiosk, worn gravel paths
between the sheds, cars and a van parked by the service road."""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PX, PY = math.cos(math.radians(48)), math.sin(math.radians(48))
QX, QY = math.cos(math.radians(136)), math.sin(math.radians(136))

DRUMC = ["#7d5a40", "#6e7a72", "#8a8f8c", "#96897a", "#5f6d74", "#84705a"]
BALEC = ["#6e6a66", "#7c6a54", "#5f6d74", "#84705a"]


def _g(x, y):
    return float(ground(x, y))


def _trees(cell):
    return [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]


def _ok(cell, x, y, bpolys, trees, lane=True, tree_gap=2.0):
    b = cell_box(cell).bounds
    if not (b[0] + .6 <= x <= b[2] - .6 and b[1] + .6 <= y <= b[3] - .6):
        return False
    p = Point(x, y)
    if any(g.distance(p) < .4 for g in bpolys):
        return False
    if lane and R.in_lane(x, y):
        return False
    return all((x - tx) ** 2 + (y - ty) ** 2 > tree_gap ** 2 for tx, ty in trees)


def _zsurf(x, y, sf):
    z = _g(x, y)
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        if k in sf and sf[k].contains(Point(x, y)):
            return z + .13
    return z


def face_quad(m, mat, cx, cy, z0, z1, f, w, h, color=None, uv=None):
    """Vertical quad centred on (cx, cy) between z0..z1, facing the horizontal direction f=(fx, fy)."""
    fx, fy = f
    wx, wy = -fy, fx
    a = (cx - wx * w / 2, cy - wy * w / 2, z0)
    b = (cx + wx * w / 2, cy + wy * w / 2, z0)
    c = (cx + wx * w / 2, cy + wy * w / 2, z0 + h)
    d = (cx - wx * w / 2, cy - wy * w / 2, z0 + h)
    m.quad(mat, a, b, c, d, color=color, uv=uv)


def drum(m, x, y, r, z=None):
    m.revolve("metal", [(0, 0), (.285, 0), (.285, .86), (0, .86)], (x, y, _g(x, y) if z is None else z),
              8, r.choice(DRUMC))


def drum_stack(m, x, y, r, n=3):
    for i in range(n):
        drum(m, x + r.uniform(-.1, .1) * i, y + r.uniform(-.1, .1) * i, r, _g(x, y) + i * .86)


def tyre_stack(m, x, y, r, n=4):
    z = _g(x, y)
    for i in range(n):
        m.revolve("rubber", [(0, z + i * .23), (.44, z + i * .23), (.44, z + i * .23 + .23), (0, z + i * .23 + .23)],
                  (x + r.uniform(-.06, .06), y + r.uniform(-.06, .06), 0), 8, "#232527")


def pallet(m, x, y, rot, r):
    z = _g(x, y)
    m.box("wood", (x, y, z + .07), (1.2, .8, .14), rot=rot, color="#8a7452")
    if r.random() < .55:
        m.box("wood", (x, y, z + .28), (1.1, .75, .28), rot=rot + r.uniform(-8, 8), color=r.choice(["#9a8462", "#7c6a4e"]))


def bale(m, x, y, rot, r):
    m.box("metal_dark", (x, y, _g(x, y) + .45), (1.15, .9, .9), rot=rot, color=r.choice(BALEC))


def wall_row(m, b, r, cell, bpolys, trees, kinds, target, off=3.2, step=4.5):
    """Junk along the outer wall of a building that faces `target` (an open point):
    drums, tyres, pallets, bales."""
    Rg = np.array(b.ring)
    mid = (Rg + np.roll(Rg, -1, 0)) / 2
    t = np.asarray(target, float)
    i = int(np.argmin(np.hypot(mid[:, 0] - t[0], mid[:, 1] - t[1])))
    p, q = Rg[i], Rg[(i + 1) % len(Rg)]
    e = q - p; Ln = float(np.hypot(*e)); e /= Ln
    nrm = np.array([e[1], -e[0]])                       # ring is ccw: this points outwards
    if float(np.dot(nrm, t - mid[i])) < 0:
        nrm = -nrm
    rot = math.degrees(math.atan2(e[1], e[0]))
    n = max(2, int(Ln / step))
    for k in range(n):
        u = Ln * (k + .5) / n + r.uniform(-.8, .8)
        x, y = p + e * u + nrm * (off + r.uniform(-.5, .5))
        if not _ok(cell, x, y, bpolys, trees, lane=False):
            continue
        kind = kinds[k % len(kinds)]
        if kind == "drum":
            drum_stack(m, x, y, r, r.randint(1, 3))
        elif kind == "tyre":
            tyre_stack(m, x, y, r, r.randint(3, 6))
        elif kind == "pallet":
            pallet(m, x, y, rot + r.uniform(-10, 10), r)
            if r.random() < .4:
                pallet(m, x + 1.4, y + .3, rot, r)
        elif kind == "bale":
            bale(m, x, y, rot, r)


def worn_path(m, pts, w=1.5):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape("gravel", g, dz=.09, step=3, color="#b5aea1")


def build(cell, m, lod):
    r = rng(cell, "yard")
    bpolys = [b.poly() for b in D.buildings if b.cell == cell]
    trees = _trees(cell)
    by = {b.id: b for b in D.buildings if b.cell == cell}

    paths = [[(10016, -230), (10032, -242), (10046, -250)],
             [(10062, -262), (10085, -283), (10102, -297)],
             [(10176, -291), (10166, -297), (10156, -303)]]
    if lod > 0:
        for pth in paths:
            worn_path(m, pth, 1.4)
        return

    # junk on the open (plaza) faces of the workshops and warehouses
    for bid, kinds, tgt in (("w167326704", ["drum", "pallet", "tyre", "drum", "bale", "pallet"], (10062, -263)),
                            ("w167326667", ["pallet", "drum", "pallet", "tyre"], (10183, -216)),
                            ("w167326824", ["tyre", "drum", "pallet"], (10082, -355)),
                            ("m3004419765", ["drum", "pallet"], (10052, -244))):
        if bid in by:
            wall_row(m, by[bid], r, cell, bpolys, trees, kinds, tgt)

    # transformer kiosk in the open yard between the row and the houses
    zt = _g(10105, -300)
    m.drape("gravel", Polygon([(10103, -301.6), (10107, -301.6), (10107, -298.4), (10103, -298.4)]), dz=.09, step=2)
    c, s = PX, PY
    m.box("concrete", (10105, -300, zt + 1.15), (2.2, 1.5, 2.3), rot=48, color="#a8a49a")
    m.box("roof_bitumen", (10105, -300, zt + 2.36), (2.4, 1.7, .12), rot=48, color="#878c8d")
    face_quad(m, "metal", 10105 + c * 1.12, -300 + s * 1.12, zt + .2, zt + 1.9, (c, s), 1.0, 1.7, "#6e7a72")

    for pth in paths:
        worn_path(m, pth, 1.4)

    # a few drums and a tyre heap in the open ground by the house pair
    for (x, y) in ((10172, -297), (10176, -299), (10169, -300)):
        if _ok(cell, x, y, bpolys, trees, lane=False):
            drum_stack(m, x, y, r, r.randint(1, 2))
    if _ok(cell, 10174, -302, bpolys, trees, lane=False):
        tyre_stack(m, 10174, -302, r, 4)


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    bpolys = [b.poly() for b in D.buildings if b.cell == cell]
    trees = _trees(cell)

    def ok(x, y, gap=2.2):
        return _ok(cell, x, y, bpolys, trees, tree_gap=gap)

    # cars and a van along the service road at the NW corner of the cell
    road = LineString([(10008, -222), (10026, -236)])
    d = np.array([18, -14], float); d /= np.hypot(*d)
    nrm = np.array([d[1], -d[0]]) * -1                      # SW side, toward the yard
    for k, model in enumerate(["vehicles/hatch5", "vehicles/wagon", "vehicles/ducato", "vehicles/punto"]):
        q0 = road.interpolate(4 + k * 6)
        q = np.array([q0.x, q0.y]) + nrm * 3.9
        p = R.push_out(q[0], q[1]) or (q[0], q[1])
        if ok(*p):
            yield model, p[0], p[1], _zsurf(*p, sf), math.degrees(math.atan2(d[1], d[0])), 1.0
    # containers by the workshop row
    for (x, y, a) in ((10044, -262, 48), (10048, -265, 48), (10186, -216, 136)):
        if ok(x, y, 2.5):
            yield "furniture/container", x, y, _zsurf(x, y, sf), a, 1.0

    # one street lamp by the service road
    q0 = road.interpolate(10)
    q = np.array([q0.x, q0.y]) + nrm * 5.2
    if ok(q[0], q[1], 1.5):
        yield "lights/lamp_conc", q[0], q[1], _g(q[0], q[1]), math.degrees(math.atan2(-nrm[1], -nrm[0])), 1.0