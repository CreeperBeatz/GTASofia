"""Гранд Хотел София (Grand Hotel Sofia, hotel, ген. Гурко 1) - the blue-green glass tower
with the gold rooftop sign. From cityphotos/w297761442_1..5.jpg.

Look: 9 storeys / 32.4 m on an irregular six-sided plan. The bottom two storeys are a grey
granite base with punched dark-framed windows and a full-width shop glazing; above it a
curtain wall of blue-green glass in ~1.55 m bays: light metal mullions, a dark spandrel at
every floor line, wrapped around all six faces; a dark parapet band at the roof with a metal
cap. The icon: a near-black band with gold lettering "GRAND HOTEL SOFIA" standing above the
parapet on the long ген. Гурко facade (edge 0), on short posts, with roof aerials behind it.
Ground floor: Grand Café, Sofia Club, Brutal (pois). Main entrance with canopy at the middle
of the same facade.

Params: wall_color, roof_color, height, levels."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground
from arch.utility import _ccw
from parts.entrances import entrance
from parts.windows import window

# colours (muted, sky-reflecting glass; the photos read as one blue-green tone)
GLASS_B = "#66808d"          # lod 1/2 single tone
GLASS_COLS = ["#5b7482", "#57707e", "#5f7886"]   # deep teal, like the photo glass
GLASS_HI = "#627c8a"         # an occasional floor catches a little more sky
GLASS_LO = "#4c6472"         # low floors mirror the street, a shade darker
SPANDREL = "#43545e"         # dark band at every floor line (the wall behind the glass)
MULL = "#46545c"             # thin dark mullions, like the photo grid
STONE = "#a3a7a7"            # grey granite base (cool, like the photo)
STONE_D = "#94989a"          # joints in the granite (subtle)
PARAPET = "#31363a"          # dark band under the roof line
SIGN_BG = "#221e19"          # near-black sign band
GOLD = "#d0a53a"             # gold lettering
ROOF = "#70747a"
SHOPGL = "#333f49"           # ground-floor glazing


# ------------------------------------------------------------------ stroke lettering
# Segments ((x0, y0), (x1, y1)) in units of the cap height; bold sans, like the real sign.
GLYPHS = {
    "G": [((.55, .93), (0, .93)), ((0, .93), (0, 0)), ((0, 0), (.55, 0)), ((.55, 0), (.55, .42)), ((.26, .42), (.55, .42))],
    "R": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((.5, .5), (0, .5)), ((.22, .5), (.55, 0))],
    "A": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "N": [((0, 0), (0, .93)), ((0, .93), (.55, 0)), ((.55, 0), (.55, .93))],
    "D": [((0, 0), (0, .93)), ((0, .93), (.38, .93)), ((.38, .93), (.55, .72)), ((.55, .72), (.55, .21)), ((.55, .21), (.38, 0)), ((.38, 0), (0, 0))],
    "H": [((0, 0), (0, .93)), ((.55, 0), (.55, .93)), ((0, .46), (.55, .46))],
    "O": [((0, 0), (.55, 0)), ((0, .93), (.55, .93)), ((0, 0), (0, .93)), ((.55, 0), (.55, .93))],
    "T": [((0, .93), (.6, .93)), ((.3, .93), (.3, 0))],
    "E": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((0, .46), (.46, .46)), ((0, 0), (.52, 0))],
    "L": [((0, 0), (0, .93)), ((0, 0), (.5, 0))],
    "S": [((.52, .93), (0, .93)), ((0, .93), (0, .5)), ((0, .5), (.52, .5)), ((.52, .5), (.52, 0)), ((.52, 0), (0, 0))],
    "F": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .47), (.42, .47))],
    "I": [((.06, 0), (.06, .93))],
}


ADV, SPADV = .95, .8         # wide letter tracking, like the real sign


def _text_width(s, h):
    adv = sum((SPADV if c == " " else ADV) * h for c in s[:-1])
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
            x += SPADV * h; continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .12 * h, n, color)
        x += ADV * h


TEXT = "GRAND HOTEL SOFIA"
LETTER_H = 2.5               # cap height of the gold letters
BAND_H = 3.3                 # height of the near-black band


def rooftop_sign(m, w, lod):
    """Near-black band with gold lettering on a steel frame above the parapet, centred on w."""
    uc = w.L / 2
    SW = w.L - 5.5
    u0 = uc - SW / 2
    vb = w.H + 1.0                       # band bottom, above the parapet cap
    for k in range(6):                   # steel support frame under the band
        u = u0 + .6 + k * (SW - 1.2) / 5
        m.block("metal_dark", w, u - .05, w.H - .1, .10, 1.15, .14, .30, "#44503e")
    m.block("metal_dark", w, u0 + .2, vb - .18, SW - .4, .10, .14, .30, "#44503e")
    if lod == 0:                         # roof-edge railing in front of the parapet
        nr = max(2, round(w.L / 1.6))
        for k in range(nr + 1):
            m.block("metal_dark", w, k * w.L / nr - .025, w.H - .05, .05, 1.0, .04, .09, "#4a4e52")
        for vv in (w.H + .52, w.H + .92):
            m.tube("metal", [w.at(0, vv, .065), w.at(w.L, vv, .065)], .022, 4, "#4a4e52")
    m.block("flat", w, u0, vb, SW, BAND_H, .12, .50, SIGN_BG)
    tw = _text_width(TEXT, LETTER_H)
    sign_text(m, w, uc - tw / 2, vb + (BAND_H - LETTER_H) / 2 - .12, LETTER_H, TEXT, GOLD, .52)
    if lod == 0:
        m.block("metal_dark", w, u0, vb - .07, SW, .08, .10, .52, "#3a3733")   # bottom trim
        for fr in (.16, .5, .86):           # roof-top units set back behind the band
            u = fr * w.L
            m.block("metal", w, u - 1.1, w.H + .02, 2.2, 1.0, -2.3, -.10, "#8e9296")
            m.block("metal_dark", w, u - 1.1, w.H + 1.02, 2.2, .06, -2.3, -.10, "#6f7478")


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    z0, zg = b.z0, b.zg
    z1 = zg + float(P.get("height") or b.height or 32.4)
    wc = P.get("wall_color") or GLASS_B
    rc = P.get("roof_color") or ROOF
    lv = max(3, int(P.get("levels") or b.levels or 9))
    st = (z1 - zg) / lv
    zb = zg + 2 * st                     # top of the two-storey granite base
    v0 = zg - z0                         # ground-floor line in wall coordinates
    E = {e["i"]: e for e in b.get("edges") or []}
    main = b.main_edge()
    mi = main["i"] if main else 0
    ws = [Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1) for i in range(len(ring))]
    wm = ws[mi]
    pois = [p for p in (b.get("pois") or []) if p.get("name")]

    if lod == 2:
        m.prism("flat", ring, z0, zb, [], color=STONE, top=False)
        m.prism("flat", ring, zb, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    if lod == 1:
        for i, w in enumerate(ws):
            if w.L < .3: continue
            party = E.get(i, {}).get("party", 0) > .5
            m.wall("flat", w, color=STONE if party else wc)
            m.panel("flat", w, 0, 0, w.L, zb - z0, .02, STONE)          # granite base zone
            m.panel("flat", w, 0, w.H - 1.05, w.L, 1.05, .02, PARAPET)  # roof band
        m.polygon("flat", ring, z1, holes, rc)
        rooftop_sign(m, wm, 1)
        entrance(m, wm, wm.L * .5, v0, 1, "modern", r)
        return

    # ---- lod 0
    for i, w in enumerate(ws):
        if w.L < .3: continue
        e = E.get(i, {})
        party = e.get("party", 0) > .5
        wg = Wall(w.p, w.q, zb, z1)          # curtain-wall zone
        wb = Wall(w.p, w.q, z0, zb)          # granite base zone
        if party:
            m.wall("stone", wb, color=STONE); m.wall("flat", wg, color=STONE)
            continue
        # ---- curtain wall: dark spandrel wall, one glass sheet per floor, mullion grid on top.
        # The photos read as a single reflecting surface per floor; per-panel tint patchwork
        # looks wrong, so only every third floor is a shade brighter (cloud reflection).
        m.wall("flat", wg, color=SPANDREL)
        nf = max(1, round(wg.L / 1.55)); sg = wg.L / nf
        nfl = max(1, round(wg.H / st))
        for f in range(nfl):
            vf = f * st
            rel = f / max(1, nfl - 1)                 # coherent reflection zones, like mirror glass
            if rel >= .78: tint = GLASS_HI
            elif rel <= .22: tint = GLASS_LO
            else: tint = GLASS_COLS[f % 3]
            for k in range(nf):
                m.panel("flat", wg, k * sg + .02, vf + .20, sg - .04, st - .34, .03, tint)
        for k in range(nf + 1):
            m.block("metal", wg, k * sg - .025, 0, .05, wg.H, .02, .08, MULL)
        m.panel("flat", wg, 0, wg.H - 1.0, wg.L, 1.0, .05, PARAPET)          # roof band
        m.block("metal_dark", wg, 0, wg.H - .07, wg.L, .11, 0, .15, "#565a5e")
        # ---- granite base
        ent_u = w.L * .5 if i == mi else None           # main entrance centre
        shops = [(p["at"], p["name"]) for p in pois if p["edge"] == i]
        # bays left out of the continuous ground glazing
        cut = [(a - 2.4, a + 2.4) for a, _ in shops]
        if ent_u is not None: cut.append((ent_u - 3.4, ent_u + 3.4))
        for a in [en["at"] for en in (b.get("entrances") or []) if en["edge"] == i]:
            cut.append((a - 1.5, a + 1.5))
        cut.sort()
        # storey-2 punched windows (narrow, dark-framed, like the base in the photos)
        ops = []
        n2 = max(1, round(wb.L / 3.3)); s2 = wb.L / n2
        for k in range(n2):
            u = k * s2 + (s2 - 1.25) / 2
            if ent_u is not None and u - .3 < ent_u + 2.6 and u + 1.55 > ent_u - 2.6: continue
            if any(u - .3 < c[1] and u + 1.55 > c[0] for c in cut): continue
            ops.append(Opening(u, v0 + st + .75, 1.25, 2.1, .16))
        m.wall("concrete", wb, ops, STONE)
        for o in ops:
            window(m, wb, o.u, o.v, o.w, o.h, 0, "dark", r)
        # panel joints in the granite: big ashlar blocks, subtle lines
        nj = max(1, round(wb.L / 1.9))
        for k in range(1, nj):
            m.panel("concrete", wb, k * wb.L / nj - .012, 0, .025, wb.H, .02, STONE_D)
        for vv in np.arange(1.05, wb.H - .2, 1.05):
            m.panel("concrete", wb, 0, vv - .012, wb.L, .025, .02, STONE_D)
        # ground-floor glazing, split around the cut bays
        segs = []
        a = .25
        for c0, c1 in cut:
            if c0 > a: segs.append((a, min(c0, wb.L - .25)))
            a = max(a, c1)
        if a < wb.L - .25: segs.append((a, wb.L - .25))
        for s0, s1 in segs:
            if s1 - s0 < .6: continue
            m.panel("flat", wb, s0, v0 + .3, s1 - s0, 3.6, .045, SHOPGL)
            nm = max(1, round((s1 - s0) / 1.55)); sm = (s1 - s0) / nm
            for k in range(1, nm):
                m.panel("metal", wb, s0 + k * sm - .025, v0 + .25, .05, 3.7, .055, MULL)
        # the lobby: wide dark glazing in the cut bay of the main facade
        if ent_u is not None:
            m.panel("flat", wb, ent_u - 3.2, v0 + .2, 6.4, 3.9, .02, SHOPGL)
            for s in (-1, 1):
                m.block("metal_dark", wb, ent_u + s * 3.3 - .06, v0 + .1, .12, 4.0, .02, .10, "#3c4043")
            m.block("metal_dark", wb, ent_u - 3.36, v0 + 3.98, 6.72, .12, .02, .10, "#3c4043")
        # shops at the poi bays: slim dark fascia over the glazing (the photo base is clean)
        for a_, name in shops:
            m.block("plastic", wb, a_ - 2.3, v0 + 3.98, 4.6, .5, .02, .16, "#26292c")
            m.block("metal", wb, a_ - .04, v0 + .25, .08, 3.7, .055, .10, "#565a5e")   # door split
        # the side / service entrances
        for en in (b.get("entrances") or []):
            if en["edge"] == i:
                entrance(m, wb, en["at"], v0, 0, "modern", r)

    # roof deck, kit, aerials
    m.polygon("roof_bitumen", ring, z1, holes, rc)
    p = Polygon(ring).representative_point()
    ang = wm.angle
    m.box("flat", (p.x, p.y, z1 + 1.15), (4.2, 3.0, 2.3), ang, "#4a4f53")     # stair bulkhead
    m.box("metal", (p.x + 8 * math.cos(math.radians(ang)), p.y + 8 * math.sin(math.radians(ang)), z1 + .55),
          (2.2, 1.4, 1.1), ang, "#8e9296")
    for dx, dy in ((-12.0, 4.0), (10.0, -6.0), (-4.0, -9.0)):                  # low vent / AC boxes
        vx, vy = p.x + dx * math.cos(math.radians(ang)) - dy * math.sin(math.radians(ang)), \
                  p.y + dx * math.sin(math.radians(ang)) + dy * math.cos(math.radians(ang))
        m.box("concrete", (vx, vy, z1 + .06), (1.1, .8, .12), ang, "#a5a19a")
        m.box("plastic", (vx, vy, z1 + .42), (1.0, .7, .6), ang, "#c6c4bd")
    for dx, dy, hh in ((-2.0, -2.0, 6.8), (2.0, 2.0, 5.6), (-6.5, 3.5, 6.2), (5.5, -4.0, 5.0)):
        vx, vy = p.x + dx, p.y + dy
        m.tube("metal_dark", [(vx, vy, z1), (vx, vy, z1 + hh)], .035, 5, "#54585c")
        m.tube("metal_dark", [(vx - .5, vy, z1 + hh - .8), (vx + .5, vy, z1 + hh - .8)], .02, 4, "#54585c")
        if hh > 4.5:
            m.tube("metal_dark", [(vx, vy - .45, z1 + hh - 1.4), (vx, vy + .45, z1 + hh - 1.4)], .02, 4, "#54585c")

    rooftop_sign(m, wm, 0)
    # ---- main entrance: slim dark canopy + dark door splits over the lobby glazing.
    # The generic entrance() part paints a light-grey glass slab that clashes with the
    # dark granite base in the photos.
    eu = wm.L * .5
    for s in (-1, 1):                                    # door-leaf mullions
        m.block("metal_dark", wm, eu + s * 1.15 - .04, v0 + .12, .08, 2.72, .045, .10, "#3c4043")
    m.block("metal_dark", wm, eu - 1.23, v0 + 2.72, 2.46, .07, .045, .10, "#3c4043")   # transom
    c = wm.at(eu, v0 + 2.95, .95)
    m.box("metal_dark", (c[0], c[1], c[2]), (5.4, 1.9, .09), wm.angle, "#3a3f43")      # canopy
    xf, yf = wm.at(eu, v0, 1.0)[:2]
    d = (wm.z0 + v0) - ground(xf, yf)
    if d > .12:                                          # a few steps down to the pavement
        n = max(1, min(5, round(d / .165)))
        rr = d / n
        vb = v0 - d - .35
        for k in range(n):
            m.block("concrete", wm, eu - 3.0, vb, 6.0, v0 - k * rr - vb,
                    k * .30, (k + 1) * .30, "#b4afa5")

    # concrete apron all round: the tower stands on a paved yard, not on raw grass
    m.drape("concrete", Polygon(ring).buffer(2.2), .35, 2.0, "#9b968b")