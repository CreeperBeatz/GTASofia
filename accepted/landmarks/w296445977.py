"""Бизнес център Вертиго (Vertigo Business Center), бул. България 109, Манастирски ливади.
An 18-storey glass office tower (52.7 m to the eaves) at the west end of the zig-zag footprint,
wrapped on the east / south / north by a two-storey (6.3 m) glass podium band: the whole building
is a curtain wall - 1.5 m bays, dark spandrel at every slab line, blue-grey vision glass with a
slight per-panel tint, dark aluminium mullions and transoms. Main entrance on the SSE facade with
a steel portal, glass doors, a cantilever canopy on tie rods and white "ВЕРТИГО / BUSINESS
CENTER" letters on a dark fascia; the Caffè Nero storefront (real tenant from the map data) on the
WSW wing with its own fascia; an ATM kiosk on the tower's WSW facade; a steel service door by the
toilets block. Flat roofs: tower with a 1 m parapet, mech penthouse and AC units, podium terrace
with gravel, parapet, AC units and a skylight.

Params: wall_color (vision glass), wall_color2 (spandrel), roof_color, height (tower eaves)."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall
from arch.utility import _ccw, walls, _tint

# ------------------------------------------------------------------ colours (muted, modern)
GLASS = "#74899a"        # blue-grey vision glass; light base so the engine's per-panel
SPAN = "#39434b"         #   sky-reflection lift reads as gentle variation, not white noise
LOBBYGL = "#93a6b2"      # lighter, interior-lit glass for the ground floor (shops read bright)
MULL = "#2a3035"         # dark aluminium mullions / transoms
BACK = "#23282c"         # backing wall behind the curtain wall
SOLID = "#33393e"        # solid cladding where the tower meets the podium
PARF = "#3a4147"         # parapet face
COP = "#a8adb0"          # parapet coping / metal trim (light: catches the sun at the roof edge)
DECK = "#4b4f53"         # roof deck (cool grey; the bitumen texture is light)
GRAV = "#82858a"         # gravel ballast (cool; the gravel texture is warm khaki)
CONC = "#8f8a80"         # concrete curbs
METAL = "#4a4f54"        # canopy, kiosk steel
STEEL = "#3a4046"        # portal and storefront frames
SIGNB = "#22262a"        # name fascia board
WHT = "#e8e6df"          # letters
NEROB = "#202824"        # Nero fascia, near-black green
DOORGL = "#41525c"       # entrance door glass
SHOPGL = "#46565f"       # shop-front glass

BAY = 1.5                # curtain-wall bay width
SPH = 0.9                # spandrel height at a slab line
TRH = 0.13               # transom band height
LOBBY = 4.2              # tower ground floor (lobby) height
OFH = (52.7 - 4.2) / 17  # office floor height -> 17 floors on top of the lobby
PG0, PG1 = 3.3, 3.0      # podium ground / upper floor
PODSPH = 0.55            # slimmer spandrel on the 2-storey podium (see _curtain)
TER = 6.3                # podium roof level
PLINTH = 0.12

# entrance portal / signage sizes
ENT_W = 4.8              # portal opening width
ENT_H = 3.5
CAN_W, CAN_D = 6.4, 2.7  # canopy width, projection
CAN_V = 3.62
SIGN_V0, SIGN_V1 = 4.1, 5.5
SIGN_W = 5.2

# tenant positions along their walls (metres from the wall start)
NERO_U0, NERO_U1 = 5.0, 17.8
ATM_U, SVC_U = 18.11, 14.97


# ------------------------------------------------------------------ stroke lettering
# glyphs as (x0, y0, x1, y1) strokes; cap height 1
GL = {
    "В": [(.0, 0, .0, 1), (.0, 1, .44, 1), (.44, 1, .44, .53), (.0, .53, .44, .53),
          (.44, .53, .44, .03), (.44, .03, .0, .03)],
    "Е": [(.0, 0, .0, 1), (.0, 1, .46, 1), (.0, .5, .38, .5), (.0, 0, .46, 0)],
    "Р": [(.0, 0, .0, 1), (.0, 1, .44, 1), (.44, 1, .44, .5), (.0, .5, .44, .5)],
    "Т": [(.0, 1, .6, 1), (.3, 1, .3, 0)],
    "И": [(.0, 0, .0, 1), (.54, 0, .54, 1), (.0, .02, .54, .98)],
    "Г": [(.0, 0, .0, 1), (.0, 1, .44, 1)],
    "О": [(.27, 0, .0, .27), (.0, .27, .0, .73), (.0, .73, .27, 1), (.27, 1, .54, .73),
          (.54, .73, .54, .27), (.54, .27, .27, 0)],
    "B": [(.0, 0, .0, 1), (.0, 1, .44, 1), (.44, 1, .44, .53), (.0, .53, .44, .53),
          (.44, .53, .44, .03), (.44, .03, .0, .03)],
    "U": [(.0, 1, .0, .26), (.0, .26, .27, .0), (.27, .0, .54, .26), (.54, .26, .54, 1)],
    "S": [(.56, .8, .1, .98), (.1, .98, .0, .72), (.0, .72, .14, .53), (.14, .53, .44, .42),
          (.44, .42, .6, .22), (.6, .22, .44, 0), (.44, 0, .02, .14)],
    "I": [(.1, 0, .1, 1)],
    "N": [(.0, 0, .0, 1), (.0, .02, .54, .98), (.54, 0, .54, 1)],
    "C": [(.54, .8, .27, 1), (.27, 1, .0, .73), (.0, .73, .0, .27), (.0, .27, .27, 0),
          (.27, 0, .54, .2)],
    "R": [(.0, 0, .0, 1), (.0, 1, .44, 1), (.44, 1, .44, .52), (.0, .52, .44, .52),
          (.18, .52, .48, 0)],
}
ADV = {"В": .62, "Е": .6, "Р": .6, "Т": .66, "И": .68, "Г": .56, "О": .68, "B": .62,
       "U": .68, "S": .72, "I": .3, "N": .68, "C": .66, "R": .62}
# Latin letters that look like Cyrillic ones reuse the same strokes
AL = {"E": "Е", "O": "О", "T": "Т"}


def _seg(m, mat, w, x0, y0, x1, y1, t, n0, n1, color):
    """One stroke as a thin box on wall w, from (x0, y0) to (x1, y1)."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    lo = [w.at(a[0], a[1], n0) for a in (A, B, C, D)]
    hi = [w.at(a[0], a[1], n1) for a in (A, B, C, D)]
    P = lo + hi
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad(mat, q[0], q[1], q[2], q[3], color)


