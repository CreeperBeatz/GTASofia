"""Sofia balcony zoo.

open:   protruding slab (edge + soffit modelled) with a railing: thin vertical
        metal bars (at most 10 thin boxes), a solid concrete or corrugated-sheet
        parapet, or a glass panel with a slim handrail.
glazed: solid parapet + frame and glass up to the slab above. Every flat gets
        its own frame colour, division (2-3 lights, door light off-centre),
        parapet height and glass tint, as in the photos of Krasno selo, where
        no two glazed balconies of a block match. Styles: white PVC grid, brown
        aluminium, old thin steel frames, half-closed, insulated with the flat's
        own colour. A caller-supplied colour is honoured about half the time so
        a block keeps its character but does not turn into one mirror.
loggia: recessed look - parapet and side walls flush with the facade, dark back.
        Callers should cut an Opening in the facade wall for it, otherwise the
        recess stays hidden behind the wall.
Extras (rare, max 2 per balcony): laundry line, AC unit, flower box, satellite
dish, cupboard. The flower box is a low clump of small leaf twigs (kit.twigs,
as the house vines) with a few muted geranium/petunia dots, cheap enough for
lod 0. At lod 0 <= 150 triangles, lod 1 a plain box, lod 2 nothing.
"""
import numpy as np
from ks import rng, kit

SLAB_T = .13      # balcony slab thickness
BASE_H = .42      # solid base panel under the bars
RAIL_W = .05      # handrail thickness
FRAME_W = .07     # window-frame width of the glazing
PAINT = ("#d8d2c4", "#cfc0a0", "#c2a082", "#a8b096", "#93a5b0", "#b98d7a", "#b5b1a6")
CONC = ("#b3afa6", "#a6a29a", "#bcb8ae")
METAL = ("#4a504b", "#5d4e3e", "#33363a", "#626a66")
SHEET = ("#8e9394", "#8a6d55", "#7d8283", "#9aa0a0")
STYLES = ("pvc", "alu", "steel", "half", "insulated")
STYLE_W = (34, 22, 16, 12, 16)                       # PVC wins, as on the streets
GVARY = {                                           # frame colours per style, per flat
    "pvc": ("#e9e7e0", "#e9e7e0", "#e2ded2", "#d6d9da", "#ccd2d4", "#e9e7e0"),
    "alu": ("#5d4735", "#6b5844", "#4f4038", "#7c6a52", "#57585a", "#5d4735"),
    "steel": ("#56585a", "#686b6d", "#4b4d4f", "#75787a", "#5d6062"),
    "half": ("#e9e7e0", "#e2ded2", "#d6d9da"),
    "insulated": ("#e9e7e0", "#e9e7e0", "#e2ded2", "#d8d5c8"),
}
GLASS = ("#8b979d", "#98a4aa", "#a9b1b3", "#93a0a6", "#86929a", "#9aa8a4", "#8fa39b", "#a5a79a", "#7f95a3")
DARK = "#4a453c"
CLOTH = ("#e8e6e0", "#aebfd4", "#d8b9b0", "#b8c4ae", "#e0d3ae", "#bf7a6a", "#f0efe8")
FLOWC = ("#b5493a", "#c06a88", "#e8e4da", "#cd8a4e", "#a06a9c", "#c9564a")   # geranium, petunia, white
BOXC = ("#6d5844", "#8a5a3c", "#a45f43", "#5f6d74", "#7a6a58")
SOIL = "#4a3f34"


def _q(m, mat, w, a, b, c, d, color=None):
    """Quad from wall-local (u, v, n) points, CCW seen from outside."""
    return m.quad(mat, w.at(*a), w.at(*b), w.at(*c), w.at(*d), color)


def _front(m, mat, w, u0, u1, v0, v1, n, color=None):
    return _q(m, mat, w, (u0, v0, n), (u1, v0, n), (u1, v1, n), (u0, v1, n), color)


def _back(m, mat, w, u0, u1, v0, v1, n, color=None):
    return _q(m, mat, w, (u0, v1, n), (u1, v1, n), (u1, v0, n), (u0, v0, n), color)


def _left(m, mat, w, u, v0, v1, n0, n1, color=None):
    """Vertical quad at constant u, facing -u."""
    return _q(m, mat, w, (u, v0, n1), (u, v1, n1), (u, v1, n0), (u, v0, n0), color)


