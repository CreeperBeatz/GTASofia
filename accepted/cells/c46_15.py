"""Cell c46_15 — villas on the numbered streets (503-та, 504-та, 512-та, 513-та, 514-та, 507-ма),
north-west of the Hristo Botev quarter. What the generic modules leave empty here:

* the yard of the kindergarten ДГ №62 „Зорница“ - филиал (area w1329189071): a low metal fence
  with an open gate on the south side, a paved path from the gate to its door, and the
  playground (placed as props: slide, swing, climbing frame, spring rider);
* worn dirt paths from the front doors of the street-facing houses to the edge of the pavement;
* clothes lines and small fenced kitchen gardens with bushes in the front yards;
* two transformer cabinets in side yards;
* benches where people actually stand (kindergarten gate, pavement of 503-та) and waste bins
  by the two shop rows.

Nothing goes into a traffic lane or into a building; every height comes from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

_STREETS = {"503-та", "514-та", "512-та", "513-та", "504-та", "507-ма", "555-та", "Владимир Минков - Лотко"}

# ---- the kindergarten plot (w1329189071), clipped where the cell ends (y >= 1398.5)
_DG = [(7524.2, 1434.5), (7531.0, 1409.0), (7542.0, 1404.5), (7546.6, 1402.6),
       (7556.6, 1398.5), (7574.0, 1398.5), (7594.6, 1436.7), (7567.1, 1448.8)]
_DG_GATE = ((7542.0, 1404.5), (7546.6, 1402.6))
_DG_FENCE = [(_DG[0], _DG[1]), (_DG[1], _DG[2]), (_DG[3], _DG[4]), (_DG[4], _DG[5]),
             (_DG[5], _DG[6]), (_DG[6], _DG[7]), (_DG[7], _DG[0])]
_DG_BUILDINGS = {"w473896885", "w473896889"}          # the two buildings on the plot
_DG_DOOR = (7536.0, 1437.0)                            # south face of the kindergarten building
DG_Z = 0.14          # worn paving / gravel above ground: the dry-grass patches reach .115
PATH_Z = 0.13

_C = {}


def _sur(cell):
    if cell not in _C:
        _C[cell] = surfaces(cell)
    return _C[cell]


def _cls(S, x, y):
    for k, g in S.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _z(S, x, y):
    c = _cls(S, x, y)
    if c in ("pavement", "path_paved", "cycleway"):
        return ground(x, y) + 0.13
    if c in ("grass", "yard", "wood", "flowerbed", "playground"):
        return ground(x, y) + 0.06
    if c == "path_unpaved":
        return ground(x, y) + 0.02
    return ground(x, y)


def _nohog(cell):
    """Buildings near this cell (neighbours included), shrunk: keeps props out of walls."""
    k = ("nh", cell)
    if k not in _C:
        bx = D.cells[cell]["bounds"]
        near = sbox(*bx).buffer(30)
        _C[k] = shapely.union_all([b.poly() for b in D.buildings if b["cell"] in D.cells and b.poly().intersects(near)]).buffer(-0.35)
    return _C[k]


def _dg_poly():
    k = "dgp"
    if k not in _C:
        _C[k] = shapely.Polygon(_DG)
    return _C[k]


def _fenceline(S):
    """Where the shared ground module (gen/ground/barriers.py) fences a yard: the yard outline
    segments that touch the pavement. Kept out of so our paths, beds and lines never run into it."""
    k = "fence"
    if k not in _C:
        pb = S.get("pavement")
        runs = []
        if pb is not None:
            pb = pb.buffer(0.9)
            y = S.get("yard")
            parts = [] if y is None else (list(y.geoms) if y.geom_type != "Polygon" else [y])
            for g in parts:
                if g.area < 60:
                    continue
                bds = g.boundary
                segs = [LineString([p, q]) for p, q in zip(list(bds.coords)[:-1], list(bds.coords)[1:])] \
                    if bds.geom_type == "LineString" else [b for b in bds.geoms if b.geom_type == "LineString"]
                runs += [s for s in segs if s.intersection(pb).length > 1.0]
        _C[k] = shapely.union_all(runs) if runs else shapely.LineString([(0, 0), (0, 0)])
    return _C[k]


def _free(S, nh, x, y, r=0.0):
    """True where a small object may stand: not in a lane, not in a building, on soft ground."""
    if R.in_lane(x, y, 0.25 + r):
        return False
    if nh.contains(Point(x, y)):
        return False
    return _cls(S, x, y) in ("grass", "yard", "bare", "path_unpaved", "flowerbed")


# ------------------------------------------------------------------ fence
def _fence_run(m, p, q, h=1.1, step=2.4, color="#59615b"):
    """Low metal fence: square posts every ~2.4 m, two round rails, following the ground."""
    L = math.dist(p, q)
    n = max(1, round(L / step))
    pts = [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1)]
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    for x, y in pts:
        g = ground(x, y)
        m.box("metal_dark", (x, y, g + h / 2 - 0.08), (0.07, 0.07, h + 0.16), ang, color)
    for vz in (0.5, 0.98):
        m.tube("metal_dark", [(x, y, ground(x, y) + vz) for x, y in pts], 0.024, 5, color)


def _kindergarten(m, S, nh):
    for p, q in _DG_FENCE:
        _fence_run(m, p, q)
    # the open gate: two heavy posts and a top bar
    (gx0, gy0), (gx1, gy1) = _DG_GATE
    for x, y in ((gx0, gy0), (gx1, gy1)):
        g = ground(x, y)
        m.box("metal_dark", (x, y, g + 0.62), (0.12, 0.12, 1.4), 0, "#4d554f")
    m.tube("metal_dark", [(gx0, gy0, ground(gx0, gy0) + 1.28), (gx1, gy1, ground(gx1, gy1) + 1.28)], 0.03, 5, "#4d554f")
    # paved path from the gate to the kindergarten door, and a small apron in front of it
    allowed = _dg_poly().difference(nh)
    path = LineString([((gx0 + gx1) / 2, (gy0 + gy1) / 2 - 0.4), _DG_DOOR]).buffer(0.8, cap_style=2)
    path = path.intersection(allowed)
    if not path.is_empty and path.area > 1.5:
        m.drape("paving", path, DG_Z, 1.0)          # above the dry-grass patches of areas.py
    apron = Point(*_DG_DOOR).buffer(1.6).intersection(allowed)
    if not apron.is_empty and apron.area > 1.0:
        m.drape("paving", apron, DG_Z, 1.0)


# ------------------------------------------------------------------ worn paths, clothes lines, gardens
def _front(b):
    """(door point, outward normal, road, road_dist) of the main street-facing edge, or None."""
    me = b.main_edge()
    if not me or me.get("road") not in _STREETS or (me.get("road_dist") or 99) > 16:
        return None
    ring = b.ring
    i = me["i"]
    p0, p1 = ring[i], ring[(i + 1) % len(ring)]
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    nx, ny = me["normal"]
    return mx, my, nx, ny, me["road"], me["road_dist"]


def _paths(m, cell, S, nh):
    """Dirt paths from front doors towards the pavement: the short cuts people actually walk.
    They stop at the shared garden fence (which has no gate here), so a worn apron stays."""
    allowed = shapely.union_all([S[k] for k in ("yard", "grass", "bare") if k in S]).difference(nh).difference(_dg_poly())
    allowed = allowed.difference(_fenceline(S).buffer(0.45))
    n = 0
    for b in D.buildings:
        if b["cell"] != cell or b["id"] in _DG_BUILDINGS or b["kind"] in ("shed", "garage", "retail"):
            continue
        f = _front(b)
        if not f:
            continue
        mx, my, nx, ny, road, rd = f
        L = min(max(rd - 3.2, 3.0), 13.0)
        x0, y0 = mx + nx * 0.45, my + ny * 0.45
        strip = LineString([(x0, y0), (x0 + nx * L, y0 + ny * L)]).buffer(0.55, cap_style=2)
        g = strip.intersection(allowed)
        if g.is_empty:
            continue
        parts = list(g.geoms) if g.geom_type != "Polygon" else [g]
        g = min(parts, key=lambda p: p.distance(Point(x0, y0)))   # the half on the door side
        if g.area < 2.0:
            continue
        m.drape("gravel", g, PATH_Z, 1.0)
        n += 1
        if n >= 26:
            break


def _lines_and_gardens(cell):
    """Deterministic picks of front yards for clothes lines and small kitchen gardens."""
    lines, gardens = [], []
    for b in D.buildings:
        if b["cell"] != cell or b["id"] in _DG_BUILDINGS or b["kind"] in ("shed", "garage", "retail"):
            continue
        f = _front(b)
        if not f or b["area"] < 60:
            continue
        mx, my, nx, ny, road, rd = f
        px, py = -ny, nx                                     # along the facade
        r = rng(b["id"], "yard")
        depth = min(max(rd - 4.0, 3.0), 8.0)
        if r.random() < 0.22 and b["area"] >= 80 and len(lines) < 6:
            side = 3.2 if r.random() < 0.5 else -3.2
            cx, cy = mx + nx * (depth * 0.7) + px * side, my + ny * (depth * 0.7) + py * side
            lines.append((b["id"], cx, cy, px, py, 3.4))
        elif r.random() < 0.16 and len(gardens) < 4:
            side = 3.0 if r.random() < 0.5 else -3.0
            cx, cy = mx + nx * (depth * 0.75) + px * side, my + ny * (depth * 0.75) + py * side
            gardens.append((b["id"], cx, cy, px, py))
    return lines, gardens


def _clothes_lines(m, cell, S, nh):
    lines, _ = _lines_and_gardens(cell)
    for bid, cx, cy, px, py, half in lines:
        r = rng(bid, "line")
        fl = _fenceline(S)
        ax, ay = cx - px * half, cy - py * half
        bx, by = cx + px * half, cy + py * half
        if not (_free(S, nh, ax, ay, 0.1) and _free(S, nh, bx, by, 0.1)
                and fl.distance(Point(ax, ay)) > 0.8 and fl.distance(Point(bx, by)) > 0.8):
            continue
        za, zb = ground(ax, ay), ground(bx, by)
        for x, y, z in ((ax, ay, za), (bx, by, zb)):
            m.tube("metal", [(x, y, z - 0.05), (x, y, z + 2.15)], 0.035, 5, "#8f8c86")
        mid = ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + 2.05)
        m.tube("pvc", [(ax, ay, za + 2.1), mid, (bx, by, zb + 2.1)], 0.008, 4, "#d8d4c6")
        if r.random() < 0.6:                                  # a sheet or two on the line
            m.box("fabric", (cx + px * 0.8, cy + py * 0.8, za + 1.55), (0.9, 0.03, 1.0),
                  math.degrees(math.atan2(py, px)), r.choice(["#c8ccd0", "#b9c4cf", "#d6cfc2"]))


def _gardens(m, cell, S, nh):
    """Small fenced kitchen gardens: soil bed, low wire fence, bushes (the bushes come from place())."""
    _, gardens = _lines_and_gardens(cell)
    for bid, cx, cy, px, py in gardens:
        hx, hy = px * 2.1, py * 2.1                          # half extents along the facade
        # corners of the 4.2 x 2.8 m bed, axes along (px,py) and the facade normal (nx,ny)
        nx, ny = -py, px
        c = [(cx - hx - nx * 1.4, cy - hy - ny * 1.4), (cx + hx - nx * 1.4, cy + hy - ny * 1.4),
             (cx + hx + nx * 1.4, cy + hy + ny * 1.4), (cx - hx + nx * 1.4, cy - hy + ny * 1.4)]
        fl = _fenceline(S)
        bed = shapely.Polygon(c)
        if not all(_free(S, nh, x, y, 0.15) for x, y in c) or bed.intersection(fl.buffer(0.6)).area > 0.1:
            continue
        m.drape("soil", bed, 0.14, 1.0)
        pts = list(bed.exterior.coords)[:-1]
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            _fence_run(m, p, q, h=0.85, step=1.6, color="#6a6f68")
    return gardens


# ------------------------------------------------------------------ transformer cabinets
_TRANS = [(7437.0, 1462.0, 12.0), (7560.0, 1490.0, 100.0)]


def _transformers(m, S, nh):
    for x, y, rot in _TRANS:
        if R.in_lane(x, y, 0.4) or nh.contains(Point(x, y)):
            continue
        g = ground(x, y)
        m.box("concrete", (x, y, g + 0.07), (1.5, 1.1, 0.14), rot, "#a9a49a")
        m.box("concrete", (x, y, g + 0.14 + 0.72), (1.25, 0.85, 1.44), rot, "#b6b1a6")
        m.box("concrete", (x, y, g + 0.14 + 1.44 + 0.05), (1.45, 1.05, 0.1), rot, "#9d988e")
        m.box("metal_dark", (x, y, g + 0.9), (1.27, 0.06, 0.5), rot, "#7e867f")


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    if lod:
        return                                                  # lod 1: nothing extra, the props carry it
    S = _sur(cell)
    nh = _nohog(cell)
    _kindergarten(m, S, nh)
    _paths(m, cell, S, nh)
    _clothes_lines(m, cell, S, nh)
    _gardens(m, cell, S, nh)
    _transformers(m, S, nh)


def place(cell):
    S = _sur(cell)
    nh = _nohog(cell)
    # --- playground of the kindergarten, on the grass inside the fence
    for name, x, y, rot in (("furniture/slide", 7557.0, 1423.0, 205),
                            ("furniture/swing", 7563.5, 1417.5, 160),
                            ("furniture/climbing_frame", 7550.0, 1413.5, 25),
                            ("furniture/spring_rider", 7553.0, 1430.5, 300)):
        if _free(S, nh, x, y, 0.6):
            yield name, x, y, _z(S, x, y), rot, 1.0
    # --- benches where people stand: by the kindergarten gate, in its yard, on the 503-та pavement
    fl = _fenceline(S)
    for x, y, rot in ((7545.0, 1407.5, 262), (7548.5, 1441.0, 180), (7510.5, 1503.5, 180), (7517.0, 1520.0, 180)):
        if _free(S, nh, x, y, 0.3) and fl.distance(Point(x, y)) > 0.8:
            yield "furniture/bench_iron", x, y, _z(S, x, y), rot, 0.95
    # --- waste bins by the two shop rows and on the 512-та pavement
    for x, y, rot in ((7505.0, 1417.5, 30), (7510.5, 1501.5, 300), (7503.0, 1568.0, 90)):
        if not R.in_lane(x, y, 0.2) and not nh.contains(Point(x, y)) and fl.distance(Point(x, y)) > 0.8:
            yield "furniture/bin_steel", x, y, _z(S, x, y), rot, 1.0
    yield "furniture/postbox", 7511.3, 1497.0, _z(S, 7511.3, 1497.0), 180, 1.0
    # --- bushes in the kitchen gardens
    for bid, cx, cy, px, py in _lines_and_gardens(cell)[1]:
        r = rng(bid, "bush")
        for k in range(3):
            x = cx + px * r.uniform(-1.6, 1.6) - py * r.uniform(-0.9, 0.9)
            y = cy + py * r.uniform(-1.6, 1.6) + px * r.uniform(-0.9, 0.9)
            if _free(S, nh, x, y, 0.2):
                yield "trees/shrub" if r.random() < 0.6 else "trees/shrub_b", x, y, _z(S, x, y), r.uniform(0, 360), r.uniform(0.8, 1.25)