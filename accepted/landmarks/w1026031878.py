"""Народен театър "Иван Вазов" - the National Theatre, Sofia (Дякон Игнатий 5).

Fellner & Helmer's neo-Renaissance theatre (1904-1907): red brick facade with
white stucco ornament and gilding. The data gives 7 volumes: the 24.2 m wide
front (foyer) block facing the square at the SW, the 28.6 x 19.6 m auditorium
behind it, two long side wings stepping off to the NW and SE and two small
annexes. The front carries the famous portico: six white Corinthian columns on
a podium with steps, an entablature with the dark letters "НАРОДЕН ТЕАТЪР ·
ИВАН ВАЗОВ ·", a pediment with gilded relief, and the dark auditorium roof rising behind it.
Two square towers flank the portico, each crowned by a green dome with a bronze
quadriga on top. The auditorium gets a dark hipped roof; the wings are lower
red blocks with white cornices and regular window rows.

Params: wall_color, accent (trim), roof_color."""
import math
from ks import Wall, Opening

RED = "#ab554b"           # terracotta-red brick facade
TRIM = "#ece6d6"          # white stucco: columns, pilasters, cornices, pediment
PLINTH = "#b9b2a4"        # grey stone podium / plinth
ROOF = "#4c514d"          # dark grey-green roof
DOME = "#6fa38d"          # verdigris tower domes
GLASS = "#5a6a76"         # window glass, reflects the sky
GLASS2 = "#6b7d8c"        # lighter panes: not every window reflects alike
GLASS3 = "#4b5860"        # darker panes
DARK = "#2f2b27"          # openings, belfry
DOOR = "#43332a"
GOLD = "#c9a23c"          # gilded pediment relief, wreaths
BRONZE = "#4d463c"        # quadriga statues
INK = "#3a352c"           # sign letters
STEP = "#b3ac9e"

FW = 24.2                 # front facade width, m
D1 = (0.7765, -0.6302)    # along the facade (ring[4] -> ring[5])
DD = (0.6302, 0.7765)     # into the lot (NE)
COL_U = [FW * (k + .5) / 6 for k in range(6)]
WIN_U = [FW / 3 * (k + .5) for k in range(3)]     # 4.03, 12.1, 20.17 ... central bays
CEN_U = [FW * .335, FW * .5, FW * .665]           # three central bay centres
H_WING, H_MAIN, H_TOW = 11.6, 18.3, 17.8   # wing cornice, attic-story top, tower shaft top
RIDGE = 21.5                               # ridge of the central dark hip roof
AUD_H, AUD_ROOF = 17.8, 20.6               # auditorium wall top, its roof ridge


