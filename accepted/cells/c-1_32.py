"""Cell c-1_32 (Lyulin 9, block 982) - the ground between the buildings.

What the shared modules leave empty here: the courtyard in front of block 982 and
the path people really take to the playground and the car park, the fenced yard of
kindergarten DG 139 with its gates and worn path, the car wash on the north edge,
benches under the trees, clothes lines in the old village-house gardens and a
transformer cabinet by the block. All of it on grass / yard, never in a lane.

lod 0 only: a few thousand triangles; lod >= 1 returns nothing.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-1_32"
ALLOW = ("grass", "yard", "bare")          # worn paths, fences and benches stand here
PATH_DZ = 0.10          # the terrain's own yard patches stand at +8 cm, so worn ground must clear them
FENCE_H = 1.15
KDG = "w310699291"
GRAVEL_TINTS = ("#dcd8d0", "#c8c4bc", "#b8b4ac")   # the same worn tones gen/ground/paths.py uses


class _Site:
    """Cell ground the owner's geometry may stand on."""

    def __init__(self, cell):
        self.b = sbox(*cell_box(cell).bounds)
        sf = surfaces(cell)
        self.allow = shapely.union_all([g for k, g in sf.items() if k in ALLOW])
        shapely.prepare(self.allow)
        shapely.prepare(self.b)

    def ok(self, x, y, margin=.3):
        if not self.b.contains(Point(x, y)) or not self.allow.contains(Point(x, y)):
            return False
        return not R.in_lane(x, y, margin)

    def on(self, g):
        """Clip a geometry to the cell and to the open ground."""
        g = shapely.intersection(g, self.b)
        return shapely.intersection(g, self.allow)


def _path(m, site, pts, w=2.0):
    g = site.on(LineString(pts).buffer(w / 2, cap_style=2, join_style=2))
    if g.is_empty or g.area < 2:
        return
    r = rng(pts[0][0], pts[0][1], "path")
    for q in (g.geoms if g.geom_type.startswith("Multi") else [g]):
        if q.geom_type == "Polygon" and q.area > 2:
            m.drape("gravel", q, PATH_DZ, 2.0, r.choice(GRAVEL_TINTS))


def _fence(m, ring, gates, h=FENCE_H, step=3.0):
    """Wire fence: a post every ~3 m, two rails; gaps at the gates."""
    pts = [tuple(c) for c in ring.coords]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    posts = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        posts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    for p, q in zip(posts, posts[1:]):
        if any(math.dist(p, g) < 2.4 or math.dist(q, g) < 2.4 for g in gates):
            continue
        zp, zq = ground(*p), ground(*q)
        m.tube("metal_dark", [(p[0], p[1], zp), (p[0], p[1], zp + h)], .03, 5)
        for zz in (h - .12, .72):
            m.tube("metal_dark", [(p[0], p[1], zp + zz), (q[0], q[1], zq + zz)], .012, 4)


