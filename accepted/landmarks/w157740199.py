"""Национален археологически институт с музей (Съборна 2) - the 1848 former women's
hamam, one of the oldest public buildings in Sofia. Ottoman-Bulgarian banded
masonry: courses of red-brown brick alternating with lighter dressed-stone rows
wrap the whole 43 x 34 m block. Two storeys of round-arched windows with stone
architravs and dark glazed glass, a raised central risalit on the NNW front with
a segmental (curved) pediment, an oculus and the tall ribbed zinc dome behind
it; nine domes (3x3 rows of bath-hall rotundas) rise from the flat zinc roof,
the front-centre one the tallest with a Bulgarian flag. A stone portal with dark
wood doors carries the gilded "АРХЕОЛОГИЧЕСКИ МУЗЕЙ" sign; ancient reliefs and
epitaph stelae stand in the forecourt.

Wall-local v is measured from b.z0 (below ground); absolute z = z0 + v.
Params: wall_color, accent (sign letters), roof_color."""
import math
import numpy as np
from ks import Wall, Opening, rng
from arch.utility import _ccw, _tint, walls
from parts.clutter import wall_lamp

MIX = "#75604c"           # lod1/2 blended brick-and-stone colour
BRICK = "#74604f"         # weathered brown brick (near-uniform wall, as in photos)
STONE = "#7c6b57"         # dressed-stone course, barely lighter than brick
TRIM = "#9d9078"          # architravs, sills, cornices
PLINTH = "#8e7f68"
ZINC = "#82878b"          # domes and roof
ZINC_D = "#666c70"
GLASS = "#333b44"         # dark grey-blue glass
FRAME = "#4c463c"         # muted bronze-brown glaze bars
DOOR = "#4a3626"          # dark wood door leaves
SIGN_BG = "#33271e"
GOLD = "#c9a13e"
STEP = "#b3ad9f"
MONU = ("#a49b89", "#928977", "#b0a794", "#867d6c")   # weathered marble monuments
NAME = "АРХЕОЛОГИЧЕСКИ МУЗЕЙ"


