"""Посолство на Либия — the Embassy of Libya, бул. Андрей Сахаров 48 (Mladost-2).

No survey photo of this embassy exists in the dataset, so the model follows the
map record (a 548 m² two-storey diplomatic villa, 7.5 m to the eaves, flat roof,
rotated cloverleaf plan of 14 edges) and what the neighbouring embassies on this
boulevard look like (Cambodia w166109689, Cuba w166203601):

  * pale sun-faded cream plaster, two storeys in 7.5 m; the site falls ~1.1 m
    towards the boulevard, so a stone plinth shows at the base and the entrance
    gets a flight of steps down to the garden;
  * the entrance is on the long south-east face (edge 10, the main edge, toward
    бул. Андрей Сахаров): a 3.7 m portal with dark-green double leaves and glazed
    sidelights, stone piers, a concrete canopy on two columns, steps, four
    bollards and two flag poles (Bulgaria and Libya);
  * the name "ПОСОЛСТВО НА ЛИБИЯ" in dark-green stroke letters on a pale band
    above the canopy;
  * white-framed windows with sills on both floors, security grilles on most
    ground-floor windows (it is an embassy); a stringcourse between the floors,
    a cornice under a 0.45 m parapet with concrete coping;
  * the rear (north-west) is plain: service door, AC units, downpipes;
  * flat bitumen roof with vents and one AC box towards the rear.

Params: wall_color, accent (letters), roof_color."""
import math
from ks import Wall, Opening, ground
from arch.utility import _ccw, walls
from parts.windows import window
from parts import clutter
from shapely.geometry import Polygon, Point

WALL = "#d9d2be"        # pale sun-faded cream plaster
WALL_D = "#bcb49e"      # shaded plaster / reveals
TRIM = "#eae4d3"        # stringcourse, cornice, sign band
PLINTH = "#a49b85"      # stone base and portal piers
DOOR = "#31503f"        # dark-green entrance leaves
LETTER = "#2c4a3b"      # dark-green name letters
ROOF = "#71746f"        # grey bitumen flat roof
COPING = "#b8b3a5"      # concrete coping and canopy
STONE = "#b3ad9e"       # steps, threshold
BAR = "#54565a"         # security grilles
FRAME = "#3a3d40"       # door frames
GLASS = "#5f7280"
GLASS_D = "#46545f"
TEXT = "ПОСОЛСТВО НА ЛИБИЯ"
BG_BANDS = ((.68, .98, "#e8e6e0"), (.38, .68, "#1d8a5a"), (.08, .38, "#c8102e"))
LY_BANDS = ((.76, .98, "#c8102e"), (.30, .76, "#26262a"), (.08, .30, "#1d8a5a"))
LY_DISCS = ((.88, .53, .13, .01, "#e8e6e0"), (.93, .53, .10, .03, "#26262a"),
            (1.08, .53, .04, .03, "#e8e6e0"))

PAR = .45               # parapet above the eaves

