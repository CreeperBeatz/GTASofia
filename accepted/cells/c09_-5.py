"""Cell c09_-5 (Krasno Selo NW: the new-building belt east of Kaufland).

Street-level detail on top of the ground modules:
  - steel hoarding (muted blue / white / grey panels, gate towards the street) around
    the four landuse=construction plots: Synera Residence (w1424535458), Lumina
    (w1500885524) and the two unnamed sites w1446864352, w1578344406
  - site office containers, spoil mounds and gravel tracks inside / beside the sites
  - paved plaza around the fountain at (6.7, -2439.9) with planters and bollards
  - worn dirt aprons at the entrances of w827879069, w964328552, w1075793330
place(): street lamps along ул. Васил Стефанов and ул. Тодор Хаджистанчев (the cell
has no mapped light poles), benches + bin around the fountain plaza.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, roads
from ks.mesh import Mesh, Wall

# ---- hoarding ------------------------------------------------------------------
HOARD_H = 2.15
HOARD_W = 2.44
HOARD_OFF = 2.3
HOARD_COLS = ("#7d94a8", "#c6cbce", "#93a0ab", "#b6bfc6", "#6f8899")
GATE_W = 7.0

CONT_L, CONT_W, CONT_H = 6.0, 2.44, 2.59      # site office container

SITES = ("w1424535458", "w1500885524", "w1446864352", "w1578344406")
FOUNTAIN = (6.7, -2439.9)
PLAZA_R = 4.2


def _ccw(ring):
    r = [tuple(p[:2]) for p in ring]
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


def _offset_ring(ring, off):
    return list(Polygon(_ccw(ring)).buffer(off, join_style=2).exterior.coords)[:-1]


def _cls(sf, x, y):
    for k, g in sf.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _allowed(sf):
    gs = [sf[k] for k in ("grass", "yard", "bare", "path_unpaved") if k in sf]
    return unary_union(gs) if gs else Polygon()


def _obstacles(cell):
    """(lane, buildings) unions near the cell, exactly as the checker builds them."""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    ls = [roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in roads.drivable()
          if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(near)]
    lane = unary_union(ls) if ls else Point(1e7, 1e7)
    bs = [Polygon(b["ring"], b.get("holes") or ()) for b in D.buildings if Polygon(b["ring"], b.get("holes") or ()).intersects(near)]
    blds = unary_union(bs) if bs else Point(1e7, 1e7)
    return lane, blds


def _foot_free(lane, blds, x, y, ang, half_l, half_w):
    """True when the corners of a footprint (half lengths along / across `ang`) stay clear."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    for u, v in ((-half_l, -half_w), (half_l, -half_w), (half_l, half_w), (-half_l, half_w), (0, 0)):
        p = Point(x + u * ca - v * sa, y + u * sa + v * ca)
        if lane.contains(p) or blds.contains(p):
            return False
    return True


def _apron(m, allowed, x, y, r=2.6, dz=0.04):
    g = Point(x, y).buffer(r, 12).intersection(allowed)
    if not g.is_empty and g.area > 0.5:
        m.drape("soil", g, dz=dz, step=2, color="#9a8d78")


def _cell_roads(cell):
    return [(rd, LineString([p[:2] for p in rd["pts"]])) for rd in D.roads
            if rd.get("cell") == cell and not rd.get("tunnel") and not rd.get("bridge")]


def _hoard(m, ring, r, road_lines, lane, blds, gate_len=GATE_W):
    """Steel hoarding panels around `ring`, gate gap on the edge nearest a road.
    Panels that would stand in a traffic lane or touch a building are left out."""
    ring = _offset_ring(ring, HOARD_OFF)
    def free(p, ang, hl):
        """The panel box is (w-0.06) x 0.07 wide; test its corners plus a margin
        so a lane boundary grazing one corner cannot slip through."""
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        for u in (-(hl + 0.06), hl + 0.06):
            for v in (-0.12, 0.12):
                q = Point(p[0] + u * ca - v * sa, p[1] + u * sa + v * ca)
                if lane.contains(q) or blds.contains(q):
                    return False
        return True
    best, bm = 1e9, 0
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        for ln in road_lines:
            d = ln.distance(Point(mid))
            if d < best:
                best, bm = d, i
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        p, q = np.asarray(p, float), np.asarray(q, float)
        L = float(np.hypot(*(q - p)))
        if L < 1.0:
            continue
        u = (q - p) / L
        ang = math.degrees(math.atan2(*(q - p)[::-1]))
        g0 = g1 = None
        if i == bm:
            c = L / 2
            g0, g1 = c - gate_len / 2, c + gate_len / 2
            for s in (g0, g1):
                x, y = p + u * s
                if any(lane.contains(Point(x + dx, y + dy)) or blds.contains(Point(x + dx, y + dy))
                       for dx, dy in ((0, 0), (.12, 0), (-.12, 0), (0, .12), (0, -.12))):
                    continue
                z = ground(x, y)
                m.tube("metal_dark", [(x, y, z - 0.2), (x, y, z + HOARD_H + 0.12)], 0.055, sides=6, color="#4a5257")
        s = 0.15
        while s < L - 0.15:
            w = min(HOARD_W, L - 0.15 - s)
            if w < 0.5:
                break
            if g0 is not None and s + w > g0 and s < g1:
                s = g1
                continue
            mx, my = p + u * (s + w / 2)
            s += HOARD_W + 0.05
            if not free((mx, my), ang, w / 2):
                continue
            z = ground(mx, my)
            col = HOARD_COLS[r.randrange(len(HOARD_COLS))]
            m.box("metal", (mx, my, z + (HOARD_H - 0.3) / 2), (w - 0.06, 0.07, HOARD_H + 0.3), ang, col, bottom=False)
    return ring                                     # the offset ring, for gates / tracks


