"""c32_-5 — the Academic Zhak Nathan side of Studentski grad: dorm slabs, a corner
block with shops, and the neighbourhood football pitch behind the car park.

Cell detail (lod 0): a gravel ring path hugging the pitch, a connector from the
pavement on Zhak Nathan to the ring, worn dirt at the gate spot, and a bench plus
bin beside the pitch. Everything else (trees, lamps, the covered bike rack, parked
cars) is built by the shared ground/props modules.
"""
import math
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

RING_W = 2.0            # gravel ring width round the pitch, m
LINK_W = 2.4            # pavement -> pitch connector
GRAVEL_DZ = 0.09        # sits over the 0.06 grass drape, never coplanar
PATH_DZ = 0.09
WEAR_DZ = 0.10          # worn dirt patches, a touch above the ring


def _strip(m, pts, w, dz, mat="gravel", color=None):
    m.drape(mat, LineString(pts).buffer(w / 2, join_style=2, cap_style=2), dz, 4, color)


def _area(cell, aid):
    for a in D.in_cell("areas", cell):
        if a["id"] == aid:
            return Polygon(a["ring"])
    return None


def build(cell, m, lod):
    if lod: return                                    # far views: ground modules suffice
    bx = cell_box(cell)
    pitch = _area(cell, "w442670143")
    if pitch is None: return
    pitch = pitch.intersection(bx)

    # gravel ring around the whole pitch, minus the pitch itself
    ring = pitch.buffer(RING_W, join_style=2).difference(pitch).intersection(bx)
    m.drape("gravel", ring, GRAVEL_DZ, 4)

    # pavement on Zhak Nathan (x~4680) -> ring at the pitch's west corner
    _strip(m, [(4680, -2450), (4698, -2447), (4714, -2446)], LINK_W, PATH_DZ)

    # worn dirt where people cut the corner into the pitch
    m.drape("grass_dry", Point(4714, -2446).buffer(2.0), WEAR_DZ, 4, "#c9cfc4")


def place(cell):
    g = ground(4710, -2450) + 0.06
    yield "furniture/bench_iron", 4710, -2450, g, 15, 1.0
    g = ground(4710, -2453) + 0.06
    yield "furniture/bin_steel", 4710, -2453, g, 0, 1.0