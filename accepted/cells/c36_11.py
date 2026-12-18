"""Hand-made details for c36_11 (Гео Милев – север, west of the tram cut):
the diamond park between бл. 266А and Хемус 19 gets worn footpaths and a sand
playground; the two OSM playground POINTS (no leisure=playground area exists,
so props/furniture places nothing there) get their beds here and their
swings/slides in place(); a few benches sit under the park trees and by the
Кирков memorial. Everything is data-driven where the map has a record.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SAND_TINTS = ("#e4e7e6", "#dae0df", "#d1d8d7")
SOIL = "#b7a98e"                       # worn dirt over grass: light warm tint, only darkens
PATH_W = 2.2                           # worn footpath width, m
PLAY_DZ = .06


def _cellpoly(cell):
    return cell_box(cell)


def _buildings():
    out = []
    for b in D.buildings:
        if b.get("cell") == "c36_11":
            try: out.append(Polygon(b["ring"]))
            except Exception: pass
    return unary_union(out) if out else None


def _free(poly, bld, cb):
    """Clip a candidate patch: inside the cell, not under a building, not in a traffic lane."""
    p = poly.intersection(cb)
    if p.is_empty or p.area < 2: return None
    if not bld.is_empty:
        p = p.difference(bld.buffer(.25))
        if p.is_empty or p.area < 2: return None
    # lanes: sample the centroid area
    c = p.representative_point()
    if R.in_lane(c.x, c.y, margin=.3): return None
    return p


def _path(pts, w, bld, cb, rr):
    """A worn footpath: buffered polyline, gently wanderised, clipped."""
    line = LineString(pts)
    n = max(2, int(line.length / 6))
    pts2 = []
    for i in range(n + 1):
        x, y = line.interpolate(i / n, normalized=True).coords[0]
        if 0 < i < n: x += rr.uniform(-.7, .7); y += rr.uniform(-.7, .7)
        pts2.append((x, y))
    g = LineString(pts2).buffer(w / 2, cap_style=2, join_style=2)
    return _free(g, bld, cb)


def _bed(cx, cy, r, rr, sq=.8):
    """Noisy ellipse playground bed."""
    n = 11; a0 = rr.uniform(0, 2 * math.pi); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + .35 * (rr.random() * 2 - 1))
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a) * sq))
    return Polygon(pts)


def build(cell, m, lod):
    cb = _cellpoly(cell)
    bld = _buildings()
    rr = rng(cell, "cell")
    recs = [r for r in D.in_cell("areas", cell)]

    # ---- the park: two crossing worn footpaths -------------------------------
    park = next((Polygon(r["ring"]) for r in recs if r["kind"] == "leisure=park"), None)
    if park is not None:
        x0, y0, x1, y1 = park.bounds
        # west corner -> middle -> east corner, and south corner -> middle -> north corner
        w = park.intersection(park.envelope)
        paths = [
            [(x0 + 1, (y0 + y1) / 2 - 4), ((x0 + x1) / 2 - 4, (y0 + y1) / 2 - 2), (x1 - 1, y1 - 2)],
            [((x0 + x1) / 2 + 2, y0 + 1), ((x0 + x1) / 2, (y0 + y1) / 2), (x0 + 8, y1 - 1)],
        ]
        for pts in paths:
            g = _path(pts, PATH_W, bld, cb, rr)
            if g is not None: m.drape("soil", g, .02, 4, SOIL)
        # a dirt circle where the paths meet, worn by decades of shortcuts
        c = park.centroid
        g = _free(Point(c.x, c.y).buffer(4.5, quad_segs=10), bld, cb)
        if g is not None: m.drape("soil", g, .025, 4, "#ad9f86")

    # ---- playgrounds from POINTS: sand beds here, equipment in place() -------
    for p in D.points.get("playground", ()):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        bed = _bed(x, y, 5.0, rr, sq=.75)
        g = _free(bed, bld, cb)
        if g is not None:
            m.drape("sand", g, PLAY_DZ, 4, rr.choice(SAND_TINTS))
            if not lod:
                m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .16), (-.05, .16)],
                        list(g.exterior.coords), closed=True,
                        z=lambda xs, ys: ground(xs, ys), caps=False)

    # ---- worn path along the south face of бл. 266А, from the parking --------
    p266 = next((Polygon(r["ring"]) for r in recs if r.get("id") == "w111765996"), None)
    if p266 is None:
        p266 = next((Polygon(b["ring"]) for b in D.buildings if b["id"] == "w111765996"), None)
    if p266 is not None:
        sx, sy = p266.exterior.coords[0]
        # a line ~7 m south of the panel's long south side
        lo, hi = p266.bounds[0] + 6, p266.bounds[2] - 6
        gy = p266.bounds[1] - 7
        g = _path([(lo, gy), ((lo + hi) / 2, gy - 1.5), (hi, gy)], 2.0, bld, cb, rr)
        if g is not None: m.drape("soil", g, .02, 4, SOIL)


def place(cell):
    """Playground sets at the two OSM playground points + benches under the trees."""
    cb = _cellpoly(cell)
    bld = _buildings()
    sf = surfaces(cell)
    pav = unary_union([p for p in (sf.get("pavement"), sf.get("path_paved")) if p is not None and not p.is_empty]) \
        if any(sf.get(k) is not None for k in ("pavement", "path_paved")) else None

    def ok(x, y, gap=.8):
        if not (cb.bounds[0] + 1 <= x <= cb.bounds[2] - 1 and cb.bounds[1] + 1 <= y <= cb.bounds[3] - 1): return False
        pt = Point(x, y)
        if not bld.is_empty and bld.buffer(.3).contains(pt): return False
        if R.in_lane(x, y, margin=.4): return False
        return True

    def zof(x, y, base=0.0):
        z = ground(x, y)
        if pav is not None and not pav.is_empty and pav.buffer(.2).contains(Point(x, y)): z += .13
        else: z += base
        return z

    out = []
    # ---- playground sets -----------------------------------------------------
    for i, p in enumerate(D.points.get("playground", ())):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        rr = rng(x, y, "play")
        a = rr.uniform(0, 2 * math.pi)
        sets = [("swing", 2.6, a), ("slide", 2.6, a + 2.1), ("climbing_frame", 2.4, a + 4.2)]
        if i == 0: sets = sets[:2] + [("seesaw", 2.4, a + 4.2)]     # the small one near бл. 228
        for name, rad, ang in sets:
            px, py = x + rad * math.cos(ang), y + rad * math.sin(ang)
            if not ok(px, py): continue
            out.append((f"furniture/{name}", px, py, zof(px, py, PLAY_DZ), math.degrees(ang) + 180, 1.0))
        # a bench facing the playground, just outside the bed
        bx, by = x + 6.5 * math.cos(a + 3.14), y + 6.5 * math.sin(a + 3.14)
        if ok(bx, by): out.append(("furniture/bench", bx, by, zof(bx, by, .06), math.degrees(a), 1.0))

    # ---- benches under the park trees and by the memorial --------------------
    rr = rng(cell, "benches")
    for (bx, by, rot) in ((5533.5, 660.5, 20), (5546.0, 672.0, 160), (5560.0, 664.0, 250), (5404.6, 689.8, 95)):
        if not ok(bx, by): continue
        out.append(("furniture/bench_iron", bx, by, zof(bx, by, .06), rot, 1.0))
    # a steel bin where the park paths meet
    binx, biny = 5543.0, 656.0
    if ok(binx, biny): out.append(("furniture/bin_steel", binx, biny, zof(binx, biny, .02), 0, 1.0))
    return out