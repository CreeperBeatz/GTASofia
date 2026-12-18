"""Арена Хотел "Арена ди Сердика" (Arena Hotel, FPI), ул. Будапеща 2-4, Sofia centre.

A 2000s eight-floor hotel block built directly over the ruins of the Roman
amphitheatre of Serdica (the POI on the west edge; the arena lies below).
Look from cityphotos/w296578836_1..2.jpg:

  - WEST (street) facade: full-height curtain wall of blue-grey glass in a
    red-brown mullion grid; a gold band at the NW corner carries the big
    vertical HOTEL letters; the ground floor is a glazed shopfront under a
    concrete canopy on round columns;
  - the other three sides: beige limestone-look ashlar with horizontal
    rustication courses, punched brown-framed windows with small wrought-iron
    Juliet rails, quoins at the corners;
  - NORTH facade: one wide terracotta panel field with two columns of red
    mullioned glazing, stone string courses crossing it, punched windows with
    Juliet rails on the stone run west of it, silver "ARENA SERDICA" letters
    and a roof-edge railing above the parapet;
  - NE corner stair tower ~2.5 m above the eaves: arched windows with rails
    under a stone cornice;
  - flat roof, stone parapet with coping, small stair bulkhead and vents.

Params: wall_color (stone), accent (orange fields), roof_color (roof deck).
"""
import math
import numpy as np
from ks import Wall, Opening
from parts.windows import window

STONE = "#c9bca2"          # beige limestone-look ashlar, warm cream
STONE_L = "#d6cab2"        # lighter string courses / quoins
COPING = "#ddd3bd"
ORANGE = "#b96f42"         # terracotta panel fields (north facade)
GLASS = "#7b90a2"          # curtain-wall glass, deeper blue-grey
GLASS_D = "#46525c"        # punched window glass when flat
MULL = "#9c4a30"           # red-brown curtain-wall mullions
GOLD = "#dca63f"           # the HOTEL band
LETTER = "#4b3c27"         # dark bronze HOTEL letters
SILVER = "#c9cdd1"         # rooftop name letters
CANOPY = "#b3ada1"         # weathered concrete canopy
SHOP = "#3a444c"           # dark storefront glass
IRON = "#33312e"           # wrought-iron Juliet rails
ROOF = "#a8adb0"           # cool grey deck (concrete tex is neutral, tint cools it)

NFloor = 8
CANOPY_TOP = 4.95          # above zg: top of the entrance canopy slab
CANOPY_BOT = 4.25
CW_STEP = 1.90             # curtain-wall bay (vertical mullions)
CW_TRANS = 2.40            # curtain-wall transom spacing
TOWER_T = 5.9              # tower extent along the north facade (from NE corner)
TOWER_V = 5.3              # tower extent along the east facade
TOWER_OUT = 0.60           # how far the tower projects past the two walls
TOWER_TOP = 2.6            # above the eaves z1

# bar-letter strokes: rect (x0,y0,x1,y1) or diagonal ("d",x0,y0,x1,y1,t)
# in a letter cell of width 1.0 x height 1.4
_LET = {
    "H": [("r", 0, 0, .16, 1.4), ("r", .84, 0, 1, 1.4), ("r", 0, .62, 1, .78)],
    "O": [("r", 0, 0, .16, 1.4), ("r", .84, 0, 1, 1.4), ("r", 0, 1.24, 1, 1.4), ("r", 0, 0, 1, .16)],
    "T": [("r", 0, 1.24, 1, 1.4), ("r", .42, 0, .58, 1.4)],
    "E": [("r", 0, 0, .16, 1.4), ("r", 0, 1.24, 1, 1.4), ("r", 0, .62, .86, .78), ("r", 0, 0, .86, .16)],
    "L": [("r", 0, 0, .16, 1.4), ("r", 0, 0, .9, .16)],
    "A": [("r", 0, 0, .16, 1.4), ("r", .84, 0, 1, 1.4), ("r", 0, 1.24, 1, 1.4), ("r", 0, .62, 1, .78)],
    "R": [("r", 0, 0, .16, 1.4), ("r", 0, 1.24, 1, 1.4), ("r", 0, .66, 1, .82), ("r", .84, .82, 1, 1.4),
          ("d", .55, .66, 1, .02, .18)],
    "N": [("r", 0, 0, .16, 1.4), ("r", .84, 0, 1, 1.4), ("d", .16, 1.24, .84, .16, .16)],
    "S": [("r", 0, 1.24, 1, 1.4), ("r", 0, .7, .16, 1.4), ("r", 0, .62, 1, .78), ("r", .84, 0, 1, .7), ("r", 0, 0, 1, .16)],
    "D": [("r", 0, 0, .16, 1.4), ("r", .84, 0, 1, 1.4), ("r", 0, 1.24, .9, 1.4), ("r", 0, 0, .9, .16)],
    "I": [("r", .42, 0, .58, 1.4)],
    "C": [("r", 0, 0, .16, 1.4), ("r", 0, 1.24, 1, 1.4), ("r", 0, 0, 1, .16)],
}


