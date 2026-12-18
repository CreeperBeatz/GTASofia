"""c-4_20: the small service/trade yard at the forest edge.

Six low buildings (a warehouse, a 4-storey office, an L-shaped retail block,
a garage and two sheds) around a service-road loop.  The map's yard and path
areas are bare; this adds:
  - a worn gravel apron hugging every building (5 m band, minus the roads),
  - nothing else: the yard reads as gravel + asphalt + grass, like real
    Sofia service yards.
place(): six parked cars along the loop, two waste containers and trash bags
by the warehouse and the shops.
Stands alone (no imports from other gen/cells files).
"""
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import Mesh, ground, rng, D

DZ = 0.16      # drape above grass_dry (.09-.115) and paving (.13); below the 0.2 m lane-check floor

# building footprints (from the map data)
BUILDINGS = [
    [[-2584.57, 2401.69], [-2548.12, 2398.26], [-2547.09, 2409.12], [-2555.65, 2409.92], [-2555.56, 2410.91], [-2583.45, 2413.53]],   # w167324502 warehouse
    [[-2597.65, 2451.9], [-2600.18, 2431.15], [-2551.29, 2425.23], [-2548.75, 2445.96]],                                               # w167324057 office
    [[-2524.68, 2470.48], [-2555.06, 2487.76], [-2559.92, 2479.27], [-2533.93, 2464.5], [-2534.76, 2428.89], [-2539.44, 2428.99], [-2539.7, 2418.03], [-2525.9, 2417.72]],  # w167324710 retail
    [[-2603.58, 2475.11], [-2607.27, 2467.85], [-2576.55, 2452.33], [-2572.86, 2459.59]],                                             # w423019767 garage
    [[-2599.17, 2486.94], [-2603.34, 2478.76], [-2569.5, 2461.67], [-2565.34, 2469.84]],                                             # w423019766
    [[-2559.92, 2479.27], [-2555.06, 2487.76], [-2596.54, 2511.35], [-2601.39, 2502.86]],                                             # w423019765
]

# service roads (width 4.0): A loops south of the yard, B runs along the east
ROAD_A = [(-2544.0, 2389.0), (-2546.0, 2415.0), (-2545.0, 2420.0), (-2543.0, 2461.0),
          (-2547.0, 2467.0), (-2600.0, 2497.0), (-2660.0, 2445.0)]
ROAD_B = [(-2603.0, 2524.0), (-2592.0, 2520.0), (-2522.0, 2490.0), (-2511.0, 2482.0),
          (-2507.0, 2470.0), (-2512.0, 2406.0), (-2504.0, 2384.0)]


def _draped(m, g, mat, dz=DZ, step=2.0):
    if g is not None and not g.is_empty and g.area > 0.5:
        m.drape(mat, g, dz, step=step)


def build(cell, m, lod):
    step = 6.0 if lod else 2.0                    # far LOD: coarser terrain cut
    bx = D.cells[cell]["bounds"]
    keep = box(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    roads = shapely.union_all([LineString(ROAD_A).buffer(2.15, cap_style=2),
                               LineString(ROAD_B).buffer(2.15, cap_style=2)])
    apron = shapely.union_all([Polygon(r).buffer(5.0) for r in BUILDINGS])
    apron = apron.difference(roads).intersection(keep)
    if lod:                                       # far: one flat colour
        _draped(m, apron, "flat", step=step)
        return
    _draped(m, apron, "gravel", step=step)
    # worn soil at the warehouse loading end (doors on the NW short side)
    _draped(m, Polygon([[-2586.0, 2412.0], [-2580.0, 2415.5], [-2575.0, 2412.5], [-2581.0, 2409.0]]).difference(roads).intersection(keep), "soil", DZ + 0.01, step=1.0)


def place(cell):
    g = lambda x, y: ground(x, y) + DZ
    # parked cars along the loop (validated: outside lanes and buildings)
    yield "vehicles/saloon", -2541.5, 2405.7, g(-2541.5, 2405.7), 94.5, 1.0
    yield "vehicles/ducato", -2549.0, 2413.3, g(-2549.0, 2413.3), 94.5, 1.0
    yield "vehicles/hatch", -2565.1, 2473.0, g(-2565.1, 2473.0), 149.9, 1.0
    yield "vehicles/logan", -2579.2, 2481.2, g(-2579.2, 2481.2), 149.9, 1.0
    yield "vehicles/compact", -2503.8, 2472.6, g(-2503.8, 2472.6), -70.0, 1.0
    yield "vehicles/vaz", -2541.0, 2437.8, g(-2541.0, 2437.8), 86.8, 1.0
    # waste by the warehouse and the shops
    yield "furniture/container", -2560.0, 2419.0, g(-2560.0, 2419.0), 20.0, 1.0
    yield "furniture/container_green", -2535.5, 2415.0, g(-2535.5, 2415.0), 105.0, 1.0
    yield "furniture/trashbag", -2558.6, 2418.0, g(-2558.6, 2418.0), 0.0, 1.0
    yield "furniture/trashbag", -2532.0, 2415.0, g(-2532.0, 2415.0), 0.0, 1.0