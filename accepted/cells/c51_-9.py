"""c51_-9 — south end of the Metro depot, the three shelter pods by the service road,
two warehouses and an old house on the yard road, and the long truck canopy. Detail left
empty by the generic modules: worn paths across the grass between yard and footway, bins
at the shelter pods, and a gravel apron in front of the warehouse doors.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, Wall

CELL = "c51_-9"


def _free(cell):
    s = surfaces(cell)
    parts = [s[k] for k in ("grass", "bare", "yard", "industrial", "wood") if k in s]
    return shapely.union_all(parts) if parts else Polygon()


def _z(x, y, cell):
    s = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("yard", .06), ("grass", .06), ("wood", .06),
                  ("parking", .0), ("industrial", .0), ("carriageway", .0), ("bare", .06)):
        g = s.get(k)
        if g is not None and shapely.contains(g, Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c51_-9")
    free = _free(cell)
    box = cell_box(cell)
    # worn paths: footway -> shelter pods -> warehouse yard, where the grass keeps losing
    s = surfaces(cell)
    ways = []
    for a, b in (((8483.0, -3362.0), (8482.0, -3350.0)), ((8482.0, -3350.0), (8486.0, -3344.0)),
                 ((8479.0, -3340.0), (8462.0, -3322.0)), ((8462.0, -3322.0), (8448.0, -3308.0)),
                 ((8448.0, -3308.0), (8431.5, -3289.0))):     # last leg meets the warehouse gravel apron
        ways.append(LineString([a, b]).buffer(.8, cap_style=2))
    worn = shapely.union_all(ways).intersection(free).intersection(box)
    if not worn.is_empty:
        m.drape("soil", worn, dz=.14, step=2)
    # gravel apron in front of the warehouse door (the yard surface ends at the wall)
    apr = Polygon(D.by_id["w167326515"]["ring"]).buffer(2.6, join_style=2)
    apr = apr.difference(Polygon(D.by_id["w167326515"]["ring"]))
    apr = apr.intersection(free).intersection(box)
    if not apr.is_empty:
        m.drape("gravel", apr, dz=.11, step=2, color="#bfb9ad")


def place(cell):
    """Bins at the shelter pods and by the warehouse door; nothing in the lanes."""
    for x, y, rot in ((8477.2, -3343.4, 210), (8487.6, -3336.6, 30), (8424.0, -3286.0, 150)):
        yield "furniture/bin_steel", x, y, _z(x, y, cell), rot, 1.0