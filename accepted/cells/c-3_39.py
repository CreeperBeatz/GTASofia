"""c-3_39: the great production hall of the former Nestle Bulgaria plant - one 39000 m2 shed with almost
nothing around it in the map data. What the modules leave empty here: the industrial yard on the north-east
side has no worn footpaths, no transformer hut, no container row, no parked work vans and no lamps along the
two service roads; the hall wall facing the yard has no bollard row to keep trucks off the plaster. All added."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# the hall's north-east wall: from corner A towards B, with the outward (yard-side) normal
WALL_A = (-2233.09, 6298.29)
WALL_D = (-0.8, 0.6)          # along the wall, towards B (-2436, 6451)
WALL_N = (0.6, 0.8)           # outward normal into the yard
WALL_ANG = 143.1              # degrees of the wall direction
VAN_ANG = 53.1                # perpendicular to the wall: vans nose-in towards the hall


# ---------------------------------------------------------------- helpers (copied, files stand alone)
def _open(S):
    gs = [S[c] for c in ("grass", "yard", "bare", "industrial", "wood") if c in S and not S[c].is_empty]
    return shapely.union_all(gs) if gs else None


def _blocked(x, y, near):
    """True where a person or a van must not stand: traffic lane or inside a building."""
    if R.in_lane(x, y): return True
    for b in near:
        if b.poly().buffer(-.3).contains(Point(x, y)): return True
    return False


def worn_path(m, S, near, pts, width=1.7, mat="gravel", dz=.09, color=None):
    """A worn path people actually take: soft strip of gravel/soil on the open ground, clipped off roads and buildings."""
    g = LineString(pts).buffer(width / 2, cap_style=1).intersection(_open(S))
    for b in near:
        if g.is_empty: break
        if b.poly().buffer(.4).intersects(g): g = g.difference(b.poly().buffer(.4))
    if not g.is_empty: m.drape(mat, g, dz, step=4, color=color)


def hut(m, x, y, rot=0.0, color="#b0aca0"):
    """Transformer hut: small concrete box with louvre slots and a flat slab roof."""
    zg = ground(x, y); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("concrete", (x, y, zg + 1.05), (2.3, 1.7, 2.1), rot=rot, color=color)
    m.box("concrete", (x, y, zg + 2.16), (2.5, 1.9, .12), rot=rot, color="#9d9a92")
    for k in range(3):
        m.box("metal_dark", (x - s * .88, y + c * .88, zg + .7 + k * .35), (1.5, .06, .14), rot=rot, color="#4a4d4f")


def wall_pt(s, u):
    """A point s metres along the hall's NE wall, u metres out into the yard."""
    return WALL_A[0] + WALL_D[0] * s + WALL_N[0] * u, WALL_A[1] + WALL_D[1] * s + WALL_N[1] * u


# ---------------------------------------------------------------- the yard
def build(cell, m, lod):
    S = surfaces(cell)
    r = rng(cell, "detail")
    near = [b for b in D.buildings if b.poly().intersects(shapely.box(-2405, 6195, -2195, 6405))]
    if lod > 1: return

    # worn paths: footpath along the SE service road (open side) and along the NE road towards the hall corner
    worn_path(m, S, near, [(-2293.4, 6204.3), (-2275.3, 6228.3), (-2257.2, 6252.2), (-2239.1, 6276.1)], 1.6, "gravel")
    worn_path(m, S, near, [(-2320.0, 6392.3), (-2296.2, 6374.0), (-2272.4, 6355.8), (-2252.5, 6340.6)], 1.6, "soil", color="#8f8776")

    # concrete bollard row along the yard-side wall, keeping delivery trucks off the plaster
    for s in range(8, 69, 12):
        x, y = wall_pt(s, 1.3)
        zg = ground(x, y)
        m.box("concrete", (x, y, zg + .48), (.26, .26, .96), color="#b3aea2")
        m.box("concrete", (x, y, zg + .99), (.3, .3, .06), color="#8f8c84")

    # transformer hut by the hall corner where the two service roads meet
    hut(m, -2236.2, 6307.5, rot=WALL_ANG)


def place(cell):
    S = surfaces(cell)
    r = rng(cell, "props")
    near = [b for b in D.buildings if b.poly().intersects(shapely.box(-2405, 6195, -2195, 6405))]
    z = lambda x, y: ground(x, y) + (.13 if any(S.get(c) and not S[c].is_empty and shapely.contains(S[c], Point(x, y)) for c in ("pavement", "path_paved")) else .02)

    def ok(x, y): return not _blocked(x, y, near)

    # work vans nose-in along the hall wall, between the bollards and the service road
    for nm, x, y in [("vehicles/ducato", -2240.3, 6313.7), ("vehicles/wagon", -2248.3, 6319.7),
                     ("vehicles/minivan", -2256.3, 6325.7), ("vehicles/ducato", -2264.3, 6331.7),
                     ("vehicles/compact", -2268.3, 6334.7)]:
        if ok(x, y): yield nm, x, y, z(x, y), VAN_ANG, 1.0
    # lamps: the NE road (arm over the road, south-east side) and the SE service road (arm over it, north-west)
    for x, y in [(-2325.1, 6394.1), (-2301.2, 6375.8), (-2277.3, 6357.6), (-2253.5, 6339.4)]:
        if ok(x, y): yield "lights/lamp_steel", x, y, z(x, y), 233, 1.0
    for x, y in [(-2294.3, 6207.5), (-2276.2, 6231.4), (-2258.1, 6255.4), (-2240.0, 6279.3)]:
        if ok(x, y): yield "lights/lamp_steel", x, y, z(x, y), 218, 1.0
    # container row by the NE corner road, bins and a bike rack at the hall corner
    for nm, x, y, rot in [("furniture/container", -2212, 6388, 142), ("furniture/container_green", -2216, 6392, 142),
                          ("furniture/bin_steel", -2248.3, 6311.3, 0), ("furniture/bin_steel", -2277.1, 6332.9, 0),
                          ("furniture/bike_rack", -2237, 6303, WALL_ANG)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0