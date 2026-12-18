"""Cell c06_37 (Moderno predgradie north-east): the broadleaf wood west of the
house corner, and the three old houses at its south edge.  The mapped tree points
leave the wood looking like a mown park, so place() infills it: an irregular
grid of ash / lime / maple / chestnut / oak with a few shrubs under the canopy.
build() adds the worn footpaths from the houses into the wood, two clothes lines
and one fenced kitchen garden in the side yards."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

UNPAVE_Z = 0.10      # worn dirt above the 0.06 grass
DIRT_D = "#8d7d68"; DIRT_L = "#b4a48c"
FABRIC = ("#a89f8e", "#93a0a8", "#9c8b84", "#b5b0a4", "#7f8c85")
# wood infill: species weights and the nominal (height, crown) of each model
MIX = (("ash", .22, 15.8), ("lime", .18, 16.2), ("lime_b", .14, 14.4), ("maple", .14, 12.7),
       ("chestnut", .12, 15.4), ("oak", .08, 17.6), ("ash_b", .07, 13.0), ("birch", .05, 14.4))
SMIX = (("shrub", .6, 2.0), ("shrub_b", .4, 3.0))

# worn footpaths from the house corner into the wood (clipped to free ground)
LANES = [
    ([(-424.0, 5812.0), (-440.0, 5818.0), (-460.0, 5824.0), (-482.0, 5828.0)], 1.6),
    ([(-440.0, 5830.0), (-460.0, 5845.0), (-480.0, 5860.0)], 1.4),
]

# clothes lines in the side yards: (p0, p1), both ends on free ground off any lane
LINES = [
    ((-418.0, 5812.0), (-414.0, 5811.0)),
    ((-430.0, 5812.0), (-426.0, 5811.0)),
    ((-434.0, 5824.0), (-430.0, 5823.0)),
]

# one small fenced kitchen garden in the side yard between the two houses
GARDENS = [
    [(-424.0, 5816.0), (-417.0, 5816.0), (-417.0, 5821.0), (-424.0, 5821.0), (-424.0, 5816.0)],
]


def _free(cell):
    """Ground where a person, a path or a tree may be: not a building, not a road.
    The mapped unpaved path is left out on purpose: it already carries its own
    surface and a second drape on it would flicker."""
    sf = surfaces(cell)
    ok = [sf[k] for k in ("grass", "yard", "bare", "wood") if sf.get(k) is not None and not sf[k].is_empty]
    bad = [sf[k] for k in ("building", "carriageway", "pavement", "tram_bed", "water", "parking") if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(ok) if ok else shapely.Polygon()
    if bad:
        g = g.difference(shapely.union_all(bad))
    g = g.buffer(-0.3)
    shapely.prepare(g)
    return g


def _ribbon(m, pts, w, mat, dz, r, free, patches=4):
    """A worn footpath: the ribbon, clipped to free ground, plus a few darker/lighter pours."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(free)
    if g.is_empty or g.area < 1.0:
        return
    m.drape(mat, g, dz, 2.0)
    line = LineString(pts)
    for _ in range(patches):
        p = line.interpolate(r.random() * line.length)
        s, a = r.uniform(1.0, 2.4), r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.5:
            continue
        m.drape(mat, poly, dz + 0.015, 2.0, r.choice((DIRT_D, DIRT_L, DIRT_D)))


def _clothesline(m, p0, p1, free, r):
    (x0, y0), (x1, y1) = p0, p1
    mid = ((x0 + x1) / 2, (y0 + y1) / 2)
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2.0 or L > 7.0:
        return
    if not (free.contains(Point(x0, y0)) and free.contains(Point(x1, y1)) and free.contains(Point(mid))):
        return
    if R.in_lane(x0, y0) or R.in_lane(x1, y1):
        return
    za, zb = ground(x0, y0), ground(x1, y1)
    for (x, y, z) in (p0 + (za,), p1 + (zb,)):
        m.tube("wood", [(x, y, z - 0.05), (x, y, z + 2.05)], 0.045, 5, "#8a7355")
    n = 4
    top = []
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = za + (zb - za) * t + 2.0 - 0.35 * math.sin(math.pi * t)      # the sag
        top.append((x, y, z))
    m.tube("metal_dark", top, 0.012, 4, "#5a5c5e")
    for k in range(r.randint(2, 4)):                                      # hanging laundry
        t0 = r.uniform(0.10, 0.70); t1 = t0 + r.uniform(0.10, 0.16)        # short pieces, not billboards
        if t1 > 0.92:
            continue
        ia = int(t0 * n); ib = min(n, max(ia + 1, int(t1 * n)))
        a, b = top[ia], top[ib]
        h = r.uniform(0.6, 0.95)
        m.quad("fabric", (a[0], a[1], a[2] - 0.03), (b[0], b[1], b[2] - 0.03),
               (b[0], b[1], b[2] - 0.03 - h), (a[0], a[1], a[2] - 0.03 - h),
               color=r.choice(FABRIC))


