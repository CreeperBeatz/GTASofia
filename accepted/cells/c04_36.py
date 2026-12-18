"""c04_36 - the old village end of "Moderno predgradie Northwest": low houses of 1888-2000
behind small yard fences, worn dirt paths from every door down to the road, clothes lines in
the back yards, a bench or two under the big trees.

lod 0: paths + fences + laundry.  lod 1: paths only (they read from further away)."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, cell_box, surfaces
from ks import roads as R

CELL = "c04_36"
KINDS = ("house", "yes", "retail", "apartments")
SOIL_TINT = "#cfc0a4"                      # tint over the soil texture: dry packed earth
WOOD = ["#8a7355", "#7d6a4f", "#94815f", "#6f5f49", "#9c8a68"]
PANEL = ["#a19d92", "#948f85", "#aaa69b", "#8b877e"]
FABRIC = ["#aebdc9", "#c8b9a6", "#9fae9a", "#c9c3b2", "#b7a9b4", "#d3cec2"]


def _near_roads(bx):
    near = bx.buffer(30)
    out = []
    for r in R.drivable():
        if r["bridge"]:
            continue
        L = R.line(r)
        if L.intersects(near):
            out.append((L, r))
    return out


def _foot(mid, rlines):
    """Nearest point on a road centre line: (fx, fy, dist, width)."""
    best = None
    for L, r in rlines:
        f = L.interpolate(L.project(Point(mid)))
        d = math.hypot(f.x - mid[0], f.y - mid[1])
        if best is None or d < best[2]:
            best = (f.x, f.y, d, r["width"])
    return best


def _ok(x, y, keep, hs_pos, lane_margin=.35):
    return keep.contains(Point(x, y)) and not hs_pos.contains(Point(x, y)) and not R.in_lane(x, y, lane_margin)


def build(cell, m, lod):
    bx = cell_box(cell)
    keep = bx.buffer(0.8)                           # geometry must stay inside cell + 2 m
    rlines = _near_roads(bx)
    if not rlines:
        return
    SF = surfaces(cell)
    pav = SF.get("pavement")
    yards = SF.get("yard")
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)])
    hs_pos = hs.buffer(0.25)
    houses = [b for b in D.buildings if b.cell == cell and b.kind in KINDS]

    # yard-edge segments that ground/barriers fences (pavement-side edges of big yards),
    # as one geometry: my paths stop in front of them, my own fences yield to them
    gf = []
    if yards is not None and pav is not None:
        pb = pav.buffer(0.9)
        for y in (yards.geoms if hasattr(yards, "geoms") else [yards]):
            if y.geom_type != "Polygon" or y.area < 60:
                continue
            bds = y.boundary
            for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
                if bl.geom_type != "LineString":
                    continue
                cs = list(bl.coords)
                for a, b in zip(cs[:-1], cs[1:]):
                    seg = LineString([a, b])
                    if seg.intersection(pb).length > 1.0:
                        gf.append(seg)
    GF = shapely.union_all(gf) if gf else None
    if GF is not None:
        shapely.prepare(GF)

    def generic_fence(line):
        return GF is not None and GF.distance(line) < 1.6

    for b in houses:
        e = b.main_edge()
        rd = e.get("road_dist")
        if rd is None or rd > 30:
            continue
        ring = b["ring"]
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        nx, ny = e["normal"]
        foot = _foot(mid, rlines)
        if foot is None or foot[2] < 3.5:
            continue
        fx, fy, dist, w = foot
        dx, dy = (fx - mid[0]) / dist, (fy - mid[1]) / dist
        px, py = -dy, dx                            # left of the walking direction
        s0 = (mid[0] + nx * .6, mid[1] + ny * .6)   # a step away from the wall
        end_d = w / 2 + .4                          # stop just inside the lane edge
        Lpath = dist - .6 - end_d
        if GF is not None and Lpath > 1.2:          # stop in front of a garden fence, not through it
            pl = LineString([s0, (s0[0] + dx * Lpath, s0[1] + dy * Lpath)])
            hit = pl.intersection(GF)
            if not hit.is_empty:
                cs = shapely.get_coordinates(hit)
                Lpath = max(0.0, min(math.hypot(x - s0[0], y - s0[1]) for x, y in cs) - .5)

        # ---- worn dirt path from the door to the road
        path_line = None
        if Lpath > 1.2:
            rr = rng(b.id, "path")
            nseg = max(2, math.ceil(Lpath / 2.5))
            amp = rr.uniform(0, .7) * (1 if rr.random() < .5 else -1)
            w0 = rr.uniform(.75, 1.1)
            st, ctr = [], []
            for k in range(nseg + 1):
                t = Lpath * k / nseg
                o = amp * math.sin(math.pi * t / Lpath)
                cx, cy = s0[0] + dx * t + px * o, s0[1] + dy * t + py * o
                if not keep.contains(Point(cx, cy)):
                    break                            # path leaves this cell: stop it here
                ww = w0 * (1 + .22 * math.sin(2.9 * t + amp * 7))
                z = ground(cx, cy) + .085
                st.append(((cx - px * ww / 2, cy - py * ww / 2, z), (cx + px * ww / 2, cy + py * ww / 2, z)))
                ctr.append((cx, cy, z))
            for k in range(len(st) - 1):
                (lx, ly, lz), (rx, ry, rz) = st[k]
                (lx1, ly1, lz1), (rx1, ry1, rz1) = st[k + 1]
                m.quad("soil", (lx, ly, lz), (lx1, ly1, lz1), (rx1, ry1, rz1), (rx, ry, rz), color=SOIL_TINT)
            if len(ctr) > 1:
                path_line = LineString([(c[0], c[1]) for c in ctr])

        if lod != 0:
            continue

        # ---- low garden fence along the street frontage
        dmax = dist - w / 2 - .8
        if dmax >= 1.2 and rd < 26:
            along = math.hypot(q[0] - p[0], q[1] - p[1])
            ux, uy = (q[0] - p[0]) / along, (q[1] - p[1]) / along
            rr = rng(b.id, "fence")
            style = "metal" if (sv := rr.random()) < .45 else "wood" if sv < .65 else "panel" if sv < .80 else "wire"
            pts = None
            for f in (.9, .75, 1.0, .6, .45, .3):
                d = dmax * f * (.96 + .08 * rr.random())
                cand = []
                n = max(2, int(along / 1.6))
                for k in range(n + 1):
                    t = -0.6 + (along + 1.2) * k / n
                    x, y = p[0] + ux * t + nx * d, p[1] + uy * t + ny * d
                    bad = not _ok(x, y, keep, hs_pos)
                    if not bad and pav is not None and f >= .9 and pav.contains(Point(x, y)):
                        bad = True                              # only at the road-side option: stay off the pavement
                    cand.append((x, y, bad))
                if not any(c[2] for c in cand):
                    fl = LineString([(c[0], c[1]) for c in cand])
                    if not generic_fence(fl):
                        pts = [(c[0], c[1]) for c in cand]
                    break
            if pts:
                gate = None
                if path_line is not None:
                    fl = LineString(pts)
                    inter = fl.intersection(path_line)
                    if not inter.is_empty:
                        pts_g = list(shapely.get_parts(inter))
                        g = pts_g[0]
                        gate = (g.x, g.y) if g.geom_type in ("Point", "MultiPoint") else None
                    if gate is None:
                        end = Point(path_line.coords[-1])
                        gp = fl.interpolate(fl.project(end))
                        gate = (gp.x, gp.y)
                _fence(m, pts, style, rng(b.id, "fence2"), gate)

        # ---- clothes line in the back yard
        rl = rng(b.id, "laundry")
        if rl.random() < .16:
            ux2, uy2 = (q[0] - p[0]) / math.hypot(q[0] - p[0], q[1] - p[1]), (q[1] - p[1]) / math.hypot(q[0] - p[0], q[1] - p[1])
            for depth in (2.6, 3.2, 3.9, 4.6):
                bx0, by0 = mid[0] - dx * depth, mid[1] - dy * depth
                corners = [(bx0 + px * s + ux2 * t2, by0 + py * s + uy2 * t2)
                           for s in (-1.7, 1.7) for t2 in (-1.2, 1.2)]
                if all(_ok(x, y, keep, hs_pos, .5) for x, y in corners):
                    a1 = (bx0 + ux2 * 1.6, by0 + uy2 * 1.6)
                    a2 = (bx0 - ux2 * 1.6, by0 - uy2 * 1.6)
                    z1, z2 = ground(*a1), ground(*a2)
                    m.tube("wood", [(a1[0], a1[1], z1 - .05), (a1[0], a1[1], z1 + 1.75)], .04, sides=5)
                    m.tube("wood", [(a2[0], a2[1], z2 - .05), (a2[0], a2[1], z2 + 1.75)], .04, sides=5)
                    m.tube("metal", [(a1[0], a1[1], z1 + 1.7), (a2[0], a2[1], z2 + 1.7)], .007, sides=3)
                    for k in (0.3, 0.62):
                        if rl.random() < .3:
                            continue
                        wx = a1[0] + (a2[0] - a1[0]) * k
                        wy = a1[1] + (a2[1] - a1[1]) * k
                        wz = z1 + (z2 - z1) * k + 1.7
                        col = FABRIC[int(rl.random() * len(FABRIC)) % len(FABRIC)]
                        sway = rl.uniform(-.14, .14)
                        m.quad("fabric",
                               (wx + ux2 * .38, wy + uy2 * .38, wz - .02),
                               (wx - ux2 * .38, wy - uy2 * .38, wz - .02),
                               (wx - ux2 * .34 + px * sway, wy - uy2 * .34 + py * sway, wz - .95),
                               (wx + ux2 * .34 + px * sway, wy + uy2 * .34 + py * sway, wz - .95),
                               color=col)
                    break


def _along(pts, d):
    """Point at arc distance d along a polyline of (x, y); the last point if d runs out."""
    acc = 0.0
    for i in range(len(pts) - 1):
        seg = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        if acc + seg >= d:
            t = (d - acc) / seg if seg else 0.0
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
        acc += seg
    return pts[-1]


def _length(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def _fence(m, pts, style, rr, gate):
    """Low village fence along a polyline of (x, y); gate = (gx, gy) keeps a gap."""
    def gated(x, y):
        return gate is not None and math.hypot(x - gate[0], y - gate[1]) < 1.0

    total = _length(pts)
    step = {"metal": 2.4, "wood": 2.6, "panel": 2.5, "wire": 3.0}[style]
    posts = []
    d = 0.0 if style != "panel" else 1.15
    while d <= total:
        x, y = _along(pts, d)
        posts.append((x, y, ground(x, y)))
        d += step
    if style == "panel":
        a0 = math.degrees(math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0]))
        for i, (x, y, z) in enumerate(posts):
            if gated(x, y):
                continue
            m.box("concrete_panel", (x, y, z + .68), (rr.uniform(2.05, 2.2), .07, rr.uniform(1.26, 1.4)), a0,
                  color=PANEL[i % 4])
            m.box("concrete", (x + math.cos(math.radians(a0)) * 1.25, y + math.sin(math.radians(a0)) * 1.25, z + .71),
                  (.13, .13, 1.42), a0, color="#8f8b81")        # joint post between two panels
        return
    for x, y, z in posts:
        if gated(x, y):
            continue
        if style == "metal":
            m.tube("metal_dark", [(x, y, z - .05), (x, y, z + 1.1)], .026, sides=5)
        elif style == "wood":
            m.box("wood", (x, y, z + .6), (.09, .09, 1.2),
                  math.degrees(math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0])),
                  color=WOOD[int(rr.random() * 5) % 5])
        else:
            m.tube("wood", [(x, y, z - .1), (x, y, z + 1.22)], .04, sides=5,
                   color=WOOD[int(rr.random() * 5) % 5])
    for i in range(len(posts) - 1):
        x1, y1, z1 = posts[i]
        x2, y2, z2 = posts[i + 1]
        if gated((x1 + x2) / 2, (y1 + y2) / 2):
            continue
        if style == "metal":
            for h in (.56, 1.04):
                m.tube("metal_dark", [(x1, y1, z1 + h), (x2, y2, z2 + h)], .015, sides=4)
        elif style == "wood":
            span = math.hypot(x2 - x1, y2 - y1)
            a = math.degrees(math.atan2(y2 - y1, x2 - x1))
            for h in (.34, .74, 1.12):
                m.box("wood", ((x1 + x2) / 2, (y1 + y2) / 2, (z1 + z2) / 2 + h), (span, .045, .17), a,
                      color=WOOD[int(rr.random() * 5) % 5])
        else:
            for h in (.42, .72, 1.02):
                xm, ym = (x1 + x2) / 2, (y1 + y2) / 2
                zm = (z1 + z2) / 2 + h - .05
                m.tube("metal", [(x1, y1, z1 + h), (xm, ym, zm), (x2, y2, z2 + h)], .008, sides=3)


def place(cell):
    """Benches under the big trees, bins by the lamp posts."""
    bx = cell_box(cell)
    SF = surfaces(cell)
    pav = SF.get("pavement")
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)])
    n = 0
    for p in D.points["tree"]:
        if p.get("cell") != cell or (p.get("crown") or 0) < 8.5 or n >= 14:
            continue
        rr = rng(p["x"], p["y"], "bench36")
        if rr.random() > .45:
            continue
        a = rr.uniform(0, 2 * math.pi)
        x, y = p["x"] + math.cos(a) * 1.9, p["y"] + math.sin(a) * 1.9
        if not bx.contains(Point(x, y)) or R.in_lane(x, y, .2) or hs.contains(Point(x, y)):
            continue
        if abs(ground(x + 1, y) - ground(x - 1, y)) > .5 or abs(ground(x, y + 1) - ground(x, y - 1)) > .5:
            continue
        z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else 0.0)
        yield "furniture/bench", x, y, round(z, 2), round(math.degrees(math.atan2(p["y"] - y, p["x"] - x)), 1), 1.0
        n += 1
    for i, p in enumerate(D.points["light_pole"]):
        if p.get("cell") != cell or i % 2:
            continue
        a = math.radians(p.get("arm_dir") or 0) + math.pi
        x, y = p["x"] + math.cos(a) * 1.1, p["y"] + math.sin(a) * 1.1
        if not bx.contains(Point(x, y)) or R.in_lane(x, y, .2) or hs.contains(Point(x, y)):
            continue
        z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else 0.0)
        yield "furniture/bin_steel", x, y, round(z, 2), 0.0, 1.0