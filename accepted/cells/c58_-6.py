"""Cell c58_-6 (Druzhba southeast, vegetable-market fringe): a concrete loading apron
with oil stains along the south-west arm of the Тържище София wholesale warehouse, and
life in front of the 154 m shop row: parked cars on the paved path, bins with trash
bags at the shop doors, two street lamps, a container by the warehouse.  The big green
field stays a green field (it is one, mapped).  Nothing in the traffic lanes."""
import math
import shapely
from ks import ground, rng, roads, cell_box

APRON_Z = 0.13      # concrete apron above terrain, same as a pavement
STAIN_Z = 0.15

# south-west wall of the Тържище София АД warehouse (edge 3), the arm inside this cell
WH_P, WH_Q = (9967.50, -2634.20), (10042.50, -2669.20)
WH_N = (-0.42, -0.91)
WH_W = 2.4

# shop row front (edge 1 of w260266429): cars, bins and lamps on the paved path
ROW_P, ROW_Q = (9817.0, -2571.0), (9955.7, -2639.1)
ROW_N = (-0.44, -0.90)

STAIN = ("#8f8b83", "#9b968c", "#b3aea4")


def _angle(p, q):
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def _along(p, q, t, off, n):
    """point t along the wall, offset `off` metres to the outward normal n"""
    return (p[0] + (q[0] - p[0]) * t + n[0] * off,
            p[1] + (q[1] - p[1]) * t + n[1] * off)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "apron")
    lim = cell_box(cell).buffer(1.9)
    step = 4 if lod == 0 else 16
    n = WH_N
    g = shapely.Polygon([WH_P, WH_Q, (WH_Q[0] + n[0] * WH_W, WH_Q[1] + n[1] * WH_W),
                         (WH_P[0] + n[0] * WH_W, WH_P[1] + n[1] * WH_W)]).intersection(lim)
    if not g.is_empty:
        m.drape("concrete", g, APRON_Z, step, "#a9a59d")
        if lod == 0:
            for _ in range(3):                      # oil stains on the pour
                t = r.uniform(0.05, 0.5)             # keep to the part inside this cell
                cx, cy = _along(WH_P, WH_Q, t, r.uniform(0.4, WH_W - 0.4), WH_N)
                s = r.uniform(0.35, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        STAIN_Z, 2, r.choice(STAIN))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    a_row = _angle(ROW_P, ROW_Q)
    a_wh = _angle(WH_P, WH_Q)
    out = []
    # cars parked on the paved path in front of the shops (first bays, clear of the road)
    for t, car in ((0.12, "vehicles/hatch"), (0.34, "vehicles/punto"), (0.56, "vehicles/logan")):
        x, y = _along(ROW_P, ROW_Q, t, 3.0, ROW_N)
        out.append((car, x, y, a_row + 180, 0.13))
    # bins with trash bags at the shop doors, between the parked cars
    for t in (0.22, 0.45, 0.68):
        x, y = _along(ROW_P, ROW_Q, t, 1.7, ROW_N)
        out.append(("furniture/bin_steel", x, y, a_row, 0.13))
    for t in (0.24, 0.70):
        x, y = _along(ROW_P, ROW_Q, t, 2.1, ROW_N)
        out.append(("furniture/trashbag", x, y, a_row + r.uniform(0, 90), 0.13))
    # street lamps on the path, outside the lane buffer
    for t in (0.30, 0.62):
        x, y = _along(ROW_P, ROW_Q, t, 1.2, ROW_N)
        out.append(("lights/lamp_conc", x, y, 0, 0.13))
    # container + bin by the warehouse arm (service side, off the lane)
    x, y = _along(WH_P, WH_Q, 0.06, 1.5, WH_N)
    out.append(("furniture/container", x, y, a_wh + 90, 0.13))
    x, y = _along(WH_P, WH_Q, 0.16, 1.4, WH_N)
    out.append(("furniture/bin_steel", x, y, a_wh, 0.13))
    for n, x, y, rot, dz in out:
        if not n.startswith("vehicles/") and roads.in_lane(x, y, margin=0.3):
            continue
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-5, 5), 1.0