"""c15_37 - Nadezhda 2 East, north-west half: the 16-floor towers (bl. 256/258/233),
the 12- and 8-floor slabs, the old Vidira factory yard and the strip of village houses
south of Dzhinot street.

What the shared modules leave empty is filled here:
  - worn dirt paths from every big entrance towards the street (people cut these,
    the pavement never reaches the door)
  - village yards: clothes lines, small fenced vegetable plots with dirt rows
  - benches and bins at the tower / slab entrances, waste containers by the factory
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c15_37"
X0, Y0, X1, Y1 = 1200, 5800, 1400, 6000
KG = "w279549445"          # ДГ №38 „Дора Габе" yard area (its west strip lies in this cell)

# ---- the buildings whose entrances get worn paths -------------------------------
BIG = ("w70214175", "w70214182", "w70214462", "w1057270383", "w401598463",
       "w538570507", "w1057270385", "w70214176")
# ---- village houses (yards get clothes lines and plots) --------------------------
VILLAGE = ("w1306105642", "w1306105644", "w1306105648", "w1306105652", "w1306105653",
           "w1306414455", "m2126325969", "m2138925906", "m2138325922", "w1306105645",
           "w1057270384", "w1306105643", "w1306105641", "w1306105649")

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "yard": .06, "playground": .06, "flowerbed": .06}
_BLOCK = ("building", "carriageway", "tram_bed", "water")
LIME = ["#ded9cd", "#b8c4cc", "#a8524a", "#8894a0", "#c9b98a", "#8aa08c", "#cfc4ae", "#9db28c"]


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _lane_union(cell):
    """traffic lanes near this cell, as one polygon"""
    near = sbox(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30)
    gs = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
          if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else Point(1e7, 1e7)


def _bys(cell, ids):
    out = []
    for b in D.in_cell("buildings", cell):
        if b.id in ids: out.append(b)
    return out


def _entrance_edges(b, party=.45, minlen=4.0):
    """outer edges that face a street: (mid, normal, along, len)"""
    out = []
    for e in b.edges:
        if e.get("party", 0) > party or e["len"] < minlen: continue
        i = e["i"]; r = b.ring
        p, q = r[i], r[(i + 1) % len(r)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = e["normal"]; L = math.hypot(*n) or 1
        d = (q[0] - p[0], q[1] - p[1]); Dl = math.hypot(*d) or 1
        out.append((mid, (n[0] / L, n[1] / L), (d[0] / Dl, d[1] / Dl), e["len"]))
    return out


def _worn_path(m, sf, lane, mid, nrm, along, elen, wide=2.4):
    """a worn dirt ellipse in front of an entrance, never on the carriageway"""
    cx, cy = mid[0] + nrm[0] * (wide / 2 + 1.2), mid[1] + nrm[1] * (wide / 2 + 1.2)
    if _cls(sf, cx, cy) in ("pavement", "carriageway", "building", None): return
    a = LineString([(cx - along[0] * elen / 2, cy - along[1] * elen / 2),
                    (cx + along[0] * elen / 2, cy + along[1] * elen / 2)])
    g = a.buffer(wide / 2, cap_style=1).intersection(sbox(X0, Y0, X1, Y1)).difference(lane)
    if g.is_empty or g.area < 3: return
    m.drape("soil", g, .10, 4, "#c6b9a2")


def _clothesline(m, x0, y0, x1, y1, r):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 4: return
    for px, py in ((x0, y0), (x1, y1)):
        z = ground(px, py)
        m.tube("metal", [(px, py, z - .05), (px, py, z + 2.25)], .024, 5, "#84898c")
    za, zb = ground(x0, y0) + 2.2, ground(x1, y1) + 2.2
    for h in (0.0, .6):
        pts = []
        for t in (0., .25, .5, .75, 1.):
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        za + (zb - za) * t - h - .16 * math.sin(math.pi * t)))
        m.tube("metal_dark", pts, .007, 4, "#4c4c48")
    # laundry on the upper wire
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    for i in range(r.randint(3, 5)):
        t = (i + 1) / r.randint(5, 7) + r.uniform(-.05, .05)
        t = min(max(t, .1), .9)
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pz = za + (zb - za) * t - .16 * math.sin(math.pi * t)
        w, l = r.uniform(.5, .95), r.uniform(.55, 1.05)
        m.quad("fabric", (px - ux * w / 2, py - uy * w / 2, pz),
               (px + ux * w / 2, py + uy * w / 2, pz),
               (px + ux * w / 2, py + uy * w / 2, pz - l),
               (px - ux * w / 2, py - uy * w / 2, pz - l), r.choice(LIME))


def _plot(m, cx, cy, w, d, ang, r):
    """a small fenced vegetable plot: dirt, low wire fence, rows of greens"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    cs = [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in
          ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    g = Polygon(cs)
    m.drape("soil", g, .13, 2, "#b3a488")
    # fence: posts + two low wires
    per = list(g.exterior.coords)
    zs = [ground(*p) for p in cs]
    zc = sum(zs) / 4
    for i in range(4):
        a, b = per[i], per[i + 1]
        n = max(2, round(math.hypot(b[0] - a[0], b[1] - a[1]) / 1.6))
        for k in range(n + 1):
            t = k / n
            px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            m.tube("metal", [(px, py, ground(px, py) - .05), (px, py, zc + .95)], .02, 4, "#7d8285")
        for h in (.45, .88):
            m.tube("metal_dark", [(a[0], a[1], zc + h), (b[0], b[1], zc + h)], .006, 4, "#4c4c48")
    # rows of vegetables
    for k in range(-1, 2):
        ox, oy = cx - sa * k * (d / 3.2), cy + ca * k * (d / 3.2)
        m.box("grass", (ox, oy, zc + .24), (w - 1.0, .38, .22), rot=ang, color=r.choice(["#66794a", "#75875a", "#5d7040"]))


