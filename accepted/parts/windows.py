"""Windows and regular window facades.

window(): one window filling an opening already cut with m.wall(). lod 0 draws a
real frame profile (front ring + inner returns so the frame reads as a solid
section), a sash split (1-3 sashes, sometimes a small top vent), thin muted frames
with glass recessed ~8 cm, an outside sill (with drip edge) on most windows and,
on some flats, a half-lowered off-white roller blind a few cm in front of the glass.
The glass tone is picked per window from a muted palette (grey-green, dusty sky,
a few darker recessed panes, a few pale curtained rooms), keyed only by the
window's position so lod 0 and lod 1 of the same opening always agree; no facade
is ever one uniform mirror-blue (photos 009/126). "old" wooden box windows get
smaller panes behind a visible thick frame.
<= 60 triangles. lod 1: one glass quad 2 cm in front of the wall, same tone as lod 0.
lod 2: nothing (the lod-2 wall is flat colour only).

Styles: "white" PVC, "brown" aluminium, "dark", "old" (wooden box window,
peeling white-grey, sticks out), "strip" (office ribbon, thin frame, wide glass).

facade(): a whole wall with a regular window grid. lod 0 cuts the openings and
fills them with varied windows (frame style and blind change per flat, driven by
r); lod 1 draws the wall plus one glass quad per window (one strip per floor
above 10 bays); lod 2 only a flat wall.
"""
from ks import Opening, rng

GLASS = "#6c7f90"                      # base sky glass; also the default for callers that import it
# Per-window glass tones, muted and sun-faded like photos 009/126: grey-greens and
# dusty sky greys dominate, never one saturated mirror-blue over a whole facade.
GLASS_TINTS = ("#6c7f90", "#76888e", "#7e8f95", "#687a88", "#5e6f7b", "#84939b",
               "#798a7f", "#8b968c", "#6f8089", "#93a0a2")
GLASS_DARK = "#414c55"                 # darker recessed pane: unlit room, drawn 3 cm deeper
GLASS_CURT = ("#c9cbc3", "#d1cdc1", "#bec3bf")          # pale curtained room in daylight
BLIND_COLS = ("#c8c5ba", "#b4b1a5", "#bfbcb1")          # grey-beige fabric, survives direct sun
SILL = dict(mat="concrete", c="#b6b1a6", drip=.028)
# style -> frame width, colour, material, how far the frame sticks out, sash width target
# frames are thin and muted: the glass must dominate the opening (real photos 009/010/126)
STYLES = {
    "white": dict(f=.055, c="#ddd9cf", mat="pvc",        out=.035, sash=1.0),
    "brown": dict(f=.050, c="#5c4936", mat="metal",      out=.035, sash=1.1),
    "dark":  dict(f=.050, c="#363a3e", mat="metal_dark", out=.035, sash=1.1),
    "old":   dict(f=.085, c="#8f8a7e", mat="wood",       out=.130, sash=.75),  # small panes, thick frame
    "strip": dict(f=.045, c="#7e8388", mat="metal",      out=.030, sash=1.5),
}

def _glass_tone(w, u, v):
    """Glass colour of one window, keyed only by its position on the wall: lod 0 and
    lod 1 of the same opening pick the same tone, and neighbours never share one."""
    rr = rng(round(w.p[0], 1), round(w.p[1], 1), round(u, 2), round(v, 2), "glass")
    p = rr.random()
    if p < .06: return GLASS_DARK                          # a few dark, unlit rooms
    if p < .17: return rr.choice(GLASS_CURT)               # a few pale curtained rooms
    return rr.choice(GLASS_TINTS)

