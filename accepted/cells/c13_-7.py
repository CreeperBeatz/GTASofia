"""c13_-7: village street of the southern edge of Manastirski livadi (Тодор Джебаров,
Васил Стефанов, Йордан Бакалов-Стубел). Single-storey to two-storey houses with tile
roofs, rows of garages, big yards. The generic modules leave the yards empty: here we
add the worn dirt paths people actually take from gate to street, gravel aprons in
front of the garage rows, fruit trees and clothes lines in the yards and a bench by
the street trees."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10            # worn soil path above terrain: over the yard patches, under the pavement
GRAVEL_DZ = 0.09          # garage apron
PATH_W = 1.1
ROAD_KINDS = ("residential", "service", "unclassified", "track", "tertiary")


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


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "cell")
    roads = _road_lines(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cbox = box(x0, y0, x1, y1)
    blds = [b for b in D.in_cell("buildings", cell)]
    bpol = {b["id"]: Polygon(b["ring"]) for b in blds}
    garages = [b for b in blds if b["kind"] in ("garage", "garages", "shed", "industrial", "service", "transportation")]

    # ---- worn dirt paths: from the gate (main edge) to the street kerb
    for b in blds:
        if b["id"] in [g["id"] for g in garages]: continue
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

    # ---- gravel apron in front of the garage / shed / hall rows
    for b in garages:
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

    # ---- clothes lines in two yards, behind the houses
    placed = 0
    for b in blds:
        if placed >= 2: break
        if b["kind"] in ("garage", "garages", "industrial", "service", "transportation", "construction"): continue
        if r.random() > .5: continue
        near = _near(roads, *b["centre"])
        if not near: continue
        q0, _ = near
        cx, cy = b["centre"]
        ux, uy = cx - q0.x, cy - q0.y
        d = math.hypot(ux, uy) or 1
        ux, uy = ux / d, uy / d
        px, py = cx + ux * 9, cy + uy * 9
        if not (x0 + 2 < px < x1 - 2 and y0 + 2 < py < y1 - 2): continue
        if any(poly.buffer(1.5).contains(Point(px, py)) for oid, poly in bpol.items()): continue
        if R.in_lane(px, py, 1.0): continue
        ang = math.degrees(math.atan2(q0.y - cy, q0.x - cx)) + 90
        a = math.radians(ang)
        for s in (-2.2, 2.2):
            x, y = px + math.cos(a) * s, py + math.sin(a) * s
            z = ground(x, y)
            m.tube("metal", [(x, y, z), (x, y, z + 2.2)], .04, 5, color="#8f9294")
        za, zb = ground(px, py) + 2.15, ground(px, py) + 2.15
        m.tube("metal_dark", [(px - math.cos(a) * 2.2, py - math.sin(a) * 2.2, za), (px + math.cos(a) * 2.2, py + math.sin(a) * 2.2, zb)], .012, 4)
        m.tube("metal_dark", [(px - math.cos(a) * 2.2, py - math.sin(a) * 2.2, za - .35), (px + math.cos(a) * 2.2, py + math.sin(a) * 2.2, zb - .35)], .012, 4)
        placed += 1


def place(cell):
    r = rng(cell, "place")
    roads = _road_lines(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    blds = [b for b in D.in_cell("buildings", cell) if b["kind"] not in ("garage", "garages", "industrial", "service", "transportation", "construction")]
    bpol = [Polygon(b["ring"]) for b in blds]
    # fruit trees in the yards
    n = 0
    for b in blds:
        if r.random() > .55 or n >= 6: continue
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
    # a bench and a bin by the street tree line
    main = max(roads, key=lambda t: len(t[0].coords))
    ln = main[0]
    for t in (.38, .62):
        q = ln.interpolate(t)
        q2 = ln.interpolate(min(t + .01, 1.0))
        dx, dy = q2.x - q.x, q2.y - q.y
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        for s in (1, -1):
            bx, by = q.x + nx * s * (main[1].get("width", 4) / 2 + 1.6), q.y + ny * s * (main[1].get("width", 4) / 2 + 1.6)
            if not (x0 + 1 < bx < x1 - 1 and y0 + 1 < by < y1 - 1): continue
            if any(poly.buffer(.5).contains(Point(bx, by)) for poly in bpol): continue
            if R.in_lane(bx, by, .8): continue
            yield "furniture/bench", bx, by, ground(bx, by), math.degrees(math.atan2(q.y - by, q.x - bx)) + r.uniform(-6, 6), 1.0
            yield "furniture/bin_steel", bx + nx * s * .9, by + ny * s * .9, ground(bx, by), r.uniform(0, 360), 1.0
            break