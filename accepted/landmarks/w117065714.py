"""Зимна пързалка Славия (Slavia Ice Centre), Красно село.

A single-storey ice-hockey hall on a 45-degree diagonal plot: one big span,
eaves ~18 m (the plot falls 4.5 m towards the north-west), flat roof with a
parapet and a low roof monitor. Visible parts:
  - pale concrete / metal-clad walls on a plinth tone, tall clerestory glass
    band near the eaves with a muted blue accent stripe below it;
  - the glazed entrance vestibule with canopy and the name sign
    "ЗИМНА ПЪРЗАЛКА СЛАВИЯ" on the "Славия" street side (edge 6);
  - workshop / club doors around the yard sides, two tenant shopfronts from
    the map data (edge 5, edge 6);
  - flat roof: parapet, roof monitor with glass strips, vents, AC units.

Params: wall_color, accent, roof_color.
"""
import math
import numpy as np
from ks import Wall, ground

# ---- colours (muted)
WALL = "#d9d5cb"          # pale cladding / plaster
WALL2 = "#c4c0b6"         # pilasters
PLINTH = "#9d968a"
ACCENT = "#3f618a"        # muted Slavia blue stripe
ROOF = "#a9aaa6"          # flat roof, cool grey (was a blank monotone plane)
SEAM = "#96978f"          # standing-seam ribs over the roof
SKYL = "#8296a4"          # roof skylight strips, muted blue-grey
SIGNBOARD = "#31415c"     # entrance sign board: muted Slavia navy
SIGNLETTER = "#efeee6"    # sign letters: off-white
PARAPET = "#a8a59e"
GLASS = "#4d5a66"
FRAME = "#e8e6df"
DOOR = "#4a4e54"
BOARD = "#eceae2"
LETTER = "#274a72"
DARK = "#22252a"

Z_WIN0, Z_WIN1 = 11.7, 13.5     # clerestory band (absolute z)
Z_ACC0, Z_ACC1 = 13.5, 13.95    # blue stripe under the glass
PARA_H = 0.8
ENTR_U0, ENTR_U1 = 3.0, 12.0    # entrance vestibule along edge 6

