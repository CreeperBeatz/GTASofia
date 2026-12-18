"""Hand-made details of cell c01_25: the garage and warehouse yard off 326-та.

The yard itself is mapped only as an industrial surface, but a yard like this is
worn by traffic: gravel aprons in front of every roller door, dirt tracks where
vehicles and feet pass between the rows, oil stains at the garage doors. Everything
here is draped on the terrain a few centimetres over the yard surface, so it never
coincides with the mapped ones."""
import math
from shapely.geometry import LineString, Point
from ks import D, cell_box, ground, rng

APRON_W = 4.0          # gravel strip in front of the doors, m
APRON_DZ = 0.09        # over the industrial surface (terrain draws it at .06)
WEAR_W = 2.6           # dirt track width, m
WEAR_DZ = 0.09

# dirt tracks: garage row -> houses, and the main yard track from the road junction
# across to 326-та. Chosen to stay clear of the building footprints and the lanes.
TRACKS = [
    [(-1500, 3468), (-1492, 3476), (-1486, 3488), (-1483, 3497)],
    [(-1487, 3510), (-1478, 3522), (-1465, 3538), (-1450, 3556), (-1438, 3570), (-1427, 3577)],
    [(-1466, 3506), (-1455, 3514), (-1446, 3520), (-1441, 3523)],
]
# oil stains at the two door walls of the garage row (id, edge, offset along normal, radius)
STAINS = [("w26672369", 3, 2.0, 0.75), ("w26672369", 3, 4.5, 0.55), ("w26672369", 4, 1.8, 0.65)]


def _road_edges(b):
    """Edges that face a street: free of neighbours and close to a road."""
    return [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 30]


def _apron(m, box, b):
    """Gravel strip outside the road-facing walls: that is where the doors are."""
    ring = b["ring"]
    for e in _road_edges(b):
        i = e["i"]; p = ring[i]; q = ring[(i + 1) % len(ring)]
        nx, ny = e["normal"]
        a = (p[0] + nx * .3, p[1] + ny * .3)
        c = (q[0] + nx * .3, q[1] + ny * .3)
        g = LineString([a, c]).buffer(APRON_W / 2).intersection(box)
        if not g.is_empty:
            m.drape("gravel", g, APRON_DZ, 2.0)


def _wear(m, box):
    for pts in TRACKS:
        g = LineString(pts).buffer(WEAR_W / 2, cap_style=1).intersection(box)
        if not g.is_empty:
            m.drape("soil", g, WEAR_DZ, 2.0, color="#a89a80")


def _stains(m):
    for bid, ei, off, rad in STAINS:
        b = D.by_id[bid]; e = {x["i"]: x for x in b["edges"]}[ei]
        i = e["i"]; p = b["ring"][i]; q = b["ring"][(i + 1) % len(b["ring"])]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        x, y = mx + nx * off, my + ny * off
        m.drape("flat", Point(x, y).buffer(rad), 0.10, 1.0, color="#4b463e")


def build(cell, m, lod):
    if lod >= 2: return
    box = cell_box(cell)
    for bid in ("w26672369", "m1850423487", "w26671983", "w26672126", "w26670891"):
        _apron(m, box, D.by_id[bid])
    if lod == 0:
        _wear(m, box); _stains(m)


def place(cell):
    return iter(())