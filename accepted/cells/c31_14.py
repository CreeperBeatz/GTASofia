"""c31_14 - Centre / Sredets East, the interwar villa quarter east of Tsar Ivan Asen II.

What lives here, from the map and from the photos:
  - 1919-1945 two/three-storey houses and small rental apartments in deep gardens with big trees
  - 1930-1960 four/six-storey brick and plaster co-op blocks with shops on the main fronts
  - a 1978 six-storey and the 2006 flats on Tsar Ivan Asen II
  - kindergarten DGR "Magnolia" (w166219232) with its own fenced plot north-east of Mizia
  - two memorial plaques (Emanuil P. Dimitrov, Todor Samodumov) on house walls
  - no mapped benches, no mapped fences: the cell file adds the street life the data leaves empty

Place details built here:
  - low metal rail fence + gate around the kindergarten plot, sand pit, playground (via place())
  - memorial plaques on the house walls the data names
  - front gardens of some houses fenced with low wire (posts + two wires), clothes lines with
    laundry, raised vegetable beds, worn gravel paths from the door to the pavement
  - benches under the big trees on the pavements, a picnic table in one yard
Nothing stands in a traffic lane or inside a building; heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c31_14"
BX = D.cells[CELL]["bounds"]                      # 4400,1200,4600,1400

METAL = "#5f6a64"                                  # dark green-grey rail fence
WIRE = "#77716a"
WOOD = "#86643f"
LAUNDRY = ["#d8d3c4", "#b8c4cc", "#c9a08a", "#a9b39a", "#d3c3d0", "#e0d7b8"]


# ---------------------------------------------------------------- helpers
def pt(x, y, dz=0.0):
    return (float(x), float(y), float(ground(x, y)) + dz)


_HS = None


def _init():
    """building footprints of this cell, shrunk a little, for the 'not inside / not in lane' guard"""
    global _HS
    if _HS is None:
        _HS = [Polygon(b.ring).buffer(-.45) for b in D.buildings if b.cell == CELL]


def _ok(x, y, lane=True):
    """a free spot: inside the cell, out of the traffic lane, not inside a building"""
    _init()
    if not (BX[0] + .5 < x < BX[2] - .5 and BX[1] + .5 < y < BX[3] - .5):
        return False
    p = Point(x, y)
    if lane and R.in_lane(x, y):
        return False
    for g in _HS:
        if g.contains(p):
            return False
    return True


def _box_along(m, mat, a, b, z, w, h, color):
    """A rail/box from a to b (2D), bottom at z, cross-section w x h, coloured."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < .05:
        return
    m.box(mat, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + h / 2), (L, w, h), math.degrees(math.atan2(dy, dx)), color)


