"""Център по физиотерапия и рехабилитация (university kind): one long, low 1970s
institutional hall on the bend of the service streets - a single 8.7 m storey with
two light-wells cut into its south half (the data's holes), one entrance.

Look: sun-faded warm-grey plaster (#c8c2b2) on a stone plinth, a tall row of
physio-hall windows (sill +0.9 m, head +4.2 m) under a decorative belt at +4.9 m and
a narrower clerestory band (+5.6..+7.0 m) that lights the hall from above; thin
cornice under the parapet. The entrance is on the street side (edge 17, the only
wall close to a road and long enough - the data lists no entrance records): glass
doors under a concrete slab canopy, and above it the dark plate
"ЦЕНТЪР ПО ФИЗИОТЕРАПИЯ / И РЕХАБИЛИТАЦИЯ" in off-white stroke lettering on one
plate, so the end window bays survive. Four tenant
signs hang where the data puts them: the green "ПС СОФИЯ 31" post-office plate and
"РЕХАБИЛИТАЦИЯ" + "УНИВЕРСИТЕТСКА БИБЛИОТЕКА" on the long north-west wall (edge 23;
the library POI sits on the 1.9 m edge 0, too short for a sign, so it moves to the
next wall that fits), "АУДИТОРИЯ ЧИЛОВ" on edge 5. Window bays the plates would
cover are skipped, so nothing is ever pasted over a window. Light-well walls stay
plain; the wells get a darker concrete yard. Flat roof, 45 cm parapet.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Opening
from arch.utility import _ccw, walls, same, _weather, _tint, _Shim
from parts.windows import window, GLASS
from parts.entrances import entrance
from parts.roofs import flat_roof

WALL = "#c8c2b2"        # sun-faded warm grey plaster
PLINTH = "#9d968a"      # stone base
STRIP = "#ada89b"       # decorative belt between hall and clerestory
CORNICE = "#bcb7ab"
ROOF = "#7d7a72"
SIGN_BG = "#37474f"     # dark blue-grey plate
SIGN_TX = "#ece9df"     # off-white lettering
TEN_BG = "#d6d2c4"      # light tenant plates
TEN_TX = "#3a3d40"
POST_BG = "#1e6b40"     # Bulgarian post green
APRON = "#9b968b"
YARD = "#8f8a80"        # light-well paving, a shade darker than the apron

# Two stacked lines instead of one 9.5 m ribbon: the plate then covers only the
# middle bays, so the entrance wall keeps tall windows at both ends.
TEXT_LINES = ("ЦЕНТЪР ПО ФИЗИОТЕРАПИЯ", "И РЕХАБИЛИТАЦИЯ")
SIGN_H = .34            # letter cap height of the name
SIGN_V = 2.95           # plate bottom above the ground floor
SILL1, HEAD1 = .9, 4.2  # tall hall windows
BELT_V, BELT_H = 4.9, .22
SILL2, HEAD2 = 5.6, 7.0  # clerestory
TEN_V = 2.45            # tenant plate bottom above ground
# (edge, at, cap height, text, plate, letters) - positions from the data's POIs
TENANTS = (
    (23, 1.69, .20, "ПС СОФИЯ 31", POST_BG, SIGN_TX),
    (23, 9.84, .28, "РЕХАБИЛИТАЦИЯ", TEN_BG, TEN_TX),
    (23, 22.70, .26, "УНИВЕРСИТЕТСКА БИБЛИОТЕКА", TEN_BG, TEN_TX),
    (5, 11.14, .26, "АУДИТОРИЯ ЧИЛОВ", TEN_BG, TEN_TX),
)


# ------------------------------------------------------------------ stroke lettering
# Same stencil hand as the hospital next door: segments in units of the cap height.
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


def tenant_sign(m, w, uc, v, h, text, bg, fg):
    """Smaller plate for one tenant, 7 cm off the wall."""
    tw = _text_width(text, h)
    u0 = uc - tw / 2 - .28
    m.block("plastic", w, u0, v, tw + .56, .93 * h + .30, .02, .07, bg)
    sign_text(m, w, uc - tw / 2, v + .15, h, text, fg, .09)
    return u0, u0 + tw + .56


def name_sign_lines(m, w, uc, v, lines, bg, fg, h):
    """One plate, two stacked lines, 10 cm off the wall; lettering 2.5 cm in front."""
    tw = max(_text_width(t, h) for t in lines)
    u0 = uc - tw / 2 - .28
    lh = 1.5 * h
    m.block("plastic", w, u0, v, tw + .56, lh + .93 * h + .36, .02, .10, bg)
    for i, t in enumerate(lines):                          # first line on top
        sign_text(m, w, uc - _text_width(t, h) / 2,
                  v + .18 + (len(lines) - 1 - i) * lh, h, t, fg, .125)
    return u0, u0 + tw + .56


def _grime(m, w, r, wc, zg, op=()):
    """Heavier weathering on top of _weather: broad sun-faded plaster patches and
    long drip stains, as on the real Sofia institutions. Its own offset planes
    (7 cm patches, 9 cm stains) so nothing shares a plane with the wall, the
    plinth, the belt or _weather's thin streaks."""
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
        m.prism("flat", R, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(R, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}

    def find_wall(i):
        p, q = R[i], R[(i + 1) % n_ring]
        for _e, w in ws:
            if np.allclose(w.p, p, atol=1e-6) and np.allclose(w.q, q, atol=1e-6):
                return w
        return None

    # ---- entrance: the data lists none; take the free wall closest to a road
    cand = [(e.get("road_dist", 99), i) for i, e in E.items()
            if i < n_ring and e.get("party", 0) < .5 and e["len"] > 8]
    mw, mu, uc1, mw_ops = None, 0.0, 0.0, ()
    if cand:
        mi = min(cand)[1]
        mw = find_wall(mi)
        if mw is not None:
            mu = mw.L / 2
            tw = max(_text_width(t, SIGN_H) for t in TEXT_LINES)
            uc1 = min(max(mu, tw / 2 + .56), mw.L - tw / 2 - .56)

    # ---- sign zones: window bays these plates cover are skipped
    zones = []                                        # (wall, u0, u1, v0, v1)
    sign_ph = 1.5 * SIGN_H + .93 * SIGN_H + .36      # two-line plate height
    if mw is not None:
        tw = max(_text_width(t, SIGN_H) for t in TEXT_LINES)
        zones.append((mw, uc1 - tw / 2 - .38, uc1 + tw / 2 + .38,
                      v0 + SIGN_V - .10, v0 + SIGN_V + sign_ph + .10))
    tenant = []
    for (ei, at, h, text, bg, fg) in TENANTS:
        w = find_wall(ei)
        if w is None:
            continue
        tw = _text_width(text, h)
        pw = tw + .56
        uc = min(max(at, pw / 2 + .35), w.L - pw / 2 - .35)
        if uc - pw / 2 < .15 or uc + pw / 2 > w.L - .15:
            continue
        tenant.append((w, uc, v0 + TEN_V, h, text, bg, fg))
        zones.append((w, uc - pw / 2 - .10, uc + pw / 2 + .10,
                      v0 + TEN_V - .08, v0 + TEN_V + .93 * h + .38))

    def blocked(w, u, vv, ww, wh):
        for (sw, u0, u1, sv0, sv1) in zones:
            if same(w, sw) and u < u1 and u + ww > u0 and vv < sv1 and vv + wh > sv0:
                return True
        return False

    for i, (_e, w) in enumerate(ws):
        if w.L < .4:
            continue
        e = E.get(i) or {}
        party = e.get("party", 0) > .5
        inner = i >= n_ring                       # light-well walls: plain concrete
        ops, wins = [], []
        if (not party) and (not inner) and w.L >= 1.2:
            # tall hall-floor windows, bays of L/3.2
            n = max(1, round(w.L / 3.2))
            s = w.L / n
            ww = min(1.7, s - .6)
            if ww >= .9:
                for k in range(n):
                    u = k * s + (s - ww) / 2
                    if mw is not None and same(w, mw) \
                            and u - .2 < mu + 1.6 and u + ww + .2 > mu - 1.6:
                        continue                                    # door zone
                    vv = v0 + SILL1
                    if blocked(w, u, vv, ww, HEAD1 - SILL1):
                        continue
                    wins.append((u, vv, ww, HEAD1 - SILL1))
                    if lod == 0:
                        ops.append(Opening(u, vv, ww, HEAD1 - SILL1, .16))
            # clerestory above the belt, bays of L/2.8
            n2 = max(1, round(w.L / 2.8))
            s2 = w.L / n2
            ww2 = min(1.4, s2 - .5)
            if ww2 >= .7:
                for k in range(n2):
                    u = k * s2 + (s2 - ww2) / 2
                    vv = v0 + SILL2
                    if blocked(w, u, vv, ww2, HEAD2 - SILL2):
                        continue
                    wins.append((u, vv, ww2, HEAD2 - SILL2))
                    if lod == 0:
                        ops.append(Opening(u, vv, ww2, HEAD2 - SILL2, .16))
        if mw is not None and same(w, mw):
            mw_ops = tuple(ops)
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)
        for (u, vv, ww, wh) in wins:
            if lod == 0:
                # mixed frame ages: mostly white PVC, some old brown aluminium,
                # a few dark replacements - the hall must not read as a stencil
                st = r.random()
                style = "white" if st < .7 else ("brown" if st < .85 else "dark")
                window(m, w, u, vv, ww, wh, 0, style, r)
            else:
                m.panel("glass", w, u, vv, ww, wh, .02, GLASS)
        if lod == 0 and not inner:
            # stone plinth, kept clear of the entrance
            if mw is not None and same(w, mw):
                if mu - 1.6 > .1:
                    m.block("stone", w, 0, 0, mu - 1.6, v0 + .35, 0, .045, PLINTH)
                if w.L > mu + 1.6:
                    m.block("stone", w, mu + 1.6, 0, w.L - mu - 1.6, v0 + .35, 0, .045, PLINTH)
            elif w.L >= 1.2:
                m.block("stone", w, 0, 0, w.L, v0 + .35, 0, .045, PLINTH)
            # decorative belt + cornice under the eaves
            m.block("concrete", w, 0, v0 + BELT_V, w.L, BELT_H, 0, .05, STRIP)
            m.block("concrete", w, 0, w.H - .45, w.L, .18, 0, .07, CORNICE)
            # downpipe near one end, clear of the doorway
            if w.L > 3 and r.random() < .35:
                cands = [.14, w.L - .23]
                if mw is not None and same(w, mw):
                    cands = [c for c in cands if abs(c - mu) > 2.0] or cands
                up = r.choice(cands)
                m.block("metal", w, up, 0, .09, w.H - .5, .03, .13, "#8e8b83")
            _weather(m, w, r, wc, zg, tuple(ops))
            _grime(m, w, r, wc, zg, tuple(ops))

    # ---- entrance + name sign
    if mw is not None:
        entrance(m, mw, mu, v0, lod, "panel", r)
        if lod <= 1:
            name_sign_lines(m, mw, uc1, v0 + SIGN_V, TEXT_LINES, SIGN_BG, SIGN_TX, SIGN_H)
        if lod == 0:
            forecourt(m, mw, mu, v0, zg, r, mw_ops)
        # tenant plates
        if lod <= 1:
            for (w, uc, vv, h, text, bg, fg) in tenant:
                tenant_sign(m, w, uc, vv, h, text, bg, fg)

    # ---- ground: concrete apron all round, darker paving in the light wells
    if lod == 0:
        m.drape("concrete", Polygon(R, holes).buffer(.9), .15, 2.0, APRON)   # above grass (+.06) and pavement (+.13) near the wall
        for h in holes:
            m.drape("concrete", Polygon(h), .12, 2.0, YARD)

    # flat roof with parapet; the wells stay open through it
    flat_roof(m, _Shim(R, holes, rc), z1, lod, r, parapet=.45, color=rc, details=True)