def _office(m, x, y, rot, r):
    o = Mesh()
    o.box("metal", (0, 0, CONT_H / 2 - 0.05), (CONT_L, CONT_W, CONT_H), 0, "#c9cdcd", bottom=False)
    o.box("metal_dark", (0, 0, CONT_H + 0.02), (CONT_L + 0.24, CONT_W + 0.24, 0.1), 0, "#7e8487", bottom=False)
    wd = Wall((CONT_L / 2, -CONT_W / 2), (CONT_L / 2, CONT_W / 2), 0, CONT_H)
    o.panel("door", wd, (CONT_W - 0.9) / 2, 0.05, 0.9, 2.0, n=0.03, color="#5d666c")
    for sgn in (1, -1):
        w = Wall((sgn * CONT_L / 2, sgn * CONT_W / 2), (-sgn * CONT_L / 2, sgn * CONT_W / 2), 0, CONT_H)
        for u in (0.9, CONT_L - 2.3):
            o.panel("glass", w, u, 1.35, 1.4, 0.95, n=0.03, color="#5a6a72")
    o.box("concrete", (CONT_L / 2 + 0.45, 0, 0.09), (0.9, 1.2, 0.18), 0, "#a5a196", bottom=False)
    m.add(o, (x, y, ground(x, y) - 0.05), rot)


def _mound(m, x, y, rr, h):
    prof = [(rr, 0.0), (0.82 * rr, 0.30 * h), (0.55 * rr, 0.62 * h), (0.28 * rr, 0.88 * h), (0.001, h)]
    m.revolve("soil", prof, (x, y, ground(x, y) - 0.05), sides=9, color="#8b7d69")


def _planter(m, x, y, rot, r):
    z = ground(x, y)
    m.box("concrete", (x, y, z + 0.26), (1.15, 1.15, 0.52), rot, "#a49e91", bottom=False)
    m.polygon("soil", [(x + dx, y + dy) for dx, dy in ((-0.48, -0.48), (0.48, -0.48), (0.48, 0.48), (-0.48, 0.48))],
              z=z + 0.47, color="#6f6049")


def _lamps(cell, names, spacing=30.0):
    sf = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    dz = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "bare": .06, "path_unpaved": .03}
    seen = set()
    for rd, ln in _cell_roads(cell):
        if (rd.get("tags") or {}).get("name") not in names:
            continue
        n = max(1, round(ln.length / spacing))
        w = rd.get("width", 6.0)
        for k in range(n):
            s = (k + 0.5) * ln.length / n
            p = ln.interpolate(s)
            p1, p2 = ln.interpolate(max(s - .6, 0)), ln.interpolate(min(s + .6, ln.length))
            t = np.array([p2.x - p1.x, p2.y - p1.y])
            if np.hypot(*t) < 1e-6:
                continue
            t /= np.hypot(*t)
            nrm = np.array([t[1], -t[0]])
            best = None
            for side in (1, -1):
                q = np.array([p.x, p.y]) + nrm * side * (w / 2 + 1.7)
                if not (bx[0] + 1.5 <= q[0] <= bx[2] - 1.5 and bx[1] + 1.5 <= q[1] <= bx[3] - 1.5):
                    continue
                if roads.in_lane(*q):
                    continue
                c = _cls(sf, *q)
                if c not in dz:
                    continue
                score = 0 if c in ("pavement", "path_paved") else 1
                if best is None or score < best[0]:
                    best = (score, q, dz[c])
                if score == 0:
                    break
            if best is None:
                continue
            _, q, d = best
            key = (round(q[0] / 7), round(q[1] / 7))
            if key in seen:
                continue
            seen.add(key)
            rot = math.degrees(math.atan2(p.y - q[1], p.x - q[0]))
            yield "lights/lamp_steel", q[0], q[1], ground(*q) + d, rot, 1.0


def _area_ring(aid):
    return [a["ring"] for a in D.areas if a["id"] == aid][0]


