"""c44_04 — the garage co-op rows (7 utility sheds/halls) behind Посланик
Джеймс Пардю and the 1119 m2 retail hall w166110340 at the north end.

What this file adds on top of the generic modules:
  * a gravel working apron in front of every garage face towards the
    boulevard (the shutters otherwise open onto raw yard),
  * a paved sidewalk strip in front of the retail hall's shopfront,
  * props: two cars per garage apron, a waste container at each row end,
    bins, and a line of limes between the boulevard and the garages.

Nothing stands in a traffic lane; heights from ground(); shapes clipped to the
cell box.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c44_04"
BOX = cell_box(CELL)
GARAGES = ("w438467632", "w438467629", "w166110165", "w438467621",
           "w166110339", "w438467633", "w438467637")
RETAIL = "w166110340"

PAV_DZ = 0.16
GRAV_DZ = 0.12
APRON_N0, APRON_N1 = 0.3, 4.2
SW = (-0.7071, -0.7071)          # towards the boulevard
# centre line of Посланик Джеймс Пардю through this cell (SE -> NW)
BUL = [(7128.4, -833.9), (7111.9, -815.9), (7100.6, -803.7), (7091.0, -793.2),
       (7063.6, -763.5), (7035.3, -732.9), (7011.1, -706.6)]


def _garage_faces():
    """(p, L, dx, dy, nx, ny) for every long face of a garage towards the SW."""
    out = []
    for bid in GARAGES:
        b = D.by_id[bid]
        rg = b["ring"]
        for i, e in enumerate(b["edges"]):
            if e["party"] > 0.5 or e["len"] < 10:
                continue
            p, q = rg[i], rg[(i + 1) % len(rg)]
            L = math.dist(p, q)
            dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = dy, -dx
            if nx * SW[0] + ny * SW[1] > 0.7:
                out.append((p, L, dx, dy, nx, ny))
    return out


def _retail_face():
    b = D.by_id[RETAIL]
    p, q = b["ring"][3], b["ring"][0]
    L = math.dist(p, q)
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return p, L, dx, dy, dy, -dx


def build(cell, m, lod):
    step = 4.0 if lod == 0 else 8.0
    for p, L, dx, dy, nx, ny in _garage_faces():
        apron = Polygon([
            (p[0] + APRON_N0 * nx, p[1] + APRON_N0 * ny),
            (p[0] + L * dx + APRON_N0 * nx, p[1] + L * dy + APRON_N0 * ny),
            (p[0] + L * dx + APRON_N1 * nx, p[1] + L * dy + APRON_N1 * ny),
            (p[0] + APRON_N1 * nx, p[1] + APRON_N1 * ny)])
        apron = apron.intersection(BOX)
        m.drape("flat" if lod >= 2 else "gravel", apron, dz=GRAV_DZ if lod < 2 else 0.10,
                step=step, color="#b3a996" if lod >= 2 else None)
    p, L, dx, dy, nx, ny = _retail_face()
    walk = Polygon([
        (p[0] + 3.0 * dx + APRON_N0 * nx, p[1] + 3.0 * dy + APRON_N0 * ny),
        (p[0] + L - 3.0 * dx + APRON_N0 * nx, p[1] + L - 3.0 * dy + APRON_N0 * ny),
        (p[0] + L - 3.0 * dx + APRON_N1 * nx, p[1] + L - 3.0 * dy + APRON_N1 * ny),
        (p[0] + 3.0 * dx + APRON_N1 * nx, p[1] + 3.0 * dy + APRON_N1 * ny)])
    walk = walk.intersection(BOX)
    m.drape("flat" if lod >= 2 else "paving_slab", walk, dz=PAV_DZ, step=step,
            color="#b6b0a5" if lod >= 2 else None)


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

    for fi, (p, L, dx, dy, nx, ny) in enumerate(_garage_faces()):
        rot = math.degrees(math.atan2(dy, dx))
        for uu in (0.28 * L, 0.72 * L):
            emit(r.choice(["vehicles/logan", "vehicles/punto", "vehicles/hatch", "vehicles/wagon"]),
                 p[0] + uu * dx + 2.5 * nx, p[1] + uu * dy + 2.5 * ny, rot + r.uniform(-5, 5), dz=GRAV_DZ)
        emit("furniture/bin_steel", p[0] + 0.5 * L * dx + 3.6 * nx, p[1] + 0.5 * L * dy + 3.6 * ny, 0, dz=GRAV_DZ)
        if fi == 0:
            emit("furniture/container_green", p[0] + 0.9 * L * dx + 3.2 * nx,
                 p[1] + 0.9 * L * dy + 3.2 * ny, rot, dz=GRAV_DZ)
        if fi == 3:
            emit("furniture/container", p[0] + 0.1 * L * dx + 3.2 * nx,
                 p[1] + 0.1 * L * dy + 3.2 * ny, rot, dz=GRAV_DZ)
    # limes between boulevard and garages, NE side of the centre line
    bl = LineString(BUL)
    for t in (0.12, 0.30, 0.48, 0.66, 0.84):
        x, y = bl.interpolate(t, normalized=True).coords[0]
        # NE normal of the local segment
        i = min(len(BUL) - 2, max(0, int(t * (len(BUL) - 1))))
        ax, ay = BUL[i + 1][0] - BUL[i][0], BUL[i + 1][1] - BUL[i][1]
        la = math.hypot(ax, ay)
        nx, ny = ay / la, -ax / la
        if nx < 0:
            nx, ny = -nx, -ny
        emit("trees/lime", x + 9.0 * nx, y + 9.0 * ny, r.uniform(0, 360), r.uniform(.95, 1.2))
    return out