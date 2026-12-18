"""c-18_02: villa suburb on the wooded hillside south of Gorna banya.

The map gives 17 scattered houses, garages and sheds around the bend of Madjaritsa
street. What the ground modules do not give: the worn soil paths from the street to
every front door, the gravel aprons in front of the garages, the low garden fences
between the pavement and the houses the yard fencing does not reach, the clotheslines
and the little vegetable plots of a village that is still half countryside.
Everything follows the terrain; posts and panels step with the slope.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng
from ks import roads as RO

BOX = None                      # cell bounds + 2 m, set in build()
BOXC = None                     # ... inset by 5 cm so clipped vertices cannot touch the limit

# ---- named sizes (metres) -------------------------------------------------
FENCE_OFF = 4.6                 # garden fence line, from the road centreline
FENCE_H = 1.72                  # sheet / plank fence height
FENCE_STEP = 2.6                # post spacing
GATE_W = 2.6                    # gate opening in a fence run
PATH_W = 1.25                   # worn soil path width
PATH_DZ = 0.05
PATH_START = 4.4                # path starts on the pavement, emerges past its edge
APRON_L, APRON_W = 5.6, 3.6     # gravel apron in front of a garage / shed
APRON_DZ = 0.06
LINE_H = 1.95                   # clothesline posts
PLOT_L, PLOT_W = 7.0, 4.6       # vegetable plot
SHEET = ("#6f7a6a", "#7d6b55", "#707a80", "#8a7a55", "#756a58", "#68736b")   # faded corrugated sheet
WOOD = ("#98826a", "#8b765e", "#a18d73", "#8f7c64")                          # weathered boards
CONC = "#b2aea5"
RAIL = "#666c72"
FABRIC = ("#b5b0a4", "#a8948c", "#9aa39b", "#c0b6a4")                        # laundry, muted
GREEN = ("#5d7a45", "#6d8a50", "#556f3e")


def gz(x, y):
    return float(ground(x, y))


def ds(m, mat, a, b, c, d, color):
    """One double-sided quad."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def inside_box(x, y):
    return BOX.contains(Point(x, y))


def tan_at(l, s):
    """Unit tangent of a LineString at arc length s."""
    a = l.interpolate(max(0.0, s - .2))
    b = l.interpolate(min(l.length, s + .2))
    dx, dy = b.x - a.x, b.y - a.y
    n = math.hypot(dx, dy) or 1
    return dx / n, dy / n


def resample(pts, step):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return P


def fence_run(m, pts, r, lod, kind="sheet", gap=None, away=None):
    """Garden fence along a 2D line: posts + panels stepped on the slope.
    gap = arc-length (u0, u1) left open for the gate; away = unit vector road->house,
    the side the gate leaf is stood open on."""
    cut = LineString(pts).intersection(BOXC)
    if cut.is_empty:
        return
    parts = list(shapely.get_parts(cut)) if cut.geom_type != "LineString" else [cut]
    parts = [p for p in parts if p.geom_type == "LineString" and p.length > 1.5]
    if not parts:
        return
    pts = list(max(parts, key=lambda p: p.length).coords)
    P = resample(pts, FENCE_STEP)
    s = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(P[:-1], P[1:])])]
    col = r.choice(SHEET) if kind == "sheet" else r.choice(WOOD)
    for i in range(len(P) - 1):
        um = .5 * (s[i] + s[i + 1])
        if gap and gap[0] < um < gap[1]:
            continue
        a, b = P[i], P[i + 1]
        za, zb = gz(*a), gz(*b)
        if kind == "wall":
            ds(m, "concrete", (a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + .42), (a[0], a[1], za + .42), CONC)
            for v in (.62, .86):
                m.tube("metal_dark", [(a[0], a[1], za + v), (b[0], b[1], zb + v)], .022, 4, RAIL, caps=False)
        else:
            ds(m, "metal" if kind == "sheet" else "wood",
               (a[0], a[1], za + .08), (b[0], b[1], zb + .08), (b[0], b[1], zb + FENCE_H), (a[0], a[1], za + FENCE_H), col)
    for i, p in enumerate(P):                                       # posts, none inside the gap
        if gap and gap[0] < s[i] < gap[1]:
            continue
        h = FENCE_H + .12
        m.box("concrete", (p[0], p[1], gz(*p) + h / 2 - .12), (.09, .09, h + .24), 0, CONC, bottom=False)
    if gap:                                                         # gate posts + one leaf stood open
        idx = [i for i in range(len(P)) if gap[0] <= s[i] <= gap[1]]
        if idx:
            i0, i1 = max(0, idx[0] - 1), min(len(P) - 1, idx[-1] + 1)
            for p in (P[i0], P[i1]):
                m.box("concrete", (p[0], p[1], gz(*p) + (FENCE_H + .2) / 2 - .12), (.11, .11, FENCE_H + .44), 0, CONC, bottom=False)
            if lod == 0:
                a = P[i0]
                za = gz(*a)
                base = math.atan2(P[i1][1] - a[1], P[i1][0] - a[0])
                L = math.dist(a, P[i1]) * .8
                tip = lambda s: (a[0] + L * math.cos(base + s), a[1] + L * math.sin(base + s))
                b = tip(math.radians(35))
                if away and (b[0] - a[0]) * away[0] + (b[1] - a[1]) * away[1] < 0:
                    b = tip(math.radians(-35))          # leaf opens into the yard, never onto the road
                ds(m, "metal", (a[0], a[1], za + .15), (b[0], b[1], gz(*b) + .15),
                   (b[0], b[1], gz(*b) + FENCE_H - .1), (a[0], a[1], za + FENCE_H - .1), r.choice(SHEET))


