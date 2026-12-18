"""c16_-7 (Krastova vada village edge): garden frontages of the houses on Никола
Крушкин-Чолака — low concrete-post fence with two steel rails, a clipped hedge behind
it, gravel driveway through the gap to the front door; the mapped gate stays open.
The cell has no lamps at all in the data: six concrete-pole street lamps go up along
the gravel village street, two benches (one by the gate, one at the little pool),
and a wood deck around the pool.

Standalone: only ks imports, helpers copied into this file.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as shbox
from ks import D, ground, rng, surfaces
from ks import kit
from ks import roads as R

CELL = "c16_-7"

# --- sizes, metres -----------------------------------------------------------
FENCE_H = 1.02          # low village fence
POST = 0.10             # concrete post section
POST_STEP = 2.4
RAIL_T = 0.07           # steel rail section
HEDGE_W = 0.55          # hedge strip behind the fence
HEDGE_H = 1.5
DRIVE_W = 2.6           # gravel driveway
DRIVE_GAP = 1.5         # half width of the fence gap for the driveway
GATE_GAP = 1.9          # half width of a gap around a mapped gate
FENCE_OFF = 0.55        # fence line: metres inside the road edge
HEDGE_OFF = 1.75        # hedge line: metres inside the road edge
HEDGE_BACK = HEDGE_OFF - FENCE_OFF   # hedge stands this far behind the fence line
WALL_OFF = 0.45         # driveway starts this far from the wall
DECK_DZ = 0.12          # pool deck above the terrain

HOUSE_KINDS = ("detached", "semidetached_house", "house", "bungalow")
SKIP_IDS = set()
MAX_LEVELS = 3
GATES = [(1516.06, -2871.98)]          # D.points gate — keep it open
POOL_DECK = (1570.0, -2816.4, 1578.4, -2800.6)


def _bounds():
    return shbox(*D.cells[CELL]["bounds"])


def _polys():
    """Building outlines of this cell for the 'don't build inside / through' checks."""
    return [(Polygon(b["ring"]), b["id"]) for b in D.buildings if b["cell"] == CELL]


def _road_width(name, p, q):
    best = None
    for r in D.roads:
        if (r.get("tags") or {}).get("name") != name:
            continue
        L = LineString([pt[:2] for pt in r["pts"]])
        d = min(L.distance(Point(p)), L.distance(Point(q)))
        if best is None or d < best[0]:
            best = (d, r["width"])
    return best[1] if best else 6.0


def _frontages():
    """(b, p, q, n, s) of every house with room between its wall and the road:
    s = distance wall -> road edge."""
    out = []
    for b in D.buildings:
        if b["cell"] != CELL or b["id"] in SKIP_IDS:
            continue
        k = b["kind"]
        house = k in HOUSE_KINDS or (k == "yes" and b["levels"] <= 2 and b["area"] < 300)
        if not house or b["levels"] > MAX_LEVELS:
            continue
        best = None
        for e in b["edges"]:
            if e.get("party", 0) > .5:
                continue
            rd, nm = e.get("road_dist"), e.get("road")
            if rd is None or rd > 16 or not nm or nm == "service":
                continue
            if best is None or rd < best[0]:
                best = (rd, e)
        if best is None:
            continue
        rd, e = best
        ring = b["ring"]
        i = e["i"]
        p, q = np.array(ring[i][:2], float), np.array(ring[(i + 1) % len(ring)][:2], float)
        s = rd - _road_width(e["road"], p, q) / 2
        if s < 2.2:
            continue
        n = np.array(e["normal"], float)
        n = n / (np.linalg.norm(n) or 1)
        out.append((b, p, q, n, s))
    return out


def _runs(pts, bad):
    """Contiguous stretches of a dense polyline where no point is bad."""
    out, run = [], []
    for pt, b in zip(pts, bad):
        if not b:
            run.append(pt)
        elif len(run) > 1:
            out.append(run)
            run = []
    if len(run) > 1:
        out.append(run)
    return out


def _cut(pts, centers, radii):
    """Dense points that fall within any (center, radius) become bad."""
    bad = [False] * len(pts)
    for c, rad in zip(centers, radii):
        for j, (x, y) in enumerate(pts):
            if math.hypot(x - c[0], y - c[1]) < rad:
                bad[j] = True
    return bad


def _good(x, y, bx, own, polys):
    x0, y0, x1, y1 = bx.bounds
    if not (x0 + 1 < x < x1 - 1 and y0 + 1 < y < y1 - 1):
        return False
    if R.in_lane(x, y, .15):
        return False
    p = Point(x, y)
    for poly, bid in polys:
        if bid != own and poly.contains(p):
            return False
    return True


