"""c43_08 - Hristo Smirnenski: the three panel blocks (бл.64 1963, бл.65 1980, бл.66 1982),
the 1961 brick seven-storey at Иван Димитров-Куклата, 2000s infill, and the Слатинска река
along the east edge. Paved entrance walks from every staircase door, a gravel bank path
by the water, dry-grass shortcuts across the estate yards.
Props: benches by doors and the river, bins, bike racks, containers, info board, bollards.
Standalone file: helpers are copied here on purpose."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import rng, ground
from ks.data import D, surfaces
from ks import roads as RO

CELL = "c43_08"
SLAB, SLAB_DARK = "#c3bdac", "#b2ab99"        # prefabricated walk slabs, dusty
GRAVEL = "#b0a795"
DRY = "#b3a687"

PANELS = {"w166205833": None, "w166205855": None, "w166205849": None}   # бл.64, 65, 66


def _doors(bid):
    """world (x, y, nx, ny) of every staircase door of a building"""
    b = D.by_id[bid]
    R = [tuple(p[:2]) for p in b["ring"]]
    poly = Polygon(R)
    c = poly.centroid
    out = []
    for e in b.get("entrances") or []:
        n = e["edge"]
        p0, p1 = R[n], R[(n + 1) % len(R)]
        L = math.dist(p0, p1)
        t = min(max(e.get("at", 0) / L, 0), 1)
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        nx, ny = (p1[1] - p0[1]) / L, -(p1[0] - p0[0]) / L
        if nx * (x - c.x) + ny * (y - c.y) < 0: nx, ny = -nx, -ny
        out.append((x, y, nx, ny))
    return out


def _excl():
    bx = sbox(*D.cells[CELL]["bounds"]).buffer(30)
    parts = [b.poly() for b in D.buildings if b.poly().intersects(bx)]
    s = surfaces(CELL)
    for cls in ("carriageway", "pavement", "parking", "tram_bed", "water", "steps",
                "playground", "cycleway"):
        if s.get(cls) is not None: parts.append(s[cls])
    for r in RO.drivable():
        ln = RO.line(r)
        if ln.intersects(bx) and not r.get("tunnel") and not r.get("bridge"):
            parts.append(ln.buffer(r["width"] / 2 - .1, cap_style=2))
    return unary_union(parts)


def _ribbon(m, pts, w, mat, dz, tint, excl, step=2):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=2).difference(excl)
    if g.is_empty: return
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > .5: m.drape(mat, q, dz, step, tint)


def _river_line():
    """the west bank of Слатинска река inside this cell, as a polyline"""
    s = surfaces(CELL)
    w = s.get("water")
    if w is None: return []
    cx = w.centroid.x
    pts = []
    for q in (w.geoms if w.geom_type == "MultiPolygon" else [w]):
        xs = [(x, y) for x, y in q.exterior.coords if x <= cx + 1]
        xs.sort(key=lambda p: p[1])
        pts.extend(xs)
    if len(pts) < 2: return []
    # keep only what is inside the cell box, pulled 2.5 m off the water
    line = LineString(pts).buffer(-2.5, join_style=2)
    if line.is_empty: return [(max(p[0] - 2.5, 6977), p[1]) for p in pts[::6]]
    return list(line.coords)


def build(cell, m, lod):
    if lod: return
    excl = _excl()
    r = rng(CELL, "c")
    s = surfaces(CELL)

    # paved entrance walks: from every staircase door out towards the yard, 10-14 m
    for bid in PANELS:
        for i, (x, y, nx, ny) in enumerate(_doors(bid)):
            L = r.uniform(9, 14)
            _ribbon(m, [(x + nx * 1.2, y + ny * 1.2), (x + nx * L, y + ny * L)],
                    2.0, "paving_slab", .09, SLAB if i % 2 else SLAB_DARK, excl)
    # a slab walk linking бл.66 doors to the бл.65 row, and along the brick 7-storey
    _ribbon(m, [(6824, 121), (6836, 116), (6848, 111), (6858, 106)], 2.4,
            "paving_slab", .09, SLAB, excl, 4)
    _ribbon(m, [(6806, 22), (6812, 18), (6818, 15)], 2.0, "paving_slab", .09, SLAB_DARK, excl, 4)

    # dry-grass shortcuts between the blocks (everyone cuts the corner)
    for a, bpt in (((6852, 132), (6874, 118)), ((6884, 96), (6902, 84)),
                   ((6918, 60), (6936, 44)), ((6860, 40), (6878, 28))):
        _ribbon(m, [a, bpt], r.uniform(1.6, 2.6), "grass_dry", .075, DRY, excl, 4)

    # gravel bank path along Слатинска река
    bank = _river_line()
    if len(bank) > 2:
        _ribbon(m, bank, 3.0, "gravel", .07, GRAVEL, excl, 4)
        # a couple of side turns from the estate towards the water
        _ribbon(m, [(6962, 60), bank[0]], 1.8, "gravel", .07, GRAVEL, excl, 4)
        _ribbon(m, [(6966, 128), bank[-1]], 1.8, "gravel", .07, GRAVEL, excl, 4)


def _z(x, y):
    s = surfaces(CELL)
    for cls, dz in (("pavement", .13), ("path_paved", .13), ("path_unpaved", .02),
                    ("steps", .13), ("parking", .0), ("carriageway", .0), ("playground", .06)):
        g = s.get(cls)
        if g is not None and shapely.contains(g, Point(x, y)): return ground(x, y) + dz
    return ground(x, y) + .06


def place(cell):
    out = []

    def ok(x, y):
        if RO.in_lane(x, y, .25): return False
        for b in D.buildings:
            if shapely.contains(b.poly().buffer(-.3), Point(x, y)): return False
        return True

    def add(n, x, y, rot=0.0, sc=1.0):
        if not ok(x, y): return
        out.append(("furniture/" + n, x, y, _z(x, y), rot, sc))

    # benches: by the бл.65 doors (west side), at the playground, two on the river path
    add("bench", 6881.5, 71.5, 250)
    add("bench_iron", 6889.0, 86.5, 250)
    add("bench", 6893.0, 105.0, 250)
    add("bench_iron_flat", 6804.5, 134.5, 90)
    add("bench", 6975.5, 62.0, 180)
    add("bench", 6977.0, 126.0, 180)
    # bins by the doors and the playground
    add("bin_steel", 6883.0, 68.5)
    add("bin_stone", 6895.0, 101.5)
    add("bin_steel", 6807.5, 136.0)
    add("bin_steel", 6974.0, 92.0)
    # bike racks at two staircases
    add("bike_rack", 6886.5, 74.0, 250)
    add("bike_rack", 6891.0, 88.0, 250)
    # waste corner behind бл.65, south end
    add("container", 6888.0, 60.0, 20)
    add("container", 6890.3, 60.9, 20)
    add("trashbag", 6886.4, 59.2, 0, .9)
    add("trashbag", 6891.8, 60.0, 0, .8)
    # info board by the бл.66 staircase, picnic tables facing the river
    add("info_board", 6822.5, 112.5, 250)
    add("picnic_table", 6974.5, 70.0, 90)
    add("picnic_table", 6976.0, 118.0, 90)
    # bollards: keep cars off the walk in front of бл.66 and the playground edge
    for x, y in ((6826.5, 122.5), (6829.5, 121.0), (6832.5, 119.5)):
        add("bollard", x, y)
    for x in (6801.5, 6804.5, 6807.5):
        add("bollard_stone", x, 155.5)
    return out