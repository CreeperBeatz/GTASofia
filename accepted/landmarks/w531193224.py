"""Парк хотел „Москва“ (Park Hotel Moskva), Незабравка 25 — the 22-storey hotel tower
at the north-west edge of ZhK Iztok (Sofia), between Nikola Mirchev and Toncho Rusev
streets. Restaurant „Москва“ and the hotel entrance face the NW long facade,
restaurant „Панорама“ the NE short one.

Data: one 4-vertex block, 43.4 x 23.8 m, 22 levels, 77.9 m to the eaves; the plot
slopes ~2 m (ground 4.94 at the NE corner up to 6.96 at the SW one), so the ground
floor sits on a plinth and the entrances get steps down to the street.

Look (late-socialist hotel tower, 1980s): sand-beige painted concrete; one punched
window per bay per floor with recessed dark glass, projecting sills and a continuous
spandrel band on every floor line; the top storey is a full-height glass band (the
panorama floor) under the parapet; a white plinth on the parapet carries the big
red "МОСКВА" sign facing both long axes; dark plinth at the ground floor, glass
entrance with a white canopy, steps, restaurant fascias, a stair/lift core above
the roof on the SW short side and an aerial mast.

Params: wall_color, wall_color2 (plinth), accent (sign red), roof_color, height, levels."""
import math
import numpy as np
from ks import Wall, Opening, ground, rng

# ---------------------------------------------------------------- colours
WALL = "#c9bda4"          # sun-faded sand-beige painted concrete
PLINTH = "#a2937c"        # darker ground-floor plinth
SPAND = "#b2a68d"         # spandrel band under the windows, every floor line
TRIM = "#d6cdb8"          # string course, coping, light concrete trim
GLASS = "#5f6d79"         # dark blue-grey window glass (city-standard reflective blue)
TINTS = ("#5f6d79", "#687682", "#57646f")   # per-window glass tint jitter
PANOG = "#75848f"         # panorama-floor band: lighter, sky-reflecting
BLIND = "#c9c2b0"         # half-drawn blind behind some glass
SHOPG = "#4d5a66"         # ground-floor glazing, lit shop windows
FRAME = "#5c4936"         # brown aluminium frames
ROOF = "#6f6d66"          # flat roof
WHITE = "#e8e4d8"         # sign plinth, canopy, letters
RED = "#b23a30"           # name sign letters
DARK = "#3a4046"          # fascia boards, door leaves
CANOPY = "#ddd6c4"
LEAF = "#5d7a4a"

GF_H = 4.6                # ground floor height (restaurant + lobby)
BAY = 3.1                 # target bay width
WW, WH, SILL = 1.7, 1.75, .95      # punched window
TOPGL_H = 2.7             # panorama-floor glass band height
PLINTH_SIGN_H = 1.7       # white roof plinth height
NAME = "МОСКВА"

# ---------------------------------------------------------------- stroke lettering
GLYPHS = {
    "А": [(0, 0, .5, 1), (.5, 1, 1, 0), (.24, .36, .76, .36)],
    "S": [(1, 1, .1, 1), (.1, 1, .1, .55), (.1, .55, .9, .55), (.9, .55, .9, 0), (.9, 0, 0, 0)],
    "С": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)],
    "О": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0)],
    "М": [(0, 0, 0, 1), (0, 1, .5, .3), (.5, .3, 1, 1), (1, 1, 1, 0)],
    "К": [(0, 0, 0, 1), (0, .5, .9, 1), (0, .5, .9, 0)],
    "В": [(0, 0, 0, 1), (0, 1, .85, 1), (.85, 1, .85, .55), (0, .55, .85, .55), (.85, .55, .9, .5), (.9, .5, .9, .05), (.9, .05, 0, 0)],
    "Р": [(0, 0, 0, 1), (0, 1, .9, 1), (.9, 1, .9, .5), (0, .5, .9, .5), (.45, .5, 1, 0)],
    "Н": [(0, 0, 0, 1), (1, 0, 1, 1), (0, .5, 1, .5)],
    "П": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0)],
    "Х": [(0, 0, 1, 1), (0, 1, 1, 0)],
    "Т": [(0, 1, 1, 1), (.5, 1, .5, 0)],
    "Е": [(0, 0, 0, 1), (0, 1, .9, 1), (0, .5, .7, .5), (0, 0, .9, 0)],
    "Л": [(.05, 0, .32, 1), (.32, 1, .74, 1), (.74, 1, .74, 0)],
}


