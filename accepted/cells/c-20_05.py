"""Cell c-20_05 - village edge of Gorna banya West: house yards along Две липи and
Биримирска поляна, the grass street Стубело, and the warehouse / shed court by the
track at the west end.

What this adds on top of the map data: worn soil paths from every house to its street,
gravel aprons and drives around the warehouse, the sheds and the small annex, plank
fences across the gaps between the village plots, clothes lines in the yards, small
vegetable plots, the waste-container group the utility court needs, and the street
lamps the empty light_pole list leaves out. Nothing in the traffic lanes, nothing
inside the buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng, cell_box
from ks import roads as R

CELL_ID = "c-20_05"
CB = cell_box(CELL_ID)
UT = {"shed", "garage", "warehouse", "carport", "roof", "construction", "greenhouse",
      "kiosk", "annexe", "abandoned", "static_caravan", "toilets", "guardhouse"}
BPOLY = unary_union([Polygon(b["ring"]) for b in D.by_id.values()
                     if b.get("cell") == CELL_ID and b.get("ring")])
LANE = unary_union([R.line(rd).buffer((rd.get("width") or 6) / 2 + .25, cap_style=2)
                    for rd in R.drivable() if not rd.get("bridge")]).intersection(CB.buffer(40))
WOOD = ("#98826a", "#8b765e", "#a18d73")
SHEET = ("#7d8388", "#6f7a76", "#8a8f8b", "#77807a")
CLOTH = ("#c8c3b3", "#a9b3ba", "#b0705f", "#8493a2", "#c9b98e")
# vegetable plots in the open ground between the yards: x, y, angle deg
PLOTS = ((-5625.0, -536.0, 0), (-5609.0, -572.0, 0), (-5652.0, -550.0, 90),
         (-5700.0, -530.0, 0), (-5738.0, -516.0, 0), (-5680.0, -468.0, 0))
LAMP_KINDS = ("residential", "service", "unclassified", "tertiary", "living_street")


# ------------------------------------------------- small helpers (copied, cells stand alone)
def _ds(m, mat, a, b, c, d, color=None):
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _gz(P):
    return np.asarray(ground(P[:, 0], P[:, 1]), dtype=float)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z)."""
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _post(m, mat, x, y, zb, h, s=.07, color=None):
    m.box(mat, (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)


def _resample(pts, step):
    out = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _free(x, y, gap=.35):
    """True where a point is at least `gap` m clear of every building."""
    return BPOLY.distance(Point(x, y)) > gap


def _out_of_lane(pts, margin=.4):
    """Split a polyline into runs that stay out of traffic lanes and buildings."""
    runs, cur = [], []
    for p in _resample(pts, 1.0):
        if R.in_lane(p[0], p[1], margin) or not _free(p[0], p[1]):
            if len(cur) > 1: runs.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1: runs.append(cur)
    return runs


def plank_fence(m, pts, h=1.5, lod=0, color=None, r=None):
    """Low wooden fence of posts and three horizontal boards, over the terrain."""
    if lod >= 2: return
    for run in _out_of_lane(pts):
        P = np.asarray(_resample(run, 2.5 if lod == 0 else 8.0), float)
        z = _gz(P)
        col = color or (r.choice(WOOD) if r else WOOD[0])
        if lod == 0:
            for p in P: _post(m, "wood", p[0], p[1], ground(p[0], p[1]) - .05, h + .05, .08, col)
            for v0, v1 in ((.25, .37), (.70, .82), (1.15, 1.27)):
                _faces(m, "wood", P, z, v0, v1, col)
        else:
            _faces(m, "wood", P, z, .25, 1.27, col)


def sheet_fence(m, pts, h=1.4, lod=0, r=None):
    """Dusty sheet-metal fence: one face, wooden posts every third metre."""
    if lod >= 2: return
    for run in _out_of_lane(pts):
        P = np.asarray(_resample(run, 3.0 if lod == 0 else 8.0), float)
        z = _gz(P)
        col = r.choice(SHEET) if r else SHEET[0]
        if lod == 0:
            for p in P[::3]: _post(m, "wood", p[0], p[1], ground(p[0], p[1]) - .05, h + .05, .06, "#6e6455")
        _faces(m, "metal_dark", P, z, .05, h, col)


def clothesline(m, x, y, ang, length=7.0, r=None):
    z0 = ground(x, y); dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    x2, y2 = x + dx * length, y + dy * length
    z2 = ground(x2, y2)
    wood = r.choice(WOOD) if r else WOOD[0]
    for (px, py, pz) in ((x, y, z0), (x2, y2, z2)):
        _post(m, "wood", px, py, pz - .05, 1.85, .07, wood)
    m.tube("metal_dark", [(x, y, z0 + 1.78), (x2, y2, z2 + 1.78)], .012, 4)
    for t, cw, ch in ((.28, .95, .75), (.55, .7, .6), (.78, .55, .85)):
        cx, cy = x + dx * length * t, y + dy * length * t
        cz = z0 + (z2 - z0) * t + 1.78
        nx, ny = -dy, dx
        _ds(m, "fabric", (cx - nx * cw / 2, cy - ny * cw / 2, cz), (cx + nx * cw / 2, cy + ny * cw / 2, cz),
            (cx + nx * cw / 2, cy + ny * cw / 2, cz - ch), (cx - nx * cw / 2, cy - ny * cw / 2, cz - ch),
            r.choice(CLOTH) if r else CLOTH[0])


def path(m, pts, w=1.5, mat="soil", dz=.02, lod=0):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(CB).difference(BPOLY).difference(LANE)
    if g.is_empty: return
    m.drape(mat, g, dz, 2.0 if lod == 0 else 6.0)


def apron(m, bid, mat="gravel", grow=3.0):
    ring = Polygon(D.by_id[bid].ring)
    g = ring.buffer(grow, join_style=2).difference(ring).intersection(CB).difference(BPOLY).difference(LANE)
    if g.is_empty: return
    m.drape(mat, g, .02, 3.0)


def plot(m, x, y, ang, lod, r):
    """A small vegetable plot: tilled soil, three raised rows, two corner posts."""
    if lod >= 2: return
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    nx, ny = -dy, dx
    w, d = 8.0, 5.0
    ring = [(x - dx * w / 2 - nx * d / 2, y - dy * w / 2 - ny * d / 2),
            (x + dx * w / 2 - nx * d / 2, y + dy * w / 2 - ny * d / 2),
            (x + dx * w / 2 + nx * d / 2, y + dy * w / 2 + ny * d / 2),
            (x - dx * w / 2 + nx * d / 2, y - dy * w / 2 + ny * d / 2)]
    if not all(_free(px, py, .6) for (px, py) in ring): return
    if any(R.in_lane(px, py, .35) for (px, py) in ring): return
    g = Polygon(ring).intersection(CB).difference(BPOLY)
    if g.is_empty: return
    m.drape("soil", g, .03, 2.0)
    for k in (-1.5, 0, 1.5):
        a = (x + nx * k - dx * w / 2 * .8, y + ny * k - dy * w / 2 * .8)
        b = (x + nx * k + dx * w / 2 * .8, y + ny * k + dy * w / 2 * .8)
        za, zb = ground(*a), ground(*b)
        _ds(m, "wood", (a[0], a[1], za + .16), (b[0], b[1], zb + .16), (b[0], b[1], zb - .02), (a[0], a[1], za - .02), "#7c6a52")
    for (px, py) in (ring[0], ring[2]):
        _post(m, "wood", px, py, ground(px, py) - .05, 1.1, .07, r.choice(WOOD) if r else WOOD[0])


def _outbuildings():
    """Sheds, garages, the warehouse and the small annexes: gravel around them."""
    out = []
    for b in D.in_cell("buildings", CELL_ID):
        if not b.get("ring"): continue
        k = (b.get("kind") or "").lower()
        if k in UT or (k == "yes" and b.get("area", 999) < 60): out.append(b["id"])
    return sorted(out)


def nearest_road(poly, rmax=90.0):
    """Nearest drivable road of the district to a footprint: (dist, line, road)."""
    c = poly.centroid; best = None
    for rd in R.drivable():
        ln = R.line(rd); d = ln.distance(c)
        if d < rmax and (best is None or d < best[0]): best = (d, ln, rd)
    return best


def drive(m, bid, mat="soil", w=1.6, lod=0):
    """Worn path from the road edge to the building."""
    poly = Polygon(D.by_id[bid].ring)
    nb = nearest_road(poly)
    if nb is None: return
    d, ln, rd = nb
    c = poly.centroid
    q = ln.interpolate(ln.project(c))
    vx, vy = c.x - q.x, c.y - q.y; vl = math.hypot(vx, vy)
    if vl < 1.5: return
    half = (rd.get("width") or 6) / 2 + .6
    path(m, [(q.x + vx / vl * half, q.y + vy / vl * half), (c.x, c.y)], w=w, mat=mat, lod=lod)


# ------------------------------------------------- contract entry points
def build(cell, m, lod):
    r = rng(cell, "village")
    if lod >= 2: return
    houses = [b for b in D.in_cell("buildings", CELL_ID)
              if b.get("ring") and (b.get("kind") or "").lower() not in UT]
    # paths and aprons
    for b in D.in_cell("buildings", CELL_ID):
        if not b.get("ring"): continue
        k = (b.get("kind") or "").lower()
        if k in UT or (k == "yes" and b.get("area", 999) < 60):
            apron(m, b["id"], grow=3.0)
            drive(m, b["id"], mat="gravel", w=2.8, lod=lod)
        else:
            drive(m, b["id"], mat="soil", w=1.6, lod=lod)
    # plank fences across the gaps between the village plots
    items = sorted([(b["id"], Polygon(b["ring"])) for b in houses], key=lambda t: t[0])
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            ida, pa = items[i]; idb, pb = items[j]
            if not (3.0 <= pa.distance(pb) <= 30): continue
            rr = rng(ida, idb, "fence")
            if rr.random() > .8: continue
            gap = LineString([pa.centroid, pb.centroid]).difference(BPOLY.buffer(.35, join_style=2))
            if gap.is_empty: continue
            parts = list(gap.geoms) if hasattr(gap, "geoms") else [gap]
            seg = max(parts, key=lambda g: g.length)
            if seg.length < 2.0: continue
            if rr.random() < .25:
                sheet_fence(m, list(seg.coords), lod=lod, r=rr)
            else:
                plank_fence(m, list(seg.coords), h=1.6, lod=lod, r=rr)
    # clothes lines in the yards, away from the street
    if lod == 0:
        for b in houses:
            poly = Polygon(b["ring"]); c = poly.centroid
            nb = nearest_road(poly, 80.0)
            if nb is None: continue
            rr = rng(b["id"], "line")
            if rr.random() > .7: continue
            d, ln, rd = nb
            q = ln.interpolate(ln.project(c))
            vx, vy = c.x - q.x, c.y - q.y; vl = math.hypot(vx, vy)
            if vl < 4: continue
            ux, uy = vx / vl, vy / vl
            ex = poly.exterior
            pe = ex.interpolate(ex.project(Point(c.x + ux * 60, c.y + uy * 60)))
            x, y = pe.x + ux * 3.5, pe.y + uy * 3.5
            ang = math.degrees(math.atan2(uy, ux)) + 90
            length = rr.uniform(5.0, 7.0)
            dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            x2, y2 = x + dx * length, y + dy * length
            if not (CB.contains(Point(x, y)) and CB.contains(Point(x2, y2))): continue
            if not (_free(x, y) and _free(x2, y2)): continue
            if R.in_lane(x, y, .3) or R.in_lane(x2, y2, .3): continue
            clothesline(m, x, y, ang, length, rr)
    for (x, y, ang) in PLOTS:
        plot(m, x, y, ang, lod, r)


def place(cell):
    box = shapely.box(*D.cells[cell]["bounds"])
    r = rng(cell, "place")
    taken = []

    def ok(x, y):
        if not box.contains(Point(x, y)): return False
        if R.in_lane(x, y, .45): return False
        if BPOLY.distance(Point(x, y)) < 1.2: return False
        return all(math.dist((x, y), t) > 24 for t in taken)

    n = 0
    for rd in R.drivable():
        if n >= 5: break
        if (rd.get("kind") or "") not in LAMP_KINDS: continue
        ln = R.line(rd)
        if not ln.intersects(box.buffer(6)): continue
        w = rd.get("width") or 6; L = ln.length
        k_n = max(1, int(L // 50))
        for k in range(k_n + 1):
            if n >= 5: break
            s = (k + .5) * L / (k_n + 1)
            q = ln.interpolate(s)
            if not box.buffer(4).contains(q): continue
            for sgn in (1, -1):
                a0 = ln.interpolate(max(0, s - .6)); a1 = ln.interpolate(min(L, s + .6))
                ang = math.radians(math.degrees(math.atan2(a1.y - a0.y, a1.x - a0.x)) + 90 * sgn)
                x = q.x + math.cos(ang) * (w / 2 + 1.8); y = q.y + math.sin(ang) * (w / 2 + 1.8)
                if ok(x, y):
                    taken.append((x, y)); n += 1
                    rot = math.degrees(math.atan2(q.y - y, q.x - x))
                    z = ground(x, y)
                    yield ("lights/lamp_conc" if r.random() < .7 else "lights/lamp_steel"), x, y, z, rot, 1.0
                    break
    # the waste-container group by the warehouse, trucks back in along the south wall
    for (nm, cx, cy, rot) in (("furniture/container", -5768.5, -538.0, 4.0),
                              ("furniture/container_green", -5766.6, -538.4, -3.0)):
        if ok(cx, cy):
            yield nm, cx, cy, ground(cx, cy), rot, 1.0
    if ok(-5769.8, -536.6):
        yield "furniture/trashbag", -5769.8, -536.6, ground(-5769.8, -536.6), 40.0, 1.0
    # a bin where the Две липи yards meet
    if ok(-5620.0, -530.0):
        yield "furniture/bin_steel", -5620.0, -530.0, ground(-5620.0, -530.0), 250.0, 1.0