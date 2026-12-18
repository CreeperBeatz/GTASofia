"""Телевизионна кула „София“ - the Sofia TV tower at the Stanyan tsitsa crossroads (бул. Драган Цанков 2).

A 1959-1961 slip-formed concrete television tower (architect Любен Попдонев), one of Sofia's
landmarks. The data gives the whole complex: a 9.2 m three-storey technical podium wrapping
two sides of the lot (w1118119320), the slim square shaft 13.4 x 14.1 m rising to +35.3 m
(w159638615), a cross-shaped crown platform +34.8..41.1 m (w388116781) carrying the ring of
satellite dishes, a round drum +40.6..46.9 m (w388116782) with more dishes, and the red-white
lattice mast up to +106 m (w388116783).

The shaft reads as white sun-bleached concrete: full-height white ribs with recessed columns of
small square windows and flush terracotta-red panels between them, 12 storeys. The crown and
drum are pale concrete with a railing and a crowded ring of white dishes; the mast is a grey
lattice that turns red and white in its last metres under the tip antenna.

Params: wall_color (shaft concrete), accent (red panels), roof_color (podium roof)."""
import math
from ks import Wall, Opening

WHITE = "#dcd7cb"          # sun-bleached concrete: ribs, shaft, crown
RED = "#b0604c"            # terracotta-red panels between the ribs
WHITE2 = "#e6e1d5"         # brighter rib tops
GREY = "#c9c5bb"           # drum, podium
DARK = "#3c3a36"           # window glass in shadow, slots
GLASS = "#5d6d79"          # glass that catches the sky
MAST = "#8f8d88"           # galvanised lattice
MAST2 = "#b03a30"          # aviation red
WHITE3 = "#d8d5cd"         # aviation white
DISH = "#e3e0d8"           # satellite dishes
DISH2 = "#cfd2d2"
PODIUM = "#cfcac1"
PODF = "#e6e2d8"           # window surrounds and string course on the podium
ROOF = "#807b70"
RAIL = "#9aa0a0"

Z_POD = 9.2                # podium top above ground floor
Z_SHAFT = 35.3             # shaft top
Z_CROWN0, Z_CROWN1 = 34.8, 41.1
Z_DRUM0, Z_DRUM1 = 40.6, 46.9
Z_MAST1 = 106.0            # tip of the mast
STOREYS = 12
SH = (Z_SHAFT - 1.2) / STOREYS        # storey height of the shaft

# facade pattern of the shaft: (kind, weight) fractions of the face length
PAT = [("rib", 7), ("red", 17), ("rib", 3), ("win", 13), ("rib", 3), ("red", 17),
       ("rib", 3), ("win", 13), ("rib", 3), ("red", 17), ("rib", 7)]
PAT_TOT = sum(w for _, w in PAT)


def _parts(b):
    return {p["id"]: [tuple(q[:2]) for q in p["ring"]] for p in (b.parts or [])}


def _ctr(rg):
    return (sum(p[0] for p in rg) / len(rg), sum(p[1] for p in rg) / len(rg))


def _dish(m, cx, cy, z, a, rad, size, color, back=1.0, tilt=0.0):
    """A satellite dish on a vertical mast face: shallow cone opening away from the tower,
    tilted upwards by `tilt` radians so the ring also reads from above (as in the photos)."""
    nx, ny = math.cos(a), math.sin(a)
    ux, uy = -ny, nx                                   # horizontal tangent
    ct, st = math.cos(tilt), math.sin(tilt)
    dn = (nx * ct, ny * ct, st)                        # dish axis: out and up
    vv = (-st * uy, st * ux, ct)                       # in-plane "up" of the dish
    c = (cx + nx * rad, cy + ny * rad, z)
    segs = 8
    ring = []
    for k in range(segs + 1):
        t = 2 * math.pi * k / segs
        ring.append((c[0] + dn[0] * .22 * size + ux * size * math.cos(t) + vv[0] * size * math.sin(t),
                     c[1] + dn[1] * .22 * size + ux * size * math.cos(t) + vv[1] * size * math.sin(t),
                     c[2] + dn[2] * .22 * size + vv[2] * size * math.sin(t)))
    tris = [(c, ring[k + 1], ring[k]) for k in range(segs)]
    m.tri("plastic", [p for t in tris for p in t], color=color)
    # back cone + strut back to the drum / crown
    m.tube("metal_dark", [(cx + nx * (rad - back), cy + ny * (rad - back), z), c], .05, 4, MAST)