# ------------------------------------------------------------- block letters
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "З": [(.7, 6, 4.5, 7), (3.5, 5, 4.5, 6.4), (.7, 3.2, 4.5, 4.2), (3.5, .6, 4.5, 3.6), (.7, 0, 4.5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Ъ": [(0, 0, 1, 7), (1, 5.2, 4.4, 6.2), (3.4, 2.8, 4.4, 6.2), (1, 2.8, 4.4, 3.8)],
    "·": [(2.1, 3, 3.3, 4.2)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _glass(cu, cv):
    """Position-keyed glass tone so neighbouring panes glint differently (same across lods)."""
    return (GLASS, GLASS2, GLASS, GLASS3, GLASS, GLASS2)[(int(cu * 7) + int(cv * 5)) % 6]


def sign_width(s, h):
    return sum(3.0 if c == " " else 2.6 if c == "." else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.12):
    """Block Cyrillic letters, flat, on a wall at offset n. u, v = lower-left of the text."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                         (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                else:
                    q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                if len(q) == 3:
                    m.tri("plastic", [w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n)], None, color)
                else:
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n),
                           w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.0 if ch == " " else 2.6 if ch == "." else ADV)
    return x - u


def _disc(m, mat, w, cu, cv, rad, n, color, segs=10, a0=0.0, a1=2 * math.pi):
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


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    rc = P.get("roof_color") or ROOF
    wc = P.get("wall_color") or RED
    tr = P.get("accent") or TRIM
    m.cover(b.id)

    O = ring[4]                                    # front facade start (frozen data)
    def W(u, d):
        return (O[0] + u * D1[0] + d * DD[0], O[1] + u * D1[1] + d * DD[1])
    parts = {p["id"]: [tuple(q[:2]) for q in p["ring"]] for p in (b.parts or [])}
    front = parts.get("w157756025") or [W(0, 0), W(FW, 0), W(FW, 13.6), W(0, 13.6)]
    aud = parts.get("w157756028")
    if aud:                                       # pull 6 cm off the shared walls: no flicker
        au = []
        for p in aud:
            u = (p[0] - O[0]) * D1[0] + (p[1] - O[1]) * D1[1]
            d = (p[0] - O[0]) * DD[0] + (p[1] - O[1]) * DD[1]
            au.append(W(u + (.06 if u < -1 else 0), d + (-.06 if d > 30 else 0)))
        aud = au
    others = {k: v for k, v in parts.items() if k not in ("w157756025", "w157756028")}

    def _area(rg):
        return abs(sum(rg[i][0] * rg[(i + 1) % len(rg)][1] - rg[(i + 1) % len(rg)][0] * rg[i][1]
                       for i in range(len(rg)))) / 2

    def _top_h(rg):                          # stage house tall, gate pavilions low
        return H_WING if len(rg) > 6 else (17.5 if _area(rg) > 150 else 7.5)

    # ------------------------------------------------ far away: massing only
    if lod == 2:
        tops = [(front, H_MAIN)] + ([(aud, AUD_H)] if aud else []) \
            + [(rg, _top_h(rg)) for rg in others.values()]
        for rg, h in tops:
            m.prism("flat", rg, z0, zg + h, color=wc, top_mat="flat", top_color=rc)
        fctr = (sum(p[0] for p in front) / 4, sum(p[1] for p in front) / 4)
        fr = [(fctr[0] + (p[0] - fctr[0]) * .42, fctr[1] + (p[1] - fctr[1]) * .42) for p in front]
        for i in range(4):                                        # dark hip over the foyer
            m.quad("flat", (*front[i], zg + H_MAIN), (*front[(i + 1) % 4], zg + H_MAIN),
                   (*fr[(i + 1) % 4], zg + RIDGE), (*fr[i], zg + RIDGE), rc)
        for u0 in (0.0, FW - 5.9):
            m.prism("flat", [W(u0, -.2), W(u0 + 5.9, -.2), W(u0 + 5.9, 6.6), W(u0, 6.6)],
                    z0, z1 - .5, color=wc, top_mat="flat", top_color=rc)
            cx = W(u0 + 2.95, 3.15)
            m.revolve("flat", [(2.2, 0), (1.3, 1.5), (.03, 2.3)], (*cx, z1 - .3), sides=6, color=DOME)
        return

    # ------------------------------------------------ side wings and annexes
    for rg in others.values():
        top = zg + _top_h(rg)
        m.prism("brick", rg, z0, top, color=wc, top_mat="flat", top_color=rc)
        vz = zg - z0                                    # v of street level on these walls
        hw = top - zg
        if hw > 12:
            rows = [(1.7, 2.0), (4.9, 2.6), (8.8, 2.1)]
        elif hw > 9:
            rows = [(1.7, 2.0), (5.0, 2.4)]
        else:
            rows = [(1.5, 1.9), (4.4, 2.0)]
        for i in range(len(rg)):
            w = Wall(rg[i], rg[(i + 1) % len(rg)], z0, top - z0)
            if w.L < 2.4:
                continue
            m.block("plaster", w, 0, top - z0 - .55, w.L, .55, 0, .20, tr)          # cornice
            m.block("plaster", w, 0, vz + .1, w.L, .5, 0, .06, tr)                  # base band
            n = max(1, round(w.L / 4.2))
            if lod == 0 and w.L > 8:                       # break the long bar into bays
                m.block("plaster", w, 0, vz + rows[1][0] - .42, w.L, .22, .02, .12, tr)   # string course
                for k in range(1, n):                      # pale pilasters between the bays
                    m.block("plaster", w, k * w.L / n - .26, vz + .6, .52, top - z0 - vz - 1.15, .02, .14, tr)
            for (dv, dh) in rows:
                v0 = vz + dv
                for k in range(n):
                    cu = (k + .5) * w.L / n
                    gc = _glass(cu, v0 + i)               # every pane glints a little differently
                    if lod == 0:
                        m.block("plaster", w, cu - .86, v0 - .16, 1.72, .14, .02, .14, tr)        # sill
                        m.block("plaster", w, cu - .86, v0, .12, dh, .02, .10, tr)
                        m.block("plaster", w, cu + .74, v0, .12, dh, .02, .10, tr)
                        _disc(m, "glass", w, cu, v0 + dh, .72, .03, gc, segs=6, a0=0, a1=math.pi)
                        _arcband(m, "plaster", w, cu, v0 + dh, .72, .86, 0, math.pi, .02, .10, tr, segs=4)
                    m.panel("glass", w, cu - .72, v0, 1.44, dh, .03, gc)

    # ------------------------------------------------ auditorium block + hip roof
    if aud:
        m.prism("brick", aud, z0, zg + AUD_H, color=wc, top_mat="flat", top_color=rc)
        ctr = (sum(p[0] for p in aud) / len(aud), sum(p[1] for p in aud) / len(aud))
        sh = [(ctr[0] + (p[0] - ctr[0]) * .45, ctr[1] + (p[1] - ctr[1]) * .45) for p in aud]
        for i in range(len(aud)):
            p, q = aud[i], aud[(i + 1) % len(aud)]
            m.quad("roof_metal", (*p, zg + AUD_H), (*q, zg + AUD_H),
                   (*sh[(i + 1) % len(sh)], zg + AUD_ROOF), (*sh[i], zg + AUD_ROOF), rc)
        m.polygon("roof_metal", sh, zg + AUD_ROOF, color=rc)
        for i in range(len(aud)):                       # cornice ring
            w = Wall(aud[i], aud[(i + 1) % len(aud)], zg, zg + AUD_H)
            m.block("plaster", w, 0, AUD_H - .55, w.L, .55, 0, .20, tr)
        # three round windows on the NE-facing wall (toward Slavnitsa)
        for i in range(len(aud)):
            e = (aud[(i + 1) % len(aud)][0] - aud[i][0], aud[(i + 1) % len(aud)][1] - aud[i][1])
            L = math.hypot(*e)
            nx, ny = e[1] / L, -e[0] / L
            if L > 6 and nx * DD[0] + ny * DD[1] > .8:
                w = Wall(aud[i], aud[(i + 1) % len(aud)], zg, zg + 16.8)
                for k in range(3):
                    cu = w.L * (k + .5) / 3
                    _disc(m, "glass", w, cu, 14.6, .85, .04, DARK, segs=10)
                    _arcband(m, "plaster", w, cu, 14.6, .85, 1.05, 0, 2 * math.pi, 0, .10, tr, segs=10)

    # ------------------------------------------------ front block walls
    fb_top = H_MAIN
    wf = Wall(W(0, 0), W(FW, 0), zg, zg + fb_top)
    ops = []
    for cu in CEN_U:
        ops.append(Opening(cu - 1.05, 4.35, 2.1, 6.1, .2))       # arch window (rect + springing)
        ops.append(Opening(cu - 1.0, .85, 2.0, 3.3, .2))         # door
    for cu in (7.35, FW - 7.35):
        ops.append(Opening(cu - .65, 14.5, 1.3, 2.2, .18))       # attic-storey window
    if lod == 0:
        m.wall("brick", wf, ops, wc)
    else:
        m.wall("flat", wf, [], wc)
        for cu in CEN_U:
            m.panel("glass", wf, cu - 1.05, 4.35, 2.1, 5.05, .03, _glass(cu, 4.35))
            m.panel("door", wf, cu - 1.0, .85, 2.0, 3.2, .03, DOOR)
        for cu in (7.35, FW - 7.35):
            m.panel("glass", wf, cu - .65, 14.5, 1.3, 2.2, .03, _glass(cu, 14.5))
    for uu in (0.0, FW):                                         # side walls (touch neighbour)
        w = Wall(W(uu, 0), W(uu, 13.6), zg, zg + fb_top)
        m.wall("flat" if lod == 2 else "brick", w, [], wc)
    # steep dark hip roof over the central block (mansard-like, per the photos)
    fctr = (sum(p[0] for p in front) / 4, sum(p[1] for p in front) / 4)
    fr = [(fctr[0] + (p[0] - fctr[0]) * .42, fctr[1] + (p[1] - fctr[1]) * .42) for p in front]
    for i in range(4):
        p, q = front[i], front[(i + 1) % 4]
        m.quad("roof_metal", (*p, zg + fb_top + .05), (*q, zg + fb_top + .05),
               (*fr[(i + 1) % 4], zg + RIDGE), (*fr[i], zg + RIDGE), rc)
    m.polygon("roof_metal", fr, zg + RIDGE, color=rc)
    if lod == 0:                                   # round dormers on the street slope
        for cu in (8.1, 12.1, 16.1):
            m.block("plaster", Wall(W(cu - .5, .55), W(cu + .5, .55), zg + 19.35, zg + 20.25),
                    0, 0, 1.0, .9, -1.25, 0, tr)                   # dormer hood box
            wd = Wall(W(cu - .6, .55), W(cu + .6, .55), zg + 19.35, zg + 20.35)
            _disc(m, "glass", wd, .6, .5, .32, .05, DARK, segs=8)
            _arcband(m, "plaster", wd, .6, .5, .32, .44, 0, 2 * math.pi, .02, .10, tr, segs=8)

    if lod == 0:
        # window and door surrounds on the facade
        for cu in CEN_U:
            vv = 4.35
            _disc(m, "glass", wf, cu, vv + 5.05, 1.05, -.10, _glass(cu, vv), segs=8, a0=0, a1=math.pi)
            _arcband(m, "plaster", wf, cu, vv + 5.05, 1.05, 1.32, 0, math.pi, .02, .12, tr)
            _arcband(m, "plastic", wf, cu, vv + 5.05, 1.32, 1.44, 0, math.pi, .02, .07, GOLD)
            m.block("glass", wf, cu - 1.05, vv, 2.1, 5.05, -.12, -.06, _glass(cu, vv))
            m.block("plaster", wf, cu - 1.22, vv, .17, 5.2, .02, .12, tr)
            m.block("plaster", wf, cu + 1.05, vv, .17, 5.2, .02, .12, tr)
            m.block("plaster", wf, cu - 1.35, vv - .16, 2.7, .16, .02, .13, tr)     # sill course
            # arched door
            dv = .85
            _disc(m, "glass", wf, cu, dv + 2.55, 1.0, -.09, GLASS, segs=8, a0=0, a1=math.pi)
            m.block("door", wf, cu - 1.0, dv, 2.0, 2.55, -.08, -.03, DOOR)
            m.block("glass", wf, cu - 1.0, dv + 2.55, 2.0, .0, -.08, -.03, GLASS)
            _arcband(m, "plaster", wf, cu, dv + 2.55, 1.0, 1.24, 0, math.pi, .02, .11, tr)
            # juliet balustrade across the window sill
            m.block("plaster", wf, cu - 1.3, vv - .02, 2.6, .5, .02, .30, tr)
            m.block("plaster", wf, cu - 1.42, vv + .48, 2.84, .14, .02, .38, tr)
        # attic storey: base band, pilasters, framed windows
        m.block("plaster", wf, 5.9, 13.75, FW - 11.8, .35, 0, .18, tr)
        for cu in (5.95, FW - 6.55):
            m.block("plaster", wf, cu, 13.55, .6, 4.1, 0, .16, tr)
        for cu in (7.35, FW - 7.35):
            m.block("plaster", wf, cu - .8, 16.72, 1.6, .16, 0, .12, tr)     # lintel
            m.block("plaster", wf, cu - .8, 14.5, .14, 2.2, 0, .10, tr)
            m.block("plaster", wf, cu + .66, 14.5, .14, 2.2, 0, .10, tr)
            m.block("plaster", wf, cu - .9, 14.34, 1.8, .16, 0, .18, tr)     # sill
            m.block("glass", wf, cu - .65, 14.5, 1.3, 2.2, -.10, -.04, _glass(cu, 14.5))
        # main cornice of the facade
        m.block("plaster", wf, 0, fb_top - .62, FW, .62, 0, .30, tr)

    # ------------------------------------------------ portico: podium, columns, entablature
    pod = [W(-.8, -3.0), W(FW + .8, -3.0), W(FW + .8, .35), W(-.8, .35)]
    m.prism("concrete", pod, zg - .2, zg + .85, color=PLINTH, top_mat="concrete", top_color=STEP)
    # steps down to the plaza on the front side (broad 5-step staircase)
    for k in range(5):
        st = [W(-.8, -3.0 - .40 * (k + 1)), W(FW + .8, -3.0 - .40 * (k + 1)),
              W(FW + .8, -3.0 - .40 * k), W(-.8, -3.0 - .40 * k)]
        m.prism("concrete", st, zg - .25, zg + .85 - .17 * (k + 1), color=STEP)
    # six columns
    for cu in COL_U:
        c = W(cu, -1.85)
        m.revolve("plaster", [(.74, 0), (.74, .35), (.6, .55), (.6, 9.6), (.76, 9.9), (.76, 10.25)],
                  (c[0], c[1], zg + .85), sides=12 if lod == 0 else 8, color=tr)
        if lod == 0:
            m.block("plaster", wf, cu - .85, 10.55, 1.7, .55, 1.05, 2.65, tr)   # capital block
    # entablature with the name (spans tower to tower, in front of the columns)
    we = Wall(W(-.8, 0), W(FW + .8, 0), zg + 11.1, zg + 13.5)
    m.block("plaster", we, 0, 0, we.L, 2.0, -.25, 2.75, tr)                    # architrave + frieze
    m.block("plaster", we, 0, 2.0, we.L, .5, -.25, 3.05, tr)                   # cornice overhang
    TXT = "НАРОДЕН ТЕАТЪР · ИВАН ВАЗОВ ·"
    hgt = .78
    u0t = (we.L - sign_width(TXT, hgt)) / 2
    sign_text(m, we, u0t, .62, hgt, TXT, INK, n=2.77)
    if lod == 0:                                       # gilded wreaths flanking the letters
        _disc(m, "plastic", we, u0t - 1.1, 1.0, .42, 2.77, GOLD, segs=8)
        _disc(m, "plastic", we, u0t + sign_width(TXT, hgt) + 1.1, 1.0, .42, 2.77, GOLD, segs=8)

    # ------------------------------------------------ pediment with gilded relief
    p_u0, p_u1, p_v = 5.2, FW - 5.2, 13.5
    apex = 17.4
    # front triangle (tympanum) and the two raking cornices
    a, bb, cp = W(p_u0, -2.95), W(p_u1, -2.95), W(FW / 2, -2.95)
    a2, b2, c2 = W(p_u0, -.5), W(p_u1, -.5), W(FW / 2, -.5)
    za, zb_, zc = zg + p_v, zg + p_v, zg + apex
    m.tri("plaster", [[*a, za], [*bb, zb_], [*cp, zc]], color=tr)
    m.tri("plaster", [[*c2, zc], [*b2, zb_], [*a2, za]], color=tr)
    for (A0, A1, B0, B1, Z0, Z1_) in ((a, cp, a2, c2, za, zc), (cp, bb, c2, b2, zc, zb_)):
        m.quad("plaster", [*A0, Z0], [*A1, Z1_], [*B1, Z1_], [*B0, Z0], tr)   # raking cornice face
        m.quad("plaster", [*A0, Z0 + .01], [*B0, Z0 + .01], [*B1, Z1_ + .45], [*A1, Z1_ + .45], tr)
    m.quad("plaster", [*a, za - .3], [*bb, zb_ - .3], [*bb, zb_ + .1], [*a, za + .1], tr)  # base band
    if lod == 0:
        wt = Wall(W(p_u0, -2.96), W(p_u1, -2.96), zg + p_v, zg + apex + 1.2)
        # gilded relief: central figure + flanking groups
        m.block("plastic", wt, wt.L / 2 - .45, .55, .9, 2.3, .03, .30, GOLD)
        _disc(m, "plastic", wt, wt.L / 2, 3.15, .38, .05, GOLD, segs=8)
        for s in (-1, 1):
            for k, (du, dv, rr) in enumerate(((2.1, .5, .55), (3.4, .8, .45), (4.5, .45, .38))):
                _disc(m, "plastic", wt, wt.L / 2 + s * du, .6 + dv, rr, .04 + .02 * (k % 2), GOLD, segs=8)
            _arcband(m, "plastic", wt, wt.L / 2 + s * 2.8, 1.1, .9, 1.05, 0, math.pi, .03, .12, GOLD, segs=5)

    # ------------------------------------------------ flanking towers
    for u0 in (0.0, FW - 5.9):
        u1 = u0 + 5.9
        tg = [W(u0 + .15, -.2), W(u1 - .15, -.2), W(u1 - .15, 6.6), W(u0 + .15, 6.6)]
        m.prism("brick", tg, zg, zg + H_TOW, color=wc, top_mat="flat", top_color=rc)
        up = [W(u0 + .7, .3), W(u1 - .7, .3), W(u1 - .7, 6.0), W(u0 + .7, 6.0)]
        m.prism("brick", up, zg + H_TOW, z1 - .5, color=wc, top_mat="flat", top_color=rc)
        hbel = (z1 - .5) - (zg + H_TOW)                    # belfry storey height (~3.6 m)
        for i in range(4):
            w = Wall(tg[i], tg[(i + 1) % 4], zg, zg + H_TOW)
            wu = Wall(up[i], up[(i + 1) % 4], zg + H_TOW, z1 - zg - .5)
            if lod == 0:
                m.block("plaster", w, 0, H_TOW - .6, w.L, .6, 0, .22, tr)
                m.block("plaster", w, 0, .4, w.L, .45, 0, .08, tr)
                if w.L > 3:
                    for cu in (w.L * .35, w.L * .65):
                        m.block("metal_dark", w, cu - .45, 9.2, .9, 2.0, .02, .05, DARK)
                        _disc(m, "metal_dark", w, cu, 11.2, .45, .05, DARK, segs=6, a0=0, a1=math.pi)
                        m.block("plaster", w, cu - .6, 8.95, 1.2, .16, 0, .1, tr)
                if wu.L > 3:                                # tall belfry arches with white piers
                    for cu in (wu.L * .28, wu.L * .72):
                        m.block("metal_dark", wu, cu - .55, .4, 1.1, 2.2, .02, .05, DARK)
                        _disc(m, "metal_dark", wu, cu, 2.6, .55, .05, DARK, segs=6, a0=0, a1=math.pi)
                        _arcband(m, "plaster", wu, cu, 2.6, .55, .74, 0, math.pi, .02, .12, tr, segs=5)
                        m.block("plaster", wu, cu - .72, .24, 1.44, .18, .02, .14, tr)   # sill course
                    for cu in (.0, wu.L * .5 - .22, wu.L - .44):     # white piers between the arches
                        m.block("plaster", wu, cu, 0, .44, hbel, .02, .16, tr)
            elif lod == 1 and w.L > 3:
                m.panel("glass", w, w.L * .5 - .9, 9.2, 1.8, 2.4, .03, GLASS)
        # cornice ring at the tower top
        for i in range(4):
            w = Wall(up[i], up[(i + 1) % 4], z1 - .95, z1 - .5)
            m.block("plaster", w, -.1, 0, w.L + .2, .45, 0, .3, tr)
        cc = W((u0 + u1) / 2, 3.15)
        m.revolve("plaster", [(2.6, 0), (2.6, .55)], (*cc, z1 - .5), sides=12 if lod == 0 else 8, color=tr)
        m.revolve("roof_metal", [(2.5, 0), (2.5, .5), (2.35, 1.1), (1.95, 1.8), (1.3, 2.45), (.5, 2.85), (.03, 3.0)],
                  (*cc, z1), sides=12 if lod == 0 else 8, color=DOME)
        if lod == 0:                                       # bronze quadriga on the dome
            zq = z1 + 3.0
            uc, dc = (u0 + u1) / 2, 3.15
            # chariot: solid mass at the rear (into the lot), Apollo with a tall standard
            m.block("metal_dark", Wall(W(uc - .55, dc + .7), W(uc + .55, dc + .7), zq, zq + .8),
                    0, 0, 1.1, .8, -.5, .5, BRONZE)
            m.tube("metal_dark", [[*W(uc, dc + .7), zq + .8], [*W(uc, dc + .7), zq + 2.3]], .09, 6, BRONZE)
            m.tube("metal_dark", [[*W(uc - .35, dc + .7), zq + 2.2], [*W(uc + .35, dc + .7), zq + 2.2]],
                   .05, 5, BRONZE)
            # four horses, thick and abreast, straining toward the street
            for k in range(4):
                off = (k - 1.5) * .34
                m.tube("metal_dark", [[*W(uc + off, dc + .45), zq + .1],
                                      [*W(uc + off, dc - .6), zq + 1.2]], .17, 6, BRONZE)
            m.tube("metal_dark", [[*W(uc, dc + .5), zq + .5], [*W(uc, dc - .65), zq + .85]],
                   .05, 5, BRONZE)                         # yoke pole linking chariot to horses