def _clothes(m, site, x, y, rot, L=5.0, h=2.2):
    """Two steel posts and a wire between them, a sheet or two on it."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ax, ay, bx, by = x, y, x + c * L, y + s * L
    if not all(site.ok(ax + (bx - ax) * t, ay + (by - ay) * t, .4) for t in (0, .25, .5, .75, 1)):
        return
    for px, py in ((ax, ay), (bx, by)):
        m.tube("metal", [(px, py, ground(px, py)), (px, py, ground(px, py) + h)], .035, 5)
    za, zb = ground(ax, ay) + h, ground(bx, by) + h
    m.tube("metal_dark", [(ax, ay, za), (bx, by, zb)], .008, 4)
    r = rng(x, y, "cloth")
    for t in (.3, .55):
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        pz = za + (zb - za) * t
        w = .9 + r.random() * .5
        m.quad("fabric", (px - c * w / 2, py - s * w / 2, pz), (px + c * w / 2, py + s * w / 2, pz),
               (px + c * w / 2, py + s * w / 2, pz - 1.1), (px - c * w / 2, py - s * w / 2, pz - 1.1),
               r.choice(["#c8c2b4", "#a8b0b8", "#b9a898"]))


def _tp(m, x, y, rot=0):
    """Transformer cabinet: a grey-green box with a door, on a concrete pad."""
    z = ground(x, y)
    m.drape("concrete", sbox(x - 1.6, y - 1.2, x + 1.6, y + 1.2), .10, 2.0)
    m.box("metal", (x, y, z + 1.15), (2.0, 1.2, 2.2), rot, "#8f9791")
    m.box("metal_dark", (x, y, z + 1.05), (1.5, 1.26, 1.7), rot, "#7c847e")


def _bench_spots(site):
    """Benches under trees beside the places people sit: playground, car park, kindergarten gate."""
    anchors = [(-1834, 4849, 34), (-1888, 4887, 26), (-1915, 4890, 22), (-1860, 4977, 26)]
    out, r = [], rng(CELL, "bench")
    for ax, ay, rad in anchors:
        ts = [p for p in D.points["tree"] if p.get("cell") == CELL and math.dist((p["x"], p["y"]), (ax, ay)) < rad]
        for p in ts:
            if len(out) >= 6:
                break
            d = math.dist((p["x"], p["y"]), (ax, ay)) or 1
            bx, by = p["x"] + (ax - p["x"]) / d * 2.4, p["y"] + (ay - p["y"]) / d * 2.4
            if not site.ok(bx, by, .5) or any(math.dist((bx, by), o[:2]) < 6 for o in out):
                continue
            out.append((bx, by, math.degrees(math.atan2(ay - by, ax - bx)), r.random() < .4))
    return out


def build(cell, m, lod):
    if lod > 0:
        return
    site = _Site(cell)

    # ---- worn paths: block 982 -> playground and -> car park, kindergarten gate -> car park
    _path(m, site, [(-1828, 4816), (-1831, 4832), (-1833, 4843)])
    _path(m, site, [(-1841, 4818), (-1850, 4831), (-1858, 4845)])
    kdg = [a for a in D.in_cell("areas", CELL) if a["kind"] == "amenity=kindergarten"]
    if kdg:
        ring = Polygon(kdg[0]["ring"], kdg[0].get("holes") or ()).exterior
        g1 = ring.interpolate(ring.project(Point(-1895, 4885)))
        g2 = ring.interpolate(ring.project(Point(-1920, 4983)))
        _fence(m, ring, [(g1.x, g1.y), (g2.x, g2.y)])
        _path(m, site, [(g1.x, g1.y), (-1905, 4888), (-1915, 4890)], 2.2)
        _path(m, site, [(g2.x, g2.y), (-1918, 4975), (-1915, 4960)], 1.8)

    # ---- car wash on the north edge: pale canopy on four posts + operator booth
    cw = [a for a in D.in_cell("areas", CELL) if a["kind"] == "amenity=car_wash"]
    if cw:
        # the canopy goes on the free ground of the plot, not on the houses standing in it;
        # the plot is a rotated diamond, so a centroid is no use - scan for a box that fits
        ring = Polygon(cw[0]["ring"], cw[0].get("holes") or ())
        free = ring.difference(shapely.union_all(
            [D.by_id[b["id"]].poly() for b in D.in_cell("buildings", CELL)]))
        shapely.prepare(free)
        want = ring.representative_point()
        cx = cy = None
        for w, h in ((11.0, 8.0), (9.0, 7.0), (7.0, 6.0), (5.0, 4.0)):
            best = None
            x0, y0, x1, y1 = ring.bounds
            for gx in range(int(x0), int(x1) + 1):
                for gy in range(int(y0), int(y1) + 1):
                    if free.contains(sbox(gx - w / 2, gy - h / 2, gx + w / 2, gy + h / 2)):
                        d = math.dist((gx, gy), (want.x, want.y))
                        if best is None or d < best[0]:
                            best = (d, gx, gy, w, h)
            if best:
                _, cx, cy, cw_, ch_ = best
                break
        if cx is not None:
            z = ground(cx, cy)
            m.drape("concrete", sbox(cx - cw_ / 2, cy - ch_ / 2, cx + cw_ / 2, cy + ch_ / 2), .10, 2.0)
            for dx, dy in ((-cw_ / 2 + 2.1, -ch_ / 2 + 1.8), (cw_ / 2 - 2.1, -ch_ / 2 + 1.8),
                           (-cw_ / 2 + 2.1, ch_ / 2 - 1.8), (cw_ / 2 - 2.1, ch_ / 2 - 1.8)):
                m.tube("metal_dark", [(cx + dx, cy + dy, z), (cx + dx, cy + dy, z + 3.0)], .09, 6)
            m.box("metal", (cx, cy, z + 3.1), (cw_ - 2.6, ch_ - 2.4, .22), 0, "#c3c7c8")
            booth = sbox(cx - 4.9, cy + 1.5, cx - 2.3, cy + 3.7)
            if free.contains(booth):
                m.box("plaster", (cx - 3.6, cy + 2.6, z + 1.25), (2.6, 2.2, 2.5), 0, "#d6c8ad")

    # ---- transformer cabinet by the block, clothes lines in the village-house gardens
    if site.ok(-1845, 4826):
        _tp(m, -1845, 4826, 35)
    for hx, hy, rot in ((-1914, 4843, 20), (-1911, 4952, 15), (-1876, 4976, 10)):
        if site.ok(hx, hy, .5):
            _clothes(m, site, hx, hy, rot)


def place(cell):
    site = _Site(cell)
    for x, y, rot, bin_ in _bench_spots(site):
        yield "furniture/bench", x, y, ground(x, y) + .06, rot, 1.0
        if bin_:
            yield "furniture/bin_steel", x + 1.3 * math.cos(math.radians(rot + 90)), y + 1.3 * math.sin(math.radians(rot + 90)), ground(x, y) + .06, 0, 1.0