def build(cell, m, lod):
    if lod >= 1:
        return
    r = rng(cell, "detail")
    sf = surfaces(cell)
    allowed = _allowed(sf)
    road_lines = [ln for _, ln in _cell_roads(cell)]
    lane, blds = _obstacles(cell)

    # ---- the construction car park east of Kaufland: its half beyond the cell border
    # (w841421714 belongs to c08_-5, which drapes the x <= 2 part)
    m.drape("gravel", Polygon(_area_ring("w841421714")).intersection(shapely.box(1.99, -2600, 202, -2400)), dz=0.03, step=4)

    # ---- the four construction sites: hoarding, office, spoil, gravel track
    for aid in SITES:
        site = Polygon(_area_ring(aid))
        ring = _offset_ring(site.exterior.coords, HOARD_OFF)
        cx = sum(p[0] for p in ring) / len(ring)
        cy = sum(p[1] for p in ring) / len(ring)
        oring = _hoard(m, site.exterior.coords, r, road_lines, lane, blds)
        # gate midpoint = middle of the edge nearest a road: recompute cheaply from the panel gap
        # (the hoarding already put the gate there; find it as the edge whose midpoint is closest)
        best, gm = 1e9, None
        for p, q in zip(oring, oring[1:] + oring[:1]):
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            for ln in road_lines:
                d = ln.distance(Point(mid))
                if d < best:
                    best, gm = d, mid
        # office container outside the hoarding, on free ground near a corner
        placed = False
        for p in ring:
            for off in (7.0, 9.0, 11.0):
                vx, vy = p[0] - cx, p[1] - cy
                vl = math.hypot(vx, vy) or 1
                x, y = p[0] + vx / vl * off, p[1] + vy / vl * off
                rot = math.degrees(math.atan2(cy - y, cx - x))     # door towards the site
                if (_cls(sf, x, y) in ("bare", "yard", "grass")
                        and _foot_free(lane, blds, x, y, rot, CONT_L / 2 + 0.15, CONT_W / 2 + 0.15)):
                    _office(m, x, y, rot, r)
                    placed = True
                    break
            if placed:
                break
        # spoil mounds inside the site
        for _ in range(2):
            x = cx + r.uniform(-0.25, 0.25) * (max(p[0] for p in ring) - min(p[0] for p in ring))
            y = cy + r.uniform(-0.25, 0.25) * (max(p[1] for p in ring) - min(p[1] for p in ring))
            _mound(m, x, y, r.uniform(1.8, 2.8), r.uniform(1.1, 1.8))
        # gravel track from the gate into the site, clipped to the site outline
        if gm:
            tr = LineString([gm, (cx, cy)]).intersection(site)
            segs = [tr] if tr.geom_type == "LineString" else list(getattr(tr, "geoms", []))
            for g in segs:
                if g.geom_type == "LineString" and g.length > 2:
                    m.ribbon("gravel", list(g.coords), 3.5, z=lambda xs, ys: ground(xs, ys) + 0.03, color="#9a938a")

    # ---- fountain plaza (the building w1075793330 wraps its north-east: keep clear of it)
    fx, fy = FOUNTAIN
    wrap = [Polygon(b["ring"], b.get("holes") or ()) for b in D.buildings
            if Polygon(b["ring"], b.get("holes") or ()).distance(Point(fx, fy)) < 12]
    disc = Point(fx, fy).buffer(PLAZA_R, 20)
    for g in wrap:
        disc = disc.difference(g)
    m.drape("paving_slab", disc, dz=0.13, step=2, color="#b0aca2")
    for k, a in enumerate((0.0, 90.0, 180.0, 270.0)):          # planters on the free sides
        ar = math.radians(a)
        x, y = fx + 3.2 * math.cos(ar), fy + 3.2 * math.sin(ar)
        if not any(g.contains(Point(x, y)) for g in wrap) and not lane.contains(Point(x, y)):
            _planter(m, x, y, a, r)

    # ---- worn aprons at the building entrances
    for x, y in ((13.0, -2557.5), (7.7, -2530.1),               # w827879069
                 (47.0, -2495.6), (34.1, -2490.0),              # w964328552
                 (8.4, -2437.0)):                               # w1075793330
        _apron(m, allowed, x, y, r=2.4)
    # worn path from the plaza to the w1075793330 entrance
    m.ribbon("soil", [(fx + 1.5, fy + 0.8), (8.0, -2438.2), (8.4, -2437.0)], 1.5,
             z=lambda xs, ys: ground(xs, ys) + 0.04, color="#9a8d78")


def place(cell):
    yield from _lamps(cell, {"Васил Стефанов", "Тодор Хаджистанчев"})

    r = rng(cell, "place")
    fx, fy = FOUNTAIN
    for k, a in enumerate((30.0, 150.0, 270.0)):               # benches looking at the fountain
        ar = math.radians(a)
        x, y = fx + 2.0 * math.cos(ar), fy + 2.0 * math.sin(ar)
        rot = math.degrees(math.atan2(fy - y, fx - x))
        yield "furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0
    bx, by = fx + 2.4 * math.cos(math.radians(225)), fy + 2.4 * math.sin(math.radians(225))
    yield "furniture/bin_steel", bx, by, ground(bx, by) + .13, r.uniform(0, 360), 1.0