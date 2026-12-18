"""c18_-8: the villa-and-garage suburb west of Ген. Иван Колев, with the 2000s flats
strip ("Иглика", "Витоша Морени") along Димитър Манчев in the north.

What the generic modules leave empty: worn dirt desire lines from the stair doors of
the six-floorers down to the street, low wire fences around the villa plots with
clothes lines and sandboxes, benches and bins at the stairwells, bike racks by two
of the blocks.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from ks import D, ground, rng, surfaces, cell_box

BLOCK = ("carriageway", "pavement", "building", "parking", "steps", "tram_bed")
PLOTY = ("carriageway", "pavement", "building", "path_paved", "path_unpaved", "parking", "playground", "wood")
FREE = ("carriageway", "parking", "building", "steps", "tram_bed")          # place(): pavement/grass ok
# the 2000s / 90s blocks whose stair doors get desire lines and benches
BLOCKS = ("w753634898", "w753634899", "w753634900", "w753634901", "w753634902",
          "w1176576150", "w1176576151", "w174326287", "w174326290")
# villas that get a fenced garden
HOUSES = ("w174324948", "w174326503", "w174326500", "w174326495", "w174326286",
          "w174325003", "w174325004", "w1456028205", "w1456028206", "w174326506")
LAUNDRY = ["#d8d2c2", "#b9c3c8", "#c8a99a", "#a9b5a0", "#cfc4a8", "#8f9aa5", "#c9b8b0"]
SOIL = "#a89877"


def _sf(cell):
    return surfaces(cell)


def _hs(cell, pad):
    """union of the real building footprints around the cell, buffered by pad.
    surfaces()['building'] misses parts of some buildings (roof-kind ones are absent
    altogether), but the checker judges points against D.buildings footprints, so
    plots and fences must be kept off the footprints themselves."""
    bx = box(*D.cells[cell]["bounds"]).buffer(5)
    gs = [b.poly().buffer(pad) for b in D.buildings if b.poly().intersects(bx)]
    return shapely.union_all(gs) if gs else shapely.Point(1e7, 1e7)


def _blocked(sf, x, y, pad=0.0, hs=None):
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    if hs is not None and hs.intersects(p):
        return True
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _road_cross(sf, seg):
    """does a wire segment cross anything cars or people drive on?"""
    return any(sf.get(kk) is not None and sf[kk].intersects(seg)
               for kk in ("carriageway", "pavement", "parking", "steps", "tram_bed"))


def _sq(x, y, size, ang):
    """the ground square a rotated _sandbox frame occupies"""
    s = size / 2
    r = math.radians(ang)
    ca, sa = math.cos(r), math.sin(r)
    return Polygon([(x + u * ca - v * sa, y + u * sa + v * ca)
                    for u, v in ((-s, -s), (s, -s), (s, s), (-s, s))])


def _free(sf, x, y, pad=0.3):
    """place(): not in a traffic lane / parking / building (pavement and grass are fine)"""
    p = Point(x, y).buffer(pad, quad_segs=6)
    for k in FREE:
        g = sf.get(k)
        if g is not None and g.intersects(p):
            return False
    return True


def _road_edge(b):
    """edge record of the wall facing the nearest street (None if nothing close)"""
    fr = [e for e in b.edges if e["party"] < 0.5]
    if not fr:
        return None
    e = min(fr, key=lambda e: e.get("road_dist", 99))
    return e if e.get("road_dist", 99) <= 18 else None


def _door(b, e, t=0.5):
    """point t along edge e pushed 0.4 m out along the outward normal + (x, y, deg)"""
    R = b.ring
    p, q = R[e["i"]], R[(e["i"] + 1) % len(R)]
    x = p[0] + (q[0] - p[0]) * t
    y = p[1] + (q[1] - p[1]) * t
    nx, ny = e["normal"]
    return x + nx * 0.4, y + ny * 0.4, math.degrees(math.atan2(ny, nx))


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    Bin = box(B.bounds[0] + 0.6, B.bounds[1] + 0.6, B.bounds[2] - 0.6, B.bounds[3] - 0.6)
    hsp = _hs(cell, 0.6)     # plots stay this far off every real footprint
    hsa = _hs(cell, 0.1)     # fence wires and clothesline poles clear the footprints
    hsb = _hs(cell, 0.5)     # laundry, sandbox frames and desire lines keep a wider berth

    # ---- worn desire lines: dirt ribbons from the stair doors across the grass to the street
    for b in D.buildings:
        if b.cell != cell or b.id not in BLOCKS:
            continue
        e = _road_edge(b)
        if e is None:
            continue
        r = rng(b.id, "paths")
        ts = (0.32, 0.68) if e["len"] > 16 else (0.5,)
        for t in ts:
            x, y, ang = _door(b, e, t)
            a = math.radians(ang + r.uniform(-20, 20))
            pts, ok = [(x + 0.6 * math.cos(a), y + 0.6 * math.sin(a))], True
            for k in range(14):
                x += 1.2 * math.cos(a)
                y += 1.2 * math.sin(a)
                a += math.radians(r.uniform(-12, 12))
                if not (Bin.bounds[0] <= x <= Bin.bounds[2] and Bin.bounds[1] <= y <= Bin.bounds[3]):
                    ok = False
                    break
                if _blocked(sf, x, y, 0.7, hsb):
                    break
                pts.append((x, y))
            if ok and len(pts) > 3:
                m.ribbon("soil", pts, 0.95 + r.uniform(-0.1, 0.25),
                         lambda xs, ys: ground(xs, ys) + 0.03, color=SOIL)

    # ---- villa plots: low wire fence, clothes line on the side away from the street, sandbox
    for b in D.buildings:
        if b.cell != cell or b.id not in HOUSES:
            continue
        r = rng(b.id, "garden")
        fp = Polygon(b.ring)
        c = fp.centroid
        e = _road_edge(b)
        ang = math.degrees(math.atan2(e["normal"][1], e["normal"][0])) if e else r.uniform(0, 360)
        # plot: footprint pushed 4-5.5 m out, kept inside the cell, never onto road/pavement/paths
        plot = fp.buffer(r.uniform(4.0, 5.5)).intersection(Bin)
        for k in PLOTY:
            g = sf.get(k)
            if g is not None:
                plot = plot.difference(g.buffer(0.6))
        plot = plot.difference(hsp)
        if plot.is_empty or plot.area < 25:
            continue
        if plot.geom_type != "Polygon":
            plot = max(plot.geoms, key=lambda g: g.area)
        ring = list(plot.exterior.coords)[:-1]
        L = LineString(ring + [ring[0]]).length
        cnt = max(6, int(L / 2.2))
        posts = []
        for k in range(cnt):
            q = shapely.line_interpolate_point(LineString(ring + [ring[0]]), L * k / cnt)
            near_road = any(sf.get(kk) is not None and sf[kk].buffer(0.3).covers(q) for kk in PLOTY)
            posts.append((q.x, q.y, not near_road))
        run = []
        for i in range(cnt + 1):
            j = i % cnt
            if posts[j][2]:
                if not run or run[-1] != j - 1:
                    if len(run) > 1:
                        _fence_run(m, posts, run, sf, hsa)
                    run = [j]
                else:
                    run.append(j)
            else:
                if len(run) > 1:
                    _fence_run(m, posts, run, sf, hsa)
                run = []
        if len(run) > 1:
            _fence_run(m, posts, run, sf, hsa)

        # clothes line on the side away from the street, beyond the house
        back = math.radians(ang + 180.0)
        ca, sa = math.cos(back), math.sin(back)
        side = (-sa, ca)
        bd = max((px - c.x) * ca + (py - c.y) * sa for px, py in b.ring)   # house edge in that direction
        pa = (c.x + ca * (bd + 2.0), c.y + sa * (bd + 2.0))
        if plot.contains(Point(pa)) and not _blocked(sf, pa[0], pa[1], 0.3) and not hsa.covers(Point(pa)):
            p1 = (pa[0] - side[0] * 2.8, pa[1] - side[1] * 2.8)
            p2 = (pa[0] + side[0] * 2.8, pa[1] + side[1] * 2.8)
            wire = LineString([p1, p2])
            if (plot.covers(Point(*p1)) and plot.covers(Point(*p2))
                    and not hsa.covers(Point(*p1)) and not hsa.covers(Point(*p2))
                    and not hsb.intersects(wire) and not _road_cross(sf, wire)):
                _clothesline(m, p1, p2, r)
        # a sandbox in the bigger gardens: the whole frame must fit the plot, clear of walls
        if plot.area > 60 and r.random() < 0.7:
            sb = plot.representative_point()
            sx = sb.x + side[0] * 2.0
            sy = sb.y + side[1] * 2.0
            ang_s = r.uniform(0, 40)
            sq = _sq(sx, sy, 2.4, ang_s)
            if (plot.covers(sq) and not hsb.intersects(sq)
                    and not any(sf.get(kk) is not None and sf[kk].buffer(0.1).intersects(sq) for kk in BLOCK)):
                _sandbox(m, sx, sy, 2.4, ang_s)


def _fence_run(m, posts, run, sf, hsa):
    """posts: [(x, y, ok)], run: indices -> wooden posts + two thin wires"""
    pts = [(posts[i][0], posts[i][1]) for i in run]
    for (x, y) in pts:
        z = float(ground(x, y))
        m.tube("wood", [(x, y, z - 0.15), (x, y, z + 1.05)], 0.035, sides=5, color="#7a6a52")
    for h in (0.5, 0.95):
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            seg = LineString([(x1, y1), (x2, y2)])
            mid = ((x1 + x2) / 2, (y1 + y2) / 2)
            if any(sf.get(kk) is not None and sf[kk].buffer(0.3).covers(Point(*mid)) for kk in PLOTY):
                continue                                    # wire would cross a road or a neighbour
            if hsa.intersects(seg) or _road_cross(sf, seg):
                continue                                    # wire would cut through a house or a road
            z1, z2 = float(ground(x1, y1)) + h, float(ground(x2, y2)) + h
            m.tube("metal", [(x1, y1, z1), (x2, y2, z2)], 0.02, sides=4, color="#6e6a62", caps=False)


def _clothesline(m, p1, p2, r):
    """two steel poles, a sagging wire, a few muted sheets of laundry"""
    for (x, y) in (p1, p2):
        z = float(ground(x, y))
        m.tube("metal", [(x, y, z - 0.1), (x, y, z + 2.3)], 0.035, color="#9aa0a4")
    z1, z2 = float(ground(*p1)) + 2.25, float(ground(*p2)) + 2.25
    n = 6
    pts = [(p1[0] + (p2[0] - p1[0]) * t / n, p1[1] + (p2[1] - p1[1]) * t / n,
            z1 + (z2 - z1) * t / n - 0.12 * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal", pts, 0.006, sides=4, color="#777777", caps=False)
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


def _sandbox(m, x, y, size, ang):
    """wooden frame with sand inside, sitting on the ground"""
    z = float(ground(x, y))
    s = size / 2
    r = math.radians(ang)
    ca, sa = math.cos(r), math.sin(r)
    cor = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-s, -s), (s, -s), (s, s), (-s, s))]
    for i in range(4):
        p, q = cor[i], cor[(i + 1) % 4]
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 0.16),
              (math.dist(p, q), 0.06, 0.32), rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#8a6f4e")
    m.polygon("sand", cor, z + 0.05)


def place(cell):
    sf = _sf(cell)
    hs = _hs(cell, 0.1)
    B = box(*D.cells[cell]["bounds"])
    z = lambda x, y: float(ground(x, y)) + 0.06

    def ok(x, y):
        return B.covers(Point(x, y)) and _free(sf, x, y) and not hs.intersects(Point(x, y).buffer(0.15))

    for bid in BLOCKS:
        b = D.by_id[bid]
        e = _road_edge(b)
        if e is None:
            continue
        rd = e.get("road_dist", 99)
        x, y, ang = _door(b, e)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        # bench: straight out from the door; narrow frontages get a close-in one
        for d in ((2.4,) if rd >= 6.5 else (1.2, max(1.4, rd - 1.8), 2.4)):
            bx, by = x + ca * d, y + sa * d
            if ok(bx, by):
                yield "furniture/bench", bx, by, z(bx, by), ang, 1.0
                break
        # bin a step further out, to one side
        for d in ((3.4,) if rd >= 6.5 else (1.5, 3.4)):
            tx, ty = x + ca * d - sa * 1.4, y + sa * d + ca * 1.4
            if ok(tx, ty):
                yield "furniture/bin_steel", tx, ty, z(tx, ty), ang, 1.0
                break
        # bike racks only where there is room between door and street
        if rd >= 6.5:
            for d, s in ((3.6, 2.0), (3.0, -2.0)):
                rx, ry = x + ca * d + sa * s, y + sa * d - ca * s
                if ok(rx, ry):
                    yield "furniture/bike_rack", rx, ry, z(rx, ry), ang + 90, 1.0
                    break