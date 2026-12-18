"""Entrances: double door with frame and side light, canopy, steps down to the terrain,
handrail, house number plate, letter boxes, intercom, wall lamp, notices.
style: panel | brick | modern | house | shop.  lod 1 = one flat door panel, lod 2 = nothing.
Params: none beyond the signature.  Steps end on ground(x, y) of the stair front edge.
Fast path: quads are batched per material and flushed in one m.tri call, so a building may
call entrance() hundreds of times without paying per-primitive numpy overhead."""
import numpy as np
from ks import ground, rng

RISER, TREAD = .165, .30            # step rise / going, metres
RAIL_H = .92                        # handrail above step nose
CONC, CONC_D = "#b4afa5", "#a5a096"          # sun-faded concrete, steps
GLASS = "#5a6a76"                       # sidelights / transoms read as glass
RAIL_COL = "#4d5156"                    # stair handrail: dark enough to read against pale plaster
DARKGLASS = "#3c4854"                   # in-leaf glazing: darker, so leaves never melt into it
FRAMES = {"panel": ["#c9ccd0", "#8a8f94", "#5c4433"], "brick": ["#bfb8a8"],
          "modern": ["#43474c"], "house": ["#e6e3da", "#5c4433"], "shop": ["#9aa0a4"]}
# no pure reds here: sunlight + tone curve turns any red hue into cartoon-red signage
LEAVES = ["#5a6b57", "#8a8578", "#6e4c39", "#4e5a68", "#5f564c", "#67594b"]
# chance of (letter boxes, intercom, wall lamp, notices, number plate) per style
EXTRAS = {"panel": (.85, .85, .8, .55, .9), "brick": (.7, .6, .7, .45, .85),
          "modern": (.12, .7, .5, .2, .85), "house": (.4, .15, .75, .25, .7),
          "shop": (.0, .3, .5, .0, .3)}


def _rgb(c):
    if c is None: return (1.0, 1.0, 1.0)
    if isinstance(c, str):
        c = c.lstrip("#"); return (int(c[0:2], 16) / 255, int(c[2:4], 16) / 255, int(c[4:6], 16) / 255)
    return c


class _B:
    """Accumulates quads/tris (corners ccw from outside) per material; flush = one m.tri each."""
    def __init__(s, m): s.m, s.d = m, {}
    def quad(s, mat, pts, col): s.d.setdefault(mat, []).append((pts, col))
    def flush(s):
        for mat, L in s.d.items():
            P, C = [], []
            for pts, col in L:
                rgb = _rgb(col)
                if len(pts) == 4:
                    v0, v1, v2, v3 = pts
                    P += [v0, v1, v2, v0, v2, v3]; C += [rgb] * 6
                else:
                    v0, v1, v2 = pts
                    P += [v0, v1, v2]; C += [rgb] * 3
            s.m.tri(mat, P, None, C)


def _frame(w):
    return (w.p[0], w.p[1], w.d[0], w.d[1], w.n[0], w.n[1], w.z0)


def _box(b, f, u, v, wd, h, n0, n1, mat, col):
    """Solid box on the wall: u..u+wd, v..v+h, n0..n1 outwards (like Mesh.block, batched)."""
    px, py, dx, dy, nx, ny, z0 = f
    def P(u, v, n): return (px + dx * u + nx * n, py + dy * u + ny * n, z0 + v)
    a0, b0, c0, d0 = P(u, v, n0), P(u + wd, v, n0), P(u + wd, v + h, n0), P(u, v + h, n0)
    a1, b1, c1, d1 = P(u, v, n1), P(u + wd, v, n1), P(u + wd, v + h, n1), P(u, v + h, n1)
    b.quad(mat, (a1, b1, c1, d1), col)          # out
    b.quad(mat, (d1, c1, c0, d0), col)          # top
    b.quad(mat, (a0, b0, b1, a1), col)          # bottom
    b.quad(mat, (a0, a1, d1, d0), col)          # left
    b.quad(mat, (b1, b0, c0, c1), col)          # right


def _panel(b, f, u, v, wd, h, n, mat, col):
    px, py, dx, dy, nx, ny, z0 = f
    def P(u, v, n): return (px + dx * u + nx * n, py + dy * u + ny * n, z0 + v)
    b.quad(mat, (P(u, v, n), P(u + wd, v, n), P(u + wd, v + h, n), P(u, v + h, n)), col)


