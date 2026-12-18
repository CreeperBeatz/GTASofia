"""Посолство на Молдова (Embassy of Moldova), Красно село / centre,
Георги С. Раковски 152, corner Gurgyulyat.

An old Sofia villa (early 20th century, 2 floors, eaves 7.5 m) now used as the
Mold embassy. From the photo (photos/landmarks/w297296290_1.jpg):
  - faded warm grey-beige plaster, dirtier towards the bottom; stone plinth;
  - tall white-framed windows, 3 bays on the long facades, 2 on the short;
    small black juliet railings on the first floor;
  - deep cornice with a dark fascia over a flat (hidden) roof;
  - the plot is fenced from the street (the OSM barrier=fence line is drawn by
    the ground/barriers module); this file adds the limestone gate piers with
    moulded caps, the gold name plaque "ПОСОЛСТВО НА МОЛДОВА" and a globe lamp;
  - a couple of AC units and corner downpipes.

The entrance faces south (edge whose normal points most -y), where the fence
and the gate are. Params: wall_color, accent (plaque colour), roof_color.
"""
import math
import numpy as np
from ks import Wall, Opening, ground, rng
from parts.windows import window
from parts.clutter import ac_unit, downpipe, satellite, wall_lamp

# ---- colours (muted, sun-faded; the villa reads grey-beige in the photo)
WALL = "#c6bba4"          # faded warm grey plaster
WALL_L = "#cec2aa"        # sun-bleached patch (close to WALL: soft, not a sticker)
WALL_D = "#b4a88f"        # dirtier plaster under the cornice / patches
WALL_D2 = "#a89b82"       # dark stained patch
CLAD = "#929a95"          # grey-green panel cladding of the renovated ground floor
CLAD_SEAM = "#79827d"     # panel joints
CLAD_TRIM = "#6d7671"     # trim strip at the top of the cladding
CORNICE = "#cfc5ae"       # cornice band, a little lighter than the wall
FASCIA = "#4c4840"        # dark metal fascia / roof edge
ROOF = "#5c584f"          # hidden flat roof deck
FRAME = "#e0dcd2"         # white window frames
METAL = "#2c2e30"         # black juliet railings, gate furniture
STONE = "#d5cbb4"         # gate piers: light limestone
STONE_D = "#c4b99e"
PLAQ = "#bb9c55"          # gold plaque
LETTER = "#453d2b"        # dark engraved letters
GLOBE = "#e9e7da"
DOOR = "#4e5b49"

ST = 3.75                 # storey height (data: 7.5 m / 2 floors)
SILL = 0.95               # window sill above floor
WH, WW = 2.0, 1.5         # window height / width
DOOR_V = 2.45             # entrance opening height

# the OSM fence line in front of the plot (barrier=fence w360429507); the
# barrier module draws it, we only put the gate piers on it
FENCE_A = np.array([2737.78, 1092.04])
FENCE_B = np.array([2792.89, 1084.91])

# ---------------------------------------------------------------- name plaque letters
GLYPHS = {
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7)],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (2, 7), (3, 2.5), (2, 2.5)],
          [(3, 7), (4, 7), (3, 2.5), (2, 2.5)]],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
}
ADV = 6.0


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


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.02):
    """Block Cyrillic letters as solid prisms standing out of a wall."""
    s = h / 7.0
    for ch in text:
        for st in GLYPHS.get(ch, []):
            if isinstance(st, tuple):
                u0, v0, u1, v1 = st
                q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            else:
                q = st
            q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
            _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ---------------------------------------------------------------- small helpers
def juliet(m, w, uc, v, wd=WW, lod=0):
    """Black juliet railing on a small concrete slab in front of a window."""
    u0, h = uc - wd / 2 - .12, .95
    m.block("concrete", w, u0 - .06, v - .10, wd + .36, .12, 0, .20, "#b6b1a6")   # slab
    m.block("metal_dark", w, u0, v + h - .06, wd + .24, .06, .10, .15, METAL)
    m.block("metal_dark", w, u0, v + .02, wd + .24, .05, .10, .14, METAL)
    n = 9
    for k in range(n + 1):
        x = u0 + (wd + .24) * k / n
        m.panel("metal_dark", w, x - .011, v + .05, .022, h - .10, .125, METAL)


def pier(m, x, y, gz, rot):
    """Limestone gate pier with moulded cap, standing on the ground."""
    m.box("stone", (x, y, gz + .10), (.72, .72, .20), rot, STONE_D)     # plinth course
    m.box("stone", (x, y, gz + .82), (.62, .62, 1.24), rot, STONE)      # shaft
    m.box("stone", (x, y, gz + 1.485), (.76, .76, .09), rot, STONE)     # cap slab
    m.box("stone", (x, y, gz + 1.59), (.44, .44, .12), rot, STONE_D)    # small top


