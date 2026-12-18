"""Facade clutter: the small things that make a facade real (AC units, pipes, dishes, ...).

Signatures are the ones in docs/CONTRACT.md; every function additionally takes an
optional `lod=0` at the end, for archetypes that render far:
    lod 0  full detail (costs below in triangles)
    lod 1  one plain box / quad, <= 12 tris, no small parts
    lod 2  one "flat" quad, 2 tris (lod 2 meshes may only use material "flat")
Call with lod=1/2 at distance, otherwise a building that calls a part 300 times
would blow its lod 1 / 2 budget.

Parts, lod 0 triangle costs:
    ac_unit(m, w, u, v, r=None, lod=0)     split AC outdoor unit: case, fan grille,
                                           hub, brackets, hose              ~20 tris (limit 40)
    downpipe(m, w, u, v0, v1, lod=0)       rainwater pipe, 6-sided tube with
                                           straps every ~2.4 m              ~20 + 2/strap
    satellite(m, w, u, v, r=None, lod=0)   tilted 12-gon dish, arm + LNB     ~58 tris
    vent(m, x, y, z, r=None, lod=0)        roof chimney: shaft, cap, dark
                                           flue (world x, y, z)             ~32 tris
    patch(m, w, u0, u1, v0, v1, color, t=.06, lod=0)
                                           one flat's insulation wrap; the
                                           t=6 cm edge shows on all sides    10 tris
    cables(m, w, u0, u1, v, r=None, lod=0) 3-4 thin sagging wires + drops    ~36-48 tris
    gas_meter(m, w, u, v, r=None, lod=0)   meter box, door and two pipes    ~16 tris
    wall_lamp(m, w, u, v, r=None, lod=0)   hooded lamp over a door, lens
                                           glows at night ("lamp")          ~10 tris
    flag(m, w, u, v, color=None, r=None, lod=0)
                                           tricolour on an angled pole      ~16 tris
u, v are in the wall frame: u along the wall, v up from w.z0, n outwards.
r = rng(b.id, topic) from the caller; when None a fixed default rng is used.
"""
import math
import numpy as np
from ks import rng

AC_CASE = ("#e9e7e1", "#ddd8cb", "#c9c9c4", "#d6d1c4")     # sun-faded whites, beige, grey
GRILLE = "#5b5c55"                                          # warm grey, not black: a black square reads as a hole
FAN_HUB = "#c9c8c2"
PIPE = (("#8f8c84", "plastic"), ("#d8d5cb", "pvc"), ("#7b6a58", "plastic"), ("#6f7370", "plastic"))
DISH = (("#b9b8b4", "#93928e"), ("#939498", "#74757a"), ("#6e6f72", "#55565a"))   # back is a shade of the front, never black
CABLE = ("#232321", "#3a3a37", "#4b4a46", "#6b6a66")
FLAG = ("#e8e6e0", "#2f7d52", "#b03a30")                    # white, green, red, aged
VENT = (("#a9a59c", "#98948b"), ("#9d6b52", "#8a5d47"))     # concrete grey, weathered brick (photos: chimney rows)


def _rod(m, mat, p0, p1, r, sides, color, caps=True):
    """Straight round rod: ks.mesh.tube geometry, but vectorised into ONE tri call
    (tube's per-point python loop costs ~7 ms; this costs ~0.3 ms - pipes are hot)."""
    a, b = np.array(p0, float), np.array(p1, float)
    d = b - a
    L = float(np.linalg.norm(d))
    if L < 1e-6: return
    d /= L
    u = np.cross(d, [1., 0, 0] if abs(d[2]) > .9 else [0, 0, 1.]); u /= np.linalg.norm(u)
    v = np.cross(d, u)
    t = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    ring = r * (np.outer(np.cos(t), u) + np.outer(np.sin(t), v))     # (sides, 3) offsets
    P0, P1 = a + ring, b + ring
    tris = []
    for k in range(sides):
        q = (k + 1) % sides
        tris += [[P0[k], P0[q], P1[q]], [P0[k], P1[q], P1[k]]]
    if caps:
        tris += [[a, P0[k + 1], P0[k]] for k in range(1, sides - 1)]
        tris += [[b, P0[k], P0[k + 1]] for k in range(1, sides - 1)]
    m.tri(mat, np.array(tris), None, color)


