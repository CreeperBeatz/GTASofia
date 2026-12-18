"""Национален музикален театър „Стефан Македонски“ (w166214876, c28_19): the 1932
plastered theatre block on бул. Васил Левски. From the Wikimedia photo
(File:Sofia-Musical-Theatre-Stefan-Makedonski.jpg): five storeys, faded
olive/mustard plaster with big lighter repair patches, white-framed square
windows in three upper floors, an attic band with round oculi under a thin white
cornice, a white wrought-iron scroll frieze at the top centre of the boulevard
front, and a dark shop band at the ground: the theatre portal with its olive-gold
fascia "МУЗИКАЛЕН ТЕАТЪР" in the middle, a white "FOREX CHANGE" fascia to the
right, generic shops left, and the blue АПТЕКА light-box on the return front
(Врабча side). Flat roof. Edges 0 and 3 are party walls: plain plaster.

Params: wall_color, accent (portal letters), roof_color."""
import math
from ks import Wall, Opening, ground
from parts.windows import window, GLASS
from parts.shops import shopfront
from arch.utility import _tint, _ccw, _weather

COL = "#9d9a83"          # faded olive-grey plaster (sampled from the photo)
TRIM = "#e8e3d3"         # surrounds, sills, cornice, scroll frieze
DARK = "#3b352b"         # ground-storey shop band, near-black brown
GOLD = "#8a7648"         # theatre fascia band, olive gold
FOGOLD = "#f0ead6"       # letters on the gold band
FG = "#23272b"           # letters on the white forex fascia
ROOF = "#55534d"
OCULUS = "#3a3f45"       # dark disc of the attic round windows
SHOPGL = "#414f58"       # shop glass, dark and reflective
AC = "#b9b6ad"

GF = 4.0                                   # shop storey height, m
FL = (4.0, 7.07, 10.13, 13.2, 15.2)        # floor levels above zg (attic top = eaves)
MAIN = 2                                   # boulevard front (бул. Васил Левски)
SIDE = 1                                   # return front with the blue АПТЕКА
NB = 10                                    # bays on the boulevard front
SB = 36.15 / NB                            # bay width, m
PORT_U0, PORT_U1 = 14.2, 21.8              # theatre portal along edge 2
FORX_U0, FORX_U1 = 27.9, 33.4              # forex unit along edge 2
FRZ = (14.6, 24.4, 7.85, 9.10)             # wrought-iron screen box on edge 2 (wall-local v)
PIPES = (0.35, 27.65)                      # downpipes along the boulevard front, on the piers

THEATRE = "МУЗИКАЛЕН ТЕАТЪР"


