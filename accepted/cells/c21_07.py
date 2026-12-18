"""Cell c21_07 — Lozenets Centre east: the hospital corner, the Цветна градина / Димитър
Хаджикоцев apartment rows, the Бреза / Зорница detached-house lane and the garage + carport
service yard in the south-west.

Hand-made details on top of the generic ground/props:
  * worn dirt paths from every block door to the pavement and from the waste containers to
    the nearest pavement (the cell has no mapped footways of its own);
  * clothes lines with laundry in three courtyards;
  * low plank-and-wire garden fences around three detached houses on the house lane;
  * a gravel apron in front of the garage row;
  * place(): benches (the cell has none mapped), two bike racks, two street cabinets and a
    post box by the hospital.
Nothing stands in a traffic lane or inside a building; dirt lines ride 1.5 cm above the grass."""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads

SOIL_DZ = .075
_BX = None                                           # cell bounds, set by build(); march stays inside
ORDER = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "parking",
         "pitch", "playground", "wood", "grass", "yard")
GOAL = ("pavement", "path_paved", "path_unpaved", "yard")
STOP = ("carriageway", "building", "parking", "pitch")
CLOTH = ["#cfc9bc", "#a8b8c4", "#c9a48b", "#8fa3b0", "#d6bfa0", "#b0645a", "#7d8d7a"]
WOOD = "#8a6e52"                                           # weathered brown planks (the wood texture alone is grey)