def ac_unit(m, w, u, v, r=None, lod=0):
    r = r or rng("clutter", "ac")
    if lod > 1:
        m.panel("flat", w, u, v, .8, .55, .3, "#dcdad4"); return
    wd, h, d = .7 + .25 * r.random(), .5 + .15 * r.random(), .26 + .06 * r.random()
    c, n0 = AC_CASE[int(r.random() * len(AC_CASE))], .06
    m.block("plastic", w, u, v, wd, h, n0, n0 + d, c)
    if lod: return
    g = min(wd, h) * .66                                           # fan grille, 2 cm proud
    m.panel("metal_dark", w, u + (wd - g) / 2 + (r.random() - .5) * .06, v + (h - g) / 2, g, g, n0 + d + .02, GRILLE)
    m.panel("plastic", w, u + wd / 2 - .09, v + h / 2 - .09, .18, .18, n0 + d + .04, FAN_HUB)   # fan hub / badge
    for k in (.18, .72):                                          # the two mounting rails
        m.panel("metal_dark", w, u + wd * k - .025, v - .06, .05, .06, n0 + d - .01, "#77756e")
    s = .15 + .7 * r.random()                                     # refrigerant hose down the wall
    b = max(v - 1.2, .05)
    if v - b > .3: m.panel("pvc", w, u + wd * s - .025, b, .05, v - b, .025, "#cfcabf")


def downpipe(m, w, u, v0, v1, lod=0):
    if v1 - v0 < .3: return
    r = rng("clutter", "pipe", round(u * 7, 1), round(v0), round(v1))
    if lod > 1:
        m.panel("flat", w, u - .05, v0, .1, v1 - v0, .1, "#9b9890"); return
    col, mat = PIPE[int(r.random() * len(PIPE))]
    if lod:
        m.block(mat, w, u - .045, v0, .09, v1 - v0, .045, .135, col); return
    _rod(m, mat, w.at(u, v0, .09), w.at(u, v1, .09), .045, 6, col)
    for vv in np.arange(v0 + 1.2, v1 - .4, 2.4):                  # straps to the wall
        m.panel("metal_dark", w, u - .055, float(vv), .11, .05, .02, "#63615b")


def satellite(m, w, u, v, r=None, lod=0):
    r = r or rng("clutter", "dish")
    if lod > 1:
        m.panel("flat", w, u - .3, v - .3, .6, .6, .3, "#d5d3cd"); return
    if lod:
        m.block("metal", w, u - .3, v - .3, .6, .6, .1, .3, "#b9b8b4"); return
    el, az = math.radians(30 + 15 * r.random()), math.radians((r.random() * 2 - 1) * 25)
    ce, sa = math.cos(el), math.sin(el)
    N = np.array([w.n[0] * ce + w.d[0] * sa * ce, w.n[1] * ce + w.d[1] * sa * ce, math.sin(el)])
    N /= np.linalg.norm(N)
    C = np.array(w.at(u, v, .32))
    Aa = np.cross([0, 0, 1.], N); Aa /= np.linalg.norm(Aa)
    Bb = np.cross(N, Aa)
    S = 12                                                         # 12-gon: round silhouette, no crumple
    R = .30 + .12 * r.random()
    t = np.linspace(0, 2 * math.pi, S, endpoint=False)
    dirs = np.outer(np.cos(t), Aa) + np.outer(np.sin(t), Bb)
    rimF = C + R * dirs; rimB = rimF - N * .065                    # shallow dish
    Hf, Hb = C - N * .06, C - N * .1
    front, back = DISH[int(r.random() * len(DISH))]
    P, Q, Rr, S2 = rimF, np.roll(rimF, -1, 0), rimB, np.roll(rimB, -1, 0)
    m.tri("plastic", np.concatenate([np.column_stack([P, Q, np.tile(Hf, (S, 1))]),
                                     np.column_stack([Q, P, Rr]), np.column_stack([Q, Rr, S2])]), None, front)
    m.tri("plastic", np.column_stack([S2, Rr, np.tile(Hb, (S, 1))]), None, back)
    _rod(m, "metal_dark", w.at(u, v - .2, .03), Hb + N * .02, .025, 4, "#6a6862", caps=False)
    p = C + N * .2                                                # LNB head
    m.quad("metal_dark", p - (Aa + Bb) * .035, p + (Aa - Bb) * .035, p + (Aa + Bb) * .035, p + (-Aa + Bb) * .035, color="#2c2d2f")


