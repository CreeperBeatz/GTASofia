"""c05_-6: the sports ground on the edge of Boyana - sports hall, football pitch,
woodland, grass paths. What the generic ground leaves open: a paved forecourt in
front of the hall, a worn path from it across to the pitch and the benches people
put by the path, and one waste bin by the hall door."""
import math
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes (m) ----
FORE_COURT_D = 6.5          # depth of the paved apron in front of the hall door
FORE_COURT_W = 10.0         # width of the apron
PATH_W = 1.3                # worn gravel path to the pitch
PATH_DZ = 0.08              # a worn path lies just above the grass (0.06), under the pavement (0.13)


def _out(p0, p1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1.0
    return (dy / L, -dx / L), L                      # outward for a counter-clockwise ring


def _door(b):
    """Door point of a building: entrance in the data if there is one, else the
    middle bay of the main edge (what the arch modules do)."""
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


def _area(cell, kind):
    for a in D.in_cell("areas", cell):
        if a.get("kind") == kind and a.get("ring"): return Polygon(a["ring"])
    return None


def _carriageway(cell):
    u = None
    for cls, g in surfaces(cell).items():
        if cls in ("carriageway", "water", "building", "tram_bed"):
            u = g if u is None else u.union(g)
    return u


def build(cell, m, lod):
    if lod > 0: return
    hall = D.by_id.get("w498223890")
    if hall is None: return
    P, nrm, L = _door(hall)
    car = _carriageway(cell)
    # paved forecourt in front of the hall door, but never on top of the road
    Q = (P[0] + nrm[0] * FORE_COURT_D, P[1] + nrm[1] * FORE_COURT_D)
    dx, dy = Q[0] - P[0], Q[1] - P[1]
    Lf = math.hypot(dx, dy) or 1.0
    px, py = -dy / Lf * min(FORE_COURT_W, L * 0.6) / 2, dx / Lf * min(FORE_COURT_W, L * 0.6) / 2
    court = Polygon([(P[0] - px, P[1] - py), (Q[0] - px, Q[1] - py), (Q[0] + px, Q[1] + py), (P[0] + px, P[1] + py)])
    if car is None or not car.intersects(court):
        _strip(m, P, Q, min(FORE_COURT_W, L * 0.6), "paving_slab", 0.12)
    # worn gravel path from the forecourt over to the pitch, so grass does not grow
    # in the middle where people walk to the hall and the goals
    pitch = _area(cell, "leisure=pitch")
    if pitch is not None:
        c = pitch.representative_point()
        mid = (Q[0] + c.x) / 2, (Q[1] + c.y) / 2
        _strip(m, Q, (mid[0], mid[1]), PATH_W, "gravel", PATH_DZ)
        _strip(m, (mid[0], mid[1]), (c.x, c.y), PATH_W, "gravel", PATH_DZ)
    # and a short spur back to the small house at the north end of the cell
    h2 = D.by_id.get("m1927917343")
    if h2 is not None:
        P2, n2, _ = _door(h2)
        _strip(m, Q, (P2[0] + n2[0] * 1.5, P2[1] + n2[1] * 1.5), PATH_W, "gravel", PATH_DZ)


def place(cell):
    """Benches by the forecourt and the path, a bin by the hall door."""
    hall = D.by_id.get("w498223890")
    if hall is None: return
    P, nrm, L = _door(hall)
    Q = (P[0] + nrm[0] * FORE_COURT_D, P[1] + nrm[1] * FORE_COURT_D)
    pitch = _area(cell, "leisure=pitch")
    c = pitch.representative_point() if pitch is not None else Q
    # bench at the forecourt edge looking at the pitch
    px, py = -nrm[1], nrm[0]
    for k, (sx, sy) in enumerate(((0.9, -0.4), (-0.9, -0.4))):
        x, y = Q[0] + px * sx * 3.0 + nrm[0] * 0.6, Q[1] + py * sy * 3.0 + nrm[1] * 0.6
        if not cell_box(cell).buffer(2).contains(Point(x, y)): continue
        if R.in_lane(x, y, 0.3):                              # never stand a bench in the road
            q = R.push_out(x, y, 0.6)
            if q is None or math.dist(q, (x, y)) > 3: continue
            x, y = q
        rot = math.degrees(math.atan2(c.y - y, c.x - x))          # props face +x at rot 0
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.12, rot, 1.0
    # bin by the hall door, on the side away from the forecourt
    x, y = P[0] - px * 2.2, P[1] - py * 2.2
    if not R.in_lane(x, y, 0.3): yield "furniture/bin_steel", x, y, ground(x, y), 0.0, 1.0