def _fence(m, pts, h=1.5, color=METAL, gaps=(), post_every=2.4, rails=(.45, 1.28)):
    """Rail fence along a polyline: square posts + horizontal rails. gaps=[(seg_i, t0, t1)]."""
    for si in range(len(pts) - 1):
        a, b = pts[si], pts[si + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < .2:
            continue
        n = max(1, round(L / post_every))
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if any(si == g and g0 - .06 <= t <= g1 + .06 for g, g0, g1 in gaps):
                continue
            m.box("metal_dark", pt(x, y, h / 2), (.07, .07, h), 0, color)
        for k in range(n):                             # rails in pieces, skipping gates, following ground
            t0, t1 = k / n, (k + 1) / n
            mid = (t0 + t1) / 2
            if any(si == g and g0 - .02 <= mid <= g1 + .02 for g, g0, g1 in gaps):
                continue
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            for rv in rails:
                z0, z1 = float(ground(*p0)) + rv, float(ground(*p1)) + rv
                dx, dy = p1[0] - p0[0], p1[1] - p0[1]
                LL = math.hypot(dx, dy) or 1
                nx, ny = -dy / LL * .02, dx / LL * .02
                m.quad("metal_dark",
                       (p0[0] - nx, p0[1] - ny, z0), (p1[0] - nx, p1[1] - ny, z0),
                       (p1[0] + nx, p1[1] + ny, z1), (p0[0] + nx, p0[1] + ny, z1), color=color)


def _wire_fence(m, pts, h=.75, color=WIRE):
    """low garden fence: thin posts + two wires"""
    for si in range(len(pts) - 1):
        a, b = pts[si], pts[si + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < .2:
            continue
        n = max(1, round(L / 2.0))
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not _ok(x, y):
                continue
            m.tube("metal_dark", [pt(x, y, 0), pt(x, y, h)], .02, 5, color=color)
        for rv in (.38, h - .04):
            if _ok((a[0] + b[0]) / 2, (a[1] + b[1]) / 2):
                m.tube("metal", [pt(*a, rv), pt(*b, rv)], .007, 4, color=color)


def _path(m, a, b, w=1.1):
    """worn gravel path strip from a to b on the ground"""
    for p in (a, b):
        if not (BX[0] + 1 < p[0] < BX[2] - 1 and BX[1] + 1 < p[1] < BX[3] - 1):
            return
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    ring = [(a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny), (a[0] + nx, a[1] + ny)]
    m.polygon("gravel", ring, lambda xs, ys: ground(xs, ys) + .03, color="#c9c2b2")


def _clothesline(m, c, along, L=6.0, h=1.9):
    """two posts + a wire, with a few pieces of laundry"""
    if not (_ok(c[0] - along[0] * L / 2, c[1] - along[1] * L / 2) and _ok(c[0] + along[0] * L / 2, c[1] + along[1] * L / 2)):
        return
    a = (c[0] - along[0] * L / 2, c[1] - along[1] * L / 2)
    b = (c[0] + along[0] * L / 2, c[1] + along[1] * L / 2)
    for p in (a, b):
        m.tube("metal_dark", [pt(*p, 0), pt(*p, h)], .03, 6, color="#6a6f6c")
    m.tube("metal", [pt(*a, h - .05), pt(*b, h - .05)], .008, 4, color="#8a8f8c")
    r = rng(c[0], c[1], "laundry")
    for k in range(r.randint(2, 4)):
        t = .15 + .7 * (k + r.random() * .5) / 4
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = float(ground(x, y))
        wd, ht = r.uniform(.6, 1.0), r.uniform(.8, 1.3)
        m.quad("fabric", (x - along[0] * wd / 2, y - along[1] * wd / 2, z + h - .12 - ht),
               (x + along[0] * wd / 2, y + along[1] * wd / 2, z + h - .12 - ht),
               (x + along[0] * wd / 2, y + along[1] * wd / 2, z + h - .12),
               (x - along[0] * wd / 2, y - along[1] * wd / 2, z + h - .12), color=r.choice(LAUNDRY))


def _raised_bed(m, c, along, cross, L=2.4, W=1.0, h=.32):
    """wood-framed vegetable bed"""
    a = (c[0] - along[0] * L / 2 - cross[0] * W / 2, c[1] - along[1] * L / 2 - cross[1] * W / 2)
    b = (c[0] + along[0] * L / 2 - cross[0] * W / 2, c[1] + along[1] * L / 2 - cross[1] * W / 2)
    cc = (c[0] + along[0] * L / 2 + cross[0] * W / 2, c[1] + along[1] * L / 2 + cross[1] * W / 2)
    d = (c[0] - along[0] * L / 2 + cross[0] * W / 2, c[1] - along[1] * L / 2 + cross[1] * W / 2)
    if not all(_ok(*p) for p in (a, b, cc, d)):
        return
    z = float(ground(*c))
    for p, q in ((a, b), (b, cc), (cc, d), (d, a)):
        _box_along(m, "wood", p, q, z, .06, h, WOOD)
    m.polygon("soil", [a, b, cc, d], z + h - .06)


# ---------------------------------------------------------------- pieces
def _kindergarten(m):
    areas = [a for a in D.in_cell("areas", CELL) if (a.get("tags") or {}).get("amenity") == "kindergarten"]
    if not areas:
        return None
    ring = [(min(max(p[0], BX[0] + .5), BX[2] - .5), p[1]) for p in areas[0]["ring"]]
    b = D.by_id["w166219232"]
    bpoly = Polygon(b.ring)
    # fence the whole plot; gate in the middle of the west side (towards Mizia)
    gaps = []
    for i in range(len(ring) - 1):
        a, c = ring[i], ring[i + 1]
        if (a[0] + c[0]) / 2 < 4570 and a[1] < 1392:                   # west side
            gaps.append((i, .3, .7))
            break
    _fence(m, ring + [ring[0]], h=1.5, gaps=gaps, post_every=2.2)
    # sand pit in the free north-east part of the plot
    pit = [(4589.5, 1382.5), (4592.5, 1382.8), (4592.8, 1385.2), (4589.8, 1384.9)]
    if all(bpoly.contains(Point(*p)) is False and shapely.Polygon(ring).contains(Point(*p)) for p in pit):
        z = float(ground(4591.2, 1383.8))
        m.polygon("sand", pit, z + .02)
        for i in range(4):
            _box_along(m, "wood", pit[i], pit[(i + 1) % 4], z, .08, .18, WOOD)
    return [(4591.0, 1380.5), (4587.0, 1386.5), (4595.5, 1377.0)]


def _plaques(m):
    """the two memorial plaques the data names, on the nearest house wall"""
    for p in D.points.get("memorial", []):
        if p.get("cell") != CELL:
            continue
        best = None
        for b in D.buildings:
            cx = sum(q[0] for q in b.ring) / len(b.ring)
            cy = sum(q[1] for q in b.ring) / len(b.ring)
            if math.hypot(p["x"] - cx, p["y"] - cy) > 30:
                continue
            Rr = b.ring
            for i in range(len(Rr)):
                a, c = np.array(Rr[i]), np.array(Rr[(i + 1) % len(Rr)])
                q = np.array([p["x"], p["y"]])
                t = float(np.clip(np.dot(q - a, c - a) / max(np.dot(c - a, c - a), 1e-9), 0, 1))
                cp = a + (c - a) * t
                d = float(np.hypot(*(q - cp)))
                if best is None or d < best[0]:
                    nrm = np.array([c[1] - a[1], a[0] - c[0]])
                    nrm = nrm / (np.hypot(*nrm) or 1)
                    best = (d, cp, nrm, math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])))
        if best is None or best[0] > 12:
            continue
        d, cp, nrm, ang = best
        if float(np.dot(nrm, np.array([p["x"], p["y"]]) - cp)) < 0:
            nrm = -nrm
        x, y = cp[0] + nrm[0] * .09, cp[1] + nrm[1] * .09
        z = float(ground(x, y)) + 2.0
        m.box("stone", (x, y, z), (.62, .10, .46), ang, "#b6ae9e")                        # stone plate
        m.box("metal_dark", (x + nrm[0] * .035, y + nrm[1] * .035, z), (.5, .05, .34), ang, "#5d564a")   # bronze inset


