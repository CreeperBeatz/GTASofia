"""c05_-8: the church of the Ascension and Boyana cemetery park (Гробищен парк Бояна).
What is missing around the church: a paved forecourt with two flower beds and the
benches of a cemetery, an info board by the cemetery office, and a worn gravel path
from the forecourt into the park where the gravel paths wear in."""
import math
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FORE_D = 6.0                # depth of the church forecourt
FORE_W = 9.0                # width of the forecourt
BED_L, BED_W = 3.0, 1.2     # flower beds flanking the forecourt
PATH_W = 1.4
PATH_DZ = 0.08
SOIL_DZ = 0.10              # the bed of a flower bed, as ground.areas lays it
KERB_H = 0.18
FLOWERS = ("#8d4a52", "#96793f", "#b5ac9e", "#7c465a", "#5f4a70", "#8f4634", "#6d7a4c")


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


def _rect(P, Q, width):
    dx, dy = Q[0] - P[0], Q[1] - P[1]
    L = math.hypot(dx, dy)
    if L < 0.5: return None
    px, py = -dy / L * width / 2, dx / L * width / 2
    return Polygon([(P[0] - px, P[1] - py), (Q[0] - px, Q[1] - py), (Q[0] + px, Q[1] + py), (P[0] + px, P[1] + py)])


def _strip(m, P, Q, width, mat, dz):
    g = _rect(P, Q, width)
    if g is not None: m.drape(mat, g, dz=dz, step=2)
    return g


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a clump of flowers, as ground.areas does."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        a, b = (x - dx, y - dy, z), (x + dx, y + dy, z)
        c, d = (x + dx, y + dy, z + h), (x - dx, y - dy, z + h)
        m.quad("plastic", a, b, c, d, color)
        m.quad("plastic", d, c, b, a, color)


def _bed(m, g, r):
    """A flower bed: soil, low kerb, clumps of flowers."""
    m.drape("soil", g, SOIL_DZ, 2)
    ring = list(g.exterior.coords)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)], ring,
            z=lambda xs, ys: ground(xs, ys), closed=True, caps=False)
    inner = g.buffer(-.25)
    if inner.is_empty: return
    x0, y0, x1, y1 = inner.bounds
    for _ in range(14):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        if inner.contains(Point(cx, cy)):
            _clump(m, cx, cy, ground(cx, cy) + SOIL_DZ, r.uniform(.3, .5), r.uniform(.18, .3), r.choice(FLOWERS))


def _carriageway(cell):
    """Only the surfaces cars drive on; the building surface includes the church
    plot itself and must not count as a lane (its sliver at the door is the terrace)."""
    u = None
    for cls, g in surfaces(cell).items():
        if cls in ("carriageway", "water", "tram_bed"):
            u = g if u is None else u.union(g)
    return u


def _side_of(ch, P, nrm, depth):
    """Forecourt on the door side if the road does not run through it, else on the
    garden side of the church; None when neither is free."""
    car = _carriageway(_cell_of(ch))
    w = min(FORE_W, 0.8 * max(e["len"] for e in ch.edges))
    body = Polygon(ch.ring)
    for side in (1, -1):
        Q = (P[0] + nrm[0] * depth * side, P[1] + nrm[1] * depth * side)
        g = _rect(P, Q, w)
        if g is None: continue
        # a lane blocks outright; the plot only blocks when the court really lands on it
        if (car is not None and car.intersects(g)) or body.intersection(g).area > 1.0: continue
        return P, Q, w, g
    return None, None, w, None


def _cell_of(b): return b.get("cell")


def build(cell, m, lod):
    if lod > 0: return
    ch = D.by_id.get("w402534244")
    if ch is None: return
    P, nrm, L = _door(ch)
    w0 = min(FORE_W, L * 0.8)
    P0, Q, w, court = _side_of(ch, P, nrm, FORE_D)
    if court is not None:
        # keep the court off the archetype's terrace paving so the two never lie in one plane
        m.drape("paving_slab", court.difference(Polygon(ch.ring)), dz=0.13, step=2)
        # two flower beds flanking the forecourt, with a low kerb and flowers
        r = rng(cell, "bed")
        dx, dy = Q[0] - P0[0], Q[1] - P0[1]
        Lf = math.hypot(dx, dy) or 1.0
        px, py = -dy / Lf * w / 2, dx / Lf * w / 2
        cx, cy = (P0[0] + Q[0]) / 2, (P0[1] + Q[1]) / 2
        for sgn in (1, -1):
            bx, by = cx + px * 1.8 * sgn, cy + py * 1.8 * sgn
            ax, ay = bx - dx / Lf * BED_L / 2, by - dy / Lf * BED_L / 2
            g = _rect((ax, ay), (bx + dx / Lf * BED_L, by + dy / Lf * BED_L), BED_W)
            if g is not None: _bed(m, g, r)
        # worn gravel path from the outer end of the forecourt into the park
        park = None
        for a in D.in_cell("areas", cell):
            if a.get("kind") == "landuse=cemetery" and a.get("ring"): park = Polygon(a["ring"])
        if park is not None:
            c = park.representative_point()
            vx, vy = c.x - Q[0], c.y - Q[1]
            vl = math.hypot(vx, vy) or 1.0
            _strip(m, Q, (Q[0] + vx / vl * 14, Q[1] + vy / vl * 14), PATH_W, "gravel", PATH_DZ)


def place(cell):
    """Benches on the forecourt (the side build() actually paved), an info board and
    a bin by the cemetery office - none of them in a traffic lane."""
    ch = D.by_id.get("w402534244")
    if ch is None: return
    P, nrm, L = _door(ch)
    P0, Q, w, court = _side_of(ch, P, nrm, FORE_D)
    if court is not None:
        dx, dy = Q[0] - P0[0], Q[1] - P0[1]
        Lf = math.hypot(dx, dy) or 1.0
        px, py = -dy / Lf * w / 2, dx / Lf * w / 2
        # two benches at the sides of the forecourt, turned towards the church
        for sgn in (1, -1):
            x, y = Q[0] + px * 0.72 * sgn, Q[1] + py * 0.72 * sgn
            if not cell_box(cell).buffer(2).contains(Point(x, y)): continue
            rot = math.degrees(math.atan2(P0[1] - y, P0[0] - x))
            yield "furniture/bench_iron", x, y, ground(x, y) + 0.13, rot, 1.0
    # cemetery office / entrance: info board and a bin
    off = D.by_id.get("w402534252")
    if off is not None:
        O, on, OL = _door(off)
        x, y = O[0] + on[0] * 2.0, O[1] + on[1] * 2.0
        if not R.in_lane(x, y, 0.3):
            yield "furniture/info_board", x, y, ground(x, y), math.degrees(math.atan2(-on[1], -on[0])), 1.0
            x2, y2 = x - on[1] * 1.6, y + on[0] * 1.6
            if not R.in_lane(x2, y2, 0.3):
                yield "furniture/bin_steel", x2, y2, ground(x2, y2), 0.0, 1.0