def _surfs(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ORDER:
        q = sf.get(k)
        if q is not None and not q.is_empty and q.covers(p):
            return k
    return None


def _norm(v):
    v = np.asarray(v, dtype=float)
    L = math.hypot(v[0], v[1])
    return v / L if L > 1e-9 else np.zeros(2)


def _worn(m, pts, w):
    """one worn dirt footway: slight wander, draped on the terrain"""
    pts = [tuple(p) for p in pts]
    if len(pts) > 2:
        out = [pts[0]]
        for i in range(1, len(pts) - 1):
            (ax, ay), (bx, by) = pts[i - 1], pts[i + 1]
            L = math.hypot(bx - ax, by - ay) or 1.0
            j = math.sin(i * 2.3 + pts[0][1]) * .22
            out.append((pts[i][0] - (by - ay) / L * j, pts[i][1] + (bx - ax) / L * j))
        out.append(pts[-1])
        pts = out
    m.ribbon("soil", pts, w, z=lambda xs, ys: ground(xs, ys) + SOIL_DZ)


def _march(sf, start, d, steps, goal=GOAL, stop=STOP):
    bx = _BX
    pts = [tuple(start)]
    for k in range(1, steps + 1):
        x, y = start[0] + d[0] * k, start[1] + d[1] * k
        if bx is not None and not (bx[0] + 1.5 < x < bx[2] - 1.5 and bx[1] + 1.5 < y < bx[3] - 1.5):
            break
        c = _cls(sf, x, y)
        if c in stop:
            break
        pts.append((x, y))
        if c in goal and k >= 2:
            break
    return pts


def _road_edge(b):
    """longest outer wall that faces a street: (p, q, outward normal, along-angle deg)"""
    cand = [e for e in b["edges"] if e.get("road") and e.get("party", 0) <= .5 and e["len"] > 4]
    if not cand:
        return None
    e = max(cand, key=lambda e: e["len"])
    R = b["ring"]
    p, q = np.asarray(R[e["i"]]), np.asarray(R[(e["i"] + 1) % len(R)])
    n = np.asarray(e["normal"], dtype=float)
    return p, q, n, math.degrees(math.atan2(e["normal"][1], e["normal"][0]))


def _door_paths(cell, m, sf, r):
    for b in D.in_cell("buildings", cell):
        if b["levels"] < 3:
            continue
        got = _road_edge(b)
        if got is None:
            continue
        p, q, n, _ = got
        t = r.uniform(.3, .7)
        pts = _march(sf, p + (q - p) * t + n * .45, n, 16)
        if len(pts) >= 3 and _cls(sf, *pts[-1]) in GOAL:
            _worn(m, pts, r.uniform(.9, 1.35))


def _bin_tracks(cell, m, sf, r):
    for p in D.points.get("waste_disposal", []):
        if p.get("cell") != cell:
            continue
        best, bd = None, 1e9
        for k in ("pavement", "path_paved", "path_unpaved", "parking"):
            q = sf.get(k)
            if q is None or q.is_empty:
                continue
            g = q if q.geom_type == "Polygon" else min(q.geoms, key=lambda g: g.exterior.distance(Point(p["x"], p["y"])))
            t = g.exterior.interpolate(g.exterior.project(Point(p["x"], p["y"])))
            if t.distance(Point(p["x"], p["y"])) < bd:
                best, bd = t, t.distance(Point(p["x"], p["y"]))
        if best is None or bd > 34:
            continue
        d = _norm(np.asarray(best.coords[0]) - np.asarray((p["x"], p["y"])))
        pts = _march(sf, (p["x"], p["y"]), d, int(bd) + 3)
        if len(pts) >= 2:
            _worn(m, pts, r.uniform(.7, 1.0))


def _clothesline(m, a, b, r):
    """two posts, a sagging line and a few pieces of laundry between them"""
    za, zb = ground(*a), ground(*b)
    H = 2.1
    for (x, y, z) in ((a[0], a[1], za), (b[0], b[1], zb)):
        m.tube("wood", [(x, y, z), (x, y, z + H)], .045, 5, color=WOOD)
    u = _norm(np.asarray(b) - np.asarray(a))
    L = math.dist(a, b)
    n = max(6, int(L / 1.2))
    line = []
    for k in range(n + 1):
        t = k / n
        line.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                     za + (zb - za) * t + H - .38 * math.sin(math.pi * t)))
    for i in range(n):
        m.tube("metal_dark", [line[i], line[i + 1]], .012, 3)
    for k in range(2, n - 1, max(2, n // 4)):                       # laundry hanging on the line
        if r.random() < .3:
            continue
        x, y, z = line[k]
        w = r.uniform(.6, .95)
        drop = r.uniform(.85, 1.25)
        sway = r.uniform(-.12, .12)
        m.quad("fabric", (x - u[0] * w / 2, y - u[1] * w / 2, z - .02),
               (x + u[0] * w / 2, y + u[1] * w / 2, z - .02),
               (x + u[0] * w / 2 + sway, y + u[1] * w / 2 + sway, z - drop),
               (x - u[0] * w / 2 + sway, y - u[1] * w / 2 + sway, z - drop),
               color=r.choice(CLOTH))


def _courtyards(cell, m, sf, r):
    """a clothes line in each of up to three quiet yard patches"""
    y = sf.get("yard")
    if y is None or y.is_empty:
        return
    lane = shapely.union_all([roads.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2)
                              for rd in roads.drivable() if not rd["tunnel"] and not rd["bridge"]])
    bx = D.cells[cell]["bounds"]
    allb = shapely.union_all([Polygon(b["ring"]).buffer(-.3) for b in D.buildings
                              if Polygon(b["ring"]).intersects(shapely.box(*bx).buffer(30))])
    parts = [g for g in getattr(y, "geoms", [y]) if g.area > 400 and lane.distance(g.centroid) > 16]
    r.shuffle(parts)
    for g in parts[:3]:
        mr = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:, :2]
        c = mr[:4].mean(0)
        e = np.diff(mr, axis=0)[:2]
        l = np.hypot(*e.T)
        k = int(l.argmax())
        pull = lambda p: next((c + (np.asarray(p) - c) * t for t in np.arange(1., .3, -.1)
                               if g.covers(Point(*(c + (np.asarray(p) - c) * t)))), None)
        a = pull(c + e[k] * .36)
        b = pull(c - e[k] * .36)
        if a is None or b is None or math.dist(a, b) < 6:
            continue
        if LineString([a, b]).intersects(allb) or allb.covers(Point(*a)) or allb.covers(Point(*b)):
            continue                                                 # a neighbour's wall is in the way
        _clothesline(m, (a[0], a[1]), (b[0], b[1]), r)


