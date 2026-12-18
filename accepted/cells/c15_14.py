"""Cell c15_14 (кв. Крива река, south Krasno Selo): the bits the generic modules leave empty.

- worn gravel paths through the courtyards south of бул. Ген. Тотлебен, where people actually walk
- the little park by the tower and the poliklinika: a path along the lawn edge, flower beds
- the playground by Крива река: a sand bed (the map has only a bare point here, no area),
  so the cell places the sand itself; the equipment comes from place()
- worn vehicle ruts through the old warehouse yard in the west
Only lod 0 gets geometry; lod 1 stays empty (the budget is tiny)."""
import math
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, cell_box
from cells.c15_13 import _path, _clothes_line, _garden_plot, _free_spot, _ok_outside_buildings

SAND_DZ = 0.08         # the playground sand sits over the grass (0.06), under the pavement (0.13)
RUT_W = 3.2            # m, worn vehicle ruts are wider than foot paths
RUT_COLOR = "#c4b9a4"


def build(cell, m, lod):
    if lod > 0: return
    cb = cell_box(cell)

    # ---- courtyard paths south of the boulevard (the router drops segments that do not fit)
    _path(m, [(1330.0, 1246.0), (1340.0, 1252.0), (1352.0, 1258.0)], cell)          # through the south-row court
    _path(m, [(1322.0, 1240.0), (1330.0, 1246.0)], cell)                            # branch to the houses

    # ---- the park by the tower / poliklinika: beds at the lawn edge
    for (fx, fy) in ((1332.0, 1206.0), (1352.0, 1204.0), (1356.0, 1218.0)):
        g = Point(fx, fy).buffer(1.0, resolution=8)
        if _ok_outside_buildings(g, cell, 0.05):
            m.drape("soil", g, 0.16, 4, "#8a6f52")

    # ---- the playground: sand bed where the map only has a point
    sand = Point(1391.0, 1312.0).buffer(5.2, resolution=12).intersection(cb)
    if not sand.is_empty and _ok_outside_buildings(sand, cell, 0.1):
        m.drape("sand", sand, SAND_DZ, 4, "#c8a878")

    # ---- clothes lines in the south-row yards
    _clothes_line(m, (1322.0, 1236.0), (1326.0, 1238.0), ground(1324.0, 1237.0), cell)
    _clothes_line(m, (1348.0, 1252.0), (1350.0, 1248.0), ground(1349.0, 1250.0), cell)
    _clothes_line(m, (1252.0, 1238.0), (1256.0, 1240.0), ground(1254.0, 1239.0), cell)

    # ---- small fenced garden plots in the south-row yards
    for (gx, gy, gw, gd) in ((1290.0, 1214.0, 3.5, 3.0), (1344.0, 1246.0, 3.0, 3.5)):
        g = sbox(gx, gy, gx + gw, gy + gd)
        corners = ((gx, gy), (gx + gw, gy), (gx, gy + gd), (gx + gw, gy + gd))
        if _ok_outside_buildings(g, cell, 0.2) and all(_free_spot(cell, px, py, 0.3) for px, py in corners):
            _garden_plot(m, gx, gy, gw, gd, ground(gx + gw / 2, gy + gd / 2))

    # ---- worn vehicle ruts through the warehouse yard (west, old industrial plot)
    _path(m, [(1216.0, 1340.0), (1240.0, 1352.0), (1265.0, 1365.0), (1288.0, 1372.0)], cell,
         w=RUT_W, color=RUT_COLOR)

    m.cover("c15_14")


def place(cell):
    """Playground equipment and park shrubs that are not in the map data."""
    gz = ground(1391.0, 1312.0)
    yield "furniture/swing", 1388.0, 1309.0, gz + SAND_DZ, 20.0, 1.0
    yield "furniture/slide", 1394.0, 1314.0, gz + SAND_DZ, 160.0, 1.0
    yield "furniture/climbing_frame", 1388.0, 1317.0, gz + SAND_DZ, 250.0, 1.0
    # shrubs in the park beds
    r = rng("c15_14", "shrubs")
    for (fx, fy) in ((1332.0, 1206.0), (1352.0, 1204.0), (1356.0, 1218.0)):
        for i in range(3):
            x = fx + r.uniform(-.6, .6); y = fy + r.uniform(-.6, .6)
            yield "trees/" + r.choice(["shrub", "shrub_b"]), x, y, ground(x, y) + 0.1, r.uniform(0, 360), 0.8 + 0.5 * r.random()