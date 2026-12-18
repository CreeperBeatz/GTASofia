"""Cell c00_35 - north-west Moderno predgradie: a villa colony of small 1-2 floor houses
(1936-2004) on deep green plots, garage coops in the lanes behind, streets Vrah Mancho,
Druzhba, Topola, Vulcho Georgiev.

Hand-made details (generic modules leave the plots empty):
- worn dirt gate paths from the pavement to every street-facing house,
- low garden boundaries: plastered/brick walls or metal tube fences with gate posts,
  varied per house, skipped where trees or lanes stand in the way,
- gravel aprons in front of garage doors, worn tracks from the garage lanes to the street,
- benches and bins at the two junctions and under the big roadside trees.
lod 0 only; lod 1 adds nothing (nothing here reads from 700 m).
"""
import math
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

CELL = "c00_35"
X0, Y0, X1, Y1 = -1800.0, 5400.0, -1600.0, 5600.0
CB = cell_box(CELL)

# --- palettes, muted, matching the house archetypes ---------------------------
WALLS = ["#ddd2bc", "#d3c4a6", "#cfc9bc", "#e0d6c0", "#c8bfae", "#d8cbb2", "#c4bcac", "#e4dcc8"]   # plastered garden walls
BRICKW = ["#a87e64", "#9e755c", "#ab8268"]                                                          # bare brick
METAL = "#6e7370"                                                                                    # weathered tube fence
POST = "#b5b0a4"                                                                                    # concrete gate posts
GRAVEL = "#d8d2c4"                                                                                  # aprons
DIRT = "#cfc4b2"                                                                                    # worn paths

def _road_info():
    """key -> (LineString of centre line, half width, name); keys are record ids, names indexed apart."""
    out = {}
    for r in D.in_cell("roads", CELL):
        if len(r.get("pts") or []) > 1:
            nm = (r.get("tags") or {}).get("name")
            out[r.get("id") or nm] = (LineString([p[:2] for p in r["pts"]]), (r.get("width") or 6.0) / 2.0, nm)
    return out

def _house_list():
    """Street-facing house records: (b, best road edge, (line, halfw, name))."""
    RI = _road_info()
    byname = {v[2]: k for k, v in RI.items() if v[2]}
    out = []
    for b in D.in_cell("buildings", CELL):
        k = (b.get("kind") or "").lower()
        if k not in ("house", "yes", "apartments", "residential"): continue
        if (b.get("area") or 0) < 22 or (b.get("levels") or 1) > 3: continue
        best = None
        for e in b.get("edges") or []:
            if e.get("party", 0) > .5 or "road" not in e: continue
            if e["len"] < 3.5 or e.get("road_dist", 99) > 18: continue
            road = RI.get(byname.get(e["road"]))
            if not road: continue
            if best is None or e["road_dist"] < best[0]["road_dist"]: best = (e, road)
        if best: out.append((b, best[0], best[1]))
    return out

def _garage_list():
    out = []
    for b in D.in_cell("buildings", CELL):
        k = (b.get("kind") or "").lower()
        if k not in ("garage", "garages"): continue
        best = None
        for e in b.get("edges") or []:
            if e.get("party", 0) > .5 or "road" not in e: continue
            if e["len"] < 2.7: continue
            if best is None or e.get("road_dist", 99) < best.get("road_dist", 99): best = e
        if best: out.append((b, best))
    return out

def _clipped(geom):
    """Clip a geometry to the cell box; None if what is left is too small."""
    g = geom.intersection(CB)
    return g if (not g.is_empty and g.length > .3) else None

def _seg_box(m, p, q, h, th, mat, color):
    """One garden-wall segment as a box from p to q, height h above the lower end of the ground."""
    L = math.dist(p, q)
    if L < .15: return
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    gz0, gz1 = ground(p[0], p[1]), ground(q[0], q[1])
    zlo = min(gz0, gz1) - .12
    m.box(mat, (mx, my, zlo + (h + .12 + abs(gz1 - gz0)) / 2), (L, th, h + .12 + abs(gz1 - gz0)),
          rot=ang, color=color, bottom=False)

def _metal_fence(m, p, q):
    """Tube fence: posts every ~2.4 m, two rails."""
    L = math.dist(p, q)
    if L < .3: return
    n = max(2, round(L / 2.4) + 1)
    for k in range(n):
        t = k / (n - 1)
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        m.tube("metal_dark", [(x, y, ground(x, y) - .05), (x, y, ground(x, y) + 1.3)], .028, 5, METAL)
    for h in (.55, 1.26):
        m.tube("metal_dark", [(p[0], p[1], ground(p[0], p[1]) + h), (q[0], q[1], ground(q[0], q[1]) + h)], .022, 5, METAL)