def _garden_fences(cell, m, sf, lane, r):
    """low plank fence with a wire line around the yards of small detached houses"""
    houses = [b for b in D.in_cell("buildings", cell)
              if b["levels"] <= 2 and b["area"] <= 160 and (b.get("tags") or {}).get("building") != "garages"]
    bx = D.cells[cell]["bounds"]
    inb = shapely.box(bx[0] + 1.5, bx[1] + 1.5, bx[2] - 1.5, bx[3] - 1.5)
    allb = shapely.union_all([Polygon(b["ring"]).buffer(-.3) for b in D.buildings
                              if Polygon(b["ring"]).intersects(shapely.box(*bx).buffer(30))])
    r.shuffle(houses)
    n = 0
    for b in houses:
        if n >= 3:
            break
        hp = Polygon(b["ring"])
        mr = hp.minimum_rotated_rectangle
        c = np.asarray(mr.centroid.coords[0])
        w, h = _mbr_wh(mr)
        sx, sy = (w + 9.0) / w, (h + 8.5) / h
        plot = affinity.scale(mr, sx, sy, origin=(c[0], c[1]))
        if not inb.covers(plot):
            continue
        if plot.intersection(lane).area > 4:
            continue
        if plot.difference(hp.buffer(.6)).intersection(allb).area > 12:      # neighbours in the way
            continue
        # gate: the plot point closest to the nearest road
        gate = None
        bd = 1e9
        ring = list(plot.exterior.coords)[:-1]
        for i in range(len(ring)):
            a = np.asarray(ring[i])
            for rd in roads.drivable():
                d = roads.line(rd).distance(Point(a))
                if d < bd:
                    bd, gate = d, a
        _fence(m, ring, gate, lane, allb)
        n += 1


def _mbr_wh(mr):
    co = np.asarray(mr.exterior.coords)[:, :2]
    e = np.diff(co, axis=0)[:2]
    l = np.hypot(*e.T)
    k = int(l.argmax())
    return l[k], l[1 - k]


def _fence(m, ring, gate, lane, hs):
    """wooden posts every ~2.8 m, two rails and one wire line; a gap at the gate"""
    for i in range(len(ring)):
        p, q = np.asarray(ring[i]), np.asarray(ring[(i + 1) % len(ring)])
        L = math.hypot(*(q - p))
        if L < .5:
            continue
        u = (q - p) / L
        ang = math.degrees(math.atan2(u[1], u[0]))
        nb = max(1, round(L / 2.8))
        for k in range(nb):
            a, b = p + u * L * k / nb, p + u * L * (k + 1) / nb
            mid = (a + b) / 2
            if gate is not None and np.hypot(*(mid - gate)) < 1.5:
                continue
            if any(lane.covers(Point(*z)) or hs.covers(Point(*z)) for z in (a, mid, b)):
                continue
            za, zb = ground(*a), ground(*b)
            m.box("wood", (a[0], a[1], za + .68), (.09, .09, 1.36), rot=ang, color=WOOD)
            for v in (.5, 1.0):
                m.box("wood", (mid[0], mid[1], (za + zb) / 2 + v), (L / nb + .06, .05, .11), rot=ang, color=WOOD)
            m.tube("metal_dark", [(a[0], a[1], za + 1.28), (b[0], b[1], zb + 1.28)], .012, 3)


def _garage_apron(cell, m, sf):
    """gravel in front of the garage row, clipped to the mapped yard"""
    b = D.by_id.get("w837909611")
    y = sf.get("yard")
    if b is None or y is None or y.is_empty:
        return
    got = _road_edge(b)
    if got is None:
        return
    p, q, n, _ = got
    strip = Polygon([p, q, q + n * 4.6, p + n * 4.6])
    apron = strip.intersection(y)
    if apron.is_empty or apron.area < 8:
        return
    m.drape("gravel", apron, dz=.085, step=2.0)


def build(cell, m, lod):
    if lod > 1:
        return
    global _BX
    _BX = D.cells[cell]["bounds"]
    sf = _surfs(cell)
    r = rng(cell, "detail")
    lane = shapely.union_all([roads.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2)
                              for rd in roads.drivable() if not rd["tunnel"] and not rd["bridge"]])
    _door_paths(cell, m, sf, r)
    _bin_tracks(cell, m, sf, r)
    _garage_apron(cell, m, sf)
    if lod == 0:                                                 # the tall details only up close
        _courtyards(cell, m, sf, r)
        _garden_fences(cell, m, sf, lane, r)


# ------------------------------------------------------------------ props
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "parking": .0,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "pitch": .0}


def _spot(sf, x, y, ok, margin=.45):
    if roads.in_lane(x, y, margin):
        return None
    c = _cls(sf, x, y)
    if c not in ok:
        return None
    return x, y, ground(x, y) + _DZ.get(c, .06), c


