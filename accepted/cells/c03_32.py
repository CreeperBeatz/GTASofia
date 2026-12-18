"""c03_32 - streets and courtyards of kv. Модерно предградие (Bl. 8 and its neighbours).

The generic modules give roads, trees and lamps; this adds what a lived-in panel
estate has: worn gravel paths from the stairwell doors along the facade of бл. 8
towards the little playground, benches and bins under the trees, small garden plots
by the old village houses, and play equipment on the playground.

Frame: x east, y north, z up, metres.  Cell box: x -1200..-1000, y 4800..5000.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng, cell_box, surfaces
from ks import roads as R

# ---- constants (m) ---------------------------------------------------------------
PATH_DZ = 0.03               # worn gravel a hair above the grass
PATH_W = 2.8                 # width of the door-to-door worn strip
SPINE_OFF = 4.4              # the collecting path stands this far off the facade
APRON_W, APRON_D, APRON_DZ = 5.0, 3.4, 0.13   # paved slab in front of a stairwell door
GRAVEL_TINT = "#cfc9bb"      # sun-faded gravel (vertex colour only darkens)
SOIL_TINT = "#cfc8ba"

_SLAB = "w198437111"         # бл. 8: the 8-storey БС-69 slab that owns this yard
_PLAY = (-1186.0, 4993.0)    # centre of the little playground (D area w1004693572)


def _doors():
    """(door point, outward normal, stair wall normal) at every staircase of the slab."""
    b = D.by_id[_SLAB]
    R0 = b.ring
    out = []
    for e in b.entrances or []:
        if e.get("kind") != "staircase":
            continue
        i = e["edge"]
        p0, p1 = np.array(R0[i], float), np.array(R0[(i + 1) % len(R0)], float)
        d = p1 - p0
        L = float(np.hypot(*d)) or 1.0
        u = d / L
        n = np.array([u[1], -u[0]])           # outline is counter-clockwise: n points out
        p = p0 + u * float(e["at"])
        out.append((p, n))
    return out


def build(cell, m, lod):
    bx = cell_box(cell)
    r = rng("c03_32", "paths")

    # nothing may stand on the road or inside a building
    sf = surfaces(cell)
    keep = unary_union([sf[k] for k in ("carriageway", "building") if k in sf])

    def on_free(g):
        return g.difference(keep).intersection(bx)

    # ---- worn gravel strip along the facade of бл. 8, and a branch to the playground
    doors = _doors()
    if doors:
        spine = sorted([tuple(p + n * SPINE_OFF) for p, n in doors], key=lambda t: t[0] + t[1])
        lines = [LineString(spine)]
        for p, n in doors:
            lines.append(LineString([tuple(p), tuple(p + n * SPINE_OFF)]))
        lines.append(LineString([spine[0], _PLAY]))
        g = on_free(unary_union([l.buffer(PATH_W / 2, resolution=2) for l in lines]))
        if not g.is_empty:
            m.drape("gravel", g, PATH_DZ, 4, GRAVEL_TINT)
            # darker worn patches where everyone actually walks
            for _ in range(9):
                q = spine[r.randint(0, len(spine) - 1)]
                c = on_free(Point(q).buffer(r.uniform(1.2, 2.4), resolution=6))
                if not c.is_empty:
                    m.drape("soil", c, PATH_DZ + 0.005, 4, "#bfb8a6")

        # ---- paved slabs in front of every stairwell door --------------------------
        for p, n in doors:
            t = np.array([-n[1], n[0]])
            c = p + n * (APRON_D / 2 + 0.15)
            ring = [(float(c[0] + a * t[0] + b * n[0]), float(c[1] + a * t[1] + b * n[1]))
                    for a, b in ((-APRON_W / 2, -APRON_D / 2), (APRON_W / 2, -APRON_D / 2),
                                 (APRON_W / 2, APRON_D / 2), (-APRON_W / 2, APRON_D / 2))]
            ga = on_free(Polygon(ring))
            if not ga.is_empty:
                m.drape("paving", ga, APRON_DZ, 2, "#eae6dc")

    if lod == 0:
        # ---- vegetable plots of the old village houses (west of Подкрепа) -----------
        for x, y in ((-1193.0, 4818.0), (-1192.0, 4861.0), (-1183.0, 4877.5), (-1176.5, 4884.5)):
            q = R.push_out(x, y, 1.2) or (x, y)
            if R.in_lane(q[0], q[1], 2.0):
                continue
            a = rng("c03_32", "garden", x, y).uniform(-8, 8)
            w, h = 6.0, 3.6
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            ring = [(q[0] + u * ca - v * sa, q[1] + u * sa + v * ca)
                    for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
            g = on_free(Polygon(ring))
            if not g.is_empty:
                m.drape("soil", g, 0.05, 2, SOIL_TINT)

        # ---- flowerbeds at the two southern stairwells of бл. 8 ---------------------
        for p, n in doors[:2]:
            c = p + n * 2.4
            t = np.array([-n[1], n[0]])
            ring = [(float(c[0] + a * t[0] + b * n[0]), float(c[1] + a * t[1] + b * n[1]))
                    for a, b in ((-1.5, -0.6), (1.5, -0.6), (1.5, 0.6), (-1.5, 0.6))]
            g = on_free(Polygon(ring))
            if g.is_empty:
                continue
            z = ground(float(c[0]), float(c[1]))
            m.drape("soil", g, 0.09, 2, "#c9c2b0")
            ring2 = list(g.exterior.coords)[:-1]
            m.sweep("concrete", [(-0.08, 0.0), (-0.08, 0.15), (0.08, 0.15), (0.08, 0.0)],
                    ring2, z, closed=True, color="#a5a29a")


def place(cell):
    """Benches, bins and play equipment of the бл. 8 yard."""
    x0, y0, x1, y1 = cell_box(cell).bounds
    r = rng("c03_32", "props")
    doors = _doors()
    blds = surfaces(cell).get("building")

    def free(x, y, margin=0.4):
        if not (x0 + 0.5 <= x <= x1 - 0.5 and y0 + 0.5 <= y <= y1 - 0.5):
            return None
        if blds is not None and blds.contains(Point(x, y)):
            return None
        if R.in_lane(x, y, margin):
            q = R.push_out(x, y, margin + 0.5)
            if not q or R.in_lane(q[0], q[1], margin) or (blds is not None and blds.contains(Point(*q))):
                return None
            return q
        return (x, y)

    # ---- benches under the trees along the facade ---------------------------------
    for x, y in ((-1176.5, 4979.5), (-1186.0, 4966.5), (-1181.5, 4989.5)):
        q = free(x, y)
        if not q:
            continue
        rot = 0.0
        if doors:
            p, n = min(doors, key=lambda t: (t[0][0] - q[0]) ** 2 + (t[0][1] - q[1]) ** 2)
            rot = math.degrees(math.atan2(p[1] - q[1], p[0] - q[0]))
        yield "furniture/bench", float(q[0]), float(q[1]), float(ground(*q)), round(rot, 1), 1.0

    # ---- litter bins beside the stairwell doors (not on the steps) -----------------
    for p, n in doors[:3]:
        t = np.array([-n[1], n[0]])                     # along the facade
        q = free(float(p[0] + n[0] * 1.6 + t[0] * 2.2), float(p[1] + n[1] * 1.6 + t[1] * 2.2))
        if q:
            yield "furniture/bin_steel", float(q[0]), float(q[1]), float(ground(*q)), round(r.uniform(0, 360), 1), 1.0

    # ---- one container group at the end of the yard, by the service road -----------
    q = free(-1196.0, 4984.0, 0.8)
    if q:
        yield "furniture/container", float(q[0]), float(q[1]), float(ground(*q)), 118.0, 1.0

    # ---- the little playground of бл. 8 --------------------------------------------
    px, py = _PLAY
    if free(px, py):
        yield "furniture/slide", px - 1.2, py + 0.8, float(ground(px, py)), 205.0, 0.9
        yield "furniture/spring_rider", px + 1.4, py - 1.0, float(ground(px, py)), 25.0, 1.0

    # ---- a bin at the garage row ----------------------------------------------------
    q = free(-1092.5, 4901.5)
    if q:
        yield "furniture/bin_steel", float(q[0]), float(q[1]), float(ground(*q)), 70.0, 1.0

    # ---- dusty shrubs softening the yard corners -----------------------------------
    for x, y in ((-1199.0, 4996.5), (-1160.0, 4948.0), (-1128.0, 4918.0)):
        q = free(x, y, 0.6)
        if q:
            yield "trees/shrub", float(q[0]), float(q[1]), float(ground(*q)), round(r.uniform(0, 360), 1), round(r.uniform(0.9, 1.3), 2)