def _disc(m, mat, w, cu, cv, rad, n, color, segs=8, a0=0.0, a1=math.pi):
    pts = [w.at(cu, cv, n)] + [w.at(cu + rad * math.cos(a0 + (a1 - a0) * k / segs),
                                            cv + rad * math.sin(a0 + (a1 - a0) * k / segs), n)
                               for k in range(segs + 1)]
    m.tri(mat, [q for k in range(segs) for q in (pts[0], pts[k + 1], pts[k + 2])], color=color)


def _arcband(m, mat, w, cu, cv, r0, r1, a0, a1, n0, n1, color, segs=6):
    Q = []
    for k in range(segs):
        ta, tb = a0 + (a1 - a0) * k / segs, a0 + (a1 - a0) * (k + 1) / segs
        p = lambda r, a, n: w.at(cu + r * math.cos(a), cv + r * math.sin(a), n)
        Q += [p(r1, ta, n1), p(r1, tb, n1), p(r0, tb, n1), p(r0, ta, n1)]
        Q += [p(r1, ta, n1), p(r0, ta, n1), p(r0, ta, n0), p(r1, ta, n0)]
        Q += [p(r1, tb, n0), p(r0, tb, n0), p(r0, tb, n1), p(r1, tb, n1)]
    m.tri(mat, Q, color=color)


def _word(m, w, u, v, text, h, mat, color, n0, n1):
    """Bar letters, baseline v, starting at u, letter height h (cell 1.0 x 1.4)."""
    s = h / 1.4
    for ch in text:
        if ch == " ":
            u += .55 * s
            continue
        for st in _LET.get(ch, []):
            if st[0] == "r":
                _, x0, y0, x1, y1 = st
                m.block(mat, w, u + x0 * s, v + y0 * s, (x1 - x0) * s, (y1 - y0) * s, n0, n1, color)
            else:
                _, x0, y0, x1, y1, t = st
                dx, dy = x1 - x0, y1 - y0
                l = math.hypot(dx, dy) or 1.0
                px, py = -dy / l * t / 2, dx / l * t / 2
                m.quad(mat, w.at(u + (x0 + px) * s, v + (y0 + py) * s, n1),
                       w.at(u + (x1 + px) * s, v + (y1 + py) * s, n1),
                       w.at(u + (x1 - px) * s, v + (y1 - py) * s, n1),
                       w.at(u + (x0 - px) * s, v + (y0 - py) * s, n1), color)
        u += 1.30 * s


def _juliet(m, w, u, v, wd):
    """Small wrought-iron Juliet rail in front of a window."""
    m.block("metal_dark", w, u - .10, v + .84, wd + .20, .06, .05, .10, IRON)
    for k in range(5):
        m.panel("metal_dark", w, u + (k + .5) * wd / 5 - .018, v, .036, .86, .09, IRON)


def _shade(hexcol, f):
    """Scale a #rrggbb colour by f (per-pane glass tint jitter)."""
    c = [int(hexcol[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(x * f))) for x in c)


def _cwglaze(m, w, u, v, wd, h):
    """Red-mullion glazed unit set into the terracotta field (glass recessed)."""
    m.panel("flat", w, u, v, wd, h, -.05, GLASS_D)
    m.block("metal", w, u - .07, v - .07, wd + .14, .11, .02, .12, MULL)
    m.block("metal", w, u - .07, v + h - .04, wd + .14, .11, .02, .12, MULL)
    m.block("metal", w, u - .07, v - .07, .11, h + .14, .02, .12, MULL)
    m.block("metal", w, u + wd - .04, v - .07, .11, h + .14, .02, .12, MULL)
    m.block("metal", w, u + wd / 2 - .04, v, .08, h, .02, .10, MULL)
    m.block("metal", w, u, v + h / 2 - .04, wd, .08, .02, .10, MULL)


