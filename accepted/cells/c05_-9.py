"""c05_-9: the villa street 732-ра and its side lanes on the Boyana slope.
The data gives the plots (fences, brick walls), the houses and the trees; what the
generic ground leaves open is the lived-in layer: worn paved paths from the pavement
to each front door, the letter box at the gate, and in the fenced back yards the
terrace, the table and the clothes line every villa here has."""
import math
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.2                # paved path from pavement to front door
PATH_DZ = 0.10
TERRACE = (3.6, 2.4)        # back-yard terrace
LINE_H = 1.85               # clothes line height
GARAGE_PAD = (4.0, 2.6)     # gravel in front of a garage door


def _out(p0, p1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1.0
    return (dy / L, -dx / L), L


def _door(b):
    ring = b.ring
    ed = b.get("entrances") or []
    i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i") or 0
    p0, p1 = ring[i], ring[(i + 1) % len(ring)]
    (nx, ny), L = _out(p0, p1)
    n = max(1, round(L / 3.4)); s = L / n
    t = min(max((n // 2) * s + s / 2, 0.6), L - 0.6) / L
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t), (nx, ny), L


def _strip(m, P, Q, width, mat, dz):
    dx, dy = Q[0] - P[0], Q[1] - P[1]
    L = math.hypot(dx, dy)
    if L < 0.5: return
    px, py = -dy / L * width / 2, dx / L * width / 2
    g = Polygon([(P[0] - px, P[1] - py), (Q[0] - px, Q[1] - py), (Q[0] + px, Q[1] + py), (P[0] + px, P[1] + py)])
    m.drape(mat, g, dz=dz, step=2)


def _rect_poly(c, ux, uy, vx, vy, su, sv):
    return Polygon([(c[0] + ux * su + vx * sv, c[1] + uy * su + vy * sv)
                    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def _hard(cell, skip):
    """Buildings and water a detail must not stand in."""
    out = []
    for b in D.in_cell("buildings", cell):
        if b.id == skip: continue
        out.append(Polygon(b.ring).buffer(0.4))
    for cls, g in surfaces(cell).items():
        if cls in ("water", "building"): out.append(g)
    return out


def _free(pt, cell, hard, box):
    if not box.buffer(1.0).contains(Point(pt)): return False
    if any(g.contains(Point(pt)) for g in hard): return False
    return not R.in_lane(pt[0], pt[1], 0.3)


def _road_end(P, cell):
    """Nearest point on a real street, just outside its carriageway."""
    best = None
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "living_street", "service", "unclassified"): continue
        if not r.get("pts"): continue
        ln = LineString(r["pts"]); w = r.get("width") or 6.0
        q = ln.interpolate(ln.project(Point(P)))
        d = math.dist((q.x, q.y), P)
        if d > 50: continue
        if best is None or d < best[0]: best = (d, q, w)
    if best is None: return None
    d, q, w = best
    vx, vy = P[0] - q.x, P[1] - q.y
    vl = math.hypot(vx, vy) or 1.0
    off = w / 2 + 0.8
    return (q.x + vx / vl * off, q.y + vy / vl * off), math.degrees(math.atan2(q.y - P[1], q.x - P[0]))


def build(cell, m, lod):
    if lod > 0: return
    box = cell_box(cell)
    hard = _hard(cell, None)
    houses = [b for b in D.in_cell("buildings", cell)
              if b.get("kind") in ("house", "detached") and (b.levels or 1) <= 3 and b.area >= 60]
    for b in houses:
        r = rng(b.id, "front")
        P, nrm, L = _door(b)
        # paved path from the pavement to the front door
        if r.random() < 0.6:
            end = _road_end(P, cell)
            if end:
                Q, ang = end
                ok = True
                for t in (0.25, 0.5, 0.75):
                    sx, sy = P[0] + (Q[0] - P[0]) * t, P[1] + (Q[1] - P[1]) * t
                    if any(g.contains(Point(sx, sy)) for g in hard): ok = False; break
                if ok:
                    _strip(m, (P[0] + nrm[0] * 0.4, P[1] + nrm[1] * 0.4), Q, PATH_W, "paving_slab", PATH_DZ)
        # back yard: terrace and clothes line, where the plot is deep enough
        ring = Polygon(b.ring)
        C = ring.centroid
        dx, dy = C.x - P[0], C.y - P[1]
        vl = math.hypot(dx, dy) or 1.0
        ux, uy = dx / vl, dy / vl                      # from door to heart of the plot
        vx, vy = -uy, ux
        # just behind the back wall of the house: walk out from the centroid until
        # the ray leaves the outline, then step onto the yard
        ray = LineString([(C.x, C.y), (C.x + ux * 25, C.y + uy * 25)])
        ex = ray.intersection(Polygon(b.ring).exterior)
        ds = []
        if not ex.is_empty:
            for g in (ex.geoms if hasattr(ex, "geoms") else [ex]): ds.append(math.hypot(g.x - C.x, g.y - C.y))
        dout = max(ds) if ds else 6.0
        c2 = (C.x + ux * (dout + TERRACE[1] / 2 + 0.5), C.y + uy * (dout + TERRACE[1] / 2 + 0.5))
        g = _rect_poly(c2, vx, vy, ux, uy, TERRACE[0] / 2, TERRACE[1] / 2)
        pts = [(c2[0] + vx * a + ux * b2, c2[1] + vy * a + uy * b2) for a, b2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if all(_free(p, cell, hard, box) for p in pts) and r.random() < 0.45:
            m.drape("paving", g, dz=0.06, step=2)
            # clothes line across the terrace
            h1 = ground(c2[0] - vx * 1.5, c2[1] - vy * 1.5)
            h2 = ground(c2[0] + vx * 1.5, c2[1] + vy * 1.5)
            for s, hz in ((-1.5, h1), (1.5, h2)):
                x, y = c2[0] + vx * s, c2[1] + vy * s
                m.tube("metal_dark", [(x, y, hz - 0.1), (x, y, hz + LINE_H)], 0.03, sides=5)
            m.tube("metal", [(c2[0] - vx * 1.5, c2[1] - vy * 1.5, h1 + LINE_H), (c2[0] + vx * 1.5, c2[1] + vy * 1.5, h2 + LINE_H)], 0.012, sides=4)
        # gravel apron in front of a garage door
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "garage": continue
        e = max(b.edges, key=lambda e: e["len"])
        if e["party"] > 0.5: continue
        i = e["i"]; ring = b.ring
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        (nx, ny), L = _out(p0, p1)
        P = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        Q = (P[0] + nx * GARAGE_PAD[1], P[1] + ny * GARAGE_PAD[1])
        if _free(Q, cell, hard, box): _strip(m, P, Q, GARAGE_PAD[0], "gravel", 0.05)


def place(cell):
    """Letter boxes at the street end of half of the front paths."""
    box = cell_box(cell)
    hard = _hard(cell, None)
    n = 0
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "detached") or (b.levels or 1) > 3 or b.area < 60: continue
        r = rng(b.id, "front")
        if r.random() >= 0.6: continue
        P, nrm, L = _door(b)
        end = _road_end(P, cell)
        if not end: continue
        Q, ang = end
        # the letter box stands by the gate, to the side of the path
        vx, vy = -nrm[1], nrm[0]
        x, y = Q[0] + vx * 1.1 - (Q[0] - P[0]) / math.dist(Q, P) * 0.8, Q[1] + vy * 1.1 - (Q[1] - P[1]) / math.dist(Q, P) * 0.8
        if not _free((x, y), cell, hard, box): continue
        yield "furniture/postbox", x, y, ground(x, y), math.degrees(math.atan2(-nrm[1], -nrm[0])), 1.0
        n += 1
        if n >= 8: return
