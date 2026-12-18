"""w170133456: Зала Бонсист (Bonsist Hall) - a big flat-roof sports-hall complex in
Darvenitsa South (region r3_-1, cell c35_-8), between the football pitches, the outdoor
courts and the tennis courts. No photos of it are in the dataset, so the massing follows
the map data (one ~102 x 100 m block, eaves at 9 m, leisure=sports_centre) and the look
follows the Sofia norm for big suburban halls: a plain plaster box broken up by
  - a full-width clerestory band near the eaves (hall lighting) on every hall facade,
  - vertical pilaster strips for scale on the long walls,
  - the main entrance on the HIGH (south) side where the ground meets the floor level:
    a projecting glass portal under a metal canopy, with the dark fascia band above it
    carrying the name "ЗАЛА БОНСИСТ" in white block letters (block-letter code copied
    from gen/landmarks/w451797715.py),
  - two roller gates + a side door on the east facade (towards the courts),
  - the low (north, service) side reads as a two-storey annex over a tall concrete
    plinth: rows of office windows and the mapped shop "Graffit" (shop=bathroom_furnishing,
    edge 9 at 86.5 m).
Flat roof with parapet and rooftop kit (parts.roofs.flat_roof).

Params: wall_color, wall_color2 (annex), accent (sign letters), roof_color."""
import math
from ks import Wall, Opening, ground
from parts.windows import window, GLASS
from parts.shops import shopfront
from parts.roofs import flat_roof
from parts.clutter import downpipe
from arch.utility import _tint

# ---------------------------------------------------------------- colours (muted, dusty)
PLASTER = "#c7c1b2"        # sun-faded warm grey plaster, the hall box
ANNEXC = "#d1cbbe"         # annex plaster, a shade lighter
PLINTH = "#aaa496"         # board-marked concrete plinth (tall on the north side)
FASCIA = "#39424c"         # dark blue-grey fascia band over the entrance
LETTER = "#f2efe6"         # sign letters
FRAME = "#4a5054"          # aluminium mullions / portal frame
DARKFR = "#33383c"
GLASSC = "#46525c"         # hall glazing, dark reflective
DOORC = "#3a4a52"
ROLLER = "#8e9296"         # roller-gate steel
CLINKER = "#96604a"        # clinker wainscot at the entrance
ROOF = "#7e8186"           # light grey membrane
CANOPY = "#565c62"
STONE = "#b3ada0"          # steps, landing

# ---------------------------------------------------------------- levels (m above zg)
CLER_V, CLER_H = 6.7, 1.6          # clerestory band
BAND_V, BAND_H = 5.15, 1.30        # entrance fascia band
PORT_W, PORT_H = 10.0, 4.6         # entrance portal
GATE_W, GATE_H = 4.5, 4.6          # roller gates
NAME = "ЗАЛА БОНСИСТ"

CLASS = {0: "hall", 1: "hall", 2: "step", 3: "front", 4: "step",
         5: "step", 6: "east", 7: "step", 8: "annex", 9: "annex"}


# ------------------------------------------------- block letters (copied from w451797715)
GL = {
    "З": [(1, 6, 5, 7), (4, 5, 5, 7), (2, 3, 4, 4), (4, 0, 5, 2), (1, 0, 4, 1)],
    "А": [[(0, 0), (1.15, 0), (2.55, 7), (1.4, 7)], [(3.85, 0), (5, 0), (3.6, 7), (2.45, 7)],
          [(1.25, 2.3), (3.75, 2.3), (3.75, 3.3), (1.25, 3.3)]],
    "Л": [[(0, 0), (1.4, 0), (1.1, 6), (0, 6)], (0, 6, 5, 7), (4, 0, 5, 6)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 1, 5, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
}
ADV = 6.0


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.04):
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
        x += (3.0 if ch == " " else ADV) * sc
    return x - u


# ---------------------------------------------------------------- fillers
def _clerestory(m, w, ops_done, lod, col):
    """One long recessed glass band with mullions; ops_done lists (u, v, w, h) already filled."""
    L = w.L; u0, u1 = 2.0, L - 2.0; W = u1 - u0
    if W < 3: return
    ops_done.append((u0, CLER_V, W, CLER_H))
    if lod >= 2: return
    if lod == 1:
        m.panel("glass", w, u0, CLER_V, W, CLER_H, .02, GLASSC); return
    m.panel("flat", w, u0, CLER_V, W, CLER_H, -.30, "#262d34")     # dark hall interior
    m.panel("glass", w, u0, CLER_V, W, CLER_H, -.08, GLASSC)
    for v in (CLER_V, CLER_V + CLER_H - .1):
        m.panel("metal", w, u0, v, W, .1, .01, FRAME)
    u = u0 + 1.35
    while u < u1 - .5:
        m.panel("metal", w, u - .06, CLER_V, .12, CLER_H, .01, FRAME)
        u += 2.7