def window(m, w, u, v, wd, h, lod=0, style="white", r=None, sill=True, depth=.08, blind=None):
    """One window in an opening cut by m.wall(). u, v = lower-left corner, n outwards."""
    if lod >= 2: return
    gc = _glass_tone(w, u, v)
    if lod or wd < .45 or h < .45:                          # far away or tiny: one glass quad
        m.panel("glass", w, u, v, wd, h, .02, gc); return
    if r is None: r = rng(round(w.p[0], 1), round(w.p[1], 1), round(u, 2), round(v, 2))
    st = STYLES.get(style) or STYLES["white"]
    f, c, mat, out = st["f"], st["c"], st["mat"], st["out"]
    g = .01 - depth                                        # glass plane, near the back of the reveal
    if gc == GLASS_DARK: g -= .03                          # dark rooms sit a bit deeper in the reveal
    u0, u1, v0, v1 = u, u + wd, v, v + h
    i0, i1 = u0 + f, u1 - f                                # inner edge of the frame
    at = lambda uu, vv, nn: w.at(uu, vv, nn)
    Q = []                                                 # frame: front ring + inner returns
    def quad(a, b, cc, d): Q.extend((a, b, cc, a, cc, d))
    quad(at(u0, v0, out), at(u1, v0, out), at(u1, v0 + f, out), at(u0, v0 + f, out))            # bottom strip
    quad(at(u0, v1 - f, out), at(u1, v1 - f, out), at(u1, v1, out), at(u0, v1, out))            # top strip
    quad(at(u0, v0 + f, out), at(i0, v0 + f, out), at(i0, v1 - f, out), at(u0, v1 - f, out))    # left strip
    quad(at(i1, v0 + f, out), at(u1, v0 + f, out), at(u1, v1 - f, out), at(i1, v1 - f, out))    # right strip
    quad(at(i0, v0 + f, out), at(i0, v0 + f, g), at(i0, v1 - f, g), at(i0, v1 - f, out))        # left return
    quad(at(i1, v0 + f, g), at(i1, v0 + f, out), at(i1, v1 - f, out), at(i1, v1 - f, g))        # right return
    quad(at(i0, v1 - f, g), at(i1, v1 - f, g), at(i1, v1 - f, out), at(i0, v1 - f, out))        # top return (seen from street)
    m.tri(mat, Q, color=c)
    ns = max(1, round(wd / st["sash"])) if style != "strip" else max(1, round(wd / 1.5))       # sashes
    if ns < 3 and r.random() < .25: ns += 1                      # some flats have one sash more
    mw = f * .8; Q = []
    jit = wd - 2 * f > 4 * mw                                    # room for an irregular bay split
    for k in range(1, ns):                                       # sash mullions: one bar in front of the glass
        x = u0 + wd * k / ns + (r.uniform(-.10, .10) * wd / ns if jit else 0)
        quad(at(x - mw / 2, v0 + f, out), at(x + mw / 2, v0 + f, out), at(x + mw / 2, v1 - f, out), at(x - mw / 2, v1 - f, out))
    if Q: m.tri(mat, Q, color=c)
    if h > 1.2 and r.random() < .14:                             # small top vent bar, only on some windows
        vh = v0 + f + (h - 2 * f) * r.uniform(.60, .84); Q = []
        for k in range(ns):
            a = u0 + f + (wd - 2 * f) * k / ns + (mw / 2 if ns > 1 else 0)
            b = u0 + f + (wd - 2 * f) * (k + 1) / ns - (mw / 2 if ns > 1 else 0)
            quad(at(a, vh, g + .02), at(b, vh, g + .02), at(b, vh + .05, g + .02), at(a, vh + .05, g + .02))
        if Q: m.tri(mat, Q, color=c)
    m.panel("glass", w, i0, v0 + f, wd - 2 * f, h - 2 * f, g, gc)
    if sill:                                               # outside sill: top, front, underside, drip lip
        a, b, n1 = u - .05, u + wd + .05, out + .03
        m.quad(SILL["mat"], at(a, v, n1), at(b, v, n1), at(b, v, -.02), at(a, v, -.02), SILL["c"])
        m.quad(SILL["mat"], at(a, v - .05, n1), at(b, v - .05, n1), at(b, v, n1), at(a, v, n1), SILL["c"])
        m.quad(SILL["mat"], at(a, v - .05, -.02), at(b, v - .05, -.02), at(b, v - .05, n1), at(a, v - .05, n1), SILL["c"])
        m.quad(SILL["mat"], at(a, v - .05 - SILL["drip"], out + .015), at(b, v - .05 - SILL["drip"], out + .015),
               at(b, v - .05, n1), at(a, v - .05, n1), SILL["c"])
    if blind is None: blind = r.random() < .24 and r.uniform(.12, .55)
    if blind is True: blind = .4
    if blind:
        bh = (h - 2 * f) * min(.60, max(.08, float(blind)))
        m.panel("fabric", w, i0, v1 - f - bh, wd - 2 * f, bh, g + .01, r.choice(BLIND_COLS))

