"""Cell c-8_-8 (Boyana West, streets Беловодски път / Стамен Панчев / Планинарска песен):
the villa-district ground the map data leaves empty - front garden fences along the
plot line (low plaster/brick wall, clipped hedge or metal rails), gate openings with
posts, worn slab paths and drives from the gate to the front door, clothes lines in
the side yards, shrubs at the gates, and hoardings around the building sites.
Everything stands on ground(x, y); nothing in a traffic lane or in a building.
Self-contained on purpose (gen/cells files are never imported from each other)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c-8_-8"

PLASTER = ["#ddd3c0", "#cfc4ae", "#e3dcc9", "#c9c0af", "#d6cbb6", "#e0d6c2"]
BRICKW = ["#a87e64", "#9e755c", "#96705a", "#ab8268"]
COPING = ["#b3aea5", "#a8a49a", "#bcb7aa"]
METAL = "#6d7073"
POSTC = "#a8a49a"
CLOTH = ["#b5b0a4", "#8f9aa2", "#a46f5c", "#7c8471", "#c9c2b2"]
SHEET = ["#7c6a54", "#6f7a70", "#84705a", "#5e6a6e", "#7d8288", "#68787c"]
WALLH = (.55, .9)                       # plot wall height range
HEDGEH = (1.1, 1.5)                     # clipped hedge height
RAILH = (1.1, 1.4)                      # metal fence height
PATHW, DRIVEW = 1.2, 2.8                # strip widths of path and drive
GATE_W = 1.5                            # gate opening for a path
DZ_PATH, DZ_PAVE = .09, .15             # slabs above terrain: grass / pavement
FRONT_REACH = 18.0                      # metres of plot line either side of the house

_C = {}


def _cache():
    """Roads of the region, pavement union over neighbouring cells, cell box."""
    if not _C:
        from ks.data import cell_xy
        surfaces(CELL)                                       # makes sure D._sf is loaded
        c, r = cell_xy(CELL)
        parts = []
        for dc in (-1, 0, 1):
            for dr in (-1, 0, 1):
                s = D._sf.get(f"c{c + dc}_{r + dr}") or {}
                for k in ("pavement", "path_paved", "steps"):
                    g = s.get(k)
                    if g is not None and not g.is_empty:
                        parts.append(g)
        roads = [(LineString([p[:2] for p in rd["pts"]]), float(rd["width"])) for rd in R.drivable()]
        x0, y0, x1, y1 = D.cells[CELL]["bounds"]
        _C["pave"] = shapely.union_all(parts) if parts else shapely.GeometryCollection()
        shapely.prepare(_C["pave"])
        _C["roads"] = roads
        _C["box"] = shapely.box(x0, y0, x1, y1)
    return _C


def _front(b, roads):
    """(road line, width, tangent, normal towards the house, u of the house centre,
    signed side) of the street this house faces."""
    poly = Polygon(b.ring)
    c = np.array(poly.centroid.coords[0])
    best = None
    for ln, w in roads:
        d = ln.distance(Point(c))
        if d < 70 and (best is None or d < best[0]):
            best = (d, ln, w)
    if best is None:
        return None
    _, ln, w = best
    u = float(ln.project(Point(c)))
    rp = np.array(ln.interpolate(u).coords[0])
    p1 = np.array(ln.interpolate(max(0.0, u - .6)).coords[0])
    p2 = np.array(ln.interpolate(min(ln.length, u + .6)).coords[0])
    t = p2 - p1
    t = t / (np.hypot(*t) or 1)
    n = np.array([-t[1], t[0]])
    sside = float(np.dot(c - rp, n))
    if sside < 0:
        n = -n
    return ln, w, t, n, u, np.sign(sside)


def _door(b):
    """(point xy, outward normal xy) of the front door of a house."""
    ed = b.get("entrances") or []
    ring = [np.array(p[:2]) for p in b.ring]
    i = ed[0].get("edge") if ed else (b.main_edge() or {}).get("i")
    if i is None or i >= len(b.edges):
        e = max(b.edges, key=lambda e: e["len"])
    else:
        e = b.edges[i]
    i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = float(np.hypot(*(q - p)))
    at = float(ed[0].get("at") or 0) if ed else L / 2
    at = min(max(at, .6), L - .6)
    p_d = p + (q - p) * (at / L)
    nrm = np.array(e["normal"], dtype=float)
    nrm = nrm / (np.hypot(*nrm) or 1)
    return p_d, nrm


def _offset_line(ln, n, d, u0, u1, step=2.4):
    """Polyline parallel to a road at distance d, from u0..u1 along it, following curves."""
    pts = []
    u = u0
    while u <= u1 + 1e-6:
        uu = min(max(u, 0.0), ln.length)
        p = np.array(ln.interpolate(uu).coords[0])
        q = np.array(ln.interpolate(min(ln.length, uu + .6)).coords[0])
        tg = q - p
        tg = tg / (np.hypot(*tg) or 1)
        nn = np.array([-tg[1], tg[0]])
        if float(np.dot(n, nn)) < 0:
            nn = -nn
        pts.append(tuple(p + nn * d))
        u += step
    return LineString(pts) if len(pts) > 1 else None


def _fence_segments(line, gw, gate):
    """[(p, q)] of the fence run with a gate gap of width gw centred at the gate point."""
    L = line.length
    a0 = float(line.project(Point(gate)))
    lo, hi = max(a0 - gw / 2, .04), min(a0 + gw / 2, L - .04)
    has_gate = hi - lo > .5
    pts = list(np.arange(0, L - .05, 2.6)) + [L]
    keep = [p for p in pts if not (lo < p < hi)]
    if has_gate:
        keep += [lo, hi]
    keep.sort()
    out = []
    for a, b in zip(keep[:-1], keep[1:]):
        if b - a < .12 or (lo < a < hi) or (lo < b < hi):
            continue
        out.append((line.interpolate(a).coords[0], line.interpolate(b).coords[0]))
    posts = (line.interpolate(lo).coords[0], line.interpolate(hi).coords[0]) if has_gate else None
    return out, posts


def _box_on(m, mat, p, q, w, zlo, zhi, color):
    """A wall/box segment from p to q, w thick, from zlo to zhi (absolute z)."""
    p, q = np.array(p[:2]), np.array(q[:2])
    mid = (p + q) / 2
    L = float(np.hypot(*(q - p)))
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    m.box(mat, (float(mid[0]), float(mid[1]), (zlo + zhi) / 2), (L, w, zhi - zlo), ang, color)


def build(cell, m, lod):
    if cell != CELL or lod > 0:
        return
    C = _cache()
    box, pave = C["box"], C["pave"]
    houses, sites = [], []
    for b in D.in_cell("buildings", CELL):
        (sites if b.get("kind") == "construction" else houses).append(b)
    fronts = {b["id"]: _front(b, C["roads"]) for b in houses}
    # every building near this cell (neighbours too): fences and paths must not cross one
    from ks.data import cell_xy
    c0, r0 = cell_xy(CELL)
    near = [y for dc in (-1, 0, 1) for dr in (-1, 0, 1) for y in D.in_cell("buildings", f"c{c0 + dc}_{r0 + dr}")]
    clip = shapely.union_all([Polygon(y.ring).buffer(.15) for y in near])
    shapely.prepare(clip)
    # ---- front garden fences + gates + paths, per house
    for b in houses:
        r = rng(b["id"], "garden")
        f = fronts.get(b["id"])
        if f is None:
            continue
        ln, w, t, n, uc, sside = f
        rp = np.array(ln.interpolate(uc).coords[0])
        d_wall = min(float(np.dot(np.array(q) - rp, n)) for q in b.ring)
        d_fence = min(w / 2 + 1.5 + r.uniform(0, 1.3), d_wall - 1.6)
        if d_fence < w / 2 + .7:
            continue
        for _ in range(5):                       # keep the fence line off the pavement
            probe = _offset_line(ln, n, d_fence, uc - 2, uc + 2)
            if probe is None or not pave.intersects(probe):
                break
            d_fence += .6
        else:
            continue
        if d_fence > d_wall - 1.0:
            continue
        left = right = None
        for b2 in houses:
            if b2 is b:
                continue
            f2 = fronts.get(b2["id"])
            if f2 is None or f2[0] is not ln or f2[5] != sside:
                continue
            if abs(f2[4] - uc) > 45:
                continue
            if f2[4] < uc:
                left = f2[4] if left is None else max(left, f2[4])
            else:
                right = f2[4] if right is None else min(right, f2[4])
        u0 = max(uc - FRONT_REACH, uc - 26 if left is None else (uc + left) / 2)
        u1 = min(uc + FRONT_REACH, uc + 26 if right is None else (uc + right) / 2)
        line = _offset_line(ln, n, d_fence, u0, u1)
        if line is None:
            continue
        line = line.intersection(box).difference(clip)
        if line.is_empty:
            continue
        p_d, n_w = _door(b)
        ug = float(ln.project(Point(p_d)))
        gate = np.array(ln.interpolate(ug).coords[0]) + n * d_fence
        # the fence run that survives in front of this house: the part nearest the gate
        parts = shapely.get_parts(line) if line.geom_type.startswith("Multi") else [line]
        line = min(parts, key=lambda g: g.distance(Point(gate)))
        if line.length < 3:
            continue
        drive = r.random() < .42
        gw = DRIVEW + .2 if drive else GATE_W
        segs, posts = _fence_segments(line, gw, gate)
        kind = r.choices(["wall", "hedge", "metal"], [.45, .3, .25])[0]
        brick = r.random() < .3
        wc = r.choice(BRICKW if brick else PLASTER)
        cp = r.choice(COPING)
        wh = r.uniform(*WALLH)
        hh = r.uniform(*HEDGEH)
        rh = r.uniform(*RAILH)
        for p, q in segs:
            p, q = np.array(p), np.array(q)
            zg = min(ground(*p), ground(*q))
            if kind == "wall":
                _box_on(m, "brick" if brick else "plaster", p, q, .24, zg - .1, zg + wh, wc)
                _box_on(m, "concrete", p, q, .32, zg + wh - .02, zg + wh + .05, cp)
            elif kind == "hedge":
                kit.hedge(m, [p, q], [ground(*p), ground(*q)], hh, 0, rng(b["id"], "hg", round(p[0], 1), round(p[1], 1)))
            else:
                _box_on(m, "metal", p, q, .06, zg + rh - .05, zg + rh, METAL)
                _box_on(m, "metal", p, q, .06, zg + .55, zg + .58, METAL)
                a = 0.0
                while a < float(np.hypot(*(q - p))) - .05:
                    pp = p + (q - p) * (a / max(.01, float(np.hypot(*(q - p)))))
                    m.box("metal", (float(pp[0]), float(pp[1]), float(ground(*pp) + rh / 2 - .1)), (.07, .07, rh + .2), 0, METAL)
                    a += 2.4
        if posts:
            for gp in posts:
                zg = ground(*gp)
                m.box("concrete", (float(gp[0]), float(gp[1]), zg + .45), (.26, .26, 1.3), 0, POSTC)
        # ---- gate path / drive from the gate to the front door
        dirv = gate - np.array(p_d)
        if 2.0 < float(np.hypot(*dirv)) < 34 and float(np.dot(n_w, n)) > .15:
            dirv = dirv / np.hypot(*dirv)
            perp = np.array([-dirv[1], dirv[0]])
            wst = (DRIVEW + .2) if drive else (PATHW + .2)
            strip = Polygon([tuple(np.array(p_d) - perp * wst / 2), tuple(np.array(p_d) + perp * wst / 2),
                             tuple(gate + perp * wst / 2), tuple(gate - perp * wst / 2)]).intersection(box).difference(clip)
            if not strip.is_empty:
                for part, dz in ((strip.intersection(pave), DZ_PAVE), (strip.difference(pave), DZ_PATH)):
                    if not part.is_empty and part.area > .3:
                        m.drape("paving", part, dz, 2.0, color="#b9b4a9")
        # ---- clothes line in the side yard
        if r.random() < .45:
            cand = [e for e in b.edges if e["len"] > 5 and e["party"] < .5 and float(np.dot(e["normal"], n)) < .3]
            if cand:
                e = r.choice(cand)
                i = e["i"]
                p, q = np.array(b.ring[i][:2]), np.array(b.ring[(i + 1) % len(b.ring)][:2])
                nn = np.array(e["normal"], dtype=float)
                nn = nn / (np.hypot(*nn) or 1)
                mid = (p + q) / 2 + nn * r.uniform(2.2, 3.4)
                along = (q - p) / (np.hypot(*(q - p)) or 1)
                cl = Polygon([tuple(mid - along * 1.7 - nn * .9), tuple(mid + along * 1.7 - nn * .9),
                              tuple(mid + along * 1.7 + nn * .9), tuple(mid - along * 1.7 + nn * .9)])
                if box.contains(cl) and not cl.intersects(clip):
                    zb = min(ground(*pt) for pt in cl.exterior.coords)
                    for pt in cl.exterior.coords[:-1]:
                        m.box("wood", (float(pt[0]), float(pt[1]), float(ground(*pt) + .95)), (.07, .07, 2.0), 0,
                              r.choice(["#8a7a68", "#a8a49a"]))
                    for off in (-.45, .45):
                        a = mid - along * 1.6 + nn * off
                        bq = mid + along * 1.6 + nn * off
                        m.tube("metal", [[a[0], a[1], zb + 1.86], [bq[0], bq[1], zb + 1.86]], .012, 4)
                    for k in range(r.choice([0, 1, 2])):
                        cc = mid + along * r.uniform(-1.2, 1.2) - nn * .45
                        m.quad("fabric", [cc[0], cc[1], zb + 1.8], [cc[0], cc[1], zb + .95],
                               [cc[0] + along[0] * .75, cc[1] + along[1] * .75, zb + .95],
                               [cc[0] + along[0] * .75, cc[1] + along[1] * .75, zb + 1.8], r.choice(CLOTH))
        # ---- shrubs at the gate
        if r.random() < .55 and posts:
            for gp in posts:
                off = np.array(gp) - gate
                off = off / (np.hypot(*off) or 1)
                sp = np.array(gp) + off * r.uniform(1.0, 1.6)
                if box.contains(Point(sp)):
                    kit.hedge(m, [sp - n * .35, sp + n * .35], [ground(*sp), ground(*sp)],
                              r.uniform(.5, .95), 0, rng(b["id"], "sh", round(sp[0], 1)))
    # ---- hoardings around the building sites
    for b in sites:
        ring = Polygon(b.ring).buffer(1.2, join_style=1).simplify(.4)
        ring = ring.exterior if ring.geom_type == "Polygon" else shapely.union_all(
            [g.exterior for g in shapely.get_parts(ring)]).exterior
        ring = LineString(ring.coords).intersection(box)
        if ring.is_empty:
            continue
        r = rng(b["id"], "hoard")
        hh = r.uniform(1.95, 2.15)                      # one panel height for the whole site
        parts = shapely.get_parts(ring) if ring.geom_type.startswith("Multi") else [ring]
        for ln in parts:
            L = ln.length
            a = 0.0
            while a < L - .05:
                p = np.array(ln.interpolate(a).coords[0])
                q = np.array(ln.interpolate(min(a + 2.4, L)).coords[0])
                mid = (p + q) / 2
                zg = max(ground(*p), ground(*q), ground(*mid))
                zb = min(ground(*p), ground(*q), ground(*mid)) - .35   # never float on a slope
                _box_on(m, "metal", p, q, .06, zb, zg + hh, r.choice(SHEET))
                m.box("metal", (float(p[0]), float(p[1]), float((zb + zg + hh + .12) / 2)),
                      (.09, .09, zg + hh + .12 - zb), 0, "#6e7377")
                a += 2.4


def place(cell):
    """Benches where people wait: a little off the bus stops of Беловодски път.
    The two stops are 11 m apart and share one tree, so one bench per cluster."""
    if cell != CELL:
        return
    used = []
    for p in D.points.get("bus_stop", ()):
        if p.get("cell") != CELL:
            continue
        x, y = p["x"], p["y"]
        if any(math.hypot(x - ux, y - uy) < 20 for ux, uy in used):
            continue
        trees = [q for q in D.points.get("tree", ()) if q.get("cell") == CELL and math.hypot(q["x"] - x, q["y"] - y) < 16]
        if not trees:
            continue
        used.append((x, y))
        q = trees[0]
        bx, by = q["x"] + (x - q["x"]) * .22, q["y"] + (y - q["y"]) * .22
        if R.in_lane(bx, by, .4):
            continue
        rot = math.degrees(math.atan2(y - by, x - bx))
        yield "furniture/bench_iron", bx, by, float(ground(bx, by)) + .02, rot, 1.0