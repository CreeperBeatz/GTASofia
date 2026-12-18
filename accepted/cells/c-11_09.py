"""c-11_09 — villa-and-garden suburb by the "Горна баня" metro (Прибойница / Лотос streets).

The map shows single-storey houses and sheds on big open lawns, a few apartment blocks, garage
clusters and a service building — and no mapped fences, paths or garden objects at all, so every
garden reads as an empty lawn. This file adds what actually belongs there:

  lod0  worn soil paths from each front door to a gate; low wire fences (concrete posts every
        2.4 m, two rail tubes) or beech hedges along the garden side of the pavement; door
        flowerbeds; a few vegetable patches and clothes lines; gravel drive strips at the
        garages. The fence line follows the pavement edge (each post re-scans outward), skips
        anything that lands in a lane, in a building or on the pavement, and leaves a 2.6 m gate
        gap under every door.
  lod1  nothing: from the distance the ground and the buildings already carry this cell.

place(): benches and bins at the two metro stops, containers, trash bags and cabinets by the
garage clusters and the service building, fruit trees, shrubs and thuja in the gardens — all kept
clear of the 120 mapped trees, the lanes and the buildings.
"""
import math

import shapely
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, kit, cell_box
from ks import roads as R

# ---- everything in metres; colours are muted plaster-of-the-street tints
POST_SP = 2.4          # fence post spacing
POST_H = 1.05          # top of the concrete post above ground
POST_W = 0.09
FENCE_SET = 0.35       # fence line this far inside the garden from the pavement edge
GATE_W = 2.6           # gate gap at every front door
PATH_W = 0.85          # worn soil path, door to gate
PATH_DZ = 0.10
SOIL_DZ = 0.09         # vegetable patch soil
BED_DZ = 0.12          # door flowerbed (2 cm above the ground agent's 0.08 concrete apron)
GRAVEL_DZ = 0.095      # garage drive strip
HEDGE_H = (1.05, 1.30)
C_POST = (0.60, 0.58, 0.54)
C_RAIL = (0.40, 0.40, 0.42)
C_PATH = (0.44, 0.37, 0.29)
C_SOIL = (0.41, 0.34, 0.26)
C_RIDGE = (0.37, 0.30, 0.23)
C_GRAVEL = (0.58, 0.57, 0.54)
C_WOOD = (0.50, 0.42, 0.31)
CLOTH = [(0.72, 0.70, 0.65), (0.55, 0.60, 0.66), (0.68, 0.56, 0.50), (0.60, 0.65, 0.56), (0.78, 0.77, 0.73)]


def _free(spots, x, y, rad):
    return all(math.hypot(x - sx, y - sy) > rad + sr for sx, sy, sr in spots)


def _scan(pav, cw, base, nx, ny, tmax=32.0, step=0.25):
    """Distance along (nx, ny) from base to the first pavement and carriageway hit."""
    tp = tc = None
    for i in range(int(tmax / step)):
        t = 0.3 + i * step
        x, y = base[0] + nx * t, base[1] + ny * t
        pt = Point(x, y)
        if tp is None and pav.contains(pt):
            tp = t
        elif tc is None and cw is not None and cw.contains(pt):
            tc = t
        if tp is not None and tc is not None:
            break
    return tp, tc


