"""Висше училище по телекомуникации и пощи (University of Telecommunications and Post, UTP),
Акад. Стефан Младенов 1, Sofia (Dianabad / Krasno pole) - the main faculty building.

A plain but dignified 1970s socialist-era institutional block: three storeys under a
9 m eaves, the data's irregular 14-point footprint (a long bar along Проф. арх. Петър
А. Ташев with a stepped south-west wing), flat roof with a low parapet. Sun-faded
warm-grey plaster on a stone plinth, a thin cornice under the eaves, a regular grid
of 1.6 x 1.7 m windows (sill +0.95 m, 3.0 m storey) in thin white/brown frames.
The MAIN entrance is on the south-west court facade (edge 9, data "at" 10.03): metal
and glass double door under a concrete slab canopy, and above it the two-line name
plate "ВИСШЕ УЧИЛИЩЕ / ПО ТЕЛЕКОМУНИКАЦИИ И ПОЩИ" in off-white stroke lettering on a
dark slate-blue plate - window bays the plate would cover are skipped. Two more
side entrances on the long street facade (data at 13.06 and 78.51) get the same
panel entrance kit. Concrete apron all round, a few AC units on the side walls.

Params: wall_color, roof_color, height."""
import math
from shapely.geometry import Polygon
from ks import Wall, Opening
from arch.utility import _ccw, _tint, _Shim
from parts.windows import facade, window, GLASS
from parts.entrances import entrance
from parts.roofs import flat_roof
from parts.clutter import ac_unit

WALL = "#c9c2b0"          # sun-faded warm grey plaster
PLINTH = "#9d968a"        # stone base
CORNICE = "#b9b4a6"
SIGN_BG = "#33424d"       # dark slate-blue plate
SIGN_TX = "#e9e6da"       # off-white lettering
ROOF = "#7d7a72"
APRON = "#9b968b"

STOREY = 3.0              # 3 floors * 3.0 = 9.0 m to the eaves (data height)
SILL = 0.95
WW, WH = 1.6, 1.7
SIGN_H = 0.42             # letter cap height
SIGN_V = 6.12             # plate bottom above the ground floor, over the canopy
BAND = "#d3ccbc"          # thin string course at each floor line, a shade off the plaster
TEXT_LINES = ("ВИСШЕ УЧИЛИЩЕ", "ПО ТЕЛЕКОМУНИКАЦИИ И ПОЩИ")


# ------------------------------------------------------------------ stroke lettering
# Stencil hand in units of the cap height (copied and extended from the physio-centre
# landmark next door: the UTP name needs Ш and Щ on top of that set).
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.4, .5)),
          ((0, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((0, 0), (.4, 0))],
    "Д": [((.1, .93), (.48, .93)), ((.1, .93), (.02, 0)), ((.48, .93), (.56, 0)),
          ((0, 0), (.58, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .46), (.44, .46)), ((0, 0), (.5, 0))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
    "К": [((0, 0), (0, .93)), ((.56, .93), (.05, .46)), ((.05, .46), (.56, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.6, 0))],
    "М": [((0, 0), (0, .93)), ((.66, 0), (.66, .93)), ((0, .93), (.33, .4)), ((.33, .4), (.66, .93))],
    "Н": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .46), (.58, .46))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "П": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .93), (.58, .93))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((0, 0), (.52, 0))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "У": [((0, .93), (.29, .36)), ((.58, .93), (.29, .36)), ((.29, .36), (.17, 0))],
    "Ч": [((.05, .93), (.05, .46)), ((.05, .46), (.55, .46)), ((.55, 0), (.55, .93))],
    "Ш": [((0, 0), (0, .93)), ((.29, 0), (.29, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, 0))],
    "Щ": [((0, 0), (0, .93)), ((.29, 0), (.29, .93)), ((.58, 0), (.58, .93)),
          ((0, 0), (.5, 0)), ((.5, 0), (.64, .16))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, 0), (.5, 0)), ((.5, 0), (.7, 0))],
}
ADV = .74


