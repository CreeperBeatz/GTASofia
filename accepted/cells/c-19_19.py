"""c-19_19: Suhodol Centre - the 1960-2005 single-family rows between 2-ri yuni, Stoichko
Stanislavov and Dab, the garage co-ops, and the Suhodol canal crossing the south-east corner.

The map gives the houses but no front gardens: this file draws the plot fences along the
street edges (metal tube, low plaster wall or clipped hedge, each with a gate gap), the worn
dirt path from gate to front door, yard life behind the houses (clothes lines, wood piles,
tilled beds), a gravel apron at every garage, and the canal as a shallow open channel -
dark bed, water plane and low concrete banks - clipped to this cell. Fences step around the
mapped trees and light poles; nothing stands in a traffic lane or inside a building.
"""
import math
import shapely
import numpy as np
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_HARD = _BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial")
_OPEN = ("grass", "yard", "bare")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae"]
_WALL = ["#d8d4c8", "#cfc9ba", "#c6c1b0", "#b9b4a6"]              # plot wall plaster, sun faded
_TUBE = ["#8f9490", "#828884", "#9aa09c", "#7f8683"]              # galvanised / faded tube fence
_WATER = "#41685f"                                                # the Suhodol: green, not blue
_BED = "#6f6a5e"
_KERB = ["#a5a196", "#9b978c", "#aca89c"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_HARD)
    free = U(_OPEN).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _free(free, x, y, lane=.5):
    return free.contains(Point(x, y)) and not R.in_lane(x, y, lane)


def _line_ok(free, x0, y0, x1, y1, lane=.5, step=.6):
    """the sampled points of the segment when every point on it stands on free ground
    outside the traffic lanes, else None"""
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(2, math.ceil(L / step))
    pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
    return pts if all(_free(free, x, y, lane) for x, y in pts) else None


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _ip(line, s):
    """the point at distance s along a LineString, as (x, y)"""
    q = line.interpolate(s)
    return (q.x, q.y)


def _pieces(line, cuts, minlen=1.2):
    """the sub-polylines of a LineString left after removing the (s0, s1) cut intervals"""
    total = line.length
    kept, s = [], 0.0
    for a, b in sorted((max(0.0, a), min(total, b)) for a, b in cuts if b > a):
        if a > s + .05: kept.append((s, a))
        s = max(s, b)
    if s < total - .05: kept.append((s, total))
    out = []
    for a, b in kept:
        if b - a < minlen: continue
        n = max(2, math.ceil((b - a) / 1.0))
        out.append([_ip(line, a + (b - a) * i / n) for i in range(n + 1)])
    return out



def _tube_fence(m, pts, color, avoid=()):
    line = LineString(pts); L = line.length
    n = max(2, round(L / 2.6))
    posts = [_ip(line, L * i / n) for i in range(n + 1)]
    keep = [p for p in posts if all(math.hypot(p[0] - ax, p[1] - ay) > .9 for ax, ay in avoid)]
    for (x, y) in keep: _pole(m, x, y, 1.15, "metal_dark", .07, color)
    for (a, b) in zip(keep, keep[1:]):
        la = math.hypot(b[0] - a[0], b[1] - a[1])
        if la < .4 or la > 4.6: continue                       # a rail may span a tree gap, no more
        am = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        for vv in (.52, 1.02):
            m.box("metal_dark", (mx, my, ground(mx, my) + vv), (la, .05, .05), rot=am, color=color)


def _wall_fence(m, pts, color):
    runs, acc = [pts[0]], 0.0                              # merge the 1 m samples into ~2.6 m runs
    for p in pts[1:]:
        acc += math.hypot(p[0] - runs[-1][0], p[1] - runs[-1][1])
        if acc >= 2.6: runs.append(p); acc = 0.0
    if len(runs) > 1 and acc > .6: runs.append(pts[-1])
    for (a, b) in zip(runs, runs[1:]):
        la = math.hypot(b[0] - a[0], b[1] - a[1])
        if la < .5: continue
        am = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        z = ground(mx, my)
        m.box("plaster", (mx, my, z + .30), (la, .14, .60), rot=am, color=color)
        m.box("concrete", (mx, my, z + .66), (la, .20, .07), rot=am, color="#b3aea2")


