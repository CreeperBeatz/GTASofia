"""Courtyard life of Mladost 1a (blocks 517-535), cell c48_-7.

The map leaves the yards between the blocks empty grass. Here: worn dirt
footpaths from every entrance side of a block to the pavement and to each
other (the desire lines people really walk), slab aprons at the door zones,
benches under the trees, clothes lines, fenced kitchen gardens along the
ground floors, a sandbox with a swing and a slide in the open court, and a
transformer hut at the yard corner. Nothing in a traffic lane, nothing inside
a building, everything draped on ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes (m) -----------------------------------------------------------------
PATH_W = 1.7           # worn footpath, a couple of widths of shoes
PATH_DZ = 0.085        # 2.5 cm above the grass (0.06): no flicker, no floating
APRON_DZ = 0.105       # concrete slab at the door
APRON = (4.4, 1.8)     # slab apron along the facade
GARDEN = (5.0, 3.0)    # kitchen garden plot, along the facade
FENCE_H = 1.0          # low wire fence around a garden
LINE_H = 2.3           # clothes line between two poles
SAND = (3.6, 3.6)      # sandbox
HUT = (2.4, 1.8, 2.3)  # transformer hut
SOIL_TINT = "#a0b8cc"  # cool grey: kills the russet of the soil texture
SAND_TINT = "#c9b795"  # warm tan so the sandbox never blows out white

_CUT = ("building", "carriageway", "water")


def _sur(cell):
    c = _sur.__dict__.setdefault("c", {})
    if cell not in c:
        sf = surfaces(cell)
        for g in sf.values():
            if g is not None:
                shapely.prepare(g)
        c[cell] = sf
    return c[cell]


def _cuts(sf, bb):
    """Things a worn path must not cross (the cell box is not among them: paths are clipped to it)."""
    return unary_union([sf[k] for k in _CUT if sf.get(k) is not None])


def _drape(m, mat, g, dz, step=2.0, color=None):
    if g is None or g.is_empty:
        return
    m.drape(mat, g, dz, step=step, color=color)


def _worn(a, b, w=PATH_W, jit=0.0):
    """Polygon of a worn path: slight zigzag so it is not ruler straight."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.hypot(*d)) or 1.0
    n = np.array([-d[1], d[0]]) / L
    mid = (a + b) / 2 + n * jit
    return LineString([a, mid, b]).buffer(w / 2, cap_style=2)


def _paths(m, sf, cell, cuts):
    """Worn footpaths: from each entrance side of a block to the pavement (or 14 m out)."""
    bb = cell_box(cell)
    pave = [sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None]
    pave = unary_union(pave) if pave else None
    for b in D.in_cell("buildings", cell):
        if b.kind != "apartments":
            continue
        r = rng(b.id, "path")
        ring = b.ring
        cand = sorted([e for e in b.edges if e["len"] >= 8 and (e.get("party") or 0) <= 0.5],
                      key=lambda e: e.get("road_dist") or 99)
        for e in cand[:2]:
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            a = np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])
            n = np.array(e["normal"], float)
            n /= np.hypot(*n) or 1
            end = None
            if pave is not None:                      # walk to the mapped pavement
                for dist in (6, 10, 14, 20, 26):
                    q2 = Point(*(a + n * dist))
                    if pave.distance(q2) < 1.0 and not cuts.buffer(-0.3).contains(q2):
                        end = np.array([nearest_points(pave, q2)[0].x, nearest_points(pave, q2)[0].y])
                        break
            if end is None:
                end = a + n * r.uniform(10, 14)
            if float(np.hypot(*(end - a))) < 3:
                continue
            # cool grey tint: the soil texture is russet and a tint can only darken,
            # this pulls it to the dusty grey earth the rest of the city uses
            _drape(m, "soil", _worn(a + n * 0.3, end, jit=r.uniform(-1.2, 1.2)).difference(cuts).intersection(bb), PATH_DZ, step=1.0, color=SOIL_TINT)
            # slab apron right at the door zone
            t = np.array([n[1], -n[0]])
            c = a + n * 1.1
            ring4 = [c - n * APRON[1] / 2 - t * APRON[0] / 2, c + n * APRON[1] / 2 - t * APRON[0] / 2,
                     c + n * APRON[1] / 2 + t * APRON[0] / 2, c - n * APRON[1] / 2 + t * APRON[0] / 2]
            _drape(m, "paving_slab", Polygon(ring4).difference(cuts).intersection(bb), APRON_DZ)


