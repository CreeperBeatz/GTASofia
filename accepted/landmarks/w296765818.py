"""Театър „Възраждане“ (Vazrazhdane Theatre, пл. Петко Р. Славейков 4, cell c23_15).

No survey photo of this building exists in the task set, so it follows the known type: a
mid-century (1950s) civic theatre block in the centre of Sofia - six storeys / 21.9 m on an
irregular plan, warm sun-faded plaster (#c7bda4) on a stone plinth, a regular grid of
white-framed windows over a tall glazed ground floor, thin string courses between the
storeys and a cornice under the parapet. The 63 m facade to the square (edge 1, north-east)
carries the theatre: a recessed glass portal with double doors at u=56, a marquee over it,
the gold name plate "ТЕАТЪР ВЪЗРАЖДАНЕ" above, and the two bronze-relief panels the data
marks at u=54.4 / 57.7 ("Жена - архитектура", "Мъж - строител"). Ground floor: Столична
библиотека, ДКЦ 2, Клуб Алкохол (pois) with shop fronts. Flat roof with parapet.

Params: wall_color, roof_color, height, levels."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening
from arch.utility import _ccw
from parts.windows import window
from parts.entrances import entrance
from parts.roofs import flat_roof

# colours
PLASTER = "#c7bda4"        # warm sun-faded plaster
TRIM = "#d9d1bd"           # string courses, cornice, portal piers
PLINTH = "#948d7f"         # stone plinth
RELIEF = "#b3a98f"         # stone relief panels
RELIEF2 = "#c2b89e"
SIGN_BG = "#33302b"        # dark name plate
GOLD = "#cfa63d"           # gold lettering
ROOF = "#74777b"
SHOPGL = "#2e3a42"         # ground-floor display glazing
DOORGL = "#2f3a42"         # lobby glass behind the doors
BRONZE = "#6e5c38"         # the relief figures


def _shade(c, k):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(x * k))) for x in v)


# ------------------------------------------------------------------ stroke lettering
# Segments ((x0, y0), (x1, y1)) in units of the cap height; Cyrillic caps.
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((0, .46), (.46, .46)), ((0, 0), (.52, 0))],
    "Н": [((0, 0), (0, .93)), ((.55, 0), (.55, .93)), ((0, .46), (.55, .46))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((.5, .5), (0, .5)), ((.22, .5), (.55, 0))],
    "Т": [((0, .93), (.6, .93)), ((.3, .93), (.3, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.48, .93)), ((.48, .93), (.48, .5)), ((.48, .5), (0, .5)), ((.48, .5), (.48, .5)), ((.48, .5), (.48, 0)), ((.48, 0), (0, 0))],
    "Ъ": [((0, 0), (0, .93)), ((0, .93), (.34, .93)), ((0, .5), (.34, .5)), ((.34, .93), (.34, 0))],
    "Ж": [((.02, 0), (.02, .93)), ((.3, 0), (.3, .93)), ((.58, 0), (.58, .93)),
          ((.3, .47), (.02, .93)), ((.3, .47), (.02, 0)), ((.3, .47), (.58, .93)), ((.3, .47), (.58, 0))],
    "Д": [((0, 0), (.62, 0)), ((.09, .93), (.53, .93)), ((.09, .93), (0, 0)), ((.53, .93), (.62, 0))],
    "З": [((.52, .93), (0, .93)), ((.52, .93), (.52, .5)), ((.52, .5), (0, .5)), ((.52, .5), (.52, 0)), ((.52, 0), (0, 0))],
}


def _text_width(s, h):
    adv = sum((.42 if c == " " else .80) * h for c in s[:-1])
    return adv + .62 * h


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .42 * h; continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .17 * h, n, color)
        x += .80 * h


TEXT = "ТЕАТЪР ВЪЗРАЖДАНЕ"
PLATE_W, PLATE_H = 9.8, 1.25    # the name plate above the portal


def name_plate(m, w, uc, v):
    u0 = uc - PLATE_W / 2
    m.block("flat", w, u0, v, PLATE_W, PLATE_H, .04, .14, SIGN_BG)
    h = .75
    tw = _text_width(TEXT, h)
    sign_text(m, w, uc - tw / 2, v + (PLATE_H - h) / 2 - .08, h, TEXT, GOLD, .16)


def relief(m, w, u, v):
    """One of the two facade reliefs: stone panel set into a portal pier, bronze figure."""
    m.block("stone", w, u - .475, v, .95, 3.2, 0, .10, RELIEF)
    m.block("stone", w, u - .34, v + .25, .68, 2.6, .10, .16, RELIEF2)
    m.block("stone", w, u - .15, v + .5, .30, 1.5, .16, .24, BRONZE)    # body
    m.block("stone", w, u - .30, v + 1.55, .12, .8, .16, .22, BRONZE)   # arms
    m.block("stone", w, u + .18, v + 1.55, .12, .8, .16, .22, BRONZE)
    m.block("stone", w, u - .11, v + 2.15, .22, .3, .16, .24, BRONZE)   # head


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    z0, zg = b.z0, b.zg
    z1 = zg + float(P.get("height") or b.height or 21.9)
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOF
    lv = max(2, int(P.get("levels") or b.levels or 6))
    st = (z1 - zg) / lv
    v0 = zg - z0
    E = {e["i"]: e for e in b.get("edges") or []}
    pois = b.get("pois") or []
    ents = [en for en in (b.get("entrances") or []) if en.get("kind") == "yes"]
    main = b.main_edge()
    mi = main["i"] if main else 1
    # the theatre portal: the entrance furthest along the main facade
    portal = max((en for en in ents if en["edge"] == mi), key=lambda en: en["at"], default=None)
    pu = portal["at"] if portal else None
    ws = [Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1) for i in range(len(ring))]

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    if lod == 1:
        for i, w in enumerate(ws):
            if w.L < .3: continue
            party = E.get(i, {}).get("party", 0) > .5
            if party or w.L < 1.2:
                m.wall("flat", w, color=wc); continue
            m.wall("flat", w, color=wc)
            m.panel("flat", w, 0, 0, w.L, v0 + .18, .02, PLINTH)
            for f in range(1, lv):
                m.panel("flat", w, .3, v0 + f * st + 1.0, w.L - .6, 1.6, .02, "#4c5a66")
            m.block("concrete", w, 0, w.H - .40, w.L, .18, 0, .06, TRIM)
        m.polygon("flat", ring, z1, holes, rc)
        if pu is not None:
            wm = ws[mi]
            name_plate(m, wm, pu, v0 + 4.35)
            entrance(m, wm, pu, v0, 1, "brick", r)
        return

    # ---- lod 0
    for i, w in enumerate(ws):
        if w.L < .3: continue
        e = E.get(i, {})
        party = e.get("party", 0) > .5
        if party or w.L < 1.2:
            m.wall("plaster", w, color=wc)
            m.panel("stone", w, 0, 0, w.L, v0 + .18, .03, PLINTH)
            continue
        is_main = (i == mi)
        # ---- bays and openings
        n = max(1, round(w.L / 3.2)); s = w.L / n
        ops = []
        for f in range(1, lv):
            vf = v0 + f * st + .95
            for k in range(n):
                u = k * s + (s - 1.6) / 2
                if is_main and pu is not None and f <= 2 and abs(u + .8 - pu) < 5.4: continue  # portal zone
                ops.append(Opening(u, vf, 1.6, 1.7, .16))
        m.wall("plaster", w, ops, wc)
        for o in ops:
            window(m, w, o.u, o.v, o.w, o.h, 0, "white", r)
        # ---- plinth, string courses, cornice (cut around the portal)
        m.panel("stone", w, 0, 0, w.L, v0 + .18, .03, PLINTH)
        for f in range(1, lv):
            vv = v0 + f * st - .07
            if is_main and pu is not None and f <= 1:
                if pu - 4.0 > .1: m.block("concrete", w, 0, vv, pu - 4.0, .14, 0, .05, TRIM)
                if w.L - (pu + 4.0) > .1: m.block("concrete", w, pu + 4.0, vv, w.L - pu - 4.0, .14, 0, .05, TRIM)
            else:
                m.block("concrete", w, 0, vv, w.L, .14, 0, .05, TRIM)
        m.block("concrete", w, 0, w.H - .48, w.L, .30, 0, .16, TRIM)
        # ---- ground floor: glazing band, minus entrances, shops and the portal
        def is_shop(p):
            k = p.get("kind", "")
            if k == "amenity=theatre": return False        # the house itself, not a shop
            if is_main and pu is not None and abs(p["at"] - pu) < 5.0: return False
            return k.startswith(("amenity", "shop"))
        cut = []
        for p in pois:
            if p["edge"] == i and p.get("name") and is_shop(p):
                cut.append((p["at"] - 2.4, p["at"] + 2.4))
        for en in ents:
            if en["edge"] == i:
                cut.append((en["at"] - (3.6 if is_main and en is portal else 1.5),
                            en["at"] + (3.6 if is_main and en is portal else 1.5)))
        cut.sort()
        segs = []; a = .3
        for c0, c1 in cut:
            if c0 > a: segs.append((a, min(c0, w.L - .3)))
            a = max(a, c1)
        if a < w.L - .3: segs.append((a, w.L - .3))
        for s0, s1 in segs:
            if s1 - s0 < .6: continue
            m.panel("flat", w, s0, v0 + .35, s1 - s0, 2.8, .04, SHOPGL)
            nm = max(1, round((s1 - s0) / 1.5)); sm = (s1 - s0) / nm
            for k in range(1, nm):
                m.panel("metal", w, s0 + k * sm - .025, v0 + .3, .05, 2.9, .05, "#5a6065")
        # tenant bays: a slim dark fascia board over the glazing (civic, no awnings)
        for p in pois:
            if p["edge"] == i and p.get("name") and is_shop(p):
                m.block("plastic", w, p["at"] - 2.3, v0 + 3.2, 4.6, .55, .02, .14, "#2b2e31")
                m.block("metal", w, p["at"] - .04, v0 + .3, .08, 2.9, .05, .10, "#666c70")   # door split
        # faint sun-faded plaster patches, a few bays per wall
        for k in range(n):
            if r.random() < .14:
                m.panel("plaster", w, k * s + .1, v0 + 1 + (r.randrange(lv - 1)) * st, s - .2, st - .3,
                        .02, _shade(wc, r.choice((.96, 1.04))))
        # plain side entrances
        for en in ents:
            if en["edge"] == i and not (is_main and en is portal):
                entrance(m, w, en["at"], v0, 0, "brick", r)
        # ---- the theatre portal on the main facade
        if is_main and pu is not None:
            # recessed lobby glass behind the door bay (flat: metallic glass sheens grey here)
            m.panel("flat", w, pu - 2.7, v0 + .15, 5.4, 3.9, .03, "#38444d")
            # stone surround: wide piers (carrying the reliefs) and lintel, smooth plaster trim
            m.block("plaster", w, pu - 3.3, v0, .95, 4.1, 0, .16, TRIM)
            m.block("plaster", w, pu + 2.35, v0, .95, 4.1, 0, .16, TRIM)
            m.block("plaster", w, pu - 3.3, v0 + 3.8, 6.6, .5, 0, .16, TRIM)
            # double doors with a steel frame
            for du in (-1.15, .05):
                m.panel("flat", w, pu + du, v0 + .05, 1.1, 2.6, .07, DOORGL)
            m.block("metal", w, pu - 1.3, v0, .12, 2.75, .04, .11, "#8d9296")
            m.block("metal", w, pu + 1.18, v0, .12, 2.75, .04, .11, "#8d9296")
            m.block("metal", w, pu - 1.3, v0 + 2.63, 2.6, .12, .04, .11, "#8d9296")
            m.panel("flat", w, pu - 1.18, v0 + 2.75, 2.36, 1.15, .07, "#38444d")   # transom
            # steps down to the pavement
            for k in range(3):
                m.block("concrete", w, pu - 3.4, v0 - .15 * (k + 1), 6.8, .15, 0, 1.15 - .35 * k, "#ada89d")
            # marquee over the doors: dark box with a cream fascia edge and lamp dots under it
            c = w.at(pu, v0 + 3.62, 1.0)
            m.box("flat", (c[0], c[1], c[2]), (7.4, 2.2, .32), w.angle, "#4b4038")
            ce = w.at(pu, v0 + 3.46, 2.10)
            m.box("flat", (ce[0], ce[1], ce[2]), (7.4, .12, .22), w.angle, "#c9b98d")
            for k in range(7):
                lu = pu - 3.2 + k * 6.4 / 6
                m.quad("flat", w.at(lu - .09, v0 + 3.40, 2.19), w.at(lu + .09, v0 + 3.40, 2.19),
                       w.at(lu + .09, v0 + 3.52, 2.19), w.at(lu - .09, v0 + 3.52, 2.19), "#e6d7a8")
            # the name plate above
            name_plate(m, w, pu, v0 + 4.5)
            # the two reliefs the data marks beside the portal, set into the piers
            for s in (-1, 1):
                relief(m, w, pu + s * 2.825, v0 + .45)

    # flat roof with parapet and rooftop kit
    flat_roof(m, b, z1, lod, r, parapet=.5, color=rc, details=(lod == 0))

    # paved apron in front of the theatre
    m.drape("concrete", Polygon(ring).buffer(2.2), .35, 2.0, "#9b968b")