"""c17_38: the southern part of the Nadezhda 2 quarter: thirteen four-storey slab blocks
around a playground and two football pitches, with a few village houses tucked between
the blocks at the east and south edges.

Courtyard life the generic modules leave empty: worn desire lines from every stair door,
a dirt apron and footpaths around the pitches, worn entrances to the playground (which
gets its benches and bin here), fenced house gardens with clothes lines.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

BLOCK = ("carriageway", "pavement", "building", "parking", "playground", "steps", "tram_bed", "bare")

SLABS = ("w70218377", "w70216309", "w312531778", "w70216310", "w70218369", "w70218370",
         "w70218365", "w70218371", "w70218364", "w70215374", "w70218363", "w70215372", "w70216308")
HOUSES = ("w538548923", "w538550914", "w538579720", "w538579728", "w538579729")
LAUNDRY = ["#d8d2c2", "#b9c3c8", "#c8a99a", "#a9b5a0", "#cfc4a8", "#8f9aa5", "#c9b8b0"]


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0):
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _road_dir(cell, x, y):
    """direction (deg) of the nearest vehicle road at (x, y)"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd = d
            loc = shapely.line_locate_point(g, q)
            a = shapely.line_interpolate_point(g, max(0, loc - 2))
            b = shapely.line_interpolate_point(g, min(g.length, loc + 2))
            best = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    return best


def _synth_stairs(b, sf):
    """stair doors on courtyard-facing edges: (x, y, outward deg), ~every 17 m of face"""
    out = []
    R = b.ring
    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]
        L = math.dist(p, q)
        if L < 9.0:
            continue
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (d[1], -d[0])                        # ring is ccw -> n points out
        k = max(1, int(round(L / 17.0)))
        for j in range(k):
            t = (j + 0.5) * L / k
            wx, wy = p[0] + d[0] * t, p[1] + d[1] * t       # on the wall
            if _blocked(sf, wx + n[0] * 1.4, wy + n[1] * 1.4, 0.3):
                continue                                      # street face: no door there
            if _blocked(sf, wx + n[0] * 3.0, wy + n[1] * 3.0, 0.4):
                continue                                      # party wall / neighbour
            out.append((wx, wy, math.degrees(math.atan2(n[1], n[0]))))
    return out


def _walk(m, sf, B, x, y, ang, r):
    """one worn desire line from a stair door, wobbling across the grass"""
    a = math.radians(ang + r.uniform(-25, 25))
    pts = [(x + 0.5 * math.cos(a), y + 0.5 * math.sin(a))]
    for k in range(11):
        x += 1.3 * math.cos(a)
        y += 1.3 * math.sin(a)
        a += math.radians(r.uniform(-14, 14))
        if not (B.bounds[0] + 1 <= x <= B.bounds[2] - 1 and B.bounds[1] + 1 <= y <= B.bounds[3] - 1):
            return
        if _blocked(sf, x, y, 0.8):
            break
        pts.append((x, y))
    if len(pts) > 3:
        m.ribbon("soil", pts, 1.0 + r.uniform(-0.15, 0.3),
                 lambda xs, ys: ground(xs, ys) + 0.09)


def _fence_run(m, posts, run):
    """posts: [(x, y, ok)], run: indices -> wooden posts + two thin wires"""
    pts = [(posts[i][0], posts[i][1]) for i in run]
    for (x, y) in pts:
        z = float(ground(x, y))
        m.tube("wood", [(x, y, z - 0.15), (x, y, z + 1.05)], 0.035, sides=5, color="#7a6a52")
    for h in (0.5, 0.95):
        zs = [float(ground(x, y)) + h for (x, y) in pts]
        m.tube("metal", [(x, y, zz) for (x, y), zz in zip(pts, zs)], 0.02, sides=4, color="#6e6a62", caps=False)


