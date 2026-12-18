"""НМТБ „Цар Борис III" (National Transport Hospital "Tsar Boris III"),
bul. Княгиня Мария Луиза 106, centre of Sofia near the central railway station.

A five-storey institutional hospital block of the socialist era (1960s-70s):
bent hexagonal plan (data ring, 47 x 47 m bounding box, 878 m2 footprint),
eaves 18.4 m, flat roof. Visible parts:
  - pale sun-faded plaster body, stone-coloured plinth band, thin string course
    at every floor line, cornice under the eaves;
  - regular punched window grid, taller ground-floor windows, white frames,
    sills, a few half-lowered blinds; blank party wall to the north-east;
  - the main entrance on the boulevard facade (edge 1, 43.9 m): a projecting
    portal with two piers, recessed glazed hall with teal doors, wide canopy,
    platform and steps down to the pavement, notice board and red cross beside;
  - raised parapet along the boulevard with the name in dark Cyrillic block
    letters: НМТБ „Цар Борис III"; lower parapet elsewhere, stair house and
    vents on the flat roof;
  - a smaller side door on the south-east end (edge 2).

Params: wall_color, wall_color2 (trim), accent (sign letters), roof_color.
"""
import math
import numpy as np
from ks import Wall, Opening, ground, rng
from parts.windows import window

# ---- colours (muted, sun-faded institutional plaster)
BODY = "#d5d1c4"          # main plaster, dusty pale grey (cooler, sun-faded)
TRIM = "#e4e0d2"          # string courses, cornice, portal, parapet coping
BASE = "#a59e90"          # plinth band, stone-coloured
PLINTH_D = "#948d7f"      # plinth shadow line
ROOF = "#8e8d88"          # flat roof bitumen
COPING = "#b3ada1"        # parapet coping / platform
CONC = "#b5b1a8"          # canopy concrete
SIGN = "#31404d"          # dark slate-blue letters
CROSS = "#b8352c"         # red cross
WHITEP = "#eceae2"        # cross panel
GLASS = "#5a6a76"
DARKGLASS = "#3c4854"
DOOR = "#41586b"          # teal-blue entrance doors
MULL = "#4a5056"
FRAME = "white"

ST = 3.68                 # storey height (data: 18.4 m / 5)
GV0 = 0.95                # ground-floor window sill above ground
GH0 = 2.25                # ground-floor window height
PLAT_H = 0.5              # entrance hall floor above the pavement
SILL = 1.0                # upper-floor sill
WH = 1.9                  # upper-floor window height
WW = 1.7                  # window width
BAY = 3.3                 # target bay width
PAR_H = 0.8               # parapet height (back/sides)
PAR_H_FRONT = 1.35        # boulevard parapet carries the name sign
PW = 7.4                  # entrance portal width


# ---------------------------------------------------------------- block letters
GLYPHS = {
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7),
          [(0.8, 7), (1.7, 7), (2.95, 1.6), (2.05, 1.6)],
          [(3.3, 7), (4.2, 7), (2.95, 1.6), (2.05, 1.6)]],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "Б": [(0, 0, 1, 7), (1, 6, 4.6, 7), (1, 3.4, 4.6, 4.4), (3.6, 0, 4.6, 3.8), (1, 0, 3.9, 1)],
    "Ц": [(0, 0, 1, 7), (3.2, 0, 4.2, 7), (0, 0, 4.2, 1), (3.7, -1.6, 4.7, 0.2)],
    "а": [(0, 0, 4.6, 1), (0, 1, 1, 4), (0, 4, 3.6, 5), (3.6, 0, 4.6, 5)],
    "р": [(0, -2, 1, 5), (1, 0, 4.6, 1), (1, 4, 4.6, 5), (3.6, 0, 4.6, 4)],
    "о": [(0, 0, 4.6, 1), (0, 4, 4.6, 5), (0, 1, 1, 4), (3.6, 1, 4.6, 4)],
    "и": [(0, 0, 1, 5), (3.6, 0, 4.6, 5), [(0.9, 0.8), (1.8, 0.0), (3.7, 4.2), (2.8, 5.0)]],
    "с": [(0, 0, 4.2, 1), (0, 1, 1, 4), (0, 4, 3.6, 5)],
    "„": [(0, 0, 0.5, 1.3), (0.9, 0, 1.4, 1.3)],
    "I": [(0.9, 0, 1.9, 7)],
    " ": [],
}


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    """Closed solid prism of a CCW (u,v) polygon extruded n0..n1 out of the wall."""
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def _adv(ch):
    g = GLYPHS.get(ch, GLYPHS[" "])
    if not g:
        return 2.6
    umax = max((s[2] for s in g if isinstance(s, tuple)) if any(isinstance(s, tuple) for s in g)
               else max(p[0] for s in g for p in s), default=0)
    return umax + 1.4


