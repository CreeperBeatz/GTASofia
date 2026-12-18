"""c07_03 — centre of Borovo: the newest blocks with ground-floor shops (Мед и Канела,
ДОМЪ, Nature bar), the garage rows, the big paved yard, and the last Природа village
houses. Adds the human traces the map data does not carry: worn desire lines from every
entrance, café terraces with tables in front of the food POIs, village garden fences and
clotheslines on Природа, cars parked in front of the garages, and parking booths at the
yard entrances. Nothing here is a landmark; all of it is ordinary Sofia estate detail."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, Mesh, ground, rng, surfaces, cell_box
from ks import roads

PATH_W = 0.62          # half-width of a worn desire line
GRAV_Z = 0.08          # gravel / soil desire lines above terrain (clears yard .06 by 2 cm)
PAVE_Z = 0.16          # re-laid slabs where the line runs on the pavement (3 cm over .13)
FENCE_H = 1.15         # low wire garden fence in the old village part
POLE_H = 2.3           # clothesline poles
TABLE_TINT = ("#c9c0ac", "#b6ae9e", "#c2b49a")     # worn slab tints for desire lines
SOIL_TINT = ("#7d6f58", "#877a63", "#746753")


def _ent(b, e):
    """Entrance point and the outward normal of its edge."""
    ring = b.ring
    k = int(e["edge"]) % len(ring)
    p, q = ring[k], ring[(k + 1) % len(ring)]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    t = max(0.0, min(float(e.get("at") or 0.0), L)) / L
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), b.edges[k]["normal"]


def _lane_union(near):
    ls = [roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in roads.drivable() if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(near)]
    return unary_union(ls) if ls else Point(1e7, 1e7)


def _desire(m, cell, b, e, lane, blds, keep, r):
    """One worn path: straight out of the door; where it meets a road it carries on
    across (people cross where they like) and wears a second stretch in the next yard."""
    pt, n = _ent(b, e)
    segs = []
    x, y = pt[0] + n[0] * .4, pt[1] + n[1] * .4
    ang = math.atan2(n[1], n[0])
    for _hop in range(2):
        pts = [(x, y)]
        hit_road = False
        for _ in range(80):
            ang += r.uniform(-.05, .05)
            x += math.cos(ang); y += math.sin(ang)
            p = Point(x, y)
            if not keep.box2.contains(p) or blds.contains(p):
                break
            if lane.distance(p) < .25:
                hit_road = True
                break
            pts.append((x, y))
        if len(pts) >= 4:
            segs.append(pts)
        if not hit_road:
            break
        for _ in range(14):                       # step across the road to the far side
            x += math.cos(ang) * .8; y += math.sin(ang) * .8
            if lane.distance(Point(x, y)) > .3:
                break
        else:
            break
    out = []
    for pts in segs:
        g = LineString(pts).buffer(PATH_W, cap_style=1).intersection(keep.box2)
        if g.is_empty:
            continue
        pave = g.intersection(keep.paved)
        rest = g.difference(keep.paved)
        if not pave.is_empty:
            m.drape("paving_slab", pave, dz=PAVE_Z, step=1.2, color=r.choice(TABLE_TINT))
        if not rest.is_empty:
            m.drape(r.choice(("gravel", "gravel", "soil")), rest, dz=GRAV_Z, step=1.2, color=r.choice(SOIL_TINT))
        out.append(g)
    return out


def _garden(m, cell, b, keep, lane, r):
    """Old village plot: low wire fence + a clothesline with a bit of laundry."""
    plot = b.poly().buffer(r.uniform(3.5, 5.0)).intersection(keep.box2)
    if plot.is_empty or plot.area < 60:
        return
    ring = list(plot.exterior.coords) if plot.geom_type == "Polygon" else []
    if not ring:
        return
    line = LineString(ring).difference(keep.blds.buffer(.3))   # never fence through a neighbour
    runs = []
    for ln in getattr(line, "geoms", [line]):          # never fence across a driveway either
        if ln.geom_type == "LineString" and ln.length > 1.5:
            runs += roads.clear(list(ln.coords), .4)
    bad = lambda p: lane.buffer(.12).contains(p) or keep.blds.contains(p)

    def chunks(run):                                   # drop stretches that cross a lane or a wall
        out, cur = [], []
        for i in range(len(run) - 1):
            ax, ay = run[i]; bx, by = run[i + 1]
            n = max(2, int(math.hypot(bx - ax, by - ay) / .3))
            hit = any(bad(shapely.Point(ax + (bx - ax) * j / n, ay + (by - ay) * j / n)) for j in range(n + 1))
            if hit:
                if len(cur) > 1: out.append(cur)
                cur = []
            else:
                if not cur: cur.append((ax, ay))
                cur.append((bx, by))
        if len(cur) > 1: out.append(cur)
        return out
    runs = [ch for run in runs for ch in chunks(run)]
    posts = []
    for run in runs:
        L = LineString(run)
        n = max(1, int(L.length / 2.6))
        for i in range(n + 1):
            p = L.interpolate(L.length * i / n)
            posts.append((p.x, p.y))
    for x, y in posts:
        gz = ground(x, y)
        m.tube("metal_dark", [(x, y, gz + .02), (x, y, gz + FENCE_H)], r=.028, sides=4, color="#57534b")
    for run in runs:                                   # three wires along the kept runs
        gz = ground(run[0][0], run[0][1])
        for z, wr in ((.48, .018), (.84, .018), (1.12, .026)):
            m.tube("metal_dark", [(p[0], p[1], gz + z) for p in run], r=wr, sides=3, caps=False, color="#4a463f")
    # clothesline in the yard, away from the street side
    road_edge = min(b.edges, key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
    n = road_edge["normal"]
    back = (-n[0], -n[1])
    c = b.centre
    for _ in range(6):
        d = r.uniform(4.5, 7.0)
        ax, ay = c[0] + back[0] * d, c[1] + back[1] * d
        pa = (ax - back[1] * 2.2, ay + back[0] * 2.2)
        pb = (ax + back[1] * 2.2, ay - back[0] * 2.2)
        if plot.buffer(-.5).contains(Point(pa)) and plot.buffer(-.5).contains(Point(pb)) \
           and not keep.blds.buffer(.5).contains(Point(pa)) and not keep.blds.buffer(.5).contains(Point(pb)) \
           and not roads.in_lane(*pa, .8) and not roads.in_lane(*pb, .8):
            za, zb = ground(*pa), ground(*pb)
            for p, z in ((pa, za), (pb, zb)):
                m.tube("metal", [(p[0], p[1], z + .02), (p[0], p[1], z + POLE_H)], r=.03, sides=5)
            m.tube("metal", [(pa[0], pa[1], za + POLE_H - .05), (pb[0], pb[1], zb + POLE_H - .05)], r=.008, sides=3, caps=False)
            for i in range(r.randint(2, 4)):          # laundry on the line
                t = .2 + .6 * (i + r.random() * .5) / 4
                lx, ly = pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t
                lz = za + (zb - za) * t
                w = .55
                dx, dy = -back[1] * w / 2, back[0] * w / 2
                col = r.choice(("#c8c4bb", "#9fb0c0", "#c0a8a0", "#b8c0aa", "#d6cfc0"))
                m.quad("fabric", (lx - dx, ly - dy, lz + POLE_H - .08), (lx + dx, ly + dy, lz + POLE_H - .08),
                       (lx + dx, ly + dy, lz + POLE_H - .08 - r.uniform(.55, .8)), (lx - dx, ly - dy, lz + POLE_H - .08 - r.uniform(.55, .8)),
                       color=col)
            break


def _terrace(m, cell, b, p, keep, out):
    """Small café terrace: a paved apron in front of the door."""
    ring = b.ring
    k = int(p["edge"]) % len(ring)
    P0, P1 = ring[k], ring[(k + 1) % len(ring)]
    L = math.hypot(P1[0] - P0[0], P1[1] - P0[1]) or 1.0
    t = max(0.0, min(float(p.get("at") or 0.0), L)) / L
    ax = (P0[0] + (P1[0] - P0[0]) * t, P0[1] + (P1[1] - P0[1]) * t)
    n = b.edges[k]["normal"]
    al = ((P1[0] - P0[0]) / L, (P1[1] - P0[1]) / L)
    w, d = 7.0, 3.0
    a = (ax[0] - al[0] * w / 2, ax[1] - al[1] * w / 2)
    bq = (ax[0] + al[0] * w / 2, ax[1] + al[1] * w / 2)
    poly = Polygon([a, bq, (bq[0] + n[0] * d, bq[1] + n[1] * d), (a[0] + n[0] * d, a[1] + n[1] * d)])
    g = poly.intersection(keep.box2).difference(keep.blds).difference(keep.lane)
    if g.is_empty or g.area < 6:
        return
    m.drape("paving_slab", g, dz=.14, step=2.0, color="#c7bda6")
    for s in (-1.7, 1.7):                             # tables go to place()
        tx, ty = ax[0] + al[0] * s + n[0] * 1.7, ax[1] + al[1] * s + n[1] * 1.7
        if not roads.in_lane(tx, ty, .6):
            out.append(("furniture/picnic_table", tx, ty, .14, math.degrees(math.atan2(al[1], al[0])), 1.0))


class _Keep:
    def __init__(self, cell):
        self.box2 = sbox(*D.cells[cell]["bounds"]).buffer(1.8)
        near = sbox(*D.cells[cell]["bounds"]).buffer(30)
        self.lane = _lane_union(near)
        self.blds = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)])  # the checker counts neighbours too
        S = surfaces(cell)
        ps = [S[k] for k in ("path_paved", "pavement") if k in S]
        self.paved = unary_union(ps) if ps else Point(1e7, 1e7)
        shapely.prepare(self.lane); shapely.prepare(self.blds)


FOOD = ("amenity=cafe", "amenity=restaurant", "amenity=fast_food", "amenity=bar")


def build(cell, m, lod):
    if lod >= 1:
        return
    keep = _Keep(cell)
    r = rng(cell, "cells")
    for b in D.in_cell("buildings", cell):
        rb = rng(b.id, "paths")
        for e in b.entrances or ():
            if e.get("kind") in ("staircase", "main", "yes", "shop", "service", None):
                _desire(m, cell, b, e, keep.lane, keep.blds, keep, rb)
        if b.kind in ("house", "detached"):
            _garden(m, cell, b, keep, keep.lane, rng(b.id, "garden"))
    terrace_items = []
    for b in D.in_cell("buildings", cell):
        for p in b.pois:
            if p["kind"] in FOOD and str(p.get("level") or "0") in ("0", "0.5"):
                _terrace(m, cell, b, p, keep, terrace_items)
                break
    # parking booths at the yard entrances, pushed clear of the lane
    for pt in [q for q in D.points.get("parking_entrance", []) if q["cell"] == cell]:
        a = math.radians(pt.get("road_dir") or 0)
        px, py = -math.sin(a), math.cos(a)
        spot = None
        for s in (1, -1):
            cx, cy = pt["x"] + px * 2.6 * s, pt["y"] + py * 2.6 * s
            if not roads.in_lane(cx, cy, 1.2) and keep.box2.contains(Point(cx, cy)) and not keep.blds.buffer(1.2).contains(Point(cx, cy)):
                spot = (cx, cy); break
        if spot is None:
            spot = roads.push_out(pt["x"] + px * 2.6, pt["y"] + py * 2.6, 1.2)
            if spot is not None and (keep.blds.buffer(1.2).contains(Point(*spot)) or roads.in_lane(*spot, 1.2)):
                spot = None
        if spot is None:
            continue
        cx, cy = spot
        deg = math.degrees(a)
        gz = ground(cx, cy)
        m.box("concrete", (cx, cy, gz + 1.2), (1.25, 1.5, 2.4), rot=deg, color="#b9b4a8")
        m.box("flat", (cx, cy, gz + 2.47), (1.45, 1.7, .14), rot=deg, color="#8f8a80", bottom=False)
    m.notes.append("c07_03 cells: %d tables" % len(terrace_items))


def place(cell):
    keep = _Keep(cell)
    for b in D.in_cell("buildings", cell):
        if b.kind == "garages":                        # a couple of cars in front of the garages
            r = rng(b.id, "cars")
            fronts = [e for e in b.edges if (e.get("road_dist") or 99) < 25]
            e = max(fronts or b.edges, key=lambda e: e["len"])   # the long front of the row, not the road edge
            ring = b.ring
            k = int(e["i"]) % len(ring)
            P0, P1 = ring[k], ring[(k + 1) % len(ring)]
            L = math.hypot(P1[0] - P0[0], P1[1] - P0[1]) or 1.0
            al = ((P1[0] - P0[0]) / L, (P1[1] - P0[1]) / L)
            n = e["normal"]
            parked = 0
            for t in (.2, .35, .5, .65, .8):
                for dd in (2.2, 3.2, 4.2):
                    x, y = P0[0] + al[0] * L * t + n[0] * dd, P0[1] + al[1] * L * t + n[1] * dd
                    if keep.box2.contains(Point(x, y)) and not roads.in_lane(x, y, .9) \
                       and not keep.blds.contains(Point(x, y)):
                        yield r.choice(("vehicles/vaz", "vehicles/hatch", "vehicles/logan", "vehicles/compact", "vehicles/wagon")), \
                            x, y, ground(x, y), math.degrees(math.atan2(al[1], al[0])) + r.choice((0, 180)), 1.0
                        parked += 1
                        break
                if parked >= 2:
                    break
    for b in D.in_cell("buildings", cell):
        placed = []                                       # one terrace per building, tables not piled up
        for p in b.pois:
            if p["kind"] in FOOD and str(p.get("level") or "0") in ("0", "0.5"):
                ring = b.ring
                k = int(p["edge"]) % len(ring)
                P0, P1 = ring[k], ring[(k + 1) % len(ring)]
                L = math.hypot(P1[0] - P0[0], P1[1] - P0[1]) or 1.0
                t = max(0.0, min(float(p.get("at") or 0.0), L)) / L
                ax = (P0[0] + (P1[0] - P0[0]) * t, P0[1] + (P1[1] - P0[1]) * t)
                n = b.edges[k]["normal"]
                al = ((P1[0] - P0[0]) / L, (P1[1] - P0[1]) / L)
                for s in (-1.7, 1.7):
                    tx, ty = ax[0] + al[0] * s + n[0] * 1.7, ax[1] + al[1] * s + n[1] * 1.7
                    if not roads.in_lane(tx, ty, .6) and not keep.blds.contains(Point(tx, ty)) \
                       and all(math.hypot(tx - qx, ty - qy) > 2.5 for qx, qy in placed):
                        yield "furniture/picnic_table", tx, ty, ground(tx, ty) + .14, math.degrees(math.atan2(al[1], al[0])), 1.0
                        placed.append((tx, ty))