# ---------------------------------------------------------------- block letters (same mini font as the stadium landmark)
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "Я": [(4, 0, 5, 7), (1, 6, 4, 7), (0, 4, 1, 6), (1, 3, 4, 4),
          [(0, 0), (1.1, 0), (2.1, 3), (1, 3)]],
    "З": [(0, 6, 5, 7), (4, 4, 5, 6), (0, 3, 5, 4), (4, 1, 5, 3), (0, 0, 5, 1)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (2, 7), (3, 2.5), (2, 2.5)],
          [(3, 7), (4, 7), (3, 2.5), (2, 2.5)]],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7)],
    "Ъ": [(0, 5.0, 0.6, 6.4), (0, 4.4, 1.4, 5.0), (1.9, 0, 2.7, 7), (4.1, 0, 4.9, 7), (2.7, 6.3, 4.1, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat"):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                pts = [w.at(a, b, n) for a, b in (q[0], q[1], q[2], q[0], q[2], q[3])]
                m.tri(mat, np.array(pts), None, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ---------------------------------------------------------------- doors
def service_door(m, w, u, gz, lod, r):
    """Plain club / workshop door at ground level."""
    v = gz - w.z0
    if lod == 1:
        m.panel("door", w, u - .7, v, 1.4, 2.5, .03, DOOR)
        return
    m.block("concrete", w, u - .95, v, .22, 2.8, 0, .1, WALL2)
    m.block("concrete", w, u + .73, v, .22, 2.8, 0, .1, WALL2)
    m.block("concrete", w, u - .95, v + 2.58, 1.9, .22, 0, .1, WALL2)
    m.panel("door", w, u - .72, v + .02, 1.44, 2.56, .05, DOOR)
    m.block("concrete", w, u - 1.15, v + 2.8, 2.3, .12, 0, .8, PARAPET)


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0 = b.z0
    ring = [tuple(p[:2]) for p in b.ring]
    n = len(ring)
    z1 = b.z1
    color = P.get("wall_color") or WALL
    acc = P.get("accent") or ACCENT
    rc = P.get("roof_color") or ROOF
    pois = [p for p in (b.pois or []) if p.get("edge") is not None]

    if lod == 2:
        m.prism("flat", ring, z0, z1, top=True, color=color)
        return

    # ---- walls
    for i in range(n):
        w = Wall(ring[i], ring[(i + 1) % n], z0, z1)
        m.wall("plaster", w, [], color=color)
        if lod == 1:
            # clerestory band + stripe as flat panels
            m.panel("glass", w, .3, Z_WIN0 - z0, w.L - .6, Z_WIN1 - Z_WIN0, .03, GLASS)
            m.block("flat", w, 0, Z_ACC0 - z0, w.L, Z_ACC1 - Z_ACC0, 0, .05, acc)
            continue
        L = w.L
        gm = np.asarray([(ring[i][0] + ring[(i + 1) % n][0]) / 2,
                         (ring[i][1] + ring[(i + 1) % n][1]) / 2])
        gmid = ground(*gm)
        # clerestory band in segments; edge 6 breaks where the entrance
        # vestibule + canopy + sign rise into the band (ground there ~5 m up)
        segs = [(0.3, L - .3)]
        if i == 6:
            segs = [(0.3, ENTR_U0 - .7), (ENTR_U1 + .7, L - .3)]
        for s0, s1 in segs:
            if s1 - s0 < 1.2:
                continue
            m.panel("glass", w, s0, Z_WIN0 - z0, s1 - s0, Z_WIN1 - Z_WIN0, .03, GLASS)
            n_m = max(1, round((s1 - s0) / 2.9))
            for k in range(n_m + 1):
                u = min(max(s0 + k * (s1 - s0) / n_m, .3), s1 - .12)
                m.block("pvc", w, u, Z_WIN0 - z0 - .08, .12, Z_WIN1 - Z_WIN0 + .16, .03, .1, FRAME)
            m.block("concrete", w, s0, Z_WIN0 - z0 - .18, s1 - s0, .18, 0, .12, WALL2)   # sill
            m.block("concrete", w, s0, Z_WIN1 - z0, s1 - s0, .2, 0, .12, WALL2)          # head
            m.block("flat", w, s0, Z_ACC0 - z0, s1 - s0, Z_ACC1 - Z_ACC0, 0, .06, acc)   # blue stripe
        # pilasters between the windows and the eaves
        n_p = max(1, round(L / 8.0))
        for k in range(n_p):
            u = (k + .5) * L / n_p
            m.block("plaster", w, u - .3, Z_ACC1 - z0 + .15, .6, ((z1 - z0) - PARA_H - .1) - (Z_ACC1 - z0 + .15),
                    0, .1, WALL2)
        # parapet + coping
        m.block("plaster", w, 0, z1 - z0 - PARA_H, L, PARA_H, 0, .1, color)
        m.block("concrete", w, 0, z1 - z0 - .12, L, .12, 0, .2, PARAPET)
        # plinth hint where the ground is high enough to see it
        if gmid > z0 + 1.2:
            m.block("plaster", w, 0, gmid - z0 - .05, L, .55, 0, .07, PLINTH)

    # ---- flat roof: standing-seam ribs break up the big grey plane
    m.polygon("roof_bitumen", ring, z1, (), rc)
    from shapely.geometry import Polygon, LineString
    Pp = Polygon(ring)
    p = Pp.representative_point()
    A45 = math.radians(45)
    CA45, SA45 = math.cos(A45), math.sin(A45)

    def RW(u, v):                                   # roof frame (45 deg) -> world
        return (p.x + u * CA45 - v * SA45, p.y + u * SA45 + v * CA45)

    def band(a0, b0, a1, b1, wd, hgt, zc, col, mat="metal"):
        """Box along the roof-frame segment (a0,b0)-(a1,b1), clipped to plan."""
        it = Pp.intersection(LineString([RW(a0, b0), RW(a1, b1)]))
        for g in getattr(it, "geoms", [it]):
            if g.is_empty or g.length < 2.5:
                continue
            (x0, y0), (x1, y1) = g.coords[0], g.coords[-1]
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            m.box(mat, ((x0 + x1) / 2, (y0 + y1) / 2, z1 + zc), (g.length, wd, hgt), ang, col)

    u = -66.0                                       # seams across the whole roof
    while u <= 66.01:
        band(u, -80, u, 80, .16, .22, .07, SEAM)
        u += 5.5
    if lod == 0:
        # two long skylight strips flanking the monitor
        for s in (-1, 1):
            band(-34, s * 13, 34, s * 13, 2.8, .30, .13, PARAPET)
            band(-33.6, s * 13, 33.6, s * 13, 2.3, .10, .34, SKYL, "glass")
        # roof monitor along the long (45 deg) axis
        m.box("plaster", (p.x, p.y, z1 + 1.0), (34, 11, 2.0), 45, WALL2)
        for s in (-1, 1):
            cx = p.x - s * 5.6 * SA45
            cy = p.y + s * 5.6 * CA45
            m.box("glass", (cx, cy, z1 + 1.1), (30, .12, 1.1), 45, GLASS)
        m.box("concrete", (p.x, p.y, z1 + 2.1), (35, 12, .22), 45, PARAPET)
        for k in range(5):
            x = p.x + math.cos(k * 1.9 + .4) * 26
            y = p.y + math.sin(k * 1.9 + .4) * 20
            if Pp.contains(Polygon([(x - .6, y - .6), (x + .6, y - .6), (x + .6, y + .6), (x - .6, y + .6)])):
                m.box("metal", (x, y, z1 + .5), (1.1, 1.1, 1.0), k * 37, "#8f8e88")
        for k in range(3):
            x = p.x + math.cos(k * 2.4 + 1.2) * 34
            y = p.y + math.sin(k * 2.4 + 1.2) * 26
            if Pp.contains(Polygon([(x - 1.4, y - 1.0), (x + 1.4, y - 1.0), (x + 1.4, y + 1.0), (x - 1.4, y + 1.0)])):
                m.box("metal_dark", (x, y, z1 + .8), (2.6, 1.8, 1.6), 20 + k * 15, "#84817a")

    # ---- entrance vestibule on the "Славия" street side (edge 6, near its first vertex)
    w6 = Wall(ring[6], ring[7], z0, z1)
    L6 = w6.L
    u0, u1 = ENTR_U0, ENTR_U1                # vestibule along the wall
    gz = ground(*w6.at(u0 + 1, 0)[:2])
    vf = gz - z0
    if lod == 1:
        m.panel("glass_shop", w6, u0, vf, u1 - u0, 3.6, 1.5, GLASS)
        m.block("concrete", w6, u0 - .4, vf + 3.6, u1 - u0 + .8, .35, 0, 2.0, PARAPET)
    else:
        d = 1.6                               # depth out from the wall
        h = 3.8
        # side walls (glass), front (glass with door), roof slab
        m.block("glass_shop", w6, u0, vf, .12, h, 0, d, GLASS)
        m.block("glass_shop", w6, u1 - .12, vf, .12, h, 0, d, GLASS)
        m.panel("glass_shop", w6, u0 + .12, vf, u1 - u0 - .24, h, d - .06, GLASS)
        m.block("door", w6, u0 + 2.2, vf, 2.2, 2.5, d - .02, d + .04, DOOR)   # double door
        m.block("pvc", w6, u0 + 3.25, vf, .1, 2.5, d, d + .06, FRAME)
        m.block("concrete", w6, u0 - .5, vf + h, u1 - u0 + 1.0, .3, 0, d + .5, PARAPET)  # canopy
        m.block("concrete", w6, u0 - .5, vf + h - .18, u1 - u0 + 1.0, .18, d + .3, d + .5, color)
        for k in range(2):                                                            # steps down
            m.block("concrete", w6, u0 + 1.6 - .3 * k, vf - .16 * (k + 1), u1 - u0 - 3.2 + .6 * k, .16,
                    d, d + 1.0 - .5 * k, "#aca89e")

    # name sign: navy board + off-white letters, centred over the doors
    # and fully clear of the clerestory band / stripe (top 13.95 m)
    txt = "ЗИМНА ПЪРЗАЛКА СЛАВИЯ"
    hh = .72                                   # 18 * hh ~= 13 m wide
    tw = text_width(txt, hh)
    uc = (u0 + u1) / 2
    su = min(max(uc - tw / 2, .6), L6 - tw - .6)
    vb = 14.05 - z0                            # board bottom, above the stripe
    m.block("flat", w6, su - .55, vb, tw + 1.1, hh + .85, 0, .12, SIGNBOARD)
    block_text(m, w6, su, vb + .42, txt, hh, SIGNLETTER, .18)

    # ---- service doors round the yard sides
    doors = {1: .5, 2: .45, 4: .55, 7: .5, 0: .5}
    for ei, fr in doors.items():
        w = Wall(ring[ei], ring[(ei + 1) % n], z0, z1)
        gm = np.asarray([(ring[ei][0] + ring[(ei + 1) % n][0]) / 2,
                         (ring[ei][1] + ring[(ei + 1) % n][1]) / 2])
        service_door(m, w, fr * w.L, ground(*gm), lod, r)

    # ---- tenant shopfronts / signs from the map data
    if lod == 0:
        from parts.shops import shopfront
        for p_ in pois:
            ei = p_["edge"]
            w = Wall(ring[ei], ring[(ei + 1) % n], z0, z1)
            u = p_["at"]
            if u < 3 or u > w.L - 3:
                continue
            gm = np.asarray(w.at(u, 0)[:2])
            gz = ground(*gm)
            if p_["kind"] == "shop=paint":
                shopfront(m, w, u - 3.0, u + 3.0, gz - z0, 3.0, lod, r, kind="shop")
            else:
                # workshop: door + small fascia sign with the tenant name
                v = gz - z0
                m.panel("door", w, u - .8, v, 1.6, 2.4, .04, DOOR)
                nm = p_.get("name")
                if nm:
                    hh = .5
                    tw = text_width(str(nm).upper(), hh)
                    m.block("flat", w, u - tw / 2 - .3, v + 2.7, tw + .6, hh + .5, 0, .08, BOARD)
                    block_text(m, w, u - tw / 2, v + 2.95, str(nm).upper(), hh, LETTER, .12)