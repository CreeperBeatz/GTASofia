"""c-3_17 (Факултета югозапад / "Fakulteta South-west"): the village edge of Sofia —
one-storey self-built houses on dirt and gravel lanes, a couple of two-floor ones,
garage blocks, a workshop hall and two warehouses on the east service road, and the
only shop (w423235946) on Полска калина.

The map data leaves the plots empty, and a self-built quarter is not empty: worn
gravel paths from every gate to the lane, concrete aprons in front of the garage
and warehouse doors, low front-yard fences (posts + wire, corrugated sheet, low
brick) with a gate gap where the path comes out, clothes lines and vegetable
patches in the side yards, and a bench / bin / postbox by the shop.
Nothing stands in a traffic lane, inside a building, or floating: every height
comes from ground(x, y).  All randomness is rng()-keyed, identical every run.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10          # worn dirt / gravel: over the 0.06 grass, under the 0.13 pavement
APRON_Z = 0.13          # concrete apron, same level as a pavement
PAVE_EDGE = 2.0         # assumed pavement width outside the carriageway edge

PATH_TINT = ("#c9bea6", "#c3b89f", "#cfc4ac")
PATH_DARK = ("#b0a48e", "#a89c86", "#b8ac94")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
SHEET = ("#8a5f43", "#7c6a54", "#6f7a70", "#94897b", "#8d8578", "#6e7d84")
POST = "#b5b1a6"
BRICKW = ("#a87e64", "#9e755c", "#ab8268")


# ---------------------------------------------------------------- helpers
def _roads(cell):
    out = []
    for r in D.in_cell("roads", cell):
        line = LineString([p[:2] for p in r["pts"]])
        out.append((line, r["width"] / 2.0))
    return out


def _road_half(name):
    """Half the carriageway width of a road the edges reference (it may be in a
    neighbouring cell); road_dist is measured to the CENTRE line."""
    for r in D.roads:
        if (r.get("tags") or {}).get("name") == name:
            return r["width"] / 2.0
    return 3.0


def _surface_z(x, y, roads):
    """0.13 on a pavement / apron zone, 0.06 on grass."""
    for line, half in roads:
        if line.distance(Point(x, y)) <= half + PAVE_EDGE:
            return 0.13
    return 0.06


def _door_edge(b):
    """The edge a door and a gate would be on: free, longest, facing a road."""
    best = None
    for e in b["edges"]:
        if e.get("party", 0) > 0.5 or not e.get("road"):
            continue
        rd = e.get("road_dist", 99)
        if rd > 14:
            continue
        key = (rd, -e["len"])
        if best is None or key < best[0]:
            best = (key, e)
    if best is None:
        return None
    e = best[1]
    ring = b["ring"]
    i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    nx, ny = e["normal"]
    return (p, q, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, nx, ny, e["road_dist"], e["len"],
            e["road_dist"] - _road_half(e.get("road")))   # last: gap to the carriageway edge


def _ribbon(m, pts, w, tint, dz, r, patches, patch_cols):
    """A worn path: the ribbon, then a few darker / lighter pours on top."""
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + dz, color=tint)
    if not patches:
        return
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape("gravel", poly, dz + 0.02, 2, r.choice(patch_cols))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.06, 6, "#a89478")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.014, 4, "#7a7266")
    for t in sorted(r.uniform(0.18, 0.78) for _ in range(3)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.72 for k in range(3))
        drop = r.uniform(0.85, 1.1)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- fences
def _fence(m, a, bgt, style, r, gate):
    """Low front-yard fence from a to bgt (2-D points), gate = (s, halfw) along it."""
    L = math.dist(a, bgt)
    if L < 2.0:
        return
    tx, ty = (bgt[0] - a[0]) / L, (bgt[1] - a[1]) / L
    nx, ny = -ty, tx
    za, zb = ground(*a), ground(*bgt)

    def at(s):
        t = s / L
        return (a[0] + (bgt[0] - a[0]) * t, a[1] + (bgt[1] - a[1]) * t, za + (zb - za) * t)

    g0, g1 = gate[0] - gate[1], gate[0] + gate[1]
    spans = [(0.0, min(g0, L)), (max(g1, 0.0), L)] if g1 > 0 and g0 < L else [(0.0, L)]
    if style == 0:                      # concrete posts + three wires
        for s0, s1 in spans:
            if s1 - s0 < 0.6:
                continue
            n = max(1, int(round((s1 - s0) / 2.3)))
            posts = [s0 + (s1 - s0) * i / n for i in range(n + 1)]
            for s in posts:
                x, y, z = at(s)
                m.box("concrete", (x, y, z + 0.5), (0.1, 0.1, 1.0), math.degrees(math.atan2(ty, tx)), POST)
            for h in (0.42, 0.72, 1.0):
                for s in posts[:-1]:
                    p0, p1 = at(s), at(s + (posts[1] - posts[0] if len(posts) > 1 else s1 - s0))
                    for off in (0.012, -0.012):
                        m.quad("metal_dark",
                               (p0[0] + nx * off, p0[1] + ny * off, p0[2] + h),
                               (p1[0] + nx * off, p1[1] + ny * off, p1[2] + h),
                               (p1[0] + nx * off, p1[1] + ny * off, p1[2] + h - 0.02),
                               (p0[0] + nx * off, p0[1] + ny * off, p0[2] + h - 0.02), "#71695f")
        for s in (g0, g1):               # gate posts
            if 0.0 <= s <= L:
                x, y, z = at(s)
                m.box("concrete", (x, y, z + 0.55), (0.13, 0.13, 1.1), math.degrees(math.atan2(ty, tx)), POST)
    elif style == 1:                     # corrugated sheet
        col = r.choice(SHEET)
        for s0, s1 in spans:
            s = s0
            while s < s1 - 0.4:
                e = min(s + 2.3, s1)
                p0, p1 = at(s), at(e)
                for off in (0.02, -0.02):
                    m.quad("metal",
                           (p0[0] + nx * off, p0[1] + ny * off, p0[2] + 0.05),
                           (p1[0] + nx * off, p1[1] + ny * off, p1[2] + 0.05),
                           (p1[0] + nx * off, p1[1] + ny * off, p1[2] + 1.55),
                           (p0[0] + nx * off, p0[1] + ny * off, p0[2] + 1.55), col)
                s = e
    else:                                # low brick wall with a plaster cap
        col = r.choice(BRICKW)
        for s0, s1 in spans:
            s = s0
            while s < s1 - 0.4:
                e = min(s + 2.4, s1)
                p0, p1 = at(s), at(e)
                cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                cz = (p0[2] + p1[2]) / 2
                rot = math.degrees(math.atan2(ty, tx))
                m.box("brick", (cx, cy, cz + 0.28), (e - s, 0.25, 0.56), rot, col)
                m.box("plaster", (cx, cy, cz + 0.6), (e - s, 0.32, 0.08), rot, "#cfc8b8")
                s = e


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    box = cell_box(cell)
    inside = box.buffer(-0.25)          # buildings straddle the border; keep our work inside
    roads = _roads(cell)
    bs = D.in_cell("buildings", cell)
    blocked = unary_union([b.poly() for b in bs])
    shapely.prepare(blocked)
    fine = lod == 0
    r = rng(cell, "paths")
    rf = rng(cell, "fence")
    for k, b in enumerate(bs):
        ed = _door_edge(b)
        if ed is None:
            continue
        p, q, mx, my, nx, ny, gap, elen, ge = ed
        kind = b["kind"]
        util = kind in ("garages", "garage", "warehouse") or (b["id"] == "w423235868")
        if not util:
            # worn path from the gate to the lane
            if ge < 1.2 or ge > 12:
                continue
            tx, ty = (q[0] - p[0]) / elen, (q[1] - p[1]) / elen
            bend = r.uniform(-0.7, 0.7)
            pts = [(mx + nx * 0.4, my + ny * 0.4),
                   (mx + nx * ge * 0.5 + tx * bend, my + ny * ge * 0.5 + ty * bend),
                   (mx + nx * (ge - 0.3), my + ny * (ge - 0.3))]
            ok = True
            for (x, y) in pts:
                if blocked.contains(Point(x, y)) or R.in_lane(x, y, 0.2) or not inside.contains(Point(x, y)):
                    ok = False
            line = LineString(pts).intersection(inside)
            if ok and not line.is_empty:
                pts = list(line.coords) if line.geom_type == "LineString" else []
            if ok and len(pts) >= 2:
                _ribbon(m, pts, r.uniform(1.1, 1.6), r.choice(PATH_TINT), PATH_DZ, r, fine, PATH_DARK)
            continue
        # garage / warehouse: concrete apron in front of the door
        if ge < 1.6 or ge > 14:
            continue
        tx, ty = (q[0] - p[0]) / elen, (q[1] - p[1]) / elen
        d = min(3.4, ge - 0.4)
        poly = Polygon([p, q, (q[0] + nx * d, q[1] + ny * d), (p[0] + nx * d, p[1] + ny * d)])
        poly = poly.intersection(inside)
        if poly.is_empty or poly.area < 1.0 or blocked.intersects(poly):
            continue
        m.drape("concrete", poly, APRON_Z, 6, "#a9a59d")
        if fine:
            for _ in range(2):
                t = r.uniform(0.2, 0.8)
                cx = p[0] + (q[0] - p[0]) * t + nx * r.uniform(0.4, d - 0.4)
                cy = p[1] + (q[1] - p[1]) * t + ny * r.uniform(0.4, d - 0.4)
                s = r.uniform(0.35, 0.9)
                sq = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(inside)
                if sq.is_empty:
                    continue
                m.drape("concrete", sq, APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
    if not fine:
        return
    # front-yard fences with a gate gap on the path
    for k, b in enumerate(bs):
        if b["kind"] in ("garages", "garage", "warehouse") or b["id"] == "w423235868":
            continue
        ed = _door_edge(b)
        if ed is None:
            continue
        p, q, mx, my, nx, ny, gap, elen, ge = ed
        if ge < 3.2 or ge > 12:
            continue
        fd = ge - 2.0                        # fence stands behind the ~2 m pavement
        tx, ty = (q[0] - p[0]) / elen, (q[1] - p[1]) / elen
        half = (elen - 0.6) / 2
        a = (mx + nx * fd - tx * half, my + ny * fd - ty * half)
        bgt = (mx + nx * fd + tx * half, my + ny * fd + ty * half)
        if blocked.contains(Point(*a)) or blocked.contains(Point(*bgt)):
            continue
        for (x, y) in (a, bgt):
            if not box.buffer(-0.5).contains(Point(x, y)) or R.in_lane(x, y, 0.4):
                break
        else:
            gs = half + 0.0                  # gate centre along the fence
            _fence(m, a, bgt, rf.choice((0, 0, 1, 1, 2)), rf, (gs, 0.85))
    # clothes lines and vegetable patches in the side yards
    rc = rng(cell, "yards")
    n_line = n_patch = 0
    for b in bs:
        if n_line >= 5 and n_patch >= 10:
            break
        ed = _door_edge(b)
        if ed is None or b["kind"] in ("garages", "garage", "warehouse") or b["id"] == "w423235868":
            continue
        p, q, mx, my, nx, ny, gap, elen, ge = ed
        if ge < 1.5:
            continue
        tx, ty = (q[0] - p[0]) / elen, (q[1] - p[1]) / elen
        side = 1 if rc.random() < 0.5 else -1
        if rc.random() < 0.6 and n_line < 5:
            s0 = side * (elen / 2 + 1.2)
            p0 = (mx + tx * s0 - nx * 0.6, my + ty * s0 - ny * 0.6)
            p1 = (mx + tx * (s0 + side * 5.0) - nx * 0.6, my + ty * (s0 + side * 5.0) - ny * 0.6)
            ok = True
            for (x, y) in (p0, p1):
                if blocked.contains(Point(x, y)) or R.in_lane(x, y, 0.5) or not box.buffer(-1).contains(Point(x, y)):
                    ok = False
            if ok:
                _clothesline(m, p0, p1, rc)
                n_line += 1
                side = -side               # patch goes on the other side of the house
        if n_patch < 10:
            s0 = side * (elen / 2 + 1.0)
            c = (mx + tx * (s0 + side * 2.6) - nx * 1.2, my + ty * (s0 + side * 2.6) - ny * 1.2)
            hw, hh = 2.0, 2.6
            ring = [(c[0] + tx * sx * hw + nx * sy * hh, c[1] + ty * sx * hw + ny * sy * hh)
                    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            poly = Polygon(ring)
            if any(blocked.contains(Point(x, y)) or not box.buffer(-1).contains(Point(x, y))
                   or R.in_lane(x, y, 1.2) for x, y in ring):
                continue
            m.drape("soil", poly, 0.08, 2, "#8a7660")
            for t in (0.3, 0.5, 0.7):       # three ridges of vegetables
                ring2 = [(c[0] + tx * sx * hw * 0.8 + nx * (sy * 0.35 + (t - 0.5) * 1.6 * side),
                          c[1] + ty * sx * hw * 0.8 + ny * (sy * 0.35 + (t - 0.5) * 1.6 * side))
                         for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                m.drape("soil", Polygon(ring2), 0.16, 2, "#6f5c48")
            n_patch += 1


# ---------------------------------------------------------------- place
def place(cell):
    roads = _roads(cell)
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}
    r = rng(cell, "place")

    def put(name, x, y, rot, dz=None):
        z = ground(x, y) + (dz if dz is not None else _surface_z(x, y, roads))
        yield name, x, y, z, rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()

    def edge_point(bid, t, off):
        b = bs.get(bid)
        if not b:
            return None
        ed = _door_edge(b)
        if ed is None:
            return None
        p, q, mx, my, nx, ny, gap, elen, ge = ed
        tx, ty = (q[0] - p[0]) / elen, (q[1] - p[1]) / elen
        off = min(off, max(0.8, ge - 0.5))   # never into the carriageway
        x = mx + tx * (t - 0.5) * elen + nx * off
        y = my + ty * (t - 0.5) * elen + ny * off
        if R.in_lane(x, y, 0.4):
            return None
        return x, y, nx, ny

    # the shop on Полска калина: bench, bins, postbox on the pavement in front
    for name, t, off in (("furniture/bench_iron", 0.30, 1.5),
                         ("furniture/bin_steel", 0.52, 1.3),
                         ("furniture/bin_steel", 0.56, 1.3),
                         ("furniture/postbox", 0.63, 1.4)):
        got = edge_point("w423235946", t, off)
        if got:
            x, y, nx, ny = got
            yield from put(name, x, y, math.degrees(math.atan2(ny, nx)) + 90, 0.13)
    # bench under the two trees by the workshop hall (-2317.6,1949.6 / -2314.3,1945.5)
    for (x, y) in ((-2316.4, 1950.4), (-2313.2, 1946.2)):
        yield from put("furniture/bench_iron", x, y, 115)
    # garage block w423235844: bin at the door, skip behind the block
    got = edge_point("w423235844", 0.5, 1.6)
    if got:
        x, y, nx, ny = got
        yield from put("furniture/bin_steel", x, y, math.degrees(math.atan2(ny, nx)) + 90)
    b = bs.get("w423235844")
    if b:
        ed = _door_edge(b)
        p, q, mx, my, nx, ny, gap, elen, ge = ed
        # behind the block: opposite the door normal, clear of the footprint
        bb = b.poly().bounds
        x = (bb[0] + bb[2]) / 2 - nx * ((bb[2] - bb[0]) / 2 + 2.5)
        y = (bb[1] + bb[3]) / 2 - ny * ((bb[3] - bb[1]) / 2 + 2.5)
        if not R.in_lane(x, y, 0.8):
            yield from put("furniture/container_green", x, y, math.degrees(math.atan2(ny, nx)) + 90, 0.06)
    # bins by the two garages on 765-та
    for bid in ("w423235835", "w423235886"):
        got = edge_point(bid, 0.5, 1.5)
        if got:
            x, y, nx, ny = got
            yield from put("furniture/bin_steel", x, y, math.degrees(math.atan2(ny, nx)) + 90)
