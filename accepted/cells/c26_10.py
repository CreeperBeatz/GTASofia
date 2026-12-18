"""c26_10 (Lozenets North, east): the пл. Журналист tram-loop park (worn paths through the wood,
planters by the stop), the ДГ №19 "Света София" playground yard, the hospital and church
forecourts, and the cafe terraces of dos Primos and Пънчетата. The Ma Baker relief plaque."""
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
SLAB_DZ = .13            # paved forecourt
SAND_DZ = .09
SAND_TINT = "#dfe4e3"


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


def clip_paths(lines_widths, region):
    out = []
    for pts, w in lines_widths:
        ln = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
        p = ln.intersection(region)
        if not p.is_empty: out.extend(parts(p))
    return out


def worn(m, polys, step=2.0, color="#d3ccbe"):
    for g in polys:
        if g.is_empty or g.area < 1.0: continue
        m.drape("gravel", g, GRAVEL_DZ, step, color)


def clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def planter(m, x, y, r, rr):
    """Low kerbed square planter with soil and flower clumps - the plaza kind, not a mapped bed."""
    z = ground(x, y)
    h = .45; s = r
    ring = [(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)]
    m.sweep("kerb", [(-.07, 0), (.07, 0), (.07, h), (-.07, h)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False)
    m.polygon("soil", [(x - s + .07, y - s + .07), (x + s - .07, y - s + .07), (x + s - .07, y + s - .07), (x - s + .07, y + s - .07)], z=z + h - .06)
    for k in range(9):
        cx = x + rr.uniform(-s + .3, s - .3); cy = y + rr.uniform(-s + .3, s - .3)
        clump(m, cx, cy, z + h - .06, rr.uniform(.5, .85), rr.uniform(.22, .4), rr.choice(FLOWERS))


def cafe_table(m, x, y, rot, parasol=False, rr=None):
    """Small round cafe table with two stools; optionally a parasol."""
    z = ground(x, y)
    ca, sa = math.cos(rot), math.sin(rot)

    def P(u, v, w):  # rotate in plan, offset z
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + w)

    m.tube("metal", [P(0, 0, 0), P(0, 0, .74)], .035, sides=6)
    top = [P(.37 * math.cos(a), .37 * math.sin(a), .76) for a in np.linspace(0, 2 * math.pi, 10)[:-1]]
    m.polygon("paving", top, z=z + .76)
    m.polygon("paving", top[::-1], z=z + .72)
    for side in (-1, 1):
        sx, sy = P(.62 * side, 0, 0)[:2]
        m.tube("metal_dark", [(sx, sy, z), (sx, sy, z + .44)], .05, sides=6)
        m.tube("wood", [(sx, sy, z + .44), (sx, sy, z + .5)], .19, sides=8)
    if parasol:
        m.tube("wood", [P(0, 0, 0), P(0, 0, 2.55)], .04, sides=6)
        prof = [(0, 2.62), (.5, 2.5), (1.05, 2.32), (1.35, 2.18)]
        ring = [P(rad * math.cos(a), rad * math.sin(a), h) for (rad, h) in prof for a in np.linspace(0, 2 * math.pi, 10)[:-1]]
        # cone canopy as a fan of quads from the tip
        tip = P(0, 0, 2.62)
        for i in range(9):
            a0 = 2 * math.pi * i / 9; a1 = 2 * math.pi * (i + 1) / 9
            p0 = P(1.35 * math.cos(a0), 1.35 * math.sin(a0), 2.18)
            p1 = P(1.35 * math.cos(a1), 1.35 * math.sin(a1), 2.18)
            m.tri("fabric", np.array([tip, p0, p1]), None, "#9c5a3c")
            m.tri("fabric", np.array([tip, p1, p0]), None, "#8a4c33")