def entrance(m, w, u, v, lod=0, style="panel", r=None):
    if lod == 2: return
    if lod:
        m.panel("door", w, u - .6, v, 1.2, 2.2, .03, "#5a4a3c"); return
    if w.L < 1.6: return
    r = r if r is not None else rng("entrance", round(w.p[0], 1), round(w.p[1], 1), round(u, 2))
    DH = min(2.15, w.H - v - .3)
    if DH < 1.7: return
    st = style if style in EXTRAS else "panel"
    b = _B(m); f = _frame(w)
    fr = r.choice(FRAMES[st])
    # ---- door unit: leaves, frame, side lights, transom, handles
    if st == "shop":
        DW, sl = 1.0, 0.0
    elif st == "house":
        DW, sl = .95, 0.0
    else:
        DW = 1.55
        sl = .32 if r.random() < .75 else 0.0
    tr = (st in ("panel", "brick") and r.random() < .45)
    leaf_h = DH - (.30 if tr else 0.0)
    W = DW + 2 * (sl + .07)
    f_ = "stone" if st == "brick" else "metal"
    _box(b, f, u - W / 2 - .08, v - .02, .08, DH + .10, .02, .10, f_, fr)
    _box(b, f, u + W / 2, v - .02, .08, DH + .10, .02, .10, f_, fr)
    _box(b, f, u - W / 2 - .08, v + DH, W + .16, .08, .02, .10, f_, fr)
    if st == "modern":
        _panel(b, f, u - W / 2 + .02, v + .03, W - .04, DH - .06, .03, "glass_shop", "#788893")
        _box(b, f, u - .03, v, .06, DH, .03, .08, "metal_dark", "#43474c")
    elif st == "shop":
        _panel(b, f, u - DW / 2 + .03, v + .40, DW - .06, DH - .46, .03, "glass_shop", "#75858e")
        _box(b, f, u - DW / 2 + .03, v + .03, DW - .06, .34, .032, .055, "metal", fr)   # solid kick panel
        _box(b, f, u - .035, v, .07, DH - .05, .03, .07, "metal", fr)
    elif st == "house":
        c = r.choice(["#6b4a33", "#4e5b49", "#5a4339", "#67707a"])
        _panel(b, f, u - DW / 2 + .03, v + .03, DW - .06, DH - .06, .025, "door" if r.random() < .6 else "wood", c)
        _panel(b, f, u - DW / 2 + .10, v + DH - .42, DW - .20, .30, .045, "glass", GLASS)
    elif st == "brick":
        c = r.choice(["#4b3626", "#5a4339", "#40301f"])
        _panel(b, f, u - DW / 2 + .03, v + .03, DW - .06, leaf_h - .03, .025, "wood", c)
        _panel(b, f, u - .012, v + .05, .024, leaf_h - .07, .05, "metal_dark", "#2e2a24")
        if tr: _panel(b, f, u - DW / 2 + .06, v + leaf_h + .02, DW - .12, .26, .045, "glass", GLASS)
        for s in (-1, 1):                                        # profiled surround
            _box(b, f, u + s * (DW / 2 + .16) - .09, v - .02, .18, DH + .42, .02, .13, "stone", "#c2bbaa")
            _box(b, f, u + s * (DW / 2 + .07) - .06, v - .02, .12, DH + .20, .02, .07, "stone", "#c9c2b1")
        _box(b, f, u - DW / 2 - .25, v + DH + .24, DW + .50, .16, .02, .13, "stone", "#c2bbaa")
    else:                                                        # panel: metal/glass leaves
        c = r.choice(LEAVES)
        for s in (-1, 1):
            _panel(b, f, u + s * DW / 4 - DW / 4 + .03, v + .03, DW / 2 - .06, leaf_h - .03, .02, "door", c)
            _panel(b, f, u + s * DW / 4 - DW / 4 + .10, v + leaf_h - .55, DW / 2 - .20, .45, .045, "glass", DARKGLASS)
        _box(b, f, u - .025, v, .05, leaf_h, .025, .07, "metal_dark", "#3c4043")
        if tr: _panel(b, f, u - DW / 2 + .05, v + leaf_h + .02, DW - .10, .26, .045, "glass", GLASS)
    if sl:
        for s in (-1, 1) if r.random() < .6 else (r.choice((-1, 1)),):
            _panel(b, f, u + s * (DW / 2 + .07) - (sl if s < 0 else 0), v + .03, sl, DH - .06, .035, "glass", GLASS)
            _box(b, f, u + s * (DW / 2) - (.07 if s < 0 else .03), v, .10, DH, .02, .08, "metal", fr)
    if st in ("panel", "shop", "modern"):
        for s in ((-1, 1) if st != "shop" else (1,)):
            _box(b, f, u + s * .09 - .015, v + .85, .03, .55, .04, .085, "metal_dark", "#33373b")
    # ---- steps / ramp down to the terrain
    xf, yf = w.at(u, v, 1.0)[:2]
    d = (w.z0 + v) - ground(xf, yf)
    sw = DW + {"panel": 1.0, "brick": 1.0, "shop": 1.3}.get(st, .7)
    if d > .12:
        if d <= .55 and r.random() < .45:
            _ramp(m, w, f, u, v, min(sw, 1.6), d, min(1.9, max(.9, d * 5.5)))
        else:
            n = max(1, min(6, round(d / RISER)))
            rr = d / n
            vb = v - d - .35
            for i in range(n):
                _box(b, f, u - sw / 2, vb, sw, v - i * rr - vb, i * TREAD, (i + 1) * TREAD, "concrete", CONC)
            if n >= 3 and st != "shop":
                for s in ((-1, 1) if st in ("panel", "brick") and sw > 2.3 else (r.choice((-1, 1)),)):
                    _rail(m, b, f, w, u + s * (sw / 2 - .06), v, d, n, rr)
    # ---- canopy
    if st == "panel":
        _canopy(m, w, f, u, v, W + .1, DH, d, r, "slab")
    elif st == "modern":
        _canopy(m, w, f, u, v, W + .1, DH, d, r, "steel")
    elif st == "house":
        _canopy(m, w, f, u, v, DW + .7, DH, d, r, "hood")
    elif st == "brick":
        if r.random() < .5: _box(b, f, u - DW / 2 - .2, v + DH + .30, DW + .4, .09, .02, .28, "concrete", "#b8b3a8")
    else:
        _box(b, f, u - DW / 2 - .15, v + DH + .18, DW + .3, .05, .02, .38, "metal_dark", "#5d6166")
    # ---- small things beside the door
    _extras(m, w, f, u, v, W, DH, st, r)
    b.flush()