def _style(r, style):
    """Per-flat frame variation on top of the requested base style."""
    p = r.random()
    if p < .07: return "old"
    if p < .14: return "brown"
    if p < .19: return "dark"
    if p < .24: return "white"
    return style

def facade(m, w, lod, r, wall_mat, color, floors, bays, storey, v0, ww=1.5, wh=1.5, sillh=.9, style="white", skip=None, door_bays=()):
    """Complete wall with a regular window grid: cuts, reveals, windows."""
    if lod == 2 or w.L < 1.2 or bays < 1: m.wall("flat" if lod == 2 else wall_mat, w, color=color); return
    s = w.L / bays; ww = min(ww, s - .4)
    L = [(f, b, b * s + (s - ww) / 2, v0 + f * storey + sillh) for f in range(floors) for b in range(bays)
         if not (skip and skip(f, b)) and not (f == 0 and b in door_bays)]
    if lod:
        m.wall(wall_mat, w, color=color)
        if bays > 10:                                      # long walls: one glass strip per floor
            for f in range(floors):
                us = [(u, v) for fl, _, u, v in L if fl == f]
                if us:
                    su = min(u for u, _ in us); sv = us[0][1]
                    m.panel("glass", w, su, sv, max(u for u, _ in us) + ww - su, wh, .02, _glass_tone(w, su, sv))
        else:
            for _, _, u, v in L: m.panel("glass", w, u, v, ww, wh, .02, _glass_tone(w, u, v))
    else:
        m.wall(wall_mat, w, [Opening(u, v, ww, wh, .16) for _, _, u, v in L], color=color)
        fstyle = {f: _style(r, style) for f in range(floors)}   # one window type per floor, not confetti
        for fl, _, u, v in L:
            if v + wh < w.H - .02:
                window(m, w, u, v, ww, wh, 0, fstyle[fl], r, sill=r.random() < .82,
                       blind=r.random() < .24 and r.uniform(.12, .55))

def demo(m):
    """Variants side by side, for ./ks shot --part windows"""
    from ks import Wall
    w = Wall((0, 0), (15, 0), 0, 9.6); facade(m, w, 0, rng("demo"), "plaster", "#d8cdb4", 3, 5, 3.0, .5, ww=1.6, wh=1.7)
    w1 = Wall((0, 6), (15, 6), 0, 9.6); facade(m, w1, 1, rng("demo"), "plaster", "#d8cdb4", 3, 5, 3.0, .5, ww=1.6, wh=1.7)
    w2 = Wall((0, -6), (15, -6), 0, 3.4)
    styles = [("white", None), ("brown", .5), ("dark", False), ("old", None), ("strip", None), ("white", .3)]
    ops = [Opening(.8 + i * 2.4, 1.0, 1.8, 1.6, .16) for i in range(len(styles))]
    m.wall("plaster", w2, ops, color="#cfc4ab")
    for (st, bl), o in zip(styles, ops): window(m, w2, o.u, o.v, o.w, o.h, 0, st, rng("demo", st, o.u), blind=bl)
    w3 = Wall((0, -10), (15, -10), 0, 3.4)                # glass tones per window: tints + 1 dark + 2 curtained
    ops3 = [Opening(.8 + i * 1.3, .6, 1.2, 1.5, .16) for i in range(9)]
    m.wall("plaster", w3, ops3, color="#cfc4ab")
    for o in ops3: window(m, w3, o.u, o.v, o.w, o.h, 0, "white", rng("demo3", o.u))