# ---------------------------------------------------- stroke lettering (own subset of the Cyrillic caps)
GLYPHS = {
    "П": [[(0, 0), (0, .93)], [(0, .93), (.62, .93)], [(.62, .93), (.62, 0)]],
    "О": [[(.33 * (1 - math.cos(a)), .465 + .465 * math.sin(a))
           for a in [2 * math.pi * k / 8 for k in range(9)]]],
    "С": [[(.35 + .35 * math.cos(a), .465 + .465 * math.sin(a))
           for a in [.95 + (2 * math.pi - 1.9) * k / 8 for k in range(9)]]],
    "Л": [[(.05, 0), (.15, .93)], [(.15, .93), (.62, .93)], [(.62, .93), (.62, 0)],
          [(.62, 0), (.44, 0)], [(.05, 0), (-.05, 0)]],
    "Т": [[(0, .93), (.62, .93)], [(.31, .93), (.31, 0)]],
    "В": [[(0, 0), (0, .93)],
          [(0, .93), (.42, .93), (.55, .8), (.55, .68), (.42, .57), (0, .57)],
          [(0, .5), (.46, .5), (.6, .35), (.6, .15), (.45, 0), (0, 0)]],
    "Н": [[(0, 0), (0, .93)], [(.6, 0), (.6, .93)], [(0, .47), (.6, .47)]],
    "А": [[(0, 0), (.33, .93), (.66, 0)], [(.16, .3), (.5, .3)]],
    "И": [[(0, 0), (0, .93)], [(0, 0), (.6, .93)], [(.6, .93), (.6, 0)]],
    "Б": [[(0, 0), (0, .93)], [(0, .93), (.5, .93)],
          [(0, .56), (.4, .56), (.52, .31), (.4, .04), (0, .04)]],
    "Я": [[(.58, .93), (.58, 0)],
          [(.58, .93), (.22, .93), (.06, .78), (.06, .68), (.22, .55), (.58, .55)],
          [(.5, .55), (.05, 0)]],
}
ADV = {"П": .68, "О": .72, "С": .66, "Л": .7, "Т": .62, "В": .68,
       "Н": .66, "А": .72, "И": .66, "Б": .64, "Я": .68, " ": .36}


def _text_width(s, h):
    return sum(ADV.get(c, .7) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        for pl in GLYPHS.get(ch, []):
            for a, b in zip(pl, pl[1:]):
                _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h),
                        .13 * h, n, color)
        x += ADV.get(ch, .7) * h


def _disc(m, mat, w, cu, cv, rad, n, color, segs=8):
    pts = [w.at(cu, cv, n)] + [w.at(cu + rad * math.cos(2 * math.pi * k / segs),
                                            cv + rad * math.sin(2 * math.pi * k / segs), n)
                               for k in range(segs + 1)]
    m.tri(mat, [q for k in range(segs) for q in (pts[0], pts[k + 1], pts[k + 2])], color=color)


def _hedge(m, w, u0, u1, r, hgt=.82, dep=.62):
    """A low, uneven hedge row hugging the wall, its top following the sloping ground."""
    n = max(1, round((u1 - u0) / .95))
    for j in range(n):
        aw = (u1 - u0) / n
        a0 = u0 + j * aw
        gz = ground(*w.at(a0 + aw / 2, 0, dep / 2)[:2])
        top = gz - w.z0 + hgt * (.88 + .22 * r.random())
        col = r.choice(["#6d7b56", "#75825c", "#687752", "#7b8663"])
        m.block("grass", w, a0 - .04, 0, aw + .08, top, .12, dep, col)


def _apron(m, w, u0, u1, n0, n1):
    """A paved apron in front of the entrance: a fine grid draped on the ground (the yard
    patches around it drape finely too, so a 4-corner slab would sink into their bulges),
    with a low kerb on the three outer sides."""
    nu, nv = 10, 6
    du, dn = (u1 - u0) / nu, (n1 - n0) / nv
    for i in range(nu):
        for j in range(nv):
            ua, ub = u0 + i * du, u0 + (i + 1) * du
            na, nb = n0 + j * dn, n0 + (j + 1) * dn
            a, b, c, d = w.at(ua, 0, na), w.at(ua, 0, nb), w.at(ub, 0, nb), w.at(ub, 0, na)
            m.quad("paving", (a[0], a[1], ground(a[0], a[1]) + .12), (b[0], b[1], ground(b[0], b[1]) + .12),
                   (c[0], c[1], ground(c[0], c[1]) + .12), (d[0], d[1], ground(d[0], d[1]) + .12),
                   "#b3aa99")
    ring = [w.at(u0, 0, n0)[:2], w.at(u0, 0, n1)[:2], w.at(u1, 0, n1)[:2], w.at(u1, 0, n0)[:2]]
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .17), (-.05, .17)], ring, closed=False,
            z=lambda xs, ys: ground(xs, ys), caps=True)


