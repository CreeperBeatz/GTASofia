"""c01_03: the mixed 1980s-2000s quarter north of бул. Цар Борис III (blocks around Вихрен / Пирин).

What the map data leaves empty and the courtyards really have: worn slab paths from every
doorway to the pavement and between blocks, iron benches at the path ends, bike racks at the
two entrances of block w166218908, and the small playground (slide, swing, seesaw) the
kindergarten r20986931 keeps in its fenced strip. All deterministic.
"""
import math
import shapely
from shapely.geometry import Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10            # paths stand 4 cm over the yard (0.06) and under the pavement (0.13)
PATH_W = 1.8
STEP = 2.0
MAXLEN = 34.0

# surfaces a path may cross, and surfaces where it stops (already paved / not walkable)
_STOP = ("pavement", "path_paved", "cycleway", "steps", "parking", "playground", "cut")

# the kindergarten's free strip south-west of its footprint: slide, swing, seesaw
PLAY = (("slide", -1410.0, -906.0), ("swing", -1407.0, -912.0), ("seesaw", -1413.5, -910.0))


def _unions(cell):
    sf = surfaces(cell)
    g = lambda ks: [sf[k] for k in ks if sf.get(k) is not None and not sf[k].is_empty]
    blocked = unary_union(g(("building", "tram_bed", "water", "pitch", "flowerbed", "wood"))) if g(("building", "tram_bed", "water", "pitch", "flowerbed", "wood")) else None
    stop = unary_union(g(_STOP)) if g(_STOP) else None
    for q in (blocked, stop):
        if q is not None: shapely.prepare(q)
    return blocked, stop


def _doors(cell):
    """(x, y, nx, ny) of every doorway of the lived-in buildings: mapped entrances, else the main edge."""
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
    """Benches at the path ends, bike racks at block w166218908, the kindergarten playground."""
    sf = surfaces(cell)
    bld = sf.get("building")
    if bld is not None and not bld.is_empty: shapely.prepare(bld)
    box = cell_box(cell).buffer(-2)
    m0 = _FakeMesh()
    _paths(cell, m0, 0)
    kept = 0
    for k, (pts, w) in enumerate(m0.lines):
        if kept >= 6 or len(pts) < 3: continue
        if k % 2: continue                                   # every other path gets a bench
        r = rng(cell, "bench", k)
        i = max(1, int(len(pts) * .62))
        x, y = pts[i]
        px, py = pts[i - 1]
        ang = math.degrees(math.atan2(y - py, x - px))
        side = 1 if r.random() < .5 else -1
        bx, by = x - math.sin(math.radians(ang)) * (w / 2 + .8) * side, y + math.cos(math.radians(ang)) * (w / 2 + .8) * side
        if R.in_lane(bx, by, .4): continue
        p = Point(bx, by)
        if not box.contains(p) or (bld is not None and not bld.is_empty and bld.contains(p)): continue
        rot = ang + 90 * side + r.uniform(-6, 6)
        kept += 1
        yield "furniture/bench_iron", bx, by, ground(bx, by) + PATH_DZ, rot, .95 + .1 * r.random()
    # bike racks at the two entrances of block w166218908
    b = D.by_id.get("w166218908")
    if b:
        for k, e in enumerate(b.get("entrances") or []):
            i = e.get("edge"); ring = b["ring"]
            if i is None or i >= len(ring): continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q) or 1.0
            t = min(max(float(e.get("at") or L / 2), 1.0), L - 1.0)
            ed = b["edges"][i]
            x, y = p[0] + (q[0] - p[0]) / L * t + ed["normal"][0] * 2.4, p[1] + (q[1] - p[1]) / L * t + ed["normal"][1] * 2.4
            if R.in_lane(x, y, .5): continue
            if bld is not None and not bld.is_empty and bld.contains(Point(x, y)): continue
            yield "furniture/bike_rack", x, y, ground(x, y) + PATH_DZ, math.degrees(math.atan2(ed["normal"][1], ed["normal"][0])) + 90, 1.0
    # the kindergarten playground: equipment on the free strip beside its fence
    for name, x, y in PLAY:
        p = Point(x, y)
        if not box.contains(p): continue
        if bld is not None and not bld.is_empty and bld.contains(p): continue
        if R.in_lane(x, y, .6): continue
        r = rng("playground", name)
        yield "furniture/" + name, x, y, ground(x, y) + PATH_DZ, r.uniform(0, 360), 1.0


class _FakeMesh:
    """collects the ribbon polylines instead of geometry, so place() can reuse _paths"""
    def __init__(self): self.lines = []
    def ribbon(self, mat, pts, width, z, color=None): self.lines.append((list(pts), width))