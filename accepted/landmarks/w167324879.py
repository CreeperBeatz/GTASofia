"""Св. Николай Софийски (w167324879), Пиротска 76 / Опълченска, Centre.

The Serbian-style church from the four reference photos (cityphotos/w167324879_*):
a wide cream-plastered hall with horizontal red-brick stripe bands over a stone
plinth, low hipped dark roof; a tall central drum (two tiers of tall arched
windows) under a copper-green dome and gold cross; two octagonal corner towers
flanking the west front with their own small domes; the west front carries a
great arched recess with three tall arched windows framed by a painted ceramic
frieze, a columned porch with steps, and a gable crown; the south facade has a
smaller two-column porch and tall arched windows with carved relief panels and
rosette medallions; a broad hipped-roofed annex wraps the east end.

Params: wall_color, accent (brick stripes), roof_color, dome_color."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, ground
from parts.roofs import pitched_roof, Bld
from parts.clutter import downpipe

CREAM = "#e7ddc3"        # sun-faded cream plaster
BRICK = "#8a4a3c"        # dusty, sun-faded brick stripe bands
STONE = "#cfc3ab"        # carved trim
PLINTH = "#8f8370"       # grey-brown stone base (darker: calms the speckle)
TRIMW = "#ece5d2"        # white cornice
DOME_C = "#5f968a"       # copper green
ROOF_C = "#565f55"       # dark grey-green metal roof
FRAME = "#6f3d2e"        # reddish-brown window frames
GLASSD = "#3e4c58"       # dark window glass
DOOR = "#43301f"
FZ_G = "#3f7050"         # ceramic frieze: green
FZ_R = "#a3402e"         # ... red
FZ_W = "#e9e3d2"         # ... white
GOLD = "#c39a45"

BW, BH = 1.04, .32       # stripe period, stripe height
WALL_H = 11.75           # eaves above zg


def _part(b, sfx):
    for p in b.parts or []:
        if p["id"].endswith(sfx):
            return p
    return None


def _circ(ring):
    c = np.array([[x, y] for x, y in ring]).mean(0)
    R = float(np.mean(np.linalg.norm(np.array(ring) - c, axis=1)))
    return c, R


def _poly_ring(ring, sides, rot=0.0):
    c, R = _circ(ring)
    return [(c[0] + R * math.cos(t + rot), c[1] + R * math.sin(t + rot))
            for t in np.linspace(0, 2 * math.pi, sides + 1)[:-1]], c, R


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _striped(m, ringbuf, zs, ztop, color, mat="brick"):
    """Horizontal brick bands from zs up to ztop at the buffered outline."""
    zb = zs
    while zb + BH <= ztop:
        m.prism(mat, ringbuf, zb, zb + BH, walls=True, top=False, color=color)
        zb += BW


def _arch(m, w, u, v, ww, wh, frame, glass=GLASSD, lod=0, band=STONE, bw=.14):
    """Arched window painted on the wall: fan glass, arch band, jambs, sill."""
    if lod >= 1:
        m.panel("glass", w, u, v, ww, wh, .02, glass)
        return
    rh = wh - ww / 2
    m.panel("glass", w, u, v, ww, rh, .025, glass)
    cu, cv, R = u + ww / 2, v + rh, ww / 2
    aa = np.linspace(0, math.pi, 7)
    tri = []
    for i in range(6):
        tri += [w.at(cu, cv, .025),
                w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), .025),
                w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), .025)]
    m.tri("glass", np.array(tri), None, glass)
    ab = np.linspace(0, math.pi, 11)
    for i in range(10):
        m.quad("stone",
               w.at(cu + R * math.cos(ab[i]), cv + R * math.sin(ab[i]), .05),
               w.at(cu + (R + bw) * math.cos(ab[i]), cv + (R + bw) * math.sin(ab[i]), .05),
               w.at(cu + (R + bw) * math.cos(ab[i + 1]), cv + (R + bw) * math.sin(ab[i + 1]), .05),
               w.at(cu + R * math.cos(ab[i + 1]), cv + R * math.sin(ab[i + 1]), .05), band)
    m.block("stone", w, u - bw, v, bw, rh, .02, .08, band)          # jambs
    m.block("stone", w, u + ww, v, bw, rh, .02, .08, band)
    m.block("wood", w, u - .02, v - .06, ww + .04, .08, .03, .1, frame)   # sill
    # thin frame around the glass
    m.block("wood", w, u + ww * .5 - .03, v, .06, rh, .03, .07, frame)


def _rosette(m, w, u, v, r, lod=0):
    if lod >= 1:
        return
    for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
        a2 = a + math.pi / 4
        m.quad("stone",
               w.at(u + r * .55 * math.cos(a), v + r * .55 * math.sin(a), .06),
               w.at(u + r * math.cos(a), v + r * math.sin(a), .06),
               w.at(u + r * math.cos(a2), v + r * math.sin(a2), .06),
               w.at(u + r * .55 * math.cos(a2), v + r * .55 * math.sin(a2), .06), STONE)
    m.panel("stone", w, u - r * .3, v - r * .3, r * .6, r * .6, .07, FZ_R)


def _relief(m, w, u, v, wd, h, lod=0):
    """Carved stone panel with recessed field, under a window."""
    if lod >= 1:
        return
    t = .12
    m.block("stone", w, u - t, v - t, wd + 2 * t, h + 2 * t, .02, .09, STONE)
    m.panel("plaster", w, u, v, wd, h, .1, "#d8cdb2")
    m.panel("plaster", w, u + wd * .2, v + h * .2, wd * .6, h * .6, .105, "#cfc3a8")


def _frieze(m, w, u0, u1, v, h, lod=0):
    """Painted ceramic band: green with red/white diamonds."""
    if lod >= 1:
        m.panel("plaster", w, u0, v, u1 - u0, h, .05, FZ_G)
        return
    m.panel("plaster", w, u0, v, u1 - u0, h, .05, FZ_G)
    n = max(1, int((u1 - u0) / .62))
    s = (u1 - u0) / n
    for k in range(n):
        uc = u0 + s * (k + .5)
        col = FZ_R if k % 2 == 0 else FZ_W
        d = min(.13, h * .3)
        m.quad("plaster", w.at(uc - d, v + h / 2, .06), w.at(uc, v + h / 2 - d, .06),
               w.at(uc + d, v + h / 2, .06), w.at(uc, v + h / 2 + d, .06), col)


def _cross(m, x, y, z, s, mat=GOLD):
    m.tube("metal", [(x, y, z), (x, y, z + 1.35 * s)], .045 * s, 6, mat)
    m.tube("metal", [(x - .28 * s, y, z + .82 * s), (x + .28 * s, y, z + .82 * s)], .04 * s, 6, mat)
    m.tube("metal", [(x - .17 * s, y, z + .38 * s), (x + .17 * s, y, z + .38 * s)], .035 * s, 6, mat)


def _dome(m, x, y, z, R, prof_k, sides, color=DOME_C):
    prof = [(R * a, R * h) for a, h in prof_k]
    m.revolve("roof_metal", prof, (x, y, z), sides=sides, color=color)


DOME_PROF = [(1.0, 0), (.99, .16), (.93, .34), (.8, .52), (.6, .68), (.32, .84), (.09, .95), (.015, 1.0)]


def _porch(m, w, u, zg, lod, big=True):
    """Columned entrance porch on wall w (z0 = ground), centred at u."""
    if big:
        pw, pd, ch, cr = 6.2, 2.6, 4.2, .26
        cols = (-2.1, 2.1)
    else:
        pw, pd, ch, cr = 3.4, 1.6, 3.2, .2
        cols = (-1.15, 1.15)
    # platform
    m.block("stone", w, u - pw / 2 - .15, 0, pw + .3, .5, .02, pd + .15, PLINTH)
    # steps up the front (3 broad steps to the platform)
    for k in range(3):
        m.block("stone", w, u - pw / 2 - .25 - k * .2, .5 - (k + 1) * .17,
                pw + .5 + k * .4, .17, .02, pd + .35 + k * .35, "#aca391")
    # door
    dw = 2.0 if big else 1.7
    dv = .5
    m.panel("door", w, u - dw / 2, dv, dw, 2.9, .03, DOOR)
    if lod == 0:
        cu, cv, R = u, dv + 2.9 - dw / 2, dw / 2
        aa = np.linspace(0, math.pi, 7)
        tri = []
        for i in range(6):
            tri += [w.at(cu, cv, .035),
                    w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), .035),
                    w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), .035)]
        m.tri("door", np.array(tri), None, DOOR)
        m.panel("glass", w, u - dw / 2 + .18, dv + 1.5, dw - .36, 1.1, .045, "#6d7d8a")
    if lod >= 2:
        return
    # columns: grey stone shafts on plinths
    for cx in (u + cols[0], u + cols[1], u + cols[0] * .55, u + cols[1] * .55) if big else (u + cols[0], u + cols[1]):
        m.tube("stone", [w.at(cx, .5, pd - .4), w.at(cx, .5 + ch, pd - .4)], cr, 8, "#a2937c")
        m.block("stone", w, cx - cr - .09, .5, 2 * cr + .18, .16, pd - .4 - cr - .09, pd - .4 + cr + .09, "#8f8168")
        m.block("stone", w, cx - cr - .12, .5 + ch, 2 * cr + .24, .2, pd - .4 - cr - .12, pd - .4 + cr + .12, "#8f8168")
    # entablature + cornice
    ev = .5 + ch + .2
    m.block("plaster", w, u - pw / 2, ev, pw, .5, .02, pd, CREAM)
    m.block("plaster", w, u - pw / 2 - .12, ev + .5, pw + .24, .18, .02, pd + .12, TRIMW)
    # segmental arch canopy on top: a flat arch band in front of the porch
    R = (pw / 2 + .1)
    rise = 1.0 if big else .6
    ab = np.linspace(0, math.pi, 9)
    pts = [(R * math.cos(a), ev + .68 + rise * math.sin(a)) for a in ab]
    for i in range(8):
        _tri_edge(m, w, pts[i], pts[i + 1], .2, TRIMW, n=pd - .05)
    _cross(m, w.at(u, 0, pd - .2)[0], w.at(u, 0, pd - .2)[1], w.at(u, ev + .68 + rise + .1, pd - .2)[2], .55)


def _hood_door(m, w, u, zg, lod):
    """Arched entrance door with a stone surround, half-cylinder hood and steps."""
    dw, dh = 2.1, 2.6
    dv = .5
    top = dv + dh + dw / 2
    # stone surround
    m.block("stone", w, u - dw / 2 - .34, dv - .5, .34, dh + .84, .02, .16, STONE)
    m.block("stone", w, u + dw / 2, dv - .5, .34, dh + .84, .02, .16, STONE)
    m.panel("door", w, u - dw / 2, dv, dw, dh, .03, DOOR)
    if lod == 0:
        cu, cv, R = u, dv + dh, dw / 2
        aa = np.linspace(0, math.pi, 7)
        tri = []
        for i in range(6):
            tri += [w.at(cu, cv, .035),
                    w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), .035),
                    w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), .035)]
        m.tri("door", np.array(tri), None, DOOR)
        ab = np.linspace(0, math.pi, 9)
        for i in range(8):
            m.quad("stone",
                   w.at(cu + R * math.cos(ab[i]), cv + R * math.sin(ab[i]), .05),
                   w.at(cu + (R + .3) * math.cos(ab[i]), cv + (R + .3) * math.sin(ab[i]), .05),
                   w.at(cu + (R + .3) * math.cos(ab[i + 1]), cv + (R + .3) * math.sin(ab[i + 1]), .05),
                   w.at(cu + R * math.cos(ab[i + 1]), cv + R * math.sin(ab[i + 1]), .05), STONE)
    if lod >= 1:
        return
    # steps up to the door
    for k in range(3):
        m.block("stone", w, u - dw / 2 - .45 - k * .18, .5 - (k + 1) * .17,
                dw + .9 + k * .36, .17, .02, 1.0 + k * .3, "#aca391")
    # hood: half-cylinder shell over the door, standing off the wall
    R = dw / 2 + .5
    zc = top + .12
    aa = np.linspace(0, math.pi, 9)
    pts_out = [(u + R * math.cos(a), zc + R * .7 * math.sin(a)) for a in aa]
    for i in range(8):
        (u0, v0), (u1, v1) = pts_out[i], pts_out[i + 1]
        m.quad("plaster", w.at(u0, v0, .04), w.at(u1, v1, .04),
               w.at(u1, v1, 1.1), w.at(u0, v0, 1.1), "#d8cfb8")
    m.block("plaster", w, u - R - .1, zc + R * .66, 2 * R + .2, .2, .02, 1.16, TRIMW)


def build(b, m, lod, r, P):
    zg, z0 = b.zg, b.z0
    cream = P.get("wall_color") or CREAM
    brick = P.get("accent") or BRICK
    roofc = P.get("roof_color") or ROOF_C
    domec = P.get("dome_color") or DOME_C

    main = _ccw([tuple(p[:2]) for p in _part(b, "623115194")["ring"]])
    buf = lambda t: list(Polygon(main).buffer(t, join_style=2, mitre_limit=3).exterior.coords)[:-1]

    if lod == 2:
        m.prism("flat", main, z0, zg + WALL_H, top=True, color=cream)
        m.prism("flat", buf(.05), zg, zg + 1.3, walls=True, top=False, color=PLINTH)
        for sfx in ("625003315", "623115191"):
            p = _part(b, sfx)
            ring, c, R = _poly_ring(p["ring"], 6)
            m.prism("flat", ring, zg + 10, zg + p["height"], walls=True, top=True, color=cream)
            m.revolve("flat", [(R * .95, 0), (R * .5, R * .9), (.02, R * 1.0)],
                      (c[0], c[1], zg + p["height"]), sides=6, color=domec)
        for sfx in ("623115195", "623115196"):
            p = _part(b, sfx)
            ring, c, R = _poly_ring(p["ring"], 6)
            m.prism("flat", ring, zg + 10, zg + 18, walls=True, top=True, color=cream)
            m.revolve("flat", [(R * .9, 0), (R * .4, R * .8), (.02, R * .9)],
                      (c[0], c[1], zg + 18), sides=6, color=domec)
        for sfx in ("623115198", "623115199", "623115200"):
            p = _part(b, sfx)
            ring = _ccw([tuple(q[:2]) for q in p["ring"]])
            m.prism("flat", ring, z0, zg + p["height"] - 1.2, top=True, color=cream)
        return

    # ---------------------------------------------------------------- main hall
    for i in range(len(main)):
        p, q = np.array(main[i]), np.array(main[(i + 1) % len(main)])
        if math.dist(p, q) < .05:
            continue
        m.wall("plaster", Wall(p, q, z0, zg + WALL_H), color=cream)
    m.prism("stone", buf(.07), z0, zg + 1.35, walls=True, top=False, color=PLINTH)
    _striped(m, buf(.05), zg + 1.7, zg + 10.6, brick)
    _frieze_ring(m, buf(.10), zg, lod, cream)
    m.prism("plaster", buf(.17), zg + 11.35, zg + WALL_H, walls=True, top=False, color=TRIMW)
    # roof over the convex hull: the data ring's tiny corner jogs break the eave-plane solver
    roofring = list(Polygon(main).convex_hull.exterior.coords)[:-1]
    pitched_roof(m, Bld(roofring, z0, zg + WALL_H, zg), zg + WALL_H, lod, r,
                 kind="hipped", pitch=22, overhang=.4, color=roofc, chimneys=0)

    # side-wall arched windows (south and north faces only)
    front, sporch = _front_and_south(b, main)
    for i in range(len(main)):
        p, q = np.array(main[i]), np.array(main[(i + 1) % len(main)])
        w = Wall(p, q, zg, zg + WALL_H)
        if w.L < 3.2:
            continue
        n = w.n
        if n[1] < -.6 or n[1] > .6:
            k = max(1, round(w.L / 3.6))
            for j in range(k):
                uc = (j + .5) * w.L / k
                if sporch is not None and sporch[0] == i and abs(uc - sporch[1]) < 3.8:
                    continue
                _arch(m, w, uc - .675, 3.3, 1.35, 3.9, FRAME, lod=lod)

    # ---------------------------------------------------------------- east annexes
    for sfx in ("623115200", "623115198", "623115199"):
        p = _part(b, sfx)
        if not p:
            continue
        ring = _ccw([tuple(q[:2]) for q in p["ring"]])
        ph = p["height"]
        for i in range(len(ring)):
            pa, qa = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            if math.dist(pa, qa) < .05:
                continue
            w = Wall(pa, qa, z0, zg + ph - 1.25)
            m.wall("plaster", w, color=cream)
            if w.L > 3.4 and w.n[1] * -1 > -.99 and abs(w.n[0]) + abs(w.n[1]) > .5:
                k = max(1, round(w.L / 4.4))
                for j in range(k):
                    uc = (j + .5) * w.L / k - .6
                    _arch(m, w, uc, 2.2, 1.2, 2.8, FRAME, lod=lod)
        _striped(m, list(Polygon(ring).buffer(.05, join_style=2).exterior.coords)[:-1], zg + 1.7, zg + ph - 2.6, brick)
        m.prism("stone", list(Polygon(ring).buffer(.07, join_style=2).exterior.coords)[:-1], z0, zg + 1.35, walls=True, top=False, color=PLINTH)
        pitched_roof(m, Bld(ring, z0, zg + ph - 1.25, zg), zg + ph - 1.25, lod, r,
                     kind="hipped", pitch=24, overhang=.3, color=roofc, chimneys=0)

    # ---------------------------------------------------------------- central drum
    p = _part(b, "625003315")
    ring, c, R = _poly_ring(p["ring"], 12 if lod == 0 else 8, rot=math.pi / 12)
    m.prism("plaster", ring, zg + 9.5, zg + 20.0, walls=True, top=True, color=cream)
    _striped(m, [(c[0] + (R + .05) * math.cos(t), c[1] + (R + .05) * math.sin(t))
                 for t in np.linspace(0, 2 * math.pi, 13)[:-1]], zg + 13.6, zg + 19.4, brick)
    m.prism("plaster", [(c[0] + (R + .28) * math.cos(t), c[1] + (R + .28) * math.sin(t))
                        for t in np.linspace(0, 2 * math.pi, 13)[:-1]], zg + 19.5, zg + 20.05, walls=True, top=True, color=TRIMW)
    if lod == 0:
        for i in range(12):
            w = Wall(ring[i], ring[(i + 1) % 12], zg + 15.9, zg + 19.4)
            _arch(m, w, w.L / 2 - .5, .1, 1.0, 3.3, FRAME)
    p = _part(b, "623115191")
    ring2, c2, R2 = _poly_ring(p["ring"], 12 if lod == 0 else 8)
    m.prism("plaster", ring2, zg + 20.0, zg + 24.55, walls=True, top=True, color=cream)
    _striped(m, [(c2[0] + (R2 + .05) * math.cos(t), c2[1] + (R2 + .05) * math.sin(t))
                 for t in np.linspace(0, 2 * math.pi, 13)[:-1]], zg + 20.6, zg + 24.0, brick)
    m.prism("plaster", [(c2[0] + (R2 + .24) * math.cos(t), c2[1] + (R2 + .24) * math.sin(t))
                        for t in np.linspace(0, 2 * math.pi, 13)[:-1]], zg + 24.35, zg + 24.75, walls=True, top=True, color=TRIMW)
    if lod == 0:
        for i in range(12):
            w = Wall(ring2[i], ring2[(i + 1) % 12], zg + 20.9, zg + 24.3)
            _arch(m, w, w.L / 2 - .5, .1, 1.0, 3.2, FRAME)
    _dome(m, c2[0], c2[1], zg + 24.7, R2 + .18, DOME_PROF, 14 if lod == 0 else 8, domec)
    if lod == 0:
        _cross(m, c2[0], c2[1], zg + 24.7 + (R2 + .18) * 1.0 + .1, .95)

    # ---------------------------------------------------------------- corner towers
    for sfx_o, sfx_d in (("623115195", "623115193"), ("623115196", "625281982")):
        po = _part(b, sfx_o)
        if not po:
            continue
        ring, c, R = _poly_ring(po["ring"], 8, rot=math.pi / 8)
        m.prism("plaster", ring, zg + 9.5, zg + 17.8, walls=True, top=True, color=cream)
        _striped(m, [(c[0] + (R + .05) * math.cos(t), c[1] + (R + .05) * math.sin(t))
                     for t in np.linspace(0, 2 * math.pi, 9)[:-1]], zg + 12.6, zg + 17.2, brick)
        m.prism("plaster", [(c[0] + (R + .26) * math.cos(t), c[1] + (R + .26) * math.sin(t))
                            for t in np.linspace(0, 2 * math.pi, 9)[:-1]], zg + 17.7, zg + 18.2, walls=True, top=True, color=TRIMW)
        if lod == 0:
            for i in range(8):
                w = Wall(ring[i], ring[(i + 1) % 8], zg + 14.6, zg + 17.6)
                _arch(m, w, w.L / 2 - .4, .1, .8, 2.8, FRAME)
        Rb = R - .3
        m.prism("plaster", [(c[0] + Rb * math.cos(t), c[1] + Rb * math.sin(t))
                            for t in np.linspace(0, 2 * math.pi, 9)[:-1]], zg + 18.2, zg + 19.1, walls=True, top=True, color=cream)
        _dome(m, c[0], c[1], zg + 19.1, Rb + .12, DOME_PROF, 10 if lod == 0 else 6, domec)
        if lod == 0:
            _cross(m, c[0], c[1], zg + 19.1 + (Rb + .12) + .08, .6)

    # ---------------------------------------------------------------- west front
    if front is not None:
        _west_front(m, _wall_at(main, front[0], z0, zg + WALL_H), front[1], zg, lod, cream)
        p, q = np.array(main[front[0]]), np.array(main[(front[0] + 1) % len(main)])
        _hood_door(m, Wall(p, q, zg, zg + WALL_H), front[1], zg, lod)
    if sporch is not None:
        p, q = np.array(main[sporch[0]]), np.array(main[(sporch[0] + 1) % len(main)])
        _porch(m, Wall(p, q, zg, zg + WALL_H), sporch[1], zg, lod, big=True)
    if lod == 0:
        _downpipes(m, main, zg)


def _frieze_ring(m, ringbuf, zg, lod, cream):
    """Green ceramic frieze + cornice lip all around, under the white cornice."""
    m.prism("plaster", ringbuf, zg + 10.85, zg + 11.32, walls=True, top=False, color=FZ_G)
    m.prism("plaster", ringbuf, zg + 11.32, zg + 11.42, walls=True, top=False, color=FZ_R)
    n = len(ringbuf)
    if lod == 0:
        for i in range(n):
            p, q = np.array(ringbuf[i]), np.array(ringbuf[(i + 1) % n])
            L = math.dist(p, q)
            if L < .8:
                continue
            w = Wall(p, q, zg, zg + 1)
            cnt = max(1, int(L / .62))
            s = L / cnt
            for k in range(cnt):
                u0 = k * s
                d = .12
                m.quad("plaster", w.at(u0 + s / 2 - d, 11.085, .105), w.at(u0 + s / 2, 11.085 - d, .105),
                       w.at(u0 + s / 2 + d, 11.085, .105), w.at(u0 + s / 2, 11.085 + d, .105),
                       FZ_R if k % 2 == 0 else FZ_W)


def _west_front(m, w, uc, zg, lod, cream=CREAM):
    """Great arched recess with three windows, on the west-front wall."""
    if lod >= 1:
        _arch(m, w, uc - 2.4, 5.1, 4.8, 2.6, FRAME, lod=lod, band=STONE, bw=.2)
        return
    # recessed arched field
    R = 2.4
    v0, vt = 5.0, 7.7
    m.panel("plaster", w, uc - R, v0, 2 * R, vt - v0, .02, "#c8bc9d")
    aa = np.linspace(0, math.pi, 13)
    tri = []
    for i in range(12):
        tri += [w.at(uc, vt, .02),
                w.at(uc + R * math.cos(aa[i]), vt + R * math.sin(aa[i]), .02),
                w.at(uc + R * math.cos(aa[i + 1]), vt + R * math.sin(aa[i + 1]), .02)]
    m.tri("plaster", np.array(tri), None, "#c8bc9d")
    # ceramic frieze along the recess arch
    ab = np.linspace(0, math.pi, 15)
    for i in range(14):
        a0, a1 = ab[i], ab[i + 1]
        col = (FZ_G, FZ_R, FZ_W)[i % 3]
        m.quad("plaster",
               w.at(uc + R * math.cos(a0), vt + R * math.sin(a0), .05),
               w.at(uc + R * math.cos(a1), vt + R * math.sin(a1), .05),
               w.at(uc + (R + .3) * math.cos(a1), vt + (R + .3) * math.sin(a1), .05),
               w.at(uc + (R + .3) * math.cos(a0), vt + (R + .3) * math.sin(a0), .05), col)
    # shadowed stone jambs + sill around the recess (darker than STONE: reads as depth)
    m.block("stone", w, uc - R - .22, v0 - .1, .22, vt - v0 + .1, .02, .1, "#a3947a")
    m.block("stone", w, uc + R, v0 - .1, .22, vt - v0 + .1, .02, .1, "#a3947a")
    m.block("stone", w, uc - R - .22, v0 - .22, 2 * R + .44, .14, .02, .12, "#a3947a")
    # three arched windows inside the recess, dark glass so they read as openings
    _arch(m, w, uc - 1.85, 5.35, 1.0, 2.6, FRAME, glass="#333e4a")
    _arch(m, w, uc + .85, 5.35, 1.0, 2.6, FRAME, glass="#333e4a")
    _arch(m, w, uc - .75, 5.35, 1.5, 3.5, FRAME, glass="#333e4a")
    # small oculus with cross in the arch head
    zc = vt + R * .55
    m.panel("stone", w, uc - .28, zc - .28, .56, .56, .04, TRIMW)
    m.panel("plaster", w, uc - .2, zc - .2, .4, .4, .05, FZ_R)
    # flanking carved relief panels with cross + medallion above (photo 2)
    for sgn in (-1, 1):
        pu = uc + sgn * 3.9 - .65
        _relief(m, w, pu, 1.7, 1.3, 3.4, lod)
        _rosette(m, w, uc + sgn * 3.9, 6.4, .34, lod)
    # gable crown above the eaves (sits on the cornice top, in front of the roof)
    g = 2.2
    vb = WALL_H + .30            # z0-based: cornice top
    m.tri("plaster", np.array([w.at(uc - 3.3, vb, .05), w.at(uc + 3.3, vb, .05), w.at(uc, vb + g, .05)]), None, cream)
    _tri_edge(m, w, (uc - 3.3, vb), (uc, vb + g), .18, TRIMW, n=.07)
    _tri_edge(m, w, (uc + 3.3, vb), (uc, vb + g), .18, TRIMW, n=.07)
    _cross(m, w.at(uc, 0, .07)[0], w.at(uc, 0, .07)[1], w.at(uc, vb + g, .07)[2] + .05, .5)


def _tri_edge(m, w, a, b, t, color, n=.06):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plaster", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def _front_and_south(b, main):
    """(west-front edge index, u) and (south edge index, u) from the mapped entrances."""
    front = sporch = None
    for e in b.entrances or []:
        R = b.ring
        p, q = np.array(R[e["edge"]]), np.array(R[(e["edge"] + 1) % len(R)])
        d = (q - p) / np.linalg.norm(q - p)
        pt = p + d * e["at"]
        best = None
        for i in range(len(main)):
            pa, qa = np.array(main[i]), np.array(main[(i + 1) % len(main)])
            w = Wall(pa, qa, 0, 1)
            if w.L < 3:
                continue
            proj = float(np.clip((pt - w.p) @ w.d, 0, w.L))
            dist = float(np.linalg.norm(w.p + w.d * proj - pt))
            if best is None or dist < best[0]:
                best = (dist, i, w)
        if best and best[0] < 1.5:
            i, w = best[1], best[2]
            uc = float(np.clip((pt - w.p) @ w.d, 1.5, w.L - 1.5))
            if w.n[0] < -.5:
                front = (i, uc)
            elif w.n[1] < -.5:
                sporch = (i, uc)
    if front is None:  # fallback: the long west-facing wall
        for i in range(len(main)):
            pa, qa = np.array(main[i]), np.array(main[(i + 1) % len(main)])
            w = Wall(pa, qa, 0, 1)
            if w.L > 6 and w.n[0] < -.7:
                front = (i, w.L / 2)
                break
    return front, sporch


def _wall_at(main, i, z0, z1):
    p, q = np.array(main[i]), np.array(main[(i + 1) % len(main)])
    return Wall(p, q, z0, z1)


def _downpipes(m, main, zg):
    for i in range(len(main)):
        pa, qa = np.array(main[i]), np.array(main[(i + 1) % len(main)])
        w = Wall(pa, qa, zg, zg + 10.8)
        if w.L > 8 and w.n[0] < -.6:
            downpipe(m, w, .3, 0, 10.8, lod=0)
            break