def _grille(m, w, u, v, wd, h, bars=6):
    """Security grille in front of a window (embassy): vertical bars + one rail."""
    for k in range(bars):
        m.block("metal_dark", w, u + (k + .5) * wd / bars - .015, v - .03, .03, h + .06, .05, .09, BAR)
    m.block("metal_dark", w, u - .04, v + h * .52, wd + .08, .045, .05, .09, BAR)


def _plinth(m, w, v0, gaps=()):
    """Stone plinth band from the wall base up, interrupted at the gaps."""
    xs = sorted({0.0, w.L} | {max(0., min(g, w.L)) for gp in gaps for g in gp})
    for a, b in zip(xs, xs[1:]):
        if b - a < .1 or any(g0 < (a + b) / 2 < g1 for g0, g1 in gaps):
            continue
        m.block("stone", w, a, 0, b - a, v0 + .45, 0, .05, PLINTH)


def _flagpole(m, w, u, n_off, hgt, z0, bands, discs, lod):
    """A flag pole standing in front of the wall, with its flag flying along the wall."""
    p = w.at(u, 0, n_off)
    zt = z0 + hgt
    m.tube("metal", [(p[0], p[1], z0), (p[0], p[1], zt)], .055, 6, "#9b978d")
    zb = ground(p[0], p[1]) + .10                                # concrete base on the apron
    m.revolve("concrete", [(0, 0), (.17, 0), (.17, .12), (.12, .17), (0, .17)],
              (p[0], p[1], zb), sides=10, color="#b9b3a4")
    if lod == 0:
        m.revolve("metal", [(0, 0), (.05, .01), (.062, .06), (.04, .11), (0, .13)],
                  (p[0], p[1], zt), sides=6, color="#b8b4a8")
    E = w.d
    wf = Wall((p[0], p[1]), (p[0] + E[0] * 1.8, p[1] + E[1] * 1.8), zt - 1.0, zt + .08)
    for (v0, v1, col) in bands:
        m.quad("fabric", wf.at(.06, v1, 0), wf.at(1.72, v1 - .05, 0),
               wf.at(1.72, v0 - .05, 0), wf.at(.06, v0, 0), col)
    if lod == 0:
        for (cu, cv, rad, nn, col) in discs:
            _disc(m, "fabric", wf, cu, cv, rad, nn, col)


