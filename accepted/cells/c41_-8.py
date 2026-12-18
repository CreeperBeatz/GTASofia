"""c41_-8: the park north of бул. Андрей Ляпчев (four sport pitches, the table-tennis
corner, the Lidl and its parking to the south). What the generic modules leave empty: the
grass paths mapped as unpaved hide under the grass sheet, so trodden soil is laid over the
main trail, its table-tennis stub and the east path; and the park gets benches on the
footway by the crossing, bins at the trailheads and a picnic table in the quiet corner."""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c41_-8"
X0, Y0, X1, Y1 = D.cells[CELL]["bounds"]

# ---- sizes (m)
TRAIL_W = 1.6          # main north-south trail
STUB_W = 1.4           # table-tennis stub and the east path
DIRT_DZ = 0.09         # trodden earth sits over the grass sheet (grass is at +0.06)


def _strip(m, polys):
    """Union of buffered polylines as one surface, so overlapping trails never z-fight."""
    g = None
    for pts, w in polys:
        if len(pts) < 2: continue
        b = LineString(pts).buffer(w / 2, cap_style=2, join_style=2, resolution=4)
        g = b if g is None else g.union(b)
    if g is None: return
    m.drape("soil", g, DIRT_DZ, 2.0)


def build(cell, m, lod):
    if cell != CELL: return
    # main trail: from the footway at the Ляпчев crossing, north past the pitches
    _strip(m, [([(6537.0, -3080.5), (6535.7, -3066.3), (6537.7, -3029.5), (6533.4, -3013.0)], TRAIL_W),
               ([(6537.8, -3028.0), (6543.2, -3029.2)], STUB_W)])
    # the east path linking the two footways through the grass
    _strip(m, [([(6563.3, -3073.0), (6545.4, -3081.7)], STUB_W)])


def _z(cell_sf, x, y):
    for k in ("pavement", "path_paved"):
        if k in cell_sf and cell_sf[k].contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y)


def place(cell):
    if cell != CELL: return
    sf = surfaces(cell)
    # bench on the trail by the table-tennis corner, bench mid-park facing the trail
    yield "furniture/bench", 6540.0, -3019.0, _z(sf, 6540.0, -3019.0), 180.0, 1.0
    yield "furniture/bench", 6535.0, -3040.0, _z(sf, 6535.0, -3040.0), 0.0, 1.0
    # two benches on the footway by the Ляпчев crossing, facing the street
    yield "furniture/bench", 6550.0, -3082.5, _z(sf, 6550.0, -3082.5), 270.0, 1.0
    yield "furniture/bench", 6560.0, -3083.0, _z(sf, 6560.0, -3083.0), 270.0, 1.0
    # bins: table-tennis corner, park entrance at the footway, Lidl parking footway
    yield "furniture/bin_steel", 6541.5, -3019.5, _z(sf, 6541.5, -3019.5), 0.0, 1.0
    yield "furniture/bin_steel", 6538.5, -3081.0, _z(sf, 6538.5, -3081.0), 0.0, 1.0
    yield "furniture/bin_steel", 6541.0, -3102.0, _z(sf, 6541.0, -3102.0), 0.0, 1.0
    # picnic table in the quiet corner at the north end of the trail
    yield "furniture/picnic_table", 6531.0, -3012.0, _z(sf, 6531.0, -3012.0), 15.0, 1.0