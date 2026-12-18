"""Скай форт / Sky Fort - buл. Tsarigradsko shose, the 202 m / 49 floor office tower
next to Capital Fort and Interexpo (SE of the city, right-hand side of the boulevard).

No photo of the finished tower exists in the dataset, so it is modelled as a
contemporary curtain-wall tower in the language of its neighbours (Capital Fort,
Interexpo): a blue-green glass slab on the mapped rotated-rectangle outline
(44 x 33.5 m, chamfered corners), long axis parallel to the boulevard.

Visible parts, bottom to top:
  * double-height glass lobby (5.6 m) with the main entrance on the SE end
    (main_edge): projecting glass vestibule, white canopy with small lettering,
    platform and steps down to the service road;
  * 48 office floors of 4.04 m: vision glass per bay + a dark spandrel band over
    each slab line + thin vertical mullion fins; one even low-e glass tone per
    facade like the neighbouring towers, a darker tone in the lobby;
  * a 2.5 m dark crown band carrying the white letters "СКАЙ ФОРТ" on the two
    long (SW / NE) faces, light metal coping on top;
  * flat roof with a set-back plant penthouse, cooling units and a light-grey deck.
The NE long face (edge 8) touches a 4 m roof structure next door (party 0.83):
its first floor is blank stone up to the lobby head, glass only above that.

Params: glass_color, spandrel_color, accent (sign letter colour), sign (bool)."""
import math
from shapely.geometry import Polygon
from ks import Wall

# ---- sizes (m)
LOBBY = 5.6          # lobby height
CROWN = 2.48         # crown / parapet band height
SPAND_H = 0.95       # spandrel band over each slab line
BAY = 1.65           # curtain-wall module
VEST_W = 12.0        # entrance vestibule width
VEST_D = 1.7         # vestibule projection
VEST_H = 5.60        # vestibule height (2 cm under the canopy soffit)
CANOPY_D = 3.4       # canopy projection
CANOPY_T = 0.62      # canopy fascia depth - carries the name
NAME = "СКАЙ ФОРТ"

# ---- colours (muted, sun-faded; pure white only on the sign letters)
GLASS_MID = "#76909d"
SPAND = "#39444b"
MULL = "#4b555c"
CROWN_C = "#2c343a"
COPING = "#9aa2a6"
STONE = "#8d897d"
DECK = "#51585d"
PENT = "#7b8489"
PLINTH = "#3a4045"    # dark shadow-gap base under the whole facade
UNIT = "#8a9296"      # cooling units, light galvanised grey on the dark deck
SPANDS = ["#39444b", "#3e4950", "#353f46", "#414c53"]   # slight per-floor spandrel drift
LETTER = "#f2f8fa"
CANOPY = "#cfd4d6"
DOOR = "#22282c"
PAVE = "#a29c90"     # entrance platform, a shade darker than the road paving
RISE = "#6e6960"     # dark shadow line on every step riser


def dark(hexc, f):
    h = hexc.lstrip("#")
    return "#%02x%02x%02x" % tuple(int(int(h[i:i + 2], 16) * f) for i in (0, 2, 4))

PARTY = 8            # NE long face: touches the 4 m roof structure next door
ENTRY = 5            # SE end: main entrance (main_edge in the data)
SIGN_EDGES = (2, 8)  # the two long faces carry the name on the crown

# ---------------------------------------------------- stroke lettering (Cyrillic subset)
GLYPHS = {
    "С": [[(.62, .86), (.30, .93), (.08, .80), (0., .5), (.08, .20), (.30, .07), (.62, .14)]],
    "К": [[(0., 0.), (0., .93)], [(0., .46), (.62, .93)], [(0., .46), (.62, 0.)]],
    "А": [[(0., 0.), (.31, .93), (.62, 0.)], [(.13, .32), (.49, .32)]],
    "Й": [[(0., 0.), (.31, .86), (.62, 0.)], [(.13, .27), (.49, .27)],
          [(.07, 1.16), (.31, 1.04), (.55, 1.16)]],
    "Ф": [[(.31, 0.), (.31, .93)],
          [(.31, .80), (.10, .80), (.02, .5), (.10, .20), (.31, .20)],
          [(.31, .80), (.52, .80), (.60, .5), (.52, .20), (.31, .20)]],
    "О": [[(.31, .93), (.10, .82), (.02, .5), (.10, .18), (.31, .07),
           (.52, .18), (.60, .5), (.52, .82), (.31, .93)]],
    "Р": [[(0., 0.), (0., .93)], [(0., .93), (.40, .93), (.52, .75), (.52, .62), (.40, .46), (0., .46)]],
    "Т": [[(0., .93), (.62, .93)], [(.31, .93), (.31, 0.)]],
}


def _adv(c):
    return .36 if c == " " else .80


