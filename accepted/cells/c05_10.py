"""c05_10 (Житница / Костенец, metro depot side): courtyard and depot-yard details.
Worn gravel paths through the depot yard and the parking courts, a paved plaza at the
monument, and the few props the map data does not carry: playground set at the
playground point, benches by the monument, containers in the depot yard."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c05_10"
BX = D.cells[CELL]["bounds"]
BOX = box(*BX)


def _lane():
    """Drivable-lane buffer around this cell, to keep surfaces and props out of traffic."""
    near = BOX.buffer(30)
    ls = [R.line(r).buffer(r["width"] / 2 + .2, cap_style=2) for r in R.drivable()
          if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else Point(1e9, 1e9)


def _path(m, pts, w, mat="gravel", dz=.05, lane=None):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    if lane is not None:
        g = g.difference(lane)
    if not g.is_empty:
        m.drape(mat, g.intersection(BOX), dz, step=2)


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: nothing, the ground modules carry the distance view
    lane = _lane()

    # ---- monument plaza: a paved square around the statue on the hillside corner
    plaza = box(-636.5, 414.5, -621.5, 427.5).intersection(BOX).difference(lane)
    m.drape("paving", plaza, .07, step=2)

    # ---- depot yard: worn gravel from the gate up past the admin building to the parking
    _path(m, [(-749, 427), (-756, 440), (-762, 452), (-765, 464), (-764, 478), (-761, 492)], 3.0, lane=lane)
    _path(m, [(-757, 452), (-750, 458), (-744, 464)], 2.2, lane=lane)          # branch to the office door
    _path(m, [(-762, 495), (-752, 487), (-742, 480), (-735, 474)], 2.2, lane=lane)   # across the private parking

    # ---- courtyard path between m145 and the service road, toward the little houses
    _path(m, [(-744, 478), (-750, 484), (-756, 490), (-760, 496)], 2.0, lane=lane)

    # ---- kerb strips along the two depot service roads (a 12 cm lip, keeps mud off the asphalt)
    for a, b in [((-749, 427), (-742, 427)), ((-765, 464), (-769, 470))]:
        g = LineString([a, b]).buffer(.18, cap_style=2)
        m.drape("kerb", g.intersection(BOX).difference(lane), .12, step=2)


def place(cell):
    lane = _lane()
    hs = shapely.union_all([Polygon(b["ring"]) for b in D.buildings if b["cell"] == CELL])

    def ok(x, y):
        return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))

    def put(name, x, y, rot, sc=1.0):
        if ok(x, y):
            yield name, x, y, float(ground(x, y)) + .05, rot, sc

    # ---- playground point at (-744, 558): a small set on the grass by the footway
    for it in ("slide", "swing"):
        yield from put("furniture/" + it, -745 if it == "slide" else -742, 557 if it == "slide" else 560, 200)
    yield from put("furniture/bench_iron_flat", -748, 562, 20)

    # ---- monument: two benches and a bin facing the statue
    yield from put("furniture/bench", -632.5, 424.5, 300)
    yield from put("furniture/bench", -625.0, 418.0, 120)
    yield from put("furniture/bin_steel", -627.5, 424.0, 0)

    # ---- depot yard: containers, a cabinet, two yard lights
    yield from put("furniture/container", -755.5, 466.0, 130)
    yield from put("furniture/cabinet", -738.0, 454.0, 310, 1.2)
    yield from put("lights/lamp_conc", -749.0, 468.0, 0)
    yield from put("lights/lamp_conc", -757.5, 486.0, 0)

    # ---- courtyard by m145
    yield from put("furniture/bench", -740.0, 487.0, 250)
    yield from put("furniture/bin_steel", -746.0, 480.0, 0)