def _kg_fence(m, sf, lane, r, lod=0):
    """tube fence around the kindergarten yard, only on this cell's part of it;
    gaps wherever a footway, road or the building meets the fence line"""
    a = next((a for a in D.in_cell("areas", CELL) if a["id"] == KG), None)
    if a is None: return
    g = Polygon(a["ring"], a.get("holes") or ()).intersection(sbox(X0, Y0, X1, Y1))
    if g.is_empty: return
    bpoly = sf.get("building")
    post_step = 2.6 if lod == 0 else 4.2
    rails = (.45, .85, 1.25) if lod == 0 else (.55, 1.25)

    def open_at(x, y):                    # True where the fence may run
        if lane.distance(Point(x, y)) < 1.0: return False
        if _cls(sf, x, y) in ("pavement", "path_paved", "path_unpaved", "steps"): return False
        if bpoly and bpoly.distance(Point(x, y)) < .4: return False
        return True

    posts = {}
    for poly in getattr(g, "geoms", [g]):
        if poly.geom_type != "Polygon": continue
        ring = list(poly.exterior.coords)
        for i in range(len(ring) - 1):
            a2, b2 = ring[i], ring[i + 1]
            L = math.hypot(b2[0] - a2[0], b2[1] - a2[1])
            if L < 2.5: continue
            n = max(2, round(L / .5))
            runs, cur = [], []
            for t in [k / n for k in range(n + 1)]:
                x, y = a2[0] + (b2[0] - a2[0]) * t, a2[1] + (b2[1] - a2[1]) * t
                if open_at(x, y): cur.append((x, y))
                elif len(cur) > 1: runs.append(cur); cur = []
            if len(cur) > 1: runs.append(cur)
            for run in runs:
                if math.hypot(run[-1][0] - run[0][0], run[-1][1] - run[0][1]) < 2.0: continue
                za, zb = ground(*run[0]), ground(*run[-1])
                for h in rails:
                    m.tube("metal", [(run[0][0], run[0][1], za + h), (run[-1][0], run[-1][1], zb + h)], .018, 4, "#8f9598")
                k = max(1, round(math.hypot(run[-1][0] - run[0][0], run[-1][1] - run[0][1]) / post_step))
                for j in range(k + 1):
                    t = j / k
                    px, py = run[0][0] + (run[-1][0] - run[0][0]) * t, run[0][1] + (run[-1][1] - run[0][1]) * t
                    posts[(round(px, 1), round(py, 1))] = (px, py)
    for px, py in posts.values():
        m.box("concrete", (px, py, ground(px, py) + .7), (.09, .09, 1.45), color="#9a968b")


def _yard_spot(sf, lane, houses, r, n, want=("yard", "grass"), gap=14.0, bmin=2.6):
    """n well-spread free spots in the yards of the given houses"""
    bpoly = sf.get("building")
    out = []
    for b in houses:
        c = b.centre
        for _ in range(24):
            x = c[0] + r.uniform(-1, 1) * 14; y = c[1] + r.uniform(-1, 1) * 14
            if not (X0 + 2 < x < X1 - 2 and Y0 + 2 < y < Y1 - 2): continue
            if _cls(sf, x, y) not in want: continue
            if bpoly and bpoly.distance(Point(x, y)) < bmin: continue
            if lane.distance(Point(x, y)) < 4.2: continue      # a 7 m clothes line hangs either side
            if any(math.hypot(x - q[0], y - q[1]) < gap for q in out): break
            out.append((x, y)); break
        if len(out) >= n: break
    return out