def _clothesline(m, p1, p2, r):
    """two steel poles, a sagging wire, a few muted sheets of laundry"""
    for (x, y) in (p1, p2):
        z = float(ground(x, y))
        m.tube("metal", [(x, y, z - 0.1), (x, y, z + 2.3)], 0.035, color="#9aa0a4")
    z1, z2 = float(ground(*p1)) + 2.25, float(ground(*p2)) + 2.25
    n = 6
    pts = [(p1[0] + (p2[0] - p1[0]) * t / n, p1[1] + (p2[1] - p1[1]) * t / n,
            z1 + (z2 - z1) * t / n - 0.12 * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal", pts, 0.006, sides=4, color="#777", caps=False)
    for k in range(r.randint(2, 4)):
        t = r.uniform(0.15, 0.85)
        x = p1[0] + (p2[0] - p1[0]) * t
        y = p1[1] + (p2[1] - p1[1]) * t
        z = z1 + (z2 - z1) * t - 0.12 * math.sin(math.pi * t)
        w, h = r.uniform(0.5, 0.75), r.uniform(0.6, 0.85)
        a = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        col = r.choice(LAUNDRY)
        m.quad("fabric",
               (x - ca * w / 2, y - sa * w / 2, z), (x + ca * w / 2, y + sa * w / 2, z),
               (x + ca * w / 2, y + sa * w / 2, z - h), (x - ca * w / 2, y - sa * w / 2, z - h), col)


def _stubs(m, sf, from_g, to_g, n=1):
    """worn footpath stubs between two areas' nearest edges, never across a carriageway"""
    r = rng("stubs", "paths")
    cw = sf.get("carriageway")
    for k in range(n):
        p, q = nearest_points(from_g, to_g)
        if math.dist((p.x, p.y), (q.x, q.y)) > 40:
            continue
        # wobble the middle a little so it is not a ruler line
        mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2
        nx, ny = -(q.y - p.y), q.x - p.x
        L = math.hypot(nx, ny) or 1.0
        j = r.uniform(-1.2, 1.2)
        wx, wy = mx + nx / L * j, my + ny / L * j
        if cw is not None and cw.covers(Point(wx, wy).buffer(0.6)):
            continue                                        # would cross the street
        pts = [(p.x, p.y), (wx, wy), (q.x, q.y)]
        m.ribbon("soil", pts, 1.1 + r.uniform(-0.1, 0.2),
                 lambda xs, ys: ground(xs, ys) + 0.09)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])

    # ---- worn desire lines from every stair door of the thirteen slabs
    for b in D.buildings:
        if b.cell != cell or b.id not in SLABS:
            continue
        r = rng(b.id, "paths")
        for (x, y, ang) in _synth_stairs(b, sf):
            _walk(m, sf, B, x, y, ang, r)

    # ---- the two football pitches: a dirt apron all round and a path from the pavement
    pitches = shapely.union_all([Polygon(a["ring"]) for a in D.in_cell("areas", cell)
                                 if a["kind"] == "leisure=pitch"]).intersection(B)
    if not pitches.is_empty:
        apron = pitches.buffer(2.0).difference(pitches.buffer(0.3)).intersection(B)
        if not apron.is_empty:
            m.drape("soil", apron, dz=0.09)
        pav = sf.get("pavement")
        if pav is not None:
            _stubs(m, sf, pitches, pav, n=2)

    # ---- the playground: worn stubs from the pavement to two of its corners
    play = shapely.union_all([Polygon(a["ring"]) for a in D.in_cell("areas", cell)
                              if a["kind"] == "leisure=playground"]).intersection(B)
    pav = sf.get("pavement")
    if not play.is_empty and pav is not None:
        _stubs(m, sf, play, pav, n=2)

    # ---- the village houses: fenced plot, clothes line on the side away from the road
    for b in D.buildings:
        if b.cell != cell or b.id not in HOUSES:
            continue
        r = rng(b.id, "garden")
        fp = Polygon(b.ring)
        c = fp.centroid
        ang = _road_dir(cell, c.x, c.y)
        if ang is None:
            continue
        # plot: footprint pushed 4-5 m out, but never onto road / pavement / paths
        plot = fp.buffer(r.uniform(4.0, 5.0)).intersection(B)
        for k in ("carriageway", "pavement", "building", "path_paved", "path_unpaved",
                  "parking", "playground", "pitch", "bare"):
            g = sf.get(k)
            if g is not None:
                plot = plot.difference(g.buffer(0.6))
        if plot.is_empty or plot.area < 25:
            continue
        if plot.geom_type != "Polygon":
            plot = max(plot.geoms, key=lambda g: g.area)
        ring = list(plot.exterior.coords)[:-1]
        L = LineString(ring + [ring[0]]).length
        cnt = max(6, int(L / 2.6))
        posts = []
        for k in range(cnt):
            q = shapely.line_interpolate_point(LineString(ring + [ring[0]]), L * k / cnt)
            near_road = any(sf.get(kk) is not None and sf[kk].buffer(0.3).covers(q)
                            for kk in ("carriageway", "pavement", "path_paved", "path_unpaved",
                                       "parking", "building", "playground", "pitch", "bare"))
            posts.append((q.x, q.y, not near_road))
        run = []
        for i in range(cnt):
            if posts[i][2]:
                run.append(i)
            else:
                if len(run) > 1:
                    _fence_run(m, posts, run)
                run = []
        if len(run) > 1:
            _fence_run(m, posts, run)

        back = ang + 180.0
        ca, sa = math.cos(math.radians(back)), math.sin(math.radians(back))
        side = (-sa, ca)
        pa = (c.x + ca * 3.0, c.y + sa * 3.0)
        if plot.contains(Point(pa)) and not _blocked(sf, pa[0], pa[1]):
            p1 = (pa[0] - side[0] * 2.8, pa[1] - side[1] * 2.8)
            p2 = (pa[0] + side[0] * 2.8, pa[1] + side[1] * 2.8)
            _clothesline(m, p1, p2, r)


