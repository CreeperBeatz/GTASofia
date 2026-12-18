"""c00_02: the last old houses of the Бъкстон village beside the 1970s offices and the brick
seven-storey on Юнашка песен.

What the map data leaves empty and the yards really have: worn slab paths from the doors,
clotheslines in the house gardens, small fenced veg beds, fruit trees by the houses, a bench
or two and the bike rack the AGKK office keeps by its door. All deterministic.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10            # paths stand 4 cm over the yard (0.06) and under the pavement (0.13)
PATH_W = 1.6
STEP = 2.0
MAXLEN = 30.0

# surfaces a path may cross, and surfaces where it stops (already paved / not walkable)
_STOP = ("pavement", "path_paved", "cycleway", "steps", "parking", "playground", "cut")

# the old houses whose gardens carry the clotheslines and the veg beds
HOUSES = ("w313002254", "w313002245", "w313002236", "w313004173")
GARDENS = ("w313002245", "w313002236", "w313004173")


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
    return lines


def _spot(cell, cx, cy, blocked, taken, seed, rmin, rmax, gap=7.0):
    """A free yard point around (cx, cy): inside the cell, out of the buildings and lanes, apart from the taken spots."""
    box = cell_box(cell).buffer(-1.5)
    r = rng(cx, cy, seed)
    for _ in range(28):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(rmin, rmax)
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        p = Point(x, y)
        if not box.contains(p): continue
        if blocked is not None and blocked.contains(p): continue
        if R.in_lane(x, y, .6): continue
        if any(math.dist((x, y), t) < gap for t in taken): continue
        taken.append((x, y))
        return x, y
    return None


def _clothesline(cell, m, x, y, ang, seed, blocked):
    """Two wooden posts and two sagging lines across the yard."""
    g = ground(x, y)
    ca, sa = math.cos(ang), math.sin(ang)
    px, py = -sa * 2.6, ca * 2.6                     # the line runs across the house front
    if blocked is not None:                          # both posts must stand on open ground
        for sx, sy in ((x - px, y - py), (x + px, y + py), (x, y)):
            if blocked.buffer(.4).contains(Point(sx, sy)): return
    g1, g2 = ground(x - px, y - py), ground(x + px, y + py)
    for s, gz in ((-1, g1), (1, g2)):
        m.tube("wood", [(x + s * px, y + s * py, gz - .1), (x + s * px, y + s * py, gz + 2.15)], .045, 6)
    r = rng(x, y, "line", seed)
    for k in range(2):
        o = r.uniform(-.3, .3)
        mx, my = x + ca * o, y + sa * o
        m.tube("pvc", [(x - px + ca * o, y - py + sa * o, g1 + 2.05), (mx, my, (g1 + g2) / 2 + 1.86), (x + px + ca * o, y + py + sa * o, g2 + 2.05)], .012, 4)


def _vegbed(cell, m, x, y, ang, seed, blocked):
    """A small fenced bed of turned soil."""
    r = rng(x, y, "veg", seed)
    hw, hh = r.uniform(2.4, 3.2), r.uniform(1.2, 1.7)
    ca, sa = math.cos(ang), math.sin(ang)
    ring = []
    for u, v in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
        ring.append((x + u * ca - v * sa, y + u * sa + v * ca))
    poly = Polygon(ring)
    if blocked is not None and not poly.buffer(.3).intersection(blocked).is_empty: return
    m.drape("soil", poly, dz=.06, color="#63492f")
    zs = [ground(*p) + .09 for p in ring]
    m.tube("wood", [(p[0], p[1], z) for p, z in zip(ring, zs)] + [(ring[0][0], ring[0][1], zs[0])], .05, 5)


def build(cell, m, lod):
    if lod > 1: return
    blocked, stop = _unions(cell)
    _paths(cell, m, lod)
    taken = []
    for bid in HOUSES:                                # clotheslines in the house gardens
        b = D.by_id.get(bid)
        if not b: continue
        cx, cy = b["centre"]
        s = _spot(cell, cx, cy, blocked, taken, "line", 5.0, 10.0, gap=7.0)
        if s is None: continue
        r = rng(bid, "lineang")
        _clothesline(cell, m, s[0], s[1], math.atan2(s[1] - cy, s[0] - cx) + math.pi / 2 + r.uniform(-.2, .2), bid, blocked)
    for bid in GARDENS:                               # veg beds beside three of the houses
        b = D.by_id.get(bid)
        if not b: continue
        cx, cy = b["centre"]
        s = _spot(cell, cx, cy, blocked, taken, "veg", 6.0, 11.0, gap=7.0)
        if s is None: continue
        r = rng(bid, "vegang")
        _vegbed(cell, m, s[0], s[1], math.atan2(s[1] - cy, s[0] - cx) + r.uniform(-.3, .3), bid, blocked)


def place(cell):
    """Fruit trees by the houses, benches at the path ends, bike rack at the AGKK office."""
    sf = surfaces(cell)
    bld = sf.get("building")
    if bld is not None and not bld.is_empty: shapely.prepare(bld)
    box = cell_box(cell).buffer(-2)
    taken = []
    for bid in HOUSES:                                # one fruit tree per old house
        b = D.by_id.get(bid)
        if not b: continue
        cx, cy = b["centre"]
        s = _spot(cell, cx, cy, bld, taken, "tree", 4.0, 8.0, gap=6.0)
        if s is None: continue
        r = rng(bid, "treespot")
        yield "trees/fruit", s[0], s[1], ground(s[0], s[1]), r.uniform(0, 360), r.uniform(.82, 1.05)
    m0 = _FakeMesh()
    _paths(cell, m0, 0)
    kept = 0
    for k, (pts, w) in enumerate(m0.lines):
        if kept >= 4 or len(pts) < 4: continue
        r = rng(cell, "bench", k)
        i = max(1, int(len(pts) * .6))
        x, y = pts[i]
        px, py = pts[i - 1]
        ang = math.degrees(math.atan2(y - py, x - px))
        side = 1 if r.random() < .5 else -1
        bx, by = x - math.sin(math.radians(ang)) * (w / 2 + .8) * side, y + math.cos(math.radians(ang)) * (w / 2 + .8) * side
        if R.in_lane(bx, by, .4): continue
        p = Point(bx, by)
        if not box.contains(p): continue
        if bld is not None and not bld.is_empty and bld.contains(p): continue
        rot = ang + 90 * side + r.uniform(-6, 6)
        kept += 1
        yield "furniture/bench_iron", bx, by, ground(bx, by) + PATH_DZ, rot, .95 + .1 * r.random()
    # bike rack at the entrances of the АГКК office w451564756
    b = D.by_id.get("w451564756")
    if b:
        for k, e in enumerate(b.get("entrances") or []):
            i = e.get("edge"); ring = b["ring"]
            if i is None or i >= len(ring): continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q) or 1.0
            t = min(max(float(e.get("at") or L / 2), 1.0), L - 1.0)
            ed = b["edges"][i]
            x, y = p[0] + (q[0] - p[0]) / L * t + ed["normal"][0] * 2.2, p[1] + (q[1] - p[1]) / L * t + ed["normal"][1] * 2.2
            if R.in_lane(x, y, .5): continue
            if bld is not None and not bld.is_empty and bld.contains(Point(x, y)): continue
            yield "furniture/bike_rack", x, y, ground(x, y) + PATH_DZ, math.degrees(math.atan2(ed["normal"][1], ed["normal"][0])) + 90, 1.0


class _FakeMesh:
    """collects the ribbon polylines instead of geometry, so place() can reuse _paths"""
    def __init__(self): self.lines = []
    def ribbon(self, mat, pts, width, z, color=None): self.lines.append((list(pts), width))