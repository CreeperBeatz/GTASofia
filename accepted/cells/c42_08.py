"""c42_08 - Иван Димитров-Куклата: the library-university faculty (6 storeys) with its
forecourt, the big parking by the bus stop "Автостанция Гео Милев", low industrial sheds,
garages and the small ТП substation. Slab forecourt at the faculty door, soil beds with
shrubs along the facade, worn dirt at the sheds, gravel around the waste corner.
Props: benches, bins, bike racks, containers + bags, bollard row, postbox-ish cabinet.
Standalone file: helpers are copied here on purpose."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import rng, ground
from ks.data import D, surfaces
from ks import roads as RO

CELL = "c42_08"
SLAB = "#c3bdac"
SOIL = "#7d6a50"
GRAVEL = "#b0a795"
DOOR = (6662.4, 51.9, 0.86, -0.51)          # faculty main door + outward normal


def _excl():
    bx = sbox(*D.cells[CELL]["bounds"]).buffer(30)
    parts = [b.poly() for b in D.buildings if b.poly().intersects(bx)]
    s = surfaces(CELL)
    for cls in ("carriageway", "path_paved", "tram_bed", "water", "steps",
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


def build(cell, m, lod):
    if lod: return
    excl = _excl()
    r = rng(CELL, "c")
    x, y, nx, ny = DOOR
    # perpendicular for the forecourt width
    px, py = -ny, nx

    # slab forecourt in front of the faculty door: 16 m along the facade, 9 m deep
    a = (x + nx * 1.0 - px * 8, y + ny * 1.0 - py * 8)
    b = (x + nx * 1.0 + px * 8, y + ny * 1.0 + py * 8)
    c = (b[0] + nx * 9, b[1] + ny * 9)
    d = (a[0] + nx * 9, a[1] + ny * 9)
    g = Polygon([a, b, c, d]).difference(excl)
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > 2: m.drape("paving_slab", q, .15, 2, SLAB)

    # worn walk from the forecourt to the bus stop and the parking
    _ribbon(m, [(x + nx * 9, y + ny * 9), (6680, 44), (6700, 47), (6717, 56), (6719, 62)],
            2.0, "soil", .085, SOIL, excl, 4)
    _ribbon(m, [(6719, 62), (6730, 66), (6744, 70), (6752, 76)], 2.0,
            "soil", .085, SOIL, excl, 4)

    # soil beds with shrubs along the faculty facade (three plots)
    for t in (-6.0, -1.0, 4.5):
        bx, by = x + nx * 3.2 + px * t, y + ny * 3.2 + py * t
        bed = sbox(min(bx, bx + px * 3.4), min(by, by + py * 3.4),
                   max(bx, bx + px * 3.4), max(by, by + py * 3.4))
        bed = bed.difference(excl)
        for q in shapely.get_parts(bed):
            if q.geom_type == "Polygon" and q.area > 1.5: m.drape("soil", q, .10, 2, SOIL)

    # gravel apron at the waste corner behind the industrial sheds (6760, 135)
    gg = sbox(6752, 128, 6768, 141).difference(excl)
    for q in shapely.get_parts(gg):
        if q.geom_type == "Polygon" and q.area > 2: m.drape("gravel", q, .08, 2, GRAVEL)

    # worn dirt tracks at the low sheds west of the parking (6622, 73 / 6662, 170)
    _ribbon(m, [(6614, 66), (6620, 70), (6628, 74)], 1.8, "soil", .085, SOIL, excl, 4)
    _ribbon(m, [(6656, 164), (6662, 168), (6670, 170)], 1.8, "soil", .085, SOIL, excl, 4)
    # dry-grass shortcut from the bus stop to the faculty side door
    _ribbon(m, [(6716, 60), (6700, 54), (6684, 50), (6670, 50)], 2.2,
            "grass_dry", .075, "#b3a687", excl, 4)


def _z(x, y):
    s = surfaces(CELL)
    for cls, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13),
                    ("parking", .0), ("carriageway", .0), ("playground", .06),
                    ("tram_bed", .0)):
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

    # benches: forecourt (two, away from the auto-placed memorial at 6675.8,53.7),
    # one by the bus stop, one at the playground corner
    add("bench", 6657.5, 47.5, 130)
    add("bench_iron", 6668.5, 44.0, 320)
    add("bench_iron_flat", 6722.5, 61.5, 200)
    add("bench", 6794.0, 138.5, 90)
    # bins: faculty door, bus stop, parking, sheds
    add("bin_steel", 6660.0, 49.5)
    add("bin_stone", 6716.5, 61.0)
    add("bin_steel", 6748.0, 80.0)
    add("bin_steel", 6664.5, 166.0)
    # bike racks at the faculty
    add("bike_rack", 6659.0, 45.5, 130)
    add("bike_rack", 6661.5, 44.0, 130)
    # waste corner behind the sheds: containers + bags on the gravel
    add("container", 6756.0, 132.0, 0)
    add("container", 6758.4, 132.0, 0)
    add("container_green", 6761.0, 132.0, 0)
    add("trashbag", 6754.5, 133.5, 0, .9)
    add("trashbag", 6762.6, 133.2, 0, .8)
    # postbox by the bus stop, drinking fountain at the forecourt corner
    add("postbox", 6724.0, 63.0, 200)
    add("drinking_fountain", 6653.5, 50.0, 130)
    # bollard row: cars kept off the footway between parking and path
    for t in range(6):
        add("bollard", 6745.5 + t * 0.0, 56.0 + t * 6.0)
    # shrubs in the facade beds
    for bx, by in ((6664.9, 49.7), (6668.0, 47.6), (6672.6, 44.8)):
        if ok(bx, by): out.append(("trees/shrub", bx, by, ground(bx, by) + .06, 0, 1.0))
    return out