"""Elate Plaza, a small 2-storey boutique hotel (Mladost 1, region r4_-1,
cell c45_-8; OSM tourism=hotel, wikidata Q112000156).

The data gives a plain ~19 x 17 m rectangle (slightly rotated), 2 floors,
7.5 m to the eaves, 2.8 m from a service lane on the east side - no photo
exists, so the model is what a small modern hotel of this size looks like in
Sofia: warm sun-faded white plaster over a grey stone-effect base, tall wide
glazed bays on the ground floor (lobby / restaurant front - one continuous
glass band, not punched shop windows), regular punched windows with dark
frames, sills and roller blinds above, a few AC units, a glass entrance with
a canopied fascia on the lane facade (edge 2, the main one), the name
"ELATE PLAZA" in dark letters over it, and a dark flat roof with AC units,
a vent and a stair bulkhead behind a low parapet.

Params: wall_color, wall_color2, accent, roof_color, sign (text)."""
import math
import numpy as np
from ks import Opening, Wall, rng
from arch.utility import _ccw
from parts.windows import window
from parts.clutter import ac_unit

WALL = "#e5dfcf"        # warm sun-faded white plaster
WALL2 = "#d8d1bd"       # slightly darker plaster field (side walls)
BASE = "#9d978a"        # grey stone-effect base band
TRIM = "#efe9da"        # sills, cornice line
FRAME = "#3c4043"       # dark window / door frames
SHOPG = "#4e5d66"       # ground-floor glazing
CANOP = "#4a4e52"       # canopy steel
LETTER = "#4a4237"      # sign letters, dark bronze
DECK = "#4a4742"        # dark bitumen deck
DECK2 = "#82807a"       # lod-2 deck, brightened
PAR_H = 0.65            # parapet height

GH = 3.7                # ground floor height
TEXT = "ELATE PLAZA"

# ---------------------------------------------------- stroke lettering (Latin subset)
GLYPHS = {
    "E": [[(0, 0), (0, .93)], [(0, .93), (.48, .93)], [(0, .465), (.40, .465)], [(0, 0), (.48, 0)]],
    "L": [[(0, .93), (0, 0)], [(0, 0), (.46, 0)]],
    "A": [[(0, 0), (.30, .93), (.60, 0)], [(.135, .34), (.465, .34)]],
    "T": [[(0, .93), (.58, .93)], [(.29, .93), (.29, 0)]],
    "P": [[(0, 0), (0, .93)], [(0, .93), (.40, .93), (.52, .72), (.40, .50), (0, .50)]],
    "Z": [[(0, .93), (.52, .93)], [(.52, .93), (0, 0)], [(0, 0), (.52, 0)]],
}


def _adv(c):
    return .34 if c == " " else .78


def _text_width(s, h):
    return sum(_adv(c) * h for c in s)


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
            x += _adv(ch) * h
            continue
        for pl in GLYPHS.get(ch, []):
            for a, b in zip(pl, pl[1:]):
                _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += _adv(ch) * h


