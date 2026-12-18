"""c07_30 - the Suходол canal edge west of the bridge: church yard, village
gardens south of the water, industrial aprons and a small wooden jetty on the
south bank."""
import math
from shapely.geometry import LineString, box as SBox
from ks import D, Mesh, ground, rng
from ks import roads as RO

BOX = D.cells["c07_30"]["bounds"]


def _strip(m, pts, w, mat, dz, color=None, step=4.0):
    """A flat strip of given width along pts, laid dz above the terrain."""
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2, join_style=2), dz, step, color=color)


def _pad(m, x0, y0, x1, y1, dz, mat, color=None, step=4.0):
    m.drape(mat, SBox(x0, y0, x1, y1), dz, step, color=color)


def _jetty(m, r):
    """Small wooden jetty on the south bank at x -340, reaching into the water."""
    x = -340.0
    y0, y1 = 4471.4, 4477.6            # from the bank into the canal
    gz = ground(x, y0)
    deck = gz + 0.30
    n = 10
    plank_c = r.choice(["#8a7a66", "#7d7263", "#948a78"])
    for i in range(n):
        y = y0 - (i + 0.5) * (y0 - y1) / n
        m.box("wood", (x, y, deck - 0.035), (1.8, (y0 - y1) / n - 0.10, 0.07), color=plank_c)
    for sx in (-0.7, 0.7):
        for y in (y0 - 0.6, y1 + 0.9):
            m.tube("wood", [(x + sx, y, deck - 0.05), (x + sx, y, deck - 1.9)], 0.09, 6, color="#6d6152")
    # two mooring posts at the end
    for sx in (-0.6, 0.6):
        m.tube("wood", [(x + sx, y1 + 0.3, deck - 0.1), (x + sx, y1 + 0.3, deck + 0.45)], 0.08, 6, color="#5f5546")


def build(cell, m, lod):
    r = rng(cell, "c07_30")
    step = 4.0 if lod == 0 else 8.0

    # -- church yard: gravel walk from the road to the church's south end, a pad by the gate
    _strip(m, [(-373.6, 4484.4), (-373.6, 4486.9)], 2.0, "gravel", 0.02, step=step)
    _pad(m, -376.8, 4484.0, -370.2, 4486.9, 0.02, "gravel", step=step)

    # -- restaurant forecourt south of its wall (the wall runs from -359.6,4595 to -334.3,4591.4)
    _pad(m, -356.5, 4586.6, -334.0, 4590.6, 0.02, "paving", step=step)
    for i in range(6):
        x = -355.0 + i * 4.2
        _strip(m, [(x, 4587.0), (x, 4590.2)], 0.15, "marking", 0.05, step=step)

    # -- industrial aprons: along the west face of the north hall, south of the SE hall
    _strip(m, [(-369.6, 4493.0), (-366.4, 4523.0)], 3.0, "concrete", 0.04, step=step)
    _strip(m, [(-254.0, 4431.6), (-222.0, 4431.6)], 3.0, "concrete", 0.04, step=step)

    # -- village garden plots south of the houses: small soil beds, varied tones
    plots = [(-357.5, 4449.0, 5.5, 6.0), (-349.5, 4450.5, 5.0, 5.5), (-329.5, 4446.5, 5.5, 6.0),
             (-321.5, 4444.0, 5.0, 5.5), (-314.0, 4443.0, 5.5, 6.0), (-306.5, 4446.0, 5.0, 5.5),
             (-298.5, 4448.5, 5.5, 6.0), (-290.0, 4450.5, 5.0, 5.5)]
    for x0, y0, w, h in plots:
        c = r.choice(["#7a6850", "#6e5c46", "#816f55"])
        gz0 = ground(x0 + w / 2, y0 + h / 2)
        _pad(m, x0, y0, x0 + w, y0 + h, 0.09, "soil", color=c, step=step)
        # three low rows of vegetables per bed, so it reads as a garden not a pit
        for j in range(3):
            ry = y0 + 1.2 + j * 1.6
            m.box("hedge", (x0 + w / 2, ry, gz0 + 0.20), (w - 1.4, 0.32, 0.24),
                  color=r.choice(["#4d5f3d", "#57684a", "#435339"]))
        # a thin dry-grass margin path alongside each bed
        _strip(m, [(x0 - 0.8, y0 - 0.9), (x0 + w + 0.8, y0 - 0.9)], 1.2, "grass_dry", 0.07, step=step)

    if lod == 0:
        _jetty(m, r)
        # low kerb stones edging the church walk
        for i in range(3):
            y = 4484.6 + i * 0.9
            m.box("stone", (-374.9, y, ground(-374.9, y) + 0.07), (0.32, 0.8, 0.14),
                  color=r.choice(["#9a958a", "#8d887d", "#a29d92"]))


def place(cell):
    r = rng(cell, "c07_30p")
    z = lambda x, y: ground(x, y) + 0.02
    # church yard: benches facing the church, a bin by the fence
    # benches staggered on the west half of the yard: the shared vehicles module
    # parks a car at (-371.7, 4485.3), so keep clear of x > -374.4
    yield "furniture/bench", -377.0, 4484.8, z(-377.0, 4484.8), 0, 1.0
    yield "furniture/bench", -375.4, 4486.4, z(-375.4, 4486.4), 0, 1.0
    yield "furniture/bin_steel", -368.0, 4486.0, z(-368.0, 4486.0), 0, 1.0
    yield "lights/lamp_park", -378.8, 4485.8, z(-378.8, 4485.8), 0, 1.0
    # restaurant forecourt: bins, two parked cars in the bays
    yield "furniture/bin_steel", -335.2, 4587.6, z(-335.2, 4587.6), 0, 1.0
    yield "vehicles/compact", -352.9, 4588.6, ground(-352.9, 4588.6), 90, 1.0
    yield "vehicles/hatch", -348.7, 4588.5, ground(-348.7, 4588.5), 90, 1.0
    # hall apron: containers and a waste bag
    yield "furniture/container", -250.0, 4429.9, z(-250.0, 4429.9), 0, 1.0
    yield "furniture/container_green", -244.5, 4430.2, z(-244.5, 4430.2), 4, 1.0
    yield "furniture/trashbag", -239.0, 4429.7, z(-239.0, 4429.7), 0, 1.0
    yield "furniture/container", -370.4, 4510.0, z(-370.4, 4510.0), 90, 1.0