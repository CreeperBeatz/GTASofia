"""Св. Георги Победоносец - Saint George Rotunda, бул. Княз Александър Дондуков 2.

The oldest church of Sofia (4th c.): a red-brick round drum (r ~ 6.3 m) with a
low terracotta-tiled cone roof (apex 15 m), tall arched windows with white stone
tracery on the south, north and east faces, blind sunburst niches in brick, a
west apse with a blind arcade and the gated entrance, the curved remains of the
two side chapels, the low stone fence of the archaeological site and the modern
steel canopy (2012) that shelters the west ruins.

Params: wall_color (brick), roof_color, accent."""
import math
import shapely
from ks import Wall, Opening, ground, rng

BRICK = "#ad7154"            # weathered red brick, dusty
BRICK2 = "#8f5a3e"           # darker brick bands
DRUMC = "#b5825f"            # sun-faded brick of the upper drum
ROOF = "#a05636"             # terracotta tiles
TILE = "#b06a45"             # pink tile coping of the ruin walls
STONE = "#b3a68c"            # limestone fence, frames, tracery
COBBLE = "#8f8574"           # mixed cobble rubble of the ruins
TRAC = "#d9d2c0"             # white marble tracery
GLASSC = "#23262b"           # near-black openings so the tracery reads
DARK = "#2e2c2a"
METAL = "#4b4e51"            # canopy steel
GOLD = "#c9a12e"
RED = "#8e2f24"              # information sign / icon ground

CX, CY = 2815.79, 2156.0     # drum centre
RB = 6.34                    # body radius
APX, APY = 2811.3, 2156.0    # west apse centre
APR = 3.6
NB, ND = 32, 24              # body / drum facets
PH_B = math.radians(-5.625)  # body facet phase: faces centred on E/N/S/W
PH_D = math.radians(-7.5)    # drum facet phase: windows every 45 deg


def _seg_ring(cx, cy, r, n, a0=0.0):
    return [(cx + r * math.cos(a0 + k * 2 * math.pi / n), cy + r * math.sin(a0 + k * 2 * math.pi / n))
            for k in range(n)]


def _fan(m, mat, w, cu, cv, r, n, color, a0=0.0, a1=math.pi, k=8):
    """Filled half-disc (triangle fan) on wall w; centre (cu, cv), radius r."""
    for i in range(k):
        t0 = a0 + (a1 - a0) * i / k
        t1 = a0 + (a1 - a0) * (i + 1) / k
        p0 = (cu + r * math.cos(t0), cv + r * math.sin(t0))
        p1 = (cu + r * math.cos(t1), cv + r * math.sin(t1))
        m.tri(mat, [w.at(cu, cv, n), w.at(*p0, n), w.at(*p1, n)], None, color)


def _arch_band(m, w, cu, cv, r, n0, n1, color, a0=0.0, a1=math.pi, k=8, t=.13):
    """Band following an arc (arch surround / niche rim)."""
    for i in range(k):
        t0 = a0 + (a1 - a0) * i / k
        t1 = a0 + (a1 - a0) * (i + 1) / k
        p = lambda t, rr: (cu + rr * math.cos(t), cv + rr * math.sin(t))
        m.quad("stone", w.at(*p(t0, r), n1), w.at(*p(t0, r + t), n1),
               w.at(*p(t1, r + t), n1), w.at(*p(t1, r), n1), color)


