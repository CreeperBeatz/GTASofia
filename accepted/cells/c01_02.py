"""c01_02: the Бъкстон panel-block courtyards (blocks 25-28, 37, 38, 160, tower 25).

What the map data leaves empty and the courtyards really have: worn slab paths from every
staircase entrance to the pavement, cross-paths between the blocks, iron benches and bike
racks by the entrances, a bin or two where the waste points are not. All deterministic.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10            # paths stand 4 cm over the yard (0.06) and under the pavement (0.13)
PATH_W = 1.8
STEP = 2.0
MAXLEN = 34.0

# surfaces a path may cross, and surfaces where it stops (already paved / not walkable)
_STOP = ("pavement", "path_paved", "cycleway", "steps", "parking", "playground", "cut")


def _unions(cell):
    sf = surfaces(cell)
    g = lambda ks: [sf[k] for k in ks if sf.get(k) is not None and not sf[k].is_empty]
    blocked = unary_union(g(("building", "tram_bed", "water", "pitch", "flowerbed", "wood"))) if g(("building", "tram_bed", "water", "pitch", "flowerbed", "wood")) else None
    stop = unary_union(g(_STOP)) if g(_STOP) else None
    for q in (blocked, stop):
        if q is not None: shapely.prepare(q)
    return blocked, stop


def _doors(cell):
    """(x, y, nx, ny) of every doorway of the residential buildings: mapped entrances, else the main edge."""
    out = []
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") in ("garage", "garages", "shed", "static_caravan", "carport", "roof"): continue
        ring = b["ring"]; n = len(ring)
        for e in (b.get("entrances") or []):
            i = e.get("edge")
            if i is None or i >= n: continue
            p, q = ring[i], ring[(i + 1) % n]
            L = math.dist(p, q) or 1.0
            t = min(max(float(e.get("at") or L / 2), 1.0), L - 1.0)
            ed = b["edges"][i]
            nx, ny = ed["normal"]
            out.append((p[0] + (q[0] - p[0]) / L * t, p[1] + (q[1] - p[1]) / L * t, nx, ny))
        if not (b.get("entrances") or []):
            ed = b.main_edge()
            if not ed or ed.get("party", 0) > .5: continue
            i = ed["i"]; p, q = ring[i], ring[(i + 1) % n]
            out.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, *ed["normal"]))
    return out


def _paths(cell, m, lod):
    """Worn slab paths from every door; returns the polylines for the props."""
    blocked, stop = _unions(cell)
    box = cell_box(cell)
    lines = []
    for k, (x, y, nx, ny) in enumerate(_doors(cell)):
        r = rng(cell, "path", k)
        ang = math.atan2(ny, nx)
        pts = [(x + nx * 1.0, y + ny * 1.0)]
        w = PATH_W * r.uniform(.85, 1.1)
        for _ in range(int(MAXLEN / STEP)):
            ang += math.radians(r.uniform(-7, 7))
            cx, cy = pts[-1][0] + math.cos(ang) * STEP, pts[-1][1] + math.sin(ang) * STEP
            p = Point(cx, cy)
            if not box.buffer(-2).contains(p): break
            if blocked is not None and blocked.contains(p): break
            if stop is not None and stop.contains(p): break
            if R.in_lane(cx, cy, .3): break
            pts.append((cx, cy))
        if len(pts) < 2: continue
        tint = r.choice((None, "#efeadf", "#e6e1d4"))
        m.ribbon("paving_slab", pts, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color=tint)
        lines.append((pts, w))
    # cross-paths between path ends that face each other across a courtyard
    ends = [(pts[-1], pts[1]) for pts, _ in lines]
    made = set()
    for i in range(len(ends)):
        for j in range(i + 1, len(ends)):
            (a, ad), (b, bd) = ends[i], ends[j]
            d = math.dist(a, b)
            if not 12 < d < 46 or (i, j) in made: continue
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            p = Point(*mid)
            if blocked is not None and blocked.contains(p): continue
            if stop is not None and stop.contains(p): continue
            made.add((i, j))
            r = rng(cell, "cross", i, j)
            rr = rng(mid[0], mid[1], "cross")
            ca, sa = math.cos(math.radians(rr.uniform(-10, 10))), math.sin(math.radians(rr.uniform(-10, 10)))
            line = [(a[0], a[1]), (mid[0] - (b[0] - a[0]) * .1 * sa, mid[1] + (b[0] - a[0]) * .1 * ca), (b[0], b[1])]
            m.ribbon("paving_slab", line, PATH_W * .85, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#e9e4d8")
            lines.append((line, PATH_W * .85))
            if len(made) >= 8: break
        if len(made) >= 8: break
    return lines


def build(cell, m, lod):
    if lod > 1: return
    _paths(cell, m, lod)


def place(cell):
    """Benches and bike racks at the path ends, bins by the big blocks."""
    lines = []
    m0 = _FakeMesh()
    _paths(cell, m0, 0)
    lines = m0.lines
    for k, (pts, w) in enumerate(lines):
        r = rng(cell, "bench", k)
        if len(pts) < 3: continue
        i = max(1, int(len(pts) * .62))
        x, y = pts[i]
        px, py = pts[i - 1]
        ang = math.degrees(math.atan2(y - py, x - px))
        side = 1 if r.random() < .5 else -1
        bx, by = x - math.sin(math.radians(ang)) * (w / 2 + .8) * side, y + math.cos(math.radians(ang)) * (w / 2 + .8) * side
        if R.in_lane(bx, by, .4): continue
        rot = ang + 90 * side + r.uniform(-6, 6)
        yield "furniture/bench_iron", bx, by, ground(bx, by) + PATH_DZ, rot, .95 + .1 * r.random()
    # bike racks at the entrances of blocks 26 / 27 / 28
    for k, bid in enumerate(("w166218665", "w166218682", "w166218697")):
        b = D.by_id.get(bid)
        if not b: continue
        ed = b.main_edge(); i = ed["i"]; ring = b["ring"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        x, y = (p[0] + q[0]) / 2 + ed["normal"][0] * 2.2, (p[1] + q[1]) / 2 + ed["normal"][1] * 2.2
        if R.in_lane(x, y, .5): continue
        yield "furniture/bike_rack", x, y, ground(x, y) + PATH_DZ, math.degrees(math.atan2(ed["normal"][1], ed["normal"][0])) + 90, 1.0
    # one more container by block 160, away from the mapped waste points
    b = D.by_id.get("w166216857")
    if b:
        ed = b.main_edge(); i = ed["i"]; ring = b["ring"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        x, y = p[0] + (q[0] - p[0]) * .8 + ed["normal"][0] * 3.0, p[1] + (q[1] - p[1]) * .8 + ed["normal"][1] * 3.0
        if not R.in_lane(x, y, .8):
            yield "furniture/container", x, y, ground(x, y) + PATH_DZ, math.degrees(math.atan2(ed["normal"][1], ed["normal"][0])) + 90, 1.0


class _FakeMesh:
    """collects the ribbon polylines instead of geometry, so place() can reuse _paths"""
    def __init__(self): self.lines = []
    def ribbon(self, mat, pts, width, z, color=None): self.lines.append((list(pts), width))