def _stroke(m, w, u0, v0, u1, v1, t, mat, col, n=.06):
    d = math.hypot(u1 - u0, v1 - v0)
    if d < 1e-6: return
    du, dv = (u1 - u0) / d, (v1 - v0) / d
    pu, pv = -dv * t / 2, du * t / 2
    m.quad(mat, w.at(u0 - pu, v0 - pv, n), w.at(u1 - pu, v1 - pv, n),
           w.at(u1 + pu, v1 + pv, n), w.at(u0 + pu, v0 + pv, n), col)


def text(m, w, u0, v0, s, h, t, mat, col, n=.06):
    """Stroke lettering along the wall, left to right, cap height h."""
    u = u0
    for c in s:
        g = GLYPHS.get(c)
        if g:
            for a, b, c2, d in g:
                _stroke(m, w, u + a * h * .62, v0 + b * h, u + c2 * h * .62, v0 + d * h, t, mat, col, n)
        u += h * (.42 if c == " " else .78)
    return u - u0


def _tw(s, h):
    return sum(h * (.42 if c == " " else .78) for c in s) - h * .16


def _ccw(ring):
    r = [tuple(q[:2]) for q in ring]
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


# ---------------------------------------------------------------- facade pieces
def _steps(m, w, u0, u1, gv, d, mat="concrete"):
    """Down-steps from the ground-floor level (v=gv) to `d` metres below, 4 risers."""
    if d < .3: return
    k4 = d / 4
    for k in range(4):
        m.block(mat, w, u0, gv - k4 * (k + 1), u1 - u0, k4, k * .34, (k + 1) * .34, TRIM)


def _shopfront(m, g, u0, u1, gv, name, letter_h=.5):
    """Ground-floor glazing with a fascia board and Cyrillic letters."""
    v0, h = gv + .15, 3.2
    m.panel("flat", g, u0 - .12, v0 - .12, u1 - u0 + .24, h + .24, -.42, "#23282d")   # dark interior behind the glass
    # no glass panel here: the renderer's env-reflection on glass breaks the big
    # shopfront quad into blocky light/dark cells; the dark backing reads as tinted glass
    nf = max(2, round((u1 - u0) / 1.6))
    for k in range(1, nf):                                    # mullions
        u = u0 + (u1 - u0) * k / nf
        m.panel("metal", g, u - .045, v0, .09, h, .02, FRAME)
    m.panel("metal", g, u0, v0 + h - .07, u1 - u0, .07, .02, FRAME)     # head rail
    m.panel("metal", g, u0, v0 + 2.35, u1 - u0, .07, .02, FRAME)     # transom rail at 2.5 m
    vF = v0 + h + .25
    m.panel("flat", g, u0 - .15, vF, u1 - u0 + .3, .85, .05, DARK)      # fascia board
    if name:
        text(m, g, (u0 + u1) / 2 - _tw(name, letter_h) / 2, vF + .18, name, letter_h, .07, "flat", WHITE, n=.09)


def _window_grid(m, u, v0, L, lv, fh, ops):
    """One punched window: opening + recessed glass + sill. ops collects the cuts."""
    n = max(1, round(L / BAY)); s = L / n
    for f in range(lv):
        vf = v0 + f * fh
        ops.extend(Opening(k * s + (s - WW) / 2, vf + SILL, WW, WH, .26) for k in range(n))
    return n, s


