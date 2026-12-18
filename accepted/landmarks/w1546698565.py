"""УМБАЛ „Св. Екатерина" (hospital, бул. Пенчо Славейков 52A): a long, low two-storey
institutional block wrapped around a service court - the zigzag outline in the data is
four wings of one 9 m prism (all four parts are 9.0 m), not four buildings.

Look: sun-faded cream plaster (#d0cab9) on a stone plinth, two 4.5 m storeys with a
string course between them, a regular grid of white PVC windows (taller ones upstairs),
AC units under some upstairs windows, downpipes, a cornice under the parapet. The main
entrance is on the NE face (data: edge 1, at 13.4 m): glass-and-metal doors under a
concrete slab canopy, and above it the dark-blue plate "УМБАЛ „СВ. ЕКАТЕРИНА"" in
off-white stroke lettering. A second, simpler entrance sits on edge 17 (at 18.7 m) down
the 2.6 m slope - steep concrete steps. The narrow court behind the rounded notch (edges
23-32) stays plain. Flat roof with parapet, stair bulkhead and rooftop kit; a concrete
apron drapes the sloped site (ground falls -15.2 to -17.9 m across the plot).

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Opening
from arch.utility import _ccw, walls, same, _weather, _tint, _Shim
from parts.windows import window, GLASS
from parts.entrances import entrance
from parts.roofs import flat_roof

WALL = "#d0cab9"        # sun-faded cream plaster
PLINTH = "#a29a8c"      # stone base
STRIP = "#aca79a"       # string course between storeys
CORNICE = "#c4bfb4"
ROOF = "#77766f"
SIGN_BG = "#2e4257"     # dark blue plate
SIGN_TX = "#ece9df"     # off-white lettering
AC = "#c9c6bd"
APRON = "#9b968b"

ST = 4.5                # storey height; 2 x 4.5 = 9.0 m eaves
NOTCH = set(range(23, 33))          # service-court walls around the rounded notch: plain
TEXT = 'УМБАЛ „СВ. ЕКАТЕРИНА"'


# ------------------------------------------------------------------ stroke lettering
# Segments in units of the cap height (box ~0.6 wide x 0.93 tall), stencil style.
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .5), (.46, .5)),
          ((.46, .5), (.46, 0)), ((0, 0), (.46, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.4, .5)),
          ((0, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((0, 0), (.4, 0))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.48, .93))],
    "Д": [((.1, .93), (.48, .93)), ((.1, .93), (.02, 0)), ((.48, .93), (.56, 0)),
          ((0, 0), (.58, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .46), (.44, .46)), ((0, 0), (.5, 0))],
    "Ж": [((.29, 0), (.29, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93)),
          ((0, .93), (.29, .5)), ((.29, .5), (.58, .93)), ((0, 0), (.29, .5)), ((.29, .5), (.58, 0))],
    "З": [((.06, .93), (.52, .93)), ((.52, .93), (.52, .52)), ((.1, .52), (.52, .52)),
          ((.52, .52), (.52, 0)), ((.06, 0), (.52, 0))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
    "К": [((0, 0), (0, .93)), ((.56, .93), (.05, .46)), ((.05, .46), (.56, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.6, 0))],
    "М": [((0, 0), (0, .93)), ((.66, 0), (.66, .93)), ((0, .93), (.33, .4)), ((.33, .4), (.66, .93))],
    "Н": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .46), (.58, .46))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "П": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .93), (.58, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((0, 0), (.52, 0))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "У": [((0, .93), (.29, .36)), ((.58, .93), (.29, .36)), ((.29, .36), (.17, 0))],
    "Ъ": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((0, .46), (.4, .46)),
          ((.4, .46), (.4, 0)), ((0, 0), (.4, 0)), ((.62, 0), (.62, .93))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, 0)), ((.5, 0), (.7, 0))],
    "Ф": [((.29, 0), (.29, .93)),
          ((.55, .46), (.47, .75)), ((.47, .75), (.29, .8)), ((.29, .8), (.11, .75)),
          ((.11, .75), (.03, .46)), ((.03, .46), (.11, .17)), ((.11, .17), (.29, .13)),
          ((.29, .13), (.47, .17)), ((.47, .17), (.55, .46))],
    "Х": [((0, 0), (.58, .93)), ((.58, 0), (0, .93))],
    "Ч": [((.05, .93), (.05, .46)), ((.05, .46), (.55, .46)), ((.55, 0), (.55, .93))],
    "Я": [((.55, 0), (.55, .93)), ((.06, .93), (.55, .93)), ((.06, .93), (.06, .6)),
          ((.06, .6), (.3, .46)), ((.3, .46), (.55, .46)), ((.3, .46), (.62, 0))],
    "3": [((.06, .93), (.52, .93)), ((.52, .93), (.52, 0)), ((.14, .46), (.52, .46)),
          ((.06, 0), (.52, 0))],
    "1": [((.29, .93), (.29, 0)), ((.13, .74), (.29, .93))],
    "„": [((.03, .24), (.13, .02)), ((.19, .24), (.29, .02))],
    "\"": [((.07, .93), (.07, .72)), ((.25, .93), (.25, .72))],
    ".": [((.22, .05), (.3, .05))],
}
ADV = .74
NARROW = {"„": .34, "\"": .34, ".": .34, "1": .5}


def _adv(c):
    return NARROW.get(c, ADV)


def _text_width(s, h):
    return sum((.36 if c == " " else _adv(c)) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    """One letter stroke as a flat quad on the plane of wall w, from a to b (u, v metres)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .36 * h
            continue
        for ga, gb in GLYPHS[ch]:
            _stroke(m, w, (x + ga[0] * h, v + ga[1] * h), (x + gb[0] * h, v + gb[1] * h),
                    .13 * h, n, color)
        x += _adv(ch) * h


