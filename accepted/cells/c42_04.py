"""c42_04 — NW edge of Mladost 1: the Arena 8888 Sofia sports hall on
бул. Асен Йорданов, three village houses and a shed by the service lane.

What this file adds on top of the generic modules (all lods):
  * a paved forecourt in front of the arena's entrance (edge 17, the long SE
    face towards the boulevard) with a name sign band above the canopy,
  * two stone planters with shrubs at the forecourt ends,
  * a gravel cover over the bare-dirt patch so the arena side does not read
    as an unfinished construction site,
  * props: street limes along the frontage, a bollard row at the forecourt
    edge, benches, bins, a bike rack and four cars in the small parking bay.

Nothing stands in a traffic lane (forecourt stays 5 m inside the boulevard
lane buffer); heights from ground(); every shape clipped to the cell box.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, Wall
from ks import roads as R

CELL = "c42_04"
BOX = cell_box(CELL)
ARENA = "w225073102"

PAV_DZ = 0.16        # forecourt paving (pavement 0.13, yard 0.06 -> stay under 0.2 lane-check)
GRAV_DZ = 0.10
PLAZA_N0, PLAZA_N1 = 0.35, 6.4     # forecourt depth from the wall (m)
PLAZA_U0, PLAZA_U1 = 6.0, 60.0     # along the 65.7 m entrance edge
BOLLARD_N = 6.0
TREE_N = 5.7
SIGN_V0 = 3.62       # above the entrance canopy (canopy top gw + 3.37)
SIGN_W, SIGN_H = 8.0, 1.1
PLANTER = (2.2, 1.1, 0.5)
PARK_CARS = ((6720.5, -674.5, 45), (6727.0, -668.0, 45), (6738.0, -656.5, 45), (6744.5, -650.0, 45))


def _frame():
    """arena wall record + unit along / outward vectors of the entrance edge."""
    b = D.by_id[ARENA]
    e = next(e for e in b["edges"] if e["i"] == 17)
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    L = math.dist(p, q)
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return b, p, q, L, dx, dy, dy, -dx


def _guard(x, y, margin=0.3):
    if not BOX.buffer(-1.0).contains(Point(x, y)):
        return None
    if R.in_lane(x, y, margin):
        return None
    return x, y


def build(cell, m, lod):
    b, p, q, L, dx, dy, nx, ny = _frame()
    w = Wall(p, q, b.z0, b.z1)
    plaza = Polygon([
        (p[0] + PLAZA_U0 * dx + PLAZA_N0 * nx, p[1] + PLAZA_U0 * dy + PLAZA_N0 * ny),
        (p[0] + PLAZA_U1 * dx + PLAZA_N0 * nx, p[1] + PLAZA_U1 * dy + PLAZA_N0 * ny),
        (p[0] + PLAZA_U1 * dx + PLAZA_N1 * nx, p[1] + PLAZA_U1 * dy + PLAZA_N1 * ny),
        (p[0] + PLAZA_U0 * dx + PLAZA_N1 * nx, p[1] + PLAZA_U0 * dy + PLAZA_N1 * ny)])
    plaza = plaza.intersection(BOX)
    if lod >= 2:
        m.drape("flat", plaza, dz=PAV_DZ, step=6.0, color="#b6b0a5")
        return
    step = 4.0 if lod == 0 else 8.0
    m.drape("paving_slab", plaza, dz=PAV_DZ, step=step)
    bare = surfaces(cell).get("bare")
    if bare is not None:
        m.drape("gravel", bare, dz=GRAV_DZ, step=step)
    if lod == 1:
        return
    # name sign band above the entrance canopy, same bay the public module uses
    n_bay = max(1, round(L / 3.3))
    s = L / n_bay
    bay = min(n_bay - 1, max(0, int((L / 2) / s)))
    u = (bay + .5) * s
    gw = b.zg - b.z0
    v0 = gw + SIGN_V0
    # the sign atlas has no sports/public fascia (every non-shop key falls back
    # to the generic МАГАЗИН shop sign), so this stays a plain dark fascia band
    # with a light reveal; reported in review.json
    m.block("flat", w, u - SIGN_W / 2 - .08, v0 - .08, SIGN_W + .16, SIGN_H + .16, 0, .10, "#e6e3da")
    m.block("flat", w, u - SIGN_W / 2, v0, SIGN_W, SIGN_H, .11, .14, "#5a5e63")
    m.block("flat", w, u - SIGN_W / 2, v0 + SIGN_H - .18, SIGN_W, .10, .15, .17, "#b9b0a0")
    # planters at the forecourt ends, long axis along the wall
    rot_wall = math.degrees(math.atan2(dy, dx))
    for uu in (PLANTER[0] / 2 + PLAZA_U0 + 1.0, PLAZA_U1 - PLANTER[0] / 2 - 1.0):
        cx, cy = p[0] + uu * dx + 4.6 * nx, p[1] + uu * dy + 4.6 * ny
        zc = ground(cx, cy) + PAV_DZ + PLANTER[2] / 2
        m.box("stone", (cx, cy, zc), PLANTER, rot_wall)


def place(cell):
    b, p, q, L, dx, dy, nx, ny = _frame()
    rot_face = math.degrees(math.atan2(ny, nx))
    r = rng(CELL, "props")
    out = []

    def z_plaza(x, y):
        return round(ground(x, y) + PAV_DZ, 2)

    def emit(name, x, y, rot, sc=1.0, z=None):
        g = _guard(x, y)
        if g is None:
            return
        x, y = g
        out.append((name, round(x, 2), round(y, 2), z if z is not None else z_plaza(x, y),
                    round(rot, 1), round(sc, 3)))

    # street limes between forecourt and boulevard, leaving the entrance bay free
    for uu in (10, 18, 26, 42, 50, 58):
        emit("trees/lime", p[0] + uu * dx + TREE_N * nx, p[1] + uu * dy + TREE_N * ny,
             r.uniform(0, 360), r.uniform(.9, 1.15))
    # bollard row at the forecourt edge
    for i in range(9):
        uu = 8 + i * 6
        emit("furniture/bollard", p[0] + uu * dx + BOLLARD_N * nx, p[1] + uu * dy + BOLLARD_N * ny, 0)
    # benches facing the street, bin and bike rack near the entrance
    for uu in (26, 40):
        emit("furniture/bench", p[0] + uu * dx + 3.1 * nx, p[1] + uu * dy + 3.1 * ny, rot_face)
    emit("furniture/bin_steel", p[0] + 33 * dx + 5.8 * nx, p[1] + 33 * dy + 5.8 * ny, 0)
    emit("furniture/bike_rack", p[0] + 45 * dx + 5.8 * nx, p[1] + 45 * dy + 5.8 * ny, rot_face)
    # shrubs in the planters (on top of the planter boxes, not on the plaza)
    for uu in (PLANTER[0] / 2 + PLAZA_U0 + 1.0, PLAZA_U1 - PLANTER[0] / 2 - 1.0):
        x, y = p[0] + uu * dx + 4.6 * nx, p[1] + uu * dy + 4.6 * ny
        if _guard(x, y, 0.0) and not R.in_lane(x, y, 0.0):
            out.append(("trees/shrub", round(x, 2), round(y, 2),
                        round(ground(x, y) + PAV_DZ + PLANTER[2] - 0.05, 2),
                        round(r.uniform(0, 360), 1), round(r.uniform(.8, 1.0), 3)))
    # parked cars in the small lot NE of the arena
    for x, y, rot in PARK_CARS:
        g = _guard(x, y)
        if g:
            out.append((r.choice(["vehicles/punto", "vehicles/logan", "vehicles/hatch", "vehicles/compact"]),
                        round(g[0], 2), round(g[1], 2), round(ground(g[0], g[1]), 2),
                        round(rot + r.uniform(-4, 4), 1), 1.0))
    return out