# ---------------------------------------------------------------- block letters
# glyphs on a 5 x 7 unit grid (baseline y=0), stroke 1; a stroke is a rect
# (x0,y0,x1,y1) or a list of 3-4 CCW points. All letters share the ADV advance.
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 1, 5, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4.5, 5, 6.5), (1, 3.2, 4, 4.2), (1, 0, 5, 1), (4, 0.5, 5, 2.5)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "Ж": [(2, 0, 3, 7), [(1.8, 4.4), (0.2, 6.8), (0, 5.9), (1.5, 3.7)], [(1.5, 3.3), (0, 1.1), (0.2, 0.2), (1.8, 2.6)],
          [(3.2, 4.4), (4.8, 6.8), (5, 5.9), (3.5, 3.7)], [(3.5, 3.3), (5, 1.1), (4.8, 0.2), (3.2, 2.6)]],
    "З": [(1, 6, 5, 7), (4, 5, 5, 7), (2, 3, 4, 4), (4, 0, 5, 2), (1, 0, 4, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "Й": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)],
          [(1.3, 7.3), (2.5, 8.1), (3.7, 7.3), (2.5, 7.7)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [[(0, 0), (1.4, 0), (1.1, 6), (0, 6)], (0, 6, 5, 7), (4, 0, 5, 6)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)],
          [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Ф": [(2, 0, 3, 7), (0, 2, 1, 5), (1, 5, 2, 6), (1, 2, 2, 3),
          (3, 5, 4, 6), (3, 2, 4, 3), (4, 2, 5, 5)],
    "Х": [[(0, 0), (1.3, 0), (5, 7), (3.7, 7)], [(3.7, 0), (5, 0), (1.3, 7), (0, 7)]],
    "Ц": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 0, 5, 1), (3.6, -1.8, 5, 0.8)],
    "Ч": [(0, 4, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Ш": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (0, 0, 5, 1)],
    "Щ": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (0, 0, 5, 1), (3.6, -1.8, 5, 0.8)],
    "Ъ": [(0, 6, 2.6, 7), (0, 0, 1, 7), (2.6, 0, 3.6, 7), (3.6, 6, 5, 7), (3.6, 3.2, 4.8, 4.2), (3.6, 0, 5, 1)],
    "Ь": [(0, 0, 1, 7), (1, 6, 4, 7), (3, 3, 4, 5), (1, 3, 3, 4), (1, 0, 4, 1), (3, 1, 4, 3)],
    "Ю": [(0, 0, 1, 7), (0, 3, 1.6, 4), (2.6, 6, 5, 7), (2.6, 0, 3.6, 7), (4, 4.5, 5, 6.5), (4, 0.5, 5, 2.5), (2.6, 0, 5, 1)],
    "Я": [(4, 0, 5, 7), (1, 6, 5, 7), (0, 3, 1, 7), (0, 0, 1, 3), (1, 3, 4, 4)],
    "A": [[(0, 0), (1.15, 0), (2.55, 7), (1.4, 7)], [(3.85, 0), (5, 0), (3.6, 7), (2.45, 7)],
          [(1.25, 2.3), (3.75, 2.3), (3.75, 3.3), (1.25, 3.3)]],
    "F": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3.2, 4.2, 4.2)],
    "G": [(1, 6, 5, 7), (0, 4.4, 1, 6.4), (0, .6, 1, 4.4), (1, 0, 4, 1), (4, 0, 5, 2.8), (2.6, 2.6, 5, 3.6)],
    "H": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "I": [(2, 0, 3, 7)],
    "L": [(0, 0, 1, 7), (1, 0, 5, 1)],
    "N": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.9, 7), (2.2, 7), (4.1, 0), (2.8, 0)]],
    "R": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3.4, 5, 6), (1, 3.2, 4, 4.2), [(2.4, 3.2), (3.6, 3.2), (5, 0), (3.7, 0)]],
    "S": [(1, 6, 5, 7), (0, 4.4, 1, 6.4), (1, 3.1, 4, 4.1), (4, 0.6, 5, 2.6), (1, 0, 4, 1)],
    "T": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "U": [(0, 1.6, 1, 7), (4, 1.6, 5, 7), (1, 0, 4, 1)],
    "X": [[(0, 0), (1.3, 0), (5, 7), (3.7, 7)], [(3.7, 0), (5, 0), (1.3, 7), (0, 7)]],
    "Y": [[(0, 7), (1.3, 7), (2.9, 3.9), (1.9, 3.9)], [(3.7, 7), (5, 7), (3.1, 3.9), (2.1, 3.9)], (2, 0, 3, 4)],
    "0": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "1": [(2, 0, 3, 7), [(2, 5.6), (2, 7), (0.8, 5.8)]],
    "2": [(0, 6, 5, 7), (4, 4, 5, 6), (1, 1, 4, 4), (0, 0, 5, 1)],
    "3": [(0, 6, 5, 7), (2, 3, 5, 6), (1, 0, 4, 1), (4, 0, 5, 3), (4, 3, 5, 4)],
    "4": [(0, 3, 1, 7), (0, 3, 5, 4), (4, 0, 5, 7)],
    "5": [(0, 6, 5, 7), (0, 3, 1, 6), (1, 3, 4, 4), (4, 0, 5, 3), (1, 0, 4, 1)],
    "6": [(0, 6, 5, 7), (0, 0, 1, 6), (1, 0, 4, 1), (4, 1, 5, 3), (1, 3, 4, 4)],
    "7": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "8": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1)],
    "9": [(1, 6, 5, 7), (4, 1, 5, 7), (0, 0, 1, 6), (1, 0, 4, 1), (1, 3, 4, 4)],
    ".": [(0, 0, 1.2, 1.2)],
}
GL["C"] = GL["С"]          # latin looks like cyrillic for these
GL["B"] = GL["В"]
GL["P"] = GL["Р"]
GL["K"] = GL["К"]
GL["M"] = GL["М"]
GL["O"] = GL["О"]
GL["E"] = GL["Е"]
ADV = 6.0