def tracery_window(m, w, u, v0, ww, hh, lod):
    """Tall arched window, opening already cut: recessed glass, stone surround, tracery."""
    hw = ww / 2
    cv = v0 + hh
    if lod:
        m.panel("glass", w, u - hw, v0, ww, hh + hw, .02, GLASSC)
        return
    _fan(m, "glass", w, u, cv, hw - .02, .015, GLASSC)                          # arch head on the face
    m.panel("glass", w, u - hw + .03, v0, ww - .06, hh, -.12, GLASSC)
    m.block("stone", w, u - hw - .18, v0, .18, hh, .0, .07, TRAC)                # jambs
    m.block("stone", w, u + hw, v0, .18, hh, .0, .07, TRAC)
    m.block("stone", w, u - hw - .18, v0 - .14, ww + .36, .14, .0, .09, STONE)   # sill
    _arch_band(m, w, u, cv, hw, .02, .08, TRAC, k=10, t=.18)                     # arch surround
    m.block("plaster", w, u - .05, v0, .10, hh + hw * .8, .03, .08, TRAC)        # mullion
    m.block("plaster", w, u - hw + .06, cv - .05, ww - .12, .10, .03, .08, TRAC) # transom
    for s in (-1, 1):                                                            # two rings in the head
        cu, cvv = u + s * ww * .24, cv + hw * .36
        for i in range(10):
            t0, t1 = 2 * math.pi * i / 10, 2 * math.pi * (i + 1) / 10
            p = lambda t: (cu + .17 * math.cos(t), cvv + .17 * math.sin(t))
            q = lambda t: (cu + .10 * math.cos(t), cvv + .10 * math.sin(t))
            m.quad("plaster", w.at(*p(t0), .035), w.at(*p(t1), .035), w.at(*q(t1), .035), w.at(*q(t0), .035), TRAC)


def sunburst(m, w, u, v, r, n=.03):
    """Blind niche with radiating rays fanning below the window (photo 1/5)."""
    k = 11
    LIGHT, DARKC = "#bf9370", "#7c4629"
    p = lambda t, rr: (u + rr * math.cos(t), v + rr * math.sin(t))
    for i in range(k):
        t0 = math.pi + math.pi * i / k
        t1 = math.pi + math.pi * (i + 1) / k
        m.quad("brick", w.at(*p(t0, .12), n), w.at(*p(t0, r), n),
               w.at(*p(t1, r), n), w.at(*p(t1, .12), n), LIGHT if i % 2 else DARKC)
    _arch_band(m, w, u, v, r, .0, .05, DARKC, a0=math.pi, a1=2 * math.pi, k=k, t=.09)


def disc(m, mat, cx, cy, z, r, color, k=24):
    """Flat down-facing disc (soffit under the roof overhang)."""
    for i in range(k):
        t0 = 2 * math.pi * i / k
        t1 = 2 * math.pi * (i + 1) / k
        m.tri(mat, [(cx, cy, z),
                    (cx + r * math.cos(t1), cy + r * math.sin(t1), z),
                    (cx + r * math.cos(t0), cy + r * math.sin(t0), z)], None, color)


def curved_wall(m, mat, cx, cy, r, a0, a1, z0, z1, color, skip_poly=None, k=8):
    """Freestanding curved brick wall (chapel ruin); segments inside skip_poly are dropped."""
    for i in range(k):
        t0 = a0 + (a1 - a0) * i / k
        t1 = a0 + (a1 - a0) * (i + 1) / k
        p = (cx + r * math.cos(t0), cy + r * math.sin(t0))
        q = (cx + r * math.cos(t1), cy + r * math.sin(t1))
        mid = (cx + r * math.cos((t0 + t1) / 2), cy + r * math.sin((t0 + t1) / 2))
        if skip_poly and skip_poly.contains(shapely.Point(*mid)):
            continue
        m.wall(mat, Wall(p, q, z0, z1), [], color)


def cone(m, mat, cx, cy, z0, r, z1, a0=None, a1=None, color=None, k=24):
    """Cone, or half-cone when a0/a1 given: triangle fan from ring to apex."""
    pts = []
    for i in range(k + 1):
        t = (2 * math.pi * i / k) if a0 is None else (a0 + (a1 - a0) * i / k)
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t), z0))
    apex = (cx, cy, z1)
    for i in range(k):
        m.tri(mat, [pts[i], pts[i + 1], apex], None, color)


