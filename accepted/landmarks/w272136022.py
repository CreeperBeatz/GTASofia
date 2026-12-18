"""Postbank (универсална банка), Околовръстен път 260, ж.к. Младост 4.
Фото cityphotos/w272136022_1.jpg дава фирмената реда: тъмносини fascia с бялата дума
"Postbank" и оранжеви портали около входовете.

Сградата е контората от 1972 г. (6 етажа, 28 m, building:material=glass): плоска плоча със
стъпаловиден план (две крила, изместени едно спрямо друго), завесена стъклена фасада със
синьо-зелено стъкло и тъмни спандел ленти на всяко етажно ниво, алуминиеви мулиони на ~1.55 m;
бетонен цокъл под нивото на първия етаж - теренът пада ~6 m на югоизток, така че на юг и изток
цокълът е открит; плосък покрив с парупет и климатични инсталации. На южната (ниска) фасада
имма бетонно външно стълбище към входа, до него банкомат на нивото на терена; главният вход е
отвисоко (северозапад), със стъклено предверие и стъла към терена.

Params: wall_color (цьокол), wall_color2 (стъкло), roof_color, accent (оранжевото).
"""
import math
import numpy as np
from ks import Wall, ground, rng
from parts.roofs import flat_roof
from parts.clutter import vent

# ---- colours: 70s blue-green glass, dark anodised mullions, concrete plinth, bank navy/orange
GLASS = "#5f7885"          # blue-green reflective glass of the 70s
GLASS2 = "#647b88"
GLASS3 = "#5b7280"         # a third tone so no two adjacent panes match
REFL = "#7e95a2"           # the odd pane catching the sky
SPAND = "#3c4a52"          # dark spandrel band over the slab (opaque panel, not glass)
SPAND2 = "#46565f"
MULL = "#41474d"           # anodised aluminium mullion, dark enough to read at distance
JOINT = "#7b766e"          # form-tie joints in the plinth
DAMP = "#827d74"           # damp stain at the foot of the plinth
PLINTH = "#918d85"         # board-marks concrete plinth
SILL = "#a5a199"
NAVY = "#20304f"           # Postbank fascia navy (photo)
ORANGE = "#d4562b"         # the orange portal boxes (photo)
WHITE = "#f2f1ec"
STEEL = "#5a5f64"
CONC = "#a8a49c"
CONC2 = "#9b978f"


