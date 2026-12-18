"""Cell c-14_-5 — streets and gardens of the villa quarter along Витошки бор and Синята скала.

The map data carries the houses, the roads and the garden trees; everything a
person added between the street and the house is missing here: gravel and
concrete driveways from the pavement to the door, plank and low-stone garden
fences with a gap where the driveway enters, sheds and clothes lines in the
side yards, an apron and parked cars at the garage co-op, a bench and a bin
by the bus stop. Everything is derived from the map geometry, kept out of the
traffic lanes and the building footprints, and draped on the real terrain.
"""
import math

import shapely
from shapely.geometry import LineString, Point, box as SBox
from shapely.strtree import STRtree

from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ constants
DRIVE_W = 1.5          # half width of a driveway ribbon
DRIVE_DZ = 0.10        # over grass (0.06), below the pavement top (0.13): no coplanar faces
FENCE_SET = 0.45       # fence line stands this far behind the outer edge of the pavement
FENCE_MAX = 2.8        # longest fence panel
FENCE_GAP = 1.9        # half width of the gap a driveway leaves in the fence
PLANK = ["#4a4038", "#55493d", "#5c5f5a", "#4e5548", "#66594c", "#424a44", "#6f675c", "#5d5148"]
STONE = ["#a29b91", "#989187", "#aea79b", "#aaa398"]
SHED = ["#8a7458", "#9a8265", "#7d7466", "#6f7a76", "#a8946f"]
CLOTH = ["#e8e6de", "#8fa0b0", "#b0604e", "#7d8a6a", "#c9c2b4"]
CARS = ["vaz", "logan", "hatch", "saloon", "compact", "wagon", "punto", "hatch5", "minivan", "suzuki"]
GARAGES = ("garages",)
HOUSES = ("house", "apartments", "yes", "residential")
PLAN = {}


def _ctx(cell):
    """Everything the plan needs, once per cell: box, roads, trees, surfaces, STRtrees."""
    bx = D.cells[cell]["bounds"]; box = SBox(*bx)
    roads = []
    for r in D.roads:
        if r["kind"] in ("footway", "steps", "cycleway", "rail_tram", "rail_subway"):
            continue
        ln = LineString(r["pts"])
        if ln.intersects(box.buffer(25)):
            roads.append((ln, r))
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if box.buffer(10).contains(Point(p["x"], p["y"]))]
    near = [(b, b.poly()) for b in D.buildings if b.poly().intersects(box.buffer(30))]
    sf = surfaces(cell)
    return {"box": box, "roads": roads, "rt": STRtree([ln for ln, _ in roads]), "trees": trees,
            "tt": STRtree([Point(t) for t in trees]) if trees else None, "sf": sf, "near": near}


def _near_road(ctx, x, y):
    """(distance, line, record, segment start a, unit direction u) of the nearest drivable road."""
    i = ctx["rt"].query_nearest(Point(x, y))[0]
    ln, r = ctx["roads"][i]
    pt = Point(x, y)
    pi = ln.interpolate(ln.project(pt)); P = (pi.x, pi.y)
    cs = list(ln.coords); best = (1e18, 0)
    for j in range(len(cs) - 1):
        s = LineString(cs[j:j + 2]); d = s.distance(pt)
        if d < best[0]:
            best = (d, j)
    j = best[1]; a = cs[j]; b2 = cs[j + 1]
    dx, dy = b2[0] - a[0], b2[1] - a[1]; L = math.hypot(dx, dy) or 1.0
    return ln.distance(Point(x, y)), ln, r, a, (dx / L, dy / L)


def _outer_edge(sf, P, n, r, tmax=30.0):
    """Distance from the road centre line to the outer edge of carriageway + pavement along n."""
    pav, cw = sf.get("pavement"), sf.get("carriageway")
    last = 0.0; t = 0.25
    while t < tmax:
        q = Point(P[0] + n[0] * t, P[1] + n[1] * t)
        if not ((pav is not None and pav.contains(q)) or (cw is not None and cw.contains(q))):
            break
        last = t; t += 0.25
    return max(last, (r.get("width") or 6.0) / 2)


