"""c31_07 - the depot in the forest clearing: a gravel working apron along the road-side faces
of the office and the hall, concrete slabs in front of their doors, a worn dirt spur where cars
leave the service road for the gates, and a few parked work vans, a waste container and a bin.

The buildings themselves come from the map outlines and the overrides; only the ground they
work on is built here."""
import math
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box as SBox
from ks import Mesh, ground, rng, D
from ks import roads as R

# ------------------------------------------------------------------ map facts (cadastre outlines)
OFFICE = [[4579.01, -31.99], [4570.73, -40.15], [4582.97, -52.48], [4585.99, -49.5],
          [4590.75, -54.3], [4587.72, -57.28], [4595.7, -65.33], [4603.98, -57.17]]
INDUST = [[4574.39, -19.19], [4579.28, -23.7], [4598.61, -2.87], [4593.72, 1.65]]
SHED = [[4570.99, -16.05], [4565.5, -21.98], [4575.79, -31.46], [4581.28, -25.55]]
HOUSE = [[4570.99, -16.05], [4574.39, -19.19], [4586.62, -6.01], [4583.22, -2.88]]
# the service road that winds past the east of the cluster
SERVICE = [[4608.5, -59.6], [4593.2, -39.7], [4588.6, -29.3], [4588.4, -23.2],
           [4591.4, -16.6], [4601.8, -2.6], [4608.3, 3.2], [4613.6, 9.8]]

ROAD_HALF = 2.0 + 0.5          # half width of the 4 m service road plus a margin
ROAD_CUT = 2.1                 # asphalt edge + a hair: ground surfaces meet the road, not a 2.5 m moat
CELL = SBox(4400, -200, 4600, 0)   # the office ring pokes past x=4600; keep every surface inside
GRAVEL = "#a89e8b"
SLAB = "#b3b0a6"


def _offset_edge(a, b, n, w):
    """Quad from edge a->b pushed w metres along the unit normal n (already unit)."""
    return Polygon([a, b, (b[0] + n[0] * w, b[1] + n[1] * w), (a[0] + n[0] * w, a[1] + n[1] * w)])