def place(cell):
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    z = lambda x, y, dz=0.06: float(ground(x, y)) + dz

    def ok(x, y):
        return B.covers(Point(x, y).buffer(1.2)) and not _blocked(sf, x, y)

    # two benches and a bin at the playground, on its south-east edge
    play = shapely.union_all([Polygon(a["ring"]) for a in D.in_cell("areas", cell)
                              if a["kind"] == "leisure=playground"])
    if not play.is_empty:
        c = play.centroid
        edge = nearest_points(Point(c.x, c.y), play.exterior)[1]
        # step 2.5 m further out from the centroid through that edge point
        dx, dy = edge.x - c.x, edge.y - c.y
        L = math.hypot(dx, dy) or 1.0
        ux, uy = dx / L, dy / L
        for k, (sx, sy) in enumerate(((2.5, 0.0), (2.5, 3.2))):
            bx, by = edge.x + ux * sx - uy * sy, edge.y + uy * sx + ux * sy
            if ok(bx, by):
                yield "furniture/bench", bx, by, z(bx, by), math.degrees(math.atan2(-uy, -ux)), 1.0
        bx, by = edge.x + ux * 2.5 + uy * 1.8, edge.y + uy * 2.5 - ux * 1.8
        if ok(bx, by):
            yield "furniture/bin_steel", bx, by, z(bx, by), 0, 1.0
    # bike racks at two stairwells of the big central slabs
    for bid in ("w70216310", "w70218365"):
        b = D.by_id[bid]
        for (x, y, ang) in _synth_stairs(b, sf):
            bx, by = x + 2.4 * math.cos(math.radians(ang)), y + 2.4 * math.sin(math.radians(ang))
            if ok(bx, by):
                yield "furniture/bike_rack", bx, by, z(bx, by), ang, 1.0
                break