def _rail(m, b, f, w, ue, v, d, n, rr):
    """Handrail: thicker dark tube plus posts standing on the steps (mid posts from 4 risers up);
    posts go into the entrance batch b."""
    run = n * TREAD
    m.tube("rail", [w.at(ue, v + RAIL_H, .10), w.at(ue, v - d + RAIL_H, run - .04)], .030, 4, RAIL_COL)
    zn = lambda nn: v + RAIL_H - d * (nn - .10) / (run - .14)     # tube axis height at nn
    posts = [.14, run - .12]
    if n >= 4:                                                    # mid posts so the rail reads solid, not wire
        k = max(1, round((run - .26) / .9))                       # roughly one extra post per .9 m of flight
        posts += [.14 + (run - .26) * i / (k + 1) for i in range(1, k + 1)]
    for nn in sorted(posts):
        vt = v - min(int(nn / TREAD), n - 1) * rr                 # tread top under this post
        _box(b, f, ue - .018, vt - .28, .036, zn(nn) - vt + .28, nn - .018, nn + .018, "metal_dark", RAIL_COL)


def _ramp(m, w, f, u, v, rw, d, run):
    """Slab ramp for small drops: slope from the door down to the terrain, .25 m skirt at the far end."""
    b = _B(m)
    a, c = u - rw / 2, u + rw / 2
    b.quad("concrete", (w.at(a, v, .02), w.at(a, v - d, run), w.at(c, v - d, run), w.at(c, v, .02)), CONC)
    b.quad("concrete", (w.at(a, v, .02), w.at(a, v - d - .25, run), w.at(a, v - d, run)), CONC)
    b.quad("concrete", (w.at(c, v, .02), w.at(c, v - d, run), w.at(c, v - d - .25, run)), CONC)
    b.quad("concrete", (w.at(a, v - d - .25, run), w.at(c, v - d - .25, run),
                        w.at(c, v - d, run), w.at(a, v - d, run)), CONC)
    b.flush()