def _free(sf, cell, cuts, min_b=6.0, want_b=None, step=3.0):
    """Open grass spots: at least min_b from any building and road, or (want_b) within want_b of one."""
    bb = cell_box(cell)
    g = sf.get("grass")
    if g is None:
        return []
    out = []
    for x in np.arange(bb.bounds[0] + 5, bb.bounds[2] - 5, step):
        for y in np.arange(bb.bounds[1] + 5, bb.bounds[3] - 5, step):
            pt = Point(x, y)
            if not shapely.contains(g, pt):
                continue
            d = cuts.distance(pt) if want_b is None else shapely.distance(pt, sf["building"])
            if (want_b is None and d < min_b) or (want_b is not None and not (2.5 < d < want_b)):
                continue
            if R.in_lane(x, y, 1.2):
                continue
            out.append((x, y))
    return out


def _open_gaps(cell, sf, cuts):
    """Grass in the courts: 5 m clear of buildings, out of lanes (the courts are narrow)."""
    bb = cell_box(cell)
    g = sf.get("grass")
    bld = sf.get("building")
    hard = [sf[k] for k in ("carriageway", "water", "parking") if sf.get(k) is not None]
    out = []
    for x in np.arange(bb.bounds[0] + 4, bb.bounds[2] - 4, 2.5):
        for y in np.arange(bb.bounds[1] + 4, bb.bounds[3] - 4, 2.5):
            pt = Point(x, y)
            if g is None or not shapely.contains(g, pt):
                continue
            if bld is not None and shapely.distance(pt, bld) < 5.0:
                continue
            if any(shapely.contains(h, pt) or shapely.distance(pt, h) < 0.5 for h in hard):
                continue
            if R.in_lane(x, y, 1.0):
                continue
            out.append((x, y))
    return out


def _jit(x, y, r, sf, clear=1.0):
    """Nudge a scan-grid spot off its straight line, keeping it on grass and out of lanes."""
    g = sf.get("grass")
    for _ in range(6):
        jx, jy = x + r.uniform(-4.5, 4.5), y + r.uniform(-4.5, 4.5)
        if (g is None or shapely.contains(g, Point(jx, jy))) and not R.in_lane(jx, jy, clear):
            return jx, jy
    return x, y


def _court_layout(cell, open_spots, sf):
    """Clothes-line spots (off the grid) and a sandbox spot at least 12 m clear of them.
    build() and place() must agree, so both ask here."""
    lines = []
    rl = rng(cell, "line")
    for x, y in _spread(open_spots, 4, 16.0):
        lines.append(_jit(x, y, rl, sf))
    sand = None
    for x, y in open_spots:
        if all(math.dist((x, y), l) > 12 for l in lines):
            sand = _jit(x, y, rng(cell, "sand"), sf)
            break
    return lines, sand


def _spread(spots, n, dmin=12.0):
    """n spots at least dmin apart, so the details do not cluster in one corner."""
    out = []
    for s in spots:
        if all(math.dist(s, t) >= dmin for t in out):
            out.append(s)
        if len(out) == n:
            break
    return out


