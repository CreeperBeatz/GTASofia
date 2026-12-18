"""c-3_38: the plant entrance off Toncho Zhechev - service roads loop between the old food-factory halls,
a wood survives on the north side and the big Multiteh shed sits back from the street. What the modules leave
empty: no guard hut or barrier at the gated entrance, no worn footpaths from the street to the sheds, no work
vans, containers or lamps anywhere in the yards. All added here, nothing moves."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

STREET_ANG = 143.1            # Toncho Zhechev runs SE-NW at this angle
DRV_ANG = 53.8                # the service road w1000363077 from the south gate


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


def guard(m, x, y, rot=0.0):
    """Guard house at the plant gate plus a barrier pedestal with its arm raised (daytime position)."""
    zg = ground(x, y); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("plaster", (x, y, zg + 1.3), (2.7, 2.3, 2.6), rot=rot, color="#c9c2b2")
    m.box("concrete", (x, y, zg + 2.68), (3.1, 2.7, .16), rot=rot, color="#a8a49a")
    m.box("glass", (x + c * 1.16, y + s * 1.16, zg + 1.7), (1.6, .06, 1.0), rot=rot, color="#59646a")   # window to the drive
    m.box("door", (x - c * 1.36, y - s * 1.36, zg + 1.05), (.9, .06, 2.1), rot=rot, color="#7c8286")
    m.box("metal_dark", (x + 1.0, y + 2.0, zg + .5), (.3, .3, 1.0))                                     # barrier pedestal by the drive
    m.box("marking", (x + 1.0, y + 2.0, zg + 2.7), (.1, .1, 3.4), color="#c9c2b2")                      # arm raised, clear of the lane


# ---------------------------------------------------------------- the entrance
def build(cell, m, lod):
    S = surfaces(cell)
    r = rng(cell, "detail")
    near = [b for b in D.buildings if b.poly().intersects(shapely.box(-2405, 5995, -2195, 6205))]
    if lod > 1: return

    # guard house with raised barrier where the plant drive leaves Toncho Zhechev (the lift_gate point)
    guard(m, -2250.0, 6092.0, rot=50)

    # worn paths: pavement -> Multiteh corner, a footpath through the wood towards the big hall,
    # and one along the south service road between the two brick sheds
    worn_path(m, S, near, [(-2272, 6086), (-2290, 6078), (-2306, 6072)], 1.8, "gravel")
    worn_path(m, S, near, [(-2280, 6130), (-2305, 6150), (-2325, 6166)], 1.4, "soil", color="#93897a")
    worn_path(m, S, near, [(-2362.3, 6014.1), (-2344.6, 6038.4), (-2329.8, 6058.3)], 1.5, "soil", color="#8f8776")

    if lod == 0:
        # a couple of soil beds and shrubs softening the guard house corner
        for k, (fx, fy) in enumerate([(-2253.5, 6089.5), (-2255.5, 6087.5)]):
            m.box("soil", (fx, fy, ground(fx, fy) + .12), (1.8, 1.1, .24), color="#6b5a44")
            for j in range(4):
                rr = rng(cell, "bed", k, j)
                m.box("leaf", (fx + rr.uniform(-.7, .7), fy + rr.uniform(-.35, .35), ground(fx, fy) + .34), (.4, .4, .42),
                      color=["#4a5d3a", "#55663f", "#4f6242"][j % 3])


def place(cell):
    S = surfaces(cell)
    r = rng(cell, "props")
    near = [b for b in D.buildings if b.poly().intersects(shapely.box(-2405, 5995, -2195, 6205))]
    z = lambda x, y: ground(x, y) + (.13 if any(S.get(c) and not S[c].is_empty and shapely.contains(S[c], Point(x, y)) for c in ("pavement", "path_paved")) else .02)

    def ok(x, y): return not _blocked(x, y, near)

    # work vans: along the south service road, in the Multiteh yard, by the street frontage
    for nm, x, y, rot in [("vehicles/ducato", -2368.8, 6018.8, DRV_ANG), ("vehicles/wagon", -2357.0, 6034.9, DRV_ANG),
                          ("vehicles/minivan", -2345.2, 6051.1, DRV_ANG), ("vehicles/ducato", -2316, 6075, STREET_ANG),
                          ("vehicles/compact", -2320, 6068, STREET_ANG), ("vehicles/hatch", -2260, 6035, STREET_ANG),
                          ("vehicles/saloon", -2252, 6046, STREET_ANG)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # containers and bins at the shed corners
    for nm, x, y, rot in [("furniture/container", -2312, 6074, STREET_ANG), ("furniture/container_green", -2344, 6056, DRV_ANG),
                          ("furniture/bin_steel", -2286, 6070, 0), ("furniture/bin_steel", -2284, 6068, 0)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # street lamps along Toncho Zhechev (arms over the road) and one at the gate junction
    for x, y in [(-2221.1, 6030.7), (-2236.2, 6054.5), (-2256.9, 6074.4)]:
        if ok(x, y): yield "lights/lamp_conc", x, y, z(x, y), 53, 1.0
    if ok(-2256, 6110): yield "lights/lamp_conc", -2256, 6110, z(-2256, 6110), 0, 1.0
    # bench at the Multiteh corner, bike rack by the guard house
    if ok(-2306, 6068): yield "furniture/bench", -2306, 6068, z(-2306, 6068), STREET_ANG, 1.0
    if ok(-2245, 6088): yield "furniture/bike_rack", -2245, 6088, z(-2245, 6088), 0, 1.0