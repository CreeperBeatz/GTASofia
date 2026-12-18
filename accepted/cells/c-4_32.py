"""c-4_32 — the west end of the quarter: бл. 820 (w26666166 + w26666279, 1980)
and бл. 821Б (w197402895) on 380-та / Гоце Делчев, the 2007–2010 apartment
blocks along 3004-та / 3005-та, the church "Дом на радост" (w197402896) on
Гоце Делчев, the two garage rows (w198680591 on Преполац, w26672105 on
3005-та) with the old houses squeezed between them, and the last of the
village at 339-та / 340-та (the 1960 house w26672352 and its neighbours).

What the modules leave empty here and this file adds: worn gravel paths from
the slab stair doors, the church gate and the old houses to the road; gravel
aprons in front of both garage rows; a small paved terrace with two picnic
tables and two parasols behind the café on 3005-та; clothes lines in the
village yards; two low post-and-wire garden fences; benches and bins under
the mapped trees and by the slab entrances.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- constants -----------------------------------------------------------------
WALK_W, WALK_DZ, WALK_COL = 2.2, .08, "#e6dcc6"     # 2 cm above the grass drape (.06); soil reads brown, gravel vanished against the grass
APRON_DZ, APRON_COL = .07, "#c2bbaa"
TERR_DZ, TERR_COL = .12, "#b6ae9e"
OPEN = ("grass", "yard", "bare", "path_unpaved", "industrial")
NO_SEAT = ("building", "cut", "carriageway", "tram_bed", "water", "parking")
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "yard": .06, "bare": .06, "parking": .0}
CLOTH = ["#b4574e", "#d9d4c8", "#4e6d8c", "#c9b45a", "#7a9b6d", "#8c5f8a", "#d98f4e"]

SLABS = ("w26666166", "w26666279", "w197402895", "w193547817", "w198680542")
CHURCH = "w197402896"
OLD = ("w26672352", "w26669054", "w26650208", "w26671487", "w26669476",
       "w26671105", "w26672650", "w26670913")
GARAGES = ("w198680591", "w26672105")
LINES = (("w26671105", "w26672650"), ("w26669054", "w26671487"), ("w26669476", "w26671487"))
CAFE = "w198680759"
# garden fences: (house, facade edge midpoint, outward normal, offset, length)
FENCES = (("w26672352", (-2415.1, 4949.4), (.74, -.68), 5.5, 13.0),
          ("w26669054", (-2472.6, 4847.3), (-.68, -.73), 4.5, 11.0))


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
    if R.in_lane(x, y):
        return True
    for b in near:
        if b.poly().buffer(-.3).contains(Point(x, y)):
            return True
    return False


def _face(S, x, y, r):
    gs = [S[k] for k in ("path_paved", "pavement", "playground") if k in S and not S[k].is_empty]
    if not gs:
        return r.uniform(0, 360)
    g = shapely.union_all(gs)
    q = nearest_points(Point(x, y), g)[1]
    if q.distance(Point(x, y)) > 30:
        return r.uniform(0, 360)
    return math.degrees(math.atan2(q.y - y, q.x - x))


def worn(m, S, near, pts, width=WALK_W, dz=WALK_DZ, color=WALK_COL):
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
    ring, out = b["ring"], []
    for e in b["edges"]:
        if e["party"] >= .5 or e["len"] < minlen:
            continue
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        out.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, e["normal"][0], e["normal"][1],
                    e.get("road_dist") if e.get("road_dist") is not None else 99.0, e))
    out.sort(key=lambda t: t[4])
    return [(t[0], t[1], t[2], t[3]) for t in out[:want]]


def door_edges(b, minlen=6.0):
    """like doors() but keeps the edge record (for the garage aprons)"""
    ring, out = b["ring"], []
    for e in b["edges"]:
        if e["party"] >= .5 or e["len"] < minlen:
            continue
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        out.append((e, p, q))
    out.sort(key=lambda t: -(t[0]["len"]))
    return out


def march(dx, dy, nx, ny, near, cb, maxlen=40.0, step=1.5):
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


def apron(m, S, near, e, p, q, depth=3.4):
    """gravel in front of a garage row: the strip between the facade and 3.4 m out"""
    nx, ny = e["normal"]
    poly = Polygon([p, q, (q[0] + nx * depth, q[1] + ny * depth), (p[0] + nx * depth, p[1] + ny * depth)])
    g = poly.intersection(_open(S))
    if g.is_empty:
        return
    for b in near:
        bp = b.poly().buffer(.35)
        if bp.intersects(g):
            g = g.difference(bp)
    if g.geom_type not in ("Polygon", "MultiPolygon"):
        g = shapely.union_all([x for x in shapely.get_parts(g) if x.geom_type == "Polygon"])
    if not g.is_empty:
        m.drape("gravel", g, APRON_DZ, step=2, color=APRON_COL)


def clothesline(m, S, near, A, B, r):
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


def wire_fence(m, S, near, base, tdir, length=12.0, posts=6):
    """low village garden fence: wooden posts, two wires"""
    ps = []
    for i in range(posts):
        f = i / (posts - 1) - .5
        px, py = base[0] + tdir[0] * length * f, base[1] + tdir[1] * length * f
        if R.in_lane(px, py, .2) or _cls(S, px, py) in NO_SEAT + ("pavement", "path_paved") or \
           any(b.poly().buffer(-.2).contains(Point(px, py)) for b in near):
            return
        ps.append((px, py, float(ground(px, py))))
    for px, py, zg in ps:
        m.box("wood", (px, py, zg + .55), (.09, .09, 1.1), color="#7c6c50")
    for hz in (.55, .95):
        m.tube("metal_dark", [(px, py, zg + hz) for px, py, zg in ps], .02, 4, "#5c584e")


def parasol(m, x, y, color):
    zg = float(ground(x, y))
    m.tube("metal_dark", [(x, y, zg), (x, y, zg + 2.42)], .03, 6, "#5c5850")
    m.revolve("fabric", [(1.30, 1.98), (.05, 2.42)], (x, y, zg), 10, color)


def cafe_terrace(m, S, near):
    """the café's back yard on 3005-та: a small paved terrace, clear of roads and walls"""
    b = D.by_id[CAFE]
    # the rear door: the free edge farthest from any road
    rear = None
    ring = b["ring"]
    for e in sorted(b["edges"], key=lambda e: -(e.get("road_dist") or 0)):
        if e["party"] >= .5 or e["len"] < 6:
            continue
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        rear = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, e["normal"][0], e["normal"][1])
        break
    if not rear:
        return None
    dx, dy, nx, ny = rear
    tx, ty = -ny, nx
    corners = [(dx + nx * .4 + tx * s, dy + ny * .4 + ty * s) for s in (-2.6, 2.6)] + \
              [(dx + nx * 4.4 + tx * s, dy + ny * 4.4 + ty * s) for s in (2.6, -2.6)]
    g = Polygon(corners).intersection(_open(S))
    if g.is_empty:
        return None
    for b2 in near:
        bp = b2.poly().buffer(.35)
        if bp.intersects(g):
            g = g.difference(bp)
    if R.in_lane(dx + nx * 2.5, dy + ny * 2.5, .1):
        return None
    if g.geom_type not in ("Polygon", "MultiPolygon"):
        g = shapely.union_all([x for x in shapely.get_parts(g) if x.geom_type == "Polygon"])
    if not g.is_empty:
        m.drape("paving", g, TERR_DZ, step=2, color=TERR_COL)
    return (dx, dy, nx, ny, tx, ty)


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
    b = D.by_id[CHURCH]
    for dx, dy, nx, ny in doors(b, 1, 6.0):
        pts = march(dx, dy, nx, ny, near, cb, 30.0)
        if pts:
            worn(m, S, near, pts)
    for bid in OLD:
        b = D.by_id[bid]
        ds = doors(b, 1, 5.0)
        if not ds:
            continue
        dx, dy, nx, ny = ds[0]
        pts = march(dx, dy, nx, ny, near, cb, 24.0)
        if pts:
            worn(m, S, near, pts, width=1.5)
    # gravel aprons in front of the garage rows
    for bid in GARAGES:
        b = D.by_id[bid]
        es = door_edges(b, 6.0)
        if not es:
            continue
        e, p, q = max(es, key=lambda t: (t[0].get("road_dist") or 99) < 12 and t[0]["len"])
        if (e.get("road_dist") or 99) < 12:
            apron(m, S, near, e, p, q)
    # the café terrace behind it, with two parasols
    terr = cafe_terrace(m, S, near)
    if terr and lod == 0:
        dx, dy, nx, ny, tx, ty = terr
        parasol(m, dx + nx * 2.6 + tx * 1.7, dy + ny * 2.6 + ty * 1.7, "#a8574a")
        parasol(m, dx + nx * 2.6 - tx * 1.7, dy + ny * 2.6 - ty * 1.7, "#d8d0ba")
    # clothes lines and garden fences in the village
    r = rng(cell, "line")
    for ida, idb in LINES:
        clothesline(m, S, near, D.by_id[ida], D.by_id[idb], r)
    for bid, base, nrm, off, length in FENCES:
        nx, ny = nrm
        bx, by = base[0] + nx * off, base[1] + ny * off
        wire_fence(m, S, near, (bx, by), (-ny, nx), length)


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

    # a bench beside each slab entrance
    for bid in SLABS:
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

    # two picnic tables on the café terrace
    b = D.by_id[CAFE]
    rear = None
    ring = b["ring"]
    for e in sorted(b["edges"], key=lambda e: -(e.get("road_dist") or 0)):
        if e["party"] >= .5 or e["len"] < 6:
            continue
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        rear = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, e["normal"][0], e["normal"][1])
        break
    if rear:
        dx, dy, nx, ny = rear
        tx, ty = -ny, nx
        if not R.in_lane(dx + nx * 2.5, dy + ny * 2.5, .1):
            for s in (1.6, -1.6):
                x, y = dx + nx * 2.5 + tx * s, dy + ny * 2.5 + ty * s
                if not _blocked(x, y, near):
                    yield "furniture/picnic_table", x, y, float(ground(x, y)) + TERR_DZ, \
                        math.degrees(math.atan2(ty, tx)), 1.0

    # the old men's bench by the 1960 house on 339-та
    b = D.by_id["w26672352"]
    ds = doors(b, 1, 5.0)
    if ds:
        dx, dy, nx, ny = ds[0]
        x, y = dx + nx * 3.2 + (-ny) * 2.0, dy + ny * 3.2 + nx * 2.0
        if ok(x, y):
            yield "furniture/bench_iron", x, y, _z(S, x, y), math.degrees(math.atan2(ny, nx)), 1.0