def _text_width(s, h):
    return sum(_adv(c) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    """Stroke lettering on wall w, baseline at (u, v), cap height h, n out."""
    x = u
    for ch in s:
        if ch == " ":
            x += _adv(ch) * h
            continue
        for pl in GLYPHS.get(ch, []):
            for a, b in zip(pl, pl[1:]):
                _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h),
                        .15 * h, n, color)
        x += _adv(ch) * h


# ---------------------------------------------------- the tower
def build(b, m, lod, r, P):
    R = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    glass = P.get("glass_color") or GLASS_MID
    glass_lo = dark(glass, .86)                    # lobby glass, a shade under the offices
    spand = P.get("spandrel_color") or SPANDS[0]
    letter = P.get("accent") or LETTER
    sign = P.get("sign", True)

    roof = z1 - CROWN                 # top office floor level
    fh = (roof - (zg + LOBBY)) / 48   # office floor height
    n_f = len(R)

    if lod == 2:                                   # far: one flat block
        m.prism("flat", R, z0, roof, top=True, color=glass, top_color=DECK)
        m.prism("flat", R, roof, z1, color=CROWN_C)
        return

    walls = [Wall(R[i], R[(i + 1) % n_f], z0, z1) for i in range(n_f)]
    bays = [max(1, round(w.L / BAY)) for w in walls]
    bw = [w.L / nb for w, nb in zip(walls, bays)]

    if lod == 1:                                   # near-flat: glass sheet + floor bands
        for i, w in enumerate(walls):
            z_lo = zg + LOBBY if i == PARTY else zg
            m.panel("metal_dark", w, 0, 0, w.L, zg - z0, 0.06, PLINTH)
            m.panel("glass_curtain", w, 0, z_lo - z0, w.L, roof - z_lo, 0.0, glass)
            for k in range(1, 48):
                zf = zg + LOBBY + k * fh
                if zf + SPAND_H > roof:
                    break
                m.panel("metal_dark", w, 0, zf - z0, w.L, SPAND_H, 0.03, spand)
            m.panel("metal_dark", w, 0, roof - z0, w.L, CROWN, 0.04, CROWN_C)
        _entrance(m, walls[ENTRY], zg, z0, z1, letter, sign, lod)
        return

    # ---------------- lod 0: full curtain wall
    for i, w in enumerate(walls):
        L, nb, step = w.L, bays[i], bw[i]
        party = (i == PARTY)
        v_z0 = zg - z0
        vr = roof - z0                            # roof level in wall v units
        # corner post hides the joint between the two faces
        m.block("metal_dark", w, -0.16, v_z0 - 0.4, 0.32, vr - v_z0 + 0.4, 0.02, 0.12, MULL)
        # dark plinth from z0 up to zg: closes the see-through slot where the
        # ground dips below the first-floor level, reads as a shadow-gap base
        m.panel("metal_dark", w, 0, 0.0, L, v_z0, 0.06, PLINTH)

        # lobby: full-height glass, blank stone on the party face
        if party:
            m.panel("concrete", w, 0, v_z0, L, LOBBY, 0.02, STONE)
        else:
            m.panel("glass_curtain", w, 0, v_z0, L, LOBBY, -0.02, glass_lo)
            # transom over the door head so the lobby is not one dead dark band
            # (skipped on the entrance wall, where the vestibule already lines it)
            if i != ENTRY:
                m.panel("metal_dark", w, 0, v_z0 + 2.72, L, 0.14, 0.05, MULL)

        # lobby head band, proud of the mullion fins so it reads as one shelf
        m.panel("metal_dark", w, 0, v_z0 + LOBBY, L, 0.35, 0.12, MULL)

        # office floors: spandrel band + vision glass per bay
        for k in range(48):
            zf = zg + LOBBY + k * fh
            v = zf - z0
            if party and k == 0:
                continue                          # stone takes the whole first floor
            m.panel("metal_dark", w, 0, v, L, min(SPAND_H, roof - zf), 0.03,
                    spand if spand != SPANDS[0] else SPANDS[r.randrange(len(SPANDS))])
            v0 = zf + SPAND_H - z0
            v1 = min(zf + fh, roof) - z0
            if v1 > v0:
                m.panel("glass_curtain", w, 0, v0, L, v1 - v0, -0.02, glass)

        # mullion fins between the bays
        v_m = (zg + LOBBY - z0) if party else v_z0
        for j in range(1, nb):
            m.block("metal_dark", w, j * step - 0.07, v_m, 0.14, vr - v_m, 0.02, 0.09, MULL)

        # crown band + coping
        m.panel("metal_dark", w, 0, roof - z0, L, CROWN, 0.04, CROWN_C)
        m.panel("metal", w, 0, z1 - 0.22 - z0, L, 0.22, 0.06, COPING)
        if sign and i in SIGN_EDGES:
            h = 1.5
            tw = _text_width(NAME, h)
            sign_text(m, w, (L - tw) / 2, roof - z0 + (CROWN - h) / 2 - 0.15, h, NAME, letter, 0.10)

    # ---------------- roof
    m.polygon("flat", R, roof, color=DECK)
    try:
        pent = Polygon(R).buffer(-5.0, join_style=2)
        if not pent.is_empty:
            m.prism("metal", list(pent.exterior.coords)[:-1], roof, z1 - 0.6,
                    top=True, color=PENT)
            c = pent.centroid
            # long axis of the slab and its perpendicular, for placing plant on
            # the deck margin the penthouse ring leaves behind
            dx0, dy0 = R[3][0] - R[2][0], R[3][1] - R[2][1]
            Lng = math.hypot(dx0, dy0) or 1.0
            ax, ay = dx0 / Lng, dy0 / Lng              # along the long faces
            px, py = ay, -ax                          # across them
            ang = math.degrees(math.atan2(ay, ax))
            for t, s, ln in ((-7.0, 14.0, ang), (7.0, -14.0, ang), (-19.2, 0.0, ang + 90)):
                m.box("metal", (c.x + ax * t + px * s, c.y + ay * t + py * s, roof + 1.5),
                      (4.0, 2.6, 2.4), rot=ln, color=UNIT, bottom=False)
    except Exception:
        pass

    _entrance(m, walls[ENTRY], zg, z0, z1, letter, sign, lod)