def _text_width(s, h):
    return sum((.36 if c == " " else ADV) * h for c in s)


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
        x += ADV * h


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


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + float(P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0                       # ground line in wall coords
    n_ring = len(R)
    E = {e["i"]: e for e in b.get("edges") or []}

    if lod == 2:
        m.prism("flat", R, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    # ---- entrances straight from the data (edge index + distance along the edge)
    doors = {}                          # wall index -> [u, ...]
    main_i, main_at = None, 0.0
    for rec in b.get("entrances") or []:
        i = rec.get("edge")
        if i is None or not (0 <= i < n_ring):
            continue
        e = E.get(i) or {}
        if e.get("party", 0) > .5:
            continue
        L = math.dist(R[i], R[(i + 1) % n_ring])
        at = rec.get("at")
        at = min(max(at, 2.2), L - 2.2) if at and L > 6 else (L / 2 if L > 6 else None)
        if at is None:
            continue
        doors.setdefault(i, []).append(at)
        if rec.get("kind") == "main" and main_i is None:
            main_i, main_at = i, at

    # ---- the name plate on the main wall: zone its windows must stay out of
    sign_zone = None
    if main_i is not None:
        L = math.dist(R[main_i], R[(main_i + 1) % n_ring])
        tw = max(_text_width(t, SIGN_H) for t in TEXT_LINES)
        pw = tw + .56
        uc = min(max(main_at, pw / 2 + .5), L - pw / 2 - .5)
        sign_zone = (uc - pw / 2 - .15, uc + pw / 2 + .15, v0 + SIGN_V - .12,
                     v0 + SIGN_V + 1.5 * SIGN_H + .93 * SIGN_H + .36 + .12, uc)

    for i in range(n_ring):
        w = Wall(R[i], R[(i + 1) % n_ring], z0, z1)
        e = E.get(i) or {}
        if w.L < 1.2:
            m.wall("plaster", w, color=_tint(wc, .96))
            continue
        party = e.get("party", 0) > .5
        ds = doors.get(i, [])
        if party:
            m.wall("plaster", w, color=_tint(wc, .9))
            continue
        n = max(1, round(w.L / 3.2))
        s = w.L / n

        def skip(f, k, i=i, s=s, ds=ds):
            c = (k + .5) * s
            if f == 0 and any(abs(c - du) < 2.1 for du in ds):
                return True                                    # doorway + canopy
            if sign_zone is not None and i == main_i and f == 2:
                u0, u1, sv0, sv1, _ = sign_zone
                if c - .2 < u1 and c + .2 > u0 and sv0 < v0 + 2 * STOREY + SILL + WH and v0 + 2 * STOREY + SILL < sv1:
                    return True                                # the name plate
            return False

        facade(m, w, lod, r, "plaster", wc, 3, n, STOREY, v0, ww=WW, wh=WH, sillh=SILL,
               style="white", skip=skip)

        if lod:
            # stone plinth and cornice: cheap, and they carry the colour across lods
            segs = []
            prev = 0.0
            for du in sorted(ds):
                if du - 1.9 > prev:
                    segs.append((prev, du - 1.9))
                prev = du + 1.9
            if prev < w.L - .1:
                segs.append((prev, w.L))
            for (a, bb) in segs:
                if bb - a > .3:
                    m.block("stone", w, a, 0, bb - a, v0 + .45, 0, .045, PLINTH)
            for f in (1, 2):                               # string course under each floor line
                vb = v0 + f * STOREY - .16
                if i == main_i and f == 2 and sign_zone is not None:
                    su0, su1 = sign_zone[0] - .1, sign_zone[1] + .1   # the plate lives there
                    for (a, bb) in ((0.0, su0), (su1, w.L)):
                        if bb - a > .3:
                            m.block("concrete", w, a, vb, bb - a, .14, 0, .05, BAND)
                else:
                    m.block("concrete", w, 0, vb, w.L, .14, 0, .05, BAND)
            m.block("concrete", w, 0, w.H - .30, w.L, .18, 0, .07, CORNICE)   # clear of the top windows
            if lod == 0 and not party:
                for f in (1, 2):                               # roller hoods + AC under the sills
                    for k in range(n):
                        cu = (k + .5) * s
                        if f == 1 and r.random() < .25:
                            m.block("metal", w, cu - ww / 2 - .10, v0 + STOREY + SILL + WH + .05,
                                    ww + .20, .09, 0, .32, "#918c81")
                        if i not in (main_i,) and r.random() < .10:
                            ac_unit(m, w, cu - .32, v0 + f * STOREY + SILL - .78, r)
                if w.L > 12:                               # patchy repaints on the solid strips
                    for _ in range(2 + (2 if w.L > 40 else 0)):
                        f = r.choice((1, 2))
                        pu = r.uniform(1.0, w.L - 3.4)
                        if any(abs(pu + 1.2 - du) < 2.6 for du in ds):
                            continue
                        m.panel("plaster", w, pu, v0 + f * STOREY + .10, r.uniform(1.0, 2.4),
                                r.uniform(.40, .62), .02, _tint(wc, r.choice((.93, .97, 1.04))))
                if w.L > 10 and r.random() < .5:               # downpipe near one end
                    up = r.choice([.14, w.L - .23])
                    m.block("metal", w, up, 0, .09, w.H - .5, .03, .13, "#8e8b83")

    # ---- entrance kits
    for i, us in doors.items():
        w = Wall(R[i], R[(i + 1) % n_ring], z0, z1)
        for du in us:
            entrance(m, w, du, v0, lod, "panel", r)

    # ---- stone portal framing the main entrance (pilasters stop under the floor band)
    if main_i is not None and lod <= 1:
        mw = Wall(R[main_i], R[(main_i + 1) % n_ring], z0, z1)
        for pu in (main_at - 1.85, main_at + 1.45):
            m.block("stone", mw, pu, v0, .40, 2.80, .01, .10, PLINTH)

    # ---- the name plate itself
    if sign_zone is not None and lod <= 1:
        mw = Wall(R[main_i], R[(main_i + 1) % n_ring], z0, z1)
        name_sign_lines(m, mw, sign_zone[4], v0 + SIGN_V, TEXT_LINES, SIGN_BG, SIGN_TX, SIGN_H)

    # ---- concrete apron all round, then the flat roof
    if lod == 0:
        m.drape("concrete", Polygon(R, holes).buffer(.9), .13, 2.0, APRON)
    flat_roof(m, _Shim(R, holes, rc), z1, lod, r, parapet=.45, color=rc, details=True)