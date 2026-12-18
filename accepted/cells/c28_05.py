"""Cell details for c28_05 — the tight streets between бул. Пейо К. Яворов,
ул. Васил Кирков and ул. Стоян Михайловски (Lozenets, Sofia).

The shared modules build the 5-7 floor blocks, the shops and the roads; this
file adds what the map data does not carry but this corner is missing:

  * worn desire paths from the yard doors of the blocks across the shared
    yards towards the pavements (gravel for the old blocks, slabs for the
    post-1995 ones),
  * a clothes line with a bit of laundry in the biggest yard,
  * a concrete apron in front of the "Вип авто сервиз" garage row, with parked
    cars and a couple of bollards at its edge,
  * two benches and some self-sown shrubs in the yards.

Everything is derived from the mapped data; nothing is moved, nothing stands
in a traffic lane or inside a building.
"""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, roads

# ---- named constants (metres) ------------------------------------------------
YARD_MIN = 350.0            # yards smaller than this get nothing
PATH_STEP, PATH_STEP_FAR = 1.2, 2.5
PATH_DZ = 0.09
PATH_W = (1.2, 1.7)
PATH_MAX = 30.0
PATH_GAP = 3.0
GRAVEL_TINTS = ("#c9c2b4", "#bfb8aa", "#d0cabc")
PAVE_TINT = "#c6c3ba"
LINE_H = 2.3
LINE_SAG = 0.24
CLOTH = ("#d8d4c8", "#b9c4cc", "#c9b8a4", "#a8b0a0", "#c4b2b8", "#93a0a8")
WOOD = "#8a6a42"
WIRE = "#5a5d62"
APRON_DZ = 0.10
APRON_W = 5.5               # depth of the garage apron (shrunk if the road is close)
BLOCKED = ("building", "carriageway", "cut", "tram_bed", "water")
ZS = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
      "wood": .06, "bare": .04, "path_unpaved": .02}
_SF = {}


def _sf(cell):
    if cell not in _SF:
        _SF[cell] = surfaces(cell)
    return _SF[cell]


def _cls(sf, x, y, kinds):
    p = Point(x, y)
    for k in kinds:
        g = sf.get(k)
        if g is not None and g.covers(p):
            return k
    return None