def text_width(text, h):
    return sum(_adv(c) for c in text) * h / 7.0


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.09):
    """Block Cyrillic letters as solid prisms standing out of a wall."""
    s = h / 7.0
    for ch in text:
        for st in GLYPHS.get(ch, []):
            q = st if isinstance(st, list) else [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])]
            q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
            _prism(m, mat, w, q, n, n + depth, color)
        u += _adv(ch) * s


def red_cross(m, w, u, v, s=1.0, n=.04):
    """White panel with a red cross (hospital mark)."""
    m.panel("flat", w, u - s / 2, v - s / 2, s, s, n, WHITEP)
    m.block("flat", w, u - .13 * s, v - .36 * s, .26 * s, .72 * s, n, n + .07, CROSS)
    m.block("flat", w, u - .36 * s, v - .13 * s, .72 * s, .26 * s, n, n + .07, CROSS)


# ---------------------------------------------------------------- facade wall
def facade_wall(m, w, lod, r, gv, z1, skip=None, front=False, extra=None):
    """Plaster wall with the regular window grid; returns (n_bays, bay width)."""
    L = w.L
    n = max(1, round(L / BAY))
    s = L / n
    openings = list(extra) if extra else []
    for f in range(5):
        v0 = gv + f * ST + (GV0 if f == 0 else SILL)
        h = GH0 if f == 0 else WH
        ww = min(1.95 if f == 0 else WW, s - 1.1)
        for k in range(n):
            if skip and skip(f, k):
                continue
            wwk = ww * (0.92 if rng(b_id, "ww", f, k).random() < .3 else 1.0)   # slight bay-to-bay variety
            openings.append(Opening((k + .5) * s - wwk / 2, v0, wwk, h, .16))
    if lod == 1:
        m.wall("plaster", w, openings, color=BODY)
        for o in openings:
            m.panel("glass", w, o.u, o.v, o.w, o.h, .02, GLASS)
    else:
        m.wall("plaster", w, openings, color=BODY)
        fstyle = {f: ("white" if f != 2 else "brown") for f in range(5)}
        for o in openings:
            f = int(round((o.v - gv - SILL) / ST))
            f = min(4, max(0, f))
            rw = rng(b_id, "win", round(o.u, 2))
            sty = fstyle[f]
            if rw.random() < .14:                       # a few replaced dark-alu windows
                sty = "dark"
            elif rw.random() < .05:
                sty = "old"
            window(m, w, o.u, o.v, o.w, o.h, 0, sty, rng(b_id, "win", round(o.u, 2)),
                   sill=r.random() < .85, blind=r.random() < .2 and r.uniform(.12, .5),
                   depth=.14 if f != 0 else .1)
            if f >= 2 and r.random() < .16:               # old split AC under a few sills
                m.block("metal", w, o.u + o.w - .78, o.v - .68, .72, .48, 0, .3, "#c6c4bc")
                m.block("metal_dark", w, o.u + o.w - .76, o.v - .64, .12, .4, .3, .32, "#565b60")
    # plinth band, string courses, cornice
    if extra:                                     # split the plinth around the entrance portal
        o = extra[0]
        m.block("stone", w, 0, gv - .45, max(0, o.u - .82), .45 + GV0 - .2, 0, .07, BASE)
        u_end = o.u + o.w + .82
        m.block("stone", w, u_end, gv - .45, max(0, L - u_end), .45 + GV0 - .2, 0, .07, BASE)
    else:
        m.block("stone", w, 0, gv - .45, L, .45 + GV0 - .2, 0, .07, BASE)
    for f in range(1, 5):
        m.block("plaster", w, 0, gv + f * ST - .22, L, .22, 0, .06, TRIM)
    m.block("plaster", w, 0, w.H - .95, L, .12, 0, .03, BASE)     # shadow groove under the cornice
    m.block("plaster", w, 0, w.H - .83, L, .83, 0, .14, TRIM)     # deeper cornice band
    if front and lod == 0:
        for k in range(1, n):                              # slim pilaster strips between bays
            m.block("plaster", w, k * s - .22, gv + GV0 + GH0 + .3, .44, w.H - GV0 - GH0 - 1.5, 0, .08, BODY)
    return n, s