def _right(m, mat, w, u, v0, v1, n0, n1, color=None):
    """Vertical quad at constant u, facing +u."""
    return _q(m, mat, w, (u, v0, n0), (u, v1, n0), (u, v1, n1), (u, v0, n1), color)


def _up(m, mat, w, u0, u1, n0, n1, v, color=None):
    return _q(m, mat, w, (u0, v, n1), (u1, v, n1), (u1, v, n0), (u0, v, n0), color)


def _down(m, mat, w, u0, u1, n0, n1, v, color=None):
    return _q(m, mat, w, (u0, v, n0), (u1, v, n0), (u1, v, n1), (u0, v, n1), color)


def _bars(m, mat, w, u0, u1, v0, v1, n0, n1, t, color, k):
    """k thin vertical bars (thin boxes), 6 tris each: front + 2 sides."""
    s = (u1 - u0) / k
    for i in range(k):
        a = u0 + i * s + (s - t) / 2
        b = a + t
        _front(m, mat, w, a, b, v0, v1, n1, color)
        _left(m, mat, w, a, v0, v1, n0, n1, color)
        _right(m, mat, w, a, v0, v1, n0, n1, color)


def _rail(m, mat, w, u0, u1, v, n0, n1, color):
    """Handrail: front, top, bottom = 6 tris."""
    _front(m, mat, w, u0, u1, v, v + RAIL_W, n1, color)
    _up(m, mat, w, u0, u1, n0, n1, v + RAIL_W, color)
    _down(m, mat, w, u0, u1, n0, n1, v, color)


def _laundry(m, w, u, wd, n, z, r):
    """Clothes on a line between the posts."""
    m.tube("metal", [w.at(u + .12, z, n), w.at(u + wd - .12, z, n)], .008, 3, None, caps=False)
    for i in range(r.randint(2, 4)):
        cu = u + .25 + i * (wd - .5) / 3 + r.uniform(-.06, .06)
        cw = r.uniform(.26, .42)
        ch = r.uniform(.42, .62)
        _front(m, "fabric", w, cu, cu + cw, z - ch, z - .03, n, r.choice(CLOTH))


def _flowers(m, w, u, wd, n, z, r):
    """Flower box on a parapet or rail top: box, soil, a low clump of small leaf
    twigs (kit.twigs, like the house vines) and a few muted flower dots, some
    trailing over the front. ~40-60 triangles, cheap from lod 0."""
    bw = wd * r.uniform(.45, .62)
    bu = u + wd * r.uniform(.18, .4)
    m.block("wood", w, bu, z - .02, bw, .2, n - .26, n - .04, r.choice(BOXC))
    _up(m, "soil", w, bu + .02, bu + bw - .02, n - .24, n - .06, z + .155, SOIL)
    um = u + wd / 2
    o = np.asarray(w.at(um, z, 0), float)
    ny = np.asarray(w.at(um, z, 1), float) - o                    # unit normal, outwards
    pos, nr, up = [], [], []
    for _ in range(r.randint(9, 14)):                             # clump above the rim
        pos.append(w.at(bu + .05 + (bw - .1) * r.random(), z + r.uniform(.14, .3), n - r.uniform(.08, .2)))
        nr.append(ny + np.array([0., 0., .5])); up.append(np.array([0., 0., 1.]))
    for _ in range(r.randint(2, 5)):                              # trailing over the front
        pos.append(w.at(bu + .06 + (bw - .12) * r.random(), z + r.uniform(-.04, .12), n + r.uniform(-.06, .02)))
        nr.append(ny + np.array([0., 0., -.35])); up.append(np.array([0., 0., -1.]))
    kit.twigs(m, pos, nr, up, .17, ("small0", "small1", "small2", "isl0", "isl1"), r, (.85, .9, .78))
    for _ in range(r.randint(4, 7)):                              # flower dots
        fu, fv, s = bu + .06 + (bw - .12) * r.random(), z + r.uniform(.18, .34), r.uniform(.016, .026)
        _front(m, "plastic", w, fu - s, fu + s, fv - s, fv + s, n - .02, r.choice(FLOWC))


def _ac(m, w, u, v, wd, depth):
    m.block("plastic", w, u + wd - .72, v, .62, .5, depth - .52, depth - .14, "#d9d7d1")