def _pilasters(m, w, taken, col, v1=6.55):
    """Vertical plaster strips for scale, skipping anything in 'taken'."""
    L = w.L; n = max(1, round(L / 11.0)); s = L / n
    for k in range(n):
        cu = (k + .5) * s
        if any(t0 - .8 < cu < t1 + .8 for t0, t1 in taken): continue
        m.block("plaster", w, cu - .22, .05, .44, v1 - .05, .0, .12, _tint(col, 1.08))


def _plinth(m, lo, lod):
    """Joints and a shadow line so the tall concrete plinth is not a blank grey band."""
    L, H = lo.L, lo.H
    if H < .8: return
    u = 6.0
    while u < L - 2:
        m.panel("concrete", lo, u, .05, .05, H - .1, .015, _tint(PLINTH, .72))
        u += 6.0
    m.panel("concrete", lo, 0, H - .07, L, .07, .015, _tint(PLINTH, .78))


def _wainscot(m, up, taken, L):
    """Clinker band under the ground-floor windows, broken around doors and gates."""
    segs, u = [], 1.0
    for t0, t1 in sorted(taken):
        if t0 > u: segs.append((u, min(t0, L - 1.0)))
        u = max(u, t1)
    if u < L - 1.0: segs.append((u, L - 1.0))
    for a, bb in segs:
        if bb - a > .8:
            m.panel("clinker", up, a, .12, bb - a, 1.05, .03, CLINKER)


def _apron(m, w, u0, u1, v, run, color):
    """Sloped concrete bank from a threshold down to the terrain (shop landing, loading apron)."""
    xf, yf = w.at((u0 + u1) / 2, v, run)[:2]
    d = max(.15, (w.z0 + v) - ground(xf, yf))
    m.quad("concrete", w.at(u0, v, .02), w.at(u0, v - d, run), w.at(u1, v - d, run), w.at(u1, v, .02), color=color)
    m.tri("concrete", [w.at(u0, v, .02), w.at(u0, v - d - .25, run), w.at(u0, v - d, run)], color=color)
    m.tri("concrete", [w.at(u1, v, .02), w.at(u1, v - d, run), w.at(u1, v - d - .25, run)], color=color)
    m.quad("concrete", w.at(u0, v - d - .25, run), w.at(u1, v - d - .25, run), w.at(u1, v - d, run), w.at(u0, v - d, run), color=color)


def _weather(m, w, rects, r, col):
    """A few faint plaster patches so the big walls are not one flat colour."""
    if w.L < 6: return
    H = w.H
    for _ in range(max(2, int(w.L / 22))):
        pw, ph = 1.6 + r.random() * 2.4, 1.0 + r.random() * 1.8
        u = .7 + r.random() * max(.1, w.L - pw - 1.4)
        v = .5 + r.random() * max(.1, H - ph - 1.0)
        if any(u < b + .3 and u + pw > a - .3 and v < d + .3 and v + ph > c - .3 for a, c, b, d in rects):
            continue
        m.panel("plaster", w, u, v, pw, ph, .03, _tint(col, .93 + .14 * r.random()))


def _roofkit(m, b, r):
    """Scattered roof-top kit so the membrane is not one bare sheet."""
    xs = [p[0] for p in b.ring]; ys = [p[1] for p in b.ring]
    x0, x1 = min(xs) + 8, max(xs) - 8
    y0, y1 = min(ys) + 8, max(ys) - 8
    for k in range(8):
        u = x0 + (x1 - x0) * (k + .5) / 8 + (r.random() - .5) * 8
        v = y0 + (y1 - y0) * (.15 + .7 * r.random())
        if k % 3 == 2:
            m.box("metal", (u, v, b.z1 + .30), (2.6, .8, .6), color=_tint(ROOF, .80))
        elif k % 3 == 1:
            m.box("metal", (u, v, b.z1 + .45), (1.5, 1.1, .9), color=_tint(ROOF, .88))
        else:
            m.box("concrete", (u, v, b.z1 + .22), (1.0, 1.0, .44), color=_tint(ROOF, .95))


