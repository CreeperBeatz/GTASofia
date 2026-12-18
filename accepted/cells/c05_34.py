"""Cell c05_34 — village end of Moderna predgradie: single-family houses with deep
front gardens along 357-ма (dust), Справедливост, Надежда and the 359-та / 360-та
cross streets.  The map data has no paths, fences or yard furniture here, so this
file adds what the eye expects: worn dirt and slab paths from every gate to its
front door (arch/house.py puts the door mid-wall of the main edge — reproduced
here), low garden fences with gate posts along the street frontages, concrete
aprons and oil stains at the garage clusters, and a few clothes lines in the
yards.  Nothing tall stands near a carriageway; nothing of mine leaves the cell."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box
from ks import roads as R
from ks.build import arch_of

CELL = "c05_34"
DIRT_Z = 0.10        # worn dirt path: above the 0.06 grass, below the pavement
PAVE_Z = 0.13        # slab path and concrete apron: pavement height
GATE_W = 1.9         # gate opening in a garden fence
FENCE_MAX = 11.0     # never fence further than this from the wall
PATH_MAX = 26.0      # no path longer than this (deep gardens keep their grass)

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
CONC = ("#b6b2aa", "#aca8a0", "#c0bcb4", "#a29e96")
CONC_DARK = ("#8f8b83", "#9a968e")
WOODC = ("#8d7d64", "#9a8a6e", "#7f7159")
FENCE_C = ("#a8a49c", "#9d9991", "#b2aea6")               # concrete panel fence, sun-greyed
HEDGC = ("#5d7a4a", "#556f45", "#638052")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols, clip, res):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1, resolution=res).intersection(clip)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _fence_run(m, pts, style, r, trees, clip):
    """One fence line: posts every <= 2.6 m, infill between; pieces outside the
    cell or on a carriageway are cut, whole runs shorter than 2.5 m dropped."""
    ls = LineString(pts).intersection(clip)
    for g in getattr(ls, "geoms", [ls]):
        if g.geom_type != "LineString" or g.length < 2.5:
            continue
        cs = list(g.coords)
        n = max(1, round(g.length / 2.6))
        posts = [g.interpolate(i / n * g.length) for i in range(n + 1)]
        ang = math.degrees(math.atan2(cs[-1][1] - cs[0][1], cs[-1][0] - cs[0][0]))
        h = 1.55 if style != "hedge" else 1.35
        for p in posts:
            if any(math.dist((p.x, p.y), t) < 0.8 for t in trees):
                continue                                    # a trunk grows through it
            m.box("concrete", (p.x, p.y, ground(p.x, p.y) + h / 2 - 0.05),
                  (0.16, 0.16, h + 0.1), ang, "#a5a199")
        for a, b in zip(posts[:-1], posts[1:]):
            L = math.dist((a.x, a.y), (b.x, b.y))
            if L < 0.5:
                continue
            mx, my = (a.x + b.x) / 2, (a.y + b.y) / 2
            gz = ground(mx, my)
            a2 = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
            if style == "panel":
                # every panel its own shade and a few cm of height: a run of identical
                # panels reads as one white wall from the street
                ph = 1.3 + r.uniform(-0.05, 0.05)
                m.box("concrete", (mx, my, gz + 0.2 + ph / 2), (L - 0.1, 0.07, ph), a2, r.choice(FENCE_C))
            elif style == "board":
                col = r.choice(WOODC)
                for z in (0.45, 0.95, 1.4):
                    m.box("wood", (mx, my, gz + z), (L - 0.05, 0.045, 0.24), a2, col)
            elif style == "hedge":
                m.box("hedge", (mx, my, gz + h / 2), (L, 0.55, h), a2, r.choice(HEDGC))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                         # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- the front of a house
def _front(b):
    """(door point, outward normal, wall length, has real door) of the main edge.
    arch/house.py cuts the door at mid-bay of the longest free wall; reproduce it
    so every path meets the real door, not a random spot of plaster."""
    e = b.main_edge()
    if e is None or e.get("party", 1) > 0.5:
        return None
    ring, i = b.ring, e["i"]
    n = len(ring)
    p, q = ring[i], ring[(i + 1) % n]
    L = math.dist(p, q)
    if L < 2.2:
        return None
    nb = max(1, round(L / (3.4 + 0.8 * min(1, max(0, (b["area"] - 160) / 120)))))
    du, door = L / 2, False
    if nb >= 3:
        s = L / nb
        du, door = (nb // 2) * s + (s - 1.0) / 2 + 0.5, True
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = uy, -ux
    a = sum(ring[k][0] * ring[(k + 1) % n][1] - ring[(k + 1) % n][0] * ring[k][1] for k in range(n)) / 2
    if a < 0:
        nx, ny = -nx, -ny
    return (p[0] + ux * du, p[1] + uy * du), (nx, ny), L, du, door


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "street")
    fine = lod == 0
    step = 4 if fine else 16
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    box_in = box(x0 + 0.6, y0 + 0.6, x1 - 0.6, y1 - 0.6)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    roads = [(rd, LineString(rd["pts"]), (rd.get("tags") or {}).get("surface"))
             for rd in D.roads if rd.get("kind") not in ("footway", "path", "steps")]
    bs = D.in_cell("buildings", cell)
    bpolys = {b["id"]: Polygon(b.ring) for b in bs}
    # +0.45, not +0.15: the check measures the lane at width/2 - 0.1 and my hedge is
    # 0.55 m thick, so its far face would reach 2.5 cm into the checked lane.
    lane = unary_union([R.line(rd).buffer(rd["width"] / 2 + 0.45, cap_style=2)
                        for rd, _, _ in roads if not rd.get("tunnel") and not rd.get("bridge")])
    not_lane = box(x0 - 50, y0 - 50, x1 + 50, y1 + 50).difference(lane)
    clip = box_in.intersection(not_lane)                    # where my geometry may stand
    keep = box_in.buffer(-0.15)                             # posts of things I hang in the air
    res = 3 if fine else 1

    def clear_of_others(pt, self_id, pad=0.4):
        for bid, g in bpolys.items():
            if bid != self_id and g.buffer(pad).covers(Point(pt)):
                return False
        return True

    for b in bs:
        arch = arch_of(b)
        if arch == "house" and not (b.get("parts") or []):
            f = _front(b)
            if f is None:
                continue
            (dx, dy), (nx, ny), L, du, door = f
            rr = rng(b["id"], "front")
            # nearest road for the path end and the fence depth
            best = None
            for rd, l, surf in roads:
                d = l.distance(Point(dx, dy))
                if best is None or d < best[0]:
                    best = (d, rd, l, surf)
            d0, rd, l, surf = best
            wall_d = max(0.0, d0 - 2.3)
            # ---- path: door -> gate -> road verge
            S = (dx + nx * 2.3, dy + ny * 2.3)
            if d0 <= PATH_MAX:
                C = l.interpolate(l.project(Point(S)))
                E = R.push_out(C.x, C.y, 0.5)
                if E is None or math.dist(E, (C.x, C.y)) > 8:
                    E = (C.x, C.y)
                vx, vy = E[0] - S[0], E[1] - S[1]
                vl = math.hypot(vx, vy) or 1e-9
                wig = rr.uniform(-0.9, 0.9)
                M = (S[0] + vx * 0.55 - vy / vl * wig, S[1] + vy * 0.55 + vx / vl * wig)
                pts = [S, M, E]
                # cut the ribbon where it would cross another lane or a building
                line = LineString(pts)
                hit = None
                for t in range(1, 21):
                    p = line.interpolate(line.length * t / 20)
                    if R.in_lane(p.x, p.y, 0.0) and t > 6:
                        hit = t
                        break
                    if not clear_of_others((p.x, p.y), b["id"], 0.3) and t < 18:
                        hit = t
                        break
                if hit is not None:
                    last = line.interpolate(line.length * (hit - 1) / 20)
                    pts = [(p.x if hasattr(p, "x") else p[0], p.y if hasattr(p, "y") else p[1])
                           for p in pts[:hit]]
                    pts.append((last.x, last.y))
                else:
                    pts = [(p[0], p[1]) for p in pts]
                if math.dist(pts[0], pts[-1]) > 2.0 and LineString(pts).length > 2.0:
                    paved = surf == "asphalt"
                    _ribbon(m, pts, 1.4, "paving_slab" if paved else "gravel",
                            "#c8c4ba" if paved else "#c5bba5", DIRT_Z if not paved else PAVE_Z,
                            step, rr, fine, DIRT_DARK + DIRT_LIGHT if not paved else PATCH_DARK + PATCH_LIGHT,
                            clip, res)
            if not door:
                # short wall, no door in the model: a threshold slab instead
                g = shapely.Point(dx + nx * 0.9, dy + ny * 0.9).buffer(1.05, resolution=5)
                g = g.intersection(clip)
                if not g.is_empty:
                    m.drape("concrete", g, PAVE_Z, 4, "#b0aca3")
            # ---- garden fence along the street front (lod 0 only: too fine to see afar)
            off = min(FENCE_MAX, max(2.4, wall_d - 1.5))
            if fine and wall_d > 3.5:
                ux, uy = -ny, nx                            # along-wall unit (out normal turned 90°)
                a = (dx - ux * (L / 2 + 1.2) + nx * off, dy - uy * (L / 2 + 1.2) + ny * off)
                bpt = (dx + ux * (L / 2 + 1.2) + nx * off, dy + uy * (L / 2 + 1.2) + ny * off)
                ls = LineString([a, bpt])
                if not any(ls.intersects(g.buffer(0.3)) for bid, g in bpolys.items() if bid != b["id"]):
                    style = rr.choices(["panel", "board", "hedge"], [0.45, 0.3, 0.25])[0]
                    # gate gap centred on the door
                    t = ls.project(Point(dx + nx * off, dy + ny * off))
                    t0, t1 = max(0.0, t - GATE_W / 2), min(ls.length, t + GATE_W / 2)
                    segs = []
                    if t0 > 0.05:
                        segs.append(ls.coords[:1] + [ls.interpolate(t0).coords[0]])
                    if t1 < ls.length - 0.05:
                        segs.append([ls.interpolate(t1).coords[0]] + list(ls.coords[1:]))
                    for sgm in segs:
                        _fence_run(m, sgm, style, rr, trees, clip)
                    for tp in (ls.interpolate(t0), ls.interpolate(t1)):   # gate posts
                        if clip.buffer(0.05).covers(Point(tp.x, tp.y)):
                            m.box("concrete", (tp.x, tp.y, ground(tp.x, tp.y) + 0.8),
                                  (0.22, 0.22, 1.6), 0, "#9b978f")
        elif arch == "utility":
            # concrete apron on the open side of garages and sheds
            use = (b.get("cad") or {}).get("use")
            if use not in (180, 470, 480, None) or b["area"] > 80:
                continue
            frees = [e for e in b["edges"] if e.get("party", 0) < 0.5]
            if not frees:
                continue
            e = max(frees, key=lambda e: e["len"])
            i = e["i"]
            p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            Ln = math.dist(p, q)
            if Ln < 2.0:
                continue
            ux, uy = (q[0] - p[0]) / Ln, (q[1] - p[1]) / Ln
            nx, ny = e.get("normal", (uy, -ux))
            a = (p[0] - ux * 0.8, p[1] - uy * 0.8)
            bpt = (q[0] + ux * 0.8, q[1] + uy * 0.8)
            g = LineString([a, bpt]).buffer(4.2, cap_style=1, join_style=1, resolution=res)
            g = g.intersection(clip)
            if g.is_empty or g.area < 8:
                continue
            m.drape("concrete", g, PAVE_Z, 8 if fine else 16, "#aaa69e")
            if fine:
                for _ in range(2):                          # oil stains and patched pours
                    c = g.representative_point()
                    s = rr.uniform(0.3, 0.8)
                    m.drape("concrete", shapely.box(c.x - s, c.y - s * 0.7, c.x + s, c.y + s * 0.7).intersection(g),
                            PAVE_Z + 0.02, 2, rr.choice(CONC_DARK))

    if fine:
        # a few clothes lines in the front yards, between house and fence
        n_done = 0
        for b in bs:
            if n_done >= 7:
                break
            if arch_of(b) != "house" or (b.get("parts") or []):
                continue
            f = _front(b)
            if f is None:
                continue
            (dx, dy), (nx, ny), L, du, door = f
            best = min(roads, key=lambda t: t[1].distance(Point(dx, dy)))
            if best[1].distance(Point(dx, dy)) - 2.3 < 7:
                continue
            rr = rng(b["id"], "line")
            if rr.random() > 0.35:
                continue
            off = min(FENCE_MAX, max(2.4, best[1].distance(Point(dx, dy)) - 2.3 - 1.5)) * 0.55
            cx, cy = dx + nx * off, dy + ny * off
            ux, uy = -ny, nx
            p0 = (cx - ux * 2.4, cy - uy * 2.4)
            p1 = (cx + ux * 2.4, cy + uy * 2.4)
            if not (keep.contains(Point(p0)) and keep.contains(Point(p1))):
                continue                                    # posts must stand inside the cell
            if any(math.dist(p, t) < 1.2 for p in (p0, p1) for t in trees):
                continue
            mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            if not clear_of_others(mid, b["id"], 0.6):
                continue
            if R.in_lane(*p0) or R.in_lane(*p1) or R.in_lane(mid[0], mid[1], 0.45):
                continue
            _clothesline(m, p0, p1, rr)
            n_done += 1


# ---------------------------------------------------------------- place
def place(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    bs = D.in_cell("buildings", cell)
    ok = lambda x, y: (x0 + 2 < x < x1 - 2 and y0 + 2 < y < y1 - 2
                       and not R.in_lane(x, y, 0.2)
                       and all(not Polygon(b.ring).buffer(0.3).covers(Point(x, y)) for b in bs))
    # bins and bollards by the garage clusters
    for b in bs:
        if arch_of(b) != "utility" or (b.get("cad") or {}).get("use") not in (180, 470, 480):
            continue
        frees = [e for e in b["edges"] if e.get("party", 0) < 0.5]
        if not frees:
            continue
        e = max(frees, key=lambda e: e["len"])
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        Ln = math.dist(p, q)
        if Ln < 2.5:
            continue
        nx, ny = e.get("normal", (0, 0))
        mx, my = (p[0] + q[0]) / 2 + nx * 5.0, (p[1] + q[1]) / 2 + ny * 5.0
        rr = rng(b["id"], "bin")
        if ok(mx, my):
            yield "furniture/bin_steel", mx, my, ground(mx, my), rr.uniform(0, 360), 1.0
        ux, uy = (q[0] - p[0]) / Ln, (q[1] - p[1]) / Ln    # along the wall
        bx, by = (p[0] + q[0]) / 2 + nx * 4.6 - uy * (Ln / 2 - 0.5), \
                 (p[1] + q[1]) / 2 + ny * 4.6 + ux * (Ln / 2 - 0.5)
        if ok(bx, by):
            yield "furniture/bollard", bx, by, ground(bx, by), 0, 1.0
    # benches under the street trees beside a pavement, one post box, one container
    sf = None
    try:
        from ks import surfaces
        sf = surfaces(cell)
    except Exception:
        pass
    pav = sf.get("pavement") if sf else None
    if pav is not None:
        spots = []
        for t in [p for p in D.points.get("tree", []) if p.get("cell") == cell]:
            if pav.distance(Point(t["x"], t["y"])) < 5 and all(math.dist((t["x"], t["y"]), s) > 40 for s in spots):
                spots.append((t["x"], t["y"]))
            if len(spots) >= 2:
                break
        for (tx, ty) in spots:
            bx, by = tx + 2.0, ty - 1.2
            if ok(bx, by):
                yield "furniture/bench_iron", bx, by, ground(bx, by), 250, 1.0
    main = next((rd for rd in D.roads if rd["id"] == "w23976305"), None)   # Справедливост
    svc = next((rd for rd in D.roads if rd["id"] == "w531554415"), None)   # service lane

    def beside(rd, fracs, gap):
        """First spot next to a road line that is inside the cell, clear of lanes and of
        buildings: the road records span whole regions, so a fixed fraction can fall
        far outside this cell."""
        if rd is None:
            return None
        l = LineString(rd["pts"])
        for t in fracs:
            s = t * l.length
            p = l.interpolate(s)
            a, b = l.interpolate(max(0.0, s - 1)), l.interpolate(min(l.length, s + 1))
            dx, dy = b.x - a.x, b.y - a.y
            n = math.hypot(dx, dy) or 1.0
            for sg in (1, -1):
                x, y = p.x - dy / n * gap * sg, p.y + dx / n * gap * sg
                if ok(x, y):
                    return x, y
        return None

    if main:
        p = beside(main, (0.45, 0.3, 0.6, 0.2, 0.8), 4.2)
        if p:
            yield "furniture/postbox", p[0], p[1], ground(*p), 90, 1.0
    if svc:
        p = beside(svc, (0.8, 0.6, 0.4, 0.2), 4.5)
        if p:
            yield "furniture/container_green", p[0], p[1], ground(*p), 20, 1.0
            for k, (ox, oy) in enumerate(((1.4, 0.6), (1.7, -0.4))):
                if ok(p[0] + ox, p[1] + oy):
                    yield "furniture/trashbag", p[0] + ox, p[1] + oy, ground(p[0] + ox, p[1] + oy), 40 * k, 1.0