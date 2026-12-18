"""Cell c38_11 (Geo Milev North, east side): the brick towers бл.23 / бл.22 / бл.21,
the бл.212 panel block, the long red-brick co-op row with the corner pizzeria
(Пицария Джиков), the Хр. Максимов houses, the two village leftovers and the two
playgrounds (west park and the one between бл.212 and бл.21).

Hand-made details on top of the generic modules:
  - worn concrete front paths from the pavement to every block door;
  - the pizzeria terrace: tiled slab, two round tables with parasols, chairs;
  - a worn ring path around the east playground, a gravel walk in the west park;
  - clothes lines in the block courts; benches, bins, container groups and
    bike racks on free ground (nothing in a traffic lane, nothing inside a
    building footprint).
Sizes in metres, everything follows the terrain; nothing leaves the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes ------------------------------------------------------------------
PAVE_Z = 0.09          # worn slab path: above the 0.06 grass, below the 0.13 pavement
DIRT_Z = 0.08          # village dirt track
PATH_W = 1.8           # front path width
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PALE = ("#c6c2b8", "#c9c5bb", "#c4c0b6", "#c8c4ba")
PALE_D = ("#b2aea4", "#a8a49a", "#9d998f", "#cfc4ac", "#d8ceb8")

# buildings that get a paved front path (blocks, rows, shops)
PAVED = ("w106700340", "w106700336", "w106700361", "w166205156", "w106700307",
         "w23147549", "w166203799", "w166204060", "w166204272", "w106700343",
         "w306179028", "w306179029", "w306179035", "w306179005", "w306179044",
         "w962220737", "w306179003", "w111765963", "w353584545")
# houses of the old core: narrower dirt tracks
DIRTY = ("w105079229", "w105079228", "w1178062303", "w306178989", "w962220736")

# clothes lines: searched around these centres, drawn only on free ground
LINES = [(5902, 748), (5944, 735), (5872, 752)]

# worn ring around the east playground w625064869 (5919.5-5957.9, 748.4-783.0)
PLAY_RING = [(5921.0, 750.0), (5955.5, 750.0), (5955.5, 780.5), (5921.0, 780.5), (5921.0, 750.0)]
# gravel walk through the west park (w106700317 reaches past the cell edge west)
PARK_WALK = [(5801.5, 699.0), (5809.0, 691.0), (5817.0, 683.0), (5825.0, 675.0), (5831.0, 667.0)]

_OK = ("grass", "yard", "bare")


# ---------------------------------------------------------------- helpers
def _sf(cell):
    sf = surfaces(cell)
    for g in sf.values():
        if g is not None and not g.is_empty:
            shapely.prepare(g)
    return sf


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(p):
            return k
    return None


def _free(sf, box, x, y, gap=0.3):
    if not (box.bounds[0] + 1 <= x <= box.bounds[2] - 1 and box.bounds[1] + 1 <= y <= box.bounds[3] - 1):
        return False
    if R.in_lane(x, y, gap):
        return False
    return _cls(sf, x, y) in _OK


def _find_free(sf, box, cx, cy, rad=14.0, gap=0.3):
    """Spiral out from (cx, cy) until a spot with free ground all around (2 m)."""
    for rr in np.arange(0.0, rad, 1.5):
        for a in np.arange(0.0, 2 * math.pi, math.pi / 4):
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
            if not _free(sf, box, x, y, gap):
                continue
            ok = True
            for da in np.arange(0.0, 2 * math.pi, math.pi / 2):
                if _cls(sf, x + 1.6 * math.cos(da), y + 1.6 * math.sin(da)) not in _OK:
                    ok = False
                    break
            if ok:
                return float(x), float(y)
    return None


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    if line.length < 1.5:
        return
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(PALE_D))


def _front_edge(b, minlen=4.0):
    """The road-facing, non-party edge of b with the smallest road_dist."""
    cen = np.array(Polygon(b["ring"]).centroid.coords[0])
    es = [e for e in b["edges"] if e["party"] < .5 and e.get("road") and e["len"] >= minlen]
    if not es:
        return None
    e = min(es, key=lambda e: e["road_dist"])
    i = e["i"]
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    M = np.array([(p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0])
    n = np.array(e["normal"], float)
    ln = float(np.linalg.norm(n))
    if ln < 1e-9:
        return None
    n = n / ln
    if float(np.dot(n, M - cen)) < 0:
        n = -n
    return M, n


def _ray(m, M, n, box, r, mat, tint, w, dz, step, patches, maxd=20.0):
    """Walk outward from M along n; drop the worn ribbon where the ground is."""
    pts = [tuple(M + n * 0.4)]
    d = 0.4
    while d < maxd:
        d += 1.0
        x, y = M + n * d
        if not (box.bounds[0] + .5 <= x <= box.bounds[2] - .5 and box.bounds[1] + .5 <= y <= box.bounds[3] - .5):
            break
        c = _cls(r["sf"], x, y)
        if c == "building":
            break
        pts.append((float(x), float(y)))
        if c in ("pavement", "carriageway", "path_paved", "parking", "steps") or (c is None and d > 6.0):
            break
    if len(pts) < 2:
        return None
    _ribbon(m, pts, w, mat, tint, dz, step, r["rng"], patches)
    return pts[-1]


def _front_path(m, b, r, box, mat, tint, w, dz, step, patches, maxd=20.0):
    fe = _front_edge(b)
    if fe is None:
        return None
    return _ray(m, fe[0], fe[1], box, r, mat, tint, w, dz, step, patches, maxd)


def _ray_end(b, r, box, maxd=20.0):
    """The outer end of the front path of b (same walk as _front_path, no geometry)."""
    fe = _front_edge(b)
    if fe is None:
        return None
    M, n = fe
    d = 0.4
    while d < maxd:
        d += 1.0
        x, y = M + n * d
        if not (box.bounds[0] + .5 <= x <= box.bounds[2] - .5 and box.bounds[1] + .5 <= y <= box.bounds[3] - .5):
            return None
        c = _cls(r["sf"], x, y)
        if c == "building":
            return None
        if c in ("pavement", "carriageway", "path_paved", "parking", "steps") or (c is None and d > 6.0):
            return float(x), float(y)
    return None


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
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.25, 0.75) for _ in range(2)):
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
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _terrace(m, b, r, sf, box):
    """The pizzeria terrace: tiled slab along the street edge, tables, parasols."""
    fe = _front_edge(b, minlen=8.0)
    if fe is None:
        return
    M, n = fe
    ring = b["ring"]
    i = min(range(len(ring)), key=lambda k: math.dist(ring[k], M))
    p, q = ring[i], ring[(i + 1) % len(ring)]
    u = np.array([q[0] - p[0], q[1] - p[1]])
    u = u / np.linalg.norm(u)
    hw, dep = 4.0, 2.6                       # half length along the wall, depth outwards
    A = M - u * hw
    B = M + u * hw
    C = B + n * dep
    Dd = A + n * dep
    corners = [tuple(A), tuple(B), tuple(C), tuple(Dd)]
    if any(not (box.bounds[0] <= x <= box.bounds[2] and box.bounds[1] <= y <= box.bounds[3]) for x, y in corners):
        return
    poly = shapely.Polygon(corners)
    for k, g in sf.items():                  # never on the carriageway / pavement
        if g is not None and not g.is_empty and poly.intersection(g).area > poly.area * 0.5 \
                and k in ("carriageway", "pavement", "building"):
            return
    m.drape("tiles", poly, 0.13, 2, "#c8bfae")
    for f in (0.30, 0.70):                   # two round tables with parasols
        T = M + u * (hw * (2 * f - 1)) + n * (dep * 0.55)
        x, y = float(T[0]), float(T[1])
        if _cls(sf, x, y) not in ("yard", "grass"):
            continue
        gz = ground(x, y)
        m.revolve("metal_dark", [(0.02, 0.0), (0.20, 0.0), (0.05, 0.03), (0.05, 0.72)], (x, y, gz + 0.13), 8, "#6e675e")
        m.revolve("plastic", [(0.02, 0.72), (0.42, 0.74)], (x, y, gz + 0.13), 12, "#d6d1c6")
        m.revolve("fabric", [(0.03, 2.35), (1.25, 1.98)], (x, y, gz + 0.13), 10,
                  "#a8574a" if f < 0.5 else "#c9c2b4")
        m.tube("metal_dark", [(x, y, gz + 0.13), (x, y, gz + 2.4)], 0.02, 5, "#6e675e")
        for a in (60.0, 180.0, 300.0):       # three plastic chairs
            ar = math.radians(a)
            cx, cy = x + 0.85 * math.cos(ar), y + 0.85 * math.sin(ar)
            m.box("plastic", (cx, cy, gz + 0.13 + 0.22), (0.42, 0.42, 0.44),
                  rot=a, color="#8f9a94" if f < 0.5 else "#a8a294", bottom=False)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    sf = _sf(cell)
    box = cell_box(cell).buffer(-0.5)
    r = rng(cell, "court")
    r = {"sf": sf, "rng": r}
    step = 4 if lod == 0 else 16
    fine = lod == 0
    by_id = {b["id"]: b for b in D.buildings if b["cell"] == cell}
    for bid in PAVED:
        b = by_id.get(bid)
        if b:
            _front_path(m, b, r, box, "paving_slab", r["rng"].choice(PALE), PATH_W, PAVE_Z, step, fine,
                        maxd=20.0 if (b.get("levels") or 0) >= 6 else 14.0)
    for bid in DIRTY:
        b = by_id.get(bid)
        if b:
            _front_path(m, b, r, box, "gravel", "#c3b9a3", 1.5, DIRT_Z, step, fine, maxd=12.0)
    # worn ring around the east playground and the west park walk
    _ribbon(m, PLAY_RING, 1.5, "paving_slab", "#c6c2b8", 0.10, step, r["rng"], fine)
    _ribbon(m, PARK_WALK, 1.4, "gravel", "#c3b9a3", DIRT_Z, step, r["rng"], fine)
    if fine:
        b = by_id.get("w106700307")
        if b:
            _terrace(m, b, r["rng"], sf, box)
        for (cx, cy) in LINES:
            p0 = _find_free(sf, box, cx, cy, gap=0.5)
            if not p0:
                continue
            best = None
            for a in np.arange(0.0, 2 * math.pi, math.pi / 12):
                p1 = (p0[0] + 5.5 * math.cos(a), p0[1] + 5.5 * math.sin(a))
                if _free(sf, box, *p1, gap=0.5) and \
                   all(_free(sf, box, p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, gap=0.5)
                       for t in (0.25, 0.5, 0.75)):
                    best = p1
                    break
            if best:
                _clothesline(m, p0, best, r["rng"])


# ---------------------------------------------------------------- place
def place(cell):
    sf = _sf(cell)
    box = cell_box(cell).buffer(-1.0)
    r = rng(cell, "place")
    rr = {"sf": sf, "rng": r}
    by_id = {b["id"]: b for b in D.buildings if b["cell"] == cell}
    ends = []
    for bid in PAVED:                                    # same rays as build(): find the outer ends
        b = by_id.get(bid)
        if b:
            ends.append(_ray_end(b, rr, box))
    spots = []
    for e in ends:
        if not e:
            continue
        for ang in (0, 90, 180, 270, 45, 135, 225, 315):  # bin by the path end
            x = e[0] + 2.2 * math.cos(math.radians(ang))
            y = e[1] + 2.2 * math.sin(math.radians(ang))
            if _free(sf, box, x, y, gap=0.6):
                spots.append(("furniture/bin_steel", x, y, ang + 180))
                break
    spots += [
        # benches: playground ring, west park, block courts, brick row
        ("furniture/bench_iron", 5924.0, 747.0),
        ("furniture/bench_iron", 5950.0, 778.0),
        ("furniture/bench", 5812.0, 694.0),
        ("furniture/bench", 5825.0, 673.0),
        ("furniture/bench_iron", 5886.0, 742.0),
        ("furniture/bench_iron", 5940.0, 700.0),
        ("furniture/bench", 5862.0, 698.0),
        ("furniture/bench", 5905.0, 655.0),
    ]
    out = []
    for s in spots:
        n, x, y = s[0], s[1], s[2]
        rot = s[3] if len(s) > 3 else r.uniform(0, 360)
        if not _free(sf, box, x, y, gap=0.4):
            continue
        out.append((n, x, y, ground(x, y) + 0.06, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()))
    # waste container groups: block courts
    for (cx, cy) in ((5938, 742), (5866, 694)):
        c = _find_free(sf, box, cx, cy, rad=12, gap=0.8)
        if c:
            out.append(("furniture/container", c[0], c[1], ground(c[0], c[1]) + 0.06, 65 + r.uniform(-5, 5), 1.0))
            out.append(("furniture/container_green", c[0] + 1.7, c[1] + 0.5, ground(c[0], c[1]) + 0.06, 65 + r.uniform(-5, 5), 1.0))
    # bike racks: east playground and the brick row
    for (cx, cy, a) in ((5919.0, 747.0, 0), (5858.0, 670.0, 90)):
        c = _find_free(sf, box, cx, cy, rad=12, gap=0.4)
        if c:
            out.append(("furniture/bike_rack", c[0], c[1], ground(c[0], c[1]) + 0.06, a + r.uniform(-6, 6), 1.0))
    return iter(out)