# ---------------------------------------------------------------- block letters
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [[(0, 0), (1.4, 0), (1.1, 6), (0, 6)], (0, 6, 5, 7), (4, 0, 5, 6)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)],
          [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Х": [(0.4, 7, 1.6, 7), (4.6, 0, 3.4, 0), [(0.4, 7), (1.6, 7), (4.6, 0), (3.4, 0)],
          [(3.4, 7), (4.6, 7), (1.6, 0), (0.4, 0)]],
    "Ч": [(4, 0, 5, 7), (0, 0, 1, 3.8), (1, 2.8, 4, 3.8)],
    "З": [(1.2, 6, 5, 7), (4, 3.4, 5, 6.2), (1.6, 3.2, 4.6, 4.2), (4, 0.9, 5, 3.4), (1.2, 0, 5, 1)],
    "Й": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)],
          [(1.4, 8.2), (2.1, 8.2), (2.9, 7.5), (2.3, 7.5)], [(3.5, 8.2), (4.2, 8.2), (3.3, 7.5), (2.7, 7.5)]],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.12):
    """Block Cyrillic letters, flat, on a wall at offset n. u, v = lower-left."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                         (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                else:
                    q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                if len(q) == 3:
                    m.tri("plastic", [w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n)], None, color)
                else:
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n),
                           w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.0 if ch == " " else ADV)
    return x - u


# ---------------------------------------------------------------- masonry kits
def _runs(L, cuts):
    """[0, L] split by cut intervals [(c0, c1)] -> [(u0, u1), ...]."""
    segs = [(0.0, L)]
    for (c0, c1) in cuts:
        out = []
        for (a0, a1) in segs:
            if c1 <= a0 or c0 >= a1:
                out.append((a0, a1))
                continue
            if c0 - a0 > .25:
                out.append((a0, c0))
            if a1 - c1 > .25:
                out.append((c1, a1))
        segs = out
    return segs


def _bands(m, w, vg, vtop, avoid, lod, rr=None):
    """Alternating brick / dressed-stone courses; vg = floor level (local v)."""
    if lod:
        return
    if rr is None:
        rr = rng("w157bands", round(w.L * 10))
    z = vg - .55
    k = 0
    while z < vtop - .05:
        zb = min(z + .26, vtop)
        cuts = [(u0 - .06, u1 + .06) for (u0, u1, v0, v1) in avoid if v0 < zb and v1 > z]
        for (a0, a1) in _runs(w.L, cuts):
            m.block("plaster", w, a0, z, a1 - a0, zb - z, 0, .05, _tint(STONE, rr.uniform(.88, 1.10)))
        z = zb
        zb = min(z + .54, vtop)
        if z < vtop - .05:
            cuts = [(u0 - .06, u1 + .06) for (u0, u1, v0, v1) in avoid if v0 < zb and v1 > z]
            for (a0, a1) in _runs(w.L, cuts):
                m.block("brick", w, a0, z, a1 - a0, zb - z, 0, .05, _tint(BRICK, rr.uniform(.88, 1.10)))
        z = zb
        k += 1


def _arch_band(m, w, uc, vs, ri, ro, n0, n1, color, mat="plaster", segs=9):
    """Half-annulus (relieving arch) on the wall plane, springing at (uc, vs)."""
    P = []
    for k in range(segs + 1):
        a = math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        P.append(((uc + ri * ca, vs + ri * sa), (uc + ro * ca, vs + ro * sa)))
    for k in range(segs):
        (i0, o0), (i1, o1) = P[k], P[k + 1]
        m.quad(mat, w.at(*i0, n1), w.at(*o0, n1), w.at(*o1, n1), w.at(*i1, n1), color)             # front
        m.quad(mat, w.at(*o0, n0), w.at(*o0, n1), w.at(*o1, n1), w.at(*o1, n0), _tint(color, .9))   # outer
        m.quad(mat, w.at(*i1, n0), w.at(*i1, n1), w.at(*i0, n1), w.at(*i0, n0), _tint(color, .82))  # inner


def _arch_disc(m, w, uc, vs, r, n, color, segs=9):
    """Half-disc (dark glass over the arched head) on the wall plane."""
    for k in range(segs):
        a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
        m.tri("glass", [w.at(uc, vs, n),
                        w.at(uc + r * math.cos(a0), vs + r * math.sin(a0), n),
                        w.at(uc + r * math.cos(a1), vs + r * math.sin(a1), n)], None, color)


def _archwin(m, w, u, v, wd, hh, lod, r=None):
    """Round-arched window: opening already cut (local v). Glass, glaze bars,
    arched head, stone architrav, sill, keystone."""
    if lod >= 2:
        return
    ar = wd / 2
    vs = v + hh                                    # springing of the arch head
    if lod == 0:
        m.panel("glass", w, u + .04, v + .04, wd - .08, hh - .04, -.09, _tint(GLASS, .9 + .25 * r.random()))
        for s in (u + wd / 3 - .03, u + 2 * wd / 3 - .03):
            m.panel("plastic", w, s, v + .04, .06, hh - .04, -.07, FRAME)
        for t in (.38, .72):
            m.panel("plastic", w, u + .04, v + hh * t, wd - .08, .06, -.07, FRAME)
        _arch_disc(m, w, u + ar, vs, ar - .04, -.08, _tint(GLASS, 1.05))
        _arch_band(m, w, u + ar, vs, ar + .03, ar + .30, 0, .07, TRIM, segs=8)
        m.block("plaster", w, u + ar - .12, vs + ar + .22, .24, .34, 0, .10, TRIM)     # keystone
        for s in (-1, 1):                                                               # jambs
            m.block("plaster", w, u + (wd if s > 0 else -.10), v, .10, hh, 0, .05, TRIM)
    else:
        m.panel("glass", w, u, v, wd, hh, .02, GLASS)
        _arch_disc(m, w, u + ar, vs, ar, .02, GLASS)
    m.block("concrete", w, u - .14, v - .12, wd + .28, .12, 0, .12, TRIM)             # sill


def _door(m, w, uc, vg, lod, P):
    """Main portal: stone surround, dark wood leaves, gilded name sign, steps.
    vg = floor level (local v)."""
    ac = P.get("accent") or GOLD
    if lod == 2:
        return
    if lod == 1:
        m.panel("door", w, uc - 1.15, vg + .02, 2.3, 2.6, .03, DOOR)
        m.block("flat", w, uc - 2.8, vg + 3.35, 5.6, .75, .02, .08, SIGN_BG)
        sign_text(m, w, uc - sign_width(NAME, .34) / 2, vg + 3.55, .34, NAME, ac)
        m.block("concrete", w, uc - 1.7, vg - .02, 3.4, .16, 0, 1.5, STEP)
        return
    m.block("plaster", w, uc - 1.55, vg, .35, 3.15, 0, .14, TRIM)                       # jambs
    m.block("plaster", w, uc + 1.20, vg, .35, 3.15, 0, .14, TRIM)
    m.block("plaster", w, uc - 1.55, vg + 2.80, 3.10, .35, 0, .14, TRIM)                # lintel
    m.block("plaster", w, uc - .10, vg + 2.80, .20, .35, 0, .17, _tint(TRIM, .92))      # keystone
    for s in (-1, 1):
        m.panel("door", w, uc + (0.06 if s > 0 else -1.12), vg + .05, 1.06, 2.62, -.12, DOOR)
        m.panel("plastic", w, uc + (s * .18 if s > 0 else -.98), vg + .35, .80, .95, -.10, _tint(DOOR, 1.3))
        m.panel("plastic", w, uc + (s * .18 if s > 0 else -.98), vg + 1.5, .80, .95, -.10, _tint(DOOR, .8))
    m.block("flat", w, uc - 2.8, vg + 3.42, 5.6, .78, 0, .07, SIGN_BG)                # sign board
    sign_text(m, w, uc - sign_width(NAME, .36) / 2, vg + 3.62, .36, NAME, ac, n=.09)
    for s in (-1, 1):
        wall_lamp(m, w, uc + s * 2.1, vg + 2.5, rng("w157lamp", s), lod=0)
    for k in range(3):                                                                  # steps down
        m.block("concrete", w, uc - 1.9 - .15 * k, vg - .16 * (k + 1), 3.8 + .3 * k, .17, 0, 1.6 + .15 * k, STEP)


def _dome(m, cx, cy, r, zb, drum_top, rise, flag=False, lod=0):
    """One rotunda (absolute z): stone drum with cornice, ribbed zinc dome, finial."""
    if lod >= 2:
        m.revolve("flat", [(r, zb), (r, drum_top), (0.03, drum_top + rise)], (cx, cy, 0), 8, ZINC, smooth=False)
        return
    sides = 18
    m.revolve("plaster", [(r, zb), (r, drum_top)], (cx, cy, 0), sides, _tint(STONE, .95), smooth=False)
    m.revolve("plaster", [(r + .02, drum_top), (r + .22, drum_top + .02), (r + .22, drum_top + .20),
                        (r + .02, drum_top + .34)], (cx, cy, 0), sides, _tint(STONE, 1.05), smooth=False)
    prof = [(1.0, .0), (.995, .14), (.96, .32), (.90, .50), (.80, .66), (.66, .80), (.48, .90), (.26, .97), (.05, 1.0)]
    m.revolve("roof_metal", [(r * a, drum_top + .34 + rise * h) for a, h in prof],
              (cx, cy, 0), sides, ZINC, smooth=False)
    top = drum_top + .34 + rise
    m.revolve("metal", [(0, top - .05), (.10, top + .02), (.05, top + .34), (.015, top + .7)],
              (cx, cy, 0), 6, ZINC_D)
    if flag:
        m.tube("metal", [(cx, cy, top), (cx, cy, top + 3.0)], .045, 5, "#9a958c")
        d = np.array([.93, .37]) * 1.55
        zt = top + 2.95
        for k, col in enumerate(("#f2efe6", "#3f7d46", "#bf2823")):
            za, zb2 = zt - .42 * (k + 1), zt - .42 * k
            m.quad("fabric", (cx, cy, za), (cx + d[0], cy + d[1], za - .07),
                   (cx + d[0], cy + d[1], zb2 - .07), (cx, cy, zb2), col)


def _monuments(m, w, vg, r):
    """Reliefs leaning on the wall and epitaph stelae in the forecourt (local v)."""
    for k in range(5):                                    # reliefs against the wall
        u = 3.0 + k * 6.4 + r.uniform(-1.2, 1.2)
        hh = r.uniform(.95, 1.25)
        m.block("plaster", w, u - .55, vg, 1.1, .30, .02, .55, _tint(MONU[k % 4], .92))
        m.block("plaster", w, u - .48, vg + .30, .96, hh, .10, .42, MONU[k % 4])
    for k in range(7):                                    # free stelae
        u = 2.0 + k * 4.6 + r.uniform(-1.4, 1.4)
        n = r.uniform(1.3, 3.1)
        ww, th, hh = r.uniform(.45, .9), r.uniform(.16, .28), r.uniform(.8, 1.7)
        p = w.at(u, 0, n)
        m.box("plaster", (p[0], p[1], w.z0 + vg + hh / 2 - .12), (th, ww, hh), r.uniform(-14, 14), MONU[(k + 2) % 4])


def _disc(m, x, y, z, r, h, mat, color, sides=14):
    """Small upright disc (medallion / oculus ring) at absolute z, axis horizontal."""
    pass


# ---------------------------------------------------------------- building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    z0, zg, z1 = b.z0, b.zg, b.z1
    G = zg - z0                                          # floor level in local v
    H = z1 - z0
    wc = P.get("wall_color") or MIX
    rc = P.get("roof_color") or ZINC
    ws = walls(ring, holes, z0, z1)
    MAIN = 3
    ent = next((e for e in (b.get("entrances") or []) if e.get("edge") == MAIN), {})
    MAIN_U = ent.get("at") or 17.0
    RW, RP = 5.6, .95                                    # risalit half-width / projection

    domes = []
    for p in (b.get("parts") or []):
        rp = [tuple(q[:2]) for q in p["ring"]]
        c = np.mean(rp, 0)
        rad = float(np.mean([np.hypot(*(np.array(q) - c)) for q in rp]))
        domes.append((c, rad))
    w3 = ws[MAIN][1]
    CEN = np.array(w3.at(MAIN_U, 0, 0)[:2])

    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        m.box("flat", (*w3.at(MAIN_U, 0, RP / 2)[:2], (z0 + z1 + .9) / 2),
              (2 * RW, RP + .2, H + .9), w3.angle, wc)
        for j, (c, rad) in enumerate(sorted(domes, key=lambda cr: float(np.hypot(*(cr[0] - CEN))))):
            big = (j == 0)
            _dome(m, c[0], c[1], rad, zg + 9.5, zg + (11.7 if big else 11.1),
                  5.0 if big else 3.4, lod=2)
        return

    # ---------------------------------------------------------------- walls
    party = {e["i"]: e["party"] > .5 for e in (b.get("edges") or [])}
    for i, (e, w) in enumerate(ws):
        if w.L < 1.2:
            m.wall("brick", w, color=BRICK)
            continue
        main = (i == MAIN)
        avoid, ops = [], []
        if not party.get(i) and w.L >= 6:
            n = max(1, round(w.L / 3.4))
            pitch = w.L / n
            for k in range(n):
                cu = (k + .5) * pitch
                if main and abs(cu - MAIN_U) < RW + .6:
                    continue                                    # risalit covers the centre
                ww = min(1.55, pitch - 1.5)
                ops.append(Opening(cu - ww / 2, G + 1.15, ww, 2.35, .18))
                avoid.append((cu - ww / 2, cu + ww / 2, G + 1.0, G + 3.7))
                ops.append(Opening(cu - ww * .46, G + 5.05, ww * .92, 2.45, .18))
                avoid.append((cu - ww * .46, cu + ww * .46, G + 4.9, G + 7.8))
        m.wall("brick", w, ops, _tint(BRICK, .97))
        if lod == 0:
            for j, o in enumerate(ops):
                _archwin(m, w, o.u, o.v, o.w, o.h, 0, rng(b["id"], "win", i, j))
            _bands(m, w, G, H - .62, avoid, lod, rng(b["id"], "bands", i))
            m.block("plaster", w, 0, G, w.L, .55, 0, .07, PLINTH)                    # plinth
            m.block("plaster", w, 0, H - .62, w.L, .26, 0, .12, TRIM)                # cornice
            m.block("plaster", w, 0, H - .36, w.L, .36, 0, .24, TRIM)
            m.block("plaster", w, 0, H, w.L, .22, 0, .08, _tint(TRIM, .94))          # coping
            n = max(1, round(w.L / 3.4))
            for k in range(0, n, 2):                                                # medallions
                cu = (k + .5) * w.L / n
                if main and abs(cu - MAIN_U) < RW + 1.2:
                    continue
                mx, my, mz = w.at(cu, H - 1.55, .06)
                m.revolve("plaster", [(0, mz - .52), (.50, mz - .50), (.50, mz + .50), (0, mz + .52)],
                          (mx, my, 0), 12, TRIM, smooth=False)
            if main:
                _monuments(m, w, G, rng(b["id"], "mon"))
        else:
            for o in ops:
                m.panel("glass", w, o.u, o.v, o.w, o.h, .02, GLASS)

    # ---------------------------------------------------------------- risalit
    fa, fb = w3.at(MAIN_U - RW, 0, RP)[:2], w3.at(MAIN_U + RW, 0, RP)[:2]
    wf = Wall(fa, fb, z0, z1)
    ops = [Opening(wf.L / 2 - 1.15, G, 2.3, 2.85, .18),
           Opening(wf.L / 2 - .85, G + 5.0, 1.7, 2.7, .18)]
    m.wall("brick", wf, ops, _tint(BRICK, 1.02))
    avoid = [(o.u - .06, o.u + o.w + .06, o.v, o.v + o.h) for o in ops]
    if lod == 0:
        _bands(m, wf, G, H - .62, avoid, lod, rng(b["id"], "bands", "ris"))
        _archwin(m, wf, ops[1].u, ops[1].v, ops[1].w, ops[1].h, 0, rng(b["id"], "bigwin"))
        # broad radiating blind-arch fan over the upper window (as on the real facade)
        uc, vs, ri, ro = wf.L / 2, G + 5.7, 1.95, 3.75
        nA = 14
        for kk in range(nA):
            a0 = math.pi * kk / nA + .012
            a1 = math.pi * (kk + 1) / nA - .012
            ca0, sa0, ca1, sa1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
            m.quad("brick", wf.at(uc + ri * ca0, vs + ri * sa0, .03), wf.at(uc + ro * ca0, vs + ro * sa0, .03),
                   wf.at(uc + ro * ca1, vs + ro * sa1, .03), wf.at(uc + ri * ca1, vs + ri * sa1, .03),
                   _tint(BRICK, 1.10 if kk % 2 else .96))
            am = (a0 + a1) / 2                                  # radial joint line
            m.quad("brick", wf.at(uc + ri * math.cos(am) - .025, vs + ri * math.sin(am), .05),
                   wf.at(uc + ro * math.cos(am) - .025, vs + ro * math.sin(am), .05),
                   wf.at(uc + ro * math.cos(am) + .025, vs + ro * math.sin(am), .05),
                   wf.at(uc + ri * math.cos(am) + .025, vs + ri * math.sin(am), .05),
                   _tint(BRICK, .72))
        m.block("plaster", wf, uc - .16, vs + ro + .02, .32, .4, 0, .09, TRIM)   # crown keystone
        m.block("plaster", wf, 0, G, wf.L, .55, 0, .07, PLINTH)
        m.block("plaster", wf, 0, H - .62, wf.L, .26, 0, .14, TRIM)
        m.block("plaster", wf, 0, H - .36, wf.L, .36, 0, .26, TRIM)
        _door(m, wf, wf.L / 2, G, 0, P)
        # pediment: piers, tympanum, segmental band, oculus
        zt = H
        for s in (-1, 1):
            m.block("plaster", wf, wf.L / 2 + s * RW - (.85 if s < 0 else 0), zt, .85, 1.15, 0, .30, TRIM)
        R, rise = 7.75, 2.3
        zc = zt + rise - R
        th0 = math.asin(min(.99, RW / R))
        segs = 10
        for k in range(segs):
            a0 = -th0 + 2 * th0 * k / segs
            a1 = -th0 + 2 * th0 * (k + 1) / segs
            i0 = (wf.L / 2 + R * math.sin(a0), zc + R * math.cos(a0))
            i1 = (wf.L / 2 + R * math.sin(a1), zc + R * math.cos(a1))
            m.quad("brick", wf.at(i0[0], zt + .3, .02), wf.at(i1[0], zt + .3, .02),
                   wf.at(*i1, .02), wf.at(*i0, .02), _tint(BRICK, 1.0))
            o0 = (wf.L / 2 + (R + .5) * math.sin(a0), zc + (R + .5) * math.cos(a0))
            o1 = (wf.L / 2 + (R + .5) * math.sin(a1), zc + (R + .5) * math.cos(a1))
            m.quad("plaster", wf.at(*i0, .10), wf.at(*o0, .10), wf.at(*o1, .10), wf.at(*i1, .10), TRIM)
            m.quad("plaster", wf.at(*o1, .02), wf.at(*o1, .10), wf.at(*o0, .10), wf.at(*o0, .02), _tint(TRIM, .9))
        ox, oy, oz = wf.at(wf.L / 2, zt + 1.30, .04)
        m.revolve("plaster", [(0, oz - .55), (.55, oz - .53), (.55, oz + .53), (0, oz + .55)],
                  (ox, oy, 0), 14, TRIM, smooth=False)
        m.revolve("glass", [(0, oz - .40), (.40, oz - .38), (.40, oz + .38), (0, oz + .40)],
                  (ox, oy, .012), 14, _tint(GLASS, 1.25), smooth=False)
        for s in (-1, 1):                                    # side returns of the risalit
            wsd = Wall(w3.at(MAIN_U + s * RW, 0, 0)[:2], w3.at(MAIN_U + s * RW, 0, RP)[:2], z0, z1)
            m.wall("brick", wsd, color=_tint(BRICK, .95))
            _bands(m, wsd, G, H - .62, [], lod)
            m.block("plaster", wsd, 0, H - .36, wsd.L, .36, 0, .24, TRIM)
    else:
        m.panel("door", wf, wf.L / 2 - 1.15, G + .02, 2.3, 2.8, .03, DOOR)
        m.panel("glass", wf, ops[1].u, ops[1].v, ops[1].w, ops[1].h, .02, GLASS)
        m.block("flat", wf, 0, H - .62, wf.L, .62, 0, .26, TRIM)

    # ---------------------------------------------------------------- roof and domes
    m.polygon("roof_metal", ring, z1 + .02, holes, rc)
    domes.sort(key=lambda cr: float(np.hypot(*(cr[0] - CEN))))
    for j, (c, rad) in enumerate(domes):
        big = (j == 0)
        _dome(m, c[0], c[1], rad, zg + 9.5, zg + (11.7 if big else 11.1),
              5.0 if big else 3.4, flag=big, lod=0)
    # a brick chimney and the little turret with the green cap
    m.box("brick", (2962.5, 2121.0, zg + 11.2), (1.5, .9, 3.0), 20, _tint(BRICK, .9))
    m.box("plaster", (2962.5, 2121.0, zg + 12.75), (1.7, 1.1, .22), 20, TRIM)
    m.revolve("plaster", [(0.85, zg + 10.0), (0.85, zg + 12.4)], (2969.6, 2112.8, 0), 10, _tint(STONE, .95), smooth=False)
    m.revolve("roof_metal", [(0.95, zg + 12.4), (0.6, zg + 13.1), (.06, zg + 13.9)],
              (2969.6, 2112.8, 0), 10, "#5e8a77", smooth=False)