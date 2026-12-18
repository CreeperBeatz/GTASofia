"""c-3_32 — Lyulin: the ЕПЖС slabs of бл. 809–816 (w317593997/132/047, w26672860,
w26666275, the shop strip w317593131) around the two school yards on the north
side, and what is left of the village west of 339-та: a few 1960–70s houses with
clothes lines in the yards between them.

What the modules leave empty here and this file adds: worn gravel paths from every
stair door and school gate out to the gate or the road, benches and bins under the
mapped trees, benches by the slab entrances, bike racks and bins at the school
doors, a bench at each playground edge, benches on the big recreation lawn between
809П and 810, and two clothes lines between the old houses.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- the worn path: a soft gravel strip on the open ground ----------------------
WALK_W, WALK_DZ, WALK_COL = 2.2, .08, "#e6dcc6"     # 2 cm above the grass drape (.06); soil reads brown, gravel vanished against the grass
OPEN = ("grass", "yard", "bare", "path_unpaved", "industrial")
NO_SEAT = ("building", "cut", "carriageway", "tram_bed", "water", "parking")
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "yard": .06, "bare": .06, "parking": .0}
CLOTH = ["#b4574e", "#d9d4c8", "#4e6d8c", "#c9b45a", "#7a9b6d", "#8c5f8a", "#d98f4e"]

# the slabs, the shop strip, the schools and the surviving old houses
SLABS = ("w317593997", "w317593132", "w317593047", "w26672860", "w26666275")
STRIP = "w317593131"
SCHOOLS = ("w26668136", "w26667960", "w1306515753")
OLD = ("w642878754", "w642878758", "w642878759", "w642878756", "w26670992",
       "w26649974", "w26672911", "w26672967")
# pairs of old houses with a yard between them: clothes lines
LINES = (("w642878759", "w642878758"), ("w642878756", "w26649974"), ("w26672967", "w26672911"))
PLAYGROUNDS = ("w1284714783", "w1284714784")
RECREATION = "w198451305"


# ---------------------------------------------------------------- helpers (copied, files stand alone)
def _near(cell, pad=25.0):
    cb = cell_box(cell).buffer(pad)
    return [b for b in D.buildings if b.poly().intersects(cb)]


def _open(S):
    gs = [S[c] for c in OPEN if c in S and not S[c].is_empty]
    return shapely.union_all(gs) if gs else None


def _cls(S, x, y):
    pt = Point(x, y)
    for k, g in S.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt):
            return k
    return None


def _z(S, x, y):
    return float(ground(x, y)) + DZ.get(_cls(S, x, y), .0)


def _blocked(x, y, near):
    """True where a person or a bench must not stand: traffic lane or inside a building."""
    if R.in_lane(x, y):
        return True
    for b in near:
        if b.poly().buffer(-.3).contains(Point(x, y)):
            return True
    return False


def _face(S, x, y, r):
    """rotation so the bench's +x points at the nearest paved area, else any direction"""
    gs = [S[k] for k in ("path_paved", "pavement", "playground") if k in S and not S[k].is_empty]
    if not gs:
        return r.uniform(0, 360)
    g = shapely.union_all(gs)
    q = nearest_points(Point(x, y), g)[1]
    if q.distance(Point(x, y)) > 30:
        return r.uniform(0, 360)
    return math.degrees(math.atan2(q.y - y, q.x - x))


def worn(m, S, near, pts, width=WALK_W, dz=WALK_DZ, color=WALK_COL):
    """A worn path people actually take: gravel strip on the open ground, off roads and buildings."""
    g = LineString(pts).buffer(width / 2, cap_style=1).intersection(_open(S))
    if g.is_empty:
        return
    for b in near:
        if g.is_empty:
            break
        bp = b.poly().buffer(.35)
        if bp.intersects(g):
            g = g.difference(bp)
    if g.geom_type not in ("Polygon", "MultiPolygon"):
        g = shapely.union_all([p for p in shapely.get_parts(g) if p.geom_type == "Polygon"])
    if not g.is_empty:
        m.drape("soil", g, dz, step=2, color=color)


def doors(b, want=2, minlen=8.0):
    """Door spots: midpoints of the long free edges, street side first. -> [(x, y, nx, ny)]"""
    ring, out = b["ring"], []
    for e in b["edges"]:
        if e["party"] >= .5 or e["len"] < minlen:
            continue
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        out.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, e["normal"][0], e["normal"][1],
                    e.get("road_dist") if e.get("road_dist") is not None else 99.0))
    out.sort(key=lambda t: t[4])
    return [(t[0], t[1], t[2], t[3]) for t in out[:want]]