def _archwin(m, w, cu, v, wd, hr):
    """Arched window applied on a solid wall (tower top): glass + arch + trim."""
    r = wd / 2
    m.panel("flat", w, cu - r, v, wd, hr, .03, "#3f4a54")
    _disc(m, "flat", w, cu, v + hr, r, .03, "#3f4a54", segs=7)
    m.block("concrete_panel", w, cu - r - .18, v - .10, .18, hr + .10, .03, .11, "#7a5238")
    m.block("concrete_panel", w, cu + r, v - .10, .18, hr + .10, .03, .11, "#7a5238")
    _arcband(m, "concrete_panel", w, cu, v + hr, r, r + .18, 0, math.pi, .03, .11, "#7a5238", segs=6)
    m.block("concrete_panel", w, cu - r - .24, v - .26, wd + .48, .16, .03, .13, "#7a5238")
    m.block("metal_dark", w, cu - r - .06, v + .5, wd + .12, .05, .07, .12, IRON)
    for k in range(4):
        m.panel("metal_dark", w, cu - r + (k + .5) * wd / 4 - .017, v - .05, .034, .95, .11, IRON)


def _courses(m, w, u0, u1, fl, v_g, n1=.07):
    """Stone string courses at the floor lines."""
    for k in range(1, NFloor):
        m.block("concrete_panel", w, u0, v_g + k * fl - .13, u1 - u0, .26, 0, n1, STONE_L)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    fl = (z1 - zg) / NFloor
    vg = zg - z0                                   # ground floor level in wall coords
    wc = P.get("wall_color") or STONE
    oc = P.get("accent") or ORANGE
    rc = P.get("roof_color") or ROOF
    m.cover(b.id)

    r0, r1, r2, r3 = (np.asarray(p, float) for p in ring)
    tdir = (r0 - r3) / np.linalg.norm(r0 - r3)     # along the north facade, westward
    vdir = (r2 - r3) / np.linalg.norm(r2 - r3)     # along the east facade, southward
    ang_t = math.degrees(math.atan2(tdir[1], tdir[0]))
    ang_v = math.degrees(math.atan2(vdir[1], vdir[0]))

    # ================= lod 2: massing only
    if lod == 2:
        m.prism("flat", ring, z0, z1, top=True, color=wc, top_color=rc)
        tpts = [r3 + tdir * t + vdir * v for t, v in
                ((-TOWER_OUT, -TOWER_OUT), (TOWER_T, -TOWER_OUT), (TOWER_T, TOWER_V), (-TOWER_OUT, TOWER_V))]
        m.prism("flat", [tuple(p) for p in tpts], z0, z1 + TOWER_TOP, top=True, color=wc, top_color=rc)
        p_or = r3 + tdir * 10.9 - vdir * .06
        m.box("flat", (p_or[0], p_or[1], (zg + 2.05 + z1) / 2), (7.4, .06, z1 - zg - 2.05), rot=ang_t, color=oc)
        n_w = np.array([-tdir[1], tdir[0]])                  # outward from the west facade
        if n_w[0] > 0: n_w = -n_w
        p_can = (r0 + r1) / 2 + n_w * 1.2
        m.box("flat", (p_can[0], p_can[1], zg + (CANOPY_TOP + CANOPY_BOT) / 2),
              (33.9, 2.4, CANOPY_TOP - CANOPY_BOT), rot=ang_v, color=CANOPY)
        p_sg = r3 + tdir * 13.4 - vdir * .12
        m.box("flat", (p_sg[0], p_sg[1], z1 + 1.55), (12.5, .12, 1.0), rot=ang_t, color=SILVER)
        return

    W = [Wall(ring[i], ring[(i + 1) % 4], z0, z1) for i in range(4)]
    west, south, east, north = W

    # ================= punched-window facades: south (1), east (2)
    for i, (w, n_bay, u_skip) in enumerate(((south, 6, 0.0), (east, 11, 6.0))):
        L, H = w.L, w.H
        step = L / n_bay
        ops = []
        cen = [(k + .5) * step for k in range(n_bay) if (k + .5) * step < L - u_skip]
        for k in range(NFloor):
            for cu in cen:
                ops.append(Opening(cu - .75, vg + k * fl + .95, 1.5, 2.05, .22))
        m.wall("concrete_panel", w, ops, wc)
        if lod == 0:
            for k in range(NFloor):
                for cu in cen:
                    window(m, w, cu - .75, vg + k * fl + .95, 1.5, 2.05, 0, "brown", r, depth=.16)
                    if k >= 1 and r.random() < .82:
                        _juliet(m, w, cu - .75, vg + k * fl + .95, 1.5)
                    if r.random() < .28:
                        m.panel("flat", w, cu - .67, vg + k * fl + 1.03, 1.36, 1.89, .04, "#93a3b1")
        else:
            for k in range(NFloor):
                for cu in cen:
                    m.panel("flat", w, cu - .75, vg + k * fl + .95, 1.5, 2.05, .02, GLASS_D)
        _courses(m, w, 0, L - u_skip if u_skip else L, fl, vg)
        # quoins at the free corner (r2 for east, r1 for south)
        m.block("concrete_panel", w, 0, 0, .62, H, 0, .10, STONE_L)

    # ================= north facade (3): stone + one terracotta field, u from NE corner
    Ln, Hn = north.L, north.H
    F0, F1 = 7.2, 14.6                       # terracotta field extent (tower | field | stone)
    fcols = (9.05, 12.75)                    # glazing column centres inside the field
    bcols = (16.0, 18.8)                     # punched windows on the stone run west of the field
    zb = zg + 2.05                           # top of the stone base under the field
    segs = [(0, F0, z0, z1), (F1, Ln, z0, z1), (F0, F1, z0, zb), (F0, F1, zb, z1)]
    for u0, u1, za, zb2 in segs:
        top = za == zb                                    # orange field carries the glazing
        holes = u0 == F1                                 # stone run carries punched windows
        sw = north.sub(u0, u1, za, zb2)
        ops = []
        if top:
            for k in range(1, NFloor):
                for cu in fcols:
                    ops.append(Opening(cu - u0 - 1.25, zg + k * fl + .5 - za, 2.5, 2.55, .22))
        elif holes:
            for k in range(NFloor):
                for cu in bcols:
                    ops.append(Opening(cu - u0 - .75, zg + k * fl + .95 - za, 1.5, 2.05, .22))
        m.wall("flat" if top else "concrete_panel", sw, ops, oc if top else wc)
    if lod == 0:
        for k in range(1, NFloor):
            for cu in fcols:
                _cwglaze(m, north, cu - 1.25, vg + k * fl + .5, 2.5, 2.55)
        for cu in bcols:
            for k in range(NFloor):
                window(m, north, cu - .75, vg + k * fl + .95, 1.5, 2.05, 0, "brown", r, depth=.16)
                if k >= 1 and r.random() < .82:
                    _juliet(m, north, cu - .75, vg + k * fl + .95, 1.5)
                if r.random() < .28:
                    m.panel("flat", north, cu - .67, vg + k * fl + 1.03, 1.36, 1.89, .04, "#93a3b1")
    else:
        for k in range(1, NFloor):
            for cu in fcols:
                m.panel("flat", north, cu - 1.25, vg + k * fl + .5, 2.5, 2.55, .04, GLASS_D)
        for cu in bcols:
            for k in range(NFloor):
                m.panel("flat", north, cu - .75, vg + k * fl + .95, 1.5, 2.05, .02, GLASS_D)
    _courses(m, north, F1, Ln, fl, vg, n1=.10)
    _courses(m, north, F0, F1, fl, vg, n1=.12)            # string courses crossing the field
    m.block("concrete_panel", north, F0, zb - z0 - .30, F1 - F0, .30, 0, .12, STONE_L)
    m.block("concrete_panel", north, Ln - .62, 0, .62, Hn, 0, .10, STONE_L)   # quoin at NW corner

    # ================= NE corner tower
    tpts = [r3 + tdir * t + vdir * v for t, v in
            ((-TOWER_OUT, -TOWER_OUT), (TOWER_T, -TOWER_OUT), (TOWER_T, TOWER_V), (-TOWER_OUT, TOWER_V))]
    zt = z1 + TOWER_TOP
    fn = Wall(tpts[0], tpts[1], z0, zt)             # north face (out = -vdir)
    fe = Wall(tpts[2], tpts[3], z0, zt)             # south face of the bay (out = +vdir)
    fE = Wall(tpts[3], tpts[0], z0, zt)             # east face  (out = +tdir)
    fw = Wall(tpts[1], tpts[2], z0, zt)             # west face of the tower bay
    for w, u0, u1 in ((fn, 0, fn.L), (fe, 0, fe.L), (fE, 0, fE.L), (fw, 0, fw.L)):
        ops = []
        for k in range(1, 7):
            for cu in ((u0 + u1) * .30, (u0 + u1) * .70) if w not in (fw, fE) else ((u0 + u1) * .5,):
                ops.append(Opening(cu - .65, vg + k * fl + 1.0, 1.3, 1.9, .20))
        m.wall("concrete_panel", w, ops, wc)
        if lod == 0:
            for k in range(1, 7):
                for cu in ((u0 + u1) * .30, (u0 + u1) * .70) if w not in (fw, fE) else ((u0 + u1) * .5,):
                    window(m, w, cu - .65, vg + k * fl + 1.0, 1.3, 1.9, 0, "brown", r, depth=.16)
                    if r.random() < .8:
                        _juliet(m, w, cu - .65, vg + k * fl + 1.0, 1.3)
        else:
            for k in range(1, 7):
                for cu in ((u0 + u1) * .30, (u0 + u1) * .70) if w not in (fw, fE) else ((u0 + u1) * .5,):
                    m.panel("flat", w, cu - .65, vg + k * fl + 1.0, 1.3, 1.9, .02, GLASS_D)
        _courses(m, w, 0, w.L, fl, vg, n1=.08)
        m.block("concrete_panel", w, 0, 0, .55, zt - z0, 0, .09, STONE_L)     # corner quoin
    if lod == 0:
        _archwin(m, fn, fn.L * .30, z1 - z0 + .10, 1.5, 1.05)        # arched top windows
        _archwin(m, fn, fn.L * .70, z1 - z0 + .10, 1.5, 1.05)
        _archwin(m, fe, fe.L * .35, z1 - z0 + .10, 1.5, 1.05)
    # cornice + cap
    cpts = [r3 + tdir * t + vdir * v for t, v in
            ((-TOWER_OUT - .22, -TOWER_OUT - .22), (TOWER_T + .22, -TOWER_OUT - .22),
             (TOWER_T + .22, TOWER_V + .22), (-TOWER_OUT - .22, TOWER_V + .22))]
    m.prism("concrete_panel", [tuple(p) for p in cpts], zt - .55, zt - .10, top=False, color=STONE_L)
    m.polygon("concrete_panel", [tuple(p) for p in tpts], zt - .10, color="#a89f8d")

    # ================= west facade (0): shopfront + canopy + curtain wall + gold band
    Lw, Hw = west.L, west.H
    cw0 = vg + CANOPY_TOP                           # curtain wall base (wall coords)
    # shopfront glass under the canopy: per-bay tint so it is not a black void
    n_mull = int(round(Lw / CW_STEP))
    dsu = Lw / n_mull
    for k in range(n_mull):
        m.panel("flat", west, k * dsu, 0, dsu, CANOPY_BOT + vg, .02,
                _shade(SHOP, 1.0 + (r.random() - .5) * .30))
    m.block("metal_dark", west, 0, vg + 2.55, Lw, .10, .02, .08, "#2c343a")   # transom
    for k in range(n_mull + 1):
        u = min(k * CW_STEP, Lw - .05)
        m.block("metal_dark", west, u - .05, vg, .10, CANOPY_BOT, .02, .10, "#2c343a")
    # entrance doors (centre) + amphitheatre side door
    m.block("metal_dark", west, 16.1, vg, 2.7, 2.9, .03, .14, "#5a666e")
    m.panel("glass", west, 16.3, vg + .05, 1.1, 2.7, .15, "#68757e")
    m.panel("glass", west, 17.5, vg + .05, 1.1, 2.7, .15, "#68757e")
    m.block("door", west, 10.85, vg, 1.15, 2.35, .03, .08, "#33302a")
    # canopy slab + round columns
    m.block("concrete", west, .15, vg + CANOPY_BOT, Lw - .3, CANOPY_TOP - CANOPY_BOT, -.05, 2.45, CANOPY)
    for k in range(7):
        cu = 2.6 + k * 5.2
        p = west.at(cu, 0, 2.05)
        m.tube("concrete", [[p[0], p[1], zg], [p[0], p[1], zg + CANOPY_BOT]], .27, 10, CANOPY)
    # curtain wall: per-pane glass with subtle tint jitter + red mullion grid
    nv = int(round(Lw / CW_STEP))
    nh = int(round((Hw - cw0) / CW_TRANS))
    du, dv = Lw / nv, (Hw - cw0) / nh
    if lod == 0:
        for i in range(nv):
            for j in range(nh):
                col = "#96abbc" if r.random() < .08 else GLASS
                g = .90 + .22 * (j / max(1, nh - 1))       # brighter towards the sky
                m.panel("flat", west, i * du, cw0 + j * dv, du, dv, .02,
                        _shade(col, g * (1.0 + (r.random() - .5) * .08)))
    else:
        m.panel("flat", west, 0, cw0, Lw, Hw - cw0, .02, GLASS)
    for k in range(nv + 1):
        u = min(max(k * du, .10), Lw - .10)
        m.block("metal", west, u - .05, cw0, .10, Hw - cw0, .02, .14, MULL)
    for k in range(nh + 1):
        v = min(max(cw0 + k * dv, cw0 + .08), Hw - .10)
        m.block("metal", west, .10, v - .06, Lw - .2, .12, .02, .14, MULL)
    # gold band with vertical HOTEL letters (north end of the west facade)
    m.block("metal", west, .25, cw0, 2.8, Hw - cw0, 0, .24, GOLD)
    hL = 1.75
    v = Hw - 6.05
    for ch in "HOTEL":
        _word(m, west, 1.65 - .5 * hL / 1.4, v, ch, hL, "metal", LETTER, .26, .36)
        v -= 3.1

    # ================= roof: deck, parapet, coping, bulkhead, vents
    m.polygon("concrete", ring, z1, color=rc)
    parap = ((west, 0, Lw), (north, TOWER_T - .2, Ln), (east, 0, east.L - TOWER_V - .2), (south, 0, south.L))
    for w, u0, u1 in parap:
        m.block("concrete_panel", w, u0, (z1 - z0), u1 - u0, .85, 0, .08, wc)
        m.block("concrete_panel", w, u0 - .03, z1 - z0 + .85, u1 - u0 + .06, .12, 0, .14, COPING)
    c0 = (r0 + r1 + r2 + r3) / 4
    bb = c0 + vdir * 8.4 - tdir * 3.0                # bulkhead against the south parapet
    m.box("concrete", (bb[0], bb[1], z1 + 1.0), (3.2, 2.2, 2.0), rot=ang_t, color="#b0a99a")
    for off in ((-6.0, 8.6), (4.0, 8.8)):            # vents along the south edge, on the deck
        p = c0 + tdir * off[0] + vdir * off[1]
        m.box("concrete", (p[0], p[1], z1 + .35), (1.2, .8, .7), rot=ang_t, color="#a8a294")

    # ================= rooftop name sign + roof-edge railing on the north parapet
    v_s = z1 - z0 + .95
    m.block("metal_dark", north, F0 + .2, z1 - z0 + 1.45, Ln - F0 - .6, .06, .02, .06, "#5a5e62")
    for cu in np.arange(F0 + .4, Ln - .3, .9):
        m.block("metal_dark", north, cu, z1 - z0 + .97, .05, .50, .02, .07, "#5a5e62")
    if lod == 0:
        _word(m, north, 7.6, v_s, "ARENA SERDICA", 1.3, "metal", SILVER, .10, .18)
        for cu in (8.2, 11.7, 15.2, 18.7):
            m.block("metal_dark", north, cu, z1 - z0 + .93, .08, .16, .06, .12, "#5a5e62")
    else:
        m.block("metal", north, 7.6, v_s, 12.0, 1.25, .10, .16, SILVER)