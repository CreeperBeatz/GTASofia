"""c56_-21, Gorublyane South: villa quarter of small houses, sheds and garages
along two curved residential streets (Младен Карадашев, Витоша).

What the shared modules leave empty here, this file fills:
  * worn earth footpaths / driveways from the street to every house and garage,
    ending in a closed gate at the garden fence line
  * clothes lines in the side yards (posts, wire, a sheet or two of laundry)
  * shrubs and fruit trees in the gardens, a few cars parked by the garages,
    waste containers where the garage rows are
Sizes in metres; everything follows ground(x, y); nothing in traffic lanes.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R
from ks.build import arch_of

CELL = "c56_-21"
BOX = SBox(9400.0, -5800.0, 9600.0, -5600.0)          # the cell, metres
PATH_W = 1.8                                          # worn path width
PATH_DZ = 0.10                                        # above terrain, over the 0.06 yard grass
POST_H = 2.3
GATE_H = 1.25                                         # gate leaf height at the path ends
CLOTH = ["#d8d4c6", "#b8c4cc", "#c9c0b0", "#aeb6a0"]  # laundry: white, pale blue, beige, grey-green

_cache = {}


def _parts(g):
    """Leaf geometries of whatever shapely returned."""
    if g is None or g.is_empty: return []
    if hasattr(g, "geoms"):
        out = []
        for q in g.geoms: out += _parts(q)
        return out
    return [g]


def _static(cell):
    """Roads, the union of all building footprints, the surfaces and the garden-fence
    segments barriers.py will build (each with its owning yard), once per cell."""
    if cell in _cache: return _cache[cell]
    roads = [r for r in D.in_cell("roads", cell) if r.get("kind") in ("residential", "service", "unclassified", "track")]
    lines = [(LineString(r["pts"]), r.get("width") or 6.0, r.get("kind")) for r in roads]
    bs = [b for b in D.buildings if b.cell == cell]
    union = shapely.union_all([b.poly() for b in bs])
    S = surfaces(cell)
    # mirror ground/barriers._gardens: a fence along the yard boundaries within 0.9 m of the pavement
    fence_segs = []
    pav, yards = S.get("pavement"), S.get("yard")
    if pav is not None and yards is not None:
        houses = [b for b in bs if arch_of(b) == "house"]
        hp = [Polygon(b.ring) for b in houses]
        pb = pav.buffer(0.9)
        ygeoms = yards.geoms if hasattr(yards, "geoms") else [yards]
        for y in ygeoms:
            if y.geom_type != "Polygon" or y.area < 60: continue
            if not any(y.distance(h) < 14 for h in hp): continue
            bds = y.boundary
            for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
                if bl.geom_type != "LineString": continue
                cs = list(bl.coords)
                for p, q in zip(cs[:-1], cs[1:]):
                    if LineString([p, q]).intersection(pb).length > 1.0:
                        fence_segs.append((LineString([p, q]), y))
    _cache[cell] = (lines, union, S, bs, fence_segs)
    return _cache[cell]


def _near_street(poly, lines):
    """Nearest road: (point on centre line, point on outline, width, distance)."""
    best = None
    for line, w, _k in lines:
        d = line.distance(poly)
        if best is None or d < best[3]:
            a, b = nearest_points(line, poly)
            best = (a, b, w, d)
    return best


def _yard_point(r, poly, lines, radius=(5.0, 11.0), union=None):
    """A free spot in the side/rear garden: outside every house, off the street, on the cell."""
    cx, cy = poly.centroid.x, poly.centroid.y
    for k in range(8):
        ang = math.radians(22.5 * k + r.uniform(-8, 8))
        for rad in np.linspace(radius[0], radius[1], 4):
            x, y = cx + rad * math.cos(ang), cy + rad * math.sin(ang)
            p = Point(x, y)
            if not BOX.buffer(-2.0).contains(p): continue
            if union is not None and union.buffer(1.2).contains(p): continue
            if any(line.distance(p) < 5.5 for line, _w, _k in lines): continue
            if R.in_lane(x, y, 1.0): continue
            dz = [ground(x + dx, y + dy) - ground(x, y) for dx, dy in ((1.5, 0), (0, 1.5))]
            if max(abs(z) for z in dz) > 0.5: continue
            return x, y
    return None


def _gate(m, x, y, ang, r, union):
    """One closed gate across a path end at the garden fence: two posts, boards or bars.
    Skipped silently when a post would stand inside a building."""
    c, s = math.cos(ang), math.sin(ang)
    px, py = -s, c                                       # across the path
    hw = PATH_W / 2 + 0.14
    posts = [(x + px * sgn * hw, y + py * sgn * hw) for sgn in (-1.0, 1.0)]
    leaf = [(x + px * sgn * (PATH_W + 0.1) / 2, y + py * sgn * (PATH_W + 0.1) / 2) for sgn in (-1.0, 1.0)]
    ub = union.buffer(0.15)
    if any(ub.contains(Point(q)) for q in [(x, y)] + posts + leaf) \
       or any(not BOX.contains(Point(q)) for q in posts + leaf + [(x, y)]):
        return
    zg = ground(x, y)
    for (xx, yy) in posts:
        m.box("concrete", (xx, yy, ground(xx, yy) + GATE_H / 2 + 0.05), (0.13, 0.13, GATE_H + 0.3),
              math.degrees(ang), "#b2aea5", bottom=False)
    wood = r.random() < 0.5
    mat = "wood" if wood else "metal"
    col = r.choice(("#98826a", "#8b765e")) if wood else r.choice(("#4d545a", "#42484d"))
    span, h = PATH_W + 0.1, GATE_H
    def ds(u0, u1, z0, z1):
        A = (x + px * u0, y + py * u0, zg + z0); B = (x + px * u1, y + py * u1, zg + z0)
        C = (x + px * u1, y + py * u1, zg + z1); D = (x + px * u0, y + py * u0, zg + z1)
        m.quad(mat, A, B, C, D, col)
        m.quad(mat, D, C, B, A, col)
    if wood:
        for k in range(5):                                # five boards, small gaps
            ds(-span / 2 + span * k / 5 + 0.015, -span / 2 + span * (k + 1) / 5 - 0.015, 0.06, h)
    else:
        ds(-span / 2, span / 2, 0.10, 0.18)               # bottom rail
        ds(-span / 2, span / 2, h - 0.08, h)              # top rail
        for k in range(1, 5):
            u = -span / 2 + span * k / 5
            ds(u - 0.02, u + 0.02, 0.18, h - 0.08)        # bars


def build(cell, m, lod):
    lines, union, S, bs, fsegs = _static(cell)
    r = rng(cell, "paths")
    # ---- worn paths and driveways from the street edge to house and garage fronts
    step = 2.0 if lod == 0 else 8.0
    gates = []                                          # (x, y, angle, rng) at the fence line
    for b in bs:
        if b.kind == "warehouse": continue
        if b.kind == "shed" and b.area < 40: continue            # tiny sheds get no path
        near = _near_street(b.poly(), lines)
        if near is None or near[3] > 40.0: continue
        a, ptp, w, _d = near                                     # centre line point, outline point, width
        ux, uy = a.x - ptp.x, a.y - ptp.y
        n = math.hypot(ux, uy)
        if n < 1e-6: continue
        ux, uy = ux / n, uy / n
        poly = b.poly()
        s = Point(ptp.x + ux * 0.6, ptp.y + uy * 0.6)
        seg = LineString([(s.x, s.y), (a.x + ux * 2.0, a.y + uy * 2.0)])
        other = union.difference(poly.buffer(0.3))               # a path may not cut through houses
        blk = seg.intersection(other.buffer(0.3))
        if getattr(blk, "length", 0) > 0.6: continue
        hits = []                                                # this house's own garden fence across the way
        t_cap = max(0.0, n - 0.6 - w / 2 + 0.3)
        for ls, y in fsegs:
            if not y.intersects(poly.buffer(0.5)): continue
            for q in _parts(seg.intersection(ls)):
                t = seg.project(q.centroid)
                if 0.3 < t <= t_cap: hits.append(t)
        if hits:
            e = seg.interpolate(min(hits) - 0.15)                 # stop at the fence, clear of its base
        else:
            e = Point(a.x - ux * (w / 2 - 0.6), a.y - uy * (w / 2 - 0.6))   # no fence: run to the kerb
        g = LineString([(s.x, s.y), (e.x, e.y)]).buffer(PATH_W / 2)
        g = g.intersection(BOX).difference(union.buffer(0.25)).difference(S.get("carriageway", Polygon()))
        if g.is_empty or g.area < 3: continue
        m.drape("soil", g, PATH_DZ, step, r.choice(["#f0ece6", "#e6e0d6", "#ded8cc"]))
        if hits: gates.append((e.x, e.y, math.atan2(uy, ux), rng(b.id, "gate")))
    if lod: return
    # ---- closed gates in the garden fences where the paths end
    for (gx, gy, ang, rg) in gates:
        _gate(m, gx, gy, ang, rg, union)
    # ---- clothes lines in the side yards
    for b in bs:
        if b.kind not in ("house", "yes", "apartments", "shed"): continue
        rr = rng(b.id, "line")
        if rr.random() > 0.30: continue
        poly = b.poly()
        spot = _yard_point(rr, poly, lines, radius=(4.5, 9.0), union=union)
        if spot is None: continue
        x, y = spot
        ang = rr.uniform(0, math.pi)
        dx, dy = math.cos(ang), math.sin(ang)
        x1, y1 = x - dx * 1.4, y - dy * 1.4
        x2, y2 = x + dx * 1.4, y + dy * 1.4
        if any(union.buffer(0.8).contains(Point(q)) for q in ((x1, y1), (x2, y2), (x, y))): continue
        z1, z2 = ground(x1, y1), ground(x2, y2)
        for (px, py, pz) in ((x1, y1, z1), (x2, y2, z2)):
            m.box("wood", (px, py, pz + POST_H / 2 - 0.15), (.09, .09, POST_H + .3), 0, "#8a7a68")
        zm = (z1 + z2) / 2
        m.tube("metal_dark", [(x1, y1, z1 + POST_H), ((x1 + x2) / 2, (y1 + y2) / 2, zm + POST_H - .07), (x2, y2, z2 + POST_H)], .012, 4)
        for k in range(rr.randint(1, 3)):
            t = 0.25 + 0.5 * k / max(1, rr.randint(1, 3)) + rr.uniform(-.08, .08)
            cx, cy = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            cz = zm + POST_H - .05
            wd = rr.uniform(.7, 1.3)
            m.quad("fabric", (cx - dx * wd / 2, cy - dy * wd / 2, cz), (cx + dx * wd / 2, cy + dy * wd / 2, cz),
                   (cx + dx * wd / 2, cy + dy * wd / 2, cz - rr.uniform(.6, .9)), (cx - dx * wd / 2, cy - dy * wd / 2, cz - .7),
                   rr.choice(CLOTH))


def place(cell):
    lines, union, S, bs, _fsegs = _static(cell)
    r = rng(cell, "yard")
    # ---- cars where the garage rows are, on the yard side of the street
    cars = ["punto", "hatch", "logan", "wagon", "suzuki", "compact", "hatch5", "vaz"]
    pav = S.get("pavement")
    for i, b in enumerate([b for b in bs if b.kind in ("garage", "garages") or (b.kind == "warehouse")]):
        near = _near_street(b.poly(), lines)
        if near is None: continue
        a, ptp, w, d = near
        cx, cy = b.poly().centroid.x, b.poly().centroid.y
        ux, uy = a.x - cx, a.y - cy
        n = math.hypot(ux, uy)
        if n < 1e-6: continue
        ux, uy = ux / n, uy / n
        rad = math.hypot(*b.box) / 2 + 3.0
        bx, by = cx + ux * rad, cy + uy * rad                 # in front of the garage, on the drive
        px, py = -uy, ux
        for sgn in (1.0, -1.0):                               # ... but parked beside it, not across it
            x, y = bx + px * sgn * 1.9, by + py * sgn * 1.9
            if not BOX.contains(Point(x, y)) or R.in_lane(x, y, 1.0): continue
            if union.buffer(0.5).contains(Point(x, y)): continue
            if pav is not None and pav.contains(Point(x, y)): continue
            ang = math.degrees(math.atan2(uy, ux)) + 90
            yield "vehicles/" + cars[(i * 3) % len(cars)], x, y, ground(x, y) + PATH_DZ, ang, 1.0
            break
    # ---- waste containers by two of the garage rows
    for b in [b for b in bs if b.kind in ("garage", "garages")][:2]:
        near = _near_street(b.poly(), lines)
        if near is None: continue
        a, _ptp, _w, _d = near
        cx, cy = b.poly().centroid.x, b.poly().centroid.y
        ux, uy = a.x - cx, a.y - cy
        n = math.hypot(ux, uy) or 1.0
        x, y = cx - uy / n * 3.0, cy + ux / n * 3.0
        if BOX.contains(Point(x, y)) and not union.buffer(0.5).contains(Point(x, y)) and not R.in_lane(x, y, 1.0):
            yield "furniture/container_green", x, y, ground(x, y) + PATH_DZ, r.uniform(0, 180), 1.0
    # ---- shrubs and fruit trees in the gardens
    for b in bs:
        if b.kind not in ("house", "yes", "apartments"): continue
        rr = rng(b.id, "garden")
        if rr.random() > 0.5: continue
        spot = _yard_point(rr, b.poly(), lines, radius=(4.0, 12.0), union=union)
        if spot is None: continue
        x, y = spot
        if rr.random() < 0.3:
            yield "trees/fruit", x, y, ground(x, y) + 0.06, rr.uniform(0, 360), rr.uniform(.6, .8)
        else:
            yield "trees/shrub", x, y, ground(x, y) + 0.06, rr.uniform(0, 360), rr.uniform(.7, 1.2)