def worn_path(m, a, b, r, w=PATH_W):
    """Worn soil path a->b with one jittered mid point, clipped to the cell."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    j = r.uniform(-1.6, 1.6)
    mid = (mx - dy / L * j, my + dx / L * j)
    g = LineString([a, mid, b]).buffer(w / 2, cap_style=2, join_style=1)
    g = g.intersection(BOXC)
    if g.is_empty or g.area < 1:
        return
    m.drape("soil", g, PATH_DZ, 2)


def apron(m, cx, cy, ang):
    g = shapely.box(-APRON_L / 2, -APRON_W / 2, APRON_L / 2, APRON_W / 2)
    g = shapely.affinity.rotate(g, math.degrees(ang), origin=(0, 0))
    g = shapely.affinity.translate(g, cx, cy).intersection(BOXC)
    if g.is_empty:
        return
    m.drape("gravel", g, APRON_DZ, 2)


def clothesline(m, x, y, ang, r, lod):
    """Two posts and a sagging line with a sheet or two of laundry on it."""
    dx, dy = math.cos(ang), math.sin(ang)
    L = 7.5
    ends = [(x - dx * L / 2, y - dy * L / 2), (x + dx * L / 2, y + dy * L / 2)]
    zs = [gz(*p) for p in ends]
    for p, z in zip(ends, zs):
        m.box("wood", (p[0], p[1], z + LINE_H / 2 - .1), (.08, .08, LINE_H + .2), math.degrees(ang), r.choice(WOOD), bottom=False)
    n = 4 if lod else 8
    sag = .35
    pts = [(ends[0][0] + (ends[1][0] - ends[0][0]) * t, ends[0][1] + (ends[1][1] - ends[0][1]) * t,
            zs[0] + (zs[1] - zs[0]) * t - sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, n + 1)]
    m.tube("metal_dark", pts, .012, 4, RAIL, caps=False)
    if lod == 0:
        for k in range(2 if r.random() < .7 else 1):
            t = r.uniform(.25, .7)
            px, py = ends[0][0] + (ends[1][0] - ends[0][0]) * t, ends[0][1] + (ends[1][1] - ends[0][1]) * t
            pz = zs[0] + (zs[1] - zs[0]) * t - sag * 4 * t * (1 - t)
            wdt, hgt = r.uniform(.7, 1.1), r.uniform(.8, 1.2)
            nx, ny = -dy, dx
            ds(m, "fabric", (px - nx * wdt / 2, py - ny * wdt / 2, pz), (px + nx * wdt / 2, py + ny * wdt / 2, pz),
               (px + nx * wdt / 2, py + ny * wdt / 2, pz - hgt), (px - nx * wdt / 2, py - ny * wdt / 2, pz - hgt), r.choice(FABRIC))


def garden_plot(m, x, y, ang, r, lod):
    """A small vegetable plot: soil bed, board edging, a few rows of clumps."""
    g = shapely.box(-PLOT_L / 2, -PLOT_W / 2, PLOT_L / 2, PLOT_W / 2)
    g = shapely.affinity.rotate(g, math.degrees(ang), origin=(0, 0))
    g = shapely.affinity.translate(g, x, y).intersection(BOXC)
    if g.is_empty or g.area < 4:
        return
    m.drape("soil", g, .07, 2)
    if lod:
        return
    m.sweep("wood", [(-.04, 0), (.04, 0), (.04, .22), (-.04, .22)], list(g.exterior.coords),
            z=lambda xs, ys: ground(xs, ys) + .06, closed=True, color=r.choice(WOOD))
    inner = g.buffer(-.5)
    x0, y0, x1, y1 = inner.bounds
    for k in range(max(4, int(inner.area / 6))):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        if not inner.contains(Point(cx, cy)):
            continue
        z = gz(cx, cy) + .07
        h = r.uniform(.22, .4)
        col = r.choice(GREEN)
        for rot in (0, math.pi / 2):
            ca, sa = math.cos(rot + ang), math.sin(rot + ang)
            dxx, dyy = ca * .28, sa * .28
            ds(m, "plastic", (cx - dxx, cy - dyy, z), (cx + dxx, cy + dyy, z), (cx + dxx, cy + dyy, z + h), (cx - dxx, cy - dyy, z + h), col)


def door_point(b):
    """Mid point of the edge the front door is on, its outward normal, half a metre out."""
    ed = b.get("entrances") or []
    e = ed[0]["edge"] if ed else max([e for e in b["edges"] if e["party"] < .5] or b["edges"], key=lambda e: e["len"])
    i = e["i"]
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    return (mx + nx * .5, my + ny * .5), (mx, my), (nx, ny), math.atan2(q[1] - p[1], q[0] - p[0])


def build(cell, m, lod):
    global BOX
    bx = D.cells[cell]["bounds"]
    BOX = sbox(bx[0] - 2, bx[1] - 2, bx[2] + 2, bx[3] + 2)
    global BOXC
    BOXC = sbox(bx[0] - 2 + .05, bx[1] - 2 + .05, bx[2] + 2 - .05, bx[3] + 2 - .05)
    roads = [(LineString(r["pts"]), r["width"]) for r in RO.drivable()
             if not r["tunnel"] and not r["bridge"] and LineString(r["pts"]).intersects(BOX)]
    houses = D.in_cell("buildings", cell)
    by_id = {b["id"]: b for b in houses}

    # houses that get a garden fence of their own (the yard fencing of barriers.py
    # does not reach them): far enough from the road that the fence is not a second line
    FENCED = {"w176130138", "w441332586", "w176130110", "w441323756"}
    # garages and sheds get a gravel apron instead
    APRONS = {"w176130110", "w176130117", "w441332573", "w441332570", "m1473418973", "w441323761"}
    PATHS = {"w176130114", "w441323759", "w441323761", "w441332594", "w441323764",
             "w176130130", "w176130103", "w176130117"}

    for b in houses:
        bid = b["id"]
        r = rng(bid, "yard")
        poly = Polygon(b["ring"])
        cx, cy = poly.centroid.x, poly.centroid.y
        rl, rw = min(((poly.centroid.distance(l), (l, w)) for l, w in roads), key=lambda t: t[0])[1]
        sp = rl.project(Point(cx, cy))
        cp = rl.interpolate(sp)
        tx, ty = tan_at(rl, sp)
        nx, ny = cx - cp.x, cy - cp.y
        nl = math.hypot(nx, ny) or 1
        nx, ny = nx / nl, ny / nl
        door, mid, nrm, tang = door_point(b)
        if bid in FENCED:
            c0 = (cp.x + nx * FENCE_OFF, cp.y + ny * FENCE_OFF)
            u0 = min((p[0] - cp.x) * tx + (p[1] - cp.y) * ty for p in b["ring"]) - 1.6
            u1 = max((p[0] - cp.x) * tx + (p[1] - cp.y) * ty for p in b["ring"]) + 1.6
            a = (c0[0] + tx * u0, c0[1] + ty * u0)
            bpt = (c0[0] + tx * u1, c0[1] + ty * u1)
            fl = LineString([a, bpt])
            gu = fl.project(Point(door))
            kind = r.choices(["sheet", "wood", "wall"], [.5, .3, .2])[0]
            fence_run(m, [a, bpt], r, lod, kind, (gu - GATE_W / 2, gu + GATE_W / 2), away=(nx, ny))
            gp = fl.interpolate(gu)
            worn_path(m, (gp.x, gp.y), door, r)
        elif bid in PATHS:
            worn_path(m, (cp.x + nx * PATH_START, cp.y + ny * PATH_START), door, r)
        if bid in APRONS:
            apron(m, mid[0] + nrm[0] * (APRON_W / 2 + .3), mid[1] + nrm[1] * (APRON_W / 2 + .3), tang)
    # a few village extras in the open ground in front of the houses,
    # placed on the door side and never on top of another building
    polys = [Polygon(b["ring"]).buffer(-.3) for b in houses]

    def clear(x, y, pad=0.0):
        return inside_box(x, y) and not any(q.contains(Point(x, y)) for q in polys) and pad == 0 or \
               (inside_box(x, y) and not any(q.buffer(pad).contains(Point(x, y)) for q in polys))

    for bid, (along, out) in {"w176130114": (4, 9), "w441323759": (-4, 8), "m1477918821": (3, 8)}.items():
        b = by_id.get(bid)
        if not b:
            continue
        r = rng(bid, "line")
        door, mid, nrm, ang = door_point(b)
        x, y = mid[0] + nrm[0] * out, mid[1] + nrm[1] * out
        ex, ey = math.cos(ang) * 3.75, math.sin(ang) * 3.75
        if all(clear(px, py) for px, py in ((x, y), (x - ex, y - ey), (x + ex, y + ey))):
            clothesline(m, x, y, ang, r, lod)
    for bid, (along, out) in {"w441332594": (5, 8), "w176130107": (-5, 8), "m1473418973": (4, 7)}.items():
        b = by_id.get(bid)
        if not b:
            continue
        r = rng(bid, "plot")
        door, mid, nrm, ang = door_point(b)
        x, y = mid[0] + nrm[0] * out, mid[1] + nrm[1] * out
        ca, sa = math.cos(ang), math.sin(ang)
        corners = [(x + ca * sx * PLOT_L / 2 - sa * sy * PLOT_W / 2, y + sa * sx * PLOT_L / 2 + ca * sy * PLOT_W / 2)
                   for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1))]
        if all(clear(px, py) for px, py in corners):
            garden_plot(m, x, y, ang, r, lod)