def _entrance(m, w, zg, z0, z1, letter, sign, lod):
    """Glass vestibule, canopy with lettering, platform and steps (SE end)."""
    L = w.L
    u0 = L / 2 - VEST_W / 2
    a = w.at(u0, 0, 0.0)
    bp = w.at(u0 + VEST_W, 0, 0.0)
    c = w.at(u0 + VEST_W, 0, VEST_D)
    d = w.at(u0, 0, VEST_D)
    ring = [a[:2], bp[:2], c[:2], d[:2]]
    m.prism("glass", ring, zg, zg + VEST_H, top=True, color="#5d7885")
    w2 = Wall(a[:2], bp[:2], z0, z1)              # vestibule front plane
    for uu in (0.0, VEST_W / 2 - 0.11, VEST_W - 0.22):
        m.block("metal_dark", w2, uu, zg - z0, 0.22, VEST_H, 0.0, 0.12, DOOR)
    m.panel("metal_dark", w2, 0, zg + 5.05 - z0, VEST_W, VEST_H - 5.05, 0.06, DOOR)  # header
    m.panel("metal_dark", w2, 0, zg - z0, VEST_W, 0.18, 0.06, DOOR)                  # threshold
    m.panel("flat", w2, VEST_W / 2 - 1.4, zg - z0, 2.8, 2.8, 0.03, DOOR)   # door leaves
    m.panel("metal", w2, VEST_W / 2 - 0.035, zg - z0, 0.07, 2.8, 0.05, COPING)

    # canopy: light soffit plate over a dark fascia that carries the name
    ca = w.at(u0 - 1.0, 0, 0.0)
    cb = w.at(u0 + VEST_W + 1.0, 0, 0.0)
    cc = w.at(u0 + VEST_W + 1.0, 0, CANOPY_D)
    cd = w.at(u0 - 1.0, 0, CANOPY_D)
    m.prism("metal", [ca[:2], cb[:2], cc[:2], cd[:2]], zg + VEST_H + 0.02,
            zg + VEST_H + 0.02 + CANOPY_T, top=True, color=CANOPY)
    w3 = Wall(cd[:2], cc[:2], z0, z1)             # canopy fascia
    m.panel("metal_dark", w3, 0, zg + VEST_H + 0.02 - z0, w3.L, CANOPY_T - 0.06,
            0.03, CROWN_C)
    if sign and lod == 0:
        h = 0.36
        tw = _text_width(NAME, h)
        sign_text(m, w3, (w3.L - tw) / 2,
                  zg + VEST_H + 0.02 + (CANOPY_T - 0.06 - h) / 2 - z0, h, NAME, letter, 0.05)

    # platform and two steps down to the service road, dark riser lines
    hw = VEST_W / 2 + 1.6
    u1, u2 = L / 2 - hw, L / 2 + hw
    pa, pb = w.at(u1, 0, 0.0), w.at(u2, 0, 0.0)
    pc, pd = w.at(u2, 0, 3.0), w.at(u1, 0, 3.0)
    m.prism("paving", [pa[:2], pb[:2], pc[:2], pd[:2]], z0, zg, top=True, color=PAVE)
    prev = zg
    for d0, d1, top in ((3.0, 3.8, zg - 0.30), (3.8, 4.6, zg - 0.60)):
        qa, qb = w.at(u1, 0, d0), w.at(u2, 0, d0)
        qc, qd = w.at(u2, 0, d1), w.at(u1, 0, d1)
        m.prism("paving", [qa[:2], qb[:2], qc[:2], qd[:2]], z0, top, top=True, color=PAVE)
        wr = Wall(qa[:2], qb[:2], z0, z1)         # riser of the step below
        m.panel("concrete", wr, 0, prev - z0 - 0.30, wr.L, 0.30, 0.03, RISE)
        prev = top