def _dish(m, w, u, wd, n, z):
    m.block("metal", w, u + wd - .5, z - .06, .4, .4, n - .05, n, "#8f8d86")


def _cupboard(m, w, u, v, r):
    m.block("wood", w, u + .06, v, .5, r.uniform(1.5, 1.85), .08, .56, r.choice(("#7b6a50", "#8a8d8f", "#6d5844")))


def _pick_ex(r, names, cap=2):
    ex = []
    for name, p in names:
        if len(ex) < cap and r.random() < p:
            ex.append(name)
    return ex


OPEN_EX = (("laundry", .16), ("ac", .13), ("flowers", .15), ("dish", .11), ("cupboard", .09))


def _open(m, w, u, v, wd, depth, rail, color, slab_color, h, r, force=None):
    """Protruding balcony with a railing. force: dict(base=, ex=) for the demo."""
    force = force or {}
    rh = min(r.uniform(.95, 1.12), max(.6, h - 1.2))          # railing height
    mc = color or r.choice(METAL)
    sc = slab_color or r.choice(CONC)
    m.block("concrete", w, u, v - SLAB_T, wd, SLAB_T, 0, depth, sc)     # slab: edge + soffit
    k = min(8, max(3, round(wd / .26)))
    top = v + rh                                                # handrail / box bottom
    ptop = top
    if rail == "solid":
        painted = r.random() < .28
        ph = r.uniform(.85, 1.02)
        m.block("plaster" if painted else "concrete", w, u, v, wd, ph, depth - .1, depth,
                color or (r.choice(PAINT) if painted else r.choice(CONC)))
        ptop = v + ph
        if r.random() < .3:
            _rail(m, "metal", w, u, u + wd, ptop, depth - .17, depth - .03, r.choice(METAL))
    elif rail == "glass":                          # glass balustrade with posts
        _front(m, "glass", w, u + .05, u + wd - .05, v + .08, top - .04, depth - .05, r.choice(GLASS))
        _bars(m, "metal", w, u + .02, u + wd - .02, v, top - RAIL_W, depth - .07, depth - .03, .04, mc, 3)
        _rail(m, "metal", w, u, u + wd, top, depth - .07, depth - .01, mc)
    else:
        base = force.get("base") or r.choice((None, None, "conc", "sheet"))
        bv = v
        if base == "conc":
            m.block("concrete", w, u, v, wd, BASE_H, depth - .09, depth - .01, r.choice(CONC))
            bv = v + BASE_H
        elif base == "sheet":
            m.block("roof_metal", w, u, v, wd, BASE_H, depth - .08, depth, r.choice(SHEET))
            bv = v + BASE_H
        _bars(m, "metal", w, u + .04, u + wd - .04, bv + .02, top - RAIL_W, depth - .06, depth - .02, .04, mc, k)
        _rail(m, "metal", w, u, u + wd, top, depth - .07, depth - .01, mc)
    ex = force.get("ex") or _pick_ex(r, OPEN_EX)
    for name in ex:
        if name == "laundry":
            _laundry(m, w, u, wd, depth * .55, top - .18, r)
        elif name == "ac":
            if rail != "solid":
                _ac(m, w, u, v, wd, depth)
        elif name == "flowers":
            _flowers(m, w, u, wd, depth - .05, ptop, r)
        elif name == "dish":
            _dish(m, w, u, wd, depth - .04, ptop)
        elif name == "cupboard":
            _cupboard(m, w, u, v, r)
    return dict(rh=rh, top=top)