def _runs(blds, pav, cw):
    """One front-garden run per building whose main edge faces a pavement before the road."""
    out = []
    for b in blds:
        e = b.main_edge()
        if e["party"] >= 0.5 or e["len"] < 6.0:
            continue
        ring = b["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        nx, ny = e["normal"]
        L = e["len"]
        mid = ((p[0] + q[0]) * 0.5, (p[1] + q[1]) * 0.5)
        td = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        tp, tc = _scan(pav, cw, mid, nx, ny)
        if tp is None or (tc is not None and tp >= tc) or tp < 1.2:
            continue
        out.append({"b": b, "mid": mid, "n": (nx, ny), "td": td, "tp": tp, "L": L})
    return out


def _fence_posts(run, pav, cw, cb, hs, spots):
    """Posts along the pavement edge (each re-scanned), gate gap at the door; returns
    [(s, x, y), ...] sorted along the edge, s measured from the door midpoint."""
    mid, (nx, ny), td, tp0, L = run["mid"], run["n"], run["td"], run["tp"], run["L"]
    gx, gy = mid[0] + nx * (tp0 - FENCE_SET), mid[1] + ny * (tp0 - FENCE_SET)
    out = []
    s = -1.2
    while s <= L + 1.21:
        bx, by = mid[0] + td[0] * s, mid[1] + td[1] * s
        tp, tc = _scan(pav, cw, (bx, by), nx, ny)
        if tp is not None and tp >= 1.0 and (tc is None or tp < tc):
            x, y = bx + nx * (tp - FENCE_SET), by + ny * (tp - FENCE_SET)
            pt = Point(x, y)
            if (cb.buffer(-1.2).contains(pt) and not R.in_lane(x, y, 0.3)
                    and not hs.contains(pt) and not pav.contains(pt)
                    and abs(s) > GATE_W * 0.5 and _free(spots, x, y, 0.35)):
                out.append((s, x, y))
                spots.append((x, y, 0.3))
        s += POST_SP
    for sg in (-1, 1):                                    # the two gate posts
        x, y = gx + td[0] * sg * GATE_W * 0.5, gy + td[1] * sg * GATE_W * 0.5
        pt = Point(x, y)
        if (cb.buffer(-1.2).contains(pt) and not R.in_lane(x, y, 0.3)
                and not hs.contains(pt) and _free(spots, x, y, 0.35)):
            out.append((sg * GATE_W * 0.5, x, y))
            spots.append((x, y, 0.3))
    out.sort(key=lambda t: t[0])
    return out, (gx, gy)


def _chunks(pts, gate_span):
    """Consecutive post runs for hedges: split at long gaps and across the gate."""
    g0, g1 = gate_span
    out, cur = [], []
    for s, x, y in pts:
        if cur:
            s0 = cur[-1][0]
            if s - s0 > 3.4 or (s0 < g1 and s > g0):
                out.append(cur)
                cur = []
        cur.append((s, x, y))
    if cur:
        out.append(cur)
    return [c for c in out if len(c) >= 2]


def _draw_fence(m, run, pts, r):
    td = run["td"]
    ang = math.degrees(math.atan2(td[1], td[0]))
    for s, x, y in pts:
        gz = ground(x, y)
        t = r.uniform(0.93, 1.07)
        m.box("concrete", (x, y, gz + POST_H * 0.5 - 0.05), (POST_W, POST_W, POST_H + 0.1), ang,
              color=tuple(c * t for c in C_POST))
    for (s1, x1, y1), (s2, x2, y2) in zip(pts, pts[1:]):
        if s2 - s1 > 3.4 or (s1 < 0.3 and s2 > -0.3):      # never across the gate
            continue
        z1, z2 = ground(x1, y1), ground(x2, y2)
        for h in (0.52, 0.94):
            m.tube("metal", [(x1, y1, z1 + h), (x2, y2, z2 + h)], 0.02, 3, caps=False, color=C_RAIL)
    # gate leaf between the two gate posts
    gp = [p for p in pts if abs(abs(p[0]) - GATE_W * 0.5) < 0.35]
    if len(gp) == 2:
        (s1, x1, y1), (s2, x2, y2) = gp
        z1, z2 = ground(x1, y1), ground(x2, y2)
        for h in (0.35, 0.72, 1.0):
            m.tube("metal", [(x1, y1, z1 + h), (x2, y2, z2 + h)], 0.015, 3, caps=False, color=C_RAIL)
        mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
        m.tube("metal", [(mx, my, ground(mx, my) + 0.1), (mx, my, ground(mx, my) + 1.0)], 0.015, 3, caps=False, color=C_RAIL)


def _draw_hedge(m, run, pts, gate_span, r):
    h = r.uniform(*HEDGE_H)
    for c in _chunks(pts, gate_span):
        P = [(x, y) for s, x, y in c]
        z = [ground(x, y) for s, x, y in c]
        kit.hedge(m, P, z, h, 0, r, half=0.32)


def _draw_path(m, run, gate, r):
    mid, (nx, ny) = run["mid"], run["n"]
    a = (mid[0] + nx * 0.3, mid[1] + ny * 0.3)
    b = gate
    d = math.dist(a, b)
    if d < 1.0:
        return
    n = max(2, int(d / 1.3))
    pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    t = r.uniform(0.9, 1.1)
    m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ,
             color=tuple(min(1.0, c * t) for c in C_PATH))


