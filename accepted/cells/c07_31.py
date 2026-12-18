"""c07_31 - the warehouse estate: gravel working strips along the tilted south
rows, bollards and bins separating the mapped car park from the nine-storey
block, a footway from the bus stop down to the car park."""
import math
from shapely.geometry import LineString, box as SBox
from ks import D, Mesh, ground, rng
from ks import roads as RO

BOX = D.cells["c07_31"]["bounds"]


def _strip(m, pts, w, mat, dz, color=None, step=4.0):
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2, join_style=2), dz, step, color=color)


def _pad(m, x0, y0, x1, y1, dz, mat, color=None, step=4.0):
    m.drape(mat, SBox(x0, y0, x1, y1), dz, step, color=color)


def build(cell, m, lod):
    r = rng(cell, "c07_31")
    step = 4.0 if lod == 0 else 8.0

    # -- gravel along the west face of the big diagonal slab w166925413
    _strip(m, [(-357.5, 4639.0), (-348.5, 4694.0)], 4.0, "gravel", 0.03, step=step)
    # -- gravel between the two middle rows (w363234026 / w363233674)
    _strip(m, [(-390.0, 4718.6), (-348.0, 4707.6)], 3.5, "gravel", 0.03, step=step)
    # -- working pad north of w363233666
    _strip(m, [(-318.0, 4696.0), (-302.0, 4693.0)], 3.0, "gravel", 0.03, step=step)
    # -- footway from the bus stop down to the car park edge
    _strip(m, [(-264.0, 4777.5), (-266.5, 4770.0), (-270.0, 4764.5)], 1.6, "gravel", 0.02, step=step)

    if lod == 0:
        # kerb stones edging the footway
        for t in (0.2, 0.5, 0.8):
            x = -264.0 + t * -6.0 + 1.1; y = 4777.5 - t * 13.0
            m.box("stone", (x, y, ground(x, y) + 0.06), (0.3, 0.8, 0.12), rot=-55,
                  color=r.choice(["#9a958a", "#8d887d"]))


def place(cell):
    r = rng(cell, "c07_31p")
    z = lambda x, y: ground(x, y) + 0.02
    # bollard line between the car park and the nine-storey block (its east end face)
    for i in range(4):
        y = 4758.0 + i * 3.0
        x = -283.1 + (y - 4757.5) * 0.2426 + 1.3
        yield "furniture/bollard", x, y, z(x, y), 0, 1.0
    yield "furniture/bin_steel", -284.5, 4791.0, z(-284.5, 4791.0), 0, 1.0
    yield "furniture/bike_rack", -268.0, 4781.5, z(-268.0, 4781.5), 0, 1.0
    yield "furniture/bin_steel", -266.0, 4775.5, z(-266.0, 4775.5), 0, 1.0
    # working clutter along the south rows
    yield "furniture/container", -372.0, 4632.5, z(-372.0, 4632.5), 0, 1.0
    yield "furniture/container_green", -366.5, 4633.0, z(-366.5, 4633.0), 2, 1.0
    yield "furniture/bin_steel", -354.5, 4634.0, z(-354.5, 4634.0), 0, 1.0
    yield "furniture/trashbag", -352.0, 4633.6, z(-352.0, 4633.6), 0, 1.0
    yield "vehicles/ducato", -321.0, 4620.0, ground(-321.0, 4620.0), 100, 1.0
    yield "vehicles/minivan", -315.0, 4622.5, ground(-315.0, 4622.5), 95, 1.0
    yield "vehicles/hatch", -315.0, 4724.5, ground(-315.0, 4724.5), 0, 1.0
    yield "vehicles/compact", -316.5, 4723.0, ground(-316.5, 4723.0), 4, 1.0