def _gardens(m, r):
    """front gardens of some houses: low wire fence, clothes line, vegetable bed, worn path"""
    cands = []
    for b in D.buildings:
        if b.cell != CELL or b.kind not in ("detached", "semidetached_house"):
            continue
        for e in b.edges:
            if (e.get("party") or 0) < .5 and e.get("road") and 6 < (e.get("road_dist") or 99) < 16 and e["len"] > 7:
                cands.append((b, e))
                break
    r.shuffle(cands)
    for b, e in cands[:6]:
        i = e["i"]
        a, c = np.array(b.ring[i]), np.array(b.ring[(i + 1) % len(b.ring)])
        nrm = np.array([c[1] - a[1], a[0] - c[0]])
        nrm = nrm / (np.hypot(*nrm) or 1)
        if float(np.dot(nrm, np.array(e["normal"]))) < 0:
            nrm = -nrm
        d = e.get("road_dist") or 10
        along = (c - a) / (np.hypot(*(c - a)) or 1)
        mid = (a + c) / 2
        # low wire fence 2.4 m out from the wall, cut where a car would need the room
        f0 = (a[0] + nrm[0] * 2.4, a[1] + nrm[1] * 2.4)
        f1 = (c[0] + nrm[0] * 2.4, c[1] + nrm[1] * 2.4)
        fm = ((f0[0] + f1[0]) / 2, (f0[1] + f1[1]) / 2)
        q = R.clear([(*f0, 0), (*f1, 0)], .3)
        if q and q[0] and math.dist(q[0][0], q[0][-1]) > 3 and _ok(*fm):
            _wire_fence(m, [tuple(q[0][0]), tuple(q[0][-1])], h=.75)
        # worn path from the door side to the pavement
        p0 = (mid[0] + nrm[0] * .4, mid[1] + nrm[1] * .4)
        p1 = (mid[0] + nrm[0] * max(2.0, d - 1.6), mid[1] + nrm[1] * max(2.0, d - 1.6))
        _path(m, p0, p1, 1.1)
        if r.random() < .7:
            cc = (mid[0] + nrm[0] * 4.6 + along[0] * 2.0, mid[1] + nrm[1] * 4.6 + along[1] * 2.0)
            if _ok(*cc):
                _clothesline(m, cc, tuple(along))
        if r.random() < .6:
            cb = (mid[0] + nrm[0] * 4.2 - along[0] * 2.2, mid[1] + nrm[1] * 4.2 - along[1] * 2.2)
            if _ok(*cb):
                _raised_bed(m, cb, tuple(along), tuple(nrm))