def _lattice(m, cx, cy, z0, z1, hw0, hw1, seg, color, sides=4, legs=True):
    """Tapered 4-leg lattice mast: legs + horizontal rings + diagonals."""
    n = max(2, int(round((z1 - z0) / seg)))
    zs = [z0 + (z1 - z0) * k / n for k in range(n + 1)]
    hws = [hw0 + (hw1 - hw0) * k / n for k in range(n + 1)]
    if legs:
        for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            pts = [(cx + sx * hws[k], cy + sy * hws[k], zs[k]) for k in range(n + 1)]
            m.tube("metal", pts, .10, 5, color)
    for k in range(n + 1):
        h = hws[k]
        ring = [(cx + h, cy + h, zs[k]), (cx - h, cy + h, zs[k]), (cx - h, cy - h, zs[k]), (cx + h, cy - h, zs[k])]
        for i in range(4):
            m.tube("metal", [ring[i], ring[(i + 1) % 4]], .06, 4, color)
        if k < n:
            h2 = hws[k + 1]
            ring2 = [(cx + h2, cy + h2, zs[k + 1]), (cx - h2, cy + h2, zs[k + 1]),
                     (cx - h2, cy - h2, zs[k + 1]), (cx + h2, cy - h2, zs[k + 1])]
            for i in range(4):
                m.tube("metal", [ring[i], ring2[(i + 1) % 4]], .05, 4, color)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    wc = P.get("wall_color") or WHITE
    rc = P.get("accent") or RED
    podc = P.get("roof_color") or ROOF
    parts = _parts(b)
    m.cover(b.id)
    shaft = parts.get("w159638615")
    crown = parts.get("w388116781")
    drum = parts.get("w388116782")
    pod = parts.get("w1118119320")
    sc = _ctr(shaft) if shaft else _ctr(ring)

    # ------------------------------------------------------------ far away: massing only
    if lod == 2:
        if pod:
            m.prism("flat", pod, z0, zg + Z_POD, color=PODIUM, top_mat="flat", top_color=podc)
        if shaft:
            m.prism("flat", shaft, z0, zg + Z_SHAFT, color=wc, top_mat="flat", top_color=wc)
        if crown:
            m.prism("flat", crown, zg + Z_CROWN0, zg + Z_CROWN1, color=wc, top_mat="flat", top_color=wc)
        if drum:
            m.prism("flat", drum, zg + Z_DRUM0, zg + Z_DRUM1, color=GREY, top_mat="flat", top_color=GREY)
        m.prism("flat", [(sc[0] - 1.0, sc[1] - 1.0), (sc[0] + 1.0, sc[1] - 1.0),
                         (sc[0] + .4, sc[1] + .4), (sc[0] - .4, sc[1] + .4)],
                zg + Z_DRUM1, z1, color=MAST, top_mat="flat", top_color=MAST2)
        return

    vz = zg - z0                            # v of the ground-floor level on walls that start at z0

    # ------------------------------------------------------------ podium: 3 storeys, flat roof
    if pod:
        zp = zg + Z_POD - z0
        m.prism("plaster", pod, z0, zg + Z_POD, color=PODIUM, top_mat="flat", top_color=podc)
        for i in range(len(pod)):
            w = Wall(pod[i], pod[(i + 1) % len(pod)], z0, zg + Z_POD)
            if w.L < 2.0:
                continue
            m.block("plaster", w, 0, zp - .45, w.L, .45, 0, .14, GREY)             # parapet band
            n = max(1, round(w.L / 3.6))
            for k in range(n):
                cu = (k + .5) * w.L / n
                for j in range(3):
                    vv = vz + .9 + j * 3.0
                    if lod == 0:
                        m.panel("glass", w, cu - .7, vv, 1.4, 1.7, .03, DARK)
                        m.block("plaster", w, cu - .84, vv - .05, .14, 1.9, 0, .08, PODF)
                        m.block("plaster", w, cu + .7, vv - .05, .14, 1.9, 0, .08, PODF)
                        m.block("plaster", w, cu - .84, vv + 1.7, 1.68, .14, 0, .08, PODF)
                        m.block("plaster", w, cu - .84, vv - .17, 1.68, .12, 0, .10, PODF)
                    else:
                        m.panel("flat", w, cu - .6, vv, 1.2, 1.5, .03, DARK)
            for j in range(2):                                    # string course between floors
                m.block("plaster", w, 0, vz + 2.86 + j * 3.0, w.L, .16, 0, .05, PODF)
        if lod == 0:
            # roof plant: boxes and a vent so the roof is not an empty slab
            for (bx, by, s) in ((4379.2, -75.0, 1.2), (4377.5, -73.5, .9), (4360.0, -95.0, 1.1)):
                m.prism("concrete", [(bx, by), (bx + s, by), (bx + s, by + .7 * s), (bx, by + .7 * s)],
                        zg + Z_POD, zg + Z_POD + .6, color=GREY, top_mat="concrete", top_color=GREY)
            m.tube("metal", [(4350.7, -90.9, zg + Z_POD), (4350.7, -90.9, zg + Z_POD + 1.3)], .09, 5, RAIL)

    # ------------------------------------------------------------ the shaft
    H_SHAFT = zg + Z_SHAFT - z0
    if lod == 0:
        for i in range(len(shaft)):
            w = Wall(shaft[i], shaft[(i + 1) % len(shaft)], z0, zg + Z_SHAFT)
            if w.L < 1.2:
                continue
            ops = []
            seg = []
            acc = 0.0
            for kind, wt in PAT:
                u0 = acc / PAT_TOT * w.L
                u1 = (acc + wt) / PAT_TOT * w.L
                seg.append((kind, u0, u1))
                if kind == "win":
                    for k in range(1, STOREYS):
                        ops.append(Opening((u0 + u1) / 2 - .55, vz + k * SH + .7, 1.1, 1.5, .22))
                acc += wt
            m.wall("concrete", w, ops, wc)
            for kind, u0, u1 in seg:
                if kind == "red":
                    m.block("concrete", w, u0 + .06, vz + .1, u1 - u0 - .12, H_SHAFT - vz - .5, 0, .05, rc)
                elif kind == "rib":
                    m.block("concrete", w, u0, vz + .1, u1 - u0, H_SHAFT - vz - .3, 0, .16, WHITE2)
            # glazing behind the window openings, per storey
            for kind, u0, u1 in seg:
                if kind != "win":
                    continue
                for k in range(1, STOREYS):
                    cu, cv = (u0 + u1) / 2, vz + k * SH + .7
                    m.panel("glass", w, cu - .55, cv, 1.1, 1.5, -.16, GLASS if (k + i) % 3 else DARK)
                    m.block("concrete", w, cu - .62, cv - .1, 1.24, .1, 0, .05, WHITE2)
                    m.block("concrete", w, cu - .62, cv + 1.5, 1.24, .1, 0, .05, WHITE2)
        # entrance porch on the face turned to the crossroads (SW)
        best, bv = None, -1
        for i in range(len(shaft)):
            w = Wall(shaft[i], shaft[(i + 1) % len(shaft)], z0, zg + 4)
            nx, ny = w.n
            v = -(nx + ny)
            if v > bv:
                bv, best = v, w
        w = best
        cu = w.L / 2
        m.block("concrete", w, cu - 1.9, vz + .1, 3.8, 3.3, 0, .30, WHITE2)        # porch frame
        m.panel("door", w, cu - 1.1, vz + .2, 2.2, 2.7, .12, DARK)
        m.block("concrete", w, cu - 1.5, vz + 3.5, 3.0, .25, .30, 1.1, GREY)       # canopy
        # cornice shelf where the head begins
        for i in range(len(shaft)):
            w = Wall(shaft[i], shaft[(i + 1) % len(shaft)], z0, zg + Z_SHAFT)
            if w.L < 1.2:
                continue
            m.block("concrete", w, 0, vz + H_SHAFT - .9, w.L, .9, 0, .30, WHITE2)
    else:
        m.prism("concrete", shaft, z0, zg + Z_SHAFT, color=wc, top_mat="concrete", top_color=wc)
        for i in range(len(shaft)):
            w = Wall(shaft[i], shaft[(i + 1) % len(shaft)], z0, zg + Z_SHAFT)
            if w.L < 1.2:
                continue
            acc = 0.0
            for kind, wt in PAT:
                u0, u1 = acc / PAT_TOT * w.L, (acc + wt) / PAT_TOT * w.L
                if kind == "red":
                    m.panel("concrete", w, u0 + .06, vz + .1, u1 - u0 - .12, H_SHAFT - vz - .5, .02, rc)
                acc += wt
            for k in range(1, STOREYS):
                m.panel("glass", w, w.L * .32, vz + k * SH + .7, w.L * .36, 1.5, .02, GLASS)

    # ------------------------------------------------------------ crown: cross platform + railing
    if crown:
        m.prism("concrete", crown, zg + Z_CROWN0, zg + Z_CROWN1, color=wc,
                top_mat="concrete", top_color=wc)
        for i in range(len(crown)):
            w = Wall(crown[i], crown[(i + 1) % len(crown)], zg + Z_CROWN1 - .05, zg + Z_CROWN1 + .95)
            if w.L < 1.0:
                continue
            if lod == 0:
                m.block("metal", w, 0, .75, w.L, .08, .18, .26, RAIL)              # railing top rail
                m.block("metal", w, 0, .0, w.L, .12, .10, .18, RAIL)               # parapet kick
                n = max(2, round(w.L / .5))
                for k in range(n):
                    m.block("metal", w, (k + .5) * w.L / n - .02, 0, .04, .78, .18, .24, RAIL)
            else:
                m.panel("metal", w, 0, .3, w.L, .65, .2, RAIL)
        # ring of dishes at the top of the head, clear of the crown arms
        cc = _ctr(crown)
        for k in range(16):
            a = 2 * math.pi * k / 16 + .3
            rad = 8.6
            _dish(m, cc[0], cc[1], zg + 42.2 + (k % 3) * 1.15, a, rad,
                  1.2 + .7 * ((k * 7) % 3) / 2, DISH if k % 2 else DISH2, back=4.8, tilt=.42)

    # ------------------------------------------------------------ drum with its own dishes
    if drum:
        m.prism("concrete", drum, zg + Z_DRUM0, zg + Z_DRUM1, color=GREY,
                top_mat="concrete", top_color=GREY)
        cc = _ctr(drum)
        for k in range(8):
            a = 2 * math.pi * k / 8 + .15
            _dish(m, cc[0], cc[1], zg + 41.2 + (k % 4) * 1.0, a, 5.3,
                  .9 + .5 * ((k * 5) % 3) / 2, DISH2 if k % 2 else DISH, back=1.4, tilt=.55)

    # ------------------------------------------------------------ mast: lattice, then red/white
    zm0, zm1 = zg + Z_DRUM1, z1
    lat1 = zm0 + (zm1 - zm0) * .80
    if lod == 0:
        _lattice(m, sc[0], sc[1], zm0, lat1, 1.5, .55, 4.6, MAST)
        for k in range(4):                                                  # small platforms
            z = zm0 + 6 + k * 9
            h = 1.5 - (z - zm0) / (lat1 - zm0) * .95 + .5
            m.prism("metal", [(sc[0] - h, sc[1] - h), (sc[0] + h, sc[1] - h),
                              (sc[0] + h, sc[1] + h), (sc[0] - h, sc[1] + h)],
                    z, z + .12, color=RAIL, top_mat="metal", top_color=RAIL)
    else:
        _lattice(m, sc[0], sc[1], zm0, lat1, 1.5, .55, 12.0, MAST)
    # red-white aviation bands on the last metres, then the tip
    nb = 4
    for k in range(nb):
        za, zb = lat1 + (zm1 - lat1) * k / nb, lat1 + (zm1 - lat1) * (k + 1) / nb
        m.tube("metal", [(sc[0], sc[1], za), (sc[0], sc[1], zb)], .30 - .12 * k / nb, 6,
               MAST2 if k % 2 else WHITE3)
    m.tube("metal", [(sc[0], sc[1], zm1), (sc[0], sc[1], zm1 + 2.2)], .07, 4, MAST2)
    if lod == 0:
        m.tri("light_red", [(sc[0], sc[1], zm1 + 2.2), (sc[0] - .12, sc[1], zm1 + 1.9), (sc[0], sc[1] - .12, zm1 + 1.9)])