def _tint(col, f):
    """Multiply a '#rrggbb' colour by f, clamped — per-panel shade jitter."""
    v = [int(col[1 + i:3 + i], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{min(255, max(0, round(x * f))):02x}" for x in v)


def _tree_blocked(ctx, line, clear):
    if ctx["tt"] is None:
        return False
    x0, y0, x1, y1 = line.bounds
    for ix in ctx["tt"].query(SBox(x0 - 2, y0 - 2, x1 + 2, y1 + 2)):
        tx, ty = ctx["trees"][ix]
        if line.distance(Point(tx, ty)) < clear:
            return True
    return False


def _plan(cell):
    """One deterministic pass over the cell: driveways, fence lines, sheds, clothes lines, cars, benches."""
    if cell in PLAN:
        return PLAN[cell]
    ctx = _ctx(cell)
    sf = ctx["sf"]; box = ctx["box"]
    pav = sf.get("pavement"); cw = sf.get("carriageway")
    blds = [b for b in D.in_cell("buildings", cell)]
    bpoly = [(b, b.poly()) for b in blds]
    near = ctx["near"]                     # every building within 30 m, also from other cells
    houses = [(b, p) for b, p in bpoly if b.kind in HOUSES and (b.levels or 9) <= 3]
    garages = [(b, p) for b, p in bpoly if b.kind in GARAGES]
    rand = rng(cell, "details")
    out = {"drives": [], "fences": [], "sheds": [], "lines": [], "aprons": [], "cars": [], "benches": []}

    for b, poly in houses:
        r = rng(b.id, "place")
        c = poly.centroid
        _d, ln, road, a, u = _near_road(ctx, c.x, c.y)
        pi = ln.interpolate(ln.project(c)); P = (pi.x, pi.y)
        n = (c.x - P[0], c.y - P[1]); L = math.hypot(*n) or 1.0; n = (n[0] / L, n[1] / L)
        d = _outer_edge(sf, P, n, road)
        # ---- driveway: from the pavement edge to the wall, shifted sideways until trees allow it
        perp = (-n[1], n[0])
        drive = None
        for shift in (0.0, 3.5, -3.5, 7.0, -7.0):
            O = (P[0] + n[0] * (d - 0.2) + perp[0] * shift, P[1] + n[1] * (d - 0.2) + perp[1] * shift)
            line0 = LineString([O, (c.x, c.y)])
            inter = line0.intersection(poly.boundary)
            geoms = list(getattr(inter, "geoms", [inter]) if not inter.is_empty else [])
            if not geoms:
                continue
            B = min(geoms, key=lambda g: math.hypot(g.x - O[0], g.y - O[1]))
            line = LineString([O, (B.x, B.y)])
            if _tree_blocked(ctx, line, 1.05):
                continue
            g = line.buffer(DRIVE_W, cap_style=2, join_style=2)
            if pav is not None:
                g = g.difference(pav.buffer(0.03))
            if cw is not None:
                g = g.difference(cw.buffer(0.02))
            g = g.difference(shapely.union_all([p for _b, p in bpoly]).buffer(0.05)).intersection(box)
            if g.is_empty or g.area < 8:
                continue
            drive = (g, O, (B.x, B.y), line)
            break
        if drive:
            out["drives"].append(drive)
            if r.random() < 0.6:                       # a car stands on the driveway, nose to the house
                O, B = drive[1], drive[2]
                dx, dy = B[0] - O[0], B[1] - O[1]; L2 = math.hypot(dx, dy) or 1.0
                cx, cy = B[0] - dx / L2 * 2.6, B[1] - dy / L2 * 2.6
                if all(not p.buffer(-0.3).contains(Point(cx, cy)) for _b, p in near):
                    out["cars"].append(("vehicles/" + r.choice(CARS), cx, cy, math.degrees(math.atan2(dy, dx))))
        # ---- garden fence along the pavement, gap where the driveway enters
        if r.random() < 0.75 and d + FENCE_SET < 26:
            F0 = (P[0] + n[0] * (d + FENCE_SET), P[1] + n[1] * (d + FENCE_SET))
            fl = LineString([(F0[0] + u[0] * -30, F0[1] + u[1] * -30), (F0[0] + u[0] * 30, F0[1] + u[1] * 30)]).intersection(box)
            if cw is not None:
                fl = fl.difference(cw.buffer(0.25))
            if pav is not None:
                fl = fl.difference(pav)
            fl = fl.difference(shapely.union_all([p for _b, p in near]).buffer(0.15))
            parts = list(getattr(fl, "geoms", [fl]) if not fl.is_empty else [])
            parts = [p for p in parts if getattr(p, "length", 0) > 2.5]
            if parts:
                kind = "plank" if r.random() < 0.72 else "wall"
                col = r.choice(PLANK) if kind == "plank" else r.choice(STONE)
                h = r.uniform(1.55, 1.85) if kind == "plank" else r.uniform(0.55, 0.7)
                gaps = []
                for dv in out["drives"]:
                    it = dv[0].intersection(fl)
                    for g in list(getattr(it, "geoms", [it]) if not it.is_empty else []):
                        if g.length < 4:
                            t = fl.project(Point(g.centroid.x, g.centroid.y))
                            gaps.append((t - FENCE_GAP, t + FENCE_GAP))
                out["fences"].append((parts, F0, u, kind, col, h, gaps, b))
        # ---- shed behind the house, side yard
        if r.random() < 0.5:
            sx, sy = c.x + n[0] * 7.5, c.y + n[1] * 7.5
            ang = math.degrees(math.atan2(n[1], n[0]))
            ok = (box.buffer(-1.0).contains(Point(sx, sy))
                  and not _tree_blocked(ctx, Point(sx, sy).buffer(0.6), 1.6)
                  and all(not p.buffer(1.7).contains(Point(sx, sy)) for _b, p in near)
                  and all(dv[3].distance(Point(sx, sy)) > 2.2 for dv in out["drives"]))
            if ok:
                out["sheds"].append((sx, sy, ang, r.choice(SHED)))
        # ---- clothes line in the side yard, parallel to the house
        if r.random() < 0.45:
            done = False
            for side in (1.0, -1.0):
                if done:
                    break
                for off in (3.0, 4.5, 6.0):
                    p1 = (c.x + perp[0] * side * off + n[0] * 1.0, c.y + perp[1] * side * off + n[1] * 1.0)
                    p2 = (c.x + perp[0] * side * off + n[0] * 7.0, c.y + perp[1] * side * off + n[1] * 7.0)
                    wl = LineString([p1, p2])
                    if (all(box.buffer(-0.5).contains(Point(*q)) for q in (p1, p2))
                            and not _tree_blocked(ctx, wl, 0.5)
                            and not any(wl.intersects(p) for _b, p in near)):
                        out["lines"].append((p1, p2, [r.choice(CLOTH) for _ in range(3)]))
                        done = True
                        break

    for b, poly in garages:
        e = b.main_edge(); ring = b.ring; i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        nx, ny = e["normal"]
        apr = SBox(min(p[0], q[0]) - 1, min(p[1], q[1]) - 1, max(p[0], q[0]) + 1, max(p[1], q[1]) + 1)
        g = LineString([p, q]).buffer(0.1).union(LineString([(p[0] + nx * 4.5, p[1] + ny * 4.5), (q[0] + nx * 4.5, q[1] + ny * 4.5)]).buffer(0.1))
        g = shapely.Polygon([p, q, (q[0] + nx * 4.5, q[1] + ny * 4.5), (p[0] + nx * 4.5, p[1] + ny * 4.5)])
        if pav is not None:
            g = g.difference(pav.buffer(0.03))
        g = g.difference(poly.buffer(0.05)).intersection(box)
        if not g.is_empty and g.area > 6:
            out["aprons"].append(g)
            rr = rng(b.id, "cars")
            for t in (0.3, 0.72):
                if rr.random() < 0.7:
                    cx, cy = p[0] + (q[0] - p[0]) * t + nx * 2.4, p[1] + (q[1] - p[1]) * t + ny * 2.4
                    if (all(not p2.buffer(-0.3).contains(Point(cx, cy)) for _b, p2 in near)
                            and (g is None or g.contains(Point(cx, cy)))
                            and _near_road(ctx, cx, cy)[0] > 3.6):
                        out["cars"].append(("vehicles/" + rr.choice(CARS), cx, cy, math.degrees(math.atan2(-ny, -nx))))
    # ---- bench and bin at the bus stop
    for s in D.points.get("bus_stop", []):
        if s.get("cell") != cell:
            continue
        rd = math.radians(s.get("road_dir") or 0.0)
        for off in (2.0, -2.0, 3.5, -3.5, 5.0, -5.0):
            for along in (0.0, 3.0, -3.0):
                bx, by = s["x"] - math.sin(rd) * off + math.cos(rd) * along, s["y"] + math.cos(rd) * off + math.sin(rd) * along
                if not box.contains(Point(bx, by)):
                    continue
                if cw is not None and cw.contains(Point(bx, by)):
                    continue
                if any(p.buffer(0.3).contains(Point(bx, by)) for _b, p in near):
                    continue
                if _tree_blocked(ctx, Point(bx, by).buffer(0.4), 1.2):
                    continue
                z = ground(bx, by) + (0.13 if pav is not None and pav.contains(Point(bx, by)) else 0.06)
                out["benches"].append(("furniture/bench", bx, by, s.get("road_dir") or 0.0, z))
                out["benches"].append(("furniture/bin_steel", bx + 1.6, by - 1.6, 0.0, z))
                break
            else:
                continue
            break
    PLAN[cell] = out
    return out


def build(cell, m, lod):
    if lod:
        return                                   # lod 1 and far: the generic layers carry it
    pl = _plan(cell)
    sf = surfaces(cell)
    # ---- driveways and aprons, draped on the terrain
    for g, _O, _B, _ln in pl["drives"]:
        m.drape("gravel" if rng(g.centroid.x, g.centroid.y, "mat").random() < 0.55 else "paving", g, DRIVE_DZ, 2)
    for g in pl["aprons"]:
        m.drape("paving", g, 0.12, 2)
    # ---- garden fences: solid panels, bottom sunk into the ground
    for parts, F0, u, kind, col, h, gaps, _b in pl["fences"]:
        for part in parts:
            cs = list(part.coords)
            s = 0.0
            while s < part.length - 0.6:
                e = min(s + FENCE_MAX, part.length)
                mid = s + (e - s) / 2
                if any(a < part.project(Point(*part.interpolate(mid).coords[0])) < b for a, b in gaps):
                    s = e
                    continue
                p = part.interpolate(s); q = part.interpolate(e)
                mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2
                L = math.hypot(q.x - p.x, q.y - p.y)
                ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
                gz = ground(mx, my)
                fj = rng(f"{mx:.0f}#{my:.0f}", "fj")          # per-panel shade and height jitter
                col = _tint(col, 0.82 + 0.36 * fj.random())
                hp = h * (0.96 + 0.08 * fj.random())
                if kind == "plank":
                    m.box("wood", (mx, my, gz + hp / 2 - 0.08), (L, 0.05, hp + 0.08), rot=ang, color=col, bottom=False)
                    m.box("wood", (p.x, p.y, gz + (hp + 0.1) / 2 - 0.08), (0.09, 0.09, hp + 0.1), rot=ang, color=_tint(col, 0.75), bottom=False)   # post at the panel joint
                else:
                    m.box("stone", (mx, my, gz + hp / 2 - 0.08), (L, 0.24, hp + 0.08), rot=ang, color=col, bottom=False)
                s = e
    # ---- sheds
    for sx, sy, ang, col in pl["sheds"]:
        gz = ground(sx, sy)
        m.box("wood", (sx, sy, gz + 1.05), (2.2, 1.6, 2.1), rot=ang, color=col)
        m.box("roof_metal", (sx, sy, gz + 2.16), (2.5, 1.9, 0.12), rot=ang, color="#6f7a76")
        a = math.radians(ang)
        dx, dy = -math.cos(a), -math.sin(a)                    # door faces the road
        m.box("door", (sx + dx * 0.82, sy + dy * 0.82, gz + 0.95), (0.04, 0.9, 1.9), rot=ang, color="#5d5148", bottom=False)
    # ---- clothes lines with a few sheets
    for (x1, y1), (x2, y2), cloths in pl["lines"]:
        z1, z2 = ground(x1, y1), ground(x2, y2)
        for x, y, z in ((x1, y1, z1), (x2, y2, z2)):
            m.tube("wood", [(x, y, z), (x, y, z + 1.9)], 0.045, 6, "#8a7458")
        zm = (z1 + z2) / 2 + 1.72
        m.tube("metal_dark", [(x1, y1, z1 + 1.72), ((x1 + x2) / 2, (y1 + y2) / 2, zm - 0.07), (x2, y2, z2 + 1.72)], 0.012, 4, "#5c5f63", caps=False)
        for i, col in enumerate(cloths):
            t = 0.3 + 0.2 * i
            cx, cy = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            cz = z1 + (z2 - z1) * t + 1.72 - 0.07 * math.sin(math.pi * t)
            ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
            m.box("fabric", (cx, cy, cz - 0.5), (0.75, 0.02, 1.0), rot=ang, color=col, bottom=False)


def place(cell):
    pl = _plan(cell)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    for name, x, y, rot in pl["cars"]:
        yield name, x, y, ground(x, y) + 0.10, rot, 1.0
    for name, x, y, rot, z in pl["benches"]:
        yield name, x, y, z, rot, 1.0