def _draw_bed(m, run, r, spots):
    """Low soil bed either side of the door, with small leafy shrubs."""
    mid, (nx, ny), td = run["mid"], run["n"], run["td"]
    for sg in (-1, 1):
        s1, s2 = sg * 0.55, sg * 2.3
        poly = shapely.Polygon([
            (mid[0] + td[0] * s1 + nx * 0.05, mid[1] + td[1] * s1 + ny * 0.05),
            (mid[0] + td[0] * s2 + nx * 0.05, mid[1] + td[1] * s2 + ny * 0.05),
            (mid[0] + td[0] * s2 + nx * 0.65, mid[1] + td[1] * s2 + ny * 0.65),
            (mid[0] + td[0] * s1 + nx * 0.65, mid[1] + td[1] * s1 + ny * 0.65)])
        m.drape("soil", poly, BED_DZ, step=2.0, color=C_SOIL)
        pos, nrm = [], []
        for _ in range(5):
            s = r.uniform(min(s1, s2) + 0.25, max(s1, s2) - 0.25)
            o = r.uniform(0.18, 0.55)
            x, y = mid[0] + td[0] * s + nx * o, mid[1] + td[1] * s + ny * o
            a = r.uniform(0, 2 * math.pi)
            pos.append((x, y, ground(x, y) + BED_DZ))
            nrm.append((math.cos(a) * 0.6, math.sin(a) * 0.6, 0.8))
        kit.twigs(m, pos, nrm, [(0, 0, 1)] * len(pos), r.uniform(0.5, 0.68),
                  ("small0", "small1", "small2"), r, (0.82, 0.87, 0.72))
    spots.append((mid[0], mid[1], 1.0))


def _garden_cands(run, r, n=18):
    """Candidate spots across the garden depth, near to far from the house."""
    mid, (nx, ny), td, tp0, L = run["mid"], run["n"], run["td"], run["tp"], run["L"]
    for _ in range(n):
        f = r.uniform(0.26, 0.78)
        o = r.uniform(-max(0.0, L * 0.5 - 1.4), max(0.0, L * 0.5 - 1.4))
        yield mid[0] + nx * (tp0 * f) + td[0] * o, mid[1] + ny * (tp0 * f) + td[1] * o


def _draw_veg(m, run, r, spots, g_union, hs, cb):
    """A vegetable patch in the garden: soil, three ridges, a few plants."""
    td = run["td"]
    for x, y in _garden_cands(run, r):
        pt = Point(x, y)
        if not (g_union.buffer(-1.0).contains(pt) and cb.buffer(-2.0).contains(pt)
                and not hs.contains(pt) and not R.in_lane(x, y, 0.5) and _free(spots, x, y, 2.3)):
            continue
        ang = math.degrees(math.atan2(td[1], td[0]))
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        corners = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-1.8, -1.3), (1.8, -1.3), (1.8, 1.3), (-1.8, 1.3))]
        plot = shapely.Polygon(corners).difference(hs.buffer(0.3))
        if plot.is_empty or plot.area < 4:
            continue
        gz = ground(x, y)
        m.drape("soil", plot, SOIL_DZ, step=2.0, color=C_SOIL)
        for off in (-0.8, 0.0, 0.8):
            cx, cy = x - sa * off, y + ca * off
            m.box("soil", (cx, cy, gz + SOIL_DZ + 0.075), (3.4, 0.28, 0.16), ang, color=C_RIDGE)
        pos, nrm = [], []
        for _ in range(16):
            u = r.uniform(-1.5, 1.5)
            v = r.choice((-0.8, 0.0, 0.8)) + r.uniform(-0.12, 0.12)
            px, py = x + u * ca - v * sa, y + u * sa + v * ca
            a = r.uniform(0, 2 * math.pi)
            pos.append((px, py, gz + SOIL_DZ + 0.16))
            nrm.append((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.85))
        kit.twigs(m, pos, nrm, [(0, 0, 1)] * len(pos), r.uniform(0.34, 0.5),
                  ("small0", "small1", "small2"), r, (0.75, 0.85, 0.62))
        spots.append((x, y, 2.3))
        return


