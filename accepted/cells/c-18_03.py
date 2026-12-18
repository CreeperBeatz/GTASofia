"""c-18_03 - the wedge of village streets: Даскал Стефчо runs diagonally through the cell and
Маджарица, Св. Крал and 740-та hug its edges. What the generic modules leave empty: worn soil
paths from the kerb to each door, low frontage fences with a gate gap where the path crosses,
clothes lines and vegetable patches in the side yards, gravel aprons in front of the two rows
of garages, and benches under the big street trees."""
import math
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, box as SBox, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

WOOD = ["#8a6f52", "#7b6248", "#94795a", "#6f5a41"]
METAL = "#787d82"
CLOTH = ["#c8c2b4", "#a8b4c0", "#c0a8a0", "#b4c0a8", "#d6cfae"]


def _clip(cell, pad=2.0):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return SBox(x0 - pad, y0 - pad, x1 + pad, y1 + pad)


def _roads(cell):
    """the cell's own roads plus every road of the region that runs through the cell"""
    bx = _clip(cell, 0.0)
    out, seen = [], set()
    for r in list(D.in_cell("roads", cell)) + list(D.roads):
        rid = r.get("id")
        if rid in seen or r.get("kind") not in ("residential", "service", "track"):
            continue
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        line = LineString(pts)
        if not line.intersects(bx):
            continue
        seen.add(rid)
        out.append((line, float(r.get("width") or 4.0)))
    return out


def _houses(cell):
    return [b for b in D.buildings if b.cell == cell and b.kind != "garages"
            and (b.kind in ("house", "apartments") or (b.area or 0) > 40)]


def _obstacles(cell):
    """every building near the cell (neighbours in other cells count too)"""
    near = _clip(cell, 30.0)
    return [b for b in D.buildings if b.poly().intersects(near)]