def _frontages_lod0(m, bx, lod):
    polys = _polys()
    for b, p, q, n, s in _frontages():
        L = float(np.linalg.norm(q - p))
        if L < 3:
            continue
        u = (q - p) / L
        off_f = s - FENCE_OFF
        A, B = p + n * off_f, q + n * off_f
        t = np.linspace(0, 1, max(int(L / .3), 8) + 1)
        pts = [tuple(A + (B - A) * tt) for tt in t]
        bad = [not _good(x, y, bx, b["id"], polys) for x, y in pts]
        # gaps: the driveway in the middle of the edge, and every mapped gate nearby
        C = p + u * (L / 2) + n * off_f
        centers, radii = [tuple(C)], [DRIVE_GAP]
        for g in GATES:
            g = np.array(g, float)
            v = B - A
            tt = float(np.clip(np.dot(g - A, v) / (np.dot(v, v) or 1), 0, 1))
            proj = A + v * tt
            if math.hypot(*(proj - g)) < 2.5:
                centers.append(tuple(proj))
                radii.append(GATE_GAP)
        bad = [a or c for a, c in zip(bad, _cut(pts, centers, radii))]
        hx, hy = -n[0] * HEDGE_BACK, -n[1] * HEDGE_BACK   # hedge stands behind the fence line
        for span in _runs(pts, bad):
            if len(span) < 2:
                continue
            (x0, y0), (x1, y1) = span[0], span[-1]
            # pull the ends in until every box corner of fence and hedge is safe
            fit = False
            for _ in range(len(span) + 1):
                ln0 = math.hypot(x1 - x0, y1 - y0)
                if ln0 < 1.2:
                    break
                ux, uy = (x1 - x0) / ln0, (y1 - y0) / ln0
                hw = HEDGE_W / 2 + .03
                e0 = e1 = True
                for end in (0, 1):
                    ex, ey = (x0, y0) if end == 0 else (x1, y1)
                    ax, ay = (-ux * .06, -uy * .06) if end == 0 else (ux * .06, uy * .06)
                    for sg in (1, -1):
                        cx, cy = ex + ax - uy * hw * sg, ey + ay + ux * hw * sg
                        if not _good(cx, cy, bx, b["id"], polys) or not _good(cx + hx, cy + hy, bx, b["id"], polys):
                            if end == 0:
                                e0 = False
                            else:
                                e1 = False
                if e0 and e1:
                    fit = True
                    break
                if not e0:
                    x0, y0 = x0 + ux * .3, y0 + uy * .3
                if not e1:
                    x1, y1 = x1 - ux * .3, y1 - uy * .3
            if not fit:
                continue
            ln = math.hypot(x1 - x0, y1 - y0)
            rot = math.degrees(math.atan2(y1 - y0, x1 - x0))
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            gz = (ground(x0, y0) + ground(x1, y1)) / 2
            # fence: two rails, posts every POST_STEP
            for rz in (.60, .90):
                m.box("metal_dark", (mx, my, gz + rz), (ln, RAIL_T, RAIL_T), rot, bottom=False)
            k = max(1, round(ln / POST_STEP))
            for j in range(k + 1):
                tt = j / k
                x, y = x0 + (x1 - x0) * tt, y0 + (y1 - y0) * tt
                m.box("concrete", (x, y, ground(x, y) + .04 + FENCE_H / 2), (POST, POST, FENCE_H), rot)
            # hedge: rounded clipped body with leaf picture, behind the fence line
            kit.hedge(m, [(x0 + hx, y0 + hy), (x1 + hx, y1 + hy)],
                      (ground(x0 + hx, y0 + hy), ground(x1 + hx, y1 + hy)), HEDGE_H, lod,
                      rng(b["id"], "hedge"), half=.30)
        # gravel driveway from the wall to just short of the road edge
        c0 = p + u * (L / 2 - DRIVE_W / 2) + n * WALL_OFF
        c1 = p + u * (L / 2 + DRIVE_W / 2) + n * WALL_OFF
        c2 = p + u * (L / 2 + DRIVE_W / 2) + n * (s - .25)
        c3 = p + u * (L / 2 - DRIVE_W / 2) + n * (s - .25)
        drive = Polygon([tuple(c) for c in (c0, c1, c2, c3)]).intersection(bx)
        if not drive.is_empty and drive.area > 2:
            m.drape("gravel", drive, .10)


def _pool_deck(m, bx):
    """Wood deck around the little pool, water left open."""
    water = surfaces(CELL).get("water")
    deck = shbox(*POOL_DECK)
    if water is not None:
        deck = deck.difference(water)
    deck = deck.intersection(bx)
    if deck.is_empty or deck.area < 2:
        return
    m.drape("wood", deck, DECK_DZ)


def build(cell, m, lod):
    if cell != CELL:
        return
    if lod <= 1:
        _frontages_lod0(m, _bounds(), lod)
        _pool_deck(m, _bounds())


def place(cell):
    """Concrete-pole lamps along the gravel village street (the data has none here),
    a bench by the gate and one at the pool."""
    for rid, spots in (("w1177222287", (30, 70, 108)), ("w1177222273", (16, 42, 66))):
        r = next((r for r in D.roads if r["id"] == rid), None)
        if r is None:
            continue
        L = LineString([pt[:2] for pt in r["pts"]])
        for s in spots:
            if s > L.length - 4:
                continue
            c = L.interpolate(s)
            p1, p2 = L.interpolate(max(s - 1, 0)), L.interpolate(min(s + 1, L.length))
            d = np.array([p2.x - p1.x, p2.y - p1.y])
            d = d / (np.linalg.norm(d) or 1)
            n = np.array([-d[1], d[0]])           # west side: the houses are there
            if n[0] > 0:
                n = -n
            x, y = c.x + n[0] * 3.9, c.y + n[1] * 3.9
            if R.in_lane(x, y):
                continue
            yield "lights/lamp_conc", x, y, ground(x, y) + .06, math.degrees(math.atan2(c.y - y, c.x - x)), .9
    for x, y, rot, dz in ((1519.0, -2868.0, 265, .06), (1574.2, -2815.6, 90, DECK_DZ)):
        if R.in_lane(x, y):
            continue
        yield "furniture/bench", x, y, ground(x, y) + dz, rot, 1.0