def _polys(g):
    if g is None:
        return []
    return [x for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon" and not x.is_empty]


def _outward(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    return dy / L, -dx / L


# ---------------------------------------------------------------- desire paths
def _desire_paths(cell, m, lod):
    sf = _sf(cell)
    box = cell_box(cell).buffer(-1.0)
    yards = [g for g in _polys(sf.get("yard")) if g.area > YARD_MIN]
    if not yards:
        return
    step = PATH_STEP if lod == 0 else PATH_STEP_FAR
    found = []
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 0) < 4:
            continue
        R = b["ring"]
        n = len(R)
        best = {}
        for e in (b.get("edges") or []):
            if (e.get("party") or 0) > .5 or not (0 <= e["i"] < n):
                continue
            p, q = R[e["i"]], R[(e["i"] + 1) % n]
            if math.dist(p, q) < 5:
                continue
            nx, ny = _outward(p, q)
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            for gi, pg in enumerate(yards):
                if not pg.covers(Point(mx + nx * 1.5, my + ny * 1.5)):
                    continue
                pts = [(mx + nx * .25, my + ny * .25)]
                t = .25 + step
                while t < PATH_MAX:
                    x, y = mx + nx * t, my + ny * t
                    if _cls(sf, x, y, BLOCKED) or not box.covers(Point(x, y)):
                        break
                    pts.append((x, y))
                    t += step
                if len(pts) > 3 and (gi not in best or math.dist(p, q) > best[gi][0]):
                    best[gi] = (math.dist(p, q), pts)
        for L, pts in best.values():
            ls = LineString(pts)
            if ls.length >= 5:
                found.append((ls, b))
    found.sort(key=lambda o: (-o[0].length, o[1]["id"]))
    keep = []
    for ls, b in found:
        if any(ls.distance(k[0]) < PATH_GAP for k in keep):
            continue
        keep.append((ls, b))
    zc = lambda xs, ys: ground(xs, ys) + PATH_DZ
    for ls, b in keep:
        r = rng(b["id"], "pathw")
        w = r.uniform(*PATH_W)
        if (b.get("year_est") or 0) >= 1993:
            m.ribbon("paving", list(ls.coords), w, zc, PAVE_TINT)
        else:
            m.ribbon("gravel", list(ls.coords), w, zc, r.choice(GRAVEL_TINTS))


# ---------------------------------------------------------------- clothes line
def _clothes_line(m, x, y, ang, lod, r):
    ca, sa = math.cos(ang), math.sin(ang)
    half = r.uniform(3.2, 4.4)
    z0 = float(ground(x, y))
    for s in (-1, 1):
        px, py = x + ca * half * s, y + sa * half * s
        m.box("wood", (px, py, z0 + LINE_H / 2), (.09, .09, LINE_H), color=WOOD)
    wires = ((LINE_H - .12, LINE_SAG), (LINE_H - .62, LINE_SAG + .03))
    for h, sag in wires:
        pts = [(x + ca * half * (2 * t - 1), y + sa * half * (2 * t - 1),
                z0 + h - sag * 4 * t * (1 - t)) for t in (0, .25, .5, .75, 1)]
        m.tube("metal_dark", pts, .012, 4 if lod else 5, WIRE)
    if r.random() < .8:
        h, sag = wires[1]
        for _ in range(r.randrange(2, 5)):
            t = r.uniform(.15, .85)
            cx = x + ca * half * (2 * t - 1)
            cy = y + sa * half * (2 * t - 1)
            cz = z0 + h - sag * 4 * t * (1 - t)
            hw, drop = r.uniform(.22, .30), r.uniform(.55, .75)
            m.quad("fabric", (cx - ca * hw, cy - sa * hw, cz), (cx + ca * hw, cy - sa * hw, cz),
                   (cx + ca * hw, cy + sa * hw, cz - drop), (cx - ca * hw, cy + sa * hw, cz - drop),
                   r.choice(CLOTH))


def _lines(cell, m, lod):
    """One clothes line in each of the two biggest clear yards."""
    if lod > 0:
        return
    sf = _sf(cell)
    box = cell_box(cell).buffer(-6.0)
    bpolys = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    r = rng(cell, "line")
    spots = []
    for pg in sorted(_polys(sf.get("yard")), key=lambda g: -g.area):
        if pg.area < 900 or len(spots) >= 2:
            continue
        inner = pg.buffer(-8.0)
        if inner.is_empty:
            continue
        x0, y0, x1, y1 = inner.bounds
        for _ in range(50):
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if not inner.contains(Point(x, y)) or not box.covers(Point(x, y)):
                continue
            if any(bp.distance(Point(x, y)) < 6.0 for bp in bpolys):
                continue
            if _cls(sf, x, y, ("path_paved", "pavement", "carriageway")):
                continue
            if any(math.dist((x, y), s) < 20.0 for s in spots):
                continue
            spots.append((x, y))
            _clothes_line(m, x, y, r.uniform(0, math.pi), lod, r)
            break


# ---------------------------------------------------------------- garage apron
_FRONT = {}


def _front_edge(b, cell):
    """The edge of a block that faces the nearest road — the shared modules put
    the garage doors there, so the apron has to go there too."""
    if cell in _FRONT:
        return _FRONT[cell]
    lines = []
    for r in roads.drivable():
        if r.get("cell") == cell:
            lines.append(LineString(r["pts"]))
    R = [tuple(p[:2]) for p in b["ring"]]
    best, bd = None, 1e9
    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]
        if math.dist(p, q) < 4:
            continue
        nx, ny = _outward(p, q)
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        for d in (1.5, 3.0, 5.0, 7.0):
            pt = Point(mx + nx * d, my + ny * d)
            for ln in lines:
                dd = ln.distance(pt)
                if dd < bd:
                    bd, best = dd, i
            if bd < 3.0:
                break
        if bd < 3.0:
            break
    _FRONT[cell] = best
    return best