def cladding(m, w, excl, gtop, color):
    """Grey panel cladding over the ground-floor strip of a wall, cut around
    the rectangles in excl (u0, u1, v0, v1). Panel joints and a top trim."""
    xs = sorted({0.0, w.L} | {min(max(u, 0), w.L) for e in excl for u in e[:2]})
    for xa, xb in zip(xs, xs[1:]):
        if xb - xa < .05:
            continue
        mid = (xa + xb) / 2
        hs = sorted((e[2], e[3]) for e in excl if e[0] < mid < e[1])
        v = 0.0
        for v0, v1 in hs:
            if v0 > v + .02:
                m.panel("metal", w, xa + .01, v, xb - xa - .02, v0 - v, .045, color)
            v = max(v, v1)
        if v < gtop - .02:
            m.panel("metal", w, xa + .01, v, xb - xa - .02, gtop - v, .045, color)
    # vertical panel joints every ~1.3 m and a dark trim under the first floor
    u = 1.3
    while u < w.L - .3:
        if not any(e[0] - .05 < u < e[1] + .05 for e in excl):
            m.panel("metal", w, u - .012, .05, .024, gtop - .1, .052, CLAD_SEAM)
        u += 1.3
    m.panel("metal", w, .02, gtop - .09, w.L - .04, .09, .05, CLAD_TRIM)


