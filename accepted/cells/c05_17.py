"""c05_17: Krasno pole 2 - the first four-storey rows of 1961-62 (203-205, 214) with
their clothes lines, the 1980s slabs 43-46, the Zharna Ptitsa kindergarten with a small
sandbox, the shop pavilions on Dobrotich and the restaurant corner. Worn paths along
the facades and from the entrances to the service roads."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ----------------------------------------------------------------
PATH_W = 1.8
PATH_DZ = 0.085
SAND_DZ = 0.07
PAD_KERB_H = 0.12
LINE_H = 2.1
FENCE_H = 0.9
TINTS = ("#c9c5bb", "#bfbab0", "#d2cec4")
FABRIC = ("#b9c2b0", "#d8ad7e", "#c3ccd2", "#cd9f7c", "#e0d8c2", "#8fa3b0")

_s = {}
def _site(cell):
    if cell not in _s:
        sf = surfaces(cell)
        bx = D.cells[cell]["bounds"]
        inner = sbox(bx[0] + 1.5, bx[1] + 1.5, bx[2] - 1.5, bx[3] - 1.5)
        keep = shapely.union_all([g for k in ("yard", "grass", "bare", "path_unpaved")
                                  if (g := sf.get(k)) is not None])
        lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - 0.1, cap_style=2)
                                  for r in R.drivable() if not r.get("tunnel") and not r.get("bridge")])
        _s[cell] = (inner, keep.difference(lane.buffer(0.5)))
    return _s[cell]

def _parts(g):
    if g.is_empty: return []
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > 3.0]

def paths(m, cell, segs, w=PATH_W, mat="gravel", dz=PATH_DZ):
    inner, keep = _site(cell)
    for a, b in segs:
        g = LineString([a, b]).buffer(w / 2, cap_style=2, join_style=2)
        for q in _parts(g.intersection(inner).intersection(keep)):
            r = rng(a[0], a[1], q.area, "path")
            m.drape(mat, q, dz, 4, r.choice(TINTS))

def z_at(x, y):
    sf = surfaces("c05_17")
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        g = sf.get(k)
        if g is not None and g.covers(Point(x, y)): return float(ground(x, y)) + 0.13
    return float(ground(x, y)) + 0.06

def play_pad(m, cx, cy, w, h, rot=0.0):
    a = math.radians(rot); C, S = math.cos(a), math.sin(a)
    ring = [(cx + u * C - v * S, cy + u * S + v * C) for u, v in
            ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    z = [float(ground(*p)) for p in ring]
    m.prism("kerb", ring, min(z) - 0.05, min(z) + PAD_KERB_H, top=False, color="#b6b0a4")
    m.drape("sand", Polygon(ring), SAND_DZ, 3, "#e6e2d6")

def clothesline(m, x, y, length, rot=0.0, seed="cl"):
    r = rng(x, y, seed)
    z = float(ground(x, y))
    a = math.radians(rot); dx, dy = math.cos(a) * length / 2, math.sin(a) * length / 2
    for s in (-1, 1):
        m.box("wood", (x + s * dx, y + s * dy, z + LINE_H / 2), (0.09, 0.09, LINE_H), rot, "#7a6a52")
    m.box("metal", (x, y, z + LINE_H - 0.05), (length, 0.014, 0.014), rot, "#4a4a48")
    for i in range(r.randrange(2, 5)):
        t = (i + 0.5) / r.randrange(3, 6) * length - length / 2
        px, py = x + math.cos(a) * t, y + math.sin(a) * t
        wd, ht = r.uniform(0.7, 1.1), r.uniform(0.9, 1.3)
        m.box("fabric", (px, py, z + LINE_H - 0.08 - ht / 2), (wd, 0.03, ht), rot + 90, r.choice(FABRIC))

def garden_plot(m, x0, y0, x1, y1, seed):
    r = rng(x0, y0, seed)
    z = float(ground((x0 + x1) / 2, (y0 + y1) / 2))
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        L = math.dist(p, q); n = max(1, round(L / 2.2))
        for k in range(n + 1):
            t = k / n
            px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            m.box("wood", (px, py, z + FENCE_H / 2), (0.06, 0.06, FENCE_H), 0, "#6f6046")
        for h in (0.45, 0.8):
            m.box("metal", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + h),
                  (L, 0.01, 0.01), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), "#55524c")
    for k in range(3):
        t = (k + 0.5) / 3
        bx = x0 + 0.8 + (x1 - x0 - 1.6) * t
        m.box("soil", (bx, (y0 + y1) / 2, z + 0.09), (0.9, (y1 - y0) - 1.6, 0.12), 0)

def build(cell, m, lod):
    if lod != 0: return
    paths(m, cell, [
        # bl. 43 / 44 / 36 cluster: entrances down to the service road
        ((-615, 1807), (-622, 1815)), ((-622, 1815), (-627, 1822)),
        ((-626, 1822), (-632, 1835)), ((-632, 1835), (-638, 1848)),
        ((-638, 1848), (-644, 1856)),
        ((-654, 1830), (-646, 1838)), ((-646, 1838), (-640, 1846)),
        # along bl. 45's south-west facade on Dobrotich
        ((-666, 1901), (-652, 1913)), ((-652, 1913), (-638, 1924)),
        # along bl. 46's south-east facade
        ((-618, 1966), (-632, 1982)), ((-632, 1982), (-646, 1998)),
        # the four-storey rows: strip along their west fronts
        ((-734, 1795), (-734, 1820)), ((-734, 1820), (-733.5, 1850)),
        ((-779, 1905), (-781, 1925)), ((-781, 1925), (-782, 1960)),
        ((-782, 1960), (-781, 1985)),
        # kindergarten gate to its sandbox
        ((-720, 1952), (-718, 1940)), ((-718, 1940), (-717, 1932)),
    ], w=1.9)
    # ---- the kindergarten sandbox
    play_pad(m, -717, 1928, 11, 8, rot=-15)
    # ---- clothes lines in the courtyards of the old rows
    clothesline(m, -714, 1825, 7, rot=90, seed="c1")
    clothesline(m, -775, 1945, 7, rot=4, seed="c2")
    # ---- garden plot by the house on Dobrotich (south of it, off the lane)
    garden_plot(m, -708, 1925, -698, 1931, "g2")

def place(cell):
    def ok(x, y):
        return not R.in_lane(x, y, 0.2)
    # kindergarten set on the sandbox
    for n, x, y, rot in (("furniture/swing", -719.5, 1926.5, 15), ("furniture/slide", -714, 1929.5, 195)):
        if ok(x, y): yield n, x, y, float(ground(x, y)) + SAND_DZ, rot, 0.85
    # benches by the entrances and along Dobrotich
    for n, x, y, rot, s in (("furniture/bench_iron", -629.5, 1830.5, 30, 1.0), ("furniture/bench", -650, 1852, 300, 0.95),
                            ("furniture/bench_iron", -672, 1900, 225, 1.0), ("furniture/bench", -775.5, 1941, 5, 0.95),
                            ("furniture/bench_iron", -610, 1960, 135, 1.0)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, s
    # bins by the shops and the slab entrances
    for n, x, y, rot in (("furniture/bin_steel", -742, 1872, 0), ("furniture/bin_steel", -724, 1894.5, 270),
                         ("furniture/bin_steel", -613, 1963, 135), ("furniture/bin_stone", -783.5, 1930, 5)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, 1.0
    # restaurant terrace on the corner, in a row along its front
    for n, x, y, rot in (("furniture/picnic_table", -606.5, 1888, 20), ("furniture/picnic_table", -603.5, 1887, 20),
                         ("furniture/bench", -601.5, 1887.5, 200)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, 1.0
    # containers at the ends of the rows, bike rack by bl.45
    for n, x, y, rot in (("furniture/container", -757, 1868, 90), ("furniture/container_green", -631, 1800.5, 45),
                         ("furniture/bike_rack", -681.5, 1911, 225)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, 1.0