def march(dx, dy, nx, ny, near, cb, maxlen=40.0, step=1.5):
    """Walk out from a door along the facade normal until road, neighbour or cell edge."""
    x0, y0, x1, y1 = cb.bounds
    pts = [(dx + nx * .5, dy + ny * .5)]
    t = .5
    while t < maxlen:
        t += step
        px, py = dx + nx * t, dy + ny * t
        if not (x0 + 1 < px < x1 - 1 and y0 + 1 < py < y1 - 1):
            break
        if R.in_lane(px, py, .25):
            break
        if any(b.poly().buffer(-.3).contains(Point(px, py)) for b in near):
            break
        pts.append((px, py))
    return pts if len(pts) >= 3 else None


def clothesline(m, S, near, A, B, r):
    """A line between two poles in the yard between two old houses, with a few cloths."""
    ca, cb_ = A.poly().centroid, B.poly().centroid
    poles = []
    for f in (.32, .68):
        px, py = ca.x + (cb_.x - ca.x) * f, ca.y + (cb_.y - ca.y) * f
        if R.in_lane(px, py, .3) or _cls(S, px, py) not in OPEN or \
           any(b.poly().buffer(-.2).contains(Point(px, py)) for b in near):
            return
        poles.append((px, py))
    seg = LineString(poles)
    if any(seg.intersects(b.poly().buffer(-.2)) for b in near):
        return
    za, zb = ground(*poles[0]), ground(*poles[1])
    for (px, py), zg in zip(poles, (za, zb)):
        m.tube("wood", [(px, py, zg), (px, py, zg + 2.05)], .05, 6, "#6f6046")
    top = [(poles[0][0], poles[0][1], za + 2.0), (poles[1][0], poles[1][1], zb + 2.0)]
    sag = .28
    line = [(top[0][0] + (top[1][0] - top[0][0]) * f,
             top[0][1] + (top[1][1] - top[0][1]) * f,
             top[0][2] + (top[1][2] - top[0][2]) * f - sag * math.sin(math.pi * f))
            for f in (0, .2, .4, .6, .8, 1.0)]
    m.tube("metal_dark", line, .022, 4, "#57534a")
    tx, ty = top[1][0] - top[0][0], top[1][1] - top[0][1]
    L = math.hypot(tx, ty) or 1
    tx, ty = tx / L, ty / L
    for k, f in enumerate((.22, .40, .58, .76)):
        x = top[0][0] + tx * L * f
        y = top[0][1] + ty * L * f
        z = top[0][2] + (top[1][2] - top[0][2]) * f - sag * math.sin(math.pi * f)
        w = .38 + .08 * ((k * 7) % 3)
        m.quad("fabric", (x - tx * w, y - ty * w, z), (x + tx * w, y + ty * w, z),
               (x + tx * w, y + ty * w, z - .82), (x - tx * w, y - ty * w, z - .82),
               CLOTH[(k + int(f * 10)) % len(CLOTH)])


# ---------------------------------------------------------------- the ground details
def build(cell, m, lod):
    S = surfaces(cell)
    near = _near(cell)
    cb = cell_box(cell)
    if lod > 1:
        return
    for bid in SLABS:
        b = D.by_id[bid]
        for dx, dy, nx, ny in doors(b, 2, 8.0):
            pts = march(dx, dy, nx, ny, near, cb, 42.0)
            if pts:
                worn(m, S, near, pts)
    for bid in (STRIP,) + SCHOOLS:
        b = D.by_id[bid]
        for dx, dy, nx, ny in doors(b, 2, 6.0):
            pts = march(dx, dy, nx, ny, near, cb, 30.0)
            if pts:
                worn(m, S, near, pts)
    for bid in OLD:
        b = D.by_id[bid]
        ds = doors(b, 1, 5.0)
        if not ds:
            continue
        dx, dy, nx, ny = ds[0]
        pts = march(dx, dy, nx, ny, near, cb, 26.0)
        if pts:
            worn(m, S, near, pts, width=1.5)
    # clothes lines between the old houses
    r = rng(cell, "line")
    for ida, idb in LINES:
        clothesline(m, S, near, D.by_id[ida], D.by_id[idb], r)