def build(cell, m, lod):
    r = rng("c26_10", "park")
    S = surfaces(cell)
    step = 2.0 if not lod else 8.0
    groundish = unary_union([g for g in parts(shapely.union_all([S.get("yard"), S.get("grass"), S.get("wood")]))])

    # ---------- пл. Журналист: worn gravel paths through the wood around the tram loop ----------
    park_zone = unary_union([g for g in parts(groundish) if g.intersects(sbox(3526, 398, 3578, 444))])
    loop = ([(3541, 424), (3547, 419), (3555, 417), (3562, 413), (3565, 408), (3560, 404), (3552, 403.5), (3545, 405), (3541, 410), (3541, 424)], 1.6)
    spur_stop = ([(3548, 419), (3548.3, 428), (3548, 436)], 1.6)
    spur_markov = ([(3552, 403.5), (3556, 404.2), (3557.6, 404.8)], 1.2)
    worn(m, clip_paths([loop, spur_stop, spur_markov], park_zone), step)

    # ---------- ДГ №19 playground: sand bed and a worn path to the street ----------
    kdg_zone = unary_union([g for g in parts(groundish) if g.intersects(sbox(3442, 545, 3480, 570))])
    kdg_zone = kdg_zone.difference(unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", "c26_10")]).buffer(.5))
    sand = blob(3459, 557.5, 6.5, r, wob=.28, sq=.85, ang=.4).intersection(kdg_zone)
    if not sand.is_empty and sand.area > 20:
        m.drape("sand", sand, SAND_DZ, step, SAND_TINT)
        if not lod:  # a couple of cooler worn patches in the sand
            for k in range(2):
                p = blob(3457 + 4 * k, 556 + 2 * k, r.uniform(2.2, 3.4), r, wob=.6, sq=.8).intersection(sand)
                if p.area > 6: m.drape("sand", p, SAND_DZ + .02, step, "#d2d9d8")
    kdg_path = ([(3459, 551.5), (3460, 546), (3461, 540), (3463, 534)], 1.6)
    worn(m, clip_paths([kdg_path], kdg_zone), step)

    # ---------- church forecourt: a small paved slab in front of the south door ----------
    church_zone = unary_union([g for g in parts(groundish) if g.intersects(sbox(3420, 458, 3438, 467))])
    court = sbox(3423.5, 461.0, 3434.5, 466.5).intersection(church_zone)
    if not court.is_empty and court.area > 8:
        m.drape("paving_slab", court, SLAB_DZ, step)

    if not lod:
        # ---------- planters in the park plaza ----------
        planter(m, 3531.0, 410.0, .9, r)
        planter(m, 3566.5, 411.5, .9, r)

        # ---------- cafe terraces: dos Primos and Пънчетата, in the alley between them ----------
        cafe_table(m, 3531.2, 476.9, .3, rr=r)
        cafe_table(m, 3534.3, 477.5, 1.1, parasol=True, rr=r)
        cafe_table(m, 3537.2, 478.1, 2.0, rr=r)
        cafe_table(m, 3528.6, 483.2, .6, rr=r)          # Пънчетата, west side
        cafe_table(m, 3529.0, 486.4, 1.4, parasol=True, rr=r)

        # ---------- Ma Baker: bronze relief plaque on the south wall (artwork point 3481.5, 535) ----------
        b = D.by_id["w1309474203"]
        ring = b["ring"]
        # nearest ring edge to the mapped artwork point, outward normal of a CCW ring
        best = None
        for i in range(len(ring)):
            p = np.array(ring[i]); q = np.array(ring[(i + 1) % len(ring)])
            d = q - p; t = np.clip(np.dot(np.array([3481.5, 535.0]) - p, d) / max(np.dot(d, d), 1e-9), 0, 1)
            cp = p + t * d
            dist = np.linalg.norm(cp - np.array([3481.5, 535.0]))
            if best is None or dist < best[0]: best = (dist, cp, d / np.linalg.norm(d))
        _, cp, dvec = best
        nrm = np.array([dvec[1], -dvec[0]])             # right of travel = outward for CCW
        cx, cy = cp + nrm * .06
        zc = b.zg + 1.75
        ang = math.atan2(dvec[1], dvec[0])
        ca, sa = math.cos(ang), math.sin(ang)

        def W(u, v, w):  # plaque-local -> world (u along the wall, v out of it)
            return (cx + u * ca - v * sa, cy + u * sa + v * ca, zc + w)

        m.box("metal", W(0, 0, 0), (1.15, .1, .85), rot=math.degrees(ang), color="#6f5a3a")
        m.box("metal", W(0, .04, 0), (.95, .06, .65), rot=math.degrees(ang), color="#8a7048")

        # ---------- hospital forecourt: low kerbed bed of shrubs by the entrance walk ----------
        hosp_zone = unary_union([g for g in parts(shapely.union_all([S.get("yard"), S.get("grass")]))
                                 if g.intersects(sbox(3415, 574, 3455, 582))])
        bed = sbox(3428, 576.5, 3436, 579.5).intersection(hosp_zone)
        if not bed.is_empty and bed.area > 8:
            g = bed
            m.drape("soil", g, .1, step)
            ring = list(g.exterior.coords)
            m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .3), (-.06, .3)], ring, closed=True,
                    z=lambda xs, ys: ground(xs, ys), caps=False)
            for k in range(7):
                px = 3429 + 6.2 * r.random(); py = 577 + 2 * r.random()
                if g.contains(Point(px, py)):
                    clump(m, px, py, ground(px, py) + .1, r.uniform(.7, 1.1), r.uniform(.4, .6), "#5a7a4a")


def place(cell):
    """Tram shelter at пл. Журналист, the kindergarten play set, hospital and park benches."""
    S = surfaces(cell)

    def z_at(x, y):
        c = "yard"
        for k, g in S.items():
            if g.contains(Point(x, y)): c = k; break
        return ground(x, y) + (.13 if c in ("pavement", "path_paved") else 0.0)

    # (tram shelter at пл. Журналист is auto-placed by furniture.py from the tram_stop point)
    # kindergarten play set on the sand
    yield "furniture/slide", 3456.5, 557.0, z_at(3456.5, 557.0), 35, 1.0
    yield "furniture/swing", 3463.0, 560.0, z_at(3463.0, 560.0), 200, 1.0
    yield "furniture/spring_rider", 3459.0, 561.5, z_at(3459.0, 561.5), 150, 1.0
    yield "furniture/seesaw", 3465.5, 555.5, z_at(3465.5, 555.5), 60, 1.0
    # benches: kindergarten yard facing the play area, hospital forecourt
    yield "furniture/bench", 3452.0, 552.5, z_at(3452.0, 552.5), 20, 0.95
    yield "furniture/bench", 3461.0, 551.0, z_at(3461.0, 551.0), -15, 0.95
    yield "furniture/bench_iron", 3425.0, 577.3, z_at(3425.0, 577.3), 95, 0.95
    yield "furniture/bench_iron", 3440.0, 578.8, z_at(3440.0, 578.8), 95, 0.95
    # bike rack by the hospital entrance
    yield "furniture/bike_rack", 3432.5, 578.0, z_at(3432.5, 578.0), 90, 1.0