def name_sign(m, w, uc, v, text, bg, fg, h):
    """Plate standing 10 cm off the wall with stroke lettering 2.5 cm in front of it."""
    tw = _text_width(text, h)
    u0 = uc - tw / 2 - .28
    m.block("plastic", w, u0, v, tw + .56, .93 * h + .36, .02, .10, bg)
    sign_text(m, w, uc - tw / 2, v + .18, h, text, fg, .125)
    return u0, u0 + tw + .56


def _grime(m, w, r, wc, zg, op=()):
    """Heavier weathering on top of _weather: broad sun-faded plaster patches and
    long drip stains, as on the real Sofia hospitals. Its own offset planes
    (7 cm patches, 9 cm stains) so nothing shares a plane with the wall, the
    plinth or _weather's thin streaks."""
    if w.L < 1.2 or w.H < 1.6:
        return
    gv = max(0.0, zg - w.z0)

    def hit(u, v, pw, ph):
        return any(not (u + pw < o.u or u > o.u + o.w or v + ph < o.v or v > o.v + o.h)
                   for o in op)
    for k in range(r.randint(2, 4)):                       # faded patches
        pw = r.uniform(1.2, 3.0); ph = r.uniform(1.0, 2.4)
        hi = w.H - .6 - ph
        if hi < gv + .5:
            continue
        pu = r.uniform(0, max(.1, w.L - pw)); pv = r.uniform(gv + .5, hi)
        if not hit(pu, pv, pw, ph):
            m.panel("plaster", w, pu, pv, pw, ph, .07, _tint(wc, r.uniform(.9, 1.08)))
    for k in range(r.randint(2, 4)):                       # drip stains under the eaves
        pw = r.uniform(.08, .2); hgt = r.uniform(1.6, min(4.0, (w.H - .5) * .8))
        pu = r.uniform(.1, max(.2, w.L - .1 - pw)); pv = w.H - .5 - hgt
        if not hit(pu, pv, pw, hgt):
            m.panel("plaster", w, pu, pv, pw, hgt, .09, _tint(wc, r.uniform(.7, .84)))


def forecourt(m, w, uc, v0, zg, r, op=()):
    """Human-scale kit beside the door, like every Sofia institution has: a
    notice board with posters and a concrete planter. Boards skip any wall
    with an opening under them."""
    def hit(u, v, pw, ph):
        return any(not (u + pw < o.u or u > o.u + o.w or v + ph < o.v or v > o.v + o.h)
                   for o in op)
    side = uc + 2.3
    if hit(side, v0 + .95, 1.4, 1.0) or side + 1.5 > w.L - .4:
        side = uc - 3.7
    if side > .4 and not hit(side, v0 + .95, 1.4, 1.0):
        m.block("metal_dark", w, side, v0 + .95, 1.4, 1.0, .02, .06, "#5f5c54")
        for i in range(3):
            m.panel("plastic", w, side + .13 + i * .42, v0 + 1.06, .34, .78, .08,
                    r.choice(("#b9b3a4", "#a8b0ac", "#b5a89b", "#c2bcae")))
    pu = uc - 3.6                                          # planter, in front of the plinth
    if pu > .5 and pu + 1.6 < w.L - .3:
        ring = _ccw([w.at(pu, 0, .07)[:2], w.at(pu + 1.6, 0, .07)[:2],
                     w.at(pu + 1.6, 0, .95)[:2], w.at(pu, 0, .95)[:2]])
        m.prism("concrete", ring, zg - .3, zg + .55, [], color="#a49f93",
                top_mat="soil", top_color="#6a5b45")