def _draw_line(m, run, r, spots, g_union, hs, cb):
    """Two wooden posts, a sagging wire and a couple of pieces of laundry."""
    td = run["td"]
    for x, y in _garden_cands(run, r):
        if not (g_union.contains(Point(x, y)) and cb.buffer(-2.0).contains(Point(x, y))
                and not hs.contains(Point(x, y)) and not R.in_lane(x, y, 0.5) and _free(spots, x, y, 2.5)):
            continue
        a = (x - td[0] * 1.9, y - td[1] * 1.9)
        b = (x + td[0] * 1.9, y + td[1] * 1.9)
        if not all(g_union.contains(Point(q)) and not hs.contains(Point(q)) for q in (a, b)):
            continue
        za, zb = ground(*a), ground(*b)
        for q, z in ((a, za), (b, zb)):
            m.tube("wood", [(q[0], q[1], z - 0.05), (q[0], q[1], z + 1.88)], 0.038, 5, color=C_WOOD)
        top = max(za, zb) + 1.82
        wire = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, top - 0.16 * math.sin(math.pi * t))
                for t in [i / 5 for i in range(6)]]
        m.tube("metal", wire, 0.011, 3, caps=False, color=C_RAIL)
        for _ in range(r.randint(2, 3)):
            t0 = r.uniform(0.06, 0.5)
            tw = r.uniform(0.16, 0.28)
            drop = r.uniform(0.75, 1.15)
            col = CLOTH[r.randrange(len(CLOTH))]
            top_i, bot_i = [], []
            for j in range(4):
                t = t0 + tw * j / 3
                px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                pz = top - 0.16 * math.sin(math.pi * t)
                top_i.append((px, py, pz))
                bot_i.append((px, py, pz - drop * (0.86 + 0.14 * math.sin(math.pi * j / 3))))
            for j in range(3):
                q0, q1, q2, q3 = top_i[j], top_i[j + 1], bot_i[j + 1], bot_i[j]
                m.quad("fabric", q0, q1, q2, q3, color=col)
                m.quad("fabric", q3, q2, q1, q0, color=col)
        spots.append((x, y, 2.6))
        return