def _canopy(m, w, f, u, v, W, DH, d, r, kind):
    if kind == "slab":
        dep, vc = .95 + .25 * r.random(), v + DH + .24
        b = _B(m)
        _box(b, f, u - W / 2, vc, W, .12, .02, dep, "concrete", "#b8b3a8")
        for s in (-1, 1):
            xe = u + s * (W / 2 - .20)
            if r.random() < .8:
                m.tube("metal", [w.at(xe, vc - .62, .04), w.at(xe, vc - .03, dep - .10)], .034, 4, "#6a6e73")
            else:
                _box(b, f, xe - .07, v - d - .3, .14, vc - v + d + .3, dep - .28, dep - .14, "concrete", CONC_D)
        b.flush()
    elif kind == "steel":
        dep, vc = .85, v + DH + .24
        b = _B(m)
        _box(b, f, u - W / 2, vc, W, .06, .02, dep, "metal_dark", "#6a6e73")
        for s in (-1, 1):
            xe = u + s * (W / 2 - .12)
            m.tube("metal_dark", [w.at(xe, vc + .78, .03), w.at(xe, vc + .03, dep - .08)], .016, 4, "#565a5f")
        b.flush()
    elif kind == "hood":
        dep = .80
        z1, z2 = v + DH + .52, v + DH + .24
        c = r.choice(["#9a4f3a", "#8d857c", "#96442f"])
        b = _B(m)
        b.quad("roof_tile", (w.at(u - W / 2, z1, .02), w.at(u - W / 2, z2, dep),
                             w.at(u + W / 2, z2, dep), w.at(u + W / 2, z1, .02)), c)
        b.quad("roof_tile", (w.at(u - W / 2, z1, .02), w.at(u - W / 2, z1 - .20, .02),
                             w.at(u - W / 2, z2, dep)), c)
        b.quad("roof_tile", (w.at(u + W / 2, z1, .02), w.at(u + W / 2, z2, dep),
                             w.at(u + W / 2, z1 - .20, .02)), c)
        _box(b, f, u - W / 2, z2 - .12, W, .12, dep, dep + .03, "roof_tile", c)
        b.flush()


def _extras(m, w, f, u, v, W, DH, st, r):
    pm, pi, pl, pn, pk = EXTRAS[st]
    b = _B(m)
    s = r.choice((-1, 1))
    def ok(x, hw=.25): return .1 < x - hw and x + hw < w.L - .1
    if r.random() < pm and ok(u + s * (W / 2 + .5)):
        _box(b, f, u + s * (W / 2 + .5) - .23, v + .95, .46, .32, .02, .14, "metal", r.choice(["#8e9396", "#7d8286", "#9a9186"]))
        _panel(b, f, u + s * (W / 2 + .5) - .18, v + 1.17, .36, .03, .16, "metal_dark", "#3f4245")
    if r.random() < pi and ok(u - s * (W / 2 + .22), .1):
        _box(b, f, u - s * (W / 2 + .22) - .05, v + 1.02, .10, .18, .02, .07, "metal_dark", "#3c4043")
        _panel(b, f, u - s * (W / 2 + .22) - .03, v + 1.11, .06, .06, .09, "flat", "#c9ccc9")
    if r.random() < pl and ok(u - s * (W / 2 + .34), .1):
        _box(b, f, u - s * (W / 2 + .34) - .05, v + DH - .30, .10, .17, .02, .14, "lamp", "#fff1cf")
    if r.random() < pn:
        for k in range(r.randint(2, 3)):
            x = u - s * (W / 2 + .55) + (k - 1) * .24
            if ok(x, .11):
                _panel(b, f, x - .105, v + 1.24 + (k % 2) * .05, .21, .30, .02, "flat",
                       r.choice(["#d9d6cd", "#ccd2d4", "#d6cfc4"]))
    if r.random() < pk and ok(u + s * (W / 2 + .5), .12):
        _panel(b, f, u + s * (W / 2 + .5) - .10, v + 1.55, .20, .14, .02, "pvc", "#e3e0d6")
        _panel(b, f, u + s * (W / 2 + .5) - .07, v + 1.58, .14, .08, .04, "metal_dark", "#4c5054")
    b.flush()


def demo(m):
    """Variants side by side, for ./ks shot --part entrances"""
    from ks import Wall, D
    t = D.meta["terrain"]                                  # stand on flat, sunken ground so the
    x1, y1 = t["x0"] + t["step"] * t["cols"], t["y0"] + t["step"] * t["rows"]   # steps meet the render plane
    best = None
    for x0 in np.arange(t["x0"] + 40, x1 - 80, 14):
        for y0 in np.arange(t["y0"] + 40, y1 - 80, 14):
            X, Y = np.meshgrid(np.arange(x0, x0 + 28, 2), np.arange(y0 - 4, y0 + 10, 2))
            Z = ground(X.ravel(), Y.ravel())
            if Z.max() - Z.min() < .22 and Z.max() < -2: best = (float(x0), float(y0), float(Z.max())); break
        if best: break
    x0, y0, gmax = best or (t["x0"] + 60.0, t["y0"] + 60.0, float(ground(t["x0"] + 70, t["y0"] + 70)))
    w = Wall((x0, y0), (x0 + 27, y0), gmax - .45, gmax + 6.3)
    m.wall("plaster", w, color="#d8cdb4")
    for i, k in enumerate(("panel", "brick", "modern", "house", "shop")):
        entrance(m, w, 3.0 + i * 5.2, 1.25, 0, k, rng("demo", i))