def roof_kit(m, R, z1, rc, r):
    """Rooftop kit so no roof plane stays an empty grey sheet from above: a grid
    walk over the deck picks spread-out spots (>= 5 m apart, inside the parapet)
    for vent boxes, a pipe run and a tank."""
    P = Polygon(_ccw(R))
    inner = P.buffer(-1.6, join_style=2)
    if inner.is_empty:
        return
    x0, y0, x1, y1 = inner.bounds
    cands = [(x, y) for x in np.arange(x0 + 2, x1 - 2, 3.0)
             for y in np.arange(y0 + 2, y1 - 2, 3.0)
             if inner.contains(Point(x, y)) and inner.contains(Point(x + 1.5, y + 1.5))]
    r.shuffle(cands)
    spots = []
    for (x, y) in cands:
        if all((x - sx) ** 2 + (y - sy) ** 2 > 25 for (sx, sy) in spots):
            spots.append((x, y))
        if len(spots) >= 7:
            break
    spec = [(1.5, 1.0, .6), (1.5, 1.0, .6), (.7, .7, .85), (1.5, 1.0, .6),
            (8.0, .35, .4), (1.5, 1.0, .6), (2.4, 1.8, 1.5)]
    for (x, y), (wx, wy, h) in zip(spots, spec):
        sq = [(x - wx / 2, y - wy / 2), (x + wx / 2, y - wy / 2),
              (x + wx / 2, y + wy / 2), (x - wx / 2, y + wy / 2)]
        m.prism("metal", sq, z1 - .05, z1 + h, [],
                color="#8f8d85" if wx * wy < 2.0 else "#b7b4ab")
        if wx * wy >= 2.0:                                 # equipment pad under the big kit
            m.prism("concrete", [(x - wx / 2 - .4, y - wy / 2 - .4),
                                 (x + wx / 2 + .4, y - wy / 2 - .4),
                                 (x + wx / 2 + .4, y + wy / 2 + .4),
                                 (x - wx / 2 - .4, y + wy / 2 + .4)],
                    z1 - .05, z1 + .12, [], color="#a49f93")
    inner3 = P.buffer(-3.2, join_style=2)                  # weathered membrane patches
    for (x, y) in spots[:3]:
        wx, wy = r.uniform(5.0, 9.0), r.uniform(4.0, 7.0)
        px, py = x + 3.5, y - 2.5
        sq = [(px - wx / 2, py - wy / 2), (px + wx / 2, py - wy / 2),
              (px + wx / 2, py + wy / 2), (px - wx / 2, py + wy / 2)]
        if inner3.buffer(-.5).contains(Polygon(sq).representative_point()) and \
                all(inner3.contains(Point(p)) for p in sq):
            m.polygon("roof_bitumen", sq, z1 + .03,
                      color=_tint(rc, r.uniform(.9, 1.1)))


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0                       # ground line in wall coords
    n_ring = len(R)

    if lod == 2:
        m.prism("flat", R, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(R, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}

    def find_wall(i):
        p, q = R[i], R[(i + 1) % n_ring]
        for _e, w in ws:
            if np.allclose(w.p, p, atol=1e-6) and np.allclose(w.q, q, atol=1e-6):
                return w
        return None

    ents = [e for e in b.get("entrances") or [] if e.get("kind") == "yes"]
    ew, eu = {}, {}
    for e in ents:
        i = e.get("edge")
        w = find_wall(i) if i is not None and 0 <= i < n_ring else None
        if w is not None:
            ew[i] = w
            eu[i] = min(float(e.get("at") or w.L / 2), w.L - 1.6)
    main = min(ew, key=lambda i: (E.get(i) or {}).get("road_dist", 99)) if ew else None
    sec = max(ew, key=lambda i: (E.get(i) or {}).get("road_dist", -1)) if len(ew) > 1 else None
    main_ops = ()
    tw_sign = _text_width(TEXT, .5)
    uc1 = 0.0
    if main is not None:
        uc1 = min(eu[main], ew[main].L - tw_sign / 2 - .56)

    for i, (_e, w) in enumerate(ws):
        if w.L < .4:
            continue
        e = E.get(i) or {}
        party = e.get("party", 0) > .5
        ops, wins = [], []
        if (not party) and i not in NOTCH and w.L >= 1.2:
            n = max(1, round(w.L / 3.3))
            s = w.L / n
            for f in range(2):
                if f == 0:
                    vv, ww, wh = v0 + .9, min(1.7, s - .6), 1.95
                else:
                    vv, ww, wh = v0 + ST + .65, min(1.6, s - .6), 2.5
                if ww < .9:
                    continue
                for k in range(n):
                    u = k * s + (s - ww) / 2
                    skip = False
                    for j in (main, sec):
                        if j is not None and same(w, ew[j]):
                            if u - .2 < eu[j] + 1.55 and u + ww + .2 > eu[j] - 1.55:
                                skip = True
                    if skip:
                        continue
                    wins.append((u, vv, ww, wh, f))
                    if lod == 0:
                        ops.append(Opening(u, vv, ww, wh, .16))
        if main is not None and same(w, ew[main]):
            main_ops = tuple(ops)
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)
        for (u, vv, ww, wh, _f) in wins:
            if lod == 0:
                # mixed frame ages, like the real facades: mostly white PVC,
                # some untouched wooden boxes, some old brown aluminium
                st = r.random()
                style = "white" if st < .6 else (
                    "old" if st < .78 else ("brown" if st < .9 else "dark"))
                window(m, w, u, vv, ww, wh, 0, style, r)
            else:
                m.panel("glass", w, u, vv, ww, wh, .02, GLASS)
        if lod == 0:
            # stone plinth, kept clear of both doorways
            gaps = [(eu[j] - 1.55, eu[j] + 1.55) for j in (main, sec)
                    if j is not None and same(w, ew[j])]
            run0 = 0.0
            for g0, g1 in sorted(gaps):
                if g0 - run0 > .1:
                    m.block("stone", w, run0, 0, g0 - run0, v0 + .35, 0, .045, PLINTH)
                run0 = max(run0, g1)
            if w.L - run0 > .1:
                m.block("stone", w, run0, 0, w.L - run0, v0 + .35, 0, .045, PLINTH)
            # string course between the storeys
            m.block("concrete", w, 0, v0 + ST - .07, w.L, .14, 0, .09, STRIP)
            # cornice under the eaves
            m.block("concrete", w, 0, w.H - .45, w.L, .18, 0, .07, CORNICE)
            # AC units under some upstairs windows
            for (u, vv, ww, wh, f) in wins:
                if f == 1 and r.random() < .26:
                    uc = u + ww / 2
                    m.block("metal", w, uc - .325, vv - .52, .65, .40, .04, .30, AC)
                    m.panel("metal_dark", w, uc - .26, vv - .46, .52, .26, .325, "#8f8d85")
            # downpipe near one end, clear of the doorways
            if w.L > 3 and r.random() < .45:
                cands = [.14, w.L - .23]
                for j in (main, sec):
                    if j is not None and same(w, ew[j]):
                        cands = [c for c in cands if abs(c - eu[j]) > 2.0] or cands
                up = r.choice(cands)
                m.block("metal", w, up, 0, .09, w.H - .5, .03, .13, "#8e8b83")
            _weather(m, w, r, wc, zg, tuple(ops))
            _grime(m, w, r, wc, zg, tuple(ops))

    # ---- entrances: main (NE face, slab canopy + name sign), secondary down the slope
    if lod <= 1 and main is not None:
        entrance(m, ew[main], eu[main], v0, lod, "panel", r)
        if lod == 0:
            name_sign(m, ew[main], uc1, v0 + 2.95, TEXT, SIGN_BG, SIGN_TX, .5)
            forecourt(m, ew[main], eu[main], v0, zg, r, main_ops)
    if lod <= 1 and sec is not None:
        entrance(m, ew[sec], eu[sec], v0, lod, "modern", r)

    # concrete apron draping the sloped site
    if lod == 0:
        m.drape("concrete", Polygon(R).buffer(.9), .15, 2.0, APRON)   # above grass (+.06) and pavement (+.13) near the wall

    # flat roof with parapet, stair bulkhead, vents
    flat_roof(m, _Shim(R, holes, rc), z1, lod, r, parapet=.5, color=rc, details=True)
    if lod == 0:
        roof_kit(m, R, z1, rc, r)