def _garden(m, x, y, ang):
    """Fenced kitchen garden: wire fence on posts, soil bed, three shrub cards."""
    w, h = GARDEN
    c, s = math.cos(ang), math.sin(ang)
    u = np.array([c, s])
    v = np.array([-s, c])
    o = np.array([x, y])
    ring = [o + u * a + v * b for a, b in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    z = ground(x, y)
    posts = []
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        L = float(np.hypot(*(q - p)))
        k = max(1, int(round(L / 2.5)))
        posts += [p + (q - p) * (j / k) for j in range(k)]
    for p in posts:
        m.tube("wood", [(*p, z + 0.02), (*p, z + FENCE_H)], 0.035, 5, color="#7d6142")
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        for hv in (0.35, 0.7, FENCE_H - 0.05):
            m.tube("metal_dark", [(*p, z + hv), (*q, z + hv)], 0.008, 4, color="#565a5e")
    m.drape("soil", Polygon(ring), 0.085, step=1.5, color=SOIL_TINT)
    r = rng(x, y, "shrub")
    for k in range(3):
        sp = o + u * r.uniform(-w / 2 + .7, w / 2 - .7) + v * r.uniform(-h / 2 + .6, h / 2 - .6)
        for a2 in (0.0, math.pi / 2):
            du = np.array([math.cos(a2), math.sin(a2)]) * 0.45
            m.quad("leaf", (sp[0] - du[0], sp[1] - du[1], z + 0.05), (sp[0] + du[0], sp[1] + du[1], z + 0.05),
                   (sp[0] + du[0], sp[1] + du[1], z + 0.75), (sp[0] - du[0], sp[1] - du[1], z + 0.75),
                   uv=((0, 0), (1, 0), (1, 1), (0, 1)))


def _clothes(m, x, y, ang):
    """Two poles and a sagging line with a few muted cloths."""
    c, s = math.cos(ang), math.sin(ang)
    u = np.array([c, s])
    o = np.array([x, y])
    a, b = o - u * 4.0, o + u * 4.0
    z = ground(x, y)
    for p in (a, b):
        m.tube("metal", [(*p, z), (*p, z + LINE_H + 0.2)], 0.045, 6)
    mid = (a + b) / 2
    m.tube("metal_dark", [(*a, z + LINE_H), (*mid, z + LINE_H - 0.18), (*b, z + LINE_H)], 0.012, 4)
    r = rng(x, y, "line")
    for k in range(4):
        t = 0.18 + k * 0.2 + r.uniform(-.03, .03)
        p = a + (b - a) * t
        zz = z + LINE_H - 0.18 * math.sin(math.pi * t)
        wdt, hgt = r.uniform(0.5, 0.8), r.uniform(0.7, 1.1)
        col = r.choice(["#d8d3c8", "#a8b4c0", "#b9ac97", "#8fa08a", "#e0d9c6"])
        m.quad("fabric", (p[0] - u[0] * wdt / 2, p[1] - u[1] * wdt / 2, zz), (p[0] + u[0] * wdt / 2, p[1] + u[1] * wdt / 2, zz),
               (p[0] + u[0] * wdt / 2, p[1] + u[1] * wdt / 2, zz - hgt), (p[0] - u[0] * wdt / 2, p[1] - u[1] * wdt / 2, zz - hgt),
               color=col)


def _sandbox(m, x, y):
    w, h = SAND
    z = ground(x, y)
    ring = [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
    m.drape("sand", Polygon(ring), 0.07, step=1.0, color=SAND_TINT)
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 0.10),
              (math.hypot(q[0] - p[0], q[1] - p[1]), 0.12, 0.20),
              rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#8a6f52")


def _hut(m, x, y):
    w, d, h = HUT
    z = ground(x, y)
    m.box("concrete", (x, y, z + h / 2), (w, d, h))
    m.box("concrete", (x, y, z + h + 0.06), (w + 0.2, d + 0.2, 0.12))
    m.box("metal_dark", (x + w / 2 - 0.5, y - d / 2 - 0.01, z + h - 0.5), (0.7, 0.04, 0.5))
    m.box("door", (x - w / 2 + 0.6, y - d / 2 - 0.02, z + 1.0), (0.7, 0.04, 1.9))


def _court_spots(cell, sf, cuts):
    """Open grass in the courts, and spots hugging a ground floor."""
    return _open_gaps(cell, sf, cuts), _free(sf, cell, cuts, want_b=7.0, step=4.0)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sur(cell)
    cuts = _cuts(sf, cell_box(cell))
    _paths(m, sf, cell, cuts)
    open_spots, near_spots = _court_spots(cell, sf, cuts)
    r = rng(cell, "court")
    # kitchen gardens along the ground floors, on the court side
    blds = D.in_cell("buildings", cell)
    for x, y in _spread(near_spots, 5, 14.0):
        b = min(blds, key=lambda b: shapely.distance(Point(x, y), b.poly()))
        ring = b.ring
        best = None
        for ed in b.edges:
            p, q = ring[ed["i"]], ring[(ed["i"] + 1) % len(ring)]
            d = math.dist(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), (x, y))
            if best is None or d < best[0]:
                best = (d, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), p, q)
        ang = math.radians(best[1])
        u = np.array([math.cos(ang), math.sin(ang)])
        n = np.array([-u[1], u[0]])
        wall_mid = (np.array(best[2]) + np.array(best[3])) / 2
        side = 1.0 if (np.array([x, y]) - wall_mid) @ n >= 0 else -1.0
        _garden(m, x + n[0] * side, y + n[1] * side, ang)
    # clothes lines in the open court, nudged off the scan grid so they are not a row;
    # the sandbox keeps clear of them for the swing and slide
    lines, sand = _court_layout(cell, open_spots, sf)
    for x, y in lines:
        if r.random() < 0.7:
            _clothes(m, x, y, r.uniform(0, math.pi))
    if sand is not None:
        _sandbox(m, *sand)
    if len(open_spots) > 8:
        _hut(m, *open_spots[-1])