def _tyres(m):
    """a couple of tyre stacks / planters in the yards"""
    for k, (x, y) in enumerate([(4478.5, 1219.5), (4436.0, 1296.0), (4517.5, 1373.0)]):
        if not all(_ok(x + .45 * math.cos(a), y + .45 * math.sin(a)) for a in np.arange(0, 2 * math.pi, math.pi / 2)):
            continue
        z = float(ground(x, y))
        for t in range(2 + (k % 2)):
            m.revolve("rubber", [(.30, .02 + .16 * t), (.38, .02 + .16 * t), (.38, .16 + .16 * t), (.30, .16 + .16 * t)],
                      (x, y, z), 8, color="#3d3f3e")


# ---------------------------------------------------------------- module API
_TOYS = None


def build(cell, m, lod):
    global _TOYS
    if lod > 0:
        return                                             # far view: the props carry it
    r = rng(cell, "details")
    _TOYS = _kindergarten(m)
    _plaques(m)
    _gardens(m, r)
    _tyres(m)


def place(cell):
    """benches under the big trees, the kindergarten equipment, a picnic table"""
    r = rng(cell, "place")
    bx = D.cells[cell]["bounds"]
    S = surfaces(cell)
    roads = [rr for rr in D.in_cell("roads", cell) if rr.get("kind") in ("residential", "tertiary", "secondary", "primary")]

    def surf(x, y):
        for k in ("pavement", "path_paved", "path_unpaved", "grass", "yard"):
            g = S.get(k)
            if g is not None and g.contains(Point(x, y)):
                return k
        return None

    def zof(x, y):
        return float(ground(x, y)) + (.13 if surf(x, y) in ("pavement", "path_paved") else 0.0)

    # benches under big crowns, turned towards the street
    trees = [t for t in D.points.get("tree", []) if t.get("cell") == cell and (t.get("crown") or 0) >= 8]
    r.shuffle(trees)
    n = 0
    for t in trees:
        if n >= 6:
            break
        x, y = t["x"], t["y"]
        if not (bx[0] + 3 < x < bx[2] - 3 and bx[1] + 3 < y < bx[3] - 3):
            continue
        best = None
        for rr in roads:
            g = LineString(rr["pts"])
            d = g.distance(Point(x, y))
            if d < 30 and (best is None or d < best[0]):
                best = (d, g)
        if best is None:
            continue
        g = best[1]
        cp = g.interpolate(g.project(Point(x, y)))
        vx, vy = x - cp.x, y - cp.y
        L = math.hypot(vx, vy) or 1
        bx2, by2 = x + vx / L * 1.6, y + vy / L * 1.6
        if R.in_lane(bx2, by2):
            continue
        k = surf(bx2, by2)
        if k not in ("pavement", "grass", "yard"):
            continue
        rot = math.degrees(math.atan2(cp.y - by2, cp.x - bx2))
        yield "furniture/bench", bx2, by2, zof(bx2, by2), rot, .95 + .1 * r.random()
        n += 1

    # kindergarten playground
    b = D.by_id["w166219232"]
    bpoly = Polygon(b.ring)
    for i, (x, y) in enumerate(_TOYS or [(4591.0, 1380.5), (4587.0, 1386.5), (4595.5, 1377.0)]):
        if bpoly.contains(Point(x, y)):
            continue
        name = ("furniture/slide", "furniture/swing", "furniture/climbing_frame")[i % 3]
        yield name, x, y, float(ground(x, y)), r.uniform(0, 360), 1.0

    # picnic tables in two courtyards
    for (x, y) in [(4456.5, 1231.5), (4437.5, 1295.5)]:
        if surf(x, y) in ("yard", "grass") and not R.in_lane(x, y):
            yield "furniture/picnic_table", x, y, float(ground(x, y)), r.uniform(0, 360), 1.0