def _hedge_fence(m, pts, r):
    kit.hedge(m, pts, [float(ground(x, y)) for x, y in pts], 1.25, 0, r, half=.35)


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    m.box("wood", (x, y, ground(x, y) + .3), (1.15, .7, .6), rot=a, color="#7d6046")


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    p = poly.representative_point()
    q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
    if not q.is_empty:
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 1, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.4, .6))


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _canal(m, cell, box, sf):
    """the Suhodol canal as an open channel: dark bed, water plane, low concrete banks"""
    ls = None
    for l in D.lines:
        if not (l.get("kind") or "").startswith("waterway"): continue
        if l.get("cell") != cell: continue
        g = LineString([p[:2] for p in l["pts"]]).intersection(box)
        parts = [q for q in (g.geoms if g.geom_type.startswith("Multi") else [g]) if q.geom_type == "LineString" and not q.is_empty]
        if parts:
            p = max(parts, key=lambda q: q.length)
            if ls is None or p.length > ls.length: ls = p
    if ls is None or ls.length < 20: return
    gs = [sf[k] for k in _HARD if sf.get(k) is not None and not sf[k].is_empty]
    hard = shapely.union_all(gs) if gs else shapely.Polygon()
    ribbon = ls.buffer(1.8).intersection(box).difference(hard)
    if ribbon.is_empty: return
    m.drape("soil", ribbon, .09, 2.0, color=_BED)
    m.drape("water", ribbon, .15, 2.0, color=_WATER)
    r = rng(cell, "canal")
    L = ls.length
    for s in np.arange(.6, L - .6, 2.2):
        c = ls.interpolate(s); t = ls.interpolate(min(s + .6, L))
        dx, dy = t.x - c.x, t.y - c.y
        nl = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / nl, dx / nl
        am = math.degrees(math.atan2(dy, dx))
        for side in (1, -1):
            bx, by = c.x + nx * side * 1.98, c.y + ny * side * 1.98
            if not box.buffer(-.2).contains(Point(bx, by)): continue
            m.box("concrete", (bx, by, float(ground(bx, by)) + .25), (2.5, .36, .60), rot=am, color=r.choice(_KERB))


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    poles = [(p["x"], p["y"]) for p in D.points.get("light_pole", []) if p.get("cell") == cell]

    _canal(m, cell, box, sf)

    # ---- plot fences and worn paths in front of the houses
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "apartment"): continue
        r = rng(b.id, "plot")
        ring = b.ring
        c = b.poly().centroid
        E = {e["i"]: e for e in b["edges"]}
        for i in range(len(ring)):
            e = E.get(i)
            if e is None or e.get("party", 0) > .5: continue
            rd = e.get("road_dist")
            if rd is None or rd > 30 or e["len"] < 5: continue
            if r.random() > .8: continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
            mx_, my_ = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            if nx * (mx_ - c.x) + ny * (my_ - c.y) < 0: nx, ny = -nx, -ny
            line = None
            for off in (3.2, 2.4, 4.4):
                f0, f1 = (p[0] + nx * off, p[1] + ny * off), (q[0] + nx * off, q[1] + ny * off)
                if _line_ok(free, *f0, *f1): line = LineString([f0, f1]); break
            if line is None: continue
            avoid = [(x, y) for (x, y) in trees + poles if math.hypot(x - mx_, y - my_) < 14]
            sg = min(max(line.project(c), .25 * line.length), .75 * line.length)
            kind = r.random()
            color = r.choice(_TUBE if kind < .5 else _WALL)
            for pts in _pieces(line, [(sg - 1.2, sg + 1.2)]):
                if kind < .5:
                    _tube_fence(m, pts, color, avoid)
                elif kind < .75:
                    _wall_fence(m, pts, color)
                else:
                    _hedge_fence(m, pts, r)
            gx, gy = _ip(line, sg)
            for s in (-1.2, 1.2):                                       # gate posts
                gp = _ip(line, min(max(sg + s, 0), line.length))
                _pole(m, gp[0], gp[1], 1.25, "metal_dark", .09, color if kind < .5 else "#b3aea2")
            ring_line = LineString(list(ring) + [ring[0]])
            door = ring_line.interpolate(ring_line.project(Point(gx, gy)))
            path = LineString([(gx, gy), (door.x, door.y)]).buffer(.7).intersection(free)
            if not path.is_empty and path.area > 3:
                m.drape("soil", path, .08, 2.0)

    # ---- yard life behind the houses
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "apartment", "yes") or (b.get("levels") or 9) > 3: continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .28, 3.2), math.sin(ang) * min(L * .28, 3.2)
        if r.random() < .45 and L > 7:
            n = max(2, math.ceil(math.hypot(2 * hx, 2 * hy) / .6))
            smp = [(c.x - hx + 2 * hx * i / n, c.y - hy + 2 * hy * i / n) for i in range(n + 1)]
            if all(free.contains(Point(x, y)) for x, y in smp):
                _clothesline(m, c.x - hx, c.y - hy, c.x + hx, c.y + hy, r)
        if r.random() < .4:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 2.6, c.y - 2, c.x + 2.6, c.y + 2))
            if not bed.is_empty and bed.area > 10: _garden(m, bed, r)
        if r.random() < .35:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break

    # ---- gravel aprons at the garages
    for b in D.in_cell("buildings", cell):
        k = b.get("kind")
        big = k in ("shed", "yes") and (b.get("levels") or 1) == 1 and b.poly().area > 60
        if k not in ("garage", "garages") and not big: continue
        apron = b.poly().buffer(3.0).difference(b.poly().buffer(.2)).intersection(free)
        if not apron.is_empty and apron.area > 12:
            m.drape("gravel", apron, .08, 2.5)