def vent(m, x, y, z, r=None, lod=0):
    r = r or rng("clutter", "vent", round(x), round(y))
    if lod > 1:
        m.polygon("flat", [(x - .3, y - .3), (x + .3, y - .3), (x + .3, y + .3), (x - .3, y + .3)], z + .9, color="#a9a59c"); return
    if lod:
        m.box("concrete", (x, y, z + .5), (.6, .6, 1.0), 0, "#a9a59c", bottom=False); return
    body, cap = VENT[int(r.random() * len(VENT))]                 # concrete grey or weathered brick
    h = 1.0 + .6 * r.random()
    m.box("concrete", (x, y, z + h / 2), (.45, .45, h), 0, body, bottom=False)
    m.box("concrete", (x, y, z + h + .05), (.64, .64, .1), 0, cap, bottom=False)
    _rod(m, "metal_dark", (x, y, z + h + .1), (x, y, z + h + .42), .065, 6, "#4c4b46", caps=False)   # dark flue mouth always: reads as a chimney, not a cube


def patch(m, w, u0, u1, v0, v1, color, t=.06, lod=0):
    if lod > 1:
        m.panel("flat", w, u0, v0, u1 - u0, v1 - v0, t, color); return
    m.block("plaster", w, u0, v0, u1 - u0, v1 - v0, 0, t, color)   # the 6 cm edge shows


def cables(m, w, u0, u1, v, r=None, lod=0):
    if lod: return
    r = r or rng("clutter", "cables")
    L, n = u1 - u0, 3 + int(r.random() * 2)                       # 3-4 thin wires, not one fat rope
    if L < .5: return
    sag = min(.26, .035 * L + .08 * r.random())
    for k in range(n):
        col = CABLE[int(r.random() * len(CABLE))]
        y0 = v - .026 * k
        pts = [(u0 + L * i / 4, y0 - sag * math.sin(math.pi * i / 4)) for i in range(5)]
        for (a, b) in zip(pts, pts[1:]):
            m.quad("rubber", w.at(a[0], a[1] - .017, .035), w.at(b[0], b[1] - .017, .035), w.at(b[0], b[1], .035), w.at(a[0], a[1], .035), color=col)
        for uu, e in ((u0, pts[0]), (u1, pts[-1])):               # drops to the next floor
            m.panel("rubber", w, uu - .011, e[1] - 1.1, .022, 1.1, .035, col)


def gas_meter(m, w, u, v, r=None, lod=0):
    r = r or rng("clutter", "gas")
    if lod > 1:
        m.panel("flat", w, u, v, .4, .5, .12, "#7d8078"); return
    col = ("#7d8078", "#8a8d86", "#6e7a70")[int(r.random() * 3)]
    if lod:
        m.block("plastic", w, u, v, .42, .52, .02, .14, col); return
    m.block("plastic", w, u, v, .42, .52, .02, .14, col)
    m.panel("metal_dark", w, u + .04, v + .06, .34, .4, .16, "#565a54")
    for k in (.08, .3):
        m.panel("metal", w, u + k, v - 1.6, .03, 1.6, .03, "#8f8c84")