def _apron(ring, edge, w, road):
    """Gravel apron of width w outside one edge of a building ring, with the road cut out."""
    a, b = ring[edge], ring[(edge + 1) % len(ring)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    nx, ny = dy / L, -dx / L                      # right-hand normal; flip if it goes into the lot
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if Polygon(ring).contains(Point(mid[0] + nx, mid[1] + ny)):
        nx, ny = -nx, -ny
    q = _offset_edge(a, b, (nx, ny), w).difference(Polygon(ring).buffer(0.15))
    q = q.difference(road).intersection(CELL)
    return q


def build(cell, m, lod):
    if lod > 1:
        return
    road = LineString(SERVICE).buffer(ROAD_HALF)
    road_cut = LineString(SERVICE).buffer(ROAD_CUT)
    r = rng(cell, "depot")

    # ---- gravel working apron along the two road-side faces
    for ring, edge, w in ((OFFICE, 7, 4.5), (INDUST, 1, 5.0), (SHED, 2, 3.0)):
        q = _apron(ring, edge, w, road_cut)
        for g in (q.geoms if q.geom_type == "MultiPolygon" else [q]):
            if g.area < 3:
                continue
            m.drape("gravel", g, dz=0.08, step=2.0, color=GRAVEL)

    # ---- concrete slabs in front of the hall and office doors (where they load by hand)
    for ring, edge, w, d in ((INDUST, 1, 5.0, 2.2), (OFFICE, 7, 4.5, 1.8)):
        a, b = ring[edge], ring[(edge + 1) % len(ring)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
        nx, ny = uy, -ux
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if Polygon(ring).contains(Point(mid[0] + nx, mid[1] + ny)):
            nx, ny = -nx, -ny
        c = (mid[0] + nx * (d / 2 + 0.2), mid[1] + ny * (d / 2 + 0.2))
        slab = _offset_edge((c[0] - ux * 2.0, c[1] - uy * 2.0), (c[0] + ux * 2.0, c[1] + uy * 2.0),
                            (nx, ny), d).difference(road_cut)
        m.drape("paving", slab, dz=0.09, step=2.0, color=SLAB)

    # ---- worn dirt spur from the service road towards the gates between shed and office
    p0 = (4588.9, -27.5)                          # on the road, by the bend
    p1 = (4581.5, -33.5)                          # between shed corner and office corner
    p2 = (4576.5, -38.5)                          # into the clearing
    m.ribbon("soil", [p0, p1, p2], 2.2, lambda xs, ys: ground(xs, ys) + 0.07,
             color="#8a7355" if r.random() < 0.5 else "#93795a")
    # and a short one to the hall door
    m.ribbon("soil", [(4590.6, -14.8), (4588.9, -13.3)], 1.6, lambda xs, ys: ground(xs, ys) + 0.07)

    # ---- tyre ruts and spilled gravel in front of the hall: a few flat discs, no geometry cost worth hiding
    rr = rng(cell, "spills")
    for _ in range(5):
        x = rr.uniform(4584.0, 4596.0); y = rr.uniform(-20.0, -6.0)
        if road.contains(Point(x, y)) or not Polygon(INDUST).buffer(6.0).contains(Point(x, y)):
            continue
        s = rr.uniform(0.5, 1.1)
        m.quad("gravel", (x - s, y - s * 0.7, ground(x, y) + 0.07), (x + s, y - s * 0.7, ground(x, y) + 0.07),
               (x + s, y + s * 0.7, ground(x, y) + 0.07), (x - s, y + s * 0.7, ground(x, y) + 0.07),
               "#9b917d", [(0, 0), (1, 0), (1, 1), (0, 1)])


def place(cell):
    road = LineString(SERVICE).buffer(ROAD_HALF)
    r = rng(cell, "vans")
    vans = ("ducato", "minivan", "logan", "wagon")

    def ok(x, y, own):
        if road.contains(Point(x, y)) or R.in_lane(x, y, 0.3):
            return False
        for ring in (OFFICE, INDUST, SHED, HOUSE):
            if Polygon(ring).buffer(0.4).contains(Point(x, y)):
                return False
        return True

    # ---- work vans parked nose-in along the aprons, parallel to the facades
    spots = []
    for ring, edge, w in ((OFFICE, 7, 4.5), (INDUST, 1, 5.0)):
        a, b = ring[edge], ring[(edge + 1) % len(ring)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
        nx, ny = uy, -ux
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if Polygon(ring).contains(Point(mid[0] + nx, mid[1] + ny)):
            nx, ny = -nx, -ny
        for t in (0.25, 0.55, 0.8):
            x = a[0] + dx * t + nx * (w * 0.35); y = a[1] + dy * t + ny * (w * 0.35)
            if ok(x, y, ring):
                spots.append((x, y, math.degrees(math.atan2(ny, nx)) + 90))
    for i, (x, y, rot) in enumerate(spots[:4]):
        yield "vehicles/" + r.choice(vans), x, y, ground(x, y) + 0.06, rot + r.uniform(-3, 3), 1.0

    # ---- a waste container by the hall's SE corner and a bin by the office door
    cx, cy = 4599.8, -1.2
    if not road.contains(Point(cx, cy)) and not R.in_lane(cx, cy, 0.5):
        yield "furniture/container_green", cx, cy, ground(cx, cy) + 0.06, -43.0, 1.0
    bx, by = 4587.2, -36.2                      # on the apron by the office door, clear of the ring
    if not road.contains(Point(bx, by)) and not R.in_lane(bx, by, 0.4):
        yield "furniture/bin_steel", bx, by, ground(bx, by) + 0.06, 45.0, 1.0