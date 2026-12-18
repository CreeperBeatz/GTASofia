"""c57_01 - the crossing of Iskarsko shose with Ilia Beshkov: the one-storey restaurant with
its terrace toward the boulevard, the small hospital, garages and a warehouse; parked cars
along the tertiary street, benches and bins at the tram stop."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, surfaces

BLOCK = ("building", "carriageway", "tram_bed", "water", "cut")


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02, "bare": .0, "industrial": .0}


def _z(sf, x, y, extra=0.0):
    c = _cls(sf, x, y)
    return float(ground(x, y)) + _DZ.get(c, 0.0) + extra


def _strip(m, mat, a, b, w, dz, step=2.0):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1e-9
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    ring = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
    m.drape(mat, Polygon(ring), dz, step)


def build(cell, m, lod):
    if lod > 1: return
    sf = _sf(cell)
    # restaurant terrace: paved deck along the front wall (edge toward the boulevard)
    a, b = (9691, -1333), (9729, -1347)
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    nx, ny = .34, .94                      # outward normal of that wall
    for (o0, o1, mat, dz) in ((.2, 2.9, "paving_slab", .11),):
        ring = [(a[0] + nx * o0, a[1] + ny * o0), (b[0] + nx * o0, b[1] + ny * o0),
                (b[0] + nx * o1, b[1] + ny * o1), (a[0] + nx * o1, a[1] + ny * o1)]
        m.drape(mat, Polygon(ring), dz, 1.0)
    # worn dirt path from the hospital door to the street, and yard tracks to the warehouse
    _strip(m, "soil", (9677, -1372), (9681, -1362), 1.4, .03)
    _strip(m, "gravel", (9620, -1216), (9632, -1230), 2.6, .02)
    _strip(m, "gravel", (9795, -1327), (9782, -1318), 2.2, .02)

    if lod == 0:
        # two concrete planters at the ends of the terrace
        for (px, py) in [(9692.4, -1331.6), (9727.6, -1345.4)]:
            z = float(ground(px, py))
            m.box("concrete", (px, py, z + .28), (1.3, .6, .56), -20, "#a8a49a")
            m.box("soil", (px, py, z + .57), (1.14, .44, .06), -20, "#5d4c39")
        # a low kerb along the terrace front
        _strip(m, "kerb", (a[0] + nx * 2.9, a[1] + ny * 2.9), (b[0] + nx * 2.9, b[1] + ny * 2.9), .18, .16, step=1.0)


def place(cell):
    sf = _sf(cell)
    ok = lambda x, y: _cls(sf, x, y) not in BLOCK and _cls(sf, x, y) is not None

    def put(name, x, y, rot=0.0, sc=1.0):
        if not ok(x, y): return
        yield name, x, y, _z(sf, x, y), rot, sc

    # terrace: tables and a bin, facing the boulevard
    yield from put("furniture/picnic_table", 9699.5, -1334.2, rot=160)
    yield from put("furniture/picnic_table", 9710.5, -1338.4, rot=160)
    yield from put("furniture/bench_iron", 9705, -1335, rot=340)
    yield from put("furniture/bin_steel", 9715.5, -1340.5)
    # cars parked along Ilia Beshkov, east side, out of the lanes
    for (x, y, rot, n) in [(9694.6, -1303.6, 242, "vehicles/hatch"),
                           (9691.4, -1306.8, 242, "vehicles/saloon"),
                           (9688.2, -1310.2, 242, "vehicles/compact"),
                           (9684.8, -1316.5, 242, "vehicles/logan"),
                           (9670, -1330, 242, "vehicles/punto")]:
        yield from put(n, x, y, rot=rot)
    # one car on the restaurant apron
    yield from put("vehicles/minivan", 9697, -1330.5, rot=160)
    # bins at the tram stop and the bus stop
    yield from put("furniture/bin_steel", 9661.5, -1309.5)
    yield from put("furniture/bin_steel", 9747.5, -1334.5)
    yield from put("furniture/bin_steel", 9644.5, -1252)
    # bollards in front of the hospital door
    yield from put("furniture/bollard", 9676.5, -1382.5)
    yield from put("furniture/bollard", 9679.5, -1381.5)