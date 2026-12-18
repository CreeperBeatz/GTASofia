"""Cell c38_10 (Geo Milev north edge: the old village core between Hemus / Svetlostuy /
Balgarka, the 7-floor panel slabs of bl.24 and Svetlostuy 8, tower bl.238 and the
three kindergartens on the east).

Hand-made details on top of the generic modules:
  - worn concrete front paths from the pavement to every block / house door
    (dirt tracks in the village core);
  - clothes lines strung between poles in the courts of the panel slabs;
  - a sand box in the yard of DG "Kalina";
  - benches, bins and a waste container group found on free ground by the
    block entrances (nothing is placed where a car drives).
Sizes in metres, everything follows the terrain; nothing leaves the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes ------------------------------------------------------------------
PAVE_Z = 0.09          # worn slab path: above the 0.06 grass, below the 0.13 pavement
DIRT_Z = 0.08          # village dirt track
PATH_W = 1.8           # front path width
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PALE = ("#c6c2b8", "#c9c5bb", "#c4c0b6", "#c8c4ba")
PALE_D = ("#b2aea4", "#a8a49a", "#9d998f", "#cfc4ac", "#d8ceb8")

# buildings that get a paved front path (blocks and kindergartens)
PAVED = ("w106700345", "w106700354", "w106700359", "w106700320", "w106700337",
         "w106700358", "w106700293", "w106700315", "w286866126",
         "w23147585", "w356658624", "w23147584", "w106700311")
# houses of the old core: narrower dirt tracks
DIRTY = ("w106700360", "w106700282", "w306185165", "w306185166", "w306181060", "w306181061")

# clothes lines: searched around these centres, drawn only on free ground
LINES = [(5952, 545), (5856, 545), (5926, 417)]
KALINA = (5966, 434)                   # sand box, DG "Kalina" yard (west of the building)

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


def _front_path(m, b, sf, box, r, mat, tint, w, dz, step, patches, maxd=26.0):
    """One worn path: from the wall at the road-facing edge, outward until the
    pavement / carriageway / another building stops it. Returns the outer end."""
    ring = b["ring"]
    cen = np.array(Polygon(ring).centroid.coords[0])
    es = [e for e in b["edges"] if e["party"] < .5 and e.get("road") and e["len"] >= 4.0]
    if not es:
        return None
    e = min(es, key=lambda e: e["road_dist"])
    i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    M = np.array([(p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0])
    n = np.array(e["normal"], float)
    ln = float(np.linalg.norm(n))
    if ln < 1e-9:
        return None
    n = n / ln
    if float(np.dot(n, M - cen)) < 0:
        n = -n
    pts = [tuple(M + n * 0.4)]
    d = 0.4
    while d < maxd:
        d += 1.0
        x, y = M + n * d
        if not (box.bounds[0] + .5 <= x <= box.bounds[2] - .5 and box.bounds[1] + .5 <= y <= box.bounds[3] - .5):
            break
        c = _cls(sf, x, y)
        if c == "building":
            break
        pts.append((float(x), float(y)))
        if c in ("pavement", "carriageway", "path_paved", "parking", "steps") or (c is None and d > 6.0):
            break
    if len(pts) < 2:
        return None
    _ribbon(m, pts, w, mat, tint, dz, step, r, patches)
    return pts[-1]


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


def _sand_box(m, x, y):
    """3 x 2 m sand box with a low wooden frame, in a kindergarten yard."""
    g = ground(x, y)
    w, d = 3.0, 2.0
    ring = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    m.polygon("sand", ring, g + 0.04)
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        m.tube("wood", [(*p, g + 0.14), (*q, g + 0.14)], 0.07, 4, "#8d7452")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    sf = _sf(cell)
    box = cell_box(cell).buffer(-0.5)
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    by_id = {b["id"]: b for b in D.buildings if b["cell"] == cell}
    for bid in PAVED:
        b = by_id.get(bid)
        if b:
            _front_path(m, b, sf, box, r, "paving_slab", r.choice(PALE), PATH_W, PAVE_Z, step, fine,
                        maxd=20.0 if (b.get("levels") or 0) >= 6 else 14.0)
    for bid in DIRTY:
        b = by_id.get(bid)
        if b:
            _front_path(m, b, sf, box, r, "gravel", "#c3b9a3", 1.5, DIRT_Z, step, fine, maxd=12.0)
    if fine:
        for (cx, cy) in LINES:
            p0 = _find_free(sf, box, cx, cy, gap=0.5)
            if not p0:
                continue
            # second pole 5-6 m away, same free ground, roughly E-W
            best = None
            for a in np.arange(0.0, 2 * math.pi, math.pi / 12):
                p1 = (p0[0] + 5.5 * math.cos(a), p0[1] + 5.5 * math.sin(a))
                if _free(sf, box, *p1, gap=0.5) and \
                   all(_free(sf, box, p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, gap=0.5)
                       for t in (0.25, 0.5, 0.75)):
                    best = p1
                    break
            if best:
                _clothesline(m, p0, best, r)
        k = _find_free(sf, box, KALINA[0], KALINA[1], rad=10, gap=0.8)
        if k:
            _sand_box(m, k[0], k[1])


# ---------------------------------------------------------------- place
def place(cell):
    sf = _sf(cell)
    box = cell_box(cell).buffer(-1.0)
    r = rng(cell, "place")
    by_id = {b["id"]: b for b in D.buildings if b["cell"] == cell}
    ends = []
    for bid in PAVED:                                    # same rays as build(): find the outer ends
        b = by_id.get(bid)
        if b:
            ends.append(_ray_end(b, sf, box))
    spots = []
    for e in ends:
        if not e:
            continue
        # bin and sometimes a bench right by the path end, on free ground beside it
        for ang in (0, 90, 180, 270, 45, 135, 225, 315):
            x = e[0] + 2.2 * math.cos(math.radians(ang))
            y = e[1] + 2.2 * math.sin(math.radians(ang))
            if _free(sf, box, x, y, gap=0.6):
                spots.append(("furniture/bin_steel", x, y, ang + 180))
                break
    spots += [
        ("furniture/bench_iron", 5838.0, 573.0),          # tree row by the west footway
        ("furniture/bench", 5834.5, 563.0),
        ("furniture/bench_iron", 5833.0, 545.0),          # by the parking
    ]
    out = []
    for s in spots:
        n, x, y = s[0], s[1], s[2]
        rot = s[3] if len(s) > 3 else r.uniform(0, 360)
        if not _free(sf, box, x, y, gap=0.4):
            continue
        out.append((n, x, y, ground(x, y) + 0.06, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()))
    # waste container group: free ground near the bl.24 court
    c = _find_free(sf, box, 5944, 574, rad=12, gap=0.8)
    if c:
        out.append(("furniture/container", c[0], c[1], ground(c[0], c[1]) + 0.06, 65 + r.uniform(-5, 5), 1.0))
        out.append(("furniture/container_green", c[0] + 1.7, c[1] + 0.5, ground(c[0], c[1]) + 0.06, 65 + r.uniform(-5, 5), 1.0))
    return iter(out)


def _ray_end(b, sf, box, maxd=20.0):
    """The outer end of the front path of b (same walk as _front_path, no geometry)."""
    ring = b["ring"]
    cen = np.array(Polygon(ring).centroid.coords[0])
    es = [e for e in b["edges"] if e["party"] < .5 and e.get("road") and e["len"] >= 4.0]
    if not es:
        return None
    e = min(es, key=lambda e: e["road_dist"])
    i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    M = np.array([(p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0])
    n = np.array(e["normal"], float)
    ln = float(np.linalg.norm(n))
    if ln < 1e-9:
        return None
    n = n / ln
    if float(np.dot(n, M - cen)) < 0:
        n = -n
    d = 0.4
    while d < maxd:
        d += 1.0
        x, y = M + n * d
        if not (box.bounds[0] + .5 <= x <= box.bounds[2] - .5 and box.bounds[1] + .5 <= y <= box.bounds[3] - .5):
            return None
        c = _cls(sf, x, y)
        if c == "building":
            return None
        if c in ("pavement", "carriageway", "path_paved", "parking", "steps") or (c is None and d > 6.0):
            return float(x), float(y)
    return None