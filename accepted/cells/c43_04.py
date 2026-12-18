"""c43_04 — Sofia Tech One (r11749831) on the Посланик Джеймс Пардю side with
its two mapped entrances (edges 7 and 4), a row of village houses, two small
sheds and the 39x20 m hall w166110499.

What this file adds on top of the generic modules:
  * a paved entrance apron in front of both office entrances (the curtain-wall
    building otherwise stands in open grass),
  * a gravel cover over the yard so the service side is not raw dirt,
  * props: limes along the office frontages, benches and bins at the entrances,
    cars in the mapped parking bay south of the office, one chestnut by the
    small garden.

Nothing stands in a traffic lane; heights from ground(); shapes clipped to the
cell box.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c43_04"
BOX = cell_box(CELL)
OFFICE = "r11749831"

PAV_DZ = 0.16
GRAV_DZ = 0.10
APRON_N0, APRON_N1 = 0.35, 5.0
TREE_N = 6.5
PARK_CARS = ((6887.0, -802.0, 27), (6894.0, -795.0, 27), (6901.0, -788.0, 27), (6891.5, -793.0, 27))


def _apron_frames():
    """office wall records + unit vectors for the two entrance edges."""
    b = D.by_id[OFFICE]
    out = []
    for ei in (7, 4):
        e = next(e for e in b["edges"] if e["i"] == ei)
        p, q = b["ring"][ei], b["ring"][(ei + 1) % len(b["ring"])]
        L = math.dist(p, q)
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        out.append((p, L, dx, dy, dy, -dx))
    return out


def build(cell, m, lod):
    for p, L, dx, dy, nx, ny in _apron_frames():
        apron = Polygon([
            (p[0] + 2.0 * dx + APRON_N0 * nx, p[1] + 2.0 * dy + APRON_N0 * ny),
            (p[0] + L - 2.0 * dx + APRON_N0 * nx, p[1] + L - 2.0 * dy + APRON_N0 * ny),
            (p[0] + L - 2.0 * dx + APRON_N1 * nx, p[1] + L - 2.0 * dy + APRON_N1 * ny),
            (p[0] + 2.0 * dx + APRON_N1 * nx, p[1] + 2.0 * dy + APRON_N1 * ny)])
        apron = apron.intersection(BOX)
        if lod >= 2:
            m.drape("flat", apron, dz=PAV_DZ, step=6.0, color="#b6b0a5")
            continue
        m.drape("paving_slab", apron, dz=PAV_DZ, step=4.0 if lod == 0 else 8.0)
    if lod >= 2:
        return
    yard = surfaces(cell).get("yard")
    if yard is not None:
        m.drape("gravel", yard, dz=GRAV_DZ, step=4.0 if lod == 0 else 8.0)


def place(cell):
    r = rng(CELL, "props")
    out = []

    def emit(name, x, y, rot, sc=1.0, dz=0.02):
        if not BOX.buffer(-1.0).contains(Point(x, y)):
            return
        if R.in_lane(x, y, 0.3):
            return
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + dz, 2),
                    round(rot, 1), round(sc, 3)))

    for p, L, dx, dy, nx, ny in _apron_frames():
        rot_face = math.degrees(math.atan2(ny, nx))
        for uu in (3.5, 7.5, 11.5, 15.5, 19.0):
            if uu > L - 1.5:
                continue
            emit("trees/lime", p[0] + uu * dx + TREE_N * nx, p[1] + uu * dy + TREE_N * ny,
                 r.uniform(0, 360), r.uniform(.9, 1.15))
        for uu in (6.0, 14.0):
            emit("furniture/bench", p[0] + uu * dx + 3.2 * nx, p[1] + uu * dy + 3.2 * ny,
                 rot_face, dz=PAV_DZ)
        emit("furniture/bin_steel", p[0] + 10.0 * dx + 4.6 * nx, p[1] + 10.0 * dy + 4.6 * ny, 0, dz=PAV_DZ)
    # cars in the mapped parking bay
    for x, y, rot in PARK_CARS:
        emit(r.choice(["vehicles/punto", "vehicles/logan", "vehicles/hatch", "vehicles/compact",
                       "vehicles/saloon"]), x, y, rot + r.uniform(-4, 4), dz=0.0)
    # one chestnut by the small leisure=garden south-east of the office
    emit("trees/chestnut", 6904.0, -782.0, r.uniform(0, 360), 1.1)
    emit("furniture/bench_iron", 6901.0, -779.0, 200)
    return out