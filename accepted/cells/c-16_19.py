"""c-16_19 - streets and courtyards of the villa quarter on Lyulinska / Perla.

A low village-style neighbourhood: 1-3 floor houses in big grass plots, a few sheds,
two garages and a pair of old warehouses by the commercial yard in the south-east.
What the generic modules leave empty, this file fills:
  - worn dirt paths from every front door to the pavement / kerb,
  - low plot fences at the street (hedge, wire on concrete posts, rural board fence),
  - clothes lines and a sandbox in the back yards,
  - the warehouse yard: gravel apron, plot fence with a gate, a cabinet and a container,
  - benches under the street trees, picnic tables in two yards.
Nothing goes into a traffic lane; heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

HOUSE = ("house", "yes", "apartments", "residential")
PATH_Z = .145                       # a hair above the pavement (0.13), never below it
FENCE_OFF = 1.9                     # plot fence stands this far out from the street wall


def _cls_at(S, x, y):
    for k, g in S.items():
        if shapely.contains(g, Point(x, y)): return k
    return None


def _keepout():
    """Lane areas and building footprints near this cell: nothing of mine may stand there."""
    bx = cell_box(cell_name()).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(bx)]
                             or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs


def cell_name():
    return "c-16_19"


def _runs(a, b, keep, min_len=3.0, step=.8):
    """Parts of the segment a-b that stay outside `keep`, as (s0, s1) metre spans."""
    L = math.dist(a, b)
    if L < .1: return []
    n = max(2, int(L / step))
    ok = [not keep.contains(Point(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)) for k in range(n + 1)]
    out, k = [], 0
    while k <= n:
        if ok[k]:
            k0 = k
            while k + 1 <= n and ok[k + 1]: k += 1
            if L * (k - k0) / n >= min_len: out.append((L * k0 / n, L * k / n))
        k += 1
    return out


def _street_roads():
    """Every drivable way of the region as (LineString, half width, name), near this cell."""
    bb = cell_box("c-16_19").buffer(60)
    out = []
    for r in D.roads:
        if r["kind"] not in R.DRIVE or len(r["pts"]) < 2: continue
        ln = LineString([p[:2] for p in r["pts"]])
        if not shapely.intersects(ln, bb): continue
        out.append((ln, r["width"] / 2, r["tags"].get("name")))
    return out


def _door(b):
    """(point, outward unit vector) of the front door: mapped entrance or middle of the main edge."""
    ring = np.asarray(b["ring"], float)
    ed = b.get("entrances") or []
    if ed:
        e = [e for e in b["edges"] if e["i"] == ed[0]["edge"]]
        if e:
            e = e[0]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            d = (q - p) / np.linalg.norm(q - p)
            pt = p + d * min(max(ed[0].get("at", 0), 0), e["len"])
            n = np.array([d[1], -d[0]])
            return np.array(pt), n / np.linalg.norm(n)
    e = b.main_edge()
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    d = (q - p) / np.linalg.norm(q - p)
    n = np.array([d[1], -d[0]])
    return (p + q) / 2, n / np.linalg.norm(n)


def _fence_wire(m, a, b, r, lod, gate=None):
    """Low wire fence on concrete posts: posts every ~2.2 m, three thin rails. gate = (u0, u1) gap."""
    L = math.dist(a, b)
    if L < 1.2: return
    u = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    spans = [(0.0, L)] if gate is None else [(0.0, max(0, gate[0])), (min(L, gate[1]), L)]
    for s0, s1 in spans:
        if s1 - s0 < .8: continue
        n = max(1, round((s1 - s0) / 2.2))
        for k in range(n + 1):
            s = s0 + (s1 - s0) * k / n
            x, y = a[0] + u[0] * s, a[1] + u[1] * s
            m.box("concrete", (x, y, ground(x, y) + .5), (.07, .07, 1.0), math.degrees(math.atan2(u[1], u[0])), "#b0aca2")
        for h in (.35, .68, .98):
            pts = []
            for s in np.linspace(s0, s1, max(2, round((s1 - s0) / 2.5) + 1)):
                x, y = a[0] + u[0] * s, a[1] + u[1] * s
                pts.append([x, y, ground(x, y) + h])
            m.tube("metal", pts, .011, 4, "#77716a")


def _fence_board(m, a, b, r, lod):
    """Rural fence: weathered wood posts and two loose boards."""
    L = math.dist(a, b)
    if L < 1.2: return
    deg = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    n = max(1, round(L / 2.4))
    wood = r.choice(["#8a7a68", "#a8946f", "#7d6f5e", "#94836d"])
    for k in range(n + 1):
        s = L * k / n
        x, y = a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L
        m.box("wood", (x, y, ground(x, y) + .55), (.09, .09, 1.1), deg, wood)
    for h, t in ((.45, .05), (.85, .04)):
        pts = []
        for s in np.linspace(0, L, 6):
            x, y = a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L
            pts.append([x, y, ground(x, y) + h])
        m.tube("wood", pts, t, 4, wood)


def build(cell, m, lod):
    r = rng(cell, "streets")
    box = cell_box(cell)
    S = surfaces(cell)
    roads = _street_roads()
    lane, hs = _keepout()
    buildings = [b for b in D.buildings if b.get("cell") == cell]
    keep = shapely.union_all([lane, hs])

    paths, fences, lines_yards = [], [], []
    for b in buildings:
        if b.get("kind") not in HOUSE or (b.get("levels") or 1) < 1: continue
        door, n = _door(b)
        # nearest street
        if not roads: continue
        best = min(roads, key=lambda t: t[0].distance(Point(door)))
        ln, hw, name = best
        s = ln.project(Point(door))
        q = ln.interpolate(s)
        q = np.array([q.x, q.y])
        dpath = math.dist(door, q)
        if dpath > 34: continue
        # worn path: door -> just short of the kerb, widened a little at the door
        u = (q - door) / dpath
        end = q - u * (hw + .35)
        if math.dist(door, end) < 1.5: continue
        strip = LineString([tuple(door), tuple(end)]).buffer(.62, cap_style=2, join_style=2).intersection(box)
        if strip.is_empty or strip.intersection(keep).area > .4: continue
        paths.append(strip)
        # plot fence at the street for some plots
        e = b.main_edge()
        if e.get("road_dist", 99) < 17 and e["party"] < .5 and r.random() < .68:
            ring = np.asarray(b["ring"], float)
            p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            d = (p1 - p0) / np.linalg.norm(p1 - p0)
            nn = np.array([d[1], -d[0]])
            if np.dot(nn, n) < 0: nn = -nn                       # away from the house, toward the street
            a = p0 + nn * FENCE_OFF; bpt = p1 + nn * FENCE_OFF
            gate = None
            if dpath < 30:                                       # leave the gate open where the path crosses
                gl = LineString([tuple(door), tuple(q)])
                fl = LineString([tuple(a), tuple(bpt)])
                if shapely.intersects(gl, fl):
                    gp = gl.intersection(fl)
                    if gp.geom_type == "Point":
                        s0 = fl.project(gp)
                        gate = (max(0, s0 - .9), min(fl.length, s0 + .9))
            fences.append((a, bpt, gate, r.random()))
        # clothes line in the back yard of a few houses
        if r.random() < .18:
            ring = np.asarray(b["ring"], float)
            c = np.asarray(b["centre"], float)
            back = max((e for e in b["edges"] if e["party"] < .5), key=lambda e: e.get("road_dist", 0) or 0, default=None)
            if back:
                p0, p1 = ring[back["i"]], ring[(back["i"] + 1) % len(ring)]
                mid = (p0 + p1) / 2
                d = (p1 - p0) / np.linalg.norm(p1 - p0)
                nn = np.array([d[1], -d[0]])
                if np.dot(mid - c, nn) < 0: nn = -nn
                base = mid + nn * 2.6
                if box.contains(Point(base)) and not hs.contains(Point(base)):
                    lines_yards.append((base, d))

    # ---------------- worn paths (dirt, a hair above the pavement)
    for g in paths:
        if g.geom_type == "Polygon" and g.area > .5:
            m.drape("soil", g, PATH_Z, 2.0)
        elif g.geom_type == "MultiPolygon":
            for q in g.geoms:
                if q.area > .5: m.drape("soil", q, PATH_Z, 2.0)

    # ---------------- plot fences
    if lod == 0:
        inb = box.buffer(-.45)
        for a, bpt, gate, kind in fences:
            a, bpt = np.asarray(a, float), np.asarray(bpt, float)
            full = LineString([tuple(a), tuple(bpt)])
            clip = full.intersection(inb)                                  # never leave the cell
            if clip.is_empty: continue
            for seg in (shapely.get_parts(clip) if clip.geom_type.startswith("Multi") else [clip]):
                if seg.geom_type != "LineString" or seg.length < 2.0: continue
                cs = list(seg.coords)
                pa, pb = np.array(cs[0]), np.array(cs[-1])
                L = seg.length
                o = full.project(Point(tuple(pa)))                         # gate spans are in full-line metres
                for s0, s1 in _runs(pa, pb, keep):
                    p0 = pa + (pb - pa) * s0 / L; p1 = pa + (pb - pa) * s1 / L
                    g = None
                    if gate:
                        g = (max(0.0, gate[0] - o - s0), min(s1 - s0, gate[1] - o - s0))
                        if g[1] - g[0] < .8: g = None
                    if kind < .34:                               # clipped hedge
                        zs = [ground(*p) for p in (p0, p1)]
                        kit.hedge(m, [tuple(p0), tuple(p1)], zs, .95 + .25 * kind, lod, rng(tuple(p0), tuple(p1)), half=.32)
                    elif kind < .72:
                        _fence_wire(m, tuple(p0), tuple(p1), r, lod, g)
                    else:
                        _fence_board(m, tuple(p0), tuple(p1), r, lod)

    # ---------------- clothes lines with a bit of laundry
    if lod == 0:
        for base, d in lines_yards:
            t = np.array([-d[1], d[0]])
            for sg in (-1, 1):
                p = base + t * 2.1 * sg
                m.box("wood", (p[0], p[1], ground(*p) + 1.1), (.07, .07, 2.2), 0, "#8a7a68")
            z0 = ground(*base) + 2.05
            a = base - t * 2.1; b2 = base + t * 2.1
            mid = (a + b2) / 2
            m.tube("rail", [[a[0], a[1], z0], [mid[0], mid[1], z0 - .07], [b2[0], b2[1], z0]], .006, 4, "#8f8b84")
            for k in range(2):                                   # two pieces of laundry
                s = .3 + .4 * k
                p = a + (b2 - a) * s
                w = .55 + .2 * k
                col = r.choice(["#c8c2b4", "#9db3c0", "#b56f63", "#7f8f7a", "#d8d2c2"])
                m.quad("fabric", (p[0] - w / 2, p[1], z0 - .05), (p[0] + w / 2, p[1], z0 - .05),
                       (p[0] + w / 2, p[1], z0 - .05 - .75), (p[0] - w / 2, p[1], z0 - .05 - .75), col)

    # ---------------- the warehouse yard in the south-east
    comm = [a for a in D.in_cell("areas", cell) if a.get("kind") == "landuse=commercial"]
    if comm:
        g = shapely.intersection(Polygon(comm[0]["ring"]), box)
        if lod == 0 and not g.is_empty:
            m.drape("gravel", g, .07, 2.0)
        if lod == 0 and g.geom_type in ("Polygon", "MultiPolygon"):
            parts = shapely.get_parts(g) if g.geom_type.startswith("Multi") else [g]
            for p in parts:
                if p.geom_type != "Polygon": continue
                c = list(p.exterior.coords)
                # fence along the boundary that faces a street, only where nothing stands
                for i in range(len(c) - 1):
                    a = np.array(c[i]); b2 = np.array(c[i + 1])
                    L = math.dist(a, b2)
                    if L < 6: continue
                    mid = (a + b2) / 2
                    near = min((ln.distance(Point(mid)) - hw for ln, hw, _ in roads), default=99)
                    if near > 26: continue                       # only the street side gets a fence
                    for s0, s1 in _runs(a, b2, keep):
                        p0 = a + (b2 - a) * s0 / L; p1 = a + (b2 - a) * s1 / L
                        _fence_wire(m, tuple(p0), tuple(p1), r, lod)
    # gravel drive from Lyulinska to the warehouses
    wh = [b for b in buildings if b.get("kind") == "warehouse"]
    if wh and lod == 0:
        b = wh[0]
        e = min((e for e in b["edges"] if e["party"] < .5), key=lambda e: e.get("road_dist", 99), default=None)
        if e:
            ring = np.asarray(b["ring"], float)
            p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            ln, hw, _ = min(roads, key=lambda t: Point(tuple((p0 + p1) / 2)).distance(t[0]))
            s = ln.project(Point(tuple((p0 + p1) / 2))); q = ln.interpolate(s)
            drive = LineString([tuple((p0 + p1) / 2), (q.x, q.y)]).buffer(2.6, cap_style=2).intersection(box)
            if not drive.is_empty:
                m.drape("gravel", drive, .09, 2.0)

    # ---------------- a sandbox in one of the side yards
    if lod == 0:
        cand = [b for b in buildings if b.get("kind") == "house" and (b.get("levels") or 1) >= 2]
        if cand:
            b = cand[r.randrange(len(cand))]
            c = np.asarray(b["centre"], float)
            ring = np.asarray(b["ring"], float)
            x0, y0 = ring.min(0); x1, y1 = ring.max(0)
            for sg in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p = c + np.array(sg) * (np.array([x1 - x0, y1 - y0]) / 2 + 3.2)
                if box.contains(Point(p)) and not hs.contains(Point(p)) \
                        and not any(ln.distance(Point(p)) < 8 for ln, _, _ in roads):
                    z = ground(*p)
                    m.box("wood", (p[0], p[1], z + .16), (2.3, 2.3, .32), 0, "#9a8468")
                    m.polygon("sand", [(p[0] - 1.0, p[1] - 1.0), (p[0] + 1.0, p[1] - 1.0), (p[0] + 1.0, p[1] + 1.0), (p[0] - 1.0, p[1] + 1.0)], z + .27)
                    break
    return m


def place(cell):
    """Benches under the street trees, picnic tables in two yards, yard furniture by the warehouses."""
    r = rng(cell, "props")
    box = cell_box(cell)
    S = surfaces(cell)
    roads = _street_roads()
    buildings = [b for b in D.buildings if b.get("cell") == cell]
    polys = [Polygon(b["ring"]) for b in buildings]

    # ---- benches under big trees near a street
    spots = []
    for p in D.points.get("tree", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        if _cls_at(S, x, y) != "grass": continue
        if any(shapely.contains(pg, Point(x, y)) for pg in polys): continue
        ln, hw, _ = min(roads, key=lambda t: t[0].distance(Point(x, y)))
        d = ln.distance(Point(x, y)) - hw
        if d < 1.2 or d > 14: continue
        if any(math.dist((x, y), s[:2]) < 30 for s in spots): continue
        spots.append((x, y, ln))
        if len(spots) >= 5: break
    for x, y, ln in spots:
        s = ln.project(Point(x, y)); q = ln.interpolate(s)
        rot = math.degrees(math.atan2(q.y - y, q.x - x))
        z = ground(x, y)
        yield "furniture/bench_iron", x, y, z, rot + r.uniform(-6, 6), .95 + .1 * r.random()

    # ---- picnic tables in two of the biggest clear yards
    ys = []
    for b in buildings:
        if b.get("kind") not in HOUSE: continue
        c = np.asarray(b["centre"], float)
        ln, hw, _ = min(roads, key=lambda t: t[0].distance(Point(c)))
        if ln.distance(Point(c)) - hw > 26: continue
        # a spot behind the house, far from the street and from other buildings
        ring = np.asarray(b["ring"], float)
        x0, y0 = ring.min(0); x1, y1 = ring.max(0)
        for sg in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            p = c + np.array(sg) * (np.array([x1 - x0, y1 - y0]) / 2 + 5.5)
            if not box.contains(Point(p)): continue
            if any(shapely.contains(pg, Point(p)) for pg in polys): continue
            if any(ln2.distance(Point(p)) < 9 for ln2, _, _ in roads): continue
            ys.append((p, ln)); break
    r.shuffle(ys)
    for p, ln in ys[:2]:
        s = ln.project(Point(p)); q = ln.interpolate(s)
        yield "furniture/picnic_table", p[0], p[1], ground(*p), math.degrees(math.atan2(q.y - p[1], q.x - p[0])), 1.0

    # ---- the warehouse yard: a container and a power cabinet in the open part
    comm = [a for a in D.in_cell("areas", cell) if a.get("kind") == "landuse=commercial"]
    if comm:
        _, hs = _keepout()
        g = shapely.intersection(Polygon(comm[0]["ring"]), box).buffer(-1.5)
        free = g.difference(hs.buffer(.8))
        parts = [p for p in shapely.get_parts(free) if p.geom_type == "Polygon" and p.area > 12]
        if parts:
            p = max(parts, key=lambda q: q.area)
            c = p.representative_point()
            yield "furniture/container", c.x, c.y, ground(c.x, c.y), r.uniform(0, 180), 1.0
            q = p.buffer(-2).representative_point() if p.area > 120 else c
            yield "furniture/cabinet", q.x, q.y, ground(q.x, q.y), r.uniform(0, 360), 1.0