def build(b, m, lod, r, P):
    z0 = b.z0
    ring = [tuple(p[:2]) for p in b.ring]
    edges = b.edges
    color = P.get("wall_color") or WALL
    plaq_col = P.get("accent") or PLAQ
    roof_col = P.get("roof_color") or FASCIA
    g = b.zg - z0            # ground floor above the wall base (0.65 m)
    H = b.z1 - z0            # wall height (8.15 m)

    if lod == 2:
        m.prism("flat", ring, z0, b.z1, top=True, color=color)
        return

    # ---- the front (entrance) edge: the one whose normal points most south
    fi = min(range(len(edges)), key=lambda i: edges[i]["normal"][1])
    front = Wall(ring[fi], ring[(fi + 1) % len(ring)], z0, b.z1)

    # ---- walls, one per outline edge
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        w = Wall(p, q, z0, b.z1)
        L = w.L
        if w.L < 1.2:
            m.wall("plaster", w, color=color)
            continue
        is_front = i == fi
        nb = 3 if L > 9.5 else 2
        s = L / nb
        # window positions: (bay, floor, u_left, v_low, w, h)
        wins, opens = [], []
        for f in range(2):
            for k in range(nb):
                uc = (k + .5) * s
                if is_front and f == 0 and k == nb // 2:
                    continue                            # entrance bay
                ww, wh = min(WW, s - 1.2), WH
                u = uc - ww / 2
                v = g + f * ST + SILL
                wins.append((f, k, uc, u, v, ww, wh))
                opens.append(Opening(u, v, ww, wh, .16))
        m.wall("plaster", w, opens, color=color)
        gtop = g + SILL + WH + .12
        excl = [(u - .06, u + ww + .06, v - .06, v + wh + .06)
                for (f, k, uc_, u, v, ww, wh) in wins if f == 0]
        if is_front:
            excl.append((L / 2 - .88, L / 2 + .88, 0, g + DOOR_V + .5))
        if lod == 1:
            m.panel("metal", w, 0, 0, L, gtop, .015, CLAD)   # plain grey ground-floor band
            for _, _, _, u, v, ww, wh in wins:
                m.panel("glass", w, u, v, ww, wh, .03, "#6c7f90")
        else:
            for (f, k, uc_, u, v, ww, wh) in wins:
                # mixed frames like the real facade: mostly white, some brown / dark
                # (not "old": its wood texture renders as a checkered artifact)
                st = r.choice(["white", "white", "white", "brown", "dark"])
                window(m, w, u, v, ww, wh, 0, st, rng(b.id, i, round(u, 1), round(v, 1)))
            # the embassy's renovation: grey panel cladding over the ground floor
            cladding(m, w, excl, gtop, CLAD)
            # juliet railings on the first floor: front and east, a few west
            if is_front or edges[i]["normal"][0] > .5:
                for f, k, uc, u, v, ww, wh in wins:
                    if f == 1:
                        juliet(m, w, uc, v)
            elif edges[i]["normal"][0] < -.5:
                for f, k, uc, u, v, ww, wh in wins:
                    if f == 1 and k == 0:
                        juliet(m, w, uc, v)

        if lod == 1:
            continue

        # ---- cornice, dark fascia (all lods 0); ground floor is panel-clad
        m.block("plaster", w, -.10, H - .52, L + .20, .36, 0, .24, CORNICE)
        m.block("metal_dark", w, -.14, H - .16, L + .28, .16, 0, .28, roof_col)
        # weathering: dirt band under the cornice, drip streaks, sun-bleached
        # and stained patches all over the plaster (the villa is far from clean)
        m.panel("flat", w, .05, H - 1.15, L - .1, .62, .015, WALL_D)
        for k in range(3):
            u0 = L * (.15 + .35 * k) + (r.random() - .5) * .8
            m.panel("flat", w, u0, H - 2.9, .25 + .3 * r.random(),
                    1.6 + r.random(), .015, WALL_D)
        # small soft patches, kept clear of every window opening, of the
        # cladding and of the wall edges (a patch over a window reads as a
        # sticker floating in front of the glass)
        def clear_of_openings(u0, v0, wd, hh):
            return not any(u0 < o.u + o.w + .12 and u0 + wd > o.u - .12 and
                           v0 < o.v + o.h + .12 and v0 + hh > o.v - .12 for o in opens)
        ptop = H - 1.35
        for k in range(max(3, int(L / 1.4))):
            wd, hh = r.uniform(.5, 1.4), r.uniform(.4, 1.1)
            u0 = r.uniform(.15, L - .15 - wd)
            v0 = r.uniform(gtop + .25, max(gtop + .26, ptop - hh))
            if clear_of_openings(u0, v0, wd, hh):
                m.panel("flat", w, u0, v0, wd, hh, .012,
                        r.choice([WALL_L, WALL_L, WALL_D, WALL_D2]))
        # thin vertical rain streaks under the second-floor sills
        for k in range(max(2, int(L / 2.0))):
            swd, sh = r.uniform(.08, .18), r.uniform(.5, 1.2)
            u0 = r.uniform(.3, L - .3 - swd)
            v0 = r.uniform(gtop + .15, g + ST + SILL - .55)
            if clear_of_openings(u0, v0 - .15, swd, sh + .3):
                m.panel("flat", w, u0, v0, swd, sh, .012, WALL_D)
        # concrete plinth band grounding the wall where it meets the ground
        if is_front:
            for a, bb in ((0.0, L / 2 - .98), (L / 2 + .98, L)):
                m.block("concrete", w, a, .25, bb - a, .60, .05, .075, "#8f8a7e")
        else:
            m.block("concrete", w, 0, .25, L, .60, .05, .075, "#8f8a7e")
        # corner downpipes on the front and back walls, stopping on the plinth
        if not is_front and edges[i]["normal"][1] > .5 or is_front:
            downpipe(m, w, .14, .88, H - .6, 0)
            downpipe(m, w, L - .14, .88, H - .6, 0)
        # AC units, sparingly; the west one and the dish sit in the gap
        # between the two window bays, clear of the juliet slabs
        if is_front and L > 9:
            ac_unit(m, w, s * 2 + s / 2 - .35, g + ST + .15, r, 0)
        elif edges[i]["normal"][0] > .5:
            ac_unit(m, w, L / 2 - .35, g + ST + .1, r, 0)
        elif edges[i]["normal"][0] < -.5:
            ac_unit(m, w, s - 1.3, g + ST + .15, r, 0)
            satellite(m, w, s + .55, g + ST + 1.0, r, 0)
        # rusty conduit running down the side walls, as on the real facade
        if abs(edges[i]["normal"][0]) > .5:
            cu = L - .32 if edges[i]["normal"][0] > 0 else .32
            m.tube("metal", [w.at(cu, gtop + .15, .07), w.at(cu, H - .65, .07)], .028, 5, "#7a6a55")
            for vv in (g + ST + .6, gtop + .45):
                m.block("metal_dark", w, cu - .045, vv, .09, .06, .02, .10, "#5d564c")

    # ---- entrance on the front wall: stone surround, dark green double door,
    # concrete steps down to the street, slim slab canopy (no red tile hood)
    L = front.L
    uc = L / 2                                    # middle bay of the front wall
    if lod == 0:
        m.block("stone", front, uc - .88, g, 1.76, DOOR_V + .55, 0, .10, STONE)   # surround
        m.block("stone", front, uc - .98, g + DOOR_V + .15, 1.96, .3, 0, .16, STONE)  # lintel cap
        m.panel("door", front, uc - .52, g + .05, 1.04, DOOR_V - .12, .115, DOOR)
        m.panel("metal_dark", front, uc - .012, g + .05, .024, DOOR_V - .12, .12, "#2e2a24")
        for sx in (-.28, .28):                    # fanlight above the leaves
            m.panel("glass", front, uc + sx - .22, g + DOOR_V - .42, .44, .34, .118, "#5a6a76")
        m.block("metal", front, uc - .30, g + 1.0, .05, .35, .13, .16, "#8f8b80")  # handles
        m.block("metal", front, uc + .25, g + 1.0, .05, .35, .13, .16, "#8f8b80")
        wall_lamp(m, front, uc - 1.12, g + 2.15, r, 0)     # lamp beside the door
        wall_lamp(m, front, uc + .98, g + 2.15, r, 0)
        # slim concrete canopy on two brackets
        m.block("concrete", front, uc - .8, g + DOOR_V + .5, 1.6, .09, 0, .85, "#b6b1a6")
        for sx in (-.62, .62):
            m.tube("metal_dark", [front.at(uc + sx, g + DOOR_V + .5, .05),
                                  front.at(uc + sx, g + DOOR_V + .12, .7)], .018, 4, "#565a5f")
        # steps down to the ground outside
        xf, yf = front.at(uc, g, 1.1)[:2]
        d = (z0 + g) - ground(xf, yf)
        if d > .12:
            n = max(1, min(5, round(d / .165)))
            rr = d / n
            vb = g - d - .3
            for i in range(n):
                m.block("concrete", front, uc - .9, vb, 1.8, g - i * rr - vb, i * .3, (i + 1) * .3, "#b4afa5")
    else:
        m.panel("door", front, uc - .55, g, 1.1, 2.2, .03, DOOR)

    # ---- flat roof deck (hidden behind the fascia)
    m.polygon("roof_bitumen", ring, b.z1 - .02, color=ROOF)
    # ---- roof seen from above: low parapet upstand, a hatch and two vents,
    # so the deck is not one empty brown slab in aerial views
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        wr = Wall(p, q, z0, b.z1)
        m.block("plaster", wr, .06, H, wr.L - .12, .32, -.22, -.02, CORNICE)
    if lod == 0:
        wr = Wall(ring[1], ring[2], z0, b.z1)              # the south (street) edge
        hx, hy, _ = wr.at(2.2, H, -1.2)
        m.box("concrete", (hx, hy, b.z1 + .13), (.9, .7, .30), wr.angle, "#aaa498")
        m.box("concrete", (hx, hy, b.z1 + .31), (1.02, .82, .06), wr.angle, "#9a948a")
        for uu in (wr.L * .30, wr.L * .72):
            vx, vy, _ = wr.at(uu, H, -1.7)
            m.tube("metal", [(vx, vy, b.z1 - .05), (vx, vy, b.z1 + .45)], .05, 6, "#8f8c84")

    # ---- gate piers + name plaque + globe lamp on the OSM fence line
    fd = FENCE_B - FENCE_A
    fd = fd / np.linalg.norm(fd)
    fn = np.array([fd[1], -fd[0]])                    # right of travel = street side (south)
    if fn[1] > 0:
        fn = -fn
    rot = math.degrees(math.atan2(fd[1], fd[0]))
    # gate centre: front-wall middle pushed towards the fence line
    gp = np.array([(ring[fi][0] + ring[(fi + 1) % len(ring)][0]) / 2,
                   (ring[fi][1] + ring[(fi + 1) % len(ring)][1]) / 2])
    t = float(np.dot(gp - FENCE_A, fd))
    gate = FENCE_A + fd * t
    for side in (-1, 1):
        pp = gate + fd * side * 1.75
        gz = ground(*pp)
        pier(m, pp[0], pp[1], gz, rot)
        if side == -1:                                 # plaque pier (west one)
            plate_c = pp + fn * .33
            cz = gz + 1.18
            m.box("metal", (plate_c[0], plate_c[1], cz), (.80, .035, .54), rot, plaq_col)
            # letters on a wall facing the street
            pw = Wall(plate_c - fd * .5 + fn * .02, plate_c + fd * .5 + fn * .02, cz - .27, cz + .27)
            if lod == 0:
                for li, txt in enumerate(("ПОСОЛСТВО", "НА", "МОЛДОВА")):
                    h = .095
                    tw = text_width(txt, h)
                    block_text(m, pw, -tw / 2, .3675 - li * .145, txt, h, LETTER, .025, depth=.015)

    # globe lamp on the east pier (as in the photo)
    pp = gate + fd * 1.75
    gz = ground(*pp)
    if lod == 0:
        m.tube("metal_dark", [(pp[0], pp[1], gz + 1.66), (pp[0], pp[1], gz + 1.86)], .035, 6, METAL)
        m.revolve("flat", [(.02, 0), (.10, .04), (.115, .11), (.10, .18), (.02, .21)],
                  (pp[0], pp[1], gz + 1.86), 10, GLOBE)