def _roller_gate(m, w, uc, lod, col):
    u0, v0 = uc - GATE_W / 2, 0.0
    if lod >= 2: return
    if lod == 1:
        m.panel("metal", w, u0, v0, GATE_W, GATE_H, .02, ROLLER); return
    m.panel("metal", w, u0, v0, GATE_W, GATE_H, -.05, ROLLER)
    v = .45
    while v < GATE_H - .2:
        m.panel("metal_dark", w, u0 + .05, v, GATE_W - .1, .05, -.04, _tint(ROLLER, .82))
        v += .5
    m.block("metal", w, u0 - .18, 0, .18, GATE_H + .18, 0, .14, DARKFR)
    m.block("metal", w, u0 + GATE_W, 0, .18, GATE_H + .18, 0, .14, DARKFR)
    m.block("metal", w, u0 - .18, GATE_H, GATE_W + .36, .18, 0, .14, DARKFR)


def _portal(m, w, uc, lod, r, col):
    """The main entrance: glass grid, doors, canopy, tie rods."""
    u0 = uc - PORT_W / 2
    if lod >= 2: return
    if lod == 1:
        m.panel("glass", w, u0, 0, PORT_W, PORT_H, .02, GLASSC)
        m.block("metal", w, uc - 6.5, PORT_H + .15, 13.0, .30, 0, 2.3, CANOPY)
        return
    # recessed glass wall with a mullion grid; a dark backing so it reads as glass, not a hole
    m.panel("flat", w, u0 + .2, .05, PORT_W - .4, PORT_H - .15, -1.1, "#20272d")
    m.panel("glass", w, u0 + .2, .05, PORT_W - .4, PORT_H - .15, -.16, GLASSC)
    u = u0 + .2
    while u < u0 + PORT_W - .3:
        m.panel("metal", w, u - .05, .05, .1, PORT_H - .15, -.13, FRAME)
        u += 1.6
    for v in (3.05,):
        m.panel("metal", w, u0 + .2, v, PORT_W - .4, .1, -.13, FRAME)
    # door leaves in the middle
    for sgn in (-1, 1):
        du = uc + (0.06 if sgn > 0 else -1.86)
        m.panel("door", w, du, .02, 1.8, 2.55, -.19, DOORC)
        m.panel("glass", w, du + .15, 1.0, 1.5, 1.35, -.18, GLASSC)
        m.block("metal_dark", w, du + (1.62 if sgn > 0 else .12), .55, .06, 1.15, -.24, -.16, DARKFR)
    # portal frame
    m.block("metal", w, u0 - .35, 0, .35, PORT_H + .4, 0, .22, DARKFR)
    m.block("metal", w, u0 + PORT_W, 0, .35, PORT_H + .4, 0, .22, DARKFR)
    m.block("metal", w, u0 - .35, PORT_H, PORT_W + .7, .4, 0, .22, DARKFR)
    # canopy with two tie rods
    m.block("metal", w, uc - 6.5, PORT_H + .15, 13.0, .30, 0, 2.3, CANOPY)
    m.panel("metal_dark", w, uc - 6.5, PORT_H + .12, 13.0, .06, 2.3, _tint(CANOPY, .8))
    for sgn in (-1, 1):
        p1 = w.at(uc + sgn * 4.6, PORT_H + .3, .24)
        p2 = w.at(uc + sgn * 6.2, PORT_H + .47, 2.2)
        m.tube("metal", [p1, p2], .035, color=DARKFR)
    # steps / landing down to the ground where it drops
    gz = ground(*w.at(uc, 0, 3.2)[:2])
    drop = (w.z0) - gz
    if drop > .25:
        nst = max(2, min(9, round(drop / .17)))
        rise = drop / (nst + 1)
        m.block("concrete", w, uc - 5.8, -rise - .02, 11.6, rise + .18, 0, 3.1, STONE)   # landing
        for k in range(nst):
            zt = -rise * (k + 1)
            m.block("concrete", w, uc - 5.8, zt - .32, 11.6, .34, 3.1, 3.1 + .34 * (k + 1), STONE)


