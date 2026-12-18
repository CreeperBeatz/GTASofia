"""c13_-8: the west side of the Manastirski livadi village: two five-storey brick blocks
over a cluster of single-storey houses, sheds and a small hall by Georgi Tutev, and a
patch of wood on the cell edge. Details: worn dirt paths gate-to-street, gravel aprons in
front of the sheds and the hall, a bench and a bin where the street touches the wood,
a worn path from the street end into the trees, fruit trees in the yards."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10            # worn soil path above terrain
GRAVEL_DZ = 0.09          # shed / hall apron
PATH_W = 1.1
ROAD_KINDS = ("residential", "service", "unclassified", "track", "tertiary")
WOOD_ID = "w1312670850"


def _road_lines(cell, margin=60):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    out = []
    for r in D.roads:
        if r["kind"] not in ROAD_KINDS:
            continue
        p = np.asarray(r["pts"])
        if p[:, 0].max() < x0 - margin or p[:, 0].min() > x1 + margin: continue
        if p[:, 1].max() < y0 - margin or p[:, 1].min() > y1 + margin: continue
        out.append((LineString(r["pts"]), r))
    return out


def _near(ls, x, y):
    best, bd = None, 1e18
    for g, r in ls:
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q, r)
    return best


def _outward(ring, i):
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    return (dy / L, -dx / L), L          # CCW ring: (dy, -dx) points out


def _is_shed(b):
    return b["kind"] in ("shed", "garage", "garages", "industrial", "transportation", "service", "construction") or \
        (b["kind"] == "yes" and (b.get("levels") or 1) == 1 and b.get("height", 3) < 4.2)


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "cell")
    roads = _road_lines(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cbox = box(x0, y0, x1, y1)
    blds = [b for b in D.in_cell("buildings", cell)]
    bpol = {b["id"]: Polygon(b["ring"]) for b in blds}

    # ---- worn dirt paths: from the gate (main edge) to the street kerb
    for b in blds:
        if b["kind"] in ("garage", "garages", "industrial", "transportation", "construction"): continue
        me = b.main_edge()
        if not me: continue
        rd = me.get("road_dist")
        if rd is None or not (1.5 < rd < 40): continue
        i = me["i"]
        (nx, ny), L = _outward(b["ring"], i)
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        mx, my = (p[0] + q[0]) / 2 + nx * .6, (p[1] + q[1]) / 2 + ny * .6
        near = _near(roads, mx, my)
        if not near: continue
        q0, rr = near
        dx, dy = mx - q0.x, my - q0.y
        d = math.hypot(dx, dy) or 1
        off = rr.get("width", 3.5) / 2 + .4
        ex, ey = q0.x + dx / d * off, q0.y + dy / d * off
        if math.hypot(ex - mx, ey - my) < 3: continue
        seg = LineString([(mx, my), (ex, ey)])
        blocked = False
        for oid, poly in bpol.items():
            if oid == b["id"]: continue
            if seg.intersects(poly.buffer(.3)): blocked = True; break
        if blocked: continue
        seg = seg.intersection(cbox)
        if seg.is_empty or seg.length < 2.5: continue
        pts = [seg.interpolate(t).coords[0] for t in np.linspace(0, 1, 8)]
        m.ribbon("soil", pts, PATH_W + r.uniform(-.15, .25), lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#b3a893")

    # ---- gravel apron in front of the sheds and the hall
    for b in blds:
        if not _is_shed(b): continue
        edges = [e for e in b.get("edges") or [] if e["party"] < .5 and e["len"] >= 3]
        if not edges: continue
        e = min(edges, key=lambda e: e.get("road_dist", 99))
        i = e["i"]
        (nx, ny), L = _outward(b["ring"], i)
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        d = 3.2
        poly = Polygon([(p[0] + nx * .1, p[1] + ny * .1), (q[0] + nx * .1, q[1] + ny * .1),
                        (q[0] + nx * d, q[1] + ny * d), (p[0] + nx * d, p[1] + ny * d)]).intersection(cbox)
        if poly.is_empty: continue
        m.drape("gravel", poly, GRAVEL_DZ, 2, color="#d3d1cb")

    # ---- worn path from the street end into the wood (south vertex of the wood)
    wood = next((a for a in D.areas if a["id"] == WOOD_ID), None)
    if wood:
        wg = Polygon(wood["ring"])
        wx0, wy0, wx1, wy1 = wg.bounds
        if wx1 > x0 and wx0 < x1 and wy1 > y0 and wy0 < y1:      # touches this cell
            south = min(wg.exterior.coords, key=lambda p: p[1])  # lowest vertex
            near = _near(roads, south[0], south[1] - 1)
            if near:
                q0, rr = near
                seg = LineString([south, (q0.x, q0.y)]).intersection(cbox)
                if not seg.is_empty and seg.length >= 2.5 and not any(seg.intersects(poly.buffer(.5)) for poly in bpol.values()):
                    pts = [seg.interpolate(t).coords[0] for t in np.linspace(0, 1, 10)]
                    m.ribbon("soil", pts, PATH_W + .1, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#b3a893")
                    # small worn dirt pad where the bench stands at the wood entrance
                    p, p2 = seg.interpolate(.45), seg.interpolate(.55)
                    dx, dy = p2.x - p.x, p2.y - p.y
                    L = math.hypot(dx, dy) or 1
                    nx, ny = -dy / L, dx / L
                    if nx < 0: nx, ny = -nx, -ny
                    bx, by = p.x + nx * 2.2, p.y + ny * 2.2
                    pad = Point(bx, by).buffer(1.3).intersection(cbox)
                    if not pad.is_empty and not R.in_lane(bx, by, .5):
                        m.drape("soil", pad, PATH_DZ, 1.5, color="#b3a893")


def place(cell):
    r = rng(cell, "place")
    roads = _road_lines(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    blds = [b for b in D.in_cell("buildings", cell) if not _is_shed(b)]
    bpol = [Polygon(b["ring"]) for b in blds]
    # fruit trees in the yards
    n = 0
    for b in blds:
        if r.random() > .5 or n >= 5: continue
        cx, cy = b["centre"]
        ang = r.uniform(0, 360)
        d = r.uniform(7, 13)
        px, py = cx + math.cos(math.radians(ang)) * d, cy + math.sin(math.radians(ang)) * d
        if not (x0 + 2 < px < x1 - 2 and y0 + 2 < py < y1 - 2): continue
        if any(poly.buffer(.8).contains(Point(px, py)) for poly in bpol): continue
        if R.in_lane(px, py, 1.5): continue
        if any(shapely.distance(LineString(g), Point(px, py)) < r0.get("width", 4) / 2 + 1.5 for g, r0 in roads): continue
        yield "trees/fruit", px, py, ground(px, py), r.uniform(0, 360), r.uniform(.85, 1.2)
        n += 1
    # bench and bin at the wood entrance: where the worn path leaves the street for the trees
    wood = next((a for a in D.areas if a["id"] == WOOD_ID), None)
    if wood:
        wg = Polygon(wood["ring"])
        south = min(wg.exterior.coords, key=lambda p: p[1])  # lowest vertex of the wood
        near = _near(roads, south[0], south[1] - 1)
        if near:
            q0, rr = near
            seg = LineString([south, (q0.x, q0.y)])
            p, p2 = seg.interpolate(.45), seg.interpolate(.55)
            dx, dy = p2.x - p.x, p2.y - p.y
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L
            if nx < 0: nx, ny = -nx, -ny                      # open ground side (east)
            bx, by = p.x + nx * 2.2, p.y + ny * 2.2
            if (x0 + 1 < bx < x1 - 1 and y0 + 1 < by < y1 - 1) and not R.in_lane(bx, by, .8) \
               and not any(poly.buffer(.5).contains(Point(bx, by)) for poly in bpol):
                face = math.degrees(math.atan2(p.y - by, p.x - bx))   # look back at the path and the wood
                yield "furniture/bench", bx, by, ground(bx, by), face + r.uniform(-8, 8), 1.0
                yield "furniture/bin_steel", bx + nx * .9, by + ny * .9, ground(bx, by), r.uniform(0, 360), 1.0