# ---------------------------------------------------------------- the props
def place(cell):
    S = surfaces(cell)
    near = _near(cell)
    trees = [p for p in D.points["tree"] if p["cell"] == cell]
    ok = lambda x, y: (not _blocked(x, y, near)) and _cls(S, x, y) not in NO_SEAT

    # benches and bins under the mapped trees
    for p in trees:
        r = rng(p["x"], p["y"], "seat")
        if r.random() < .40:
            a = r.uniform(0, 6.283)
            d = 1.6 + r.uniform(0, .9)
            x, y = p["x"] + math.cos(a) * d, p["y"] + math.sin(a) * d
            if ok(x, y):
                yield "furniture/bench_iron", x, y, _z(S, x, y), _face(S, x, y, r), .92 + .16 * r.random()
        if r.random() < .25:
            a = r.uniform(0, 6.283)
            x, y = p["x"] + math.cos(a) * 1.2, p["y"] + math.sin(a) * 1.2
            if ok(x, y):
                yield "furniture/bin_steel", x, y, _z(S, x, y), r.uniform(0, 360), 1.0

    # a bench beside each slab entrance (not under a tree, not in the door's way)
    for bid in SLABS + (STRIP,):
        b = D.by_id[bid]
        r = rng(bid, "ent")
        for dx, dy, nx, ny in doors(b, 2, 8.0):
            tx, ty = -ny, nx
            s = 2.2 * (1 if r.random() < .5 else -1)
            x, y = dx + nx * 3.0 + tx * s, dy + ny * 3.0 + ty * s
            if not ok(x, y):
                continue
            if any((t["x"] - x) ** 2 + (t["y"] - y) ** 2 < 9 for t in trees):
                continue
            yield "furniture/bench_iron", x, y, _z(S, x, y), math.degrees(math.atan2(ny, nx)), 1.0

    # school gates: bike racks along the facade, bins, a bench
    for bid in SCHOOLS:
        b = D.by_id[bid]
        ds = [d for d in doors(b, 2, 8.0)
              if cb_ok(cell_box(cell), d)]
        if not ds:
            continue
        dx, dy, nx, ny = ds[0]
        tx, ty = -ny, nx
        rot = math.degrees(math.atan2(ny, nx))   # hoops along the facade, rack facing the street
        for s in (2.6, -2.6):
            x, y = dx + nx * 3.6 + tx * s, dy + ny * 3.6 + ty * s
            if ok(x, y):
                yield "furniture/bike_rack", x, y, _z(S, x, y), rot, 1.0
        for s in (1.5, -1.5):
            x, y = dx + nx * 2.6 + tx * s, dy + ny * 2.6 + ty * s
            if ok(x, y):
                yield "furniture/bin_steel", x, y, _z(S, x, y), rng(bid, s).uniform(0, 360), 1.0
        x, y = dx + nx * 5.5 + tx * 3.2, dy + ny * 5.5 + ty * 3.2
        if ok(x, y):
            yield "furniture/bench_iron", x, y, _z(S, x, y), math.degrees(math.atan2(ny, nx)), 1.0

    # a bench at each playground edge, looking at the swings
    for aid in PLAYGROUNDS:
        a = next((a for a in D.areas if a["id"] == aid), None)
        if not a:
            continue
        poly = Polygon(a["ring"], a.get("holes") or ())
        c = poly.centroid
        r = rng(aid, "edge")
        gs = [S[k] for k in ("path_paved", "pavement", "grass") if k in S and not S[k].is_empty]
        if not gs:
            continue
        g = shapely.union_all(gs).difference(poly.buffer(1.0))
        if g.is_empty:
            continue
        q = nearest_points(c, g)[1]
        vx, vy = q.x - c.x, q.y - c.y
        L = math.hypot(vx, vy) or 1
        rad = math.sqrt(poly.area) / 2 + 1.6
        x, y = c.x + vx / L * rad, c.y + vy / L * rad
        if ok(x, y):
            yield "furniture/bench_iron", x, y, float(ground(x, y)) + .06, \
                math.degrees(math.atan2(-vy, -vx)), 1.0

    # benches on the big recreation lawn between 809П and 810
    a = next((a for a in D.areas if a["id"] == RECREATION), None)
    if a:
        poly = Polygon(a["ring"], a.get("holes") or ())
        r = rng(RECREATION, "seat")
        x0, y0, x1, y1 = poly.bounds
        put = 0
        for _ in range(300):
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if not poly.buffer(-3).contains(Point(x, y)) or not ok(x, y):
                continue
            if any(b.poly().buffer(-2).contains(Point(x, y)) for b in near):
                continue
            yield "furniture/bench_iron", x, y, _z(S, x, y), r.uniform(0, 360), 1.0
            put += 1
            if put == 2:
                break
        if put and ok(x, y + 1.4) and poly.buffer(-2).contains(Point(x, y + 1.4)):
            yield "furniture/bin_steel", x, y + 1.4, _z(S, x, y + 1.4), r.uniform(0, 360), 1.0


def cb_ok(cb, d):
    """a door spot inside the cell (with a metre to spare)"""
    x0, y0, x1, y1 = cb.bounds
    return x0 + 1 < d[0] < x1 - 1 and y0 + 1 < d[1] < y1 - 1