def _fence(m, ring, free, r, h=1.15):
    """Low wire fence on posts around a garden: only the stretches on free ground."""
    pts = []
    line = LineString(ring)
    n = max(2, int(line.length / 2.6))
    for i in range(n + 1):
        p = line.interpolate(i / n * line.length)
        pts.append((p.x, p.y, free.contains(p)))
    for i in range(len(pts) - 1):
        (x0, y0, ok0), (x1, y1, ok1) = pts[i], pts[i + 1]
        if not (ok0 and ok1):
            continue
        za, zb = ground(x0, y0), ground(x1, y1)
        if i == 0 or not pts[i - 1][2]:
            m.tube("metal", [(x0, y0, za - 0.05), (x0, y0, za + h)], 0.03, 5, "#77797d")
        for v in (0.45, 0.8, 1.1):                                        # three strands
            m.tube("metal_dark", [(x0, y0, za + v), (x1, y1, zb + v)], 0.008, 3, "#6a6c6e")
    (xe, ye, oke) = pts[-1]
    if oke and not pts[0][2]:
        m.tube("metal", [(xe, ye, ground(xe, ye) - 0.05), (xe, ye, ground(xe, ye) + h)], 0.03, 5, "#77797d")


def _garden(m, ring, free, r):
    """A fenced kitchen garden: wire fence + a bed of turned soil with a few crop rows."""
    _fence(m, ring, free, r)
    g = shapely.Polygon(ring).buffer(-0.5).intersection(free)
    if g.is_empty or g.area <= 2:
        return
    m.drape("soil", g, 0.10, 2.0, "#6f5c46")
    minx, miny, maxx, maxy = g.bounds
    for k in range(4):                                                    # four short crop rows
        yy = miny + (maxy - miny) * (k + 0.5) / 4
        x0 = minx + r.uniform(0.2, 1.0)
        ln = r.uniform(1.2, min(3.0, maxx - minx - 0.4))
        q = shapely.box(x0, yy - 0.22, x0 + ln, yy + 0.22).intersection(g)
        if not q.is_empty and q.area > 0.3:
            m.drape("grass_dry", q, 0.13, 2.0, r.choice(("#77805a", "#6f7a4e", "#8a8a62")))


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "detail")
    free = _free(cell)
    for pts, w in LANES:
        _ribbon(m, pts, w, "soil", UNPAVE_Z, r, free, patches=5)
    for p0, p1 in LINES:
        _clothesline(m, p0, p1, free, r)
    for ring in GARDENS:
        _garden(m, ring, free, r)


def _wood_points(cell, r, mapped):
    """An irregular grid over the wood: jittered spots, thinning near the mapped trees."""
    sf = surfaces(cell)
    wood = sf.get("wood")
    if wood is None or wood.is_empty:
        return
    shapely.prepare(wood)
    b = wood.bounds
    step = 11.0
    ys = []
    y = b[1] + 4.0
    while y < b[3] - 2.0:
        ys.append(y)
        y += step
    for y in ys:
        x = b[0] + 4.0
        while x < b[2] - 2.0:
            jx = r.uniform(-4.0, 4.0); jy = r.uniform(-4.0, 4.0)
            px, py = x + jx, y + jy
            x += step
            if not wood.contains(Point(px, py)):
                continue
            if any(math.dist((px, py), q) < 6.5 for q in mapped):
                continue
            if R.in_lane(px, py, 0.5):
                continue
            if r.random() < 0.22:                                          # a gap in the canopy
                continue
            yield px, py


def place(cell):
    r = rng(cell, "wood")
    mapped = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    tot = sum(q for _, q, _ in MIX)
    stot = sum(q for _, q, _ in SMIX)
    for px, py in _wood_points(cell, r, mapped):
        t = r.random() * tot
        for n, q, nom in MIX:
            t -= q
            if t <= 0:
                break
        h = r.uniform(9.0, 16.0) * (0.85 if py > 5960 else 1.0)            # thinner at the north edge
        yield "trees/" + n, px, py, ground(px, py), r.uniform(0, 360), h / nom
    for px, py in _wood_points(cell, rng(cell, "shrub"), mapped):
        if r.random() < 0.12:                                               # a few shrubs in the gaps
            t = r.random() * stot
            for n, q, nom in SMIX:
                t -= q
                if t <= 0:
                    break
            h = r.uniform(1.2, 2.6)
            yield "trees/" + n, px, py, ground(px, py), r.uniform(0, 360), h / nom