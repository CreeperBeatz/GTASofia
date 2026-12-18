"""Посолство на Обединените арабски емирства - the UAE Embassy, бул. Черни връх 102-З.

A 1970s diplomatic villa (3 storeys, 11.4 m to the parapet, 14.0 x 19.4 m) like its
neighbours on the diplomats' block: rough-cut buff stone ashlar on the ground storey,
smooth cream plaster above with white-framed windows behind steel security grilles, a
thin coping under the flat roof. A chamfered porch protrudes on the south face and
carries the entrance: a recessed glass double door under a thin concrete eyebrow, a
concrete landing, steel bollards across the approach and the mission name in two lines
of dark green stroke letters above the door; the house number plate sits on the
south-east chamfer that faces the boulevard approach. A UAE flag on a pole rises at
the south-east corner; two satellite dishes and an AC unit sit on the roof. A plain
service door on the west face matches the map's entrance point.

No reference photo exists for this building; massing, heights and outline come from
the cadastre ring, the look from the district's diplomatic-villa photos (docs/SOFIA.md).

Params: wall_color (cream plaster), accent (stone storey), roof_color (coping/deck)."""
import math
from ks import Wall, Opening, ground
from arch.utility import walls, _tint, _deck, _weather

# ------------------------------------------------------------------ palette (muted, sun-faded)
STONE = "#c6ba9f"          # rough-cut buff ashlar, ground storey
PLASTER = "#e3ddcf"        # cream plaster, upper storeys
TRIM = "#d8d2c2"           # floor-line band and coping edge
FRAME = "#e9e7e0"          # white window frames
GLASS_D = ("#3d4a52", "#46545c", "#354048")   # dark glass, three tones
DOOR = "#2e5540"           # muted UAE-green entrance door
BAR = "#5b5c60"            # security grilles
DARK = "#33343a"           # metal furniture, grille bars
CONC = "#c9c3b4"           # landing, canopy, sills
SIGN_TX = "#274d38"        # dark green stroke lettering
ROOF = "#6b6862"           # bitumen deck
FLAG_G, FLAG_W, FLAG_B, FLAG_R = "#2f6e4a", "#e6e4de", "#2b2b2e", "#b03038"

H1 = 3.8                   # storey height; ground-storey top above zg
GW, GH, GV = 1.4, 1.9, 0.9     # ground-floor window w, h, sill above zg
UW, UH, UV = 1.5, 2.0, 0.8     # upper-floor window w, h, sill above the floor line
DW, DH = 2.2, 2.5           # entrance double door on the porch (edge 5)
SD_W, SD_H, SD_U = 1.1, 2.3, 10.78   # service door on the west face (edge 2, map POI)
RECESS = 0.22              # entrance glass stands this far behind the wall face

# ------------------------------------------------------------------ stroke lettering (Cyrillic)
GLYPHS = {
    "А": (.59, [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))]),
    "Б": (.50, [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .62), (.5, .62)), ((.5, .62), (.5, 0)), ((0, 0), (.5, 0))]),
    "В": (.50, [((0, 0), (0, .93)), ((0, .93), (.46, .93)), ((.46, .93), (.46, .52)), ((0, .52), (.46, .52)), ((.46, .52), (.46, 0)), ((0, 0), (.46, 0))]),
    "Г": (.50, [((0, 0), (0, .93)), ((0, .93), (.5, .93))]),
    "Д": (.62, [((.13, .93), (.49, .93)), ((.13, .93), (0, .22)), ((.49, .93), (.62, .22)), ((0, .22), (.62, .22)), ((0, .22), (0, 0)), ((.62, .22), (.62, 0))]),
    "Е": (.55, [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.5, .45)), ((0, 0), (.55, 0))]),
    "И": (.59, [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, 0))]),
    "К": (.57, [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))]),
    "Л": (.62, [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))]),
    "М": (.59, [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.295, .30)), ((.295, .30), (.59, .93))]),
    "Н": (.59, [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))]),
    "О": (.59, [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))]),
    "П": (.59, [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .93), (.59, 0))]),
    "Р": (.59, [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))]),
    "С": (.55, [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))]),
    "Т": (.59, [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))]),
    "У": (.59, [((0, .93), (.30, .30)), ((.59, .93), (.25, -.14))]),
    "Х": (.59, [((0, 0), (.59, .93)), ((0, .93), (.59, 0))]),
    "Я": (.55, [((0, .93), (.45, .93)), ((0, .93), (0, .5)), ((0, .5), (.45, .5)), ((.45, .93), (.45, 0)), ((.45, .42), (0, 0))]),
    "З": (.50, [((0, .93), (.45, .93)), ((.45, .93), (.45, 0)), ((0, .46), (.45, .46)), ((0, 0), (.45, 0))]),
    "1": (.40, [((.10, .70), (.28, .93)), ((.28, .93), (.28, 0))]),
    "0": (.52, [((0, 0), (.52, 0)), ((0, .93), (.52, .93)), ((0, 0), (0, .93)), ((.52, 0), (.52, .93))]),
    "2": (.50, [((0, .93), (.45, .93)), ((.45, .93), (.45, .50)), ((.45, .50), (0, 0)), ((0, 0), (.5, 0))]),
    "-": (.36, [((0, .45), (.36, .45))]),
}