def wall_lamp(m, w, u, v, r=None, lod=0):
    if lod > 1: return
    if lod:
        m.block("metal_dark", w, u, v, .16, .09, .01, .13, "#4c4b47"); return
    q = lambda a, b, n: w.at(u + a, v + b, n)                     # hood: open bottom, lens closes it
    m.quad("metal_dark", q(.01, .09, .02), q(.01, .09, .12), q(.15, .09, .12), q(.15, .09, .02), color="#4c4b47")
    m.quad("metal_dark", q(.01, 0, .12), q(.15, 0, .12), q(.15, .09, .12), q(.01, .09, .12), color="#4c4b47")
    m.quad("metal_dark", q(.01, 0, .02), q(.01, 0, .12), q(.01, .09, .12), q(.01, .09, .02), color="#4c4b47")
    m.quad("metal_dark", q(.15, 0, .12), q(.15, 0, .02), q(.15, .09, .02), q(.15, .09, .12), color="#4c4b47")
    m.quad("lamp", q(.01, 0, .02), q(.15, 0, .02), q(.15, 0, .12), q(.01, 0, .12), color="#ffe9b8")


def flag(m, w, u, v, color=None, r=None, lod=0):
    if lod > 1:
        m.panel("flat", w, u, v, .9, .6, .5, color or "#b03a30"); return
    if lod or color:
        m.panel("fabric", w, u, v, .9, .6, .5, color or "#c8c4bc"); return
    _rod(m, "metal", w.at(u, v, .04), w.at(u + .1, v + .25, .8), .015, 4, "#8f8c84", caps=False)
    m.panel("metal_dark", w, u - .04, v - .04, .1, .1, .02, "#5f5d57")
    T = w.at(u + .1, v + .25, .8)
    E = np.array([w.d[0], w.d[1], 0.]); E /= np.linalg.norm(E)    # flag flies along the wall direction
    for k in range(3):
        z0, z1 = T[2] - .2 * k, T[2] - .2 * (k + 1)
        m.quad("fabric", T, [T[0] + E[0] * .85, T[1] + E[1] * .85, z0 - .1],
               [T[0] + E[0] * .85, T[1] + E[1] * .85, z1 - .1], [T[0], T[1], z1], color=FLAG[k])


def demo(m):
    from ks import Wall
    w = Wall((0, 0), (20, 0), 0, 6); m.wall("plaster", w, color="#d8cdb4")
    m.polygon("flat", [(0, 0), (20, 0), (20, 2), (0, 2)], 6, color="#8b8a86")
    patch(m, w, 12.4, 15.6, 3.0, 5.7, "#e3c987"); patch(m, w, 16.0, 19.5, 3.0, 5.7, "#e8e6e0")
    patch(m, w, 12.4, 15.6, .3, 2.7, "#cfd8cc")
    ac_unit(m, w, 2.0, 1.0, rng("demo", 1)); ac_unit(m, w, 4.6, 3.8, rng("demo", 2)); ac_unit(m, w, 8.2, 1.0, rng("demo", 3))
    downpipe(m, w, 11.6, 0, 6)
    satellite(m, w, 13.8, 4.9, rng("demo", 0)); satellite(m, w, 18.0, 2.2, rng("demo", 6))
    cables(m, w, .4, 7.0, 5.4, rng("demo", 6))
    gas_meter(m, w, 9.8, 1.2, rng("demo", 7))
    wall_lamp(m, w, 10.6, 2.4, rng("demo", 8))
    flag(m, w, .7, 4.4, r=rng("demo", 9))
    vent(m, 17.5, 1.0, 6, rng("demo", 10))