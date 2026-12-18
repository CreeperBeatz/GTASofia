"""c59_13: cargo-yard edge of Sofia airport. West: paved service yard + warehouse;
middle: a broad of trees with winding paths; east: open grass with a paved path that
breaks off between y=1027 and y=1134 (people cut across), house with gated yard to the
NE, guardhouse + parking-ticket machines + car parks to the SE.
Details: worn desire lines, ticket machines, benches under the big trees, a bin."""
from shapely.geometry import LineString
from ks import ground


# ---- named sizes
WISH_W = 1.4          # width of a worn desire line
WISH_DZ = 0.02        # a worn path sits below the grass drape (0.06)
MACHINES = [(10170.4, 1011.7), (10169.4, 1008.1)]     # vending=parking_tickets, mapped


def _wish(m, pts, w=WISH_W):
    m.drape("soil", LineString(pts).buffer(w / 2.0, cap_style=1), WISH_DZ, 2.0)


def _quad_x(m, x, y, u0, u1, z0, z1, color):
    """quad on a vertical plane x=const facing +x (east)."""
    m.quad("flat", (x, y + u0, z0), (x, y + u1, z0), (x, y + u1, z1), (x, y + u0, z1), color)


def build(cell, m, lod):
    if lod >= 1:
        return
    # --- worn desire lines across the east grass (the mapped path stops at 1027 and restarts at 1134)
    _wish(m, [(10172.0, 1024.0), (10170.0, 1060.0), (10168.5, 1100.0), (10170.0, 1136.0)])
    # --- house gate to the path end
    _wish(m, [(10159.0, 1170.0), (10164.0, 1163.0), (10169.0, 1158.0)], w=1.1)
    # --- parking-ticket machines by the guardhouse, on a small pad, facing the car park (east)
    for x, y in MACHINES:
        z = ground(x, y)
        m.drape("concrete", LineString([(x - .4, y), (x + .4, y)]).buffer(.8), .1, 1.5)
        m.box("metal", (x, y, z + .1 + .85), (.6, .75, 1.7), 0, "#8b929a")          # body
        _quad_x(m, x + .31, y, -.26, .26, z + .95, z + 1.40, "#20262b")             # screen
        _quad_x(m, x + .31, y, -.20, .20, z + .78, z + .84, "#33383a")              # coin slot
        _quad_x(m, x + .31, y, -.28, .28, z + 1.50, z + 1.66, "#41729f")            # blue ticket band


def place(cell):
    # benches under the two biggest trees of the broad
    for x, y, rot in [(10108.0, 1149.0, 20.0), (10066.0, 1106.0, 285.0)]:
        yield "furniture/bench", x, y, ground(x, y), rot, 1.0
    # a bin by the machines and by the bench
    yield "furniture/bin_steel", 10168.6, 1008.6, ground(10168.6, 1008.6), 0, 1.0
    yield "furniture/bin_steel", 10109.5, 1150.5, ground(10109.5, 1150.5), 0, 1.0