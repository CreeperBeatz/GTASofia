"""c26_-9, Vitosha north-east (villa quarter): worn gravel paths from the house doors
to the pavement, gravel drives to the garages, worn paths through the gardens,
courtyard paths and clothes lines between the 4-6 floor blocks, benches under trees."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, Mesh
from ks import roads as R

SKIP = ("building", "cut", "carriageway", "tram_bed", "water", "steps")
ORDER = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "pavement",
         "path_paved", "path_unpaved", "parking", "flowerbed", "playground", "pitch",
         "grass", "wood", "yard", "bare", "industrial")
WORN_Z = 0.09            # a worn path sits a few cm above the grass (0.06), under the pavement (0.13)


def _box(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return x0, y0, x1, y1


def _inb(b, x, y, m=.3):
    return b[0] + m <= x <= b[2] - m and b[1] + m <= y <= b[3] - m


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ORDER:
        g = sf.get(k)
        if g is not None and g.covers(pt): return k
    return None


def _strip(m, sf, a, b, wid, r, mat=None, box=None):
    """One worn gravel quad from a to b, skipped where a building or a lane is."""
    am, bm = Point(a), Point(b)
    if box and (not _inb(box, *a, 1.0) or not _inb(box, *b, 1.0)): return
    if _cls(sf, am.x, am.y) in SKIP or _cls(sf, bm.x, bm.y) in SKIP: return
    if R.in_lane(am.x, am.y, .2) or R.in_lane(bm.x, bm.y, .2): return
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1e-9
    nx, ny = -dy / L * wid / 2, dx / L * wid / 2
    z = ground(a[0], a[1])
    mat = mat or ("soil" if r.random() < .45 else "gravel")
    m.quad(mat, (a[0] - nx, a[1] - ny, z + WORN_Z), (b[0] - nx, b[1] - ny, z + WORN_Z),
           (b[0] + nx, b[1] + ny, z + WORN_Z), (a[0] + nx, a[1] + ny, z + WORN_Z))


def _worn(m, sf, p0, p1, wid, r, step=1.3, mat=None, box=None):
    ln = LineString([p0, p1]); L = ln.length
    if L < 1.2: return
    n = max(1, int(round(L / step)))
    prev = p0
    for i in range(1, n + 1):
        p = ln.interpolate(L * i / n)
        _strip(m, sf, prev, (p.x, p.y), wid, r, mat, box); prev = (p.x, p.y)


def _road_widths(cell):
    w = {}
    for rd in D.in_cell("roads", cell):
        t = rd.get("tags") or {}
        if t.get("name") and rd.get("width"): w[t["name"]] = rd["width"]
    return w


def _nearest_road(x, y, roads):
    best = None
    for rd in roads:
        for pt in rd["pts"][::4]:
            d = math.hypot(pt[0] - x, pt[1] - y)
            if best is None or d < best[0]: best = (d, pt)
    return best


def _clothes(m, x, y, ang, r, box=None):
    """Two steel poles and a wire, a shirt or two now and then."""
    z = ground(x, y)
    c, s = math.cos(ang), math.sin(ang)
    if box and (not _inb(box, x - c * 2, y - s * 2, .5) or not _inb(box, x + c * 2, y + s * 2, .5)): return
    for u in (-2.0, 2.0):
        px, py = x + c * u, y + s * u
        m.box("metal", (px, py, z + 1.15), (.05, .05, 2.3), color="#8d9294")
    zt = z + 2.05
    m.quad("metal", (x - c * 2, y - s * 2, zt), (x + c * 2, y + s * 2, zt),
           (x + c * 2, y + s * 2, zt + .03), (x - c * 2, y - s * 2, zt + .03))
    for i in range(r.randrange(3)):                                   # hanging laundry
        u = r.uniform(-1.5, 1.5); h = r.uniform(.5, .8)
        col = r.choice(["#c8c2b4", "#a8b4c0", "#b98f7e", "#d8d3c6", "#7e8894"])
        m.quad("fabric", (x + c * u - .25, y + s * u - .02, zt - h), (x + c * u + .25, y + s * u - .02, zt - h),
               (x + c * u + .25, y + s * u - .02, zt), (x + c * u - .25, y + s * u - .02, zt), color=col)


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    box = _box(cell)
    rw = _road_widths(cell)
    roads = [rd for rd in D.in_cell("roads", cell) if rd["kind"] not in ("footway", "steps", "cycleway", "rail_tram", "rail_subway")]

    # ---- worn paths from the road-facing edges of blocks and houses
    for b in D.in_cell("buildings", cell):
        lv = b.get("levels") or 1
        if lv < 2: continue
        r = rng(b["id"], "worn")
        if r.random() < .25: continue
        for e in b["edges"]:
            if not e.get("road") or e["party"] > .5 or e["len"] < 3: continue
            if r.random() < .4: continue
            p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
            cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1e-9
            nx, ny = dy / L, -dx / L                                     # outward (ring is CCW)
            half = (rw.get(e["road"]) or 6.0) / 2
            _worn(m, sf, (cx + nx * .5, cy + ny * .5), (cx + nx * (half + 1.5), cy + ny * (half + 1.5)),
                  r.uniform(1.2, 1.8), r, box=box)

    # ---- gravel drive from a garage towards the street
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") not in ("garage", "garages", "shed", "warehouse"): continue
        r = rng(b["id"], "drive")
        if r.random() < .35: continue
        nr = _nearest_road(b["centre"][0], b["centre"][1], roads)
        if not nr: continue
        dx, dy = nr[1][0] - b["centre"][0], nr[1][1] - b["centre"][1]
        _worn(m, sf, b["centre"], nr[1], r.uniform(2.6, 3.4), r, step=1.6, mat="gravel", box=box)

    # ---- worn courtyard paths and a clothes line between pairs of blocks
    blocks = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 0) >= 4]
    for i in range(len(blocks)):
        for j in range(i + 1, len(blocks)):
            b1, b2 = blocks[i], blocks[j]
            r = rng(b1["id"], b2["id"], "court")
            gap = b1.poly().distance(b2.poly())
            if not (5 < gap < 34): continue
            p1, p2 = Point(b1["centre"]), Point(b2["centre"])
            ln = LineString([p1, p2]); L = ln.length
            for t in range(0, int(L), 2):
                a = ln.interpolate(t); bpt = ln.interpolate(min(t + 2, L))
                if _cls(sf, a.x, a.y) not in SKIP:
                    _strip(m, sf, (a.x, a.y), (bpt.x, bpt.y), r.uniform(1.1, 1.6), r, box=box)
            if r.random() < .45:                                        # clothes line in the gap
                mid = ln.interpolate(L / 2)
                if _inb(box, mid.x, mid.y, 2.5) and _cls(sf, mid.x, mid.y) in ("grass", "yard", "wood", None):
                    _clothes(m, mid.x, mid.y, math.atan2(p2.y - p1.y, p2.x - p1.x) + math.pi / 2, r, box=box)


def place(cell):
    sf = surfaces(cell)
    box = _box(cell)
    bl = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 1) >= 3]
    rw = _road_widths(cell)
    roads = [rd for rd in D.in_cell("roads", cell) if rd["kind"] not in ("footway", "steps", "cycleway", "rail_tram", "rail_subway")]
    # ---- waste bins on the pavement by the block entrances
    for b in bl:
        r = rng(b["id"], "bins")
        if (b.get("levels") or 0) < 4 or r.random() < .4: continue
        for e in b["edges"]:
            if not e.get("road") or e["party"] > .5 or e["len"] < 6: continue
            if r.random() < .5: continue
            p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
            cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1e-9
            nx, ny = dy / L, -dx / L
            half = (rw.get(e["road"]) or 6.0) / 2
            px, py = cx + nx * (half + 2.0), cy + ny * (half + 2.0)
            if not _inb(box, px, py, 1.0) or _cls(sf, px, py) not in ("pavement", "path_paved", "grass", "yard"): continue
            for k in range(1 + (r.random() < .5)):
                bx, by = px + k * 1.3 * nx, py + k * 1.3 * ny
                if _cls(sf, bx, by) in SKIP: continue
                yield "furniture/bin_steel", bx, by, ground(bx, by) + (_cls(sf, bx, by) == "pavement" and .13 or 0.0), math.degrees(math.atan2(-nx, -ny)), 1.0

    for p in D.points.get("tree", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        r = rng(x, y, "bench")
        if r.random() > .10: continue
        best = _nearest_road(x, y, roads)
        if not best: continue
        dx, dy = best[1][0] - x, best[1][1] - y; L = math.hypot(dx, dy) or 1e-9
        px, py = x + dx / L * 2.1, y + dy / L * 2.1
        if R.in_lane(px, py, .4):
            o = R.push_out(px, py, .8)
            if not o: continue
            px, py = o
        if _cls(sf, px, py) in SKIP or not _inb(box, px, py, 1.0): continue
        z = ground(px, py) + (.13 if _cls(sf, px, py) in ("pavement", "path_paved") else 0.0)
        yield ("furniture/bench" if r.random() < .5 else "furniture/bench_iron"), px, py, z, \
            math.degrees(math.atan2(dy, dx)), 1.0