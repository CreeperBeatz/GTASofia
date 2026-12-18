"""c43_07 - Hristo Smirnenski south end: 1940-60s village houses along Владово/Спътник,
two 1962-63 brick blocks (Спътник 12, 592-ра 2А) and 2000s infill.
Worn dirt stubs from the old houses to the pavement, concrete aprons at the brick
blocks, dry-grass tracks where everyone walks, small garden beds.
Props: benches, bins, one container pair, info board, picnic table, trash bags.
Standalone file: helpers are copied here on purpose."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from shapely.geometry import MultiPoint
from ks import rng, ground
from ks.data import D, surfaces
from ks import roads as RO

CELL = "c43_07"
SOIL, SOIL_DARK = "#8f7a5e", "#7d6a50"          # worn village dirt, dry and dusty
DRY = "#b3a687"                                  # trampled dry grass
CONC = "#b6b2a6"

OLD_HOUSES = ["w1593589025", "w305853337", "m2682419908", "w305853318", "m2684619907",
              "m2687219914", "m2685919919", "w1593589026", "w305853339", "w305853341",
              "w305853320", "w305853333", "w305853321", "m2694119905"]
BRICK62 = ["w1184642444", "w427367204"]          # Спътник 12 (1962), 592-ра 2А (1963)


def _excl():
    """what my drapes must not cover: buildings, paved areas, lanes, tram, water"""
    bx = sbox(*D.cells[CELL]["bounds"]).buffer(30)
    parts = [b.poly() for b in D.buildings if b.poly().intersects(bx)]
    s = surfaces(CELL)
    for cls in ("carriageway", "pavement", "path_paved", "parking", "tram_bed",
                "water", "steps", "playground", "cycleway"):
        if s.get(cls) is not None: parts.append(s[cls])
    for r in RO.drivable():
        ln = RO.line(r)
        if ln.intersects(bx) and not r.get("tunnel") and not r.get("bridge"):
            parts.append(ln.buffer(r["width"] / 2 - .1, cap_style=2))
    return unary_union(parts)


def _clip(g):
    return g.intersection(sbox(*D.cells[CELL]["bounds"]).buffer(1.5))


def _ribbon(m, pts, w, mat, dz, tint, excl, step=2):
    g = _clip(LineString(pts).buffer(w / 2, cap_style=1, join_style=2).difference(excl))
    if g.is_empty: return
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > .5: m.drape(mat, q, dz, step, tint)


def _stub(m, bid, excl, w=1.7):
    """worn dirt from an old house to the nearest pavement: the yard track everyone walks"""
    b = D.by_id[bid]
    poly = Polygon([tuple(p[:2]) for p in b["ring"]])
    c = poly.centroid
    s = surfaces(CELL)
    walk = s.get("pavement")
    if walk is None: return
    pts, best = [], 1e9
    for q in (walk.intersection(sbox(*D.cells[CELL]["bounds"]).buffer(5)).geoms
              if walk.geom_type == "MultiPolygon" else [walk]):
        near = min(MultiPoint(q.exterior.coords).geoms, key=lambda p: p.distance(c))
        p, d = near, near.distance(c)
        if d < best: best, bp = d, p
    if best > 45: return
    r = rng(bid, "stub")
    _ribbon(m, [(c.x, c.y), (bp.x, bp.y)], w + r.uniform(-.3, .5), "soil", .085,
            SOIL if r.random() < .6 else SOIL_DARK, excl)


def build(cell, m, lod):
    if lod: return                                        # lod 1: nothing, detail only near
    excl = _excl()
    r = rng(CELL, "c")

    # dry-grass halos under the village tracks (drawn first, the dirt on top)
    s = surfaces(CELL)
    for bid in OLD_HOUSES:
        b = D.by_id[bid]
        poly = Polygon([tuple(p[:2]) for p in b["ring"]])
        g = _clip(poly.buffer(r.uniform(2.5, 4.5)).difference(excl))
        for q in shapely.get_parts(g):
            if q.geom_type == "Polygon" and q.area > 3:
                m.drape("grass_dry", q, .075, 4, DRY)

    # worn dirt stubs house -> pavement
    for bid in OLD_HOUSES:
        _stub(m, bid, excl)

    # one longer village lane along the house row on Владово / Спътник 10
    _ribbon(m, [(6812, -112), (6818, -95), (6824, -78), (6828, -55), (6833, -38),
                (6841, -22)], 2.2, "soil", .085, SOIL, excl, 4)
    _ribbon(m, [(6903, -52), (6915, -47), (6930, -42), (6945, -33), (6952, -28)],
            1.8, "soil", .085, SOIL_DARK, excl, 4)

    # concrete aprons + path to the street at the two 1962 brick blocks
    for bid in BRICK62:
        b = D.by_id[bid]
        poly = Polygon([tuple(p[:2]) for p in b["ring"]])
        g = _clip(poly.buffer(2.4, join_style=2).difference(excl))
        for q in shapely.get_parts(g):
            if q.geom_type == "Polygon" and q.area > 2: m.drape("concrete", q, .085, 2, CONC)

    # small garden beds beside a few old houses (soil, no fence: village plots are open)
    for bid, dx, dy in (("w305853320", -4, 5), ("w1593589026", 3, -6), ("w305853339", -5, -4),
                        ("w305853341", 4, 4), ("w305853337", 5, -4), ("w305853333", -4, 5)):
        b = D.by_id[bid]
        c = b["centre"]
        bed = sbox(c[0] + dx - 2.5, c[1] + dy - .9, c[0] + dx + 2.5, c[1] + dy + .9)
        bed = _clip(bed.difference(excl))
        for q in shapely.get_parts(bed):
            if q.geom_type == "Polygon" and q.area > 2: m.drape("soil", q, .10, 2, SOIL_DARK)


def _z(x, y):
    s = surfaces(CELL)
    for cls, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13),
                    ("parking", .0), ("carriageway", .0), ("playground", .06)):
        g = s.get(cls)
        if g is not None and shapely.contains(g, Point(x, y)): return ground(x, y) + dz
    return ground(x, y) + .06


def place(cell):
    out = []

    def ok(x, y):
        if RO.in_lane(x, y, .25): return False
        for b in D.buildings:
            if b["cell"] == CELL and shapely.contains(b.poly().buffer(-.3), Point(x, y)): return False
        return True

    def add(n, x, y, rot=0.0, sc=1.0):
        if not ok(x, y): return
        out.append(("furniture/" + n, x, y, _z(x, y), rot, sc))

    # benches: at the playground, by the Спътник 12 entrance, on the Владово lane
    add("bench", 6823.0, -127.0, 250)
    add("bench_iron", 6945.5, -82.6, 200)
    add("bench", 6830.5, -44.5, 20)
    add("bench_iron_flat", 6963.0, -115.5, 300)
    # bins
    add("bin_steel", 6944.0, -78.6)
    add("bin_stone", 6965.0, -114.0)
    add("bin_steel", 6827.5, -124.5)
    add("bin_steel", 6908.5, -47.5)
    # waste-collection corner: two grey containers + bags beside them
    add("container", 6878.0, -89.0, 115)
    add("container", 6880.2, -87.6, 115)
    add("trashbag", 6876.6, -90.6, 0, .9)
    add("trashbag", 6881.6, -89.9, 0, .8)
    add("container_green", 6949.5, -44.5, 25)
    add("trashbag", 6948.0, -46.0, 0, .85)
    # info board at the playground, picnic table in a garden gap
    add("info_board", 6812.5, -121.5, 70)
    add("picnic_table", 6833.5, -97.5, 15)
    return out