def _draw_gravel(m, blds, lane, cb, hs):
    """Gravel drive strips in front of the garages, clear of the concrete apron."""
    for b in blds:
        if b["kind"] not in ("garage", "garages"):
            continue
        e = b.main_edge()
        ring = b["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        nx, ny = e["normal"]
        L = e["len"]
        mid = ((p[0] + q[0]) * 0.5, (p[1] + q[1]) * 0.5)
        td = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        corners = [(mid[0] + td[0] * u + nx * v, mid[1] + td[1] * u + ny * v)
                   for u, v in ((-L * 0.45, 0.0), (L * 0.45, 0.0), (L * 0.45, 3.2), (-L * 0.45, 3.2))]
        g = shapely.Polygon(corners).intersection(cb).difference(hs.buffer(0.8)).difference(lane)
        if g.is_empty or g.area < 2.0:
            continue
        for part in getattr(g, "geoms", [g]):
            if part.geom_type == "Polygon" and part.area >= 2.0:
                m.drape("gravel", part, GRAVEL_DZ, step=2.0, color=C_GRAVEL)


def build(cell, m, lod):
    if lod >= 1:
        return
    cb = cell_box(cell)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    cw = sf.get("carriageway")
    if pav is None or pav.is_empty:
        return
    shapely.prepare(pav)
    if cw is not None:
        shapely.prepare(cw)
    g_union = shapely.union_all([sf[k] for k in ("grass", "yard", "bare") if sf.get(k) is not None and not sf[k].is_empty])
    shapely.prepare(g_union)
    lane = R._lane_area(0.3)
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(cb.buffer(30))])
    shapely.prepare(hs)
    blds = D.in_cell("buildings", cell)
    r = rng(cell, "garden")
    spots = []
    runs = _runs(blds, pav, cw)
    for run in runs:
        pts, gate = _fence_posts(run, pav, cw, cb, hs, spots)
        if len(pts) < 2:
            continue
        gate_span = (-GATE_W * 0.5 - 0.2, GATE_W * 0.5 + 0.2)
        if r.random() < 0.4:
            _draw_hedge(m, run, pts, gate_span, rng(cell, "hedge", run["b"].id))
        else:
            _draw_fence(m, run, pts, rng(cell, "fence", run["b"].id))
        _draw_path(m, run, gate, rng(cell, "path", run["b"].id))
    for run in runs:
        if run["b"]["kind"] in ("house", "yes", "apartments") and r.random() < 0.55:
            _draw_bed(m, run, rng(cell, "bed", run["b"].id), spots)
    for run in runs:
        if run["b"]["kind"] not in ("house", "yes") or run["tp"] < 4.0 or r.random() >= 0.62:
            continue
        if r.random() < 0.55:
            _draw_veg(m, run, rng(cell, "veg", run["b"].id), spots, g_union, hs, cb)
        else:
            _draw_line(m, run, rng(cell, "line", run["b"].id), spots, g_union, hs, cb)
    _draw_gravel(m, blds, lane, cb, hs)