def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    Z = lambda t: zg + t
    ring = [tuple(p[:2]) for p in b.ring]
    brick = P.get("wall_color") or BRICK
    roofc = P.get("roof_color") or ROOF

    if lod == 2:
        m.prism("flat", ring, z0, Z(.1), [], color=STONE)
        m.prism("flat", _seg_ring(CX, CY, RB, 10, PH_B), Z(.4), Z(8.5), [], color=brick)
        m.prism("flat", _seg_ring(CX, CY, RB + .12, 10, PH_B), Z(8.5), Z(8.85), [], color=BRICK2)
        m.prism("flat", _seg_ring(CX, CY, 6.05, 10, PH_D), Z(8.85), Z(12.3), [], color=DRUMC)
        cone(m, "flat", CX, CY, Z(12.6), 6.75, Z(15.0), color=roofc, k=10)
        cone(m, "flat", APX, APY, Z(7.2), 3.75, Z(9.6), math.radians(100), math.radians(260), roofc, k=8)
        curved_wall(m, "flat", APX, APY, APR, math.radians(100), math.radians(260), z0, Z(7.2), brick, k=8)
        return

    gsite = shapely.Polygon(ring)
    apc = shapely.Point(APX, APY)
    body = _seg_ring(CX, CY, RB, NB, PH_B)
    drum = _seg_ring(CX, CY, 6.05, ND, PH_D)

    # ---- plinth and body
    m.prism("stone", _seg_ring(CX, CY, RB + .28, NB, PH_B), z0, Z(.5), [], color=STONE)
    for i in range(NB):
        p, q = body[i], body[(i + 1) % NB]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if shapely.Point(*mid).distance(apc) < APR - .2:
            continue          # opening for the west apse; keep the facet that
                              # overlaps the apse rim so the junction is sealed
        deg = math.degrees(math.atan2(mid[1] - CY, mid[0] - CX)) % 360
        w = Wall(p, q, Z(.4), Z(8.2))
        big = min(abs(deg - a) for a in (0.0, 90.0, 270.0)) < 3.0
        ops = [Opening(w.L / 2 - .675, Z(2.8) - Z(.4), 1.35, 2.6, .14)] if lod == 0 and big else []
        m.wall("brick", w, ops, brick)
        if lod == 0:
            for o in ops:
                tracery_window(m, w, o.u + o.w / 2, o.v, o.w, o.h, 0)
            if big:
                sunburst(m, w, w.L / 2, Z(2.8) - Z(.4) - .06, 1.2)
            elif min(abs(deg - a) for a in (45.0, 135.0, 225.0, 315.0)) < 6.0:   # narrow slits on the diagonals
                m.panel("glass", w, w.L / 2 - .22, Z(3.4) - Z(.4), .44, 1.5, .02, GLASSC)
                m.block("brick", w, w.L / 2 - .34, Z(3.4) - Z(.4) - .1, .68, .1, .0, .05, BRICK2)
        else:
            if big:
                m.panel("glass", w, w.L / 2 - .675, Z(2.8) - Z(.4), 1.35, 3.45, .02, GLASSC)

    # ---- cornice, drum with narrow windows, eaves, cone roof, cross
    m.prism("brick", _seg_ring(CX, CY, RB + .16, NB, PH_B), Z(8.2), Z(8.55), [], bottom=True, color=BRICK2)
    for i in range(ND):
        p, q = drum[i], drum[(i + 1) % ND]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        deg = math.degrees(math.atan2(mid[1] - CY, mid[0] - CX)) % 360
        w = Wall(p, q, Z(8.55), Z(11.7))
        win = min(deg % 45, 45 - deg % 45) < 3.0
        ops = [Opening(w.L / 2 - .3, Z(9.5) - Z(8.55), .6, 1.6, .12)] if lod == 0 and win else []
        m.wall("brick", w, ops, DRUMC)
        if lod == 0 and win:
            for o in ops:
                m.panel("glass", w, o.u, o.v, o.w, o.h + .3, -.10, GLASSC)
                _fan(m, "glass", w, o.u + o.w / 2, o.v + o.h, o.w / 2 - .02, -.10, GLASSC, k=5)
                m.block("brick", w, o.u - .1, o.v - .1, o.w + .2, .1, .0, .05, BRICK2)
                if min(abs(deg - 270), abs(deg - 90)) < 3.0:   # icon of St George in the window
                    m.panel("plastic", w, o.u + .03, o.v + .10, o.w - .06, 1.10, -.08, "#7a2018")
                    _fan(m, "plastic", w, o.u + o.w / 2, o.v + 1.20, o.w / 2 - .05, -.08, "#7a2018", k=6)
                    m.block("metal", w, o.u + o.w / 2 - .03, o.v + .30, .06, .82, -.05, -.03, GOLD)
                    m.block("metal", w, o.u + o.w / 2 - .16, o.v + .76, .32, .06, -.05, -.03, GOLD)
        elif lod and win:
            m.panel("glass", w, w.L / 2 - .3, Z(9.5) - Z(8.55), .6, 1.9, .02, GLASSC)
    m.prism("brick", _seg_ring(CX, CY, 6.4, ND, PH_D), Z(11.7), Z(12.0), [], bottom=True, color=BRICK2)
    cone(m, "roof_tile", CX, CY, Z(12.0), 6.6, Z(15.0), color=roofc, k=24)
    disc(m, "roof_tile", CX, CY, Z(11.97), 6.62, "#6e3f24")   # soffit under the eaves overhang
    m.tube("metal_dark", [(CX, CY, Z(14.95)), (CX, CY, Z(16.0))], .05, sides=6, color=DARK)
    m.tube("metal_dark", [(CX - .28, CY, Z(15.65)), (CX + .28, CY, Z(15.65))], .04, sides=6, color=DARK)

    # ---- west apse: wall, blind arcade, half-cone, gated entrance
    a0, a1 = math.radians(100), math.radians(260)
    apn = 11
    for i in range(apn):
        t0 = a0 + (a1 - a0) * i / apn
        t1 = a0 + (a1 - a0) * (i + 1) / apn
        p = (APX + APR * math.cos(t0), APY + APR * math.sin(t0))
        q = (APX + APR * math.cos(t1), APY + APR * math.sin(t1))
        w = Wall(p, q, Z(.4), Z(7.2))
        tm = math.degrees((t0 + t1) / 2)
        door = abs(tm - 180) < .5
        niche = min(abs(tm - 165.45), abs(tm - 194.55)) < .5
        ops = []
        if lod == 0:
            if niche:
                ops.append(Opening(w.L / 2 - .55, Z(1.6) - Z(.4), 1.1, 2.2, .12))
            if door:
                ops.append(Opening(w.L / 2 - .75, Z(.7) - Z(.4), 1.5, 2.7, .16))
        m.wall("brick", w, ops, brick)
        if lod == 0:
            if niche:
                o = ops[0]
                m.panel("brick", w, o.u, o.v, o.w, o.h + .55, -.10, BRICK2)
                _fan(m, "brick", w, o.u + o.w / 2, o.v + o.h, o.w / 2 - .02, -.10, BRICK2, k=5)
                _arch_band(m, w, o.u + o.w / 2, o.v + o.h, o.w / 2, .0, .05, BRICK2, t=.1, k=5)
            if door:
                o = ops[0]
                m.block("stone", w, o.u - .14, o.v + o.h, o.w + .28, .16, .0, .07, STONE)
                m.panel("door", w, o.u + .06, o.v + .04, o.w - .12, 2.6, -.14, DARK)
                for kk in range(4):
                    m.panel("metal", w, o.u + .25 + kk * .33, o.v + .2, .04, 2.1, -.12, GOLD)
    cone(m, "roof_tile", APX, APY, Z(7.2), 3.75, Z(9.6), a0, a1, roofc, k=10)
    m.block("stone", Wall((APX - APR - .9, APY - 1.2), (APX - APR - .9, APY + 1.2), z0, Z(.55)),
            0, 0, 2.4, .55, 0, .5, STONE)

    # ---- side chapels: curved remains
    curved_wall(m, "brick", 2818.65, 2149.6, 2.2, math.radians(120), math.radians(330), z0, Z(2.4), brick,
                skip_poly=shapely.Point(CX, CY).buffer(RB + .1), k=8)
    curved_wall(m, "brick", 2821.9, 2159.2, 2.2, math.radians(-60), math.radians(60), z0, Z(2.6), brick,
                skip_poly=shapely.Point(CX, CY).buffer(RB + .1), k=8)

    # ---- site fence: low stone wall with coping along the OSM ring
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        if math.dist(p, q) < .4:
            continue
        top = float(ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) + .55
        w = Wall(p, q, z0, top)
        m.wall("stone", w, [], STONE)
        m.block("stone", w, 0, top - z0 - .10, w.L, .16, -.04, .10, "#c2b69c")

    # ---- the 2012 canopy over the west ruins
    P0 = (2807.4, 2164.8)          # outer NW
    P1 = (2808.0, 2162.0)          # inner N
    P2 = (2806.7, 2150.8)          # inner S
    P3 = (2803.4, 2152.8)          # outer S
    lerp = lambda a, bb, t: (a[0] + (bb[0] - a[0]) * t, a[1] + (bb[1] - a[1]) * t)
    rows = []
    for s in (0, .34, .67, 1):
        o, iN = lerp(P3, P0, s), lerp(P2, P1, s)
        zo, zi = Z(6.9), Z(7.6)
        pts = []
        for t in (0, .33, .66, 1):
            x, y = lerp(o, iN, t)
            pts.append((x, y, zo + (zi - zo) * t + .22 * math.sin(math.pi * t)))
        rows.append(pts)
    for a, bb in zip(rows, rows[1:]):
        for k in range(3):
            m.quad("metal_dark", a[k], a[k + 1], bb[k + 1], bb[k], METAL)
    m.tube("metal_dark", [rows[0][0], rows[1][0], rows[2][0], rows[3][0]], .06, sides=6, color=METAL)
    m.tube("metal_dark", [rows[0][3], rows[1][3], rows[2][3], rows[3][3]], .06, sides=6, color=METAL)
    for s in (.12, .5, .88):
        o, iN = lerp(P3, P0, s), lerp(P2, P1, s)
        for t, zz in ((.05, 6.95), (.95, 7.65)):
            x, y = lerp(o, iN, t)
            gz = float(ground(x, y))
            m.tube("metal_dark", [(x, y, gz - .1), (x, y, Z(zz))], .08, sides=6, color=METAL)

    # ---- exposed ruins of the excavation (low walls, column drums)
    if lod == 0:
        ruins = [(2811.5, 2149.3, 18, 3.5, 1.0, "stone", COBBLE), (2815.0, 2148.4, 12, 4.0, .85, "brick", BRICK),
                 (2819.0, 2148.9, -25, 3.0, .9, "stone", "#96826a"),
                 (2825.0, 2152.0, 80, 3.0, .9, "stone", COBBLE), (2824.6, 2154.8, 95, 2.5, .8, "brick", BRICK),
                 (2823.5, 2158.5, 70, 3.0, .9, "stone", "#96826a"),
                 (2810.0, 2164.6, 10, 3.0, .9, "stone", COBBLE), (2812.6, 2164.2, -15, 2.5, .7, "brick", BRICK),
                 (2817.5, 2163.8, 15, 3.5, .85, "brick", BRICK),
                 (2804.9, 2159.8, 70, 3.5, 1.1, "stone", COBBLE), (2805.2, 2153.0, 10, 2.5, .8, "brick", BRICK)]
        for (x, y, rot, ln, hh, mat, col) in ruins:
            if not gsite.contains(shapely.Point(x, y)):
                continue
            gz = float(ground(x, y))
            m.box(mat, (x, y, gz + hh / 2 - .1), (ln, .7, hh + .2), rot, color=col)
            m.box("roof_tile", (x, y, gz + hh + .05), (ln + .12, .84, .12), rot, color=TILE)  # tile coping
        for (x, y, rr, hh) in ((2813.2, 2150.2, .3, .6), (2825.6, 2150.6, .35, .5)):
            if gsite.contains(shapely.Point(x, y)):
                gz = float(ground(x, y))
                m.revolve("stone", [(rr, 0), (rr, hh)], (x, y, gz - .1), sides=10, color=STONE)
        # the information slab of the excavation (photo 1): pale stone stele on a low base
        sx, sy, srot = 2818.6, 2148.4, -18
        if gsite.contains(shapely.Point(sx, sy)):
            gz = float(ground(sx, sy))
            m.box("stone", (sx, sy, gz + .09), (2.0, .62, .18), srot, color="#a89a7e")
            m.box("stone", (sx, sy, gz + .68), (1.7, .30, 1.0), srot, color="#cfc3a4")