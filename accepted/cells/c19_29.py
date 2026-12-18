"""c19_29: the BDZ (state railway) depot yard between the Banishora lines.

The generic ground modules only draw the narrow-gauge tram net, so the
standard-gauge depot tracks would leave the yard empty; this file lays them
itself: ballast bed, concrete sleepers, flat-bottomed rails, clipped to the
cell and stopped at the warehouse walls. Around them: worn vehicle tracks in
the concrete yard, a dirt desire line from the 1940 railwaymen's block into
the green, a small fenced garden with a clothes line round the single-storey
house, and a bench under the trees by the block.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from ks import D, ground, rng, surfaces, cell_box

FLATS = "w166925238"          # 1940 brick block, 8 flats
HOUSE = "m2202024357"         # single-storey house, 3 flats
SHEDS = ("w166920976", "w106427916")

GAUGE = 1.435                 # standard gauge, m
RAIL_W = 0.08
RAIL_OFF = GAUGE / 2 + RAIL_W / 2
SLEEP_L, SLEEP_W, SLEEP_H = 2.6, 0.24, 0.13
SLEEP_PITCH = 0.75
BALLAST_W = 3.4
BALLAST_COL = "#6e675c"
RAIL_COL = "#a89e8e"
SLEEP_COL = "#6f6a60"


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0):
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=6)
    for k in ("carriageway", "pavement", "building", "path_paved", "path_unpaved",
              "parking", "playground", "tram_bed", "steps"):
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _zg(xs, ys, dz=0.0):
    return ground(np.asarray(xs, float), np.asarray(ys, float)) + dz


def _track_parts(cell, buildings):
    """[(LineString clipped to the cell box, id)] for the rail_rail ways of this cell,
    de-duplicated (a yard maps the same track several times)."""
    bx = cell_box(cell)
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] != "rail_rail" or r.get("tunnel") or len(r.get("pts") or []) < 2:
            continue
        g = LineString(r["pts"])
        for b in buildings:
            g = g.difference(b.buffer(0.4))          # no rails through a wall
        clip = g.intersection(bx)
        for part in shapely.get_parts(clip):
            if part.geom_type == "LineString" and part.length > 6:
                out.append((part, r["id"]))
    out.sort(key=lambda t: -t[0].length)
    acc, res = [], []
    for g, lid in out:
        if any(shapely.distance(a, g.interpolate(g.length * i / 8)) < 1.2
               for a in acc for i in range(9)):
            continue
        acc.append(g)
        res.append((g, lid))
    return res


def _draw_track(m, g, lod):
    """Ballast bed + sleepers (lod 0) + two rails along one clipped centre line."""
    if lod:                                   # far away: two dark lines only
        n = max(2, int(g.length / 6))
        xy = [(p.x, p.y) for p in (g.interpolate(g.length * i / n) for i in range(n + 1))]
        for sgn in (1, -1):
            m.ribbon("rail", xy, 0.1, lambda xs, ys, s=sgn: _zg(xs, ys, 0.15),
                     color=RAIL_COL, offset=sgn * RAIL_OFF)
        return
    n = max(2, int(g.length / 2.5))
    pts = [g.interpolate(g.length * i / n) for i in range(n + 1)]
    xy = [(p.x, p.y) for p in pts]
    m.ribbon("ballast", xy, BALLAST_W, lambda xs, ys: _zg(xs, ys, 0.05), color=BALLAST_COL)
    for sgn in (1, -1):
        m.ribbon("rail", xy, RAIL_W, lambda xs, ys, s=sgn: _zg(xs, ys, 0.15),
                 color=RAIL_COL, offset=sgn * RAIL_OFF)
    for s in np.arange(SLEEP_PITCH * 0.5, g.length - 0.2, SLEEP_PITCH):
        p = g.interpolate(float(s))
        q = g.interpolate(min(g.length, float(s) + 0.5))
        ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
        z = float(ground(p.x, p.y)) + 0.05
        m.box("concrete", (p.x, p.y, z + SLEEP_H / 2 - 0.05), (SLEEP_L, SLEEP_W, SLEEP_H),
              rot=ang + 90, color=SLEEP_COL)


def _fence_run(m, posts, run):
    pts = [(posts[i][0], posts[i][1]) for i in run]
    for (x, y) in pts:
        z = float(ground(x, y))
        m.tube("wood", [(x, y, z - 0.15), (x, y, z + 0.95)], 0.035, sides=5, color="#7a6a52")
    for h in (0.45, 0.85):
        zs = [float(ground(x, y)) + h for (x, y) in pts]
        m.tube("metal", [(x, y, zz) for (x, y), zz in zip(pts, zs)], 0.018, sides=4,
               color="#6e6a62", caps=False)


def _clothesline(m, p1, p2, r):
    for (x, y) in (p1, p2):
        z = float(ground(x, y))
        m.tube("metal", [(x, y, z - 0.1), (x, y, z + 2.3)], 0.035, color="#9aa0a4")
    z1, z2 = float(ground(*p1)) + 2.25, float(ground(*p2)) + 2.25
    n = 6
    pts = [(p1[0] + (p2[0] - p1[0]) * t / n, p1[1] + (p2[1] - p1[1]) * t / n,
            z1 + (z2 - z1) * t / n - 0.12 * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal", pts, 0.006, sides=4, color="#777777", caps=False)
    for col in ("#d8d2c2", "#b9c3c8", "#c8a99a"):
        t = r.uniform(0.2, 0.8)
        x = p1[0] + (p2[0] - p1[0]) * t
        y = p1[1] + (p2[1] - p1[1]) * t
        z = z1 + (z2 - z1) * t - 0.12 * math.sin(math.pi * t)
        w, h = r.uniform(0.5, 0.7), r.uniform(0.6, 0.85)
        a = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        m.quad("fabric",
               (x - ca * w / 2, y - sa * w / 2, z), (x + ca * w / 2, y + sa * w / 2, z),
               (x + ca * w / 2, y + sa * w / 2, z - h), (x - ca * w / 2, y - sa * w / 2, z - h), col)


def build(cell, m, lod):
    bx = cell_box(cell)
    x0, y0, x1, y1 = bx.bounds
    sf = _sf(cell)
    bld = [Polygon(D.by_id[i].ring) for i in SHEDS] + \
          [Polygon(D.by_id[i].ring) for i in (FLATS, HOUSE)]

    # ---- the depot tracks: rails at every lod, sleepers only near
    for g, lid in _track_parts(cell, bld):
        _draw_track(m, g, lod)

    if lod > 0:
        return

    # ---- worn vehicle tracks in the yard: short dark ribbons leading away
    #      from the long shed walls onto the concrete
    for i in SHEDS:
        b = D.by_id[i]
        r = rng(i, "wear")
        for e in b.edges:
            if e["party"] > 0.5 or e["len"] < 10:
                continue
            a, bq = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            L = math.dist(a, bq)
            n = max(2, int(L / 14))
            for k in range(n):
                t0 = (k + 0.5) / n
                px = a[0] + (bq[0] - a[0]) * t0
                py = a[1] + (bq[1] - a[1]) * t0
                nx, ny = e["normal"]
                pts = [(px + nx * 0.5, py + ny * 0.5)]
                ang = math.atan2(ny, nx) + r.uniform(-0.35, 0.35)
                ok = True
                for s in range(5):
                    px += 2.4 * math.cos(ang)
                    py += 2.4 * math.sin(ang)
                    ang += r.uniform(-0.18, 0.18)
                    if not bx.buffer(-1.0).covers(Point(px, py)):
                        ok = False
                        break
                    if any(pp.intersects(Point(px, py)) for pp in bld):
                        ok = False
                        break
                    pts.append((px, py))
                if ok and len(pts) > 3:
                    m.ribbon("asphalt_old", pts, 3.2 + r.uniform(-0.4, 0.6),
                             lambda xs, ys: _zg(xs, ys, 0.02), color="#8b877c")

    # ---- desire line from the flats' corner into the green to the south-west
    b = D.by_id[FLATS]
    r = rng(FLATS, "path")
    sx, sy = b.ring[1]
    ang = math.atan2(-1.0, -0.25) + r.uniform(-0.15, 0.15)
    pts = [(sx, sy)]
    x, y = sx, sy
    for k in range(14):
        x += 1.4 * math.cos(ang)
        y += 1.4 * math.sin(ang)
        ang += r.uniform(-0.12, 0.12)
        if not bx.buffer(-1.0).covers(Point(x, y)):
            break
        if _blocked(sf, x, y, 0.7):
            break
        pts.append((x, y))
    if len(pts) > 4:
        m.ribbon("soil", pts, 1.1, lambda xs, ys: _zg(xs, ys, 0.03), color="#a08f70")

    # ---- small fenced garden + clothes line round the single-storey house
    hb = D.by_id[HOUSE]
    hp = Polygon(hb.ring)
    hc = hp.centroid
    r = rng(HOUSE, "garden")
    plot = hp.buffer(4.5).intersection(bx)
    for kk in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "building"):
        g = sf.get(kk)
        if g is not None:
            plot = plot.difference(g.buffer(0.6))
    if not plot.is_empty and plot.area > 40:
        if plot.geom_type != "Polygon":
            plot = max(plot.geoms, key=lambda g: g.area)
        ring = list(plot.exterior.coords)[:-1]
        L = LineString(ring + [ring[0]]).length
        cnt = max(6, int(L / 2.2))
        posts = []
        gate_a = math.degrees(math.atan2(hc.y - (y0 + y1) / 2, hc.x - (x0 + x1) / 2))  # gate faces the yard centre
        for k in range(cnt):
            q = shapely.line_interpolate_point(LineString(ring + [ring[0]]), L * k / cnt)
            near = any(sf.get(kk) is not None and sf[kk].buffer(0.3).covers(q)
                       for kk in ("carriageway", "pavement", "path_paved", "path_unpaved",
                                  "parking", "building", "playground"))
            gap = abs((math.degrees(math.atan2(q.y - hc.y, q.x - hc.x)) - gate_a + 180) % 360 - 180) < 14
            posts.append((q.x, q.y, not near and not gap))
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
        pa = (hc.x - 3.4, hc.y + 3.6)                     # clothes line north of the house
        if plot.contains(Point(pa)) and not _blocked(sf, *pa):
            _clothesline(m, (pa[0] - 2.4, pa[1] - 1.0), (pa[0] + 2.4, pa[1] + 1.0), r)

    # ---- a concrete bench seat where the trees shade the flats' corner
    for p in D.points.get("tree", ()):
        if p.get("cell") != cell:
            continue
        if 2030 < p["x"] < 2050 and 4330 < p["y"] < 4350:
            bxp, byp = p["x"] + 2.6, p["y"] - 1.2
            if bx.covers(Point(bxp, byp)) and not _blocked(sf, bxp, byp, 0.8):
                m.box("concrete", (bxp, byp, float(ground(bxp, byp)) + 0.2),
                      (1.8, 0.45, 0.4), rot=200, color="#9a968c")
            break


def place(cell):
    """A bench and a bin for the railwaymen's block, a work van by the shed end."""
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    z = lambda x, y: float(ground(x, y)) + 0.02

    def ok(x, y):
        return B.covers(Point(x, y)) and not _blocked(sf, x, y, 0.6)

    for (x, y, rot) in ((2046.5, 4337.0, 205),):
        if ok(x, y):
            yield "furniture/bench", x, y, z(x, y), rot, 1.0
    for (x, y) in ((2050.5, 4332.0),):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0
    for (x, y, rot, name) in ((2071.0, 4259.0, 32, "vehicles/ducato"),):
        if ok(x, y):
            yield name, x, y, z(x, y), rot, 1.0