def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    z0, zg, z1 = b.z0, b.zg, b.z1
    vg = zg - z0                                  # ground-floor level in wall coordinates
    lv = int(P.get("levels") or b.levels or 2)
    H = float(P.get("height") or b.height)
    gh = min(GH, (z1 - z0 - .8) / max(2, lv))
    uf = (H - gh) / max(1, lv - 1)
    col = P.get("wall_color") or WALL
    deck = P.get("roof_color") or DECK
    text = P.get("sign") or TEXT
    E = {e["i"]: e for e in (b.edges or [])}
    main = b.main_edge()
    i_main = main["i"] if main else 2

    for i in range(len(R)):
        e = E.get(i)
        w = Wall(R[i], R[(i + 1) % len(R)], z0, z1)
        L = w.L
        if L < .05:
            continue
        colw = col if (i == i_main or i == (i_main + 1) % len(R) or i == (i_main - 1) % len(R)) else WALL2
        if lod == 2:
            m.wall("flat", w, color=colw)
            continue
        if e and e["party"] > .5 or L < 1.2:
            m.wall("plaster", w, color=colw)
            continue
        is_front = i == i_main
        openings = []
        # ---- ground floor: tall wide lobby glazing (this is a hotel front, not a
        # row of punched shop windows), dark base below; the bay nearest the middle
        # of the lane facade becomes the entrance
        n1 = max(1, round((L - 1.6) / 4.6))
        s1 = (L - 1.6) / n1
        gw = s1 - 1.0                                   # wide glass bays, slim piers
        ew, euc, ent_open = 0.0, None, None
        if is_front and L > 8:
            cs = [.8 + k * s1 + s1 / 2 for k in range(n1)]
            k_ent = min(range(n1), key=lambda k: abs(cs[k] - L / 2))
            ew = gw
            euc = cs[k_ent]
        else:
            k_ent = -1
        for k in range(n1):
            u0 = .8 + k * s1 + (s1 - gw) / 2
            if k == k_ent:
                ent_open = Opening(u0, vg + .05, gw, gh - .75, depth=.2)   # entrance, floor to head
                openings.append(ent_open)
                continue
            openings.append(Opening(u0, vg + .45, gw, gh - 1.15, depth=.2))
        # ---- upper floor: punched windows
        n2 = max(1, round(L / 4.0))
        s2 = L / n2
        for k in range(n2):
            u0 = k * s2 + (s2 - 1.5) / 2
            if u0 < .5 or u0 + 1.5 > L - .5:
                continue
            openings.append(Opening(u0, vg + gh + 1.0, 1.5, 1.6, depth=.18))
        cut = m.wall("plaster", w, openings, color=colw)
        # ---- fills (only the openings the wall actually took)
        for o in cut:
            if o is ent_open:
                continue
            if o.v < vg + gh - .5:                          # ground floor
                m.panel("metal_dark" if lod else "glass_shop", w, o.u, o.v, o.w, o.h, -.14, "#414f58")
                if not lod:
                    nsub = max(2, round(o.w / 1.3))         # mullions follow the bay width
                    for j in range(nsub + 1):
                        uu = o.u + o.w * j / nsub
                        m.block("metal_dark", w, uu - .035, o.v, .07, o.h, -.16, -.01, FRAME)
                    m.block("metal_dark", w, o.u, o.v + o.h - .07, o.w, .07, -.16, -.01, FRAME)
                    m.block("metal_dark", w, o.u, o.v, o.w, .07, -.16, -.01, FRAME)
            else:
                window(m, w, o.u, o.v, o.w, o.h, lod, "dark", r)
        if not lod:
            # stone base band, thin cornice under the upper floor
            m.block("stone", w, 0, vg, L, .45, 0., .06, BASE)
            m.block("plaster", w, 0, vg + gh - .12, L, .24, 0., .09, TRIM)
            # AC units under some upper windows
            for k in range(n2):
                u0 = k * s2 + (s2 - 1.5) / 2
                if u0 > .5 and u0 + 1.5 < L - .5 and rng(b.id, i, k).random() < .3:
                    ac_unit(m, w, u0 + .35, vg + gh + .35, r)
        if is_front and L > 8:
            _entrance(m, w, vg, gh, euc, ew, lod, r)
            # name on a dark band between the cornice and the first-floor sills,
            # centred over the entrance, high enough that the canopy does not hide it
            m.block("metal", w, euc - 1.9, vg + 3.9, 3.8, .55, 0., .06, FRAME)
            sign_text(m, w, euc - _text_width(text, .38) / 2, vg + 3.99, .38, text, TRIM, .08)

    # ---- roof
    if lod == 2:
        m.polygon("flat", R, z1, color=DECK2)
        return
    m.polygon("roof_bitumen", R, z1, color=deck)
    t = .12
    m.sweep("plaster", [(-t, 0.), (-t, PAR_H), (t, PAR_H), (t, 0.)], np.asarray(R), z1, closed=True, color=col)
    m.sweep("metal_dark", [(-.16, PAR_H - .02), (-.16, PAR_H + .045), (.16, PAR_H + .045), (.16, PAR_H - .02)],
            np.asarray(R), z1, closed=True, color="#5c5f63")
    if lod == 0:
        cx, cy = sum(p[0] for p in R) / 4, sum(p[1] for p in R) / 4
        m.box("metal", (cx - 2.8, cy + 1.8, z1 + .5), (1.6, 1.1, 1.0), 12, "#9a9c99", bottom=False)
        m.box("metal", (cx + 2.6, cy - 2.2, z1 + .5), (1.6, 1.1, 1.0), -25, "#8f918d", bottom=False)
        m.box("concrete", (cx + 4.6, cy + 2.8, z1 + .85), (.7, .7, 1.7), 0, "#a9a59c", bottom=False)
        m.box("concrete_panel", (cx - 4.8, cy - 2.6, z1 + .95), (2.8, 2.2, 1.9), 18, "#bcb9ae", bottom=False)


def _entrance(m, w, vg, gh, uc, ew, lod, r):
    """Glass portal with dark frames and a canopy, on the lane facade."""
    u0, u1 = uc - ew / 2, uc + ew / 2
    if lod:
        p = w.at(uc, vg + 3.0, 1.0)
        m.box("metal", (p[0], p[1], p[2]), (ew + 1.0, 2.0, .16), w.angle, CANOP, bottom=False)
        return
    m.panel("glass_shop", w, u0 + .06, vg + .06, ew - .12, 2.8, -.12, SHOPG)
    for uu in (u0, uc - ew / 4, uc, uc + ew / 4, u1):       # door leaves + sidelites
        m.block("metal_dark", w, uu - .04, vg, .08, 2.92, -.14, .02, FRAME)
    m.block("metal_dark", w, u0, vg + 2.84, ew, .10, -.14, .02, FRAME)
    vcan = vg + 3.02
    p = w.at(uc, vcan, .95)
    m.box("metal", (p[0], p[1], p[2]), (ew + 1.4, 1.9, .16), w.angle, CANOP, bottom=False)
    p = w.at(uc, vcan - .06, 1.87)                          # fascia board under the canopy edge,
    m.box("metal", (p[0], p[1], p[2]), (ew + 1.4, .06, .30), w.angle, CANOP, bottom=False)   # so it does not read as a floating sheet
    for sgn in (-1, 1):                                     # two posts, sized to be seen
        a = w.at(uc + sgn * (ew / 2 + .45), vcan - .06, 1.7)
        c = w.at(uc + sgn * (ew / 2 + .45), vg, 1.7)
        m.tube("metal_dark", [tuple(c), tuple(a)], .075, 6, FRAME)