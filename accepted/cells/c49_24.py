"""Courtyards, gardens and yard life of c49_24 - the old village quarter east of
Vasil Levski (streets 560-570, Ген. Инзов, Вера Петрунова ...): small 1-2 floor
houses with fenced gardens and dirt lanes, and three panel blocks of the mid
1990s (бл. 23, 25, 26) with their service roads, walks, bins and ТП huts.

lod 0 only: worn drives to the road, front hedges and wire fences with a gate
where the drive crosses, clothes lines, paved walks from the stairwell doors,
garage and hangar aprons, two ТП huts and a few street-corner flower beds.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, surfaces, kit
from ks import roads as R
from ks.mesh import Wall

HOUSE_KINDS = ("house", "detached", "semidetached_house", "bungalow", "apartments", "yes")
OUT_KINDS = ("garage", "garages", "hangar", "warehouse")

HEDGE_H = 1.1
WIRE_H = 1.0
GATE_W = 3.2
FLOWERS = ["#a84a3a", "#c9a23a", "#a8567a", "#d8d4c6", "#7a4a6a", "#c07040"]
CLOTH = ["#d8d4c6", "#7a8894", "#a3564a", "#8a9a7b", "#c9c2b2"]


def _lines_near(bx, pad=45.0):
    """Road centre lines around the cell (whole roads, they may start outside)."""
    out = []
    for r in D.roads:
        pts = r.get("pts") or []
        if len(pts) < 2 or r["kind"] in ("footway", "steps", "rail_tram", "rail_subway"):
            continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if min(xs) > bx[2] + pad or max(xs) < bx[0] - pad or min(ys) > bx[3] + pad or max(ys) < bx[1] - pad:
            continue
        out.append((r, LineString([(p[0], p[1]) for p in pts])))
    return out


def _nearest(p, roads):
    """(distance, point on the centre line, road) of the nearest drivable line."""
    q = Point(p[0], p[1]); best = None
    for r, ln in roads:
        d = ln.distance(q)
        if best is None or d < best[0]:
            best = (d, ln.interpolate(ln.project(q)), r)
    return best


def _clip_box(ln, bx):
    """The part of a line inside the cell box, or None."""
    q = ln.intersection(box(*bx))
    if q.is_empty or q.length < 1.5:
        return None
    if q.geom_type == "LineString":
        return [tuple(c) for c in q.coords]
    g = max(q.geoms, key=lambda g: g.length) if q.geom_type == "MultiLineString" else None
    return [tuple(c) for c in g.coords] if g is not None and g.length >= 1.5 else None


def _edge_mid(b, e):
    ring = b["ring"]; i = e["i"]
    p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    return (p + q) / 2, (q - p) / max(1e-9, math.hypot(*(q - p))), e["normal"], math.hypot(*(q - p))


def _inside_any(pt, polys, skip=None, buf=.3):
    q = Point(pt[0], pt[1])
    for k, g in polys.items():
        if k != skip and g.buffer(-buf).contains(q):
            return True
    return False


def _blocked(pt, polys, skip=None, buf=.25, lane=.35):
    """A fence post / sheet would stand in a traffic lane or inside a building."""
    if R.in_lane(pt[0], pt[1], margin=lane):
        return True
    return _inside_any(pt, polys, skip, buf)


def _clear(a, b, polys, skip=None, buf=.25, n=5):
    """Every sample along a..b free of buildings and lanes."""
    return not any(_blocked(a + (b - a) * t, polys, skip, buf) for t in np.linspace(0, 1, n))


def _surf_z(cell, x, y):
    sf = surfaces(cell)
    for cls in ("pavement", "path_paved", "cycleway", "steps", "carriageway"):
        g = sf.get(cls)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + (.13 if cls != "carriageway" else .02)
    return ground(x, y) + .06


def _dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad (visible from both sides): A, B, C, D counter-clockwise."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z),
             (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def build(cell, m, lod):
    if lod:
        return                                                            # far away: the gardens read as trees anyway
    bx = tuple(D.cells[cell]["bounds"])
    roads = _lines_near(bx)
    polys = {}
    for b in D.buildings:
        cx, cy = b["centre"]
        if abs(cx - (bx[0] + bx[2]) / 2) < 140 and abs(cy - (bx[1] + bx[3]) / 2) < 140:
            polys[b["id"]] = Polygon(b["ring"], b.get("holes") or [])
    mine = D.in_cell("buildings", cell)
    # small "apartments" (old family houses, 570 2 ...) count as houses; the big panel blocks do not
    houses = [b for b in mine if b["kind"] in HOUSE_KINDS
              and not (b["kind"] == "apartments" and (b["levels"] > 2 or b["area"] > 300))]
    r = rng(cell, "yards")

    # ---- worn drives from the house doors to the lane -----------------------
    for b in houses:
        e = b.main_edge()
        if e.get("party", 0) > .5:
            continue
        mid, u, n, L = _edge_mid(b, e)
        n = np.asarray(n, float)
        start = mid + n * 1.2
        d, c, road = _nearest(start, roads)
        if not 3.5 <= d <= 45:
            continue
        w = road.get("width") or 6.0
        dv = (np.asarray([c.x, c.y]) - start) / d
        end = start + dv * (d - w / 2 + .4)
        pts = _clip_box(LineString([tuple(start), tuple(end)]), bx)
        if pts is None:
            continue
        a = np.asarray(pts[0]); z = np.asarray(pts[-1])
        if any(_inside_any(a + (z - a) * t, polys, b["id"]) for t in (.3, .5, .7)):
            continue
        if any(R.in_lane(*(a + (z - a) * t)) for t in (.45, .7, .9)):
            continue
        paved = r.random() < .38
        dz = .11 if paved else .04
        m.ribbon("paving" if paved else "gravel", pts, 2.2, z=lambda xs, ys: ground(xs, ys) + dz)

    # ---- front garden fences: hedge or wire, gate where the drive crosses ---
    for b in houses:
        e = b.main_edge()
        if e.get("party", 0) > .5:
            continue
        mid, u, n, L = _edge_mid(b, e)
        n = np.asarray(n, float)
        d, c, road = _nearest(mid, roads)
        if d * np.dot(n, (np.asarray([c.x, c.y]) - mid) / d) <= 0:
            continue                                                    # nearest road is behind the house
        rd = e.get("road_dist")
        rd_eff = min(rd, d) if rd is not None else d
        if rd_eff > 22:
            continue
        half = (road.get("width") or 6.0) / 2 + .9
        off = min(max(rd_eff * .55, 4.5), d - half)
        if off < 4.0:
            continue
        hl = L / 2 + 2.5
        for s in (-1, 1):                                               # keep the fence inside the cell box
            q = mid + n * off + u * s * hl
            over = max(bx[0] - q[0], bx[1] - q[1], q[0] - bx[2], q[1] - bx[3], 0)
            if over:
                hl = max(2.0, hl - over - .5)
        f0 = mid + n * off
        kind = r.random()
        for a, bb in ((0.0, hl - GATE_W / 2), (hl + GATE_W / 2, 2 * hl)):
            if bb - a < .8:
                continue
            p0 = f0 + u * a; p1 = f0 + u * bb
            if not _clear(p0, p1, polys, None, n=6):
                continue
            if kind < .42:                                               # thuja hedge
                P = [tuple(p0), tuple(p1)]
                hz = [ground(*p0), ground(*p1)]
                kit.hedge(m, P, hz, HEDGE_H + (r.random() - .5) * .15, 0, r)
            elif kind < .78:                                             # wire fence: posts + three rails
                npst = max(2, int((bb - a) / 2.6) + 1)
                tops = []
                for k in range(npst):
                    q = p0 + (p1 - p0) * (k / (npst - 1))
                    g = ground(*q)
                    m.tube("metal", [(q[0], q[1], g - .05), (q[0], q[1], g + WIRE_H)], .035, 5, "#5f6663")
                    tops.append((q[0], q[1], g))
                for h in (.35, .68, .95):
                    m.tube("rail", [(q[0], q[1], q[2] + h) for q in tops], .016, 4, "#787f7a")
            else:
                continue
        # gate posts where the drive crosses
        for s in (-1, 1):
            q = f0 + u * (hl + s * GATE_W / 2)
            if _blocked(q, polys, None, buf=.25, lane=.25):
                continue
            g = ground(*q)
            m.box("concrete", (q[0], q[1], g + .62), (.15, .15, 1.44), 0, "#a09c94", bottom=False)

    # ---- clothes lines in the back gardens ----------------------------------
    for b in r.sample(houses, min(5, len(houses))):
        e = b.main_edge()
        mid, u, n, L = _edge_mid(b, e)
        n = np.asarray(n, float)
        q = mid - n * 2.6 + u * (r.random() - .5) * L * .5
        if not _clear(q - u * 2.4, q + u * 2.4, polys, None, n=7):
            continue
        g0 = ground(*q)
        for s in (-1, 1):
            p = q + u * s * 2.2
            m.tube("wood", [(p[0], p[1], ground(*p) - .05), (p[0], p[1], ground(*p) + 2.1)], .05, 5, "#8a7458")
        m.tube("rail", [(q[0] - u[0] * 2.2, q[1] - u[1] * 2.2, g0 + 2.05),
                        (q[0] + u[0] * 2.2, q[1] + u[1] * 2.2, g0 + 2.05)], .012, 4, "#848b86")
        for k in range(3):                                               # a few sheets on the line
            p = q + u * (-1.4 + k * 1.4)
            w, h = .8 + r.random() * .4, .8 + r.random() * .5
            m.quad("fabric", (p[0] - u[0] * w / 2, p[1] - u[1] * w / 2, g0 + 2.02),
                   (p[0] + u[0] * w / 2, p[1] + u[1] * w / 2, g0 + 2.02),
                   (p[0] + u[0] * w / 2, p[1] + u[1] * w / 2, g0 + 2.02 - h),
                   (p[0] - u[0] * w / 2, p[1] - u[1] * w / 2, g0 + 2.02 - h), r.choice(CLOTH))

    # ---- paved walks from the stairwell doors to the nearest road -----------
    for b in [x for x in mine if x["kind"] == "apartments"]:
        for ent in b.get("entrances") or []:
            i = ent["edge"]; ring = b["ring"]
            p0 = np.asarray(ring[i], float); p1 = np.asarray(ring[(i + 1) % len(ring)], float)
            uline = (p1 - p0) / max(1e-9, math.hypot(*(p1 - p0)))
            p = p0 + uline * ent["at"]
            e = next((e for e in b["edges"] if e["i"] == i), None)
            n = np.asarray(e["normal"], float) if e else np.asarray([-uline[1], uline[0]])
            start = p + n * .6
            d, c, road = _nearest(start, roads)
            if not 2.5 <= d <= 70:
                continue
            w = road.get("width") or 5.0
            dv = (np.asarray([c.x, c.y]) - start) / d
            end = start + dv * (d - w / 2 + .3)
            pts = _clip_box(LineString([tuple(start), tuple(end)]), bx)
            if pts is None:
                continue
            a = np.asarray(pts[0]); z = np.asarray(pts[-1])
            if any(_inside_any(a + (z - a) * t, polys, b["id"], buf=.5) for t in (.3, .6, .85)):
                continue
            m.ribbon("paving", pts, 1.7, z=lambda xs, ys: ground(xs, ys) + .13)

    # ---- aprons in front of the garages and the hangar ----------------------
    for b in [x for x in mine if x["kind"] in OUT_KINDS]:
        free = [e for e in b["edges"] if e.get("party", 0) < .5]
        if not free:
            continue
        e = min(free, key=lambda e: e.get("road_dist", 1e9)) if any("road_dist" in e for e in free) else b.main_edge()
        mid, u, n, L = _edge_mid(b, e)
        n = np.asarray(n, float)
        d, c, road = _nearest(mid, roads)
        depth = min(5.0, d - (road.get("width") or 5.0) / 2 - .6)
        if depth < 1.6:
            continue
        ctr = mid + n * (depth / 2 + .2)
        hu, hv = (L + 1.2) / 2, depth / 2
        ring = [tuple(ctr + u * su * hu + n * sv * hv) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        m.drape("concrete", Polygon(ring), .05, 2)

    # ---- two transformer huts by the yard service road ----------------------
    for hx, hy in ((8096.0, 3358.6), (8127.5, 3351.5)):
        if R.in_lane(hx, hy):
            p = R.push_out(hx, hy, gap=1.0)
            if p is None:
                continue
            hx, hy = p
        if _inside_any((hx, hy), polys):
            continue
        d, c, road = _nearest((hx, hy), roads)
        tv = np.asarray([c.x - hx, c.y - hy]); tv = tv / max(1e-9, math.hypot(*tv))
        dv = np.asarray([-tv[1], tv[0]])                                 # wall direction; Wall normal (d.y,-d.x) = tv
        g = ground(hx, hy)
        m.box("concrete", (hx, hy, g + .08), (2.6, 1.9, .16), math.degrees(math.atan2(dv[1], dv[0])), "#a5a199")
        m.box("metal", (hx, hy, g + .16 + 1.05), (2.2, 1.5, 2.1), math.degrees(math.atan2(dv[1], dv[0])), "#848b86")
        p = np.asarray([hx, hy]) + tv * .78 - dv * .9
        q = np.asarray([hx, hy]) + tv * .78 + dv * .9
        w = Wall(p, q, g + .16, g + 2.26)
        m.panel("metal_dark", w, .5, .05, .8, 1.85, .03, "#5d645f")       # door towards the road
        m.panel("metal_dark", w, .45, 1.98, .9, .12, .03, "#4a4f4b")      # louvre vent

    # ---- street-corner flower beds ------------------------------------------
    sf = surfaces(cell)
    tree = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    spots = []
    for gx in np.arange(bx[0] + 8, bx[2] - 8, 7.0):
        for gy in np.arange(bx[1] + 8, bx[3] - 8, 7.0):
            q = (gx + r.random() * 4, gy + r.random() * 4)
            if R.in_lane(*q) or any(math.hypot(q[0] - t["x"], q[1] - t["y"]) < 3.5 for t in tree):
                continue
            g = sf.get("grass")
            if g is None or not g.contains(Point(q)):
                continue
            d, c, road = _nearest(q, roads)
            if not 5.0 <= d <= 12 or _inside_any(q, polys, None, buf=.8):
                continue
            if any(math.hypot(q[0] - s[0], q[1] - s[1]) < 30 for s in spots):
                continue
            spots.append(q)
            if len(spots) >= 4:
                break
        if len(spots) >= 4:
            break
    for q in spots:
        rr = 1.1 + r.random() * .5
        ring = [(q[0] + rr * math.cos(t * math.pi / 4), q[1] + rr * math.sin(t * math.pi / 4)) for t in range(8)]
        g = ground(*q)
        m.drape("soil", Polygon(ring), .05, 2)
        m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .18), (-.06, .18)], ring, closed=True, z=g, caps=False)
        for _ in range(9):
            cx, cy = q[0] + (r.random() - .5) * rr * 1.2, q[1] + (r.random() - .5) * rr * 1.2
            _clump(m, cx, cy, g + .05, .5 + r.random() * .4, .22 + r.random() * .18, r.choice(FLOWERS))


def place(cell):
    """Benches, bins and containers by the panel doors and the yard service road."""
    roads = _lines_near(tuple(D.cells[cell]["bounds"]), pad=25.0)
    r = rng(cell, "place")
    for x, y, name in ((8042.5, 3347.5, "furniture/bench"),          # бл. 25 stairwell door
                       (8044.0, 3349.0, "furniture/bin_steel"),
                       (8077.0, 3399.5, "furniture/bench"),          # бл. 23 stairwell door
                       (8078.5, 3400.5, "furniture/bin_steel"),
                       (8101.6, 3366.8, "furniture/container_green"),   # yard service road
                       (8104.0, 3366.0, "furniture/container"),
                       (8124.0, 3359.5, "furniture/bin_steel"),
                       (8126.5, 3358.5, "furniture/bench"),
                       (8070.0, 3364.5, "furniture/bike_rack")):
        if R.in_lane(x, y):
            p = R.push_out(x, y, gap=.8)
            if p is None:
                continue
            x, y = p
        d, c, road = _nearest((x, y), roads)
        rot = math.degrees(math.atan2(c.y - y, c.x - x))
        yield name, x, y, _surf_z(cell, x, y), rot, 1.0