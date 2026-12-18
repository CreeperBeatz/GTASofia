"""c06_14: the edge of the Lagera industrial belt - bus depot "Карат С", tram depot,
low sheds and two old 1930s houses at the north edge.
Yard details: worn dark asphalt inside the depot, gravel aprons round the sheds,
a trodden path to the houses. Props: parked buses and vans in the yard, street lamps,
poplars by the houses, bins and bollards at the depot gate."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox, Polygon
from ks import D, ground, rng

DEPOT = "w600875970"          # Автобусен гараж „Карат С“
GARAGE = "w312245598"         # the long garage hall
SHEDS = ("w312245596", "w312245605", "w392867970", "w312245606", "m8")


def _area(cid):
    for a in D.areas:
        if a["id"] == cid:
            return Polygon(a["ring"])
    return None


def _bld(cell):
    return shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])


def _clip(g, cell, pad=.5):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return g.intersection(sbox(x0 + pad, y0 + pad, x1 - pad, y1 - pad))


def build(cell, m, lod):
    step = 4 if lod == 0 else 8
    bld = _bld(cell).buffer(.4)
    depot = _clip(_area(DEPOT), cell)
    if depot is not None and not depot.is_empty:
        m.drape("asphalt_old", depot.difference(bld), dz=.08, step=step)
    # gravel aprons round the sheds, outside the depot asphalt
    box = sbox(*D.cells[cell]["bounds"])
    aprons = []
    for s in SHEDS:
        if s not in D.by_id:
            continue
        p = _clip(Polygon(D.by_id[s].poly().buffer(6)), cell)
        if not p.is_empty:
            aprons.append(p.difference(bld).difference(depot))
    apron = shapely.union_all(aprons)
    if not apron.is_empty:
        m.drape("gravel", apron, dz=.07, step=step)
    # trodden path from the depot gate to the two old houses at the north edge
    path = LineString([(-458, 1310), (-444, 1342), (-434, 1368), (-430, 1388)]).buffer(1.4, cap_style=2)
    path = _clip(path, cell).difference(bld)
    if not path.is_empty:
        m.drape("gravel", path, dz=.07, step=step)
    # small court between the two houses
    court = LineString([(-462, 1392), (-446, 1389), (-432, 1391)]).buffer(1.6, cap_style=2)
    court = _clip(court, cell).difference(bld)
    if not court.is_empty:
        m.drape("gravel", court, dz=.07, step=step)


def place(cell):
    from ks import roads as R
    bld = _bld(cell)
    r = rng(cell, "props")
    out = []

    def free(x, y, m=.5):
        return not bld.buffer(m).contains(Point(x, y))

    def lamp(x, y, ang):
        if not R.in_lane(x, y) and free(x, y, .3):
            out.append(("lights/lamp_steel", x, y, ground(x, y), ang, 1.0))

    # (parked vehicles are not placed: the shared vehicles module is mid-rework and its
    #  car/bus/van props currently render broken - floating roofs, sliver wheels)
    # street lamps along Мечка and the depot service roads
    for line in (LineString([(-420.3, 1360.4), (-397.5, 1382.5)]),
                 LineString([(-529.7, 1202.8), (-495.3, 1233.4), (-458.1, 1246.8)]),
                 LineString([(-527.5, 1294.8), (-529.1, 1265.5), (-560.7, 1237.4)])):
        n = max(1, int(line.length / 34))
        for i in range(n + 1):
            s = min(line.length, 8 + i * line.length / max(1, n))
            p, q = line.interpolate(s), line.interpolate(min(line.length, s + 2))
            dx, dy = q.x - p.x, q.y - p.y
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L * 2.6, dx / L * 2.6
            lamp(p.x + nx, p.y + ny, math.degrees(math.atan2(-ny, -nx)))
    # poplars, ash and shrubs by the old houses
    for x, y, k in ((-466, 1385, "trees/poplar"), (-458, 1399, "trees/poplar"), (-437, 1399, "trees/lime"),
                    (-428, 1385, "trees/shrub"), (-450, 1382, "trees/shrub_b"), (-470, 1396, "trees/ash")):
        if free(x, y, .5) and not R.in_lane(x, y):
            out.append((k, x, y, ground(x, y), r.uniform(0, 360), r.uniform(.85, 1.15)))
    # a lamp or two lighting the old houses' court
    for x, y in ((-446, 1386.5), (-456, 1393.5)):
        if free(x, y, .3) and not R.in_lane(x, y):
            out.append(("lights/lamp_steel", x, y, ground(x, y), 90, 1.0))
    # depot gate: bins, bollards, container
    for x, y in ((-456.5, 1308), (-455, 1306.5), (-458, 1310)):
        if free(x, y, .3):
            out.append(("furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0))
    for i in range(5):
        x, y = -460.5 + i * 1.6, 1300 + i * 1.4
        if free(x, y, .3) and not R.in_lane(x, y):
            out.append(("furniture/bollard", x, y, ground(x, y), 0, 1.0))
    if free(-508, 1290, .5):
        out.append(("furniture/container", -508, 1290, ground(-508, 1290), 32, 1.0))
    # bus shelter by the Мечка corner
    if free(-424, 1364, .5) and not R.in_lane(-424, 1364):
        out.append(("furniture/shelter", -424, 1364, ground(-424, 1364), -125, 1.0))
    return out