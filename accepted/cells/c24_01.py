"""c24_01 (Lozenets south-west, office district): the courtyard garden of the C-shaped office
at bucl. Vaptsarov 53B gets what the map shows but no ground module builds - a round fountain
on a paved plaza - plus worn paving strips where people actually walk (courtyard exit, the two
entrances with a shop front) and a bench by the tennis courts.

Everything stands on mapped open ground: paths are clipped to the free-ground polygon at build
time, the plaza disc to grass, so nothing lands on a lane, inside a building or off the cell.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import ground, rng, surfaces, cell_box, kit

# ---- the fountain plaza: mapped amenity=fountain ring, centre nudged 1 m east so the
# ---- whole disc stays inside the cell box
FC = (3006.0, -1271.1)
PLAZA_R = 7.6          # paved plaza, m
RIM_H = 0.60           # fountain rim height above the plaza
PATH_W = 1.1           # half width of a worn strip

# worn strips: courtyard exit to the south, the ribbon-office entrance on Prof. Mihail
# Andreev, and the shop front (Flowers & co) on the service road side
_PATHS = [[(3006.0, -1278.5), (3002.0, -1287.0), (2998.0, -1293.0), (2994.0, -1299.0)],
          [(3143.6, -1355.8), (3140.0, -1352.5), (3136.5, -1349.5)],
          [(3131.2, -1276.4), (3127.0, -1280.5), (3123.0, -1285.0)]]
_BEDS = [(3000.5, -1287.5, 15.0, 5.5, 2.2), (3011.5, -1286.5, -20.0, 4.5, 2.2)]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _free(cell):
    """ground a person may walk on: yard, grass, bare, paved, minus roads and buildings."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(("building", "cut", "carriageway", "tram_bed", "water", "pitch", "cycleway"))
    return U(("yard", "grass", "bare", "industrial", "pavement", "path_paved",
              "path_unpaved", "parking")).difference(blocked).intersection(cell_box(cell))


def _runs(free, pts, minlen=3.5):
    """the longest pieces of the polyline that stay on free ground (>= minlen metres)."""
    ls = shapely.LineString(pts).buffer(PATH_W, cap_style=2)
    out = []
    for g in _polys(ls.intersection(free)):
        if g.area < minlen * PATH_W * 1.2: continue
        x0, y0, x1, y1 = g.bounds
        if math.hypot(x1 - x0, y1 - y0) >= minlen: out.append(g)
    return out


def _disc(r, n=28):
    return Point(*FC).buffer(r, n)


def build(cell, m, lod):
    if lod > 1: return
    sf = surfaces(cell)
    g = sf.get("grass")
    box = cell_box(cell)
    shapely.prepare(box)

    # ---- paved plaza around the mapped fountain
    plaza = _disc(PLAZA_R).intersection(g if g is not None and not g.is_empty else shapely.Polygon()).intersection(box)
    m.drape("paving_slab", plaza, .15, 2.0 if lod == 0 else 8.0)

    # ---- the fountain itself: stone rim ring, water, a small pedestal bowl
    step = 24 if lod == 0 else 12
    ring = [(FC[0] + 3.0 * math.cos(2 * math.pi * k / step), FC[1] + 3.0 * math.sin(2 * math.pi * k / step)) for k in range(step)]
    hole = [(FC[0] + 2.4 * math.cos(2 * math.pi * k / step), FC[1] + 2.4 * math.sin(2 * math.pi * k / step)) for k in range(step)]
    zc = ground(*FC)
    m.prism("stone", ring, zc + .02, zc + RIM_H + .05, holes=[hole], color="#b7b3ab")
    m.polygon("water", [(FC[0] + 2.42 * math.cos(2 * math.pi * k / step), FC[1] + 2.42 * math.sin(2 * math.pi * k / step)) for k in range(step)],
              zc + .45, color="#4d7c94")
    if lod == 0:
        m.prism("stone", [(FC[0] + .26 * math.cos(2 * math.pi * k / 8), FC[1] + .26 * math.sin(2 * math.pi * k / 8)) for k in range(8)],
                zc + .40, zc + .95, color="#b0aca4")
        m.revolve("stone", [(0.0, .93), (.42, .97), (.47, 1.08), (.38, 1.12), (0.0, 1.06)],
                  (FC[0], FC[1], zc), 10, "#b7b3ab")
        m.polygon("water", [(FC[0] + .40 * math.cos(2 * math.pi * k / 10), FC[1] + .40 * math.sin(2 * math.pi * k / 10)) for k in range(10)],
                  zc + 1.04, color="#4d7c94")

    if lod > 0: return

    # ---- worn strips and flower beds in the courtyard and at the entrances
    free = _free(cell)
    for pts in _PATHS:
        for g2 in _runs(free, pts):
            m.drape("paving", g2.difference(plaza), .15, 2.0)
    r = rng(cell, "beds")
    for bx, by, ang, sx, sy in _BEDS:
        a = math.radians(ang)
        bed = shapely.box(bx - sx / 2, by - sy / 2, bx + sx / 2, by + sy / 2)
        bed = shapely.affinity.rotate(bed, ang, origin=(bx, by)).intersection(free)
        if bed.is_empty or bed.area < 4: continue
        m.drape("soil", bed, .09, 2.0)
        for _ in range(3):
            p = bed.representative_point()
            q = bed.intersection(sbox(p.x - 1.4, p.y - 1.0, p.x + 1.4, p.y + 1.0))
            if q.is_empty: continue
            pt = q.representative_point()
            kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .06),
                    rot=r.uniform(0, 360), scale=r.uniform(.45, .65))


def place(cell):
    """benches and bins around the fountain, a bench and bin by the tennis courts."""
    sf = surfaces(cell)
    def z(x, y, keys):
        for k in keys:
            g = sf.get(k)
            if g is not None and not g.is_empty and shapely.covers(g, Point(x, y)):
                return float(ground(x, y)) + {"pavement": .13, "path_paved": .13}.get(k, .06)
        return float(ground(x, y)) + .06
    out = []
    for th in (45, 135, 225, 315):                       # benches on the plaza, facing the fountain
        a = math.radians(th)
        x, y = FC[0] + 6.6 * math.cos(a), FC[1] + 6.6 * math.sin(a)
        out.append(("furniture/bench", x, y, float(ground(x, y)) + .15, th + 180, 1.0))
    for th in (0, 180):
        a = math.radians(th)
        x, y = FC[0] + 6.9 * math.cos(a), FC[1] + 6.9 * math.sin(a)
        out.append(("furniture/bin_steel", x, y, float(ground(x, y)) + .15, 0, 1.0))
    out.append(("furniture/drinking_fountain", 3012.5, -1265.5, z(3012.5, -1265.5, ("grass",)), 200, 1.0))
    out.append(("furniture/bench", 3176.5, -1231.5, z(3176.5, -1231.5, ("grass",)), 90, 1.0))
    out.append(("furniture/bin_steel", 3178.5, -1233.5, z(3178.5, -1233.5, ("grass",)), 0, 1.0))
    return out