b_id = "w96493834"


def build(b, m, lod, r, P):
    global b_id
    b_id = b.id
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b.ring]
    edges = {e["i"]: e for e in b.edges}
    color = P.get("wall_color") or BODY
    trim = P.get("wall_color2") or TRIM
    sign_c = P.get("accent") or SIGN
    roof_c = P.get("roof_color") or ROOF
    globals()["BODY"], globals()["TRIM"], globals()["SIGN"] = color, trim, sign_c

    if lod == 2:
        m.prism("flat", ring, z0, z1, top=True, color=color, top_color=roof_c)
        return

    front_i = None
    for i, e in edges.items():
        if e.get("road") and e.get("road_dist", 99) < 26 and e["len"] == max(x["len"] for x in edges.values() if x.get("road")):
            front_i = i
    if front_i is None:
        front_i = max(edges, key=lambda i: edges[i]["len"])

    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        w = Wall(p, q, z0, z1)
        if w.L < 1.2:
            m.wall("plaster", w, color=color)
            continue
        e = edges.get(i)
        mid = np.asarray([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])
        gv = float(ground(*mid)) - z0
        front = (i == front_i)
        if e and e["party"] > .5:
            m.wall("plaster", w, color=color)
            m.block("plaster", w, 0, w.H - .55, w.L, .55, 0, .1, trim)
            continue
        skip = None
        extra = None
        if i == 2:                                   # side door takes the middle ground-floor bay
            nc = max(1, round(w.L / BAY))
            skip = lambda f, k, c=nc // 2: f == 0 and k == c
        if front:
            nb = max(1, round(w.L / BAY))
            b0, b1 = nb // 2 - 1, nb // 2            # two bays become the entrance portal
            skip = lambda f, k, b0=b0, b1=b1: f < 2 and b0 <= k <= b1
            if lod == 0:
                uc0 = (b0 + 1) * w.L / nb
                u0, u1 = uc0 - PW / 2, uc0 + PW / 2
                extra = [Opening(u0 + .02, gv + PLAT_H, u1 - u0 - .04, 2.6, .42)]
        n, s = facade_wall(m, w, lod, r, gv, z1, skip, front, extra)
        if lod == 0:
            m.block("stone", w, 0, gv - .45, w.L, .02, 0, .09, PLINTH_D)   # shadow line under plinth cap
        if front and lod == 0:
            entrance(m, w, (b0 + 1) * s, gv, r, sign_c, trim, z0)
            red_cross(m, w, (b1 + 1) * s + 1.6, gv + 4.6, 1.05)
        elif i == 2 and lod == 0:
            side_door(m, w, gv, r, trim, z0)
    # ---- flat roof, parapets, stair house, vents
    m.polygon("roof_bitumen", ring, z1, (), roof_c)
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        w = Wall(p, q, z0, z1)
        if w.L < 1.2:
            continue
        ph = PAR_H_FRONT if i == front_i else PAR_H
        m.block("plaster", w, 0, w.H, w.L, ph, 0, .3, trim)
        m.block("plaster", w, 0, w.H + ph, w.L, .14, -.04, .4, COPING)
    if lod == 0:
        # name sign on the raised boulevard parapet
        w = Wall(ring[front_i], ring[(front_i + 1) % len(ring)], z0, z1)
        txt = "НМТБ „Цар Борис III“"
        h = .68
        tw = text_width(txt, h)
        gv = float(ground((w.p[0] + w.q[0]) / 2, (w.p[1] + w.q[1]) / 2)) - z0
        block_text(m, w, (w.L - tw) / 2, w.H + (PAR_H_FRONT - h) / 2, txt, h, sign_c, .26, depth=.1)
        # stair house + vents on the roof
        from shapely.geometry import Polygon, Point
        R = Polygon(ring)
        R2 = R.buffer(-2.0)
        c = np.asarray(R.representative_point().coords[0])
        m.box("plaster", (c[0], c[1], z1 + 1.25), (4.6, 3.2, 2.5), 0, trim)
        m.box("plaster", (c[0], c[1], z1 + 2.56), (4.9, 3.5, .14), 0, COPING)
        m.box("door", (c[0] + 2.32, c[1], z1 + 1.05), (.06, 1.0, 2.1), 0, "#5a6a76")
        for dx, dy in ((-8, 5), (-5, -7), (7, -4)):
            x, y = c[0] + dx, c[1] + dy
            if R2.contains(Point(x, y)):
                m.box("metal_dark", (x, y, z1 + .5), (.8, .8, 1.0), 0, "#8f8c85")
        # water tank on a plinth + a low vent run along the boulevard wing
        tx, ty = c[0] + 5.0, c[1] - 2.5
        if R2.contains(Point(tx, ty)):
            m.box("concrete", (tx, ty, z1 + .12), (2.0, 2.0, .24), 0, "#a19d93")
            m.tube("metal", [np.array([tx, ty, z1 + .24]), np.array([tx, ty, z1 + 1.95])], .82, 10, "#9a968e")
            m.tube("metal_dark", [np.array([tx, ty, z1 + 1.95]), np.array([tx, ty, z1 + 2.1])], .3, 8, "#6f6e68")
        mf = np.asarray([(ring[front_i][0] + ring[(front_i + 1) % len(ring)][0]) / 2,
                         (ring[front_i][1] + ring[(front_i + 1) % len(ring)][1]) / 2])
        vc = mf - np.asarray(w.n, float) * 3.4
        if R2.contains(Point(*vc)):
            m.box("metal", (vc[0], vc[1], z1 + .3), (6.5, 1.3, .6), math.atan2(w.d[1], w.d[0]), "#9a968e")
        # downpipes at the two front corners
        for vi in ((front_i - 1) % len(ring), (front_i + 1) % len(ring)):
            p, q = ring[vi], ring[(vi + 1) % len(ring)]
            w = Wall(p, q, z0, z1)
            nrm = np.asarray(edges[vi]["normal"], float)
            for uu in (.35, w.L - .35):
                a = w.at(uu, 0, .16)
                bz = w.at(uu, w.H - .3, .16)
                m.tube("metal_dark", [bz, (a[0], a[1], a[2] - .1)], .06, 6, "#7d8286")


