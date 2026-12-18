"""c55_05: the south end of the big Iskar refinery warehouse and a small warehouse alone
in the scrub. The generic modules leave bare pads; here: gravel loading aprons along the
walls that face the service road, worn earth paths to it, parked vans and car, waste
containers. The rest of the cell is scrub and trees, left as it is."""
import math
from ks import D, ground, surfaces
from ks import roads as R

PATH_DZ = 0.10                      # worn paths sit above every ground sheet (grass .06, apron .08)
SOIL_COL = "#b3aca0"
GRAVEL_COL = "#d9d5cd"

BIG = "w1038078004"                 # the big warehouse whose south yard falls in this cell
WH = "m2933319576"                  # the little warehouse of this cell


def _ribbon(m, pts, w, mat, col):
    """Worn strip following the terrain."""
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, col)


def _wall_strip(m, bid, p_i, q_i, depth=1.3, width=3.0, west=False):
    """Gravel strip hugging one wall of a building, on its outer side (the side away
    from the building centre)."""
    ring = D.by_id[bid]["ring"]
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    p, q = ring[p_i], ring[q_i]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    nx, ny = dy / L, -dx / L                     # left normal of p->q
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    if (mid[0] + nx - cx) ** 2 + (mid[1] + ny - cy) ** 2 < (mid[0] - nx - cx) ** 2 + (mid[1] - ny - cy) ** 2:
        nx, ny = -nx, -ny                        # make sure it points away from the centre
    a = (p[0] + nx * depth, p[1] + ny * depth)
    b = (q[0] + nx * depth, q[1] + ny * depth)
    _ribbon(m, [a, b], width, "gravel", GRAVEL_COL)


def build(cell, m, lod):
    if lod != 0:
        return
    # big warehouse: apron along the south wall (the face the company door looks on),
    # kept to the part inside this cell box (x 9310..9340)
    ring = D.by_id[BIG]["ring"]
    p, q = ring[0], ring[1]
    t0 = max(0.0, (9310.0 - p[0]) / (q[0] - p[0]))
    t1 = min(1.0, (9340.0 - p[0]) / (q[0] - p[0]))
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    nx, ny = dy / L, -dx / L                     # south wall: left normal points south
    a = (p[0] + t0 * dx + nx * 1.3, p[1] + t0 * dy + ny * 1.3)
    b = (p[0] + t1 * dx + nx * 1.3, p[1] + t1 * dy + ny * 1.3)
    _ribbon(m, [a, b], 3.6, "gravel", GRAVEL_COL)
    # worn path from the apron to the head of the service road
    e = R.push_out(9323.8, -424.0, gap=0.7) or (9323.8, -424.0)
    _ribbon(m, [(9331.0, -417.0), (9327.0, -421.0), e], 1.3, "soil", SOIL_COL)

    # little warehouse: apron on the west wall (the side facing the road), path to it
    _wall_strip(m, WH, 1, 0)
    e = R.push_out(9324.2, -424.2, gap=0.7) or (9324.2, -424.2)
    _ribbon(m, [(9326.6, -423.0), e], 1.3, "soil", SOIL_COL)
    # an older track along the south wall, ending at the containers
    _ribbon(m, [(9329.0, -431.5), (9327.6, -433.2)], 1.1, "soil", "#a89e90")


def place(cell):
    # big warehouse yard (south side, inside this cell)
    yield "vehicles/ducato", 9317.0, -419.0, ground(9317.0, -419.0), -15, 1.0
    yield "vehicles/wagon", 9322.5, -417.0, ground(9322.5, -417.0), -15, 1.0
    yield "furniture/container", 9325.5, -421.5, ground(9325.5, -421.5), -15, 1.0
    # little warehouse
    yield "vehicles/hatch", 9326.0, -427.0, ground(9326.0, -427.0), 87, 1.0
    yield "vehicles/ducato", 9326.5, -419.5, ground(9326.5, -419.5), 87, 1.0
    yield "furniture/container", 9327.0, -433.0, ground(9327.0, -433.0), 20, 1.0
    yield "furniture/container_green", 9329.5, -434.5, ground(9329.5, -434.5), 20, 1.0
    yield "furniture/bin_steel", 9327.8, -425.5, ground(9327.8, -425.5), 0, 1.0
    yield "furniture/trashbag", 9328.8, -432.0, ground(9328.8, -432.0), 40, 1.0
    yield "furniture/trashbag", 9327.4, -433.9, ground(9327.4, -433.9), 130, 1.0