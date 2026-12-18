"""c48_-9 Mladost 1, north blocks: the courtyard life between the panel blocks.

What is here, and what it looks like (from the map + Mladost 1 stock):
  - worn soil desire lines, cut by feet from the staircase doors of the 1985
    panel blocks (w166111984 / w166111985) and the painted 8-floor pair
  - a small playground on the grass at the west: sand pit, swing, slide,
    climbing frame, seesaw, two benches at the edge
  - the yard of school 145 (U-shape): a paved court in the hole, a flagpole
    with the tricolour, benches along the inner facades, bikes at the gate
  - a concrete waste bay with two containers beside the recycling point
  - the underground garage entrance under blk.555: asphalt pad, low kerbs
    and a blue P sign facing the courtyard
Colours stay muted: soil is a dusty brown, sand pale, court a grey paving.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R
from signs import sign_uv

# surface heights above the raw terrain, metres (same table the props use)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}

PLAY = (7811.06, -3243.92)          # mapped playground point
RECYCLE = (7882.93, -3238.94)       # mapped recycling container point
GARAGE = (7896.72, -3336.18)        # mapped underground-garage entrance
SCHOOL = "r2965446"

PANELS = ("w166111984", "w166111985")        # 1985 blocks with mapped entrances
PAINTED = ("w531226947", "w414579452")       # joined 8-floor pair
MODERN = ("w166112009", "w223522292", "w223522357")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(x, y, sf):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _edge_pt(b, e, t):
    """point at fraction t along edge record e, plus its outward normal"""
    ring = b["ring"]
    p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t), (e["normal"][0], e["normal"][1])


def _free_edges(b):
    return [e for e in b["edges"] if e["party"] < .5]


def _anchor_edge(b):
    """the longest free, road-facing edge (the facade that meets the street)"""
    free = _free_edges(b)
    road = [e for e in free if e.get("road_dist", 99) < 30]
    return max(road or free, key=lambda e: e["len"]) if free else None


def _desire(p, n, sf, box, t0=.7, t1=6.5, step=.6):
    """feet-worn line outward from a door: stops at buildings, water, the lane, the cell edge"""
    pts = []
    t = t0
    while t <= t1:
        x, y = p[0] + n[0] * t, p[1] + n[1] * t
        c = _cls(sf, x, y)
        if c in ("building", "cut", "carriageway", "water", "tram_bed") or R.in_lane(x, y):
            break
        if not (box[0] + 1.5 < x < box[2] - 1.5 and box[1] + 1.5 < y < box[3] - 1.5):
            break
        pts.append((x, y))
        t += step
    return pts if len(pts) > 1 else None


def _rect(cx, cy, wx, wy, ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + u * ca - v * sa, cy + u * sa + v * ca)
            for u, v in ((-wx / 2, -wy / 2), (wx / 2, -wy / 2), (wx / 2, wy / 2), (-wx / 2, wy / 2))]


def build(cell, m, lod):
    if lod > 1:
        return
    sf = surfaces(cell)
    box = D.cells[cell]["bounds"]

    # ---- worn soil desire lines from the doors of the two 1985 blocks
    for bid in PANELS:
        b = D.by_id[bid]
        for e in b.get("entrances") or []:
            ring = b["ring"]
            p0, p1 = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
            t = e["at"] / max(1e-6, b["edges"][e["edge"]]["len"])
            p = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
            n = (b["edges"][e["edge"]]["normal"][0], b["edges"][e["edge"]]["normal"][1])
            pts = _desire(p, n, sf, box)
            if pts:
                m.ribbon("soil", pts, .95, lambda xs, ys: ground(xs, ys) + .085)
    # ---- ... and short worn lines in front of the painted pair and the moderns
    for bid in PAINTED + MODERN:
        b = D.by_id[bid]
        e = _anchor_edge(b)
        if e is None:
            continue
        for t in ((.35, .65) if e["len"] > 24 else (.5,)):
            p, n = _edge_pt(b, e, t)
            pts = _desire(p, n, sf, box, t0=.6, t1=4.5)
            if pts:
                m.ribbon("soil", pts, .85, lambda xs, ys: ground(xs, ys) + .085)

    # ---- school gate: a paved strip from the gate out to the street
    sch = D.by_id[SCHOOL]
    free = _free_edges(sch)
    if free:
        e = min(free, key=lambda e: e.get("road_dist", 99))
        g, n = _edge_pt(sch, e, .5)
        pts = []
        for t in (0.0, 1.5, 3.0, 4.5, 6.0):
            x, y = g[0] + n[0] * t, g[1] + n[1] * t
            if not (box[0] + 1.5 < x < box[2] - 1.5 and box[1] + 1.5 < y < box[3] - 1.5):
                break
            pts.append((x, y))
        if len(pts) > 1:
            m.ribbon("paving", pts, 2.4, lambda xs, ys: ground(xs, ys) + .13)

    # ---- playground: sand pit draped over the mapped playground surface
    m.drape("sand", Point(*PLAY).buffer(3.4, 16), .08, step=3)

    # ---- school yard: paved court inside the U, flagpole with the tricolour
    sch_ring = sch["holes"][0]
    court = Polygon(sch_ring).buffer(-1.1)
    m.drape("paving", court, .09, step=4)
    cx, cy = court.centroid.x, court.centroid.y
    z0 = float(ground(cx, cy)) + .09
    m.tube("metal", [(cx, cy, z0), (cx, cy, z0 + 8.5)], .06, 6, "#8a8f92")
    for mat, col, za, zb in (("flat", "#e8e6e0", 7.3, 8.2), ("flat", "#2f7d4f", 6.4, 7.3), ("flat", "#b03a30", 5.5, 6.4)):
        m.quad(mat, (cx + .05, cy - .7, z0 + za), (cx + .05, cy + .7, z0 + za), (cx + .05, cy + .7, z0 + zb), (cx + .05, cy - .7, z0 + zb), color=col)

    # ---- waste bay: concrete pad beside the recycling point
    wang = rng(RECYCLE, "bay").uniform(-.3, .3)
    m.drape("concrete", Polygon(_rect(RECYCLE[0] + 1.9, RECYCLE[1] - .4, 4.6, 2.6, wang)), .08, step=4)

    # ---- underground garage entrance under blk.555
    gx, gy = GARAGE
    m.drape("asphalt_old", Polygon(_rect(gx, gy, 4.2, 3.6)), .07, step=4)
    for sx in (-1.6, 1.6):   # 15 cm kerbs along the ramp: low enough to stay clear of the lane test
        m.drape("kerb", Polygon(_rect(gx + sx, gy - .3, .28, 3.0)), .15, step=4)
    sx, sy = gx, gy - 2.2    # P sign facing the courtyard, south of the ramp
    if not R.in_lane(sx, sy):
        zs = float(ground(sx, sy))
        m.tube("metal_dark", [(sx, sy, zs), (sx, sy, zs + 2.1)], .05, 6)
        m.quad("sign", (sx - .35, sy, zs + 1.45), (sx + .35, sy, zs + 1.45),
               (sx + .35, sy, zs + 2.15), (sx - .35, sy, zs + 2.15), uv=sign_uv("parking_p"))
    return


def place(cell):
    sf = surfaces(cell)

    def ok(x, y):
        return not R.in_lane(x, y, .25) and _cls(sf, x, y) not in ("building", "cut", "carriageway", "water")

    def face(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    # ---- playground equipment around the sand pit
    pz = float(ground(*PLAY)) + .08
    yield "furniture/swing", PLAY[0] + .9, PLAY[1] - .5, pz, 90, 1.0
    yield "furniture/slide", PLAY[0] - .9, PLAY[1] - .6, pz, 145, 1.0
    yield "furniture/climbing_frame", PLAY[0] - .5, PLAY[1] + .9, pz, 25, 1.0
    yield "furniture/seesaw", PLAY[0] + .5, PLAY[1] + 1.1, pz, -35, 1.0
    yield "furniture/bench", PLAY[0] - 2.6, PLAY[1] + .3, float(ground(PLAY[0] - 2.6, PLAY[1] + .3)) + .06, 5, 1.0
    yield "furniture/bench_iron", PLAY[0] + 2.5, PLAY[1] - 1.6, float(ground(PLAY[0] + 2.5, PLAY[1] - 1.6)) + .06, 190, 1.0

    # ---- school yard: benches along the inner facades, a bin and bikes in the court
    sch = D.by_id[SCHOOL]
    hole = Polygon(sch["holes"][0])
    cx, cy = hole.centroid.x, hole.centroid.y
    ring = sch["holes"][0]
    for i, frac in ((0, .3), (1, .5), (2, .7)):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % len(ring)]
        bx, by = x0 + (x1 - x0) * frac, y0 + (y1 - y0) * frac
        vx, vy = cx - bx, cy - by
        d = math.hypot(vx, vy) or 1.0
        bx, by = bx + vx / d * 1.6, by + vy / d * 1.6
        if ok(bx, by):
            yield ("furniture/bench_iron" if i == 1 else "furniture/bench"), bx, by, _z(bx, by, sf), face(bx, by, cx, cy), 1.0
    yield "furniture/bin_steel", cx + 2.2, cy - 2.2, _z(cx + 2.2, cy - 2.2, sf), 30, 1.0
    yield "furniture/bike_rack", cx - 3.0, cy + 1.0, _z(cx - 3.0, cy + 1.0, sf), 10, 1.0

    # ---- waste bay: two containers on the pad
    wang = rng(RECYCLE, "bay").uniform(-.3, .3)
    for i, col in enumerate(("furniture/container", "furniture/container_green")):
        x = RECYCLE[0] + 1.9 + (i - .5) * 1.9 * math.cos(wang)
        y = RECYCLE[1] - .4 + (i - .5) * 1.9 * math.sin(wang)
        if ok(x, y):
            yield col, x, y, float(ground(x, y)) + .08, math.degrees(wang), 1.0

    # ---- benches on the facades that meet the street; bins at the shops
    for bid in PANELS + PAINTED + MODERN:
        b = D.by_id[bid]
        e = _anchor_edge(b)
        if e is None:
            continue
        nrm = math.degrees(math.atan2(e["normal"][1], e["normal"][0]))
        for t in (.3, .7):
            p, n = _edge_pt(b, e, t)
            bx, by = p[0] + n[0] * 1.5, p[1] + n[1] * 1.5
            if ok(bx, by):
                yield "furniture/bench_iron", bx, by, _z(bx, by, sf), nrm, 1.0
        if bid in MODERN:
            p, n = _edge_pt(b, e, .5)
            bx, by = p[0] + n[0] * 1.6, p[1] + n[1] * 1.6
            if ok(bx, by):
                yield "furniture/bin_steel", bx, by, _z(bx, by, sf), nrm + 90, 1.0
    return