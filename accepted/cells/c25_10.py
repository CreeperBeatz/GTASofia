"""c25_10 (Lozenets North, west of Цанко Церковски): the Dobri Voynikov school yard and the
courtyard of the 1961 block at Милин камък 31. Worn gravel paths, a flagpole, bench rows and a
clothes line - the small daily furniture of a school yard, nothing invented beyond it."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces

# ---- shared constants (copied, cell files stand alone)
KERB_H = .18
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
GRAVEL_DZ = .09          # worn path over yard/grass/wood (those sit at .045-.06)
POLE_H = 9.0             # school flagpole


def parts(g):
    if g is None or g.is_empty: return []
    return [p for p in (g.geoms if g.geom_type.startswith("Multi") else [g])
            if p.geom_type == "Polygon" and p.area > .5]


def blob(cx, cy, r, rr, n=11, wob=.5, sq=1.0, ang=0.0):
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        x, y = rad * math.cos(a), rad * math.sin(a) * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def dbl(m, mat, A, B, C, D, color=None):
    m.quad(mat, A, B, C, D, color)
    m.quad(mat, D, C, B, A, color)


def worn(m, polys, step=2.0, color="#d3ccbe"):
    """Gravel worn-path pieces laid on the terrain (warm tint reads better than raw grey)."""
    for g in polys:
        if g.is_empty or g.area < 1.0: continue
        m.drape("gravel", g, GRAVEL_DZ, step, color)


def clip_paths(lines_widths, region):
    """[(polyline, width)] clipped to a surface region -> gravel polygons."""
    out = []
    for pts, w in lines_widths:
        ln = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
        p = ln.intersection(region)
        if not p.is_empty: out.extend(parts(p))
    return out


# ---------------- ground details ----------------

def build(cell, m, lod):
    r = rng("c25_10", "yard")
    S = surfaces(cell)
    cb = sbox(*D.cells[cell]["bounds"])
    step = 2.0 if not lod else 8.0

    # ---------- the school yard: a worn path along the south facade, flagpole, benches ----------
    school_zone = unary_union([g for g in parts(shapely.union_all([S.get("grass"), S.get("yard")]))
                               if g.intersects(sbox(3285, 494, 3396, 514))])
    # main path: from the west end of the strip to the corner at Милин камък
    main = ([(3290, 500.0), (3306, 499.5), (3322, 500.0), (3338, 501.0), (3352, 502.5), (3366, 505.0), (3380, 507.0)], 3.0)
    # spur north to the school doors (mid facade, around x=3330)
    spur = ([(3322, 500.0), (3324, 506.0), (3326, 512.0)], 2.2)
    # a short worn link east along the yard edge
    link = ([(3366, 505.0), (3378, 502.0), (3390, 500.0)], 1.4)
    worn(m, clip_paths([main, spur, link], school_zone), step)

    if not lod:
        # flagpole: slender mast on a low concrete base, on the grass strip in front of the school
        fx, fy = 3352.0, 501.0
        z = ground(fx, fy)
        m.prism("concrete", [(fx - .45, fy - .45), (fx + .45, fy - .45), (fx + .45, fy + .45), (fx - .45, fy + .45)],
                z, z + .18)
        m.tube("metal", [(fx, fy, z + .1), (fx, fy, z + POLE_H)], .06, sides=8)
        m.revolve("metal", [(0, 0), (.09, 0), (.09, .12), (0, .2)], (fx, fy, z + POLE_H), sides=8)

    # ---------- the courtyard of Милин камък 31 (1961): clothes line, bench, worn path ----------
    court_zone = unary_union([g for g in parts(shapely.union_all([S.get("grass"), S.get("yard")]))
                              if g.intersects(sbox(3252, 443.5, 3286, 456))])
    court_path = ([(3256, 445.0), (3264, 446.2), (3272, 446.8), (3280, 447.5)], 1.4)
    worn(m, clip_paths([court_path], court_zone), step)

    if not lod:
        # clothes line between two steel posts on the grass strip north of the block
        ax, ay, bx, by = 3261.5, 447.6, 3271.5, 448.4
        za, zb = ground(ax, ay), ground(bx, by)
        for (px, py, pz) in ((ax, ay, za), (bx, by, zb)):
            m.tube("metal", [(px, py, pz), (px, py, pz + 2.25)], .035, sides=6)
        for h, sag in ((2.15, .12), (1.75, .18)):
            pts = []
            for t in np.linspace(0, 1, 7):
                x = ax + (bx - ax) * t; y = ay + (by - ay) * t
                pts.append((x, y, za + (zb - za) * t + h - sag * math.sin(math.pi * t)))
            for i in range(len(pts) - 1):
                m.tube("metal_dark", [pts[i], pts[i + 1]], .012, sides=4)
        # a few pieces of laundry, muted, hanging from the upper line
        for k, (t, col) in enumerate(((.18, "#c8c2b4"), (.42, "#7a8894"), (.66, "#b0a894"), (.85, "#d8d3c8"))):
            x = ax + (bx - ax) * t; y = ay + (by - ay) * t
            zt = za + (zb - za) * t + 2.15 - .12 * math.sin(math.pi * t)
            w = .55 + .2 * r.random(); h = .7 + .25 * r.random()
            ang = (r.random() - .5) * .5
            ca, sa = math.cos(ang), math.sin(ang)
            dx, dy = ca * w / 2, sa * w / 2
            dbl(m, "fabric", (x - dx, y - dy, zt), (x + dx, y + dy, zt),
                (x + dx + .06, y + dy, zt - h), (x - dx + .06, y - dy, zt - h), col)

    # ---------- a few gravel patches where feet have worn the grass by the school gate ----------
    if not lod:
        gate = unary_union([g for g in parts(shapely.union_all([S.get("grass"), S.get("yard")]))
                            if g.intersects(sbox(3286, 496, 3300, 512))])
        for k in range(3):
            p = blob(3290 + 3 * k, 500 + r.uniform(-1, 1), r.uniform(1.6, 2.6), r, wob=.6, sq=.7)
            p = p.intersection(gate)
            if p.area > 2: m.drape("gravel", p, GRAVEL_DZ + .015, 2.0, "#cfc8bc")


def place(cell):
    """Benches: a row along the school path facing the fields, one in the Милин камък 31 courtyard."""
    S = surfaces(cell)

    def z_at(x, y):
        c = "yard"
        for k, g in S.items():
            if g.contains(Point(x, y)): c = k; break
        return ground(x, y) + (.13 if c in ("pavement", "path_paved") else 0.0)

    for x, y, rot in ((3330, 501.2, -95), (3340, 502.0, -95), (3350, 503.2, -100), (3360, 505.0, -105)):
        yield "furniture/bench_iron", x, y, z_at(x, y), rot, 0.95
    # bin by the school door spur
    yield "furniture/bin_steel", 3325.2, 505.5, z_at(3325.2, 505.5), 20, 1.0
    # courtyard bench under the window of Милин камък 31
    yield "furniture/bench", 3266.5, 445.6, z_at(3266.5, 445.6), 85, 0.95