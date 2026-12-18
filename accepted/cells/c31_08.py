"""c31_08 - the sawtooth warehouse in its clearing: a gravel apron along the two road-side
faces, a gravel turning head where the service road ends at the north corner, worn dirt from
the road end down to the loading door, two parked work vans, a container and a hydrant.

The warehouse itself is map data plus the override; the ground it works on is built here."""
import math
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box as SBox
from ks import Mesh, ground, rng, D
from ks import roads as R

# ------------------------------------------------------------------ map facts (cadastre outline)
WARE = [[4584.17, 33.52], [4576.78, 25.71], [4601.77, 2.21], [4609.16, 10.02]]
# the two service roads that meet at the dead end by the north corner
ROAD_SE = [[4608.5, -59.6], [4593.2, -39.7], [4588.6, -29.3], [4588.4, -23.2],
           [4591.4, -16.6], [4601.8, -2.6], [4608.3, 3.2], [4613.6, 9.8], [4613.9, 16.2], [4587.5, 53.8]]
ROAD_NW = [[4502.8, 136.5], [4505.6, 133.7], [4545.9, 93.9], [4587.5, 53.8]]
END = (4587.5, 53.8)                        # the dead end / turning head
CELL = SBox(4400, 0, 4600, 200)             # the cell itself: the warehouse ring pokes past x=4600,
                                            # so every surface built here is clipped back inside it

ROAD_HALF = 2.0 + 0.5
ROAD_CUT = 2.1                 # asphalt edge + a hair, so the gravel meets the road
GRAVEL = "#a89e8b"


def _apron(ring, edge, w, road):
    """Gravel apron of width w outside one edge of a building ring, with the road cut out."""
    a, b = ring[edge], ring[(edge + 1) % len(ring)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    nx, ny = dy / L, -dx / L
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if Polygon(ring).contains(Point(mid[0] + nx, mid[1] + ny)):
        nx, ny = -nx, -ny
    q = Polygon([a, b, (b[0] + nx * w, b[1] + ny * w), (a[0] + nx * w, a[1] + ny * w)])
    return q.difference(Polygon(ring).buffer(0.15)).difference(road).intersection(CELL)


def build(cell, m, lod):
    if lod > 1:
        return
    road = LineString(ROAD_SE).buffer(ROAD_HALF).union(LineString(ROAD_NW).buffer(ROAD_HALF))
    road_cut = LineString(ROAD_SE).buffer(ROAD_CUT).union(LineString(ROAD_NW).buffer(ROAD_CUT))
    r = rng(cell, "yard")

    # ---- gravel aprons along the long NE face (loading side) and the SE end
    for edge, w in ((3, 6.0), (2, 4.0)):
        q = _apron(WARE, edge, w, road_cut)
        for g in (q.geoms if q.geom_type == "MultiPolygon" else [q]):
            if g.area < 3:
                continue
            m.drape("gravel", g, dz=0.08, step=2.0, color=GRAVEL)

    # ---- gravel shoulder around the dead end where trucks turn
    disc = Point(END).buffer(8.0, resolution=16).difference(road)
    m.drape("gravel", disc.intersection(Polygon(WARE).buffer(30.0)).intersection(CELL),
            dz=0.08, step=2.0, color="#a19781")

    # ---- worn dirt from the turning head down to the loading door on the NE face
    door = (4597.9, 20.6)                         # on the NE facade, kept inside the cell
    m.ribbon("soil", [END, ((END[0] + door[0]) / 2 + 1.5, (END[1] + door[1]) / 2), door], 2.4,
             lambda xs, ys: ground(xs, ys) + 0.07, color="#8f7758")

    # ---- a couple of oil stains / gravel spills near the door
    rr = rng(cell, "spills")
    for _ in range(4):
        x = rr.uniform(4588.0, 4599.0); y = rr.uniform(14.0, 26.0)
        if road.contains(Point(x, y)) or not Polygon(WARE).buffer(8.0).contains(Point(x, y)):
            continue
        s = rr.uniform(0.4, 0.9)
        m.quad("gravel", (x - s, y - s * 0.7, ground(x, y) + 0.07), (x + s, y - s * 0.7, ground(x, y) + 0.07),
               (x + s, y + s * 0.7, ground(x, y) + 0.07), (x - s, y + s * 0.7, ground(x, y) + 0.07),
               "#989077", [(0, 0), (1, 0), (1, 1), (0, 1)])


def place(cell):
    road = LineString(ROAD_SE).buffer(ROAD_HALF).union(LineString(ROAD_NW).buffer(ROAD_HALF))
    r = rng(cell, "vans")

    def ok(x, y):
        if road.contains(Point(x, y)) or R.in_lane(x, y, 0.3):
            return False
        if Polygon(WARE).buffer(0.5).contains(Point(x, y)):
            return False
        return True

    # ---- work vans nose-in along the loading face
    a, b = WARE[3], WARE[0]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    nx, ny = uy, -ux                                   # outward normal of the NE face
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if Polygon(WARE).contains(Point(mid[0] - nx, mid[1] - ny)):
        nx, ny = -nx, -ny
    rot = math.degrees(math.atan2(uy, ux))
    for t in (0.6, 0.75):
        x = a[0] + dx * t + nx * 3.4; y = a[1] + dy * t + ny * 3.4
        if ok(x, y):
            yield "vehicles/" + r.choice(("ducato", "minivan")), x, y, ground(x, y) + 0.06, rot + r.uniform(-3, 3), 1.0

    # ---- container by the SE corner of the warehouse, hydrant by the road
    cx, cy = 4597.0, 1.0
    if ok(cx, cy):
        yield "furniture/container", cx, cy, ground(cx, cy) + 0.06, -43.5, 1.0
    hx, hy = 4584.0, 50.0
    if ok(hx, hy):
        yield "furniture/hydrant", hx, hy, ground(hx, hy) + 0.06, 0.0, 1.0