def _glazed(m, w, u, v, wd, depth, color, slab_color, h, r, force=None):
    """Parapet + framed glazing up to the slab above. Each flat gets its own frame
    colour, division, parapet height and glass tint; force: style/ex/cut for the demo."""
    force = force or {}
    sc = slab_color or r.choice(CONC)
    m.block("concrete", w, u, v - SLAB_T, wd, SLAB_T, 0, depth, sc)
    style = force.get("style") or r.choices(STYLES, STYLE_W)[0]
    top = v + min(h, 2.62)                       # meets (or enters) the slab above, no gap slit
    nf = depth - .03                             # frame front plane
    ng = nf - .05                                # glass, recessed 5 cm
    ft = {"pvc": .07, "alu": .06, "steel": .045, "half": .06, "insulated": .07}[style]
    if style == "half":
        fcol = color if color and r.random() < .5 else r.choice(GVARY["half"])
        nv, nh, ph = 1, 1, r.uniform(.92, 1.08)
        pcol = r.choice(CONC)
        gu0, gu1 = u, u + wd * .52
    else:
        fcol = color if color and r.random() < .5 else r.choice(GVARY[style])
        pcol = color if color and r.random() < .3 else (r.choice(PAINT) if r.random() < .2 else r.choice(CONC))
        ph = r.uniform(.38, 1.0)
        nv = 2
        nh = 2 if style == "steel" else 1
        if r.random() < .3: nv += 1                              # three lights
        if r.random() < .25: nh += 1                             # extra transom
        gu0, gu1 = u, u + wd
    gc = r.choice(GLASS)
    m.block("plaster" if pcol in PAINT else "concrete", w, u, v, wd, ph, depth - .1, depth, pcol)
    # frame + glass over the parapet
    _front(m, "pvc", w, gu0, gu1, top - ft, top, nf, fcol)
    _front(m, "pvc", w, gu0, gu1, v + ph, v + ph + ft, nf, fcol)
    _front(m, "pvc", w, gu0, gu0 + ft, v + ph + ft, top - ft, nf, fcol)
    _front(m, "pvc", w, gu1 - ft, gu1, v + ph + ft, top - ft, nf, fcol)
    _front(m, "glass", w, gu0 + ft, gu1 - ft, v + ph + ft, top - ft, ng, gc)
    if style != "half":                           # side lights, so corners do not look through
        _left(m, "glass", w, gu0 + .01, v + ph + ft, top - ft, ng, nf - .005, gc)
        _right(m, "glass", w, gu1 - .01, v + ph + ft, top - ft, ng, nf - .005, gc)
    cuts = force.get("cut")
    if cuts is None:
        cuts = [.5] if nv == 1 else [i / (nv + 1) for i in range(1, nv + 1)]
        if nv >= 2 and r.random() < .35:                         # door light off-centre
            cuts[0], cuts[-1] = r.uniform(.26, .36), r.uniform(.64, .74)
    for f in cuts:
        mu = gu0 + (gu1 - gu0) * f
        _front(m, "pvc", w, mu - ft * .4, mu + ft * .4, v + ph + ft, top - ft, nf, fcol)
    hs = [i / (nh + 1) for i in range(1, nh + 1)]
    if nh == 1 and r.random() < .3: hs = [.38]                   # low transom: curtain-rail look
    for f in hs:
        mh = v + ph + (top - v - ph) * f
        _front(m, "pvc", w, gu0 + ft, gu1 - ft, mh - ft * .4, mh + ft * .4, nf, fcol)
    if style == "half":                    # open half: bars above the parapet
        _bars(m, "metal", w, gu1 + .05, u + wd - .05, v + ph, v + ph + .5, depth - .06, depth - .02, .04,
              r.choice(METAL), min(6, max(3, round(wd * .48 / .26))))
        _rail(m, "metal", w, gu1, u + wd, v + ph + .5, depth - .07, depth - .01, r.choice(METAL))
    if force.get("ex") is not None:
        ex = force["ex"]
    else:                                         # only what shows from outside the glass
        ex = []
        if r.random() < .17: ex.append("flowers")
        if r.random() < .1: ex.append("dish")
        if style == "half" and r.random() < .3: ex.append("laundry")
    for name in ex:
        if name == "laundry":
            _laundry(m, w, gu1 + .05, u + wd - gu1 - .1, depth * .5, v + ph + .55, r)
        elif name == "flowers":
            # box hung on the outside of the parapet (the usual Bulgarian "kvechka"),
            # otherwise the opaque glass would hide it and only the dots would show
            _flowers(m, w, u, wd, depth + .24, v + ph, r)
        elif name == "dish":
            _dish(m, w, u, wd, nf + .07, top - .5)
    return dict(ph=ph, top=top)