def build(cell, m, lod):
    sf = _sf(cell)
    lane = _lane_union(cell)
    r = rng(cell, "det")
    houses = _bys(cell, VILLAGE)

    # worn paths at the big entrances
    for b in _bys(cell, BIG):
        for mid, nrm, along, elen in _entrance_edges(b):
            if r.random() < .25: continue
            _worn_path(m, sf, lane, mid, nrm, along, min(elen - 1, r.uniform(7, 12)))

    _kg_fence(m, sf, lane, r, lod)
    if lod > 0: return          # lod 1: the paths are enough

    # the factory yard: worn oil-and-dirt patches on the empty gravel
    fac = next((b for b in D.in_cell("buildings", cell) if b.id == "w70214176"), None)
    if fac is not None:
        c = fac.centre
        bpoly = sf.get("building")
        for _ in range(40):
            x = c[0] + r.uniform(-45, 45); y = c[1] + r.uniform(-35, 35)
            if not (X0 + 2 < x < X1 - 2 and Y0 + 2 < y < Y1 - 2): continue
            if _cls(sf, x, y) not in ("industrial", "yard", "bare", "grass", "parking"): continue
            if lane.distance(Point(x, y)) < 7.0: continue
            if bpoly and bpoly.distance(Point(x, y)) < 6.0: continue
            rad = r.uniform(1.6, 4.5)
            ring = [(x + rad * (1 + .35 * math.sin(k * 2.3 + rad)) * math.cos(k * math.pi / 4),
                     y + rad * (1 + .35 * math.sin(k * 1.7 + rad)) * math.sin(k * math.pi / 4)) for k in range(8)]
            if any(lane.distance(Point(*p)) < 1.0 for p in ring): continue
            m.drape("soil", Polygon(ring), .085, 4, r.choice(["#8d8271", "#7d7466", "#988d7a"]))

    # village yards: clothes lines and small plots
    for x, y in _yard_spot(sf, lane, houses, r, 4, gap=12, bmin=2.4):
        ang = r.uniform(0, 180)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        L = r.uniform(5, 7)
        _clothesline(m, x - ca * L / 2, y - sa * L / 2, x + ca * L / 2, y + sa * L / 2, r)
    for x, y in _yard_spot(sf, lane, houses, r, 3, want=("yard",), gap=14, bmin=2.6):
        _plot(m, x, y, r.uniform(3.5, 5.5), r.uniform(2.6, 3.6), r.uniform(0, 180), r)


# ===============================================================================
#  props: benches and bins at the entrances, containers by the factory
# ===============================================================================
def _z(sf, x, y):
    c = _cls(sf, x, y)
    return ground(x, y) + _DZ.get(c, .06), c


def place(cell):
    sf = _sf(cell)
    lane = _lane_union(cell)
    r = rng(cell, "props")
    for b in _bys(cell, ("w70214175", "w70214182", "w70214462", "w1057270383", "w401598463")):
        eds = _entrance_edges(b, party=.3, minlen=8)
        if not eds: continue
        mid, nrm, along, elen = max(eds, key=lambda e: e[3])
        for side in (-1, 1):
            x = mid[0] + nrm[0] * 2.6 + along[0] * side * 3.2
            y = mid[1] + nrm[1] * 2.6 + along[1] * side * 3.2
            if lane.contains(Point(x, y)): continue
            z, c = _z(sf, x, y)
            if c in (None, "building"): continue
            rot = math.degrees(math.atan2(-nrm[1], -nrm[0]))
            yield ("furniture/bench_iron" if r.random() < .5 else "furniture/bench"), x, y, z, rot + r.uniform(-6, 6), r.uniform(.92, 1.05)
        # bin at the door
        x = mid[0] + nrm[0] * 1.8; y = mid[1] + nrm[1] * 1.8
        if not lane.contains(Point(x, y)):
            z, c = _z(sf, x, y)
            if c not in (None, "building"):
                yield ("furniture/bin_steel" if r.random() < .6 else "furniture/bin_stone"), x, y, z, r.uniform(0, 360), 1.0
    # waste containers by the factory yard, out of the lane
    fac = next((b for b in D.in_cell("buildings", cell) if b.id == "w70214176"), None)
    if fac:
        for mid, nrm, along, elen in _entrance_edges(fac, party=.2, minlen=10)[:2]:
            x = mid[0] + nrm[0] * 4.5; y = mid[1] + nrm[1] * 4.5
            if lane.contains(Point(x, y)) or not (X0 < x < X1 and Y0 < y < Y1): continue
            z, c = _z(sf, x, y)
            if c in (None, "building", "carriageway"): continue
            ang = math.degrees(math.atan2(along[1], along[0]))
            for i in range(2):
                xx, yy = x + along[0] * 1.7 * i, y + along[1] * 1.7 * i
                if lane.contains(Point(xx, yy)): continue
                zz, _ = _z(sf, xx, yy)
                yield ("furniture/container_green" if i else "furniture/container"), xx, yy, zz, ang + r.uniform(-5, 5), 1.0
            yield "furniture/trashbag", x - along[0], y - along[1], z, r.uniform(0, 360), r.uniform(.85, 1.1)
    # a bench on the village street, under the trees
    for t in (.35, .72):
        x, y = 1266 + (1392 - 1266) * t, 5917 + (5951 - 5917) * t      # along Prof. Petar Nikov
        x += 4.0; y += 2.6
        if lane.contains(Point(x, y)): continue
        z, c = _z(sf, x, y)
        if c not in ("pavement", "path_paved", "grass", "yard"): continue
        yield "furniture/bench_iron", x, y, z, math.degrees(math.atan2(5917 - y + 2.6 - 2.6, 1266 - x)) + 90, 1.0