def _text_width(s, h):
    return sum((.38 if c == " " else GLYPHS[c][0] + .13) * h for c in s)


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
            x += .38 * h
            continue
        gw, strokes = GLYPHS[ch]
        for a, b in strokes:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .14 * h, n, color)
        x += (gw + .13) * h


def win(m, w, u, v, wd, h, lod, r, grille):
    """One white-framed window in an already cut opening: recessed dark glass, frame,
    mullion + transom, projecting sill; optional steel security grille in front."""
    gc = r.choice(GLASS_D)
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, gc)
        return
    f = .06
    m.block("pvc", w, u - f, v + h - f, wd + 2 * f, f, 0, .05, FRAME)
    m.block("pvc", w, u - f, v - f, wd + 2 * f, f, 0, .05, FRAME)
    m.block("pvc", w, u - f, v + f, f, h - 2 * f, 0, .05, FRAME)
    m.block("pvc", w, u + wd, v + f, f, h - 2 * f, 0, .05, FRAME)
    m.panel("glass", w, u + f, v + f, wd - 2 * f, h - 2 * f, -.10, gc)
    m.block("pvc", w, u + wd / 2 - .025, v + f, .05, h - 2 * f, -.02, .03, FRAME)
    m.block("pvc", w, u + f, v + h * .62, wd - 2 * f, .05, -.02, .03, FRAME)
    m.block("concrete", w, u - .08, v - .06, wd + .16, .07, 0, .09, "#b8b2a4")
    if grille:
        nb = max(4, int(wd / .22))
        for k in range(nb):
            m.block("metal_dark", w, u + (k + .5) * wd / nb - .02, v, .04, h, -.07, -.04, BAR)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    holes = b.holes or []
    z0, zg, z1 = b.z0, b.zg, b.z1
    vz = zg - z0
    plaster = P.get("wall_color") or PLASTER
    stone = P.get("accent") or STONE
    roof_c = P.get("roof_color") or ROOF
    ws_lo = {i: t[1] for i, t in enumerate(walls(ring, holes, z0, zg + H1))}
    ws_hi = {i: t[1] for i, t in enumerate(walls(ring, holes, zg + H1, z1))}

    # ---------------------------------------------------------------- lod 2: flat colours only
    if lod == 2:
        m.prism("flat", ring, z0, zg + H1, [], color=_tint(stone, 1.0))
        m.prism("flat", ring, zg + H1, z1, [], color=plaster)
        return

    # ---------------------------------------------------------------- bays and openings
    bays, ops_lo, ops_hi = {}, {}, {}
    for i, w in ws_lo.items():
        L = w.L
        uc = []
        n = max(1, round(L / 3.2))
        s = L / n
        ops = []
        for k in range(n):
            c = (k + .5) * s
            if s < 2.2 or c - GW / 2 - .3 < 0 or c + GW / 2 + .3 > L:
                continue
            if i == 5:
                continue                                    # the porch wall: door and sign only
            if i == 2 and abs(c - SD_U) < SD_W / 2 + .5:
                continue                                    # the service door
            uc.append(c)
            ops.append(Opening(c - GW / 2, vz + GV, GW, GH, depth=.28))
        if i == 5:
            ops.append(Opening(L / 2 - DW / 2, vz, DW, DH, depth=.30))
        if i == 2:
            ops.append(Opening(SD_U - SD_W / 2, vz, SD_W, SD_H, depth=.28))
        bays[i] = uc
        ops_lo[i] = ops
        hi = []
        for f in (1, 2):
            v = (f - 1) * H1 + UV
            for c in uc:
                hi.append(Opening(c - UW / 2, v, UW, UH, depth=.28))
        ops_hi[i] = hi
        m.wall("concrete" if lod == 0 else "flat", w, ops, _tint(stone, .90))
        if lod == 0:
            # rough-cut buff ashlar in courses: smooth blocks, open joints, tint step
            # per block (the procedural stone texture reads as random cobbles up close)
            nc = max(1, round(w.L / 1.05))
            for k in range(nc):
                u0 = k * w.L / nc + .015
                uw = w.L / nc - .03
                vtop = w.H - .16
                for row in range(int(vtop / .47) + 1):
                    v0 = .02 + row * .47
                    v1p = min(v0 + .44, vtop)
                    if v1p <= v0:
                        continue
                    if any(o.u - .04 < u0 + uw and u0 < o.u + o.w + .04
                           and o.v - .04 < v1p and v0 < o.v + o.h + .04 for o in ops):
                        continue                                # never bridge a window or door
                    m.block("concrete", w, u0, v0, uw, v1p - v0, .02, .06,
                            _tint(stone, r.choice([.96, 1.0, 1.04, .92])))
        m.wall("plaster" if lod == 0 else "flat", ws_hi[i], hi, _tint(plaster, 1.0))

    # ---------------------------------------------------------------- floor-line band, cladding, coping
    for i, w in ws_lo.items():
        if w.L < 1.2:
            continue
        m.panel("plaster", w, 0, (zg + H1 - .10) - z0, w.L, .20, .05, TRIM)
    for i, w in ws_hi.items():
        if w.L < 1.2:
            continue
        # open-joint panel cladding like the neighbouring villas: raised panels, 8 cm
        # recessed joints, a tint step per panel so the storey is not one flat sheet
        nc = max(1, round(w.L / 1.9))
        vh = w.H - .62                       # panels stop below the shadow reveal
        for k in range(nc):
            u0 = k * w.L / nc + .04
            u1 = u0 + w.L / nc - .08
            for row in range(2):
                v0 = .12 + row * (vh - .16) / 2
                v1p = v0 + (vh - .16) / 2 - .04
                if any(o.u - .05 < u1 and u0 < o.u + o.w + .05 and o.v - .05 < v1p and v0 < o.v + o.h + .05
                       for o in ops_hi[i]):
                    continue                                    # never bridge a window
                m.block("plaster", w, u0, v0, u1 - u0, v1p - v0, 0, .045,
                        _tint(plaster, r.choice([.95, 1.0, 1.03, .97])))
        # thick coping slab with a shadow reveal under it, overhanging the panels
        m.panel("flat", w, 0, vh, w.L, .10, .02, "#7c786e")
        m.block("concrete", w, 0, vh + .10, w.L, w.H - vh - .10, -.03, .16, _tint(TRIM, 1.05))

    # ---------------------------------------------------------------- windows
    for i, w in ws_lo.items():
        for o in ops_lo[i]:
            if o.v < vz + 0.3 and i in (2, 5):
                continue                                    # doors: built below
            win(m, w, o.u, o.v, o.w, o.h, lod, r, i != 5)
        for o in ops_hi[i]:
            win(m, ws_hi[i], o.u, o.v, o.w, o.h, lod, r, (i + int(o.v)) % 3 != 0)

    # ---------------------------------------------------------------- entrance, porch (edge 5)
    w5 = ws_lo[5]
    nrm = (w5.n[0], w5.n[1])
    uc = w5.L / 2
    u0, u1 = uc - DW / 2 + .08, uc + DW / 2 - .08
    vg0, vg1 = vz + 0.06, vz + DH - .10
    if lod == 0:
        p2 = (w5.p[0] - nrm[0] * RECESS, w5.p[1] - nrm[1] * RECESS)
        q2 = (w5.q[0] - nrm[0] * RECESS, w5.q[1] - nrm[1] * RECESS)
        fw = Wall(p2, q2, z0, z1)
        m.panel("glass", fw, u0, vg0, u1 - u0, vg1 - vg0, 0, GLASS_D[0])
        f = .07
        m.block("metal", fw, u0 - f, vg1, u1 - u0 + 2 * f, f, -.02, .05, DARK)
        m.block("metal", fw, u0 - f, vg0 - f, u1 - u0 + 2 * f, f, -.02, .05, DARK)
        m.block("metal", fw, u0 - f, vg0, f, vg1 - vg0, -.02, .05, DARK)
        m.block("metal", fw, u1, vg0, f, vg1 - vg0, -.02, .05, DARK)
        dm = (u0 + u1) / 2
        for du in (-DW / 4 + .02, DW / 4 - .02):
            m.block("metal", fw, dm + du - .035, vg0, .07, vg1 - vg0, .01, .06, DARK)
        vt = vz + 2.20
        m.block("metal", fw, dm - DW / 4 + .05, vt - .03, DW / 2 - .10, .06, .01, .06, DARK)
        m.panel("door", fw, dm - DW / 4 + .09, vg0 + .06, DW / 2 - .18, vt - vg0 - .12, .03, DOOR)
        m.block("metal_dark", fw, dm - .03, vg0 + .06, .06, vt - vg0 - .12, .03, .07, DARK)
        for du in (-.10, .10):
            m.block("metal_dark", fw, dm + du - .02, vz + 1.00, .04, .55, .03, .09, DARK)
        nb = 8
        for k in range(nb):
            m.block("metal_dark", fw, u0 + (k + .5) * (u1 - u0) / nb - .02, vg0, .04, vg1 - vg0, -.06, -.03, BAR)
        # thin concrete eyebrow over the door
        m.block("concrete", w5, uc - 1.55, vz + 2.62, 3.1, .10, -.02, .75, CONC)
        # concrete landing at the porch, then bollards across the approach
        m.prism("concrete", [(2212.2, -2570.3), (2218.2, -2570.3), (2218.2, -2571.8), (2212.2, -2571.8)],
                z0, zg + .03, [], color=_tint(CONC, .97))
        for k in range(5):
            x = 2212.6 + k * 1.35
            y = -2572.5
            g = ground(x, y)
            m.tube("metal_dark", [(x, y, g - .1), (x, y, g + .85)], .07, 8, "#4a4b4f")
            m.revolve("metal_dark", [(0.0, 0.0), (.085, .03), (.06, .12), (0.0, .14)], (x, y, g + .85), 8, DARK)
    else:
        m.panel("glass", w5, u0, vg0, u1 - u0, vg1 - vg0, -.02, GLASS_D[0])
    # name sign on the blank plaster of the porch tower, above the entrance (every lod)
    w5h = ws_hi[5]
    l1, l2, l3 = "ПОСОЛСТВО НА", "ОБЕДИНЕНИТЕ", "АРАБСКИ ЕМИРСТВА"
    h = 0.28
    for k, s in enumerate((l1, l2, l3)):
        sign_text(m, w5h, w5h.L / 2 - _text_width(s, h) / 2, .97 - k * .36, h, s, SIGN_TX, .03)

    # ---------------------------------------------------------------- house number on SE chamfer
    w6 = ws_lo[6]
    if w6.L > 1.6:
        m.block("plastic", w6, .72, (zg + 1.50) - z0, .62, .38, 0, .05, "#e8e5da")
        sign_text(m, w6, .78, (zg + 1.58) - z0, .16, "102-З", DARK, .07)

    # ---------------------------------------------------------------- service door, west face
    w2 = ws_lo[2]
    uc2 = SD_U
    if lod == 0:
        m.panel("door", w2, uc2 - SD_W / 2, vz + .04, SD_W, SD_H - .08, -.10, DOOR)
        m.block("metal", w2, uc2 - SD_W / 2 - .06, vz + SD_H, SD_W + .12, .07, 0, .05, DARK)
        for du in (-SD_W / 2 - .06, SD_W / 2):
            m.block("metal", w2, uc2 + du, vz, .06, SD_H, 0, .05, DARK)
        m.block("concrete", w2, uc2 - .85, vz + SD_H + .18, 1.7, .08, 0, .55, CONC)
        drop = zg - ground(w2.at(uc2, 0, 1.0)[0], w2.at(uc2, 0, 1.0)[1])
        if drop > 0.12:
            a = (w2.at(uc2 - .8, 0, 0)[0], w2.at(uc2 - .8, 0, 0)[1])
            c = (w2.at(uc2 + .8, 0, 0)[0], w2.at(uc2 + .8, 0, 0)[1])
            ringp = [a, c, (c[0] + w2.n[0] * .9, c[1] + w2.n[1] * .9), (a[0] + w2.n[0] * .9, a[1] + w2.n[1] * .9)]
            m.prism("concrete", ringp, z0, zg - drop / 2, [], color=_tint(CONC, .96))
    else:
        m.panel("door", w2, uc2 - SD_W / 2, vz + .04, SD_W, SD_H - .08, -.02, DOOR)

    # ---------------------------------------------------------------- UAE flag at the SE corner
    px, py = 2219.9, -2570.9
    g = ground(px, py)
    top = g + 7.6
    m.tube("metal", [(px, py, g - .1), (px, py, top)], .06, 6, "#9b978d")
    zf, fh, fw2 = top - .25, 1.2, 2.4
    x1 = px + fw2
    red = px + .6
    # three horizontal bands over the fly; the red hoist band runs full height at the pole
    for zlo, zhi, col in ((zf - fh, zf - fh / 3, FLAG_B), (zf - fh / 3, zf - 2 * fh / 3, FLAG_W), (zf - 2 * fh / 3, zf, FLAG_G)):
        m.quad("fabric", (red, py, zlo), (x1, py, zlo), (x1, py, zhi), (red, py, zhi), col)
        m.quad("fabric", (px, py, zlo), (red, py, zlo), (red, py, zhi), (px, py, zhi), FLAG_R)

    # ---------------------------------------------------------------- weathering + patches
    if lod == 0:
        for i, w in ws_hi.items():
            _weather(m, w, r, plaster, zg, ops_hi[i], "plaster")
            for _ in range(2):
                if w.L < 3.5:
                    continue
                u = r.uniform(1.0, w.L - 2.5)
                m.panel("plaster", w, u, r.uniform(.4, 4.5), 1.4, 1.2, .03, _tint(plaster, r.choice([.92, 1.06])))
        # a couple of AC units under the upper windows on the east and west faces
        for i in (0, 2):
            w = ws_lo[i]
            if len(bays[i]) < 2:
                continue
            c = bays[i][1 if i == 0 else 2]
            p = w.at(c, 0, .05)
            m.box("metal", (p[0], p[1], zg + 3.0), (.4, .8, .6), 0, "#b9b5ab")
            m.block("metal_dark", w, c - .35, (zg + 3.05) - z0, .7, .3, .24, .26, "#6e6b66")

    # ---------------------------------------------------------------- flat roof + dishes
    _deck(m, ring, holes, z1, lod, r, roof_c, wall=plaster, parapet=.45)
    if lod == 0:
        ctr = (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
        for (dx, dy, a, s) in ((-2.5, 5.5, -0.7, 1.1), (2.5, 6.5, -0.5, .9)):
            cx, cy = ctr[0] + dx, ctr[1] + dy
            nx, ny = math.cos(a), math.sin(a)
            ux, uy = -ny, nx
            ring2 = [(cx + nx * .25 * s + ux * s * math.cos(tt), cy + ny * .25 * s + uy * s * math.cos(tt),
                      z1 + .45 + s * math.sin(tt)) for tt in [2 * math.pi * j / 8 for j in range(9)]]
            c = (cx + nx * .25 * s, cy + ny * .25 * s, z1 + .45)
            m.tri("plastic", [p for j in range(8) for p in (c, ring2[j + 1], ring2[j])], color="#d8d5cd")
            m.tube("metal_dark", [(cx, cy, z1), (cx, cy, z1 + .5)], .05, 6, DARK)
        m.box("metal", (ctr[0] - 3.0, ctr[1] - 6.0, z1 + .35), (1.0, .7, .7), 0, "#b9b5ab")
        m.tube("metal", [(ctr[0] + 3.0, ctr[1] - 7.0, z1), (ctr[0] + 3.0, ctr[1] - 7.0, z1 + 1.1)], .12, 8, "#9b978d")
        # stair bulkhead, two vents and ballast under the dishes: a worked roof from above
        m.box("plaster", (2216.6, -2566.2, z1 + 1.05), (2.0, 1.5, 2.1), 0, _tint(plaster, .98))
        wB = Wall((2215.6, -2566.95), (2217.6, -2566.95), z1, z1 + 2.1)
        m.panel("door", wB, .60, .00, .80, 1.90, .02, "#4a4b45")
        for xx, yy in ((2208.6, -2551.5), (2217.2, -2551.5)):
            m.tube("metal", [(xx, yy, z1), (xx, yy, z1 + 1.2)], .13, 8, "#9b978d")
            m.tube("metal_dark", [(xx, yy, z1 + 1.2), (xx, yy, z1 + 1.32)], .20, 8, "#565a58")
        m.polygon("gravel", [(2207.6, -2556.0), (2219.4, -2556.0), (2219.4, -2550.2), (2207.6, -2550.2)],
                  z1 + .03, [], "#9a978f")