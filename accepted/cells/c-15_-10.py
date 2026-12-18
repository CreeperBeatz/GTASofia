"""Cell c-15_-10 (bend of 719-та where Синята скала branches off, Kiliite NE):
villas and two small workshops on the outside of the curve.  The generic ground
leaves empty lawns between the houses, so this file adds what a street here has:
worn gravel drives from the gates to the kerb along the bend, a concrete yard in
front of the workshop (w412190880), dry-grass mottle in the front yards, clothes
lines under the street trees and a bench by the 719-та x Синята скала corner.
Nothing stands in a lane or inside a building; heights come from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng
from ks import roads as R

UNPAVE_Z = 0.10          # worn dirt drive above the 0.06 grass, below the 0.13 pavement
PAVE_Z = 0.13
APRON_Z = 0.10
YARD_Z = 0.08            # dry-grass / soil mottle in the yard
GRAVEL = "#c3b9a3"
GRAVEL_DARK = ("#b0a48e", "#a89c86", "#9d9280")
DIRT = ("#b7a98f", "#ab9d84")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")

# concrete workshop yard in front of w412190880 (east side, towards the road corner)
APRONS = [
    (-4785.2, -3474.6, -4779.2, -3460.4),
]
# buildings that already have an apron / sit right on the kerb: no drive needed
SKIP = {"w412190853"}
# worn gravel connectors from the northern houses to the forest footway
CONNECTORS = [
    # w412198594 west facade -> footway
    ([(-4713.4, -3534.0), (-4718.0, -3534.2), (-4723.2, -3534.0)], 1.6),
    # w412198586 east facade -> footway
    ([(-4731.6, -3537.0), (-4727.5, -3536.2), (-4723.8, -3535.4)], 1.6),
]

_HS = None
_ROADS = None


def _cache(cell):
    global _HS, _ROADS
    if _HS is None:
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(60)
        _HS = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
        ls = [(r, LineString([p[:2] for p in r["pts"]])) for r in R.drivable()
              if not r["tunnel"] and not r["bridge"] and LineString([p[:2] for p in r["pts"]]).intersects(near)]
        _ROADS = [(r, L, L.buffer(r["width"] / 2, cap_style=2)) for r, L in ls]
        shapely.prepare(_HS)


def _free(x, y, pad=0.0):
    p = Point(x, y)
    if _HS.contains(p):
        return False
    for _, _, lane in _ROADS:
        if lane.buffer(pad).contains(p):
            return False
    return True


def _nearest_road(poly):
    """(distance, road record, LineString, nearest point on the line)."""
    best = None
    for r, L, _ in _ROADS:
        d = L.distance(poly)
        if best is None or d < best[0]:
            best = (d, r, L, L.interpolate(L.project(poly.centroid)))
    return best


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.3:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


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
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.02, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (bot0[0] + (top1[0] - top0[0]), bot0[1] + (top1[1] - top0[1]), top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _gate_posts(m, p, u, r):
    """Two concrete posts flanking a gate at the kerb end of a drive."""
    for s in (-1, 1):
        x, y = p[0] + u[1] * s * 1.1, p[1] - u[0] * s * 1.1
        gz = ground(x, y)
        m.box("concrete", (x, y, gz + 0.5), (0.24, 0.24, 1.15), math.degrees(math.atan2(u[1], u[0])), r.choice(("#a9a59b", "#b3aea2")))


def _driveways(m, cell, lod, r):
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for b in D.buildings:
        if b["cell"] != cell or b["kind"] not in ("house", "apartments", "yes", "industrial"):
            continue
        if b["id"] in SKIP:
            continue
        poly = b.poly()
        hit = _nearest_road(poly)
        if not hit or hit[0] > 30:
            continue
        d, rec, L, q = hit
        c = np.array(poly.centroid.coords[0])
        q = np.array([q.x, q.y])
        v = c - q
        n = np.linalg.norm(v)
        if n < 1e-6:
            continue
        u = v / n                                   # from road towards the house
        end = q + u * (rec["width"] / 2 + 1.0)      # stop under the pavement edge
        # the facade edge nearest the road, its outward midpoint
        Rr = list(poly.exterior.coords)[:-1]
        best, bi = 1e9, 0
        for i in range(len(Rr)):
            a, bb = np.array(Rr[i]), np.array(Rr[(i + 1) % len(Rr)])
            mid = (a + bb) / 2
            dd = np.linalg.norm(mid - q)
            if dd < best:
                best, bi = dd, i
        a, bb = np.array(Rr[bi]), np.array(Rr[(bi + 1) % len(Rr)])
        e = (bb - a) / np.linalg.norm(bb - a)
        nrm = np.array([e[1], -e[0]])               # ring is CCW: right of travel is outwards
        if np.dot(nrm, u) < 0:
            nrm = -nrm
        start = (a + bb) / 2 + nrm * 0.4
        mid = (start + end) / 2 + np.array([-u[1], u[0]]) * r.uniform(-1.2, 1.2)
        pts = [tuple(start), tuple(mid), tuple(end)]
        line = LineString(pts)
        for _ in range(3):                          # keep the drive out of a neighbour
            cut = line.difference(_HS)
            if cut.is_empty:
                break
            parts = [g for g in getattr(cut, "geoms", [cut]) if g.length > 2]
            if not parts:
                break
            line = max(parts, key=lambda g: g.length)
            if line.length < 3:
                line = None
                break
        if not line:
            continue
        PT = lambda p: (float(p[0]), float(p[1]))
        pts = [PT(line.coords[0])] + [PT(line.interpolate(t * line.length).coords[0]) for t in (0.4, 0.75)] + [PT(line.coords[-1])]
        _ribbon(m, pts, r.uniform(1.5, 2.0), "gravel", GRAVEL, UNPAVE_Z, step, r, fine, GRAVEL_DARK + DIRT)
        if fine:
            _gate_posts(m, tuple(line.coords[-1]), u, r)
            for _ in range(2):                      # worn yard mottle beside the drive
                p = line.interpolate(r.uniform(0.3, 0.9))
                side = np.array([-u[1], u[0]]) * r.choice((-1, 1)) * r.uniform(2.5, 6.0)
                cx, cy = p.x + side[0], p.y + side[1]
                if not _free(cx, cy, 1.0):
                    continue
                s = r.uniform(2.0, 4.5)
                g = Point(cx, cy).buffer(s, resolution=8)
                m.drape("grass_dry", g, YARD_Z, 4, r.choice(("#bfc3b2", "#aeb3a2")))
                if r.random() < 0.4:
                    m.drape("soil", Point(cx, cy).buffer(s * 0.35, resolution=6), YARD_Z + 0.02, 2, r.choice(("#a0b8cc", "#94aac0")))


def build(cell, m, lod):
    if lod > 1:
        return
    _cache(cell)
    r = rng(cell, "villas")
    _driveways(m, cell, lod, r)
    step = 4 if lod == 0 else 16
    for pts, w in CONNECTORS:
        _ribbon(m, pts, w, "gravel", GRAVEL, UNPAVE_Z, step, r, lod == 0, GRAVEL_DARK + DIRT)
    # workshop yard in front of w412190880
    for x0, y0, x1, y1 in APRONS:
        g = shapely.box(x0, y0, x1, y1)
        m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
        if lod == 0:
            for _ in range(3):
                cx = r.uniform(x0 + 0.4, x1 - 0.4)
                cy = r.uniform(y0 + 0.4, y1 - 0.4)
                s = r.uniform(0.3, 0.9)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
    if lod == 0:
        # clothes lines in the front yards, strung from a street tree towards the kerb
        trees = [t for t in D.points.get("tree", []) if t["cell"] == cell]
        r.shuffle(trees)
        used = []
        for t in trees:
            if len(used) >= 5:
                break
            x, y = t["x"], t["y"]
            hit = _nearest_road(Polygon([(x - 1, y - 1), (x + 1, y - 1), (x + 1, y + 1), (x - 1, y + 1)]))
            if not hit or hit[0] > 26:
                continue
            q = hit[3]
            v = np.array([q.x - x, q.y - y])
            n = np.linalg.norm(v)
            reach = n - hit[1]["width"] / 2 - 1.2       # stop well before the kerb
            if reach < 2.5:
                continue
            u = v / n
            p0 = (x + u[0] * 1.0, y + u[1] * 1.0)
            p1 = (x + u[0] * min(5.5, reach), y + u[1] * min(5.5, reach))
            if not (_free(*p0, 0.5) and _free(*p1, 0.5)):
                continue
            if any(math.hypot(p0[0] - a, p0[1] - b) < 14 for a, b in used):
                continue
            used.append(p0)
            _clothesline(m, p0, p1, r)


def place(cell):
    _cache(cell)
    r = rng(cell, "place")
    out = []

    def near_tree(sx, sy, rad):
        ts = [t for t in D.points.get("tree", []) if t["cell"] == cell]
        ts.sort(key=lambda t: (t["x"] - sx) ** 2 + (t["y"] - sy) ** 2)
        for t in ts:
            if math.hypot(t["x"] - sx, t["y"] - sy) > rad:
                return None
            return t
        return None

    # bench and bin by the 719-та x Синята скала corner, under the trees
    t = near_tree(-4771, -3474, 12)
    if t:
        x, y = t["x"], t["y"]
        hit = _nearest_road(Polygon([(x - 1, y - 1), (x + 1, y - 1), (x + 1, y + 1), (x - 1, y + 1)]))
        if hit and hit[0] < 20:
            q = hit[3]
            v = np.array([q.x - x, q.y - y])
            n = np.linalg.norm(v)
            bx, by = x + v[0] / n * 1.6, y + v[1] / n * 1.6
            if _free(bx, by, 0.8):
                out.append(("furniture/bench_iron", bx, by, ground(bx, by) + 0.02,
                            math.degrees(math.atan2(v[1], v[0])) + r.uniform(-8, 8), 0.95 + 0.1 * r.random()))
            sx, sy = x + v[0] / n * 3.0, y + v[1] / n * 3.0
            if _free(sx, sy, 0.8):
                out.append(("furniture/bin_steel", sx, sy, ground(sx, sy), r.uniform(0, 360), 1.0))
    # a picnic table by the forest path between the two northern houses
    t = near_tree(-4716, -3549, 8)
    if t:
        px, py = t["x"] - 1.5, t["y"] - 2.0
        if _free(px, py, 1.0):
            out.append(("furniture/picnic_table", px, py, ground(px, py), r.uniform(0, 360), 1.0))
    return out