# ---------------------------------------------------------------- entrance
def entrance(m, w, uc, gv, r, sign_c, trim, z0):
    """Projecting portal on the boulevard wall: piers, recessed glazed hall
    on a raised platform with steps, canopy, notice board."""
    L = w.L
    pw = PW
    u0, u1 = uc - pw / 2, uc + pw / 2
    ph = 7.5                                   # portal head (under the 3rd floor band)
    fh = gv + PLAT_H                           # hall floor above the pavement
    xf, yf = w.at(uc, gv, 1.2)[:2]
    gfr = float(ground(xf, yf)) - z0           # pavement level
    # piers and head
    m.block("plaster", w, u0 - .62, gv - .3, .62, ph + .3, 0, .42, trim)
    m.block("plaster", w, u1, gv - .3, .62, ph + .3, 0, .42, trim)
    m.block("plaster", w, u0 - .72, gv + ph - .5, pw + 1.44, .62, 0, .46, trim)
    m.block("plaster", w, u0 - .72, gv + ph + .12, pw + 1.44, .12, 0, .5, COPING)
    # sign band over the canopy
    m.block("plaster", w, u0 + .1, gv + 4.75, pw - .2, 1.5, 0, .1, trim)
    txt = "НМТБ „Цар Борис III“"
    h = .62
    tw = text_width(txt, h)
    block_text(m, w, uc - tw / 2, gv + 5.15, txt, h, sign_c, .12, depth=.08)
    # recessed glazed hall between the piers (wall is opened here)
    g0, g1 = u0 + .04, u1 - .04
    m.panel("glass", w, g0, fh, g1 - g0, gv + 3.0 - fh, -.3, DARKGLASS)
    nm = 6
    for k in range(nm + 1):
        uu = g0 + (g1 - g0) * k / nm
        m.block("metal_dark", w, uu - .05, fh, .1, gv + 3.05 - fh, -.32, -.16, MULL)
    m.block("metal_dark", w, g0, gv + 2.72, g1 - g0, .1, -.32, -.16, MULL)
    m.panel("glass", w, g0, gv + 2.82, g1 - g0, .23, -.28, GLASS)
    # teal double doors in the middle
    m.panel("door", w, uc - 1.15, fh, 2.3, 2.2, -.24, "#4a6478")
    for bv in (fh + .75, fh + 1.55):                   # glazing bars breaking up the side lights
        m.block("metal_dark", w, g0, bv, uc - 1.3 - g0, .07, -.2, -.12, MULL)
        m.block("metal_dark", w, uc + 1.3, bv, g1 - uc - 1.3, .07, -.2, -.12, MULL)
    m.panel("glass", w, uc - .95, fh + .5, .8, 1.5, -.22, GLASS)
    m.panel("glass", w, uc + .15, fh + .5, .8, 1.5, -.22, GLASS)
    m.block("metal_dark", w, uc - .04, fh, .08, 2.2, -.26, -.14, MULL)
    # canopy
    m.block("concrete", w, u0 - .9, gv + 3.1, pw + 1.8, .2, 0, 1.7, CONC)
    m.block("concrete", w, u0 - .9, gv + 3.3, pw + 1.8, .06, 1.62, 1.74, COPING)
    for sd in (-1, 1):
        m.tube("metal_dark", [w.at(uc + sd * (pw / 2 + .5), gv + 3.1, 1.55),
                              w.at(uc + sd * (pw / 2 + .5), gv + 2.35, .1)], .05, 5, "#6a6e73")
    # raised platform and steps down to the pavement
    m.block("concrete", w, u0 - .8, gfr - .25, pw + 1.6, fh - gfr + .25, 0, 2.1, CONC)
    d = fh - gfr
    if d > .15:
        ns = min(3, max(2, int(d / .17) + 1))
        rise = d / ns
        for k in range(ns):
            m.block("concrete", w, u0 - .8 - .18 * (k + 1), fh - (k + 1) * rise,
                    pw + 1.6 + .36 * (k + 1), rise + .02, 2.1 + .34 * k, 2.1 + .34 * (k + 1), CONC)
        for pu in (u0 - 2.3, u1 + 1.2):                   # planters flanking the steps
            m.block("concrete", w, pu, gfr, 1.1, .62, .9, 1.9, "#a9a49a")
            m.block("hedge", w, pu + .08, gfr + .62, .94, .34, .98, 1.82, "#66795a")
    # notice board beside the portal
    bu = u1 + 1.5
    if bu + 1.0 < L - .4:
        m.block("metal_dark", w, bu - .95, gv + .95, 1.9, 1.4, 0, .08, "#41464c")
        m.panel("flat", w, bu - .84, gv + 1.05, 1.68, 1.18, .09, "#b39a6a")
        nr = rng(b_id, "notice", round(w.p[0], 1))
        for i in range(6):
            nu = bu - .74 + (i % 3) * .5 + nr.uniform(-.04, .04)
            nv = gv + 1.12 + (i // 3) * .55 + nr.uniform(-.03, .03)
            m.panel("flat", w, nu, nv, .42, .48, .1, nr.choice(["#d9d6cd", "#ccd2d4", "#d6cfc4"]))
        m.block("metal_dark", w, bu - 1.05, gv + 2.35, 2.1, .06, 0, .26, "#3f444a")


def side_door(m, w, gv, r, trim, z0):
    """Small glazed side door with a tiny canopy on the south-east end wall."""
    uc = w.L / 2
    m.block("plaster", w, uc - 1.3, gv - .2, 2.6, 3.4, 0, .22, trim)
    m.panel("glass", w, uc - 1.05, gv + .02, 2.1, 2.75, .24, DARKGLASS)
    m.block("metal_dark", w, uc - .04, gv, .08, 2.75, .24, .3, MULL)
    m.panel("door", w, uc - 1.0, gv + .02, .95, 2.3, .26, DOOR)
    m.panel("door", w, uc + .05, gv + .02, .95, 2.3, .26, DOOR)
    m.block("concrete", w, uc - 1.5, gv + 2.95, 3.0, .14, 0, 1.0, CONC)
    xf, yf = w.at(uc, gv, .8)[:2]
    gfr = float(ground(xf, yf)) - z0
    d = gv - gfr
    m.block("concrete", w, uc - 1.4, gfr - .2, 2.8, d + .2, 0, 1.3, CONC)
    if d > .12:
        m.block("concrete", w, uc - 1.5, gv - d / 2 - .08, 3.0, d / 2 + .02, 1.3, 1.62, CONC)