def _tw(h, s):
    return sum(.34 * h if ch == " " else ADV.get(AL.get(ch, ch), .74) * h for ch in s)


def _text(m, w, u, v, h, s, color, n0, n1, mat="plastic"):
    """Stroke-letter text on wall w with its lower-left at (u, v); returns width."""
    t = .16 * h
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .34 * h
            continue
        ch = AL.get(ch, ch)
        for x0, y0, x1, y1 in GL[ch]:
            _seg(m, mat, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += ADV.get(ch, .74) * h
    return x


# ------------------------------------------------------------------ helpers
def _edge_of(ring, p, q, tol=.05):
    """Index of the ring edge running p->q (either direction), else None."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    for i in range(len(ring)):
        a, bq = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        if (np.linalg.norm(a - p) < tol and np.linalg.norm(bq - q) < tol) or \
           (np.linalg.norm(a - q) < tol and np.linalg.norm(bq - p) < tol):
            return i
    return None


def _shared_pod(pring, i, tring):
    """True if podium edge i is the tower wall itself (no podium facade there)."""
    return _edge_of(tring, pring[i], pring[(i + 1) % len(pring)]) is not None


def _parapet(m, ring, z, h, color=PARF, cap=COP, mat="metal_dark", capmat="metal"):
    """Parapet ring: body sweep + slightly wider coping sweep on top."""
    m.sweep(mat, [(-.02, -.6), (-.02, h), (.22, h), (.22, -.6)], ring, z, closed=True, color=color)
    m.sweep(capmat, [(-.34, h - .02), (-.34, h + .12), (.34, h + .12), (.34, h - .02)],
            ring, z, closed=True, color=cap)


def _gravel_band(m, ring, z):
    P = Polygon(ring)
    band = P.difference(P.buffer(-1.25, join_style=2))
    if not band.is_empty and band.area > .5:
        m.shape("gravel", band, z + .02, GRAV)


def _ac(m, x, y, z, rot, s=1.0):
    m.box("metal", (x, y, z + .42 * s), (1.3 * s, .9 * s, .84 * s), rot, "#82868a")


def _rot_of(ring):
    best, ba = 0.0, 0.0
    for i in range(len(ring)):
        a, bq = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        L = float(np.linalg.norm(bq - a))
        if L > best:
            best, ba = L, math.degrees(math.atan2(bq[1] - a[1], bq[0] - a[0]))
    return ba


def _curtain(m, w, v0, v1, floors, r, gl, sp, skip=(), sph=None):
    """Curtain wall on one wall: backing wall, mullions, per floor spandrel + vision + transom.
    floors: [(v, fh, is_ground)], v measured from the wall bottom; skip: ground-floor (u0, u1)
    zones left blank (storefronts, entrance); sph: spandrel height (the podium gets a slimmer
    band than the tower so two storeys do not read as three dark stripes)."""
    m.wall("flat", w, color=BACK)
    k = .6 * w.n[0] + .8 * w.n[1]                      # SSE faces catch the sky, NNE stay in shade
    gfac = 1.08 if k > .45 else .985 if k < -.45 else 1.0
    sph = SPH if sph is None else sph
    nb = max(1, round(w.L / BAY))
    s = w.L / nb
    for kk in range(nb + 1):                                     # vertical mullions
        u = min(max(kk * s, .05), w.L - .05)
        m.block("metal_dark", w, u - .05, v0, .1, v1 - v0, -.02, .1, MULL)
    for v, fh, gnd in floors:
        a, bb = max(v, v0), min(v + fh, v1)
        if bb - a < .3:
            continue
        sv = PLINTH if gnd else min(sph, bb - a - TRH - .3)
        vz0, vz1 = a + sv, bb - TRH
        for kk in range(nb):
            uc = kk * s + s / 2
            if gnd and any(u0 - 1e-6 < uc < u1 + 1e-6 for u0, u1 in skip):
                continue
            if vz0 - a > .04:                                       # solid spandrel at the slab line
                m.block("metal_dark", w, kk * s + .02, a, s - .04, vz0 - a, -.01, .08,
                        _tint(sp, r.uniform(.95, 1.05)))
            if vz1 - vz0 > .3:
                if gnd:                                             # lit lobby / shopfront glass
                    m.panel("glass_curtain", w, kk * s + .06, vz0, s - .12, vz1 - vz0, .05,
                            _tint(LOBBYGL, gfac))
                else:
                    # occupied offices: a few bays darker (blinds down), the rest sky-reflecting
                    f = r.uniform(.55, .68) if r.random() < .14 else r.uniform(.9, 1.08)
                    m.panel("glass_curtain", w, kk * s + .06, vz0, s - .12, vz1 - vz0, .05,
                            _tint(gl, gfac * f))
            m.panel("metal_dark", w, kk * s + .04, bb - TRH, s - .08, TRH, .06, MULL)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    tower = next(p for p in b["parts"] if p["levels"] >= 8)
    pod = next(p for p in b["parts"] if p["levels"] < 8)
    tring = _ccw(tower["ring"])
    pring = _ccw(pod["ring"])
    zg, z0 = b.zg, b.z0
    VG = zg - z0
    HT = P.get("height") or tower["height"]
    zT = zg + HT                       # tower eaves
    zP = zg + TER                      # podium roof
    gl = P.get("wall_color") or GLASS
    sp = P.get("wall_color2") or SPAN
    rc = P.get("roof_color") or DECK
    pois = b.get("pois") or []
    atm = next((p["at"] for p in pois if (p.get("kind") or "").endswith("atm")), None) or ATM_U
    nero = next((p["at"] for p in pois if (p.get("name") or "").lower().startswith("nero")), None) or 11.4
    svc = next((p["at"] for p in pois if p.get("kind") == "amenity=toilets"), None) or SVC_U
    fr = _ccw(b["ring"])
    ents = b.get("entrances") or []
    ent, i_full = (ents[0]["at"], ents[0]["edge"]) if ents else (23.79, 3)
    i_ent = _edge_of(pring, fr[i_full], fr[(i_full + 1) % len(fr)])
    n_poi = next((p for p in pois if (p.get("name") or "").lower().startswith("nero")), None)
    i_nero = _edge_of(pring, fr[n_poi["edge"]], fr[(n_poi["edge"] + 1) % len(fr)]) if n_poi else 4

    shared = {i for i in range(len(tring))
              if _edge_of(pring, tring[i], tring[(i + 1) % len(tring)]) is not None}
    tw = walls(tring, None, z0, zT)
    pw = walls(pring, None, z0, zP)

    off_floors = [(VG + LOBBY + k * OFH, OFH, False) for k in range(17)]
    tow_floors = [(VG, LOBBY, True)] + off_floors
    pod_floors = [(VG, PG0, True), (VG + PG0, PG1, False)]
    VB = off_floors[1][0]               # wall-local v: solid band on shared edges, up to floor 2

    # ------------------------------------------------------------------ lod 2: two flat prisms
    if lod == 2:
        m.prism("flat", tring, z0, zT, [], top_mat="flat", color=gl, top_color=rc)
        m.prism("flat", pring, z0, zP, [], top_mat="flat", color=gl, top_color=rc)
        _parapet(m, tring, zT, 1.0, mat="flat", capmat="flat")
        _parapet(m, pring, zP, .95, mat="flat", capmat="flat")
        return

    # ------------------------------------------------------------------ lod 1: flat glass + strips
    if lod == 1:
        for i, (e, w) in enumerate(tw):
            if i in shared:
                m.wall("flat", Wall(w.p, w.q, z0, z0 + VB), color=SOLID)
                m.wall("flat", Wall(w.p, w.q, z0 + VB, zT), color=gl)
                strips = off_floors[1:]
            else:
                m.wall("flat", w, color=gl)
                strips = tow_floors
            for v, fh, gnd in strips:
                m.panel("glass_curtain", w, .06, v + SPH, w.L - .12, fh - SPH - TRH, .02, _tint(gl, 1.0))
        for i, (e, w) in enumerate(pw):
            if _shared_pod(pring, i, tring):
                continue
            m.wall("flat", w, color=gl)
            for v, fh, gnd in pod_floors:
                sv = PLINTH if gnd else PODSPH
                m.panel("glass_curtain", w, .06, v + sv, w.L - .12, fh - sv - TRH, .02,
                        _tint(gl, 1.0 if not gnd else 1.25))
        _lod1_details(m, pw, tring, pring, zg, VG, zT, zP, ent, nero)
        m.polygon("roof_bitumen", tring, zT, color=rc)
        m.polygon("roof_bitumen", pring, zP, color=rc)
        return

    # ------------------------------------------------------------------ lod 0: facades
    for i, (e, w) in enumerate(tw):
        if w.L < 1.2:
            m.wall("flat", w, color=SOLID)
            continue
        if i in shared:
            m.wall("flat", Wall(w.p, w.q, z0, z0 + VB), color=SOLID)
            _curtain(m, w, VB, VG + HT, off_floors[1:], r, gl, sp)
        else:
            _curtain(m, w, 0.0, VG + HT, tow_floors, r, gl, sp)
        if i == 0 and w.L > 8:                           # ATM kiosk on the WSW facade
            _atm(m, w, atm, VG)
    for i, (e, w) in enumerate(pw):
        if w.L < 1.2:
            m.wall("flat", w, color=SOLID)
            continue
        if _shared_pod(pring, i, tring):
            continue                                    # the tower wall closes this side
        skip = []
        if i == i_nero:
            skip.append((NERO_U0, NERO_U1))
        if i == i_ent:
            skip.append((ent - ENT_W / 2 - .2, ent + ENT_W / 2 + .2))
        _curtain(m, w, 0.0, VG + TER, pod_floors, r, gl, sp, skip=skip, sph=PODSPH)
        if i == i_nero:
            _nero(m, w, nero, VG)
        if i == i_ent:
            _entrance(m, w, ent, svc, VG)

    # ------------------------------------------------------------------ roofs
    m.polygon("roof_bitumen", tring, zT, color=rc)
    _gravel_band(m, tring, zT)
    _parapet(m, tring, zT, 1.0)
    m.polygon("roof_bitumen", pring, zP, color=rc)
    _gravel_band(m, pring, zP)
    _parapet(m, pring, zP, .95)
    if lod == 0:
        _roof_kit(m, tring, pring, zT, zP)


# ------------------------------------------------------------------ lod 1 details
def _lod1_details(m, pw, tring, pring, zg, VG, zT, zP, ent, nero):
    i_ent = _edge_of(pring, pring[5], pring[6])
    i_nero = _edge_of(pring, pring[4], pring[5])
    for i, (e, w) in enumerate(pw):
        if _shared_pod(pring, i, tring):
            continue
        if i == i_ent:
            uc = ent
            m.block("metal_dark", w, uc - ENT_W / 2 - .18, VG, .18, ENT_H, 0, .2, STEEL)
            m.block("metal_dark", w, uc + ENT_W / 2, VG, .18, ENT_H, 0, .2, STEEL)
            m.block("metal_dark", w, uc - ENT_W / 2 - .18, VG + ENT_H - .18, ENT_W + .36, .18, 0, .2, STEEL)
            m.panel("glass", w, uc - ENT_W / 2, VG + .05, ENT_W, ENT_H - .3, .04, DOORGL)
            m.block("metal", w, uc - CAN_W / 2, VG + CAN_V, CAN_W, .14, 0, CAN_D, METAL)
            m.block("plastic", w, uc - SIGN_W / 2, VG + SIGN_V0, SIGN_W, SIGN_V1 - SIGN_V0, 0, .12, SIGNB)
        if i == i_nero:
            m.panel("glass_shop", w, NERO_U0, VG + .15, NERO_U1 - NERO_U0, 2.7, .05, SHOPGL)
            m.block("plastic", w, NERO_U0, VG + 2.92, NERO_U1 - NERO_U0, .38, 0, .1, NEROB)
    _parapet(m, tring, zT, 1.0)
    _parapet(m, pring, zP, .95)
    c = np.array(Polygon(tring).representative_point().coords[0])
    m.box("metal_dark", (c[0], c[1], zT + 1.5), (8, 5, 2.6), _rot_of(tring), "#3d4247")


# ------------------------------------------------------------------ lod 0 details
def _entrance(m, w, uc, svc, VG):
    """Steel portal, glass doors with tie-rod canopy, name fascia, service door."""
    ua, ub = uc - ENT_W / 2, uc + ENT_W / 2
    m.block("metal_dark", w, ua - .18, VG, .18, ENT_H, 0, .2, STEEL)
    m.block("metal_dark", w, ub, VG, .18, ENT_H, 0, .2, STEEL)
    m.block("metal_dark", w, ua - .18, VG + ENT_H - .18, ENT_W + .36, .18, 0, .2, STEEL)
    # sidelights + two leaves + head transom
    m.panel("glass", w, ua + .06, VG + .05, (uc - 1.22) - (ua + .06), 2.72, .04, DOORGL)
    m.panel("glass", w, uc + 1.22, VG + .05, (ub - .06) - (uc + 1.22), 2.72, .04, DOORGL)
    m.panel("glass", w, uc - 1.16, VG + .05, 1.1, 2.72, .04, DOORGL)
    m.panel("glass", w, uc + .06, VG + .05, 1.1, 2.72, .04, DOORGL)
    m.panel("glass", w, ua + .06, VG + 2.84, ENT_W - .12, ENT_H - .2 - 2.84, .04, DOORGL)
    for u in (ua + .02, uc - 1.22, uc - .05, uc + 1.18, ub - .06):
        m.block("metal_dark", w, u, VG, .07, 2.8, .02, .12, STEEL)
    m.block("metal_dark", w, ua + .02, VG + 2.76, ENT_W - .08, .08, .02, .12, STEEL)
    for du in (-.62, .27):                               # door pull bars
        m.tube("metal", [w.at(uc + du, VG + 1.05, .12), w.at(uc + du + .35, VG + 1.05, .12)], .022, 6, COP)
    # canopy on two tie rods
    m.block("metal", w, uc - CAN_W / 2, VG + CAN_V, CAN_W, .14, 0, CAN_D, METAL)
    for du in (-CAN_W / 2 + .5, CAN_W / 2 - .5):
        m.tube("metal", [w.at(uc + du, VG + CAN_V + .1, CAN_D - .15),
                         w.at(uc + du, VG + SIGN_V0 + .3, .03)], .03, 6, COP)
    # name fascia with the real name
    m.block("plastic", w, uc - SIGN_W / 2, VG + SIGN_V0, SIGN_W, SIGN_V1 - SIGN_V0, 0, .12, SIGNB)
    s = "ВЕРТИГО"
    h1 = .82
    _text(m, w, uc - _tw(h1, s) / 2, VG + 4.6, h1, s, WHT, .14, .2)
    s2 = "BUSINESS CENTER"
    h2 = .3
    _text(m, w, uc - _tw(h2, s2) / 2, VG + 4.18, h2, s2, WHT, .14, .2)
    # service door (toilets) a little to the side
    m.block("metal_dark", w, svc - .62, VG, .08, 2.3, 0, .1, STEEL)
    m.block("metal_dark", w, svc + .54, VG, .08, 2.3, 0, .1, STEEL)
    m.block("metal_dark", w, svc - .62, VG + 2.22, 1.24, .08, 0, .1, STEEL)
    m.panel("metal_dark", w, svc - .54, VG + .02, 1.08, 2.2, .04, "#565b60")
    m.block("metal", w, svc - .7, VG + 2.34, 1.4, .06, 0, .5, METAL)


def _nero(m, w, uc, VG):
    """Caffè Nero storefront: plinth, posts, glazing, doors, dark fascia with the tenant name."""
    u0, u1 = NERO_U0, NERO_U1
    m.block("metal_dark", w, u0, VG, u1 - u0, .15, 0, .06, "#3a3d40")
    m.panel("glass_shop", w, u0 + .06, VG + .15, u1 - u0 - .12, 2.7, .05, SHOPGL)
    for u in (u0, u0 + 2.9, uc - 1.24, uc + 1.16, u1 - 2.7, u1 - .08):
        m.block("metal_dark", w, u, VG, .08, 2.85, 0, .1, STEEL)
    m.panel("glass", w, uc - 1.16, VG + .15, 1.1, 2.6, .06, DOORGL)
    m.panel("glass", w, uc + .06, VG + .15, 1.1, 2.6, .06, DOORGL)
    m.block("metal_dark", w, uc - .05, VG, .1, 2.75, .02, .12, STEEL)
    for du in (-.55, .42):
        m.tube("metal", [w.at(uc + du, VG + 1.05, .14), w.at(uc + du + .3, VG + 1.05, .14)], .02, 6, COP)
    m.block("metal_dark", w, u0, VG + 2.85, u1 - u0, .07, .02, .12, STEEL)
    m.block("plastic", w, u0, VG + 2.92, u1 - u0, .38, 0, .1, NEROB)
    s = "NERO"
    h = .3
    _text(m, w, uc - _tw(h, s) / 2, VG + 2.96, h, s, WHT, .12, .18)


def _atm(m, w, uc, VG):
    """ATM kiosk standing on the lobby floor in front of the glass."""
    m.block("metal", w, uc - .85, VG, 1.7, 2.5, 0, .55, METAL)
    m.block("metal_dark", w, uc - .85, VG + 2.5, 1.7, .1, 0, .62, METAL)
    m.panel("glass", w, uc - .62, VG + 1.15, 1.24, .62, .57, "#2c3a42")        # screen
    m.panel("lamp", w, uc - .62, VG + 2.28, 1.24, .1, .57, "#cfd6d2")          # lit strip
    m.block("metal_dark", w, uc - .7, VG + .35, 1.4, .06, .55, .6, "#565b60")  # shelf
    m.block("metal_dark", w, uc - .3, VG + .95, .6, .12, .55, .58, "#565b60")  # card slot


def _roof_kit(m, tring, pring, zT, zP):
    """Tower: mech penthouse + AC units + mast. Podium: AC units + skylight."""
    c = np.array(Polygon(tring).representative_point().coords[0])
    ang = _rot_of(tring)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("concrete", (c[0], c[1], zT + .14), (8.6, 5.6, .28), ang, CONC)
    m.box("metal_dark", (c[0], c[1], zT + 1.58), (8, 5, 2.6), ang, "#3d4247")
    for k, du in enumerate((-3.0, -1.2, 2.8)):             # AC units along one roof edge
        _ac(m, c[0] + du * ca - 3.4 * sa, c[1] + du * sa + 3.4 * ca, zT, ang, .9 + .15 * (k % 2))
    m.tube("metal", [(c[0] + 3.4 * ca - 1.6 * sa, c[1] + 3.4 * sa + 1.6 * ca, zT),
                     (c[0] + 3.4 * ca - 1.6 * sa, c[1] + 3.4 * sa + 1.6 * ca, zT + 5.5)], .05, 6, COP)
    m.tube("metal", [(c[0] + 3.4 * ca - 1.6 * sa, c[1] + 3.4 * sa + 1.6 * ca, zT + 3.6),
                     (c[0] + 1.6 * ca - 1.6 * sa, c[1] + 1.6 * sa + 1.6 * ca, zT + 3.6)], .03, 5, COP)
    Q = Polygon(pring)
    for frac in (.12, .38, .62, .86):                      # AC units on the podium terrace
        p = Q.exterior.interpolate(frac, normalized=True)
        q = Q.exterior.interpolate(min(frac + .02, 1.0), normalized=True)
        a = math.atan2(q.y - p.y, q.x - p.x)
        _ac(m, p.x - 2.4 * math.sin(a), p.y + 2.4 * math.cos(a), zP, math.degrees(a), 1.0)
    p = Q.exterior.interpolate(.5, normalized=True)
    m.box("metal", (p.x, p.y, zP + .18), (3.2, 1.6, .36), 20, METAL)
    m.polygon("glass_curtain", [(p.x - 1.5, p.y - .7), (p.x + 1.5, p.y - .7),
                                (p.x + 1.5, p.y + .7), (p.x - 1.5, p.y + .7)], zP + .38, color="#5b6d78")