def _loggia(m, w, u, v, wd, depth, color, slab_color, h, r, force=None):
    """Recessed loggia: parapet and sides flush with the facade, dark back."""
    force = force or {}
    sc = slab_color or r.choice(CONC)
    ph = r.uniform(.88, 1.05)
    pc = color or (r.choice(PAINT) if r.random() < .25 else r.choice(CONC))
    m.block("plaster" if pc in PAINT else "concrete", w, u, v, wd, ph, 0, .05, pc)   # parapet, flush
    _up(m, "concrete", w, u, u + wd, -depth, .03, v - .01, sc)                      # floor, 1 cm below the sill
    _right(m, "plaster", w, u, v, v + h, -depth, -.19, "#c9c4b8")                   # side walls, facing in,
    _left(m, "plaster", w, u + wd, v, v + h, -depth, -.19, "#c9c4b8")               # starting behind the reveal
    _down(m, "concrete", w, u, u + wd, -depth, -.19, v + h, "#918d83")              # soffit
    _front(m, "plaster", w, u, u + wd, v, v + h, -depth, DARK)                      # dark back
    ex = force.get("ex") or _pick_ex(r, (("laundry", .22), ("flowers", .16), ("dish", .1), ("cupboard", .2)), 3)
    for name in ex:
        if name == "laundry":
            _laundry(m, w, u, wd, -depth * .5, v + 1.55, r)
        elif name == "flowers":
            _flowers(m, w, u, wd, .02, v + ph, r)
        elif name == "dish":
            _dish(m, w, u, wd, .02, v + ph + .4)
        elif name == "cupboard":
            m.block("wood", w, u + .06, v, .52, r.uniform(1.5, 1.8), -depth + .06, -depth + .6, r.choice(("#7b6a50", "#8a8d8f")))
    return dict(ph=ph)


def balcony(m, w, u, v, wd, depth=1.2, lod=0, kind="open", r=None, rail="metal", color=None, slab_color=None, h=2.7):
    """Balcony on a wall. u, v = lower-left corner (v = floor level), wd = width,
    depth = protrusion (open/glazed) or recess depth (loggia), h = storey height.
    kind: open | glazed | loggia; rail: metal | solid | glass. See module docstring."""
    if lod == 2:
        return
    if r is None:
        r = rng(u, v, wd, kind, rail)
    if lod == 1:
        m.block("plaster", w, u, v - .12, wd, 1.1 if kind != "glazed" else h, 0, depth, color or "#b8b4aa")
        return
    if kind != "loggia" and wd < 1.2:
        kind, rail = "open", "solid"
    if kind == "glazed":
        _glazed(m, w, u, v, wd, depth, color, slab_color, h, r)
    elif kind == "loggia":
        _loggia(m, w, u, v, wd, depth, color, slab_color, h, r)
    else:
        _open(m, w, u, v, wd, depth, rail, color, slab_color, h, r)


def demo(m):
    """Variants side by side, for ./ks shot --part balconies"""
    from ks import Wall, Opening
    w = Wall((0, 0), (29.7, 0), 0, 7.6)
    bw, pitch = 2.5, 2.95
    row1 = (("open", dict(rail="metal")), ("open", dict(rail="metal", base="sheet", ex=["laundry", "flowers"])),
            ("open", dict(rail="solid")), ("open", dict(rail="solid", ex=["ac", "dish"])),
            ("open", dict(rail="glass")), ("open", dict(rail="metal", base="conc", ex=["ac", "cupboard"])),
            ("open", dict(rail="solid", ex=["flowers"])))
    row2 = (("glazed", dict(style="pvc")), ("glazed", dict(style="alu")), ("glazed", dict(style="steel")),
            ("glazed", dict(style="half")), ("glazed", dict(style="insulated")), ("glazed", {}),
            ("glazed", dict(style="pvc", cut=[.32, .68], ex=["flowers"])), ("glazed", dict(style="steel", cut=[.5], ex=["dish"])),
            ("loggia", dict(ex=["cupboard", "laundry", "flowers"])), ("loggia", {}))
    bays = [(item[0], item[-1], .3 + i * pitch, vv) for row, vv in ((row1, 1.5), (row2, 4.45)) for i, item in enumerate(row)]
    m.wall("plaster", w, openings=[Opening(x, vv, bw, 2.7) for kind, _, x, vv in bays if kind == "loggia"],
           color="#d8cdb4")
    for kind, force, x, vv in bays:
        r = rng("demo", kind, x)
        if kind == "open":
            _open(m, w, x, vv, bw, 1.25, force.get("rail", "metal"), None, None, 2.7, r, force)
        elif kind == "glazed":
            _glazed(m, w, x, vv, bw, 1.25, None, None, 2.7, r, force)
        else:
            _loggia(m, w, x, vv, bw, 1.25, None, None, 2.7, r, force)