def _wall_spot(sf, b, t, ok=("pavement", "path_paved", "yard"), reach=12):
    """walk out from the road-facing wall of b at fraction t; first free spot on an allowed
    surface that is not in a lane -> (x, y, z, cls, wall angle) or None"""
    got = _road_edge(b)
    if got is None:
        return None
    p, q, n, ang = got
    start = p + (q - p) * t
    for k in np.arange(.8, reach, .4):
        s = start + n * k
        got2 = _spot(sf, s[0], s[1], ok, margin=.5)
        if got2 is not None:
            return got2[0], got2[1], got2[2], got2[3], ang
    return None


def _face_road(x, y):
    """compass angle (deg) from (x, y) towards the nearest drivable road centreline"""
    best, bd = None, 1e9
    for rd in roads.drivable():
        ln = roads.line(rd)
        d = ln.distance(Point(x, y))
        if d < bd:
            best, bd = ln, d
    if best is None:
        return 0.0
    t = best.interpolate(best.project(Point(x, y)))
    return math.degrees(math.atan2(t.y - y, t.x - x))


def place(cell):
    sf = _surfs(cell)
    # --- the hospital: two benches, a bike rack and a post box along its street wall
    b = D.by_id.get("w166218065")
    if b is not None:
        for t, nm in ((.3, "furniture/bench"), (.44, "furniture/bench")):
            got = _wall_spot(sf, b, t, ("pavement", "path_paved"))
            if got:
                yield nm, round(got[0], 2), round(got[1], 2), round(got[2], 2), round(_face_road(got[0], got[1]), 1), 1.0
        got = _wall_spot(sf, b, .58, ("pavement", "path_paved"))
        if got:
            yield "furniture/bike_rack", round(got[0], 2), round(got[1], 2), round(got[2], 2), round(got[4] + 90, 1), 1.0
        got = _wall_spot(sf, b, .14, ("pavement", "path_paved"))
        if got:
            yield "furniture/postbox", round(got[0], 2), round(got[1], 2), round(got[2], 2), round(got[4], 1), 1.0
    # --- one bench in front of each of the two big Цветна градина blocks
    for bid in ("w302058176", "w302056917"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        got = _wall_spot(sf, b, .5, ("pavement", "path_paved"))
        if got:
            yield "furniture/bench", round(got[0], 2), round(got[1], 2), round(got[2], 2), round(_face_road(got[0], got[1]), 1), 1.0
    # --- a bench by the memorial, facing it
    for p in [p for p in D.points.get("memorial", []) if p.get("cell") == cell][:1]:
        got = _spot(sf, p["x"] - 2.8, p["y"], ("yard", "grass", "pavement"))
        if got:
            yield "furniture/bench_iron", round(got[0], 2), round(got[1], 2), round(got[2], 2), round(_face_road(got[0], got[1]) + 180, 1), 1.0
    # --- a bike rack by the Nikolai Liliev block
    b = D.by_id.get("w166215021")
    if b is not None:
        got = _wall_spot(sf, b, .5, ("pavement", "path_paved"))
        if got:
            yield "furniture/bike_rack", round(got[0], 2), round(got[1], 2), round(got[2], 2), round(got[4] + 90, 1), 1.0
    # --- two street cabinets beside the garage service road
    for rd in roads.drivable():
        if rd["id"] != "w397716743":
            continue
        ln = roads.line(rd)
        A0, B0 = np.asarray(ln.coords[0]), np.asarray(ln.coords[-1])
        u = _norm(B0 - A0)
        nr = np.array([-u[1], u[0]])
        placed = 0
        for t, side in ((.28, 1), (.62, -1), (.45, 1), (.82, -1)):
            s = A0 + (B0 - A0) * t + nr * side * 3.2
            q = roads.push_out(s[0], s[1], 1.0)
            if q is None:
                continue
            got = _spot(sf, q[0], q[1], ("yard", "pavement", "path_paved", "grass"), margin=.8)
            if got is None:
                continue
            yield "furniture/cabinet", round(got[0], 2), round(got[1], 2), round(got[2], 2), round(_face_road(got[0], got[1]), 1), 1.0
            placed += 1
            if placed >= 2:
                break