def _apron_geom(b, cell="c28_05"):
    """The front edge of the garage row and an apron depth that keeps clear of
    the traffic lane in front of it."""
    R = [tuple(p[:2]) for p in b["ring"]]
    i = _front_edge(b, cell)
    p, q = R[i], R[(i + 1) % len(R)]
    nx, ny = _outward(p, q)
    L = math.dist(p, q)

    def corner(t, d):
        return (p[0] + (q[0] - p[0]) * t + nx * d, p[1] + (q[1] - p[1]) * t + ny * d)

    depth = 2.0
    for d in (5.5, 5.0, 4.5, 4.0, 3.5, 3.0, 2.5, 2.0):
        if all(not roads.in_lane(*corner(t, d), 0) for t in (.02, .5, .98)):
            depth = d
            break
    a0, a1 = corner(.02, 0), corner(.98, 0)
    ring = [a0, a1, corner(.98, depth), corner(.02, depth)]
    return p, q, nx, ny, L, depth, ring


def _apron(cell, m, lod):
    """Concrete slab in front of the garage row 'Вип авто сервиз'."""
    if lod > 0:
        return None
    b = D.by_id.get("w166214176")
    if not b:
        return None
    p, q, nx, ny, L, depth, ring = _apron_geom(b, cell)
    z = lambda xs, ys: ground(xs, ys) + APRON_DZ
    m.polygon("concrete", ring, z, color="#b9b7ae")
    # expansion joints
    for t in np.arange(.25, 1.0, .25):
        s0 = (ring[0][0] + (ring[1][0] - ring[0][0]) * t, ring[0][1] + (ring[1][1] - ring[0][1]) * t)
        s1 = (s0[0] + nx * depth, s0[1] + ny * depth)
        m.quad("asphalt_old", (*s0, z(*s0) + .005), (*s1, z(*s1) + .005),
               (s1[0] + ny * .04, s1[1] - nx * .04, z(*s1) + .005),
               (s0[0] + ny * .04, s0[1] - nx * .04, z(*s0) + .005), "#8f8d84")
    return b


def build(cell, m, lod):
    _desire_paths(cell, m, lod)
    _lines(cell, m, lod)
    apron = _apron(cell, m, lod)
    return apron


# ---------------------------------------------------------------- props
_APRON = None


def place(cell):
    sf = _sf(cell)
    box = cell_box(cell).buffer(-2.0)
    r = rng(cell, "props")

    def ok(x, y, kinds, gap=1.0):
        if not box.covers(Point(x, y)):
            return False
        if _cls(sf, x, y, kinds) is None:
            return False
        return not roads.in_lane(x, y, .4)

    def z_at(x, y):
        return float(ground(x, y)) + ZS.get(_cls(sf, x, y, tuple(ZS)) or "", .02)

    # ---- cars in front of the garage row (apron depth avoids the traffic lane)
    b = D.by_id.get("w166214176")
    if b:
        p, q, nx, ny, L, depth, ring = _apron_geom(b, cell)
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        for t in (.22, .5, .78):
            if depth < 3.0:
                break
            x = p[0] + (q[0] - p[0]) * t + nx * depth * .5
            y = p[1] + (q[1] - p[1]) * t + ny * depth * .5
            if ok(x, y, ("yard", "grass", "bare", "industrial", "concrete")):
                n = r.choice(("vehicles/hatch", "vehicles/wagon", "vehicles/saloon", "vehicles/ducato"))
                yield n, x, y, float(ground(x, y)) + APRON_DZ, ang + r.uniform(-4, 4), 1.0
        # bollards at the outer edge of the apron, never in a lane
        for t in (.08, .5, .92):
            x = p[0] + (q[0] - p[0]) * t + nx * (depth - .3)
            y = p[1] + (q[1] - p[1]) * t + ny * (depth - .3)
            if box.covers(Point(x, y)) and not roads.in_lane(x, y, 0):
                yield "furniture/bollard", x, y, float(ground(x, y)) + APRON_DZ, 0.0, 1.0

    # ---- benches in the yards
    for bx, by in ((3841.0, -527.0), (3836.0, -497.0)):
        if ok(bx, by, ("pavement", "path_paved", "grass", "yard"), 1.2):
            yield "furniture/bench_iron", bx, by, z_at(bx, by), r.uniform(0, 360), 1.0

    # ---- self-sown shrubs along the yard edges
    for _ in range(6):
        x, y = r.uniform(3832, 3856), r.uniform(-555, -470)
        if ok(x, y, ("grass", "yard", "bare"), 2.5) and _cls(sf, x, y, BLOCKED) is None:
            yield "trees/shrub", x, y, z_at(x, y), r.uniform(0, 360), r.uniform(.7, 1.1)