# ---------------------------------------------------- building
def build(b, m, lod, r, P):
    R = _ccw([tuple(p[:2]) for p in b.ring])
    z0, zg, z1 = b.z0, b.zg, b.z1
    wc = P.get("wall_color") or WALL
    lc = P.get("accent") or LETTER
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0                     # ground-floor level above the wall bottom (~1.45)
    H = z1 - z0                      # wall height (~8.95)

    if lod == 2:
        m.prism("flat", R, z0, z1, color=wc, top_mat="flat", top_color=rc)
        m.cover(b.id)
        return

    ws = walls(R, [], z0, z1)
    # the entrance wall: the main edge (long, free, near the road); else the longest wall
    me = b.main_edge()
    fi = me["i"] if me and me.get("i", 99) < len(ws) else None
    front = ws[fi][1] if fi is not None else max((w for _e, w in ws), key=lambda w: w.L)
    # the service wall: the longest north-west-facing free wall
    cand = [(i, w) for i, (_e, w) in enumerate(ws) if w is not front and w.n[1] > .3 and w.n[0] < -.3 and w.L > 8]
    si, swall = max(cand, key=lambda t: t[1].L) if cand else (None, None)
    door_u = swall.L - 3.2 if swall is not None else None

    GF_V, GF_W, GF_H = v0 + .85, 1.5, 2.0       # ground-floor windows
    F1_V, F1_W, F1_H = v0 + 4.45, 1.4, 1.85     # first-floor windows
    STR0, STR1 = v0 + 3.55, v0 + 3.72           # stringcourse
    CO0, CO1 = v0 + 7.06, v0 + 7.22             # cornice
    BD0, BD1 = v0 + 3.42, v0 + 4.28             # name band (front only)

    # ================= the walls =================
    for i, (_e, w) in enumerate(ws):
        if w.L < .4:
            continue
        L = w.L
        is_front = w is front
        svc = i == si
        ops, wins = [], []
        uc = L / 2
        if is_front:
            ops.append(Opening(uc - 1.85, v0, 3.7, 2.6, .2))               # portal
            for a0, a1 in ((.6, uc - 2.45), (uc + 2.45, L - .6)):          # GF windows beside the portal
                nb = max(1, round((a1 - a0) / 3.2)); s = (a1 - a0) / nb
                for j in range(nb):
                    u = a0 + (j + .5) * s - GF_W / 2
                    ops.append(Opening(u, GF_V, GF_W, GF_H, .16))
                    wins.append((u, GF_V, GF_W, GF_H))
            nb = max(1, round(L / 3.4)); s = L / nb                          # first floor
            for j in range(nb):
                u = (j + .5) * s - F1_W / 2
                ops.append(Opening(u, F1_V, F1_W, F1_H, .16))
                wins.append((u, F1_V, F1_W, F1_H))
        else:
            nb = max(1, round(L / 3.2)); s = L / nb
            for j in range(nb):                                              # GF windows
                u = (j + .5) * s - GF_W / 2
                if svc and u < door_u + 1.4 and u + GF_W > door_u - .3:
                    continue                                                 # keep clear of the service door
                ops.append(Opening(u, GF_V, GF_W, GF_H, .16))
                wins.append((u, GF_V, GF_W, GF_H))
            nb = max(1, round(L / 3.4)); s = L / nb
            for j in range(nb):                                              # first-floor windows
                u = (j + .5) * s - F1_W / 2
                ops.append(Opening(u, F1_V, F1_W, F1_H, .16))
                wins.append((u, F1_V, F1_W, F1_H))
            if svc and L > 8:
                ops.append(Opening(door_u, v0 + .02, 1.1, 2.15, .15))
        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else (), wc,
               reveal_color=WALL_D)

        if lod:
            for (u, vv, ww, hh) in wins:
                m.panel("glass", w, u, vv, ww, hh, .02, GLASS)
            if is_front:
                m.panel("door", w, uc - 1.85, v0, 3.7, 2.6, .02, DOOR)
            if svc and L > 8:
                m.panel("door", w, door_u, v0 + .02, 1.1, 2.15, .02, "#4a5a50")
            continue

        # ---- lod 0: fill the openings
        for (u, vv, ww, hh) in wins:
            window(m, w, u, vv, ww, hh, 0, style=r.choice(["white"] * 7 + ["brown"]), r=r,
                   sill=True, blind=r.choice([None, None, None, .35]))
            if (vv < v0 + 3 and r.random() < .6) or (vv > v0 + 3 and r.random() < .25):
                _grille(m, w, u, vv, ww, hh)
        if svc and L > 8:
            m.panel("door", w, door_u + .04, v0 + .04, 1.02, 2.07, -.12, "#4a5a50")
            m.block("metal_dark", w, door_u - .06, v0 + .02, .1, 2.25, 0, .05, FRAME)
            m.block("metal_dark", w, door_u + 1.06, v0 + .02, .1, 2.25, 0, .05, FRAME)
            m.block("metal_dark", w, door_u - .06, v0 + 2.17, 1.22, .1, 0, .05, FRAME)

        # ---- plinth, stringcourse, cornice
        if L >= 1.2:
            gaps = [(uc - 2.35, uc + 2.35)] if is_front else ([(door_u - .15, door_u + 1.25)] if svc and L > 8 else [])
            _plinth(m, w, v0, gaps)
            if not is_front:
                m.block("plaster", w, 0, STR0, L, STR1 - STR0, 0, .07, TRIM)
            m.block("concrete", w, 0, CO0, L, CO1 - CO0, 0, .09, TRIM)
            # a slightly repainted panel between two first-floor windows
            if L > 6 and r.random() < .55:
                nbb = max(1, round(L / 3.4)); sp = L / nbb
                cand = [(j + 1) * sp for j in range(nbb - 1) if sp - F1_W > 1.15]
                if cand:
                    c = r.choice(cand); hw = min(.7, (sp - F1_W) / 2 - .12)
                    clutter.patch(m, w, c - hw, c + hw, v0 + (4.42 if is_front else 3.95), v0 + 6.95,
                                  r.choice(["#d1c9b3", "#ddd6c2", "#cfc7b1"]))

    # ================= the entrance (front wall) =================
    w = front
    L = w.L
    uc = L / 2
    m.block("plaster" if lod == 0 else "flat", w, 0, BD0, L, BD1 - BD0, 0, .06, TRIM)
    th = .52
    sign_text(m, w, (L - _text_width(TEXT, th)) / 2, BD0 + (BD1 - BD0 - th) / 2, th, TEXT, lc,
              .08 if lod == 0 else .07)
    if lod == 0:
        # stone piers, canopy on two columns
        m.block("stone", w, uc - 2.35, 0, .5, v0 + 2.98, 0, .18, PLINTH)
        m.block("stone", w, uc + 1.85, 0, .5, v0 + 2.98, 0, .18, PLINTH)
        m.block("concrete", w, uc - 2.6, v0 + 2.98, 5.2, .22, 0, 1.35, COPING)
        zt = z0 + v0 + 2.98
        for sg in (-1, 1):
            p = w.at(uc + sg * 2.05, 0, 1.1)
            gz = ground(p[0], p[1])
            m.box("concrete", (p[0], p[1], (gz + zt) / 2), (.16, .16, zt - gz), w.angle, "#c9c3b2")
        # the door group inside the 3.7 m portal
        m.block("metal_dark", w, uc - 1.85, v0, .1, 2.6, -.16, -.04, FRAME)
        m.block("metal_dark", w, uc + 1.75, v0, .1, 2.6, -.16, -.04, FRAME)
        m.block("metal_dark", w, uc - 1.85, v0 + 2.5, 3.7, .1, -.16, -.04, FRAME)
        for sg in (-1, 1):
            m.block("metal_dark", w, uc + sg * 1.12 - .04, v0, .08, 2.6, -.16, -.04, FRAME)
        for (a, bb) in ((uc - 1.10, uc - .02), (uc + .02, uc + 1.10)):
            m.panel("door", w, a, v0 + .02, bb - a, 1.38, -.12, DOOR)
            m.panel("glass", w, a + .06, v0 + 1.46, bb - a - .12, .76, -.12, GLASS_D)
            m.block("pvc", w, a, v0 + 1.40, bb - a, .06, -.14, -.10, DOOR)
            m.block("pvc", w, a, v0 + 2.20, bb - a, .06, -.14, -.10, DOOR)
            m.block("metal", w, a + .2, v0 + .98, bb - a - .4, .05, -.16, -.10, "#8f9498")
        m.panel("glass", w, uc - 1.08, v0 + 2.28, 2.16, .2, -.12, GLASS_D)
        for sg in (-1, 1):
            m.panel("glass", w, uc + sg * 1.44 - .29, v0 + .05, .58, 2.42, -.12, GLASS)
        m.block("stone", w, uc - 1.85, v0 - .02, 3.7, .05, -.02, .15, STONE)
        # steps down to the falling ground
        g1 = ground(*w.at(uc - 1.2, 0, 1.9)[:2]); g2 = ground(*w.at(uc + 1.2, 0, 1.9)[:2])
        drop = v0 - ((g1 + g2) / 2 - z0) + .06
        ns = max(2, math.ceil(drop / .17))
        for k in range(ns):
            top = v0 - drop * k / ns
            m.block("concrete", w, uc - 1.6, top - drop / ns, 3.2, drop / ns,
                    .05 + .3 * k, .05 + .3 * (k + 1), STONE)
        # bollards at the outer edge of the forecourt, entrance hedges and the paved apron
        for su in (-5.4, -3.6, 3.6, 5.4):
            p = w.at(uc + su, 0, 5.9)
            gz = ground(p[0], p[1])
            m.tube("metal_dark", [(p[0], p[1], gz - .1), (p[0], p[1], gz + .8)], .06, 6, "#63665f")
        _hedge(m, w, uc - 6.6, uc - 2.9, r)
        _hedge(m, w, uc + 2.9, uc + 6.6, r)
        _apron(m, w, uc - 3.9, uc + 3.9, .75, 5.6)
        # brass name plaques on the portal piers
        for sg in (-1, 1):
            m.block("metal", w, uc + sg * 2.1 - .16, v0 + 1.35, .32, .44, .18, .21, "#a08c5e")
        clutter.wall_lamp(m, w, uc - 2.1, v0 + 2.3, r=r)
        clutter.wall_lamp(m, w, uc + 2.1, v0 + 2.3, r=r)
    _flagpole(m, w, uc - 3.4, 3.0, v0 + 8.2, z0, BG_BANDS, (), lod)
    _flagpole(m, w, uc + 3.4, 3.0, v0 + 8.2, z0, LY_BANDS, LY_DISCS, lod)

    # ================= roof =================
    m.polygon("roof_bitumen" if lod == 0 else "flat", R, z1 + .02, color=rc)
    for (_e, w2) in ws:
        if w2.L < .4:
            continue
        if lod == 0:
            m.block("plaster", w2, 0, H, w2.L, PAR, -.28, .02, wc)
            m.block("concrete", w2, -.02, H + PAR, w2.L + .04, .08, -.32, .06, COPING)
        else:
            m.block("flat", w2, 0, H, w2.L, PAR, -.28, .02, wc)
            m.block("flat", w2, -.02, H + PAR, w2.L + .04, .08, -.32, .06, COPING)

    if lod == 0:
        # roof clutter, kept inside the outline
        cx = sum(p[0] for p in R) / len(R); cy = sum(p[1] for p in R) / len(R)
        inner = Polygon(R).buffer(-1.2)
        nv = 0
        for dx, dy in ((-3, -2), (3.2, 2), (-1.5, 3.5), (4.5, -2.5), (-4.8, 1.2), (1, -4)):
            if not inner.contains(Point(cx + dx, cy + dy)):
                continue
            if nv < 2:
                m.revolve("metal", [(.14, 0), (.14, .75), (.2, .8), (.2, .86), (.05, .9)],
                          (cx + dx, cy + dy, z1 + .02), sides=8, color="#8f9498")
                nv += 1
            else:
                m.box("metal", (cx + dx, cy + dy, z1 + .45), (1.7, 1.2, .85), 20, "#93958f")
                break
        # downpipes on the rear and side walls
        for wi, uu in ((2, .18), (3, None), (5, .18), (7, None)):
            w2 = ws[wi][1]
            clutter.downpipe(m, w2, w2.L - .18 if uu is None else uu, 0, H + .3, lod=0)
        # AC units on the service wall and one side wall
        if swall is not None and swall.L > 8:
            clutter.ac_unit(m, swall, 2.4, v0 + 3.75, r=r)
            clutter.ac_unit(m, swall, 11.8, v0 + 3.75, r=r)
        w4 = ws[4][1]
        if w4.L > 3:
            clutter.ac_unit(m, w4, .9, v0 + 3.72, r=r)
        # satellite dishes high on the rear walls, between the first-floor bays
        for wi, fr in ((si, .2), (si, .8), (3, .34)):
            if wi is None:
                continue
            w2 = ws[wi][1]
            clutter.satellite(m, w2, w2.L * fr, v0 + 6.6, r=r)

    m.cover(b.id)