def build(b, m, lod, r, P):
    col = P.get("wall_color") or PLASTER
    acol = P.get("wall_color2") or ANNEXC
    sig = P.get("accent") or LETTER
    rc = P.get("roof_color") or ROOF
    zg, z1, z0 = b.zg, b.z1, b.z0
    m.cover(b["id"])
    R = b.ring
    E = {e["i"]: e for e in b.edges}

    for i in range(len(R)):
        cls = CLASS.get(i, "step")
        lo = Wall(R[i], R[(i + 1) % len(R)], z0, zg)         # plinth band
        up = Wall(R[i], R[(i + 1) % len(R)], zg, z1)         # facade band
        L = lo.L
        if L < .3: continue

        if lod == 2:
            m.wall("flat", Wall(R[i], R[(i + 1) % len(R)], z0, z1), color=acol if cls == "annex" else col)
            continue

        # ---- plan the openings
        ops_up, ops_lo, taken = [], [], []
        astyle = "white"
        if cls in ("hall", "front", "east"):
            # clerestory near the eaves (filled after the wall)
            pass
        if cls == "front":
            uc = L * .45
            ops_up.append(Opening(uc - PORT_W / 2, 0, PORT_W, PORT_H, depth=.25))
            taken.append((uc - 7.2, uc + 7.2))
            n = max(2, round(L / 5.6)); s = L / n
            for k in range(n):                               # tall narrow ground windows
                cu = (k + .5) * s
                if any(a < cu < bb for a, bb in taken): continue
                if cu < 1.6 or cu > L - 1.6: continue
                ops_up.append(Opening(cu - .6, 1.5, 1.2, 1.4, depth=.2))
            for k in range(n):                               # first-floor windows
                cu = (k + .5) * s
                if any(a < cu < bb for a, bb in taken): continue
                if cu < 1.6 or cu > L - 1.6: continue
                ops_up.append(Opening(cu - .75, 4.4, 1.5, 1.7, depth=.2))
        elif cls == "hall":
            if i == 0:                                       # west: one door
                ops_up.append(Opening(L / 2 - .9, 0, 1.8, 2.6, depth=.2))
                taken.append((L / 2 - 2.5, L / 2 + 2.5))
            n = max(2, round(L / 6.5)); s = L / n
            for k in range(n):
                cu = (k + .5) * s
                if any(a < cu < bb for a, bb in taken): continue
                if cu < 1.6 or cu > L - 1.6: continue
                ops_up.append(Opening(cu - .6, 1.5, 1.2, 1.4, depth=.2))
        elif cls == "east":
            for uc in (L * .25, L * .58):                    # roller gates towards the courts
                ops_up.append(Opening(uc - GATE_W / 2, 0, GATE_W, GATE_H, depth=.2))
                taken.append((uc - GATE_W / 2 - 1.0, uc + GATE_W / 2 + 1.0))
            ops_up.append(Opening(L * .84 - .8, 0, 1.6, 2.6, depth=.2))   # side door
            taken.append((L * .84 - 2.0, L * .84 + 2.0))
            n = max(3, round(L / 6.5)); s = L / n
            for k in range(n):                               # narrow ground windows
                cu = (k + .5) * s
                if any(a - .9 < cu < bb + .9 for a, bb in taken): continue
                if cu < 1.6 or cu > L - 1.6: continue
                ops_up.append(Opening(cu - .6, 1.5, 1.2, 1.4, depth=.2))
        elif cls == "annex":
            n = max(1, round(L / 3.4)); s = L / n
            skip = [(81.5, 91.5), (4.5, 8.0)] if i == 9 else []
            astyle = r.choice(["white", "white", "dark", "old"])   # one frame family per wall, not confetti
            for v, wh in ((.95, 1.7), (4.25, 1.6), (6.7, 1.3)):   # third row aligns with the hall clerestory
                for k in range(n):
                    cu = (k + .5) * s
                    if cu < 1.4 or cu > L - 1.4: continue
                    if any(a - 1.0 < cu < bb + 1.0 for a, bb in skip): continue
                    if r.random() < .13: continue                 # occasionally a blank bay
                    ww = 1.2 if k % 5 == 0 else 1.5               # occasional narrow bay
                    ops_up.append(Opening(cu - ww / 2, v, ww, wh, depth=.2))
            if i == 9:                                       # shop + service door at floor level: the
                ops_up.append(Opening(82.3, .3, 8.4, 3.3, depth=.25))            # plinth band is buried
                ops_up.append(Opening(5.4, .05, 1.2, 2.4, depth=.2))             # in the north slope
                taken.append((81.5, 91.5))
        else:                                                # step corners: blank
            pass

        # ---- walls
        if cls == "annex":
            m.wall("concrete", lo, ops_lo, color=PLINTH)
            cut_up = m.wall("plaster", up, ops_up, color=acol)
        else:
            m.wall("concrete", lo, [], color=PLINTH)
            cut_up = m.wall("plaster", up, ops_up, color=col)
        if lod == 0:
            _plinth(m, lo, lod)

        # ---- fill windows
        if lod < 2:
            for o in (ops_lo if cls == "annex" else []):
                if o.h > 3: continue
                window(m, lo, o.u, o.v, o.w, o.h, lod, style="white", r=r, sill=True)
            for o in ops_up:
                u, v, wd, h = o.u, o.v, o.w, o.h
                if cls in ("front", "east") and (h > 4 or wd > 4): continue     # portal / gates
                if cls == "east" and v == 0 and h < 3: continue                 # side door, filled below
                if cls == "annex" and (h > 3 or v < .3): continue               # shop / service door, below
                if cls == "hall" and i == 0 and v == 0 and wd < 2:              # west door
                    m.panel("door", up, u + .08, .02, wd - .16, h - .1, -.1, DOORC)
                    m.block("metal", up, u - .1, 0, .1, h + .1, 0, .1, DARKFR)
                    m.block("metal", up, u + wd, 0, .1, h + .1, 0, .1, DARKFR)
                    m.block("metal", up, u - .1, h, wd + .2, .1, 0, .1, DARKFR)
                    continue
                window(m, up, u, v, wd, h, lod, style=astyle if cls == "annex" else "white",
                       r=r, sill=r.random() < .85)

        # ---- facade dressing
        if cls in ("hall", "front", "east"):
            done = [(o.u, o.v, o.w, o.h) for o in ops_up]
            _clerestory(m, up, done, lod, col)
            if lod == 0:
                _pilasters(m, up, taken, col)
                _wainscot(m, up, taken, L)
                for uu in (1.4, L - 1.4):
                    downpipe(m, up, uu, .1, z1 - zg - .3)
                rects = [(o.u - .25, o.v - .25, o.u + o.w + .25, o.v + o.h + .25) for o in ops_up]
                rects.append((0, 6.4, L, 8.6))                         # keep the clerestory clean
                if cls == "front": rects.append((0, 5.0, L, 6.7))      # ... and the fascia band
                _weather(m, up, rects, r, col)
            if i == 0 and lod == 0:                                  # west door: step down to the yard
                _apron(m, up, L / 2 - 1.6, L / 2 + 1.6, 0, 2.6, _tint(PLINTH, 1.02))
        if cls == "east" and lod < 2:
            for uc in (L * .25, L * .58):
                _roller_gate(m, up, uc, lod, col)
                if lod == 0:                                 # loading aprons down to the yard
                    _apron(m, up, uc - GATE_W / 2 - .8, uc + GATE_W / 2 + .8, 0, 4.6, _tint(PLINTH, 1.02))
            if lod == 0:                                     # side door leaf
                m.panel("door", up, L * .84 - .72, .02, 1.44, 2.5, -.1, DOORC)
                _apron(m, up, L * .84 - 1.3, L * .84 + 1.3, 0, 3.2, _tint(PLINTH, 1.02))
        if cls == "front":
            uc = L * .45
            if lod < 2:
                _portal(m, up, uc, lod, r, col)
                m.block("flat", up, 0, BAND_V, L, BAND_H, .02, .18, FASCIA)     # name band
                if lod == 0:
                    tw = sign_width(NAME, .85)
                    sign_text(m, up, uc - tw / 2, BAND_V + .24, .85, NAME, sig, .20)
        if cls == "annex":
            if i == 9 and lod < 2:
                shopfront(m, up, 82.3, 90.7, .3, 3.3, lod, r, name="Graffit", kind="bathroom_furnishing")
                m.panel("door", up, 5.5, .1, 1.1, 2.3, -.1, DOORC)
            if i == 9 and lod == 0:
                _apron(m, up, 81.9, 91.1, .3, 2.0, _tint(PLINTH, 1.05))  # Graffit landing down to the yard
                _apron(m, up, 5.1, 6.9, .05, 1.4, _tint(PLINTH, 1.05))   # service-door step
            if lod == 0:
                for vb in (3.05, 6.35):                        # string courses break the long wall
                    m.panel("plaster", up, 0, vb, L, .14, .05, _tint(acol, 1.06))
                rects = [(o.u - .25, o.v - .25, o.u + o.w + .25, o.v + o.h + .25) for o in ops_up]
                rects += [(0, 2.95, L, 3.3), (0, 6.25, L, 6.6)]
                _weather(m, up, rects, r, acol)
            # a light cornice where the annex meets the hall roof line
            m.block("plaster", up, 0, z1 - zg - .35, L, .3, 0, .12, _tint(acol, 1.07))

    flat_roof(m, b, z1, lod, r, parapet=.6, color=rc, details=True)
    if lod == 0:
        _roofkit(m, b, r)