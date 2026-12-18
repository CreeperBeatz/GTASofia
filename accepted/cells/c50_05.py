"""c50_05: the Lukoil station and the two big factory sheds on the service road.

Most of the cell is already drawn by the shared modules (fuel apron, sheds,
tree belts); this file adds the small yard furniture the map has no module
for: wheel stops on the shop forecourt, a container and cabinets in the gap
between the two factories.
"""
import math
from ks import D, ground, rng, cell_box


def build(cell, m, lod):
    g = ground
    if lod == 0:
        # wheel stops on the forecourt in front of the station shop (w306228532)
        for x in (8346.0, 8352.0, 8358.0):
            m.box("concrete", (x, -516.6, g(x, -516.6) + .05), (1.8, .25, .12), 0, "#a5a199")


def place(cell):
    g = ground
    yield "furniture/cabinet", 8265.0, -445.0, g(8265.0, -445.0), 15, 1.0
    yield "furniture/container", 8268.0, -441.0, g(8268.0, -441.0), 105, 1.0
    yield "furniture/bin_steel", 8352.0, -514.5, g(8352.0, -514.5), 0, 1.0
    yield "furniture/bin_steel", 8250.0, -555.0, g(8250.0, -555.0), 0, 1.0
    yield "furniture/hydrant", 8344.0, -517.0, g(8344.0, -517.0), 0, 1.0