def _frontage(b, roads):
    """the street the house fronts: take the mapped front edge, find its real line among the
    roads, then the kerb point opposite the house and the direction along the street"""
    c = Point(b.centre)
    be = None
    for e in b["edges"]:
        if e.get("road") and e["party"] < .5 and e.get("road_dist", 99) <= 32:
            if be is None or e["road_dist"] < be["road_dist"]:
                be = e
    if be is None:
        return None
    ring = b["ring"]
    i = be["i"] % len(ring)
    p, q = ring[i], ring[(i + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = be["normal"]
    probe = Point(mx + nx * be["road_dist"], my + ny * be["road_dist"])
    line = w = None
    for l, ww in roads:
        if l.distance(probe) < 2.5:
            line, w = l, ww
            break
    if line is None:
        return None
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
                edge=Point(proj.x + nx * off, proj.y + ny * off), d=line.distance(c))


def build(cell, m, lod):
    if lod:
        return
    SF = surfaces(cell)
    pav = SF.get("pavement")
    clip = _clip(cell)
    roads = _roads(cell)
    houses = _houses(cell)
    HS = shapely.union_all([o.poly().buffer(-.2) for o in _obstacles(cell)])
    for b in houses:
        r = rng(b.id, "yard")
        f = _frontage(b, roads)
        if f is None:
            continue
        c = Point(b.centre)
        start = f["edge"]
        end = nearest_points(b.poly(), start)[1]
        ex, ey = start.x - end.x, start.y - end.y
        el = math.hypot(ex, ey) or 1.0
        end = Point(end.x + ex / el * .5, end.y + ey / el * .5)
        ln = LineString([start, end]).intersection(clip)
        parts = [g for g in shapely.get_parts(ln) if g.geom_type == "LineString" and 2.5 < g.length < 45]
        # ---- worn soil path from the kerb to the door, only where the yard is not paved
        if parts:
            g = max(parts, key=lambda g: g.length)
            shape = g.buffer(.45 + r.uniform(-.05, .2), cap_style=2)
            if pav is not None:
                shape = shape.difference(pav)
            if shape.area > 2.0:
                m.drape("soil", shape, .09, 2)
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
            fl = LineString([f0, f1]).intersection(clip)
            wood = r.random() < .55
            ph = 1.05 if wood else 1.2
            pw = .09 if wood else .05
            col = r.choice(WOOD) if wood else METAL
            span = 2.1
            for seg in [g for g in shapely.get_parts(fl) if g.geom_type == "LineString" and g.length > 3.0]:
                n = max(2, int(seg.length / span))
                pts = [seg.interpolate(i / n, normalized=True) for i in range(n + 1)]
                keep = [p for p in pts if p.distance(f["edge"]) > 1.15
                        and not R.in_lane(p.x, p.y, -.05)
                        and not HS.contains(p)]
                gz = [ground(p.x, p.y) + (.13 if pav is not None and pav.contains(p) else .06) for p in keep]
                for p, z in zip(keep, gz):
                    m.box("wood" if wood else "metal_dark", (p.x, p.y, z + ph / 2 - .06), (pw, pw, ph), 0, col)
                for a, b2, za, zb in zip(keep[:-1], keep[1:], gz[:-1], gz[1:]):
                    if a.distance(b2) > span * 1.8:
                        continue
                    mx2, my2 = (a.x + b2.x) / 2, (a.y + b2.y) / 2
                    segl = math.hypot(b2.x - a.x, b2.y - a.y)
                    ang = math.degrees(math.atan2(b2.y - a.y, b2.x - a.x))
                    z = (za + zb) / 2
                    if wood:
                        m.box("wood", (mx2, my2, z + .82), (segl, .04, .13), ang, col)
                        m.box("wood", (mx2, my2, z + .45), (segl, .04, .13), ang, col)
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
                if all(clip.contains(q) and not R.in_lane(q.x, q.y, -.05) and not HS.contains(q) for q in (a, b2)):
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
            if clip.contains(g) and not HS.contains(g) and not (pav is not None and pav.contains(g)):
                rect = affinity.rotate(SBox(-1.4, -2.4, 1.4, 2.4), math.degrees(math.atan2(uy, ux)), origin=(0, 0))
                rect = affinity.translate(rect, g.x, g.y).intersection(clip)
                if not rect.is_empty and not any(R.in_lane(x, y) for x, y in rect.exterior.coords):
                    if pav is not None:
                        rect = rect.difference(pav)
                    if not rect.is_empty and rect.area > 2.0:
                        m.drape("soil", rect, .10, 2)
    # ---- gravel aprons in front of the garage rows, on the door side
    for b in [b for b in D.buildings if b.cell == cell and b.kind == "garages"]:
        r = rng(b.id, "apron")
        E = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 60]
        if not E:
            continue
        e = min(E, key=lambda e: e["road_dist"])
        ring = b["ring"]
        i = e["i"] % len(ring)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        nx, ny = e["normal"]
        d = 4.5 + r.uniform(0, 1.2)
        ap = Polygon([p, q, (q[0] + nx * d, q[1] + ny * d), (p[0] + nx * d, p[1] + ny * d)])
        ap = ap.intersection(clip)
        if ap.is_empty or pav is not None:
            ap = ap.difference(pav) if pav is not None else ap
        if not ap.is_empty and ap.area > 6.0:
            m.drape("gravel", ap, .09, 2)


def place(cell):
    SF = surfaces(cell)
    pav = SF.get("pavement")
    roads = _roads(cell)
    houses = _houses(cell)
    clip = _clip(cell, 0.0)
    HS = shapely.union_all([o.poly().buffer(-.3) for o in _obstacles(cell)])

    def ok(x, y):
        return clip.contains(Point(x, y)) and not R.in_lane(x, y, -.05) and not HS.contains(Point(x, y))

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
        if not ok(x, y):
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
        if not ok(x, y):
            continue
        z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else .06)
        yield "furniture/bin_steel", x, y, z, 0.0, 1.0
    px, py = -5301.0, -857.0
    if ok(px, py):
        yield "furniture/picnic_table", px, py, ground(px, py) + .06, 30.0, 1.0