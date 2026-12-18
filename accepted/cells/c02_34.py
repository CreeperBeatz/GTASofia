"""c02_34 - бл. 1, 2, 3 with the old village fringes that survived beside them.

What the generic modules leave empty: the worn paths from the staircases to the pavement
and to the playground, the low wire fences and washing corners of the village houses on
Антон Кецкаров and the southern row, small soil plots, and a paved forecourt with a bench
at the ambulatory and the poliklinika. Lod-0 geometry only; benches and bins are shared props.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
PATH_W = 1.5
PATH_DZ = .075
PATH_STEP = 1.0
FURN_DZ = .06
FENCE_H = 1.05          # low wire fence of a village garden
POLE_H = 2.1
LINE_H = 1.98
SAG = .26
PAV_DZ = .13            # forecourt slabs, same as the pavements


def _sf(cell):
    return _sf.__dict__.setdefault("c", {}).setdefault(cell, _prep(cell))


def _prep(cell):
    sf = surfaces(cell)
    for g in sf.values():
        shapely.prepare(g)
    return sf


def _union(cell, *kinds):
    sf = _sf(cell)
    u = shapely.unary_union([sf[k] for k in kinds if k in sf and not sf[k].is_empty])
    shapely.prepare(u)
    return u


def _blocked(cell, x, y, kinds=("building", "carriageway", "water", "cut", "tram_bed")):
    sf = _sf(cell)
    pt = Point(x, y)
    for k in kinds:
        if k in sf and sf[k].contains(pt):
            return True
    return False


def _clip(cell, g, kinds=("building", "water", "cut")):
    """Nothing of mine may sit inside a building, the water or the road: cut those out."""
    sf = _sf(cell)
    u = shapely.unary_union([sf[k] for k in kinds if k in sf and not sf[k].is_empty])
    q = g.difference(u)
    return q if not q.is_empty else None


def _entrances(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        bb = D.by_id[b["id"]]
        if "бл" not in (bb["addr"] or ""):
            continue
        Rr = bb["ring"]
        for e in bb["entrances"] or []:
            i = e["edge"]
            p, q = Rr[i], Rr[(i + 1) % len(Rr)]
            L = math.dist(p, q)
            if L < 1e-6:
                continue
            a = min(e["at"], L)
            x = p[0] + (q[0] - p[0]) * a / L
            y = p[1] + (q[1] - p[1]) * a / L
            n = bb["edges"][i]["normal"]
            out.append((x + n[0] * 1.4, y + n[1] * 1.4, (n[0], n[1])))
    return out


def _village(cell):
    """[(x, y, box_w)] of the one to three floor houses of the old fringes."""
    out = []
    for b in D.in_cell("buildings", cell):
        bb = D.by_id[b["id"]]
        if bb["kind"] in ("house", "residential", "yes", "detached", "semidetached_house", "bungalow") \
                and (bb["levels"] or 0) <= 3 and bb["area"] < 140 and not (bb["addr"] or ""):
            out.append((bb["centre"][0], bb["centre"][1], max(bb["box"])))
    return out


def _road_near(cell, x, y):
    """nearest point and direction of a driveable road to (x, y)."""
    best = None
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ("residential", "service", "uncategorised", "tertiary", "unclassified"):
            continue
        ln = LineString([p[:2] for p in rd["pts"]])
        s = ln.project(Point(x, y))
        q = ln.interpolate(s)
        d = math.dist((x, y), (q.x, q.y))
        if best is None or d < best[0]:
            p1, p2 = ln.interpolate(max(0.0, s - .5)), ln.interpolate(min(ln.length, s + .5))
            vx, vy = p2.x - p1.x, p2.y - p1.y
            n = math.hypot(vx, vy) or 1
            best = (d, (q.x, q.y), (vx / n, vy / n))
    return best


def _desire(cell, m, p0, dirv, r, w=PATH_W, length=26.0):
    blocked = _union(cell, "carriageway", "building", "water", "cut", "tram_bed", "wood", "pitch", "playground")
    ang = math.atan2(dirv[1], dirv[0]) + r.uniform(-.18, .18)
    d = (math.cos(ang), math.sin(ang))
    side = (-d[1], d[0])
    ph = r.random() * 6
    pts = []
    for t in np.arange(2.0, length, PATH_STEP):
        off = math.sin(t * .35 + ph) * .5
        x = p0[0] + d[0] * t + side[0] * off
        y = p0[1] + d[1] * t + side[1] * off
        if blocked.contains(Point(x, y)) or R.in_lane(x, y, .2):
            break
        pts.append((x, y))
    if len(pts) < 4:
        return
    bx = cell_box(cell)
    line = LineString([p0] + pts)
    poly = _clip(cell, line.buffer(w / 2 + r.uniform(-.1, .3), cap_style=1).intersection(bx))
    if poly is None:
        return
    m.drape("soil", poly, PATH_DZ, step=2, color="#d9cfba")
    q = line.interpolate(min(6, line.length))
    spot = _clip(cell, q.buffer(1.7 + r.random()).intersection(bx))
    if spot is not None:
        m.drape("soil", spot, PATH_DZ + .005, step=2, color="#b9a98c")


def _free(cell, x, y, kinds=("building", "carriageway", "water", "cut", "tram_bed")):
    """True where geometry may stand: clear of buildings, roads, water and the cell edge."""
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    if not (bx0 + .4 < x < bx1 - .4 and by0 + .4 < y < by1 - .4):
        return False
    return not _blocked(cell, x, y, kinds)


def _wire_fence(m, cell, p0, p1, gate=True, r=None):
    """A low wire fence: thin posts and three wires, with a gap in the middle for the gate."""
    L = math.dist(p0, p1)
    if L < 2:
        return
    segs = [(p0, p1)]
    if gate and L > 7:
        a = .5 - 1.1 / L
        b = .5 + 1.1 / L
        lerp = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        segs = [(p0, lerp(p0, p1, a)), (lerp(p0, p1, b), p1)]
    for s0, s1 in segs:
        n = max(1, round(math.dist(s0, s1) / 2.5))
        posts = []
        for i in range(n + 1):
            t = i / n
            x, y = s0[0] + (s1[0] - s0[0]) * t, s0[1] + (s1[1] - s0[1]) * t
            if not _free(cell, x, y) or R.in_lane(x, y, .3):
                posts = None
                break
            posts.append((x, y, ground(x, y)))
        if not posts:
            continue
        for x, y, z in posts:
            m.box("metal_dark", (x, y, z + FENCE_H / 2), (.05, .05, FENCE_H), 0, "#5d6058")
        for hv in (.38, .72, FENCE_H - .04):
            zm = ground((posts[0][0] + posts[-1][0]) / 2, (posts[0][1] + posts[-1][1]) / 2)
            m.tube("metal_dark", [(posts[0][0], posts[0][1], posts[0][2] + hv), ((posts[0][0] + posts[-1][0]) / 2, (posts[0][1] + posts[-1][1]) / 2, zm + hv - .02), (posts[-1][0], posts[-1][1], posts[-1][2] + hv)], .008, 4, "#6c6f64")


def _clothesline(m, cell, x, y, ang_deg, L=7.0):
    c, s = math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg))
    x0, y0 = x - c * L / 2, y - s * L / 2
    x1, y1 = x + c * L / 2, y + s * L / 2
    for t in np.arange(0, 1.01, .125):
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if not _free(cell, px, py) or R.in_lane(px, py, .4):
            return
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for px, py, pz in ((x0, y0, z0), (x1, y1, z1)):
        m.box("metal_dark", (px, py, pz + POLE_H / 2), (.07, .07, POLE_H), 0, "#63665e")
    n, pts = 8, []
    for i in range(n + 1):
        t = i / n
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pz = z0 + (z1 - z0) * t + LINE_H - 4 * SAG * t * (1 - t)
        pts.append((px, py, pz))
    m.tube("metal_dark", pts, .012, 4, "#7a7d72")
    r = rng(round(x, 1), round(y, 1), "cloth")
    for t0, wd, hgt, col in ((.25, 1.2, .9, "#c2c8ca"), (.55, 1.0, .8, "#cbbfa8"), (.75, 1.4, 1.05, "#adb6a6")):
        if r.random() < .35:
            continue
        i = int(t0 * n)
        a, b = pts[i], pts[min(i + 1, n)]
        m.quad("fabric", (a[0], a[1], a[2]), (b[0], b[1], b[2]),
               (b[0], b[1] + .05, b[2] - hgt), (a[0], a[1] + .05, a[2] - hgt), col)


def _forecourt(cell, m, hx, hy, r):
    """A slab forecourt between the door of a public building and the pavement."""
    nr = _road_near(cell, hx, hy)
    if nr is None:
        return
    d, q, t = nr
    if d < 6 or d > 30:
        return
    ux, uy = (q[0] - hx) / d, (q[1] - hy) / d          # house -> road
    cx, cy = hx + ux * (d - 5), hy + uy * (d - 5)      # centre of the court, 5 m short of the road
    px, py = -uy, ux
    w, h = 7.5, 4.5
    ring = [(cx - t[0] * w / 2 - px * h / 2, cy - t[1] * w / 2 - py * h / 2),
            (cx + t[0] * w / 2 - px * h / 2, cy + t[1] * w / 2 - py * h / 2),
            (cx + t[0] * w / 2 + px * h / 2, cy + t[1] * w / 2 + py * h / 2),
            (cx - t[0] * w / 2 + px * h / 2, cy - t[1] * w / 2 + py * h / 2)]
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    court = _clip(cell, _poly(ring).intersection(sbox(bx0 + .3, by0 + .3, bx1 - .3, by1 - .3)),
                  ("building", "water", "cut", "carriageway"))
    if court is not None:
        m.drape("paving_slab", court, PAV_DZ, step=2, color="#c4bfb4")
    # a worn path from the court to the door
    _desire(cell, m, (hx + ux * 2.2, hy + uy * 2.2), (ux, uy), r, w=1.6, length=d - 7)
    return cx, cy, t


def _poly(ring):
    from shapely.geometry import Polygon
    return Polygon(ring)


def build(cell, m, lod):
    if lod != 0:
        return
    r = rng(cell, "yard")
    # ---- worn paths from every staircase, and two across to the playground
    for x, y, n in _entrances(cell):
        _desire(cell, m, (x, y), n, r, length=10 + r.random() * 16)
    ents = _entrances(cell)
    for tx, ty in ((-1327, 5296), (-1322, 5290)):
        near = min(ents, key=lambda e: math.dist(e[:2], (tx, ty))) if ents else None
        if near and math.dist(near[:2], (tx, ty)) < 45:
            d = (tx - near[0], ty - near[1])
            L = math.hypot(*d)
            _desire(cell, m, near[:2], (d[0] / L, d[1] / L), r, w=1.7, length=L - 2)
    # ---- the village fringes: wire front gardens, washing corners, small plots
    for hx, hy, bw in _village(cell):
        nr = _road_near(cell, hx, hy)
        if nr is None:
            continue
        d, q, t = nr
        if d < 8 or d > 26:
            continue
        ux, uy = (q[0] - hx) / d, (q[1] - hy) / d
        fx, fy = hx + ux * (d - 4.5), hy + uy * (d - 4.5)     # fence line, 4.5 m before the road
        w2 = bw / 2 + 2.2
        p0, p1 = (fx - t[0] * w2, fy - t[1] * w2), (fx + t[0] * w2, fy + t[1] * w2)
        if all(_free(cell, p[0], p[1]) for p in (p0, p1, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2))):
            _wire_fence(m, cell, p0, p1, gate=True, r=r)
        if r.random() < .55:                                    # washing corner in the side yard
            px, py = -uy, ux
            sgn = 1 if r.random() < .5 else -1
            _clothesline(m, cell, hx + px * sgn * (bw / 2 + 3.5), hy + py * sgn * (bw / 2 + 3.5),
                         math.degrees(math.atan2(t[1], t[0])) + r.uniform(-15, 15), 5.5)
        if r.random() < .4:                                     # a small dug plot
            px, py = -uy, ux
            sgn = -1 if r.random() < .5 else 1
            gx, gy = hx + px * sgn * (bw / 2 + 3), hy + py * sgn * (bw / 2 + 3)
            if not _blocked(cell, gx, gy):
                bx0, by0, bx1, by1 = cell_box(cell).bounds
                plot = _clip(cell, sbox(gx - 2.6, gy - 1.8, gx + 2.6, gy + 1.8).intersection(sbox(bx0 + .3, by0 + .3, bx1 - .3, by1 - .3)),
                             ("building", "carriageway", "water", "cut"))
                if plot is not None:
                    m.drape("soil", plot, .055, step=2, color="#a8977c")
    # ---- forecourts of the ambulatory and the poliklinika
    for hx, hy in ((-1239, 5219), (-1225, 5388)):
        _forecourt(cell, m, hx, hy, r)


def place(cell):
    r = rng(cell, "furn")
    for x, y, n in _entrances(cell):
        t = 3.5 + r.random() * 2.5
        bx, by = x + n[0] * t, y + n[1] * t
        if R.in_lane(bx, by, .4) or _blocked(cell, bx, by):
            continue
        rot = math.degrees(math.atan2(n[1], n[0])) + r.uniform(-10, 10)
        z = ground(bx, by) + FURN_DZ
        if r.random() < .5:
            yield "furniture/bench", bx + n[1] * 1.7, by - n[0] * 1.7, z, rot, .95 + .1 * r.random()
        else:
            yield "furniture/bin_steel", bx, by, z, r.uniform(0, 360), 1.0
    # benches at the playground edge, facing the swings
    for bx, by, rot in ((-1331, 5289, 90), (-1322, 5300, 250), (-1338, 5297, 20)):
        if not _blocked(cell, bx, by):
            yield "furniture/bench_iron", bx, by, ground(bx, by) + FURN_DZ, rot, 1.0
    # bench at the two public buildings
    for hx, hy in ((-1239, 5219), (-1225, 5388)):
        bx, by = hx + 3.4, hy - 1.5
        if not R.in_lane(bx, by, .4) and not _blocked(cell, bx, by):
            yield "furniture/bench", bx, by, ground(bx, by) + FURN_DZ, 180, 1.0