def place(cell):
    sf, free = _site(cell)
    def cls(x, y): return _cls(sf, x, y)
    def ok(x, y, want=None):
        c = cls(x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y), 0.0)
    out = []
    def add(name, x, y, rot=0.0, sc=1.0, want=None, lane=1.2):
        if not ok(x, y, want) or R.in_lane(x, y, lane): return
        out.append((name, x, y, z(x, y), rot, sc))
    # the steps on the west: a bench and a bin at the landing
    add("furniture/bench", -5563.6, 2266.2, rot=-115, want=("steps", "pavement", "path_paved"))
    add("furniture/bin_steel", -5560.2, 2237.6, want=("pavement", "path_paved", "grass", "yard"))
    # benches facing the water where the canal passes the yard
    add("furniture/bench", -5452.5, 2246.0, rot=52, want=("grass", "yard"))
    # bins and a postbox by the house cluster on Stoichko Stanislavov
    add("furniture/bin_steel", -5449.8, 2316.5, want=("pavement", "path_paved", "grass", "yard", "bare"))
    add("furniture/postbox", -5447.5, 2302.0, rot=200, want=("pavement", "path_paved", "grass", "yard"))
    # cars on the aprons of the garage co-ops
    add("vehicles/punto", -5426.5, 2341.5, rot=100, want=("yard", "grass", "bare", "industrial"), lane=.6)
    add("vehicles/compact", -5412.0, 2206.0, rot=115, want=("yard", "grass", "bare", "industrial"), lane=.6)
    add("vehicles/hatch", -5572.5, 2247.5, rot=90, want=("yard", "grass", "bare", "industrial"), lane=.6)
    add("vehicles/logan", -5559.0, 2217.5, rot=45, want=("yard", "grass", "bare", "industrial"), lane=.6)
    return out
