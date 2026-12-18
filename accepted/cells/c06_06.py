"""c06_06: the old mahala around 656-та and Княгиня Клементина plus the бл. 189/198 towers.
Worn paths from the doors, clothes lines in the yards between the old houses, benches
by the two sports pitches and under the trees at the towers, bins by the kiosks.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_WALK = ("pavement", "path_paved", "parking", "steps", "path_unpaved", "cycleway")
_PATH_Z = 0.075
_CLOTH = ["#a8443e", "#41628f", "#d8d3c4", "#5f7a5f", "#bfa04c", "#77618a", "#c07a50", "#8fa8b5"]


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.covers(pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and g.covers(pt): return k
    return None


def _ok(sf, x, y, margin=0.0):
    c = _cls(sf, x, y)
    return c is not None and c not in _BLOCK


def _in_b(sf, x, y):
    """True when the point falls inside a building footprint (never place there)."""
    g = sf.get("building")
    return g is not None and g.covers(Point(x, y))


def _quad_strip(m, pts, width, z_off, mat="soil", color=None, sf=None):
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]; x1, y1 = pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L < 1e-6: continue
        px, py = -dy / L * width / 2, dx / L * width / 2
        c = [(x0 + px, y0 + py), (x0 - px, y0 - py), (x1 - px, y1 - py), (x1 + px, y1 + py)]
        if sf is not None and any(_in_b(sf, *q) for q in c): continue
        m.quad(mat, (c[0][0], c[0][1], ground(*c[0]) + z_off), (c[1][0], c[1][1], ground(*c[1]) + z_off),
               (c[2][0], c[2][1], ground(*c[2]) + z_off), (c[3][0], c[3][1], ground(*c[3]) + z_off), color)


def _stubs(m, cell, lod):
    if lod != 0: return
    sf = surfaces(cell)
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments", "residential", "yes", "house", "detached"): continue
        R = b["ring"]
        for ent in (b.get("entrances") or []):
            i = ent.get("edge")
            if i is None or i >= len(R): continue
            p, q = R[i], R[(i + 1) % len(R)]
            L = math.dist(p, q)
            if L < 2: continue
            at = ent.get("at")
            at = min(max(float(at or L / 2), 1.0), L - 1.0)
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            nx, ny = d[1], -d[0]
            r = rng(b["id"], "stub", i)
            x0 = p[0] + d[0] * at + nx * .55
            y0 = p[1] + d[1] * at + ny * .55
            if _in_b(sf, x0, y0): continue
            ang = math.atan2(ny, nx) + r.uniform(-.2, .2)
            dx, dy = math.cos(ang), math.sin(ang)
            pts = [(x0, y0)]
            for s in range(1, 10):
                xx, yy = x0 + dx * s * .8, y0 + dy * s * .8
                c = _cls(sf, xx, yy)
                if c is None or c in _BLOCK: break
                if c in _WALK:
                    pts.append((xx, yy)); break
                pts.append((xx, yy))
            if len(pts) >= 2:
                _quad_strip(m, pts, 1.0 + r.uniform(-.1, .2), _PATH_Z, sf=sf)


def _clothesline(m, x, y, ang, length, r, lod):
    """Two steel poles, a sagging wire and a few pieces of laundry."""
    if lod != 0: return
    z = ground(x, y)
    ca, sa = math.cos(ang), math.sin(ang)
    ends = []
    for s in (-1, 1):
        px, py = x + ca * length / 2 * s, y + sa * length / 2 * s
        if not _ok(_SF, px, py): return
        ends.append((px, py))
    for s in range(1, 10):                       # wire and laundry must stay clear of buildings
        t = s / 10
        wx = ends[0][0] + (ends[1][0] - ends[0][0]) * t
        wy = ends[0][1] + (ends[1][1] - ends[0][1]) * t
        if _in_b(_SF, wx - sa * .45, wy + ca * .45) or _in_b(_SF, wx + sa * .45, wy - ca * .45): return
    (px0, py0), (px1, py1) = ends
    for px, py in ends:
        m.tube("metal_dark", [(px, py, z), (px, py, z + 2.1)], .03, 6, "#5a5751")
    p0 = (px0, py0, z + 2.05)
    p1 = (px1, py1, z + 2.05)
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, z + 2.05 - .1)
    m.tube("metal_dark", [p0, mid, p1], .012, 4, "#3f3d39")
    for k in range(r.randrange(2, 5)):
        t = .18 + .64 * (k + .5) / 4 + r.uniform(-.06, .06)
        cx, cy = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        cz = z + 2.05 - .1 - .1 * math.sin(math.pi * t)
        wd, hh = r.uniform(.45, .7), r.uniform(.6, .9)
        px, py = -sa * .03, ca * .03
        col = r.choice(_CLOTH)
        m.quad("fabric", (cx - px - ca * wd / 2, cy - py - sa * wd / 2, cz),
               (cx + px + ca * wd / 2, cy + py + sa * wd / 2, cz),
               (cx + px + ca * wd / 2, cy + py + sa * wd / 2, cz - hh),
               (cx - px - ca * wd / 2, cy - py - sa * wd / 2, cz - hh), col)


_SF = None


def _lines(m, cell, lod):
    """Clothes lines in the yards of the old mahala, between houses that face each other."""
    if lod != 0: return
    global _SF
    _SF = surfaces(cell)
    sf = _SF
    houses = []
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("house", "detached", "yes") and (b["levels"] or 9) <= 3 and b["area"] < 220:
            xs = [p[0] for p in b["ring"]]; ys = [p[1] for p in b["ring"]]
            houses.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, b))
    r = rng("c06_06", "lines")
    pairs = []
    for i in range(len(houses)):
        for j in range(i + 1, len(houses)):
            d = math.dist(houses[i][:2], houses[j][:2])
            if 11 < d < 26: pairs.append((d, i, j))
    pairs.sort(key=lambda t: (round(t[0]), t[1], t[2]))
    done = 0
    used = []
    for d, i, j in pairs:
        if done >= 7: break
        (x0, y0, _), (x1, y1, _) = houses[i], houses[j]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if any(math.dist((mx, my), u) < 9 for u in used): continue
        if not _ok(sf, mx, my) or not _ok(sf, mx + .5, my + .5): continue
        ang = math.atan2(y1 - y0, x1 - x0) + math.pi / 2 + r.uniform(-.25, .25)
        _clothesline(m, mx, my, ang, min(8.5, d * .55), rng(mx, my, "cl"), lod)
        used.append((mx, my)); done += 1


def build(cell, m, lod):
    if cell != "c06_06": return
    _stubs(m, cell, lod)
    if lod == 0:
        _lines(m, cell, lod)


def place(cell):
    """Benches by the pitches and at the towers, bins by the kiosks."""
    if cell != "c06_06": return
    sf = surfaces(cell)
    want = [
        ("furniture/bench", -584.0, -278.0, 250),      # basketball court, looking at it
        ("furniture/bench", -583.5, -371.0, 200),      # football pitch
        ("furniture/bench", -551.0, -375.5, 90),       # under the trees by бл. 198
        ("furniture/bench", -541.0, -238.0, 315),      # by бл. 189
        ("furniture/bench", -458.0, -358.0, 20),       # Царица Елеонора 12 stop
        ("furniture/bin_steel", -409.2, -302.5, 0),    # by the kiosk
        ("furniture/bin_steel", -511.2, -378.3, 0),    # by the other kiosk
    ]
    for name, x, y, rot in want:
        c = _cls(sf, x, y)
        if c in (None,) + _BLOCK: continue
        yield name, x, y, ground(x, y) + (0.06 if c in ("grass", "wood", "yard", "pitch") else 0.0), rot, 1.0