def build(b, m, lod, r, P):
    R = _ccw(b["ring"])
    # the hotel's 3-storey wing (w531193225) is attached along edge 0 with its wall
    # exactly on our line -> push the shared party wall 5 cm out so the two coplanar
    # surfaces stop z-fighting (invisible at city scale)
    e0 = np.array(R[1]) - np.array(R[0]); e0 /= np.linalg.norm(e0)
    out0 = np.array([e0[1], -e0[0]]) * .05
    R = [tuple(np.asarray(q, float) + (out0 if i < 2 else 0.0)) for i, q in enumerate(R)]
    z0, zg = b.z0, b.zg
    H = float(P.get("height") or b["height"] or 77.9)
    z1 = zg + H
    lv = max(2, int(P.get("levels") or b["levels"] or 22))
    nup = lv - 1                                   # floors above the ground floor
    fh = (H - GF_H) / nup
    gv = zg - z0
    col = P.get("wall_color") or WALL
    col2 = P.get("wall_color2") or PLINTH
    red = P.get("accent") or RED
    rc = P.get("roof_color") or ROOF
    walls = [Wall(R[i], R[(i + 1) % len(R)], z0, z1) for i in range(len(R))]
    G = [Wall(R[i], R[(i + 1) % len(R)], z0, zg + GF_H) for i in range(len(R))]   # ground floor
    party = {e["i"] for e in (b.get("edges") or []) if e.get("party", 0) > .5}
    pois = {(p.get("edge"), round(p.get("at") or 0)): p for p in (b.get("pois") or [])}

    # ------------------------------------------------------------- lod 2: flat block
    if lod >= 2:
        m.prism("flat", R, z0, z1, [], color=col, top_mat="flat", top_color=rc)
        cx, cy = np.mean(R, 0)
        m.box("flat", (cx - 6, cy - 6, z1 + 1.2), (7, 4.5, 2.9), color=col)
        for w in (walls[1], walls[3]):
            u0 = (w.L - 6.4) / 2
            m.panel("flat", w, u0, w.H, 6.4, PLINTH_SIGN_H, .1, WHITE)
            m.panel("flat", w, u0 + .8, w.H + .3, _tw(NAME, 1.0), 1.0, .14, red)
        m.cover(b["id"]); return

    # ------------------------------------------------------------- lod 1: bands + sign
    if lod == 1:
        m.prism("plaster", R, z0, z1, [], color=col, top_mat="flat", top_color=rc)
        for i, w in enumerate(walls):
            if w.L < 1.2: continue
            m.panel("flat", w, 0, 0, w.L, gv + .55, .02, col2)             # plinth
            if i in party: continue
            for f in range(nup):                                            # glass band per floor
                vf = gv + GF_H + f * fh
                h = TOPGL_H if f == nup - 1 else 1.6
                m.panel("glass_curtain", w, .5, vf + (SILL if f < nup - 1 else .15), w.L - 1.0, h, .02, PANOG if f == nup - 1 else GLASS)
            m.panel("flat", w, 0, w.H - .5, w.L, .5, .06, TRIM)             # parapet band
        # entrance + canopy (edge 1, at 20.2 m)
        w = walls[1]
        m.block("glass", w, 18.0, gv, 4.4, 3.0, 0, .3, SHOPG)
        m.block("flat", w, 17.6, gv + 3.0, 5.2, .3, 0, 2.6, WHITE)
        # roof sign on both long faces
        for i in (1, 3):
            w = walls[i]
            u0 = (w.L - 6.6) / 2
            m.block("flat", w, u0, w.H, 6.6, PLINTH_SIGN_H, -.04, .14, WHITE)
            text(m, w, u0 + (.8 - .16), w.H + .3, NAME, 1.0, .10, "flat", red, n=.16)
        # core + mast
        cx, cy = np.mean(R, 0)
        m.box("plaster", (cx - 6, cy - 6, z1 + 1.2), (7, 4.5, 2.9), color=col)
        m.tube("metal_dark", [(cx - 6, cy - 6, z1 + 2.6), (cx - 6, cy - 6, z1 + 7.5)], .05, 5)
        m.cover(b["id"]); return

    # ================================================================= lod 0
    # ---- ground floor walls (plinth colour, shops + entrance)
    for i, g in enumerate(G):
        if g.L < 1.2:
            m.wall("plaster", g, color=col2); continue
        ops, glass = [], []
        recs = [p for p in (b.get("pois") or []) if p.get("edge") == i]
        for p in recs:
            u = p.get("at") or 0
            if not (p.get("kind") or "").startswith("amenity"):
                continue                                     # the hotel POI: entrance below, not a shopfront
            wdt = 8.0
            u0, u1 = max(.3, u - wdt / 2), min(g.L - .3, u + wdt / 2)
            ops.append(Opening(u0, gv + .15, u1 - u0, 3.2, .2))
            _shopfront(m, g, u0, u1, gv, (p.get("name") or "").upper())
        if i in party:                                   # party wall: nothing else on the ground floor
            m.wall("plaster", g, ops, color=col2); continue
        n = max(1, round(g.L / BAY))
        shop_u = {int((p.get("at") or 0) / (g.L / n)) for p in recs}
        ent_u = None
        if i == 1:                                        # hotel entrance opening (canopy below)
            ent_u = 20.22
            ops.append(Opening(ent_u - 2.2, gv + .05, 4.4, 3.0, .2))
        for k in range(n):                               # ground-floor windows between the shops
            if k in shop_u: continue
            if ent_u and abs(k * g.L / n + g.L / n / 2 - ent_u) < g.L / n: continue
            u = k * g.L / n + (g.L / n - 1.5) / 2
            ops.append(Opening(u, gv + .85, 1.5, 2.3, .22))
            glass.append((u, gv + .85, 1.5, 2.3))
        m.wall("plaster", g, ops, color=col2)
        for u, v, wd, h in glass:
            m.panel("glass", g, u, v, wd, h, -.18, GLASS)
            m.block("concrete", g, u - .06, v - .06, wd + .12, .06, 0, .07, TRIM)
        if i in party: continue
        # hotel entrance: canopy, letters, steps (edge 1, ~20 m along)
        if i == 1:
            uc = 20.22
            u0, u1 = uc - 2.2, uc + 2.2
            m.panel("flat", g, u0 - .1, gv, u1 - u0 + .2, 3.2, -.42, "#23282d")        # dark lobby behind
            for k in range(3):                                               # door leaves + mullions
                u = u0 + (u1 - u0) * (k + .5) / 3
                m.panel("metal_dark", g, u - .5, gv + .05, 1.0, 2.4, -.10, DARK)
                m.panel("flat", g, u - .03, gv + .05, .06, 2.4, -.06, FRAME)
            m.block("flat", g, uc - 2.9, gv + 3.1, 5.8, .26, 0, 2.6, CANOPY)  # canopy
            m.block("flat", g, uc - 2.9, gv + 3.1, .12, .26, 2.6, 2.72, WHITE)
            m.block("flat", g, uc + 2.78, gv + 3.1, .12, .26, 2.6, 2.72, WHITE)
            m.panel("flat", g, uc - 2.0, gv + 3.75, 4.0, .62, .04, DARK)      # sign board
            text(m, g, uc - _tw("ХОТЕЛ МОСКВА", .40) / 2, gv + 3.86, "ХОТЕЛ МОСКВА", .40, .06, "flat", WHITE, n=.08)
            e = np.array(R[1]) + (np.array(R[2]) - np.array(R[1])) / np.linalg.norm(np.array(R[2]) - np.array(R[1])) * uc
            nrm = np.array([-(R[2][1] - R[1][1]), R[2][0] - R[1][0]]); nrm /= np.linalg.norm(nrm)
            p_out = e + nrm * 1.5
            d = zg - ground(*p_out)
            _steps(m, g, uc - 2.6, uc + 2.6, gv, d)
            for su in (-3.4, 3.4):                                            # planters
                m.block("plastic", g, uc + su - .5, gv, 1.0, .55, .3, 1.1, col2)
                m.block("leaf", g, uc + su - .42, gv + .55, .84, .45, .38, 1.02, LEAF)

    # ---- upper shaft: walls start at the ground-floor head so the shopfronts show
    zsb = zg + GF_H
    SW = [Wall(R[i], R[(i + 1) % len(R)], zsb, z1) for i in range(len(R))]
    for i, w in enumerate(SW):
        if w.L < 1.2:
            m.wall("plaster", w, color=col); continue
        if i in party:                                   # blank party wall, one joint per floor
            m.wall("plaster", w, color=col)
            for f in range(1, nup):
                m.panel("plaster", w, 0, f * fh - .03, w.L, .06, .02, SPAND)
            continue
        ops = []
        n = max(1, round(w.L / BAY)); s = w.L / n
        for f in range(nup - 1):                         # punched windows, floors 1..nup-1
            vf = f * fh
            m.panel("plaster", w, 0, vf, w.L, .55, .025, SPAND)      # spandrel band
            for k in range(n):
                u0 = k * s + (s - WW) / 2
                ops.append(Opening(u0, vf + SILL, WW, WH, .26))
                m.panel("glass", w, u0, vf + SILL, WW, WH, -.09, rng(b["id"], "tint", i, f, k).choice(TINTS))
                m.block("concrete", w, u0 - .07, vf + SILL - .07, WW + .14, .07, 0, .08, TRIM)   # sill
                if rng(b["id"], "blind", i, f, k).random() < .16:    # blind half down now and then
                    m.panel("flat", w, u0 + .05, vf + SILL + WH - .82, WW - .10, .78, -.15, BLIND)
                if rng_ac(i, f, k):
                    from parts.clutter import ac_unit
                    ac_unit(m, w, k * s + s / 2 - 1.35, vf + .18, r)
        for ue in (0.0, w.L):                            # corner pilasters, light trim
            m.panel("plaster", w, 0 if ue == 0 else w.L - .5, 0, .5, w.H, .05, TRIM)
        # panorama floor: full-height glass band, lighter so it reads from afar
        vf = (nup - 1) * fh
        m.panel("glass", w, .12, vf + .18, w.L - .24, TOPGL_H, -.06, PANOG)
        nm = max(2, round(w.L / 1.55))
        for k in range(nm + 1):
            u = min(max(k * (w.L - .24) / nm + .12, .1), w.L - .1)
            m.panel("metal", w, u - .05, vf + .1, .1, TOPGL_H + .2, .05, FRAME)
        m.wall("plaster", w, ops, color=col)
        # string course under the panorama band, parapet coping, roof sign plinth
        m.block("plaster", w, 0, vf - .1, w.L, .28, 0, .09, TRIM)
        m.block("plaster", w, 0, w.H - .02, w.L, .18, -.02, .1, TRIM)
        if i in (1, 3):
            u0 = (w.L - 6.6) / 2
            m.block("plaster", w, u0, w.H, 6.6, PLINTH_SIGN_H, -.04, .14, WHITE)
            ws = w.sub(u0, u0 + 6.6, n=.14)
            text(m, ws, .8 - .16, w.H + .3, NAME, 1.05, .10, "flat", red, n=.03)

    # ---- roof
    m.polygon("roof_bitumen", R, z1 - .25, color=rc)
    cx, cy = np.mean(R, 0)
    e2m = (np.array(R[2]) + np.array(R[3])) / 2
    dirv = e2m - np.array([cx, cy]); dirv /= np.linalg.norm(dirv)
    cc = np.array([cx, cy]) + dirv * 7.5
    ang = math.degrees(math.atan2(dirv[1], dirv[0])) + 90
    m.box("plaster", (*cc, z1 + 1.2), (7.0, 4.5, 2.9), rot=ang, color=col)
    m.box("plaster", (*cc, z1 + 2.75), (7.3, 4.8, .22), rot=ang, color=TRIM)
    for sgn in (-1, 1):                                  # core windows + door
        wd = Wall((cc[0] + math.cos(math.radians(ang)) * sgn * 3.5 - math.sin(math.radians(ang)) * 2.27,
                   cc[1] + math.sin(math.radians(ang)) * sgn * 3.5 + math.cos(math.radians(ang)) * 2.27),
                  (cc[0] + math.cos(math.radians(ang)) * sgn * 3.5 + math.sin(math.radians(ang)) * 2.27,
                   cc[1] + math.sin(math.radians(ang)) * sgn * 3.5 - math.cos(math.radians(ang)) * 2.27), z1, z1 + 2.9)
        if wd.L > 2:
            m.panel("glass", wd, wd.L / 2 - .5, 1.0, 1.0, 1.2, -.05, GLASS)
    m.tube("metal_dark", [(*cc, z1 + 2.8), (*cc, z1 + 7.6)], .05, 5)
    for k in range(2):
        m.tube("metal_dark", [(cc[0] - .8, cc[1], z1 + 5.4 + k * 1.1), (cc[0] + .8, cc[1], z1 + 5.4 + k * 1.1)], .03, 4)
    # low grey roof plant next to the stair core, in the core's own frame; the
    # point-in-polygon test keeps every box inside the footprint (centroid offsets
    # once put a box hanging in mid-air in front of the SE facade) and the low
    # height keeps it below the parapet coping when seen from the street
    perp = np.array([-dirv[1], dirv[0]])
    def _roof_in(p):
        for i in range(len(R)):
            a = np.array(R[i]); bq = np.array(R[(i + 1) % len(R)]); d = bq - a
            if (p - a) @ np.array([-d[1], d[0]]) < 1.2: return False
        return True
    for pu, pv, sx, sy, sz in ((3.6, 3.4, 2.2, 1.6, .36), (-3.6, 2.8, 1.6, 1.2, .30), (0.4, 5.4, 2.6, 1.8, .38)):
        p = cc + perp * pu + dirv * pv
        if _roof_in(p):
            m.box("metal_dark", (*p, z1 - .25 + sz / 2), (sx, sy, sz), rot=ang, color="#77746c")
    m.cover(b["id"])


def rng_ac(i, f, k):
    """A few AC units on the shaft, deterministic."""
    from ks import rng
    return rng("w531193224", "ac", i, f, k).random() < .035