def build(cell, m, lod):
    if lod > 0: return
    SF = surfaces(cell)
    bpolys = [Polygon(b["ring"]).buffer(.25) for b in D.in_cell("buildings", cell)]
    treep = [Point(p["x"], p["y"]) for p in D.points["tree"] if p.get("cell") == CELL]

    def inside_building(x, y):
        return any(bp.contains(Point(x, y)) for bp in bpolys)

    def clear_run(pts):
        """Longest stretch of the polyline that stays out of every building."""
        best, cur = [], []
        for x, y in pts:
            if inside_building(x, y):
                if len(cur) > len(best): best = cur
                cur = []
            else:
                cur.append((x, y))
        if len(cur) > len(best): best = cur
        return best if len(best) >= 2 else None

    # ---- houses: worn gate path + low garden boundary -------------------------
    pav = SF.get("pavement")

    def in_pav(x, y):
        return pav is not None and pav.contains(Point(x, y))

    for b, e, road in _house_list():
        r = rng(b["id"], "yard")
        i = e["i"]; ring = b["ring"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        n = e["normal"]                                    # outward unit normal of the edge
        rd, hw = e["road_dist"], road[1]
        to_road = rd - hw                                  # wall to carriageway edge, m
        L = e["len"]
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        door = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        at = lambda s, t: (door[0] + n[0] * s + ux * t, door[1] + n[1] * s + uy * t)
        # where the pavement band ends on the way from the carriageway edge to the house
        f_t = to_road - .2
        while f_t > 2.6 and in_pav(*at(f_t, 0)): f_t -= .25
        for t in (-L * .25, L * .25):                      # the pavement may be wider off-centre
            tt = to_road - .2
            while tt > 2.6 and in_pav(*at(tt, t)): tt -= .25
            f_t = min(f_t, tt)
        # worn dirt path: door -> gate -> to the kerb (the stretch over the pavement
        # lies under it and disappears; the yard stretch is what reads)
        reach = min(max(to_road - .1, 2.0), 12.0)
        line = [at(s, 0) for s in [i * .5 for i in range(int(reach / .5) + 1)]]
        run = clear_run(line)
        g = _clipped(LineString(run)) if run else None
        if g is not None:
            m.drape("gravel", g.buffer(.55, cap_style=1, join_style=1), .09, 3.0, "#e6dfd0")
        # garden boundary wall / fence, on the yard side of the pavement
        f_off = f_t - .35
        if not (3.4 <= f_off <= 17.0) or r.random() >= .82: continue
        if L < 4.4: continue
        h = L / 2                                           # at() measures t from the door projection
        f0, f1 = at(f_off, -h), at(f_off, h)
        if any(inside_building(f0[0] + (f1[0] - f0[0]) * t, f0[1] + (f1[1] - f0[1]) * t) for t in (0, .25, .5, .75, 1)): continue
        g0, g1 = .5 - 1.3 / L, .5 + 1.3 / L                 # gate gap, centred on the door
        if not (.02 < g0 and g1 < .98): continue
        # cut the fence around tree trunks; panels only go between them
        fl = LineString([f0, f1])
        cuts = []
        for t in treep:
            if t.distance(fl) < .8:
                tt = fl.project(t) / fl.length
                rr = .55 / L
                cuts.append((tt - rr, tt + rr))
        def sub(iv, cs):
            out = [iv]
            for c0, c1 in cs:
                nxt = []
                for a, b in out:
                    if c1 <= a or c0 >= b: nxt.append((a, b))
                    else:
                        if c0 > a: nxt.append((a, min(c0, b)))
                        if c1 < b: nxt.append((max(c1, a), b))
                out = nxt
            return out
        segs = []
        for iv in ((0, g0), (g1, 1)):
            segs += [s for s in sub(iv, cuts) if (s[1] - s[0]) * L > .55]
        if not segs: continue
        zg = ground(*door)
        kind = r.random()
        if kind < .58:                                     # plastered low wall
            h, c = r.uniform(.7, 1.0), r.choice(WALLS)
            for t0, t1 in segs:
                _seg_box(m, at(f_off, t0), at(f_off, t1), h, .22, "plaster", c)
        elif kind < .78:                                   # bare brick wall
            h, c = r.uniform(.6, .9), r.choice(BRICKW)
            for t0, t1 in segs:
                _seg_box(m, at(f_off, t0), at(f_off, t1), h, .26, "brick", c)
        else:                                              # metal tube fence
            for t0, t1 in segs:
                _metal_fence(m, at(f_off, t0), at(f_off, t1))
        for t in (g0, g1):                                 # gate posts either side of the gap
            x, y = f0[0] + ux * L * t, f0[1] + uy * L * t
            if inside_building(x, y): continue
            m.box("concrete", (x, y, ground(x, y) + .55), (.34, .34, 1.16),
                  rot=math.degrees(math.atan2(uy, ux)), color=POST)
    # ---- garages: gravel apron at the doors -----------------------------------
    for b, e in _garage_list():
        r = rng(b["id"], "apron")
        i = e["i"]; ring = b["ring"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        n = e["normal"]; L = e["len"]
        d = min(3.0, max(1.5, r.uniform(1.8, 3.0)))
        c0 = (p[0] + n[0] * d, p[1] + n[1] * d); c1 = (q[0] + n[0] * d, q[1] + n[1] * d)
        if inside_building(*c0) or inside_building(*c1): continue
        poly = Polygon([p, q, c1, c0])
        g = _clipped(poly)
        if g is not None:
            m.drape("gravel", g, .085, 3.0, GRAVEL)
    # ---- worn tracks from the garage lanes towards the street ------------------
    for b, e in _garage_list():
        r = rng(b["id"], "track")
        if r.random() > .4: continue
        i = e["i"]; ring = b["ring"]
        p = ((ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2, (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2)
        road = None
        for rr in D.in_cell("roads", CELL):
            ln = LineString([q[:2] for q in rr["pts"]])
            dd = ln.distance(Point(p))
            if road is None or dd < road[0]: road = (dd, ln, (rr.get("width") or 6) / 2)
        if not road or road[0] < 6 or road[0] > 45: continue
        ln, hw = road[1], road[2]
        end = ln.interpolate(ln.project(Point(p)))
        vx, vy = p[0] - end.x, p[1] - end.y
        dist = math.hypot(vx, vy)
        if dist < 3: continue
        vx, vy = vx / dist, vy / dist
        pts = [(p[0] + vx * t, p[1] + vy * t) for t in [x * 1.0 for x in range(1, int((dist - hw - .5) / 1.0) + 1)]]
        run = clear_run(pts)
        if run and len(run) > 1:
            g = _clipped(LineString(run))
            if g is not None:
                m.drape("soil", g.buffer(.8, cap_style=1, join_style=1), .08, 3.0, "#ccc2b0")

def place(cell):
    """Benches and bins at the two junctions and under the roadside trees."""
    SF = surfaces(cell)
    g = SF.get("pavement")
    pav = list(g.geoms) if g is not None and g.geom_type == "MultiPolygon" else ([g] if g is not None else [])

    def free(x, y):
        if x < X0 + 1.5 or x > X1 - 1.5 or y < Y0 + 1.5 or y > Y1 - 1.5: return False
        return any(Polygon(q.exterior).contains(Point(x, y)) for q in pav)

    # the two junctions: Druzhba x Topola, Druzhba x Vrah Mancho
    for jx, jy in ((-1624.4, 5519.5), (-1665.2, 5455.3)):
        r = rng(CELL, "junction", int(jx * 10))
        base = r.uniform(0, 360)
        placed = False
        for dist in (8, 10, 12, 14):
            if placed: break
            for dangle in (base, base + 90, base + 180, base + 270):
                x = jx + dist * math.cos(math.radians(dangle))
                y = jy + dist * math.sin(math.radians(dangle))
                if free(x, y):
                    yield "furniture/bench_iron", x, y, ground(x, y) + .13, dangle + 180, 1.0
                    found = False
                    for bd in (1.4, 1.9, 2.4):
                        for ba in (dangle + 90, dangle - 90, dangle + 45, dangle - 135):
                            bx = x + bd * math.cos(math.radians(ba))
                            by = y + bd * math.sin(math.radians(ba))
                            if free(bx, by):
                                yield "furniture/bin_steel", bx, by, ground(bx, by) + .13, r.uniform(0, 360), 1.0
                                found = True
                                break
                        if found: break
                    placed = True
                    break
    # benches under a few of the biggest roadside trees
    trees = [(p["x"], p["y"]) for p in D.points["tree"] if p.get("cell") == CELL and (p.get("crown") or 0) >= 8]
    r = rng(CELL, "trees")
    r.shuffle(trees)
    used = 0
    for x, y in trees:
        if used >= 3: break
        for dangle in (r.uniform(0, 360), r.uniform(0, 360)):
            bx, by = x + 2.0 * math.cos(math.radians(dangle)), y + 2.0 * math.sin(math.radians(dangle))
            if free(bx, by):
                yield "furniture/bench_flat", bx, by, ground(bx, by) + .13, dangle + 180, 1.0
                used += 1
                break