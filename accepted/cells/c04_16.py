"""Courtyards of the 4-storey EPK row (bl. 28, 208-211, 1962-77, Krastna polyana 2).

What the shared modules leave empty here:
  - worn footpaths from every staircase door across the grass to the service road
    (the mapped pavements stop at the kerb; people cut across the yard),
  - benches and steel bins beside the entrances,
  - clothes lines in the sheltered yards between the slabs,
  - two small kitchen gardens with low wire fences by the houses at the west edge.
All sizes in metres; lod 0 only (lod 1 stays empty)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.09        # the worn path lies 9 cm above the terrain (grass surface = 6 cm)
PATH_W = 1.2
GRASS_DZ = 0.06
SOFT = ("grass", "yard", "bare")            # ground a footpath may cross
HARD = ("carriageway", "pavement", "path_paved", "steps", "tram_bed", "cycleway",
        "parking", "playground", "building", "water", "cut", "pitch")
CLOTH = ["#c9c4b4", "#aebfc9", "#c9b8a0", "#8fa3b0", "#b7b3a4", "#b06a5a", "#7e8d9c", "#9aa88f"]


def _prep(sf):
    out = {}
    for k, g in sf.items():
        if g is not None and not g.is_empty:
            shapely.prepare(g); out[k] = g
    return out


def _cls(S, x, y):
    p = Point(x, y)
    for k, g in S.items():
        if shapely.covers(g, p): return k
    return None


def _walk(m, pts, color="#c7b69c"):
    """One worn footpath: a gravel-soil ribbon draped over the terrain."""
    g = LineString(pts).buffer(PATH_W / 2, cap_style=2, join_style=1)
    m.drape("gravel", g, PATH_DZ, step=1.0, color=color)


def _entrance_walks(cell, m, S, bx):
    """A footpath from every mapped staircase door out to the first hard surface."""
    for b in D.in_cell("buildings", cell):
        ents = b.get("entrances") or []
        if not ents: continue
        ring = b["ring"]
        r = rng(b["id"], "walk")
        for e in ents:
            i = e["edge"] % len(ring)
            p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
            L = float(np.hypot(*(q - p)))
            if L < 1e-6: continue
            d = (q - p) / L; n = np.array([d[1], -d[0]])       # outward for a ccw ring
            E = p + d * float(e.get("at", L / 2))
            sway = r.uniform(-.25, .25)
            pts = [tuple(E + n * .5)]
            t = .5
            while t < 45:
                t += .9
                off = sway * math.sin(t * .35)                  # a little wobble, nobody walks straight
                x, y = E + n * t + np.array([-n[1], n[0]]) * off
                if not (bx[0] + 1.5 <= x <= bx[2] - 1.5 and bx[1] + 1.5 <= y <= bx[3] - 1.5): break
                c = _cls(S, x, y)
                if c in HARD: break
                pts.append((x, y))
            if len(pts) >= 4 and LineString(pts).length >= 3.0:
                _walk(m, pts)


def _clothes_line(m, x0, y0, x1, y1, r):
    """Two poles, one sagging wire and a few faded bits of washing between them."""
    za, zb = ground(x0, y0), ground(x1, y1)
    H = 2.3
    for (x, y, z) in ((x0, y0, za), (x1, y1, zb)):
        m.tube("wood", [(x, y, z), (x, y, z + H)], .035, 6, "#7a6a52")
    n = 6
    prev = None
    for k in range(n + 1):
        t = k / n
        x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
        z = za + (zb - za) * t + H - .12 - .18 * math.sin(math.pi * t)      # sag
        if prev: m.tube("metal_dark", [prev, (x, y, z)], .010, 4, "#4a4640")
        prev = (x, y, z)
        if 0 < k < n and r.random() < .9:                                   # washing
            w = r.uniform(.42, .62); h = r.uniform(.55, .85)
            col = r.choice(CLOTH)
            dx, dy = (x1 - x0), (y1 - y0); L = math.hypot(dx, dy) or 1
            px, py = -dy / L * w / 2, dx / L * w / 2
            sw = r.uniform(-.07, .07)                                       # a breath of wind
            for s in (1, -1):                                               # both faces
                m.quad("fabric", (x - px, y - py, z - .02), (x + px, y + py, z - .02),
                       (x + px * .7 + sw, y + py * .7, z - h), (x - px * .7 + sw, y - py * .7, z - h), col)


def _garden(m, cx, cy, r):
    """A 7 x 4 m kitchen garden: soil bed, low wooden posts with two wire strands, rows of greens."""
    W, H2 = 7.0, 4.0
    ca, sa = math.cos(r), math.sin(r)
    P = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)
    ring = [P(-W / 2, -H2 / 2), P(W / 2, -H2 / 2), P(W / 2, H2 / 2), P(-W / 2, H2 / 2)]
    zg = [ground(*p) for p in ring]
    z0 = max(zg)
    m.polygon("soil", ring, z0 + .05, color="#6a5340")
    per = ring + [ring[0]]
    L = LineString(per)
    nposts = max(4, int(L.length / 1.8))
    prev_top = None
    for k in range(nposts + 1):
        s = L.length * k / nposts
        x, y = L.interpolate(s).coords[0]
        z = ground(x, y)
        m.tube("wood", [(x, y, z), (x, y, z + .95)], .03, 5, "#7d6c50")
        cur = {}
        for h in (.42, .78):
            top = (x, y, z + h)
            cur[h] = top
            if prev_top is not None and h in prev_top:
                m.tube("metal_dark", [prev_top[h], top], .006, 4, "#55504a")
        prev_top = cur
    rg = rng(cx, cy, "garden")
    GREENS = ["#5f6f49", "#68764f", "#57684a", "#6f7a55", "#647052"]
    for v in (-1.2, 0.0, 1.2):                                             # three rows of greens
        u = -W / 2 + .6
        while u < W / 2 - .6:                                              # one plant blob at a time, gaps between
            pu, pv = u + rg.uniform(-.05, .05), v + rg.uniform(-.07, .07)
            s = rg.uniform(.22, .38); h = rg.uniform(.12, .22)
            x, y = P(pu, pv)
            m.box("flat", (x, y, z0 + .05 + h / 2), (s, s * rg.uniform(.7, 1.0), h),
                  math.degrees(r) + rg.uniform(0, 90), rg.choice(GREENS))
            u += rg.uniform(.32, .46)


def build(cell, m, lod):
    if lod != 0: return
    bx = D.cells[cell]["bounds"]
    S = _prep(surfaces(cell))
    _entrance_walks(cell, m, S, bx)
    r = rng(cell, "yard")
    # clothes lines in the sheltered yards between the slabs
    for (x, y, ang) in ((-856, 1701, 12), (-901, 1691, 96), (-862, 1741, -8)):
        dx, dy = math.cos(math.radians(ang)) * 4.0, math.sin(math.radians(ang)) * 4.0
        x0, y0, x1, y1 = x - dx, y - dy, x + dx, y + dy
        if all(_cls(S, xx, yy) in SOFT for xx, yy in ((x0, y0), (x, y), (x1, y1))):
            _clothes_line(m, x0, y0, x1, y1, r)
    # two kitchen gardens by the houses at the west edge
    for (x, y, ang) in ((-962, 1692, 6), (-955, 1712, -4)):
        if all(_cls(S, x + dx, y + dy) in SOFT for dx, dy in ((-3.6, -2.2), (3.6, -2.2), (3.6, 2.2), (-3.6, 2.2))):
            _garden(m, x, y, math.radians(ang))


def place(cell):
    """Benches and bins beside the staircase doors, one bench by each clothes line."""
    bx = D.cells[cell]["bounds"]
    S = _prep(surfaces(cell))
    out = []

    def spot(x, y):
        if not (bx[0] + 2 <= x <= bx[2] - 2 and bx[1] + 2 <= y <= bx[3] - 2): return None
        c = _cls(S, x, y)
        if c in ("pavement", "path_paved", "cycleway"): return x, y, ground(x, y) + .13
        if c in SOFT: return x, y, ground(x, y) + GRASS_DZ
        return None

    for b in D.in_cell("buildings", cell):
        ents = b.get("entrances") or []
        if not ents: continue
        ring = b["ring"]
        r = rng(b["id"], "furn")
        for e in ents:
            if r.random() < .35: continue                       # not every door gets furniture
            i = e["edge"] % len(ring)
            p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
            L = float(np.hypot(*(q - p)))
            if L < 1e-6: continue
            d = (q - p) / L; n = np.array([d[1], -d[0]])
            E = p + d * float(e.get("at", L / 2))
            side = r.choice((1, -1))
            bp = E + n * r.uniform(3.5, 5.5) + np.array([-n[1], n[0]]) * side * r.uniform(1.6, 2.6)
            s = spot(*bp)
            if s:
                rot = math.degrees(math.atan2(-n[1], -n[0])) + r.uniform(-8, 8)   # facing the yard
                out.append(("furniture/bench_iron" if r.random() < .5 else "furniture/bench",
                            s[0], s[1], s[2], rot, 1.0))
                tp = E + n * r.uniform(3.0, 4.5) - np.array([-n[1], n[0]]) * side * r.uniform(.9, 1.4)
                s2 = spot(*tp)
                if s2 and r.random() < .7:
                    out.append(("furniture/bin_steel" if r.random() < .6 else "furniture/bin_stone",
                                s2[0], s2[1], s2[2], r.uniform(0, 360), 1.0))
    # benches under the trees by the clothes-line yards
    for (x, y) in ((-852, 1697), (-897, 1688), (-858, 1738)):
        s = spot(x, y)
        if s: out.append(("furniture/bench_iron", s[0], s[1], s[2], rng(x, y, "br").uniform(0, 360), 1.0))
    return out