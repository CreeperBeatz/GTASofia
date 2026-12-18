"""c-17_02 - the village street 741-ва and the Поглед lane on the slope above Горна баня.
What the generic modules leave empty: worn dirt paths from the pavement to each door, low
frontage fences with a gate gap where the path crosses, clothes lines in the side yards,
small vegetable patches, a transformer hut by the power pole, benches under the big trees
and steel bins by the kerb."""
import math
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

WOOD = ["#8a6f52", "#7b6248", "#94795a", "#6f5a41"]
METAL = "#787d82"
CLOTH = ["#c8c2b4", "#a8b4c0", "#c0a8a0", "#b4c0a8", "#d6cfae"]


def _roads(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r.get("kind") in ("residential", "service", "track") and len(r.get("pts") or []) > 1:
            out.append((LineString(r["pts"]), float(r.get("width") or 4.0)))
    return out


def _houses(cell):
    return [b for b in D.buildings if b.cell == cell and b.kind != "garages"
            and (b.kind in ("house", "apartments") or (b.area or 0) > 60)]


def _obstacles(cell):
    """every building near the cell (neighbours in other cells count too)"""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    near = SBox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
    return [b for b in D.buildings if b.poly().intersects(near)]


def _frontage(b, roads):
    """nearest street, the point opposite the house and the direction along the street there"""
    c = Point(b.centre)
    best = None
    for line, w in roads:
        d = line.distance(c)
        if d < 90 and (best is None or d < best[0]):
            best = (d, line, w)
    if best is None:
        return None
    d, line, w = best
    t = line.project(c)
    proj = line.interpolate(t)
    p1 = line.interpolate(max(0.0, t - 1.0))
    p2 = line.interpolate(min(line.length, t + 1.0))
    dx, dy = p2.x - p1.x, p2.y - p1.y
    n = math.hypot(dx, dy) or 1.0
    dirx, diry = dx / n, dy / n
    nx, ny = -diry, dirx
    if (c.x - proj.x) * nx + (c.y - proj.y) * ny < 0:
        nx, ny = -nx, -ny
    off = w / 2 + 0.9
    return dict(line=line, w=w, proj=proj, dir=(dirx, diry), nrm=(nx, ny),
                edge=Point(proj.x + nx * off, proj.y + ny * off), d=d)


def build(cell, m, lod):
    if lod:
        return
    SF = surfaces(cell)
    pav = SF.get("pavement")
    roads = _roads(cell)
    houses = _houses(cell)
    HS = shapely.union_all([o.poly().buffer(-.2) for o in _obstacles(cell)])
    for b in houses:
        r = rng(b.id, "yard")
        f = _frontage(b, roads)
        if f is None:
            continue
        c = Point(b.centre)
        start, end = f["edge"], None
        if pav is not None and pav.distance(c) < 25:
            start = nearest_points(pav, c)[1]
        poly = b.poly()
        end = nearest_points(poly, start)[1]
        ex, ey = start.x - end.x, start.y - end.y
        el = math.hypot(ex, ey) or 1.0
        end = Point(end.x + ex / el * .5, end.y + ey / el * .5)
        ln = LineString([start, end])
        if 2.5 < ln.length < 45:
            m.drape("soil", ln.buffer(.45 + r.uniform(-.05, .2), cap_style=2), .09, 2)
        ux, uy = start.x - c.x, start.y - c.y
        ul = math.hypot(ux, uy) or 1.0
        ux, uy = ux / ul, uy / ul
        # ---- low frontage fence with a gate gap at the path
        if r.random() < .42:
            half = 5.0 + r.uniform(0, 4.5)
            nx, ny = f["nrm"]
            dirx, diry = f["dir"]
            off = f["w"] / 2 + .7
            f0 = (f["proj"].x - dirx * half + nx * off, f["proj"].y - diry * half + ny * off)
            f1 = (f["proj"].x + dirx * half + nx * off, f["proj"].y + diry * half + ny * off)
            fl = LineString([f0, f1])
            wood = r.random() < .55
            ph = 1.05 if wood else 1.2
            pw = .09 if wood else .05
            col = r.choice(WOOD) if wood else METAL
            span = 2.1
            n = max(2, int(fl.length / span))
            pts = [fl.interpolate(i / n, normalized=True) for i in range(n + 1)]
            keep = [p for p in pts if p.distance(f["edge"]) > 1.15
                    and not R.in_lane(p.x, p.y, -.05)
                    and not HS.contains(p)]
            gz = [ground(p.x, p.y) for p in keep]
            for p, z in zip(keep, gz):
                m.box("wood" if wood else "metal_dark", (p.x, p.y, z + ph / 2 - .06), (pw, pw, ph), 0, col)
            for a, b2, za in zip(keep[:-1], keep[1:], gz[:-1]):
                if a.distance(b2) > span * 1.8:
                    continue
                mx, my = (a.x + b2.x) / 2, (a.y + b2.y) / 2
                seg = math.hypot(b2.x - a.x, b2.y - a.y)
                ang = math.degrees(math.atan2(b2.y - a.y, b2.x - a.x))
                z = (za + ground(b2.x, b2.y)) / 2
                if wood:
                    m.box("wood", (mx, my, z + .82), (seg, .04, .13), ang, col)
                    m.box("wood", (mx, my, z + .45), (seg, .04, .13), ang, col)
                else:
                    m.tube("metal_dark", [(a.x, a.y, z + .95), (b2.x, b2.y, z + .95)], .022, 5, col)
                    m.tube("metal_dark", [(a.x, a.y, z + .55), (b2.x, b2.y, z + .55)], .022, 5, col)
        # ---- clothes line in the side yard, just clear of the side wall
        if r.random() < .30:
            px, py = -uy, ux
            for sgn in (1, -1):
                bp = nearest_points(b.poly(), Point(c.x + px * 12 * sgn, c.y + py * 12 * sgn))[1]
                tx, ty = bp.x + px * sgn * 1.0, bp.y + py * sgn * 1.0
                a = Point(tx - ux * 1.7, ty - uy * 1.7)
                b2 = Point(tx + ux * 1.7, ty + uy * 1.7)
                if all(not R.in_lane(q.x, q.y, -.05) and not HS.contains(q) for q in (a, b2)):
                    za, zb = ground(a.x, a.y), ground(b2.x, b2.y)
                    m.tube("metal_dark", [(a.x, a.y, za - .1), (a.x, a.y, za + 2.0)], .035, 5, METAL)
                    m.tube("metal_dark", [(b2.x, b2.y, zb - .1), (b2.x, b2.y, zb + 2.0)], .035, 5, METAL)
                    m.tube("metal_dark", [(a.x, a.y, za + 1.95), (b2.x, b2.y, zb + 1.95)], .008, 4, "#3a3d40")
                    for k in range(2):
                        if r.random() < .7:
                            t = .3 + .4 * k + r.uniform(-.08, .08)
                            cx = a.x + (b2.x - a.x) * t
                            cy = a.y + (b2.y - a.y) * t
                            cz = za + (zb - za) * t + 1.9
                            wq = .55
                            m.quad("fabric", (cx - ux * wq / 2, cy - uy * wq / 2, cz),
                                   (cx + ux * wq / 2, cy + uy * wq / 2, cz),
                                   (cx + ux * wq / 2, cy + uy * wq / 2, cz - .8),
                                   (cx - ux * wq / 2, cy - uy * wq / 2, cz - .8), r.choice(CLOTH))
                    break
        # ---- small vegetable patch
        if r.random() < .22:
            g = Point(c.x + uy * 5.5 + ux * 2.0, c.y - ux * 5.5 + uy * 2.0)
            g = R.push_out(g.x, g.y, .5)
            if g is None:
                continue
            g = Point(g)
            if not any(h.poly().buffer(1.0).contains(g) for h in houses):
                rect = affinity.rotate(SBox(-1.4, -2.4, 1.4, 2.4), math.degrees(math.atan2(uy, ux)), origin=(0, 0))
                rect = affinity.translate(rect, g.x, g.y)
                if not any(R.in_lane(x, y) for x, y in rect.exterior.coords):
                    m.drape("soil", rect, .10, 2)
    # ---- transformer hut by the power pole of the Поглед lane
    for p in [p for p in D.points.get("pole", []) if p.get("cell") == cell][:1]:
        x, y = R.push_out(p["x"] + 2.6, p["y"] - 2.2, .8)
        if x is None or R.in_lane(x, y) or any(b.poly().buffer(.6).contains(Point(x, y)) for b in houses):
            continue
        z = ground(x, y)
        m.box("concrete", (x, y, z + .10), (2.1, 1.5, .30), 0, "#b3aea2")
        m.box("concrete", (x, y, z + .25 + .80), (1.6, 1.0, 1.6), 0, "#a5a199")
        m.box("metal_dark", (x, y - .51, z + .25 + .68), (.8, .05, 1.35), 0, "#6e7a72")
        m.box("metal", (x, y, z + 1.86), (1.7, 1.1, .08), 0, "#8a8f8c")


def place(cell):
    SF = surfaces(cell)
    pav = SF.get("pavement")
    roads = _roads(cell)
    houses = _houses(cell)
    HS = shapely.union_all([o.poly().buffer(-.3) for o in _obstacles(cell)])
    nb = 0
    for t in [t for t in D.points.get("tree", []) if t.get("cell") == cell and (t.get("crown") or 0) >= 10]:
        if nb >= 14:
            break
        x0, y0 = t["x"], t["y"]
        best = None
        for l, w in roads:
            d = l.distance(Point(x0, y0))
            if best is None or d < best[0]:
                best = (d, l)
        if best is None or best[0] > 25:
            continue
        pr = best[1].interpolate(best[1].project(Point(x0, y0)))
        dx, dy = pr.x - x0, pr.y - y0
        n = math.hypot(dx, dy) or 1.0
        x, y = x0 + dx / n * 2.0, y0 + dy / n * 2.0
        if R.in_lane(x, y, -.05) or HS.contains(Point(x, y)):
            continue
        z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else .06)
        nb += 1
        yield "furniture/bench", x, y, z, math.degrees(math.atan2(y0 - y, x0 - x)), 1.0
    for i, b in enumerate(houses):
        if i % 9 != 4:
            continue
        f = _frontage(b, roads)
        if f is None:
            continue
        x = f["edge"].x + f["nrm"][0] * .3
        y = f["edge"].y + f["nrm"][1] * .3
        if R.in_lane(x, y):
            continue
        z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else .06)
        yield "furniture/bin_steel", x, y, z, 0.0, 1.0
    px, py = -5032.0, -1068.0
    if not R.in_lane(px, py) and not any(b.poly().buffer(.5).contains(Point(px, py)) for b in houses):
        yield "furniture/picnic_table", px, py, ground(px, py) + .06, 30.0, 1.0