def sign_width(s, h):
    return sum(3.0 if c == " " else 2.6 if c == "." else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.04):
    """Flat block Cyrillic/Latin letters on a wall at offset n. u, v = lower-left."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.tri("flat", [w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n), w.at(x0, y0, n),
                                   w.at(x1, y1, n), w.at(x0, y1, n)], color=color)
                else:
                    P = [w.at(x + px * sc, v + py * sc, n) for px, py in st]
                    for k in range(1, len(P) - 1):
                        m.tri("flat", [P[0], P[k], P[k + 1]], color=color)
        x += (3.0 if ch == " " else 2.6 if ch == "." else ADV) * sc
    return x - u


def _ribbon(m, w, pts, t, n, color):
    """Thin flat ribbon along a polyline (for the wrought-iron scroll frieze)."""
    Q = []
    for (a, b), (c, d) in zip(pts, pts[1:]):
        dx, dy = c - a, d - b
        L = math.hypot(dx, dy) or 1e-9
        px, py = dy / L * t / 2, -dx / L * t / 2        # right of travel: CCW seen from outside
        P = [w.at(a + px, b + py, n), w.at(c + px, d + py, n), w.at(c - px, d - py, n), w.at(a - px, b - py, n)]
        Q.extend((P[0], P[1], P[2], P[0], P[2], P[3]))
    m.tri("flat", Q, color=color)


def _spiral(m, w, cu, cv, r0, rot, turns, t, n, color):
    """One logarithmic scroll of the frieze, wound clockwise or counter."""
    pts = []
    k = 26
    for i in range(k + 1):
        th = turns * 2 * math.pi * i / k
        r = r0 * math.exp(-.30 * th / (2 * math.pi))
        a = rot + th
        pts.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    _ribbon(m, w, pts, t, n, color)


def _patches(m, w, r, col, v0, v1, k, ops=(), light=1.13):
    """Big sun-faded repair patches where the olive plaster lost its top coat."""
    for _ in range(k):
        pu = r.uniform(.6, max(.7, w.L - 1.6)); pv = r.uniform(v0, max(v0 + .1, v1))
        rw, rh = r.uniform(.7, 2.1), r.uniform(.5, 1.3)
        if any(not (pu + rw / 2 < o.u or pu - rw / 2 > o.u + o.w or
                    pv + rh / 2 < o.v or pv - rh / 2 > o.v + o.h) for o in ops):
            continue                                                # never across a window
        npt = r.randint(6, 8)
        pts = []
        for a in range(npt):
            th = a / npt * 2 * math.pi
            rr = r.uniform(.62, 1.0)
            pts.append(w.at(pu + math.cos(th) * rw * rr / 2, pv + math.sin(th) * rh * rr / 2, .02))
        Q = []
        for i in range(1, npt - 1):
            Q.extend((pts[0], pts[i], pts[i + 1]))
        m.tri("flat", Q, color=_tint(col, light))


def walls(b):
    """(edge record or None, Wall) for the outline; every Wall faces outwards."""
    R = b.ring; E = {e["i"]: e for e in b.edges}
    for i in range(len(R)):
        yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)


def build(b, m, lod, r, P):
    col = P.get("wall_color") or COL
    trim = P.get("accent") or TRIM
    roof = P.get("roof_color") or ROOF
    zg, z1, z0 = b.zg, b.z1, b.z0
    gv = zg - z0                                    # wall v of the ground level
    m.cover(b["id"])

    if lod == 2:                                    # far: flat blocks only
        for e, w in walls(b):
            if w.L < .05: continue
            m.wall("flat", w, color=DARK if w.z1 - z0 < GF + 1 else col)
        return

    R = b.ring; E = {e["i"]: e for e in b.edges}
    for e, w in walls(b):
        L, i = w.L, (e or {}).get("i", -1)
        if L < .4: continue
        party = e is not None and e["party"] > .5
        main = (i == MAIN and not party)
        side = (i == SIDE and not party)
        if party:                                                  # party walls: plain plaster
            m.wall("plaster", w, color=col)
            continue

        # ---------------------------------------------- ground storey: dark shop band
        gw = Wall(w.p, w.q, z0, zg + GF)
        ops = []
        if main:
            ops.append(Opening(16.15, gv, 1.25, 2.55, depth=.25))     # portal doors
            ops.append(Opening(18.85, gv, 1.25, 2.55, depth=.25))
        m.wall("plaster", gw, ops, color=DARK, reveal_color=_tint(DARK, .8))

        if main:
            _portal(m, gw, gv, lod, trim, L)
            shopfront(m, gw, 2.6, 8.6, gv, GF, lod, r)
            shopfront(m, gw, 9.2, 13.9, gv, GF, lod, r)
            shopfront(m, gw, 22.2, 27.5, gv, GF, lod, r)
            _forex(m, gw, gv, lod, trim)
            if lod == 0:
                for k in range(2):                                  # posters by the doors
                    pu = (15.0, 17.6, 20.3)[k]
                    m.panel("flat", gw, pu, gv + .85, .85, 1.25, .03, "#c9c2b0")
        if side:
            shopfront(m, gw, 2.5, 12.5, gv, GF, lod, r, kind="amenity=pharmacy")   # blue АПТЕКА box

        # ---------------------------------------------- upper storeys
        uw = Wall(w.p, w.q, zg + GF, z1)
        ops = []
        bays = NB if main else max(1, round(L / 3.7))
        s = L / bays
        ww = min(1.35, s - 1.6)
        for f in range(3):
            v = FL[f] - GF + .95                                   # uw starts at the top of GF
            for k in range(bays):
                cu = (k + .5) * s
                ops.append(Opening(cu - ww / 2, v, ww, 1.95, depth=.2))
        m.wall("plaster", uw, ops, color=col)
        if lod == 0:
            _weather(m, uw, r, col, zg, op=ops)
            _patches(m, uw, r, col, .4, uw.H - 2.2, 5 if main else 2, ops)
            for o in ops:
                window(m, uw, o.u, o.v, o.w, o.h, 0, style="white", r=r, sill=True)
            if main:
                _frieze(m, uw, trim)
                _oculi(m, uw, trim, s, bays)
                _ac(m, uw, r, s, bays)
        elif lod == 1:
            for o in ops:
                m.panel("glass", uw, o.u, o.v, o.w, o.h, .02, GLASS)

        # ledges: over the shop band, at the attic base, and the roof cornice
        m.block("plaster", w, 0, gv + GF - .06, L, .17, 0, .07, trim)
        m.block("plaster", w, 0, gv + FL[4] - 2.05, L, .14, 0, .05, trim)
        m.block("plaster", w, 0, z1 - zg - .34, L, .34, 0, .12, trim)
        if main:
            _pipes(m, w, col, L)

    # ------------------------------------------------ flat roof
    m.polygon("roof_bitumen", _ccw(b.ring), z1 - .18, color=roof)


def _portal(m, gw, gv, lod, trim, L):
    """Theatre entrance: olive-gold fascia with the name, two dark recessed doors."""
    u0, u1 = PORT_U0, PORT_U1
    if lod == 0:
        m.block("plaster", gw, u0, gv + 3.12, u1 - u0, .74, 0, .10, GOLD)
        tw = sign_width(THEATRE, .40)
        sign_text(m, gw, (u0 + u1) / 2 - tw / 2, gv + 3.29, .40, THEATRE, trim, .13)
    else:
        m.block("plaster", gw, u0, gv + 3.12, u1 - u0, .74, 0, .10, GOLD)
    for du in (16.15, 18.85):                                    # recessed dark doors
        m.panel("door", gw, du + .06, gv + .02, 1.13, 2.5, -.22, "#2b3336")
        m.panel("glass", gw, du + .18, gv + 1.55, .89, .95, -.21, "#4c565c")
    m.block("plaster", gw, u0 - .30, gv, .30, 3.12, 0, .10, trim)   # portal jambs
    m.block("plaster", gw, u1, gv, .30, 3.12, 0, .10, trim)


def _forex(m, gw, gv, lod, trim):
    """Currency exchange: white fascia, dark letters, glazed front with a door."""
    u0, u1 = FORX_U0, FORX_U1
    m.block("plaster", gw, u0, gv + 3.06, u1 - u0, .82, 0, .08, trim)
    if lod == 0:
        tw = sign_width("FOREX CHANGE", .40)
        sign_text(m, gw, (u0 + u1) / 2 - tw / 2, gv + 3.27, .40, "FOREX CHANGE", FG, .11)
    m.panel("glass_shop", gw, u0 + .18, gv + .12, u1 - u0 - .36, 2.86, .035, SHOPGL)
    if lod == 0:
        n = 4
        for k in range(1, n):
            u = u0 + .18 + (u1 - u0 - .36) * k / n
            m.panel("metal", gw, u - .03, gv + .12, .06, 2.86, .05, "#8f9294")
        m.panel("metal", gw, u0 + .18 + (u1 - u0 - .36) / n - .03, gv + .12, .06, 2.86, .05, "#8f9294")


def _oculi(m, uw, trim, s, bays):
    """Attic band: round windows, dark disc in a white ring, one per bay."""
    v = uw.H - 1.05
    r_out, r_in = .42, .30
    for k in range(bays):
        cu = (k + .5) * s
        Q = []
        for a in range(14):
            t0, t1 = a / 14 * 2 * math.pi, (a + 1) / 14 * 2 * math.pi
            p0 = uw.at(cu + math.cos(t0) * r_out, v + math.sin(t0) * r_out, .05)
            p1 = uw.at(cu + math.cos(t1) * r_out, v + math.sin(t1) * r_out, .05)
            p2 = uw.at(cu + math.cos(t1) * r_in, v + math.sin(t1) * r_in, .05)
            p3 = uw.at(cu + math.cos(t0) * r_in, v + math.sin(t0) * r_in, .05)
            Q.extend((p0, p1, p2, p0, p2, p3))
        m.tri("plaster", Q, color=trim)
        D = [uw.at(cu + math.cos(a / 14 * 2 * math.pi) * r_in, v + math.sin(a / 14 * 2 * math.pi) * r_in, .025)
             for a in range(14)]
        Q = []
        for i in range(1, 13):
            Q.extend((D[0], D[i], D[i + 1]))
        m.tri("flat", Q, color=OCULUS)


def _frieze(m, uw, trim):
    """White wrought-iron scroll screen in front of the top-floor windows,
    three bays wide at the centre of the boulevard front (as on the photo)."""
    u0, u1, v0, v1 = FRZ
    n, t = .10, .10
    _ribbon(m, uw, [(u0, v1), (u1, v1)], t * 1.3, n, trim)               # top rail
    _ribbon(m, uw, [(u0, v0), (u1, v0)], t, n, trim)                     # bottom rail
    bw = (u1 - u0) / 3.0
    for k in range(4):                                                   # posts on the bay lines
        pu = u0 + k * bw
        _ribbon(m, uw, [(pu, v0), (pu, v1)], t, n, trim)
    for k in range(3):                                                   # dense scroll pair per bay
        b = u0 + k * bw
        _spiral(m, uw, b + bw * .30, v0 + .68, .60, math.pi * .8, 1.55, t, n, trim)
        _spiral(m, uw, b + bw * .76, v0 + .42, .34, -math.pi * .2, 1.30, t * .9, n, trim)
        _ribbon(m, uw, [(b + bw * .30, v1 - .05), (b + bw * .52, v1 - .28),
                        (b + bw * .76, v0 + .75)], t * .8, n, trim)      # S connector
        _ribbon(m, uw, [(b + bw * .30, v0 + .10), (b + bw * .52, v0 + .30),
                        (b + bw * .76, v0 + .10)], t * .8, n, trim)      # lower swag
        rosette = [(b + bw * .55 + math.cos(a / 10 * 2 * math.pi) * .17,
                    v1 - .30 + math.sin(a / 10 * 2 * math.pi) * .17) for a in range(11)]
        _ribbon(m, uw, rosette, t * .8, n, trim)


def _pipes(m, w, col, L):
    """Olive downpipes running the full height of the front."""
    for pu in PIPES:
        if pu < L - .3:
            m.block("metal", w, pu, 0, .13, w.H, 0, .11, _tint(col, .88))


def _ac(m, uw, r, s, bays):
    """A couple of window AC units on the party-side piers."""
    for k in (2, 6):
        cu = (k + .5) * s + s / 2 - .75
        m.block("metal", uw, cu, 6.20, .62, .46, 0, .32, AC)       # spandrel band, clear of glass