def place(cell):
    """Benches under the trees facing the open court, swing and slide by the sandbox."""
    sf = _sur(cell)
    cuts = _cuts(sf, cell_box(cell))
    r = rng(cell, "place")
    trees = [p for p in D.points.get("tree", ()) if p["cell"] == cell]
    bcent = [b.centre for b in D.in_cell("buildings", cell) if b.kind == "apartments"]
    bld = sf.get("building")
    taken = []
    for p in trees:
        if len(taken) >= 4:
            break
        x, y = p["x"], p["y"]
        g = sf.get("grass")
        pt = Point(x, y)
        if g is None or not shapely.contains(g, pt) or R.in_lane(x, y, 1.0):
            continue
        if bld is not None and shapely.distance(pt, bld) < 3.0:
            continue
        if any(math.dist((x, y), t) < 8 for t in taken):
            continue
        c = min(bcent, key=lambda c: math.dist(c, (x, y)))
        d = np.array([x - c[0], y - c[1]])
        d /= float(np.hypot(*d)) or 1.0
        bx, by = x + d[0] * 2.3, y + d[1] * 2.3
        if not shapely.contains(g, Point(bx, by)) or R.in_lane(bx, by, 0.6):
            continue
        taken.append((bx, by))
        yield "furniture/bench", bx, by, ground(bx, by) + 0.06, math.degrees(math.atan2(d[1], d[0])), 1.0
    open_spots, _ = _court_spots(cell, sf, cuts)
    _, sand = _court_layout(cell, open_spots, sf)
    if sand is not None:
        x, y = sand
        for nm, dx, dy in (("furniture/swing", 3.0, 1.0), ("furniture/slide", -3.0, 1.5)):
            xx, yy = x + dx, y + dy
            if R.in_lane(xx, yy, 0.6) or not shapely.contains(sf.get("grass"), Point(xx, yy)):
                continue
            yield nm, xx, yy, ground(xx, yy) + 0.06, r.uniform(0, 360), 1.0