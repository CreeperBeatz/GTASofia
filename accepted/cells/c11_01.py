"""c11_01 (ж.к. Гоце Делчев, бл. 235 + ДГ №43 „Талант" + school): worn dirt
paths from the staircase entrances, a dirt playground pad south of blk 235,
benches and picnic tables in the yards."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, rng, ground, surfaces
from ks import roads as RO

CELL = "c11_01"


def _free(x, y, gap=.4):
    if RO.in_lane(x, y, gap): return False
    p = Point(x, y)
    for b in D.buildings:
        if b.poly().buffer(.2).contains(p): return False
    return True


def _z(x, y):
    sf = surfaces(CELL)
    for cls in ("pavement", "path_paved", "steps"):
        g = sf.get(cls)
        if g is not None and g.contains(Point(x, y)): return ground(x, y) + .13
    return ground(x, y) + .06


def _edge_pt(b, k, at, out=0.0):
    """point at distance `at` along ring edge k, pushed `out` m away from the centroid"""
    r = b["ring"]; p0, p1 = r[k], r[(k + 1) % len(r)]
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    x, y = p0[0] + (p1[0] - p0[0]) * at / L, p0[1] + (p1[1] - p0[1]) * at / L
    c = b.poly().centroid
    d = math.hypot(x - c.x, y - c.y)
    return x + (x - c.x) / d * out, y + (y - c.y) / d * out


def build(cell, m, lod):
    if cell != CELL: return
    box = shapely.box(*D.cells[CELL]["bounds"])

    def drape(mat, geom, dz):
        m.drape(mat, geom.intersection(box), dz, 4)
    # NOTE: grass is draped at dz .06, pavement at .13 -> worn patches live at .09
    # worn dirt strips from every staircase entrance of blk 235 towards the yard side
    blk = D.by_id["w203333239"]
    for e in blk.get("entrances") or []:
        x, y = _edge_pt(blk, e["edge"], e["at"], 2.6)
        drape("soil", LineString([(x - 1.2, y + 1.2), (x + 1.2, y - 1.2)]).buffer(1.3), .09)
    # worn path school -> the three sport pitches
    drape("soil", LineString([(432, -1256), (416, -1266), (405, -1272)]).buffer(1.5), .09)
    # worn pad and spur in the kindergarten yard
    for a in D.areas:
        if a["id"] == "w313401821":
            c = shapely.Polygon(a["ring"]).centroid
            drape("soil", Point(c.x - 8, c.y - 6).buffer(5.0), .09)
    # dirt playground pad at the mapped playground point, south of blk 235
    drape("soil", Point(503.6, -1395.0).buffer(4.5), .09)


def place(cell):
    if cell != CELL: return
    blk = D.by_id["w203333239"]
    r = rng(CELL, "yard")
    # playground set on the pad
    cx, cy = 503.6, -1395.0
    for nm, dx, dy in (("swing", 2.6, -1.2), ("slide", -2.8, 1.0), ("climbing_frame", .3, 2.6),
                       ("seesaw", 2.2, 2.2), ("spring_rider", -1.8, -2.2)):
        x, y = cx + dx, cy + dy
        if _free(x, y): yield "furniture/" + nm, x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0
    # benches along the yard side of blk 235 and by the pitches
    for t in (35, 75, 115, 150):
        x, y = _edge_pt(blk, 1, t, 3.0)
        if _free(x, y):
            c = blk.poly().centroid
            rot = math.degrees(math.atan2(y - c.y, x - c.x))
            yield "furniture/bench_iron", x, y, _z(x, y), rot, 1.0
    for x, y in ((410, -1259), (421, -1265), (432, -1271)):
        if _free(x, y): yield "furniture/bench", x, y, _z(x, y), r.uniform(0, 360), 1.0
    # kindergarten yard: benches and picnic tables in the free ground
    for x, y in ((552, -1302), (560, -1310), (545, -1315)):
        if _free(x, y): yield "furniture/picnic_table", x, y, _z(x, y), r.uniform(0, 180), 1.0
    for x, y in ((556, -1306), (549, -1309)):
        if _free(x, y): yield "furniture/bin_steel", x, y, _z(x, y), 0, 1.0