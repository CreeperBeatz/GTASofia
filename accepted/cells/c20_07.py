"""Cell c20_07 — the Lozenets Centre park west of бул. Арсеналски and the school yard behind it.

Hand-made details on top of the generic ground/props:
  * worn dirt desire lines: the two bench rows in the playground park get footways to the
    pavement and to each other, the school-yard dustbins get a track, and every apartment
    block on Църноок / бул. Арсеналски gets a short door-to-pavement path;
  * place(): two bike racks and a post box at the school gate side, two iron benches in the
    school yard by the mural wall.
Nothing here touches a traffic lane or stands inside a building; all dirt lines are draped
2 cm above the grass so nothing flickers."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads

SOIL_DZ = .075                                   # worn dirt rides 1.5 cm above the grass drape
_BX = None                                       # cell bounds, set by build(); march stays inside
ORDER = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "parking",
         "pitch", "playground", "wood", "grass", "yard")
GOAL = ("pavement", "path_paved", "path_unpaved", "yard")           # a door path ends on one of these
STOP = ("carriageway", "building", "parking", "pitch")      # ... and never crosses these


def _surfs(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    """surface class covering (x, y), None off the mapped areas"""
    p = Point(x, y)
    for k in ORDER:
        q = sf.get(k)
        if q is not None and not q.is_empty and q.covers(p):
            return k
    return None


def _worn(m, pts, w):
    """one worn dirt footway: slight wander, draped on the terrain"""
    pts = [tuple(p) for p in pts]
    if len(pts) > 2:
        out = [pts[0]]
        for i in range(1, len(pts) - 1):
            (ax, ay), (bx, by) = pts[i - 1], pts[i + 1]
            L = math.hypot(bx - ax, by - ay) or 1.0
            j = math.sin(i * 2.7 + pts[0][0]) * .22                  # deterministic wander
            out.append((pts[i][0] - (by - ay) / L * j, pts[i][1] + (bx - ax) / L * j))
        out.append(pts[-1])
        pts = out
    m.ribbon("soil", pts, w, z=lambda xs, ys: ground(xs, ys) + SOIL_DZ)


def _march(sf, start, d, steps, goal=GOAL, stop=STOP):
    """walk from start along unit d; stop at a stop class, end on a goal class"""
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


def _door_paths(cell, m, sf, r):
    """short worn path from the road-facing facade of every block to the pavement"""
    for b in D.in_cell("buildings", cell):
        if b["levels"] < 3:
            continue
        E = {e["i"]: e for e in b["edges"]}
        cand = [e for e in b["edges"] if e.get("road") and e.get("party", 0) <= .5 and e["len"] > 3]
        if not cand:
            continue
        e = max(cand, key=lambda e: e["len"])
        i = e["i"]
        p, q = np.asarray(b["ring"][i]), np.asarray(b["ring"][(i + 1) % len(b["ring"])])
        n = np.asarray(e["normal"], dtype=float)
        t = r.uniform(.3, .7)
        start = p + (q - p) * t + n * .45
        pts = _march(sf, start, n, 16)
        if len(pts) >= 3 and _cls(sf, *pts[-1]) in GOAL:
            _worn(m, pts, r.uniform(.9, 1.35))


def _ways(cell, m, sf, r):
    """park desire lines: each bench row gets a footway through it, extended to the nearest
    pavement at both ends, plus one track linking the two rows across the park"""
    B = [(p["x"], p["y"]) for p in D.points.get("bench", []) if p.get("cell") == cell]
    if len(B) < 2:
        return
    left, rows = list(B), []
    while left:                                                       # greedy clusters within 8 m
        c = [left.pop()]
        i = 0
        while i < len(left):
            if any(math.dist(p, q) < 8 for p in c for q in (left[i],)):
                c.append(left.pop(i))
            else:
                i += 1
        if len(c) >= 2:
            A = np.asarray(c)
            v = np.linalg.eigh(np.cov((A - A.mean(0)).T))[1][:, -1]   # long axis of the row
            row = [tuple(A[i]) for i in np.argsort((A - A.mean(0)) @ v)]
            rows.append((row[0], row[-1]))
    gs = [sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None and not sf[k].is_empty]
    pave = shapely.union_all(gs) if gs else None
    for a, b in rows:
        pts = []
        for end, other, head in ((a, b, True), (b, a, False)):
            d = _norm(np.asarray(end) - np.asarray(other))
            if pave is not None:                                      # bend toward the nearest pavement
                g0 = pave if pave.geom_type == "Polygon" else min(pave.geoms, key=lambda g: g.exterior.distance(Point(end)))
                near = g0.exterior.interpolate(g0.exterior.project(Point(end)))
                dd = _norm(np.asarray(near.coords[0]) - np.asarray(end))
                if dd @ d > .25:
                    d = _norm(.6 * np.asarray(d) + .4 * np.asarray(dd))
            seg = _march(sf, end, d, 26, goal=("pavement", "path_paved"), stop=STOP)
            if head:
                pts = list(reversed(seg))[:-1] + [a, b]
            else:
                pts += seg[1:]
        if len(pts) > 2:
            _worn(m, pts, r.uniform(.85, 1.1))
    if len(rows) >= 2:                                                # one track between the rows
        (a1, b1), (a2, b2) = rows[0], rows[1]
        p, q = (b1, a2) if math.dist(b1, a2) < math.dist(b1, b2) else (a1, b2)
        _worn(m, _march(sf, p, _norm(np.asarray(q) - np.asarray(p)), 30, goal=(), stop=STOP), .9)


def _norm(v):
    v = np.asarray(v, dtype=float)
    L = math.hypot(v[0], v[1])
    return v / L if L > 1e-9 else np.zeros(2)


def _bin_tracks(cell, m, sf, r):
    """worn tracks from the mapped waste containers to the nearest pavement"""
    for p in D.points.get("waste_disposal", []) + D.points.get("recycling", []):
        if p.get("cell") != cell:
            continue
        best, bd = None, 1e9
        for k in ("pavement", "path_paved", "path_unpaved"):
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


def build(cell, m, lod):
    if lod > 1:
        return
    global _BX
    _BX = D.cells[cell]["bounds"]
    sf = _surfs(cell)
    r = rng(cell, "detail")
    _door_paths(cell, m, sf, r)
    _ways(cell, m, sf, r)
    _bin_tracks(cell, m, sf, r)


# ------------------------------------------------------------------ props
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "parking": .0,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "pitch": .0}


def _spot(sf, x, y, ok, margin=.45):
    """(x, y, z, cls) if the point is free for a prop, else None"""
    if roads.in_lane(x, y, margin):
        return None
    c = _cls(sf, x, y)
    if c not in ok:
        return None
    return x, y, ground(x, y) + _DZ.get(c, .06), c


def place(cell):
    sf = _surfs(cell)
    r = rng(cell, "props")
    # --- the school: bike racks and a post box along its road-facing wall, benches by the mural
    b = D.by_id.get("w263633575")
    if b is not None:
        E = {e["i"]: e for e in b["edges"]}
        cand = [e for e in b["edges"] if e.get("road") and e.get("party", 0) <= .5 and e["len"] > 6]
        if cand:
            e = max(cand, key=lambda e: e["len"])
            i = e["i"]
            p, q = np.asarray(b["ring"][i]), np.asarray(b["ring"][(i + 1) % len(b["ring"])])
            n = np.asarray(e["normal"], dtype=float)
            ang = math.degrees(math.atan2(e["normal"][1], e["normal"][0]))
            for t in (.28, .38):
                s = p + (q - p) * t + n * 2.0
                got = _spot(sf, s[0], s[1], ("pavement", "path_paved", "yard"))
                if got:
                    yield "furniture/bike_rack", round(got[0], 2), round(got[1], 2), round(got[2], 2), round(ang + 90, 1), 1.0
            s = p + (q - p) * .18 + n * 1.6
            got = _spot(sf, s[0], s[1], ("pavement", "path_paved", "yard"))
            if got:
                yield "furniture/postbox", round(got[0], 2), round(got[1], 2), round(got[2], 2), round(ang, 1), 1.0
        # two iron benches in the school yard, by the mural wall (artwork point)
        art = [p for p in D.points.get("artwork", []) if p.get("cell") == cell]
        for p in art[:1]:
            for d in ((0, -2.6), (2.4, -1.2), (-2.4, -1.2)):
                got = _spot(sf, p["x"] + d[0], p["y"] + d[1], ("yard", "grass"))
                if got:
                    yield "furniture/bench_iron", round(got[0], 2), round(got[1], 2), round(got[2], 2), 90.0, 1.0
                    break
        # a second bench further into the yard, facing the playground
        got = _spot(sf, 2296.0, -160.0, ("yard", "grass"))
        if got:
            yield "furniture/bench_iron", round(got[0], 2), round(got[1], 2), round(got[2], 2), 200.0, 1.0