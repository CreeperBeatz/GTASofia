"""c07_14: Dobrotich street through the industrial belt - the big brick workshop of
"ОЦ Земляне", a 3-floor office on the corner, the Vládajska reka canal with two small
bridges, and a handful of old houses (1955, 2006) at the north-east edge.
Yard details: paved court by the office, gravel by the substation, a trodden bank
path along the river, gravel lanes between the old houses.
Props: lamps along Dobrotich, parked cars, poplars along the water, a bench by the bridge."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox, Polygon
from ks import D, ground, rng

CANAL = "w1356465345"
SUBST = "w134991989"          # ОЦ Земляне
OFFICE = "w312242784"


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
    water = _clip(_area(CANAL), cell, pad=0)
    # paved court in front of the office on Dobrotich
    court = _clip(Polygon(D.by_id[OFFICE].poly().buffer(6)), cell)
    court = court.difference(bld)
    if water is not None:
        court = court.difference(water.buffer(1))
    if not court.is_empty:
        m.drape("paving_slab", court, dz=.08, step=step)
    # gravel by the substation
    sub = _clip(_area(SUBST), cell)
    if sub is not None and not sub.is_empty:
        g = sub.difference(bld)
        if water is not None:
            g = g.difference(water)
        if not g.is_empty:
            m.drape("gravel", g, dz=.08, step=step)
    # trodden bank path along the Vládajska reka (both banks, off the water and bridges)
    riv = shapely.union_all([LineString([(-347.3, 1195.0), (-327.7, 1213.1), (-268.8, 1267.3), (-195.0, 1333.9)])])
    bank = riv.buffer(2.2, cap_style=2)
    if water is not None:
        bank = bank.difference(water.buffer(1.5))
    bank = _clip(bank, cell).difference(bld)
    if not bank.is_empty:
        m.drape("gravel", bank, dz=.07, step=step)
    # gravel lane between the old houses at the north-east
    lane = LineString([(-328, 1355), (-345, 1370), (-352, 1385), (-347, 1396)]).buffer(1.3, cap_style=2)
    lane = _clip(lane, cell).difference(bld)
    if not lane.is_empty:
        m.drape("gravel", lane, dz=.07, step=step)
    # yard in front of the big brick workshop
    yard = _clip(Polygon(D.by_id["w167324839"].poly().buffer(5)), cell).difference(bld)
    if water is not None:
        yard = yard.difference(water)
    if not yard.is_empty:
        m.drape("gravel", yard, dz=.07, step=step)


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

    # street lamps along Dobrotich, Shemnica and the workshop access
    for line in (LineString([(-239.7, 1346.7), (-246.1, 1353.5), (-272.1, 1381.1), (-279.1, 1388.5), (-292.2, 1403.0)]),
                 LineString([(-277.4, 1276.5), (-282.2, 1281.8), (-246.4, 1313.3), (-237.6, 1331.5), (-239.7, 1346.7)]),
                 LineString([(-322.4, 1351.4), (-279.1, 1388.5), (-262.4, 1403.0)])):
        n = max(1, int(line.length / 32))
        for i in range(n + 1):
            s = min(line.length, 6 + i * line.length / max(1, n))
            p, q = line.interpolate(s), line.interpolate(min(line.length, s + 2))
            dx, dy = q.x - p.x, q.y - p.y
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L * 2.7, dx / L * 2.7
            lamp(p.x + nx, p.y + ny, math.degrees(math.atan2(-ny, -nx)))
    # (parked vehicles are not placed: the shared vehicles module renders broken props)
    # poplars and willows along the river, shrubs by the houses
    for x, y, k in ((-300, 1244, "trees/poplar"), (-286, 1252, "trees/willow"), (-272, 1263, "trees/poplar"),
                    (-258, 1276, "trees/poplar"), (-246, 1288, "trees/shrub"),
                    (-330, 1362, "trees/shrub"), (-340, 1379, "trees/fruit"), (-354, 1392, "trees/shrub_b"),
                    (-322, 1350, "trees/ash")):
        if free(x, y, .5) and not R.in_lane(x, y):
            out.append((k, x, y, ground(x, y), r.uniform(0, 360), r.uniform(.85, 1.15)))
    # bench and bin where the path meets the little bridge over the river
    for x, y, k, rot in ((-274.5, 1262.5, "furniture/bench_iron", -135), (-271, 1259, "furniture/bin_steel", 0)):
        if free(x, y, .4) and not R.in_lane(x, y):
            out.append((k, x, y, ground(x, y), rot, 1.0))
    # picnic table in the yard by the workshop
    if free(-330, 1330, .5) and not R.in_lane(-330, 1330):
        out.append(("furniture/picnic_table", -330, 1330, ground(-330, 1330), 20, 1.0))
    return out