def place(cell):
    """Metro-stop benches and bins, garage-cluster containers and cabinets, garden trees."""
    cb = cell_box(cell)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    g_union = shapely.union_all([sf[k] for k in ("grass", "yard", "bare") if sf.get(k) is not None and not sf[k].is_empty])
    shapely.prepare(g_union)
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(cb.buffer(30))])
    shapely.prepare(hs)
    blds = D.in_cell("buildings", cell)
    r = rng(cell, "place")
    trees = [(q["x"], q["y"]) for q in D.points.get("tree", []) if q["cell"] == cell]

    def ok(x, y, rad, on_ground=True, tree_gap=0.0):
        if not (cb.buffer(-1.5).contains(Point(x, y)) and not hs.contains(Point(x, y)) and not R.in_lane(x, y, 0.4)):
            return False
        if on_ground and not g_union.contains(Point(x, y)):
            return False
        return all(math.hypot(x - tx, y - ty) > tree_gap for tx, ty in trees)

    # ---- the two metro stops: a bench and a bin on the pavement, clear of the sign pole
    for p in [q for q in D.points.get("bus_stop", []) if q["cell"] == cell]:
        x, y = p["x"], p["y"]
        rd = math.radians(p.get("road_dir", 0.0))
        ux, uy = math.cos(rd), math.sin(rd)
        nx, ny = -math.sin(rd), math.cos(rd)
        for side in (1, -1):
            bx, by = x + nx * side * 1.7, y + ny * side * 1.7
            if pav is not None and pav.contains(Point(bx, by)) and not hs.contains(Point(bx, by)):
                yield "furniture/bench_iron", bx, by, ground(bx, by) + 0.13, \
                    math.degrees(math.atan2(y - by, x - bx)), r.uniform(0.95, 1.05)
                tx, ty = None, None
                for along in (1.6, -1.6, 2.8, -2.8):
                    qx, qy = bx + ux * along, by + uy * along
                    if pav.contains(Point(qx, qy)) and not hs.contains(Point(qx, qy)) and not R.in_lane(qx, qy, 0.4):
                        tx, ty = qx, qy
                        break
                if tx is not None:
                    yield "furniture/bin_steel", tx, ty, ground(tx, ty) + 0.13, r.uniform(0, 360), 1.0
                break

    # ---- garage clusters: containers, bags; service building: a cabinet
    roads = [q for q in R.drivable() if R.line(q).intersects(cb.buffer(40))]
    lines = [(R.line(q), q) for q in roads]
    for b in blds:
        kind = b["kind"]
        cx, cy = b["centre"]
        if kind in ("garage", "garages"):
            best = None
            for ln, q in lines:
                d = ln.distance(Point(cx, cy))
                if best is None or d < best[0]:
                    best = (d, ln)
            if best is None:
                continue
            d, ln = best
            if d < 2.0 or d > 30.0:
                continue
            s = ln.project(Point(cx, cy))
            q = ln.interpolate(s)
            ang = math.degrees(math.atan2(q.y - cy, q.x - cx))
            ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for off in (max(2.5, d - 3.2), max(2.5, d - 4.5)):
                x, y = cx + ux * off, cy + uy * off
                if not ok(x, y, 0.0, on_ground=False):
                    continue
                if r.random() < 0.7:
                    yield "furniture/container", x, y, ground(x, y), ang, 1.0
                    bx, by = x - uy * 1.3, y + ux * 1.3
                    if ok(bx, by, 0.0, on_ground=False):
                        yield "furniture/trashbag", bx, by, ground(bx, by), r.uniform(0, 360), r.uniform(0.9, 1.1)
                break
        elif kind == "service" and r.random() < 0.8:
            if pav is not None:
                for a in range(8):
                    ax, ay = math.cos(a * math.pi / 4), math.sin(a * math.pi / 4)
                    for t in range(1, 15):
                        x, y = cx + ax * t * 0.9, cy + ay * t * 0.9
                        if pav.contains(Point(x, y)) and not hs.contains(Point(x, y)) and not R.in_lane(x, y, 0.4):
                            yield "furniture/cabinet_s", x, y, ground(x, y) + 0.13, \
                                math.degrees(math.atan2(cy - y, cx - x)), 1.0
                            break
                    else:
                        continue
                    break

    # ---- garden trees: fruit and shrubs away from the mapped ones, thuja at the apartment doors
    for b in blds:
        e = b.main_edge()
        if e["party"] >= 0.5 or e["len"] < 6.0:
            continue
        ring = b["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        nx, ny = e["normal"]
        L = e["len"]
        mid = ((p[0] + q[0]) * 0.5, (p[1] + q[1]) * 0.5)
        td = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        kind = b["kind"]
        if kind in ("apartments", "yes") and r.random() < 0.5:
            for sg in (-1, 1):
                x, y = mid[0] + nx * 2.1 + td[0] * sg * max(1.0, L * 0.5 - 1.3), \
                    mid[1] + ny * 2.1 + td[1] * sg * max(1.0, L * 0.5 - 1.3)
                if ok(x, y, 0.0, tree_gap=4.0) and r.random() < 0.7:
                    h = r.uniform(3.4, 5.0)
                    yield "trees/thuja", x, y, ground(x, y), r.uniform(0, 360), h / 5.8
        if r.random() < 0.45:
            x, y = mid[0] + nx * r.uniform(3.5, 8.0) + td[0] * r.uniform(-L * 0.5, L * 0.5), \
                mid[1] + ny * r.uniform(3.5, 8.0) + td[1] * r.uniform(-L * 0.5, L * 0.5)
            if ok(x, y, 0.0, tree_gap=5.5):
                h = r.uniform(4.2, 6.0)
                yield "trees/fruit", x, y, ground(x, y), r.uniform(0, 360), h / 5.5
        for _ in range(2):
            if r.random() < 0.5:
                continue
            x, y = mid[0] + nx * r.uniform(2.5, 7.0) + td[0] * r.uniform(-L * 0.5, L * 0.5), \
                mid[1] + ny * r.uniform(2.5, 7.0) + td[1] * r.uniform(-L * 0.5, L * 0.5)
            if ok(x, y, 0.0, tree_gap=4.0):
                if r.random() < 0.5:
                    h = r.uniform(1.4, 2.2)
                    yield "trees/shrub", x, y, ground(x, y), r.uniform(0, 360), h / 2.0
                else:
                    h = r.uniform(2.0, 3.0)
                    yield "trees/shrub_b", x, y, ground(x, y), r.uniform(0, 360), h / 3.0