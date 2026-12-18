"""Cell c07_37 (Moderno predgradie north-east, village edge): the old house row
between 214-ta and 215-ta service roads, the Lidl with its customers' car park,
the GO Grill kiosk and the three old workshop halls.  What the generic modules
leave empty: worn dirt lanes and footpaths between the village houses, clothes
lines and two small fenced kitchen gardens in the side yards, concrete aprons
in front of the hall doors, car-park lighting and a couple of bins by the
supermarket, and the grill's two tables on the pavement side."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

UNPAVE_Z = 0.10      # worn dirt above the 0.06 grass, below the 0.13 pavement
APRON_Z = 0.11       # concrete apron, a hair above the surrounding dirt
DIRT = "#a2907a"; DIRT_D = "#8d7d68"; DIRT_L = "#b4a48c"
FABRIC = ("#a89f8e", "#93a0a8", "#9c8b84", "#b5b0a4", "#7f8c85")

# worn lanes through the village: polyline points (threaded between the houses,
# then clipped to the free ground so nothing crosses a wall or a carriageway)
LANES = [
    ([(-392, 5928), (-380, 5934), (-370, 5941), (-360, 5946), (-350, 5951), (-342, 5957), (-332, 5963), (-322, 5968), (-312, 5973), (-304, 5979)], 2.0),
    ([(-378, 5953), (-368, 5958), (-358, 5964), (-350, 5970), (-344, 5977), (-340, 5984), (-338, 5992)], 1.6),
    ([(-330, 5928), (-322, 5934), (-314, 5942), (-308, 5950), (-304, 5960), (-302, 5970), (-302, 5982)], 1.6),
    ([(-366, 5986), (-358, 5988), (-350, 5986), (-342, 5988), (-334, 5992), (-326, 5994)], 1.4),
]

# clothes lines in the side yards: (p0, p1), both ends on free ground off any lane
LINES = [
    ((-368.0, 5931.0), (-364.0, 5929.5)),
    ((-352.5, 5958.5), (-348.0, 5956.5)),
    ((-330.0, 5978.0), (-332.0, 5979.5)),
]

# two small fenced kitchen gardens: closed rings on verified free ground
GARDENS = [
    [(-356.0, 5920.0), (-348.0, 5920.0), (-348.0, 5926.0), (-356.0, 5926.0), (-356.0, 5920.0)],
    [(-366.0, 5968.0), (-358.0, 5968.0), (-358.0, 5974.0), (-366.0, 5974.0), (-366.0, 5968.0)],
]

# buildings that get a concrete apron on their street side (id, depth m)
APRONS = [("w385082549", 4.0), ("w385082547", 4.0), ("w385082545", 4.0), ("w385082539", 4.0)]


def _free(cell):
    """Ground where a person or a path may be: not a building, not a road, not a car park."""
    sf = surfaces(cell)
    ok = [sf[k] for k in ("grass", "yard", "bare", "wood", "path_unpaved") if sf.get(k) is not None]
    bad = [sf[k] for k in ("building", "carriageway", "pavement", "tram_bed", "water", "parking") if sf.get(k) is not None]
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


def _apron(m, b, depth, free):
    """Concrete apron along the wall of b that faces the nearest street."""
    best = None
    for e in b.get("edges") or []:
        d = e.get("road_dist", 99)
        if d < 60 and (best is None or d < best[0]):
            best = (d, e)
    if best is None:
        return
    ring = b["ring"]
    e = best[1]
    i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    nx, ny = e["normal"]                               # outward normal of the mapped edge
    poly = shapely.Polygon([p, q, (q[0] + nx * depth, q[1] + ny * depth), (p[0] + nx * depth, p[1] + ny * depth)])
    g = poly.intersection(free)
    if g.is_empty or g.area < 4:
        return
    m.drape("concrete", g, APRON_Z, 2.0, "#b0aca2")
    r = rng(b["id"], "apron")
    for _ in range(3):                             # oil stains and patched pours
        pp = g.representative_point()
        s = r.uniform(0.8, 2.2)
        q2 = shapely.box(pp.x - s, pp.y - s * 0.6, pp.x + s, pp.y + s * 0.6).intersection(g)
        if not q2.is_empty and q2.area > 0.4:
            m.drape("concrete", q2, APRON_Z + 0.012, 2.0, r.choice(("#94908a", "#a5a199", "#8b8880")))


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
    by = {b["id"]: b for b in D.in_cell("buildings", cell)}
    for bid, depth in APRONS:
        if bid in by:
            _apron(m, by[bid], depth, free)


def place(cell):
    r = rng(cell, "place")
    out = []
    # car-park lighting: grey park lamps around the Lidl lot and the workshop yard
    for x, y in ((-281, 5901), (-252, 5897), (-221, 5928), (-214, 5962), (-246, 5945), (-270, 5941),
                 (-295, 5905), (-292, 5906), (-276, 5915)):
        out.append(("lights/lamp_park", x, y, r.uniform(0, 360), 1.0))
    # bins by the supermarket entrance and the grill (on the car park, off the lanes)
    for x, y, rot in ((-270.0, 5944.0, 20), (-269.0, 5943.0, -15), (-252.0, 5963.0, 80), (-252.0, 5965.0, 200)):
        out.append(("furniture/bin_steel", x, y, rot, 1.0))
    # the grill's two tables out front, on the parking strip east of the kiosk
    out.append(("furniture/picnic_table", -222.0, 5974.0, 25, 1.0))
    out.append(("furniture/picnic_table", -221.0, 5977.0, -40, 1.0))
    # a bench where the village lane crosses the path, under the big tree
    out.append(("furniture/bench_iron", -344.0, 5959.5, 120, 1.0))
    for n, x, y, rot, k in out:
        if R.in_lane(x, y):
            q = R.push_out(x, y, 0.6)
            if q is None:
                continue
            x, y = q
        yield n, x, y, ground(x, y), rot + r.uniform(-5, 5), k