# ---------------------------------------------------------------- block letters
# stroke font: rectangles in a unit grid (x 0..5, y 0..7), non-overlapping
LAT = {
    "P": [(0, 0, 1, 7), (1, 6, 4, 7), (4, 3, 5, 7), (1, 3, 4, 4)],
    "o": [(0, 0, 1, 5), (4, 0, 5, 5), (1, 4, 4, 5), (1, 0, 4, 1)],
    "s": [(1, 4, 4, 5), (0, 2, 1, 5), (1, 2, 4, 3), (4, 0, 5, 3), (1, 0, 4, 1)],
    "t": [(1, 0, 2, 7), (0, 3, 1, 4), (2, 3, 4, 4), (2, 0, 4, 1)],
    "b": [(0, 0, 1, 7), (1, 4, 4, 5), (4, 0, 5, 5), (1, 0, 4, 1)],
    "a": [(4, 0, 5, 5), (1, 4, 4, 5), (0, 1, 1, 4), (1, 0, 4, 1)],
    "n": [(0, 0, 1, 5), (4, 0, 5, 5), (1, 4, 4, 5)],
    "k": [(0, 0, 1, 7), (1, 2, 2, 4), (2, 3, 3, 4), (3, 4, 4, 5), (4, 5, 5, 7),
          (2, 1, 3, 2), (3, 0, 4, 1), (4, 0, 5, 1)],
}
LATW = {"P": 5, "o": 5, "s": 5, "t": 4, "b": 5, "a": 5, "n": 5, "k": 5}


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


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10, flat=False):
    """Block letters as SOLID prisms standing out of a wall; flat=True draws thin panels (lod1)."""
    s = h / 7.0
    for ch in text:
        g = LAT.get(ch)
        if g:
            for (u0, v0, u1, v1) in g:
                if flat:
                    m.panel(mat, w, u + u0 * s, v + v0 * s, (u1 - u0) * s, (v1 - v0) * s, n, color)
                else:
                    q = _quad_ccw([(u + a * s, v + b * s) for a, b in
                                   ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
                    _prism(m, mat, w, q, n, n + depth, color)
        u += (LATW.get(ch, 4) + 1.4) * s


def text_width(text, h):
    s = h / 7.0
    return sum((LATW.get(c, 4) + 1.4) for c in text) * s - 1.4 * s


def _plinth_joints(m, w, vg):
    """Form-tie joint grid + damp foot stain on the exposed concrete plinth, so the blank
    walls do not read as flat cardboard. Joints stand 3 cm off the wall, the horizontal one
    2 cm further out; nothing overlaps in the same plane."""
    L = w.L
    nj = max(1, int(L // 2.6))
    for k in range(1, nj):
        u = k * L / nj
        m.panel("flat", w, u - .02, .48, .04, max(.1, vg - .78), .03, JOINT)
    if vg > 1.6:
        m.panel("flat", w, .04, vg * .52, L - .08, .05, .05, JOINT)     # one horizontal joint
    m.panel("flat", w, 0, 0, L, .44, .03, DAMP)                          # damp foot stain


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    n_e = len(ring)
    zg, z0, z1 = b.zg, b.z0, b.z1
    levels = max(1, int(b.levels or 6))
    fh = (z1 - .45 - zg) / levels                      # floor height of the glass zone
    accent = P.get("accent") or ORANGE
    plinth = P.get("wall_color") or PLINTH
    glass_a = P.get("wall_color2") or GLASS

    if lod == 2:
        m.prism("flat", ring, z0, z1, top_color=P.get("roof_color") or "#8f9aa0", color=glass_a)
        return

    edges = b.edges or []
    ents = {e["edge"]: e.get("at") for e in (b.entrances or [])}
    pois = [p for p in (b.pois or []) if (p.get("kind") or "").endswith("atm")]
    vg = zg - z0
    rp = rng(b.id, "panes")
    PANE = (GLASS, GLASS2, GLASS3)

    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        w = Wall(p, q, z0, z1)
        L = w.L
        e = edges[i] if i < len(edges) else {}
        # ---- concrete plinth (exposed where the terrain falls below zg)
        m.wall("concrete", w, [], color=plinth)
        if L <= 1.2:
            continue
        m.panel("concrete", w, 0, vg - .18, L, .20, .05, SILL)          # water table line
        if lod == 0:
            _plinth_joints(m, w, vg)
        # ---- curtain wall: opaque spandrel band per slab, vision glass pane by pane.
        # The viewer jitters glass material per ~1.35x2.85 m world cell, so the glass is
        # cut into single bays: the jitter then reads as pane reflections, not holes.
        nb = max(1, int(L // 1.55))
        bw = L / nb
        npz = nb if lod == 0 else max(1, int(L // 4.6))   # lod1: coarser panes, same read from afar
        bwz = L / npz
        for f in range(1, levels):
            m.panel("metal_dark", w, 0, vg + f * fh - .5, L, 1.1, .05,
                    SPAND if (i + f) % 3 else SPAND2)
            for k in range(npz):
                t = rp.random()
                # every 4th bay is real "glass" (lit at night); the rest car_glass so the
                # viewer's per-cell glass jitter does not checkerbomb the whole facade
                mat = "glass" if k % 8 == 3 else "car_glass"
                m.panel(mat, w, k * bwz + .07, vg + f * fh + .6, bwz - .14, fh - 1.1, .04,
                        REFL if t < .08 else rp.choice(PANE))
        # ---- ground floor: shopfront glass + navy Postbank fascia
        m.panel("car_glass", w, .25, vg + .1, L - .5, 3.1, .05, "#54697a")
        m.block("flat", w, 0, vg + 3.2, L, fh - 3.7, 0, .16, NAVY)
        m.block("metal_dark", w, 0, vg + 3.14, L, .06, 0, .18, MULL)
        # ---- mullions over the whole glass zone
        for k in range(nb + 1):
            u = min(max(k * bw, .07), L - .07)
            if lod == 0:
                m.block("metal_dark", w, u - .065, vg, .13, z1 - .45 - zg, 0, .12, MULL)
            else:
                m.panel("metal_dark", w, u - .065, vg, .13, z1 - .45 - zg, .12, MULL)
        m.block("metal_dark", w, 0, z1 - .45 - z0, L, .45, 0, .10, MULL)   # top fascia
        if lod == 0:
            ng = max(1, int(L // 3.1))                                   # shopfront mullions
            for k in range(ng + 1):
                u = min(max(k * L / ng, .07), L - .07)
                m.block("metal_dark", w, u - .06, vg, .12, 3.2, 0, .10, MULL)
            if i == 6:                                                   # louvre vent on the blank east wall
                u = L * .38
                m.panel("metal_dark", w, u - .8, vg + 1.3, 1.6, 1.0, .05, "#3a3f45")
                for s in range(3):
                    m.panel("metal", w, u - .7, vg + 1.42 + s * .28, 1.4, .13, .08, "#6a6f74")
        # ---- the branch wordmark on the four long facades, clear of the portals
        if i in (1, 3, 5, 7) and L > 12:
            txt = "Postbank"
            h = .62
            tw = text_width(txt, h)
            eu = ents.get(i)
            uc = L / 2
            if eu is not None:
                uc = eu - 9.0 if eu >= 12 else eu + 9.0
            uc = min(max(uc, tw / 2 + 1.0), L - tw / 2 - 1.0)
            block_text(m, w, uc - tw / 2, vg + 3.32, txt, h, WHITE,
                       .19 if lod == 0 else .21, depth=.09, flat=(lod == 1))
        # ---- orange portal around the entrance on this wall
        eu = ents.get(i)
        if eu is not None and 3 < eu < L - 3 and e.get("party", 0) < .5:
            for s in (-1, 1):
                m.block("flat", w, eu + s * 2.6 - (.22 if s < 0 else 0), vg, .22, 3.2, .02, .20, accent)
            m.block("flat", w, eu - 2.82, vg + 3.2, 5.64, .22, .02, .20, accent)

    # ---- main entrance on the HIGH side (edge 1, ground meets the floor there)
    if lod < 2:
        w = Wall(ring[1], ring[2], z0, z1)
        eu = min(max(ents.get(1, w.L / 2), 3.0), w.L - 3.0)
        g = ground(*w.at(eu, 0)[:2])
        _vestibule(m, w, eu, vg, g - z0, lod)
        # ---- service stair on the LOW side (edge 3): terrain is ~4 m below the floor
        w3 = Wall(ring[3], ring[4], z0, z1)
        eu3 = min(max(ents.get(3, w3.L / 2), 4.0), w3.L - 4.0)
        g3 = ground(*w3.at(eu3, 0)[:2])
        if zg - g3 > 1.2:
            _stair(m, w3, eu3, vg, g3 - z0, lod)
        # ---- ATM kiosk on edge 5 at street level
        for po in pois:
            if po.get("edge") == 5:
                w5 = Wall(ring[5], ring[6], z0, z1)
                u = min(max(po.get("at", 4.0), 1.0), w5.L - 1.0)
                g5 = ground(*w5.at(u, 0)[:2])
                cx, cy = w5.at(u, 0, .28)[0], w5.at(u, 0, .28)[1]
                m.box("metal_dark", (cx, cy, g5 + 1.15), (1.5, .55, 2.3), w5.angle, "#2c3742")
                m.panel("flat", w5, u - .62, g5 + .8 - z0, 1.24, 1.0, .58, "#10151a")
                m.block("flat", w5, u - .62, g5 + 1.9 - z0, 1.24, .28, .56, .60, NAVY)
        # ---- downpipes on the two east corners
        if lod == 0:
            for i in (4, 6):
                w = Wall(ring[i], ring[(i + 1) % n_e], z0, z1)
                u = w.L - .35
                m.tube("metal", [w.at(u, .2, .10), w.at(u, z1 - .6 - z0, .10)], .07,
                       sides=6, color=STEEL)

    # ---- roof: cool-grey deck, dark zinc fascia over the plaster parapet (70s slab crown)
    flat_roof(m, b, z1, lod, rng(b.id, "roof"), parapet=.55,
              color=P.get("roof_color") or "#6f757a")
    if lod < 2:
        for p, q in zip(ring, ring[1:] + ring[:1]):
            wf = Wall(p, q, z0, z1)
            m.panel("metal_dark", wf, 0, z1 - z0 - .02, wf.L, .50, .18, "#43474c")
    if lod == 0:
        from shapely.geometry import Point
        q = b.poly().buffer(-4.0)
        c = q.representative_point()
        rr = rng(b.id, "pb")
        for k, off in enumerate(((-30, -6), (18, 4), (44, -8))):
            x, y = c.x + off[0], c.y + off[1]
            if not q.contains(Point(x, y)):
                continue
            m.box("roof_metal", (x, y, z1 + 1.0), (4.2, 2.6, 2.0), rr.uniform(0, 30), "#9aa0a4")
            m.box("metal_dark", (x, y, z1 + 2.06), (4.4, 2.8, .12), 0, "#7e8489")
            vent(m, x + 3.0, y - 1.4, z1, rng(b.id, "vent", k), lod)
        # ---- roof-edge fascia sign over the long south facade
        w = Wall(ring[3], ring[4], z0, z1)
        txt = "Postbank"
        h = 1.15
        tw = text_width(txt, h)
        m.block("flat", w, w.L / 2 - tw / 2 - .8, z1 - z0 + .05, tw + 1.6, h + .7, .02, .30, NAVY)
        block_text(m, w, w.L / 2 - tw / 2, z1 - z0 + .4, txt, h, WHITE, .33, depth=.09)


# ---------------------------------------------------------------- entrance / stair
def _vestibule(m, w, u, vg, gv, lod):
    """Glazed vestibule projecting from the wall, canopy, landing and steps down to the ground."""
    wide, hh, p = 4.6, 3.3, 1.35
    m.panel("car_glass", w, u - wide / 2, vg, wide, hh, p, "#4b5c68")
    for s in (-1, 1):                                        # glass sides
        a, b2 = w.at(u + s * wide / 2, vg, 0), w.at(u + s * wide / 2, vg + hh, 0)
        c, d = w.at(u + s * wide / 2, vg + hh, p), w.at(u + s * wide / 2, vg, p)
        m.quad("car_glass", a, b2, c, d, "#4b5c68")
        m.quad("car_glass", d, c, b2, a, "#4b5c68")
        m.tube("metal", [w.at(u + s * (wide / 2 - .06), vg - .05, p - .06),
                         w.at(u + s * (wide / 2 - .06), vg + hh, p - .06)], .06)
    m.block("concrete", w, u - wide / 2 - .9, vg + hh + .12, wide + 1.8, .18, 0, p + .5,
            "#b3afa6")                                       # canopy
    m.block("concrete", w, u - wide / 2 - .3, vg - .13, wide + .6, .13, 0, p + .3,
            "#aaa69d")                                       # landing at floor level
    m.block("metal_dark", w, u - 1.05, vg + .02, .10, 2.5, p - .02, p + .06, MULL)
    m.block("metal_dark", w, u + .95, vg + .02, .10, 2.5, p - .02, p + .06, MULL)
    m.block("metal_dark", w, u - 1.05, vg + 2.5, 2.1, .09, p - .02, p + .06, MULL)
    if lod == 0:
        for u0 in (u - .98, u + .04):                        # two glass door leaves
            m.panel("car_glass", w, u0, vg + .06, .94, 2.4, p + .03, "#39434b")
    drop = vg - gv                                           # landing above the terrain
    if drop > .3:
        ns = max(1, int(round(drop / .17)))
        n0 = p + .3                                          # steps run outwards from the landing
        for k in range(ns):
            za = w.z0 + vg - drop * k / ns
            zb = w.z0 + vg - drop * (k + 1) / ns
            zc = w.z0 + gv - .4
            na, nb = n0 + .30 * k, n0 + .30 * (k + 1)
            ax, ay = w.at(u - 1.6, 0, na)[:2]
            bx, by = w.at(u + 1.6, 0, na)[:2]
            cx, cy = w.at(u + 1.6, 0, nb)[:2]
            dx, dy = w.at(u - 1.6, 0, nb)[:2]
            m.quad("concrete", (ax, ay, za), (bx, by, za), (cx, cy, za), (dx, dy, za), CONC)   # tread
            m.quad("concrete", (bx, by, zb), (bx, by, za), (cx, cy, za), (cx, cy, zb), CONC2)  # riser
            m.quad("concrete", (ax, ay, zb), (ax, ay, za), (bx, by, za), (bx, by, zb), CONC2)
            m.quad("concrete", (ax, ay, zb), (dx, dy, zb), (cx, cy, zb), (bx, by, zb), CONC2)
            m.quad("concrete", (ax, ay, zc), (ax, ay, za), (dx, dy, za), (dx, dy, zc), CONC2)
            m.quad("concrete", (bx, by, zc), (bx, by, za), (cx, cy, za), (cx, cy, zc), CONC2)
        m.block("concrete", w, u - 1.8, gv - .10, 3.6, .10, n0 + .30 * ns, n0 + .30 * ns + .8, CONC)


def _stair(m, w, u, vg, gv, lod):
    """Straight concrete flight from the terrain up to the floor level at the door."""
    z0 = w.z0
    rise = vg - gv
    ns = max(2, int(round(rise / .17)))
    run = .30
    u0 = u - ns * run
    for k in range(ns):
        za = z0 + gv + rise * (k + 1) / ns
        zp = z0 + gv + rise * k / ns
        zc = z0 + gv - .4
        a, b2 = w.at(u0 + run * k, 0, .25), w.at(u0 + run * (k + 1), 0, .25)
        c, d = w.at(u0 + run * (k + 1), 0, 1.75), w.at(u0 + run * k, 0, 1.75)
        m.quad("concrete", (*a[:2], za), (*b2[:2], za), (*c[:2], za), (*d[:2], za), CONC)
        m.quad("concrete", (*b2[:2], zp), (*b2[:2], za), (*c[:2], za), (*c[:2], zp), CONC2)
        m.quad("concrete", (*a[:2], zp), (*a[:2], za), (*b2[:2], za), (*b2[:2], zp), CONC2)
        m.quad("concrete", (*a[:2], zp), (*d[:2], zp), (*d[:2], za), (*a[:2], za), CONC2)
        m.quad("concrete", (*a[:2], zc), (*a[:2], za), (*d[:2], za), (*d[:2], zc), CONC2)
        m.quad("concrete", (*b2[:2], zc), (*b2[:2], za), (*c[:2], za), (*c[:2], zc), CONC2)
    m.block("concrete", w, u - .1, gv - .12, 2.2, .12, .25, 1.75, "#aaa69d")   # landing at the door
    m.block("metal_dark", w, u - 1.0, vg, .10, 2.5, .1, .18, MULL)
    m.block("metal_dark", w, u + 1.0, vg, .10, 2.5, .1, .18, MULL)
    m.panel("car_glass", w, u - .95, vg + .02, 1.9, 2.45, .14, "#4b5c68")
    m.block("concrete", w, u - 1.3, vg + 2.7, 2.6, .14, 0, 1.9, "#b3afa6")     # canopy
    if lod == 0:
        m.tube("metal", [w.at(u0, gv + 1.0, .9), w.at(u, vg + 1.0, .9)], .05, sides=5, color=STEEL)
        for k in range(1, ns, max(1, ns // 3)):                       # handrail posts
            zp = z0 + gv + rise * k / ns
            m.tube("metal", [w.at(u0 + run * k, gv + rise * k / ns, .9),
                             w.at(u0 + run * k, gv + rise * k / ns + 1.0, .9)], .03, sides=5, color=STEEL)