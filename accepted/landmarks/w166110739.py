"""Метрополитън Хотел София, бул. Цариградско шосе 64 (w166110739).

The 13-storey Metropolitan hotel tower (photo cityphotos/w166110739_1.jpg,
panoramio 2008): a red clinker-brick tower on an irregular plan, 46 m high.
What the photo shows, edge by edge (ring is counter-clockwise, the camera
stands SSE of the south corner):

* edges 8..14 (ESE side, along Цариградско шосе): red clinker with rows of
  narrow recessed windows, and the whole upper volume CANTILEVERS ~2.4 m over
  a 3-storey podium (dark soffit with wall-washer lights); the top storey is a
  blue glass curtain wall that wraps the north corner; the south end (edge 8)
  starts with a blank red pier by the corner.
* edge 7 (SSW end cap, the face the photo looks at): a silver aluminium-panel
  volume (0.45 m proud) from the podium roof to 45 m, panel joints ~1.7 x 1.5 m;
  at its west end (corner H) a stack of curved silver balcony visors, one per
  floor 4..13, bulging out of the red wall like half-cylinders with a thin
  railing above; at its east end a dark recessed joint before the corner.
* edges 0..6 (WSW/W side): plain red clinker, no windows.
* top: a red parapet band above the silver volume carrying the white
  "METROPOLITAN" letters with the red/white logo mark above them, "HOTEL"
  small on the silver below. Flat roof behind, small stair bulkhead.
* ground: red podium; main entrance (data: edge 4) glazed with a canopy.

Params: wall_color (red clinker), accent (silver), roof_color."""
import math
import numpy as np
from ks import Wall, Opening
from parts.windows import window

RED = "#a04a37"          # sun-lit clinker brick, photo
SIL = "#c7c9ca"          # aluminium panel volume
SIL_J = "#93989b"        # panel joints
DARK = "#565b60"         # recessed joint, soffit
GLASS_D = "#2e3d49"      # balcony recess glass
GLASS = "#5d7484"        # office glass, same at every lod
BLUE = "#4f7ea0"         # top-storey curtain glass
MULL = "#3c4a55"
WHITE = "#e9e9e7"
LOGO_R = "#b03028"
ROOF = "#43464a"
COPING = "#9aa0a3"
FRAME = "#3a3f44"
CANOPY = "#4c5054"

CANT = 2.4               # cantilever of the ESE upper volume over the podium
SIL_OFF = 0.45           # silver volume proud of the brick wall
BAND_OFF = 0.52          # sign parapet band
BLUE_H = 3.55            # top-storey curtain wall height
BAND_H = 2.9             # parapet / sign band height (logo + 2 lines of text)

# stroke glyphs, unit cap height 1.0, x 0..W (straight segments only)
GLYPH = {
    "M": (.72, [(0, 0, 0, 1), (0, 1, .36, .18), (.36, .18, .72, 1), (.72, 1, .72, 0)]),
    "E": (.56, [(0, 0, 0, 1), (0, 1, .56, 1), (0, .5, .44, .5), (0, 0, .56, 0)]),
    "T": (.64, [(0, 1, .64, 1), (.32, 1, .32, 0)]),
    "R": (.60, [(0, 0, 0, 1), (0, 1, .48, 1), (.48, 1, .48, .55), (.48, .55, 0, .55), (.30, .55, .60, 0)]),
    "O": (.68, [(0, .18, 0, .82), (0, .82, .14, 1), (.14, 1, .54, 1), (.54, 1, .68, .82),
                (.68, .82, .68, .18), (.68, .18, .54, 0), (.54, 0, .14, 0), (.14, 0, 0, .18)]),
    "P": (.58, [(0, 0, 0, 1), (0, 1, .46, 1), (.46, 1, .46, .52), (.46, .52, 0, .52)]),
    "L": (.52, [(0, 1, 0, 0), (0, 0, .52, 0)]),
    "I": (.12, [(.06, 1, .06, 0)]),
    "N": (.66, [(0, 0, 0, 1), (0, 1, .66, 0), (.66, 0, .66, 1)]),
    "A": (.66, [(0, 0, .33, 1), (.33, 1, .66, 0), (.13, .42, .53, .42)]),
    "H": (.66, [(0, 0, 0, 1), (.66, 0, .66, 1), (0, .5, .66, .5)]),
}


def _text(m, w, u, v, h, s, color, n=.03, t=.13):
    """Flat stroke lettering on a wall plane at n metres out; returns width."""
    x = u
    for ch in s:
        g = GLYPH.get(ch)
        if g:
            gw, segs = g
            for x0, y0, x1, y1 in segs:
                a, b = (x + x0 * h, v + y0 * h), (x + x1 * h, v + y1 * h)
                dx, dy = b[0] - a[0], b[1] - a[1]
                Ln = math.hypot(dx, dy) or 1.0
                px, py = -dy / Ln * t * h / 2, dx / Ln * t * h / 2
                m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
                       w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)
            x += (gw + .16) * h
        else:
            x += .38 * h
    return x - u


def _quad(m, mat, a, b, c, d, color, want):
    """One quad a,b,c,d with the normal flipped to point along `want` (3-tuple)."""
    nrm = np.cross(np.subtract(b, a), np.subtract(c, b))
    if float(np.dot(nrm, want)) < 0:
        a, b, c, d = a, d, c, b
    m.quad(mat, a, b, c, d, color)


def _tint(c, k):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join("%02x" % max(0, min(255, round(x * k))) for x in v)


def build(b, m, lod, r, P):
    red = P.get("wall_color") or RED
    sil = P.get("accent") or SIL
    roof_c = P.get("roof_color") or ROOF
    R = [tuple(p[:2]) for p in b.ring]
    n = len(R)
    zg, z0, z1 = b.zg, b.z0, b.z1
    FL = b.storey
    POD = zg + 3 * FL                 # podium roof / cantilever soffit / silver base
    SLV = z1 - 0.85                   # top of the silver volume (45.0)
    BLUE0 = z1 - BLUE_H               # top storey curtain glass starts
    BAND1 = SLV + BAND_H
    E = b.edges
    L = {e["i"]: e["len"] for e in E}
    NRM = {e["i"]: np.asarray(e["normal"], float) for e in E}

    def wall(i, zz0, zz1, off=0.0):
        p = np.asarray(R[i], float) + NRM[i] * off
        q = np.asarray(R[(i + 1) % n], float) + NRM[i] * off
        return Wall(p, q, zz0, zz1)

    # upper outline: flush on 0..7, cantilevered (offset) on 8..14; the offset
    # walls keep their own normal, so the outline steps out at every corner
    UP = [R[0], *R[1:9]]
    for k in range(8, 15):
        UP.append(tuple(np.asarray(R[k], float) + NRM[k] * CANT))
        UP.append(tuple(np.asarray(R[(k + 1) % n], float) + NRM[k] * CANT))

    # ------------------------------------------------------------ lod 2: flat masses
    if lod == 2:
        m.prism("flat", R, z0, POD, color=red, top=False)
        m.prism("flat", UP, POD, z1, color=red, top_color=roof_c)
        for (i, zz0, zz1, off, col) in ((7, POD, SLV, SIL_OFF, sil), (7, SLV, BAND1, BAND_OFF, red)):
            w = wall(i, zz0, zz1, off)
            ring = [tuple(w.p[:2]), tuple(w.q[:2]), tuple((w.q - w.d * .12)[:2]), tuple((w.p - w.d * .12)[:2])]
            m.prism("flat", ring, zz0, zz1, color=col, top=False)
        for i in range(8, 15):
            w = wall(i, BLUE0, z1, CANT)
            ring = [tuple(w.p[:2]), tuple(w.q[:2]), tuple((w.q - w.d * .1)[:2]), tuple((w.p - w.d * .1)[:2])]
            m.prism("flat", ring, BLUE0, z1, color=BLUE, top=False)
        m.cover(b.id)
        return

    # ------------------------------------------------------------ podium (flush, all edges)
    def podium(i, extra=()):
        w = wall(i, z0, POD)
        ops = list(extra)
        if lod == 0 and (i >= 8 or i == 4):
            nb = max(1, round(L[i] / (3.4 if i >= 8 else 3.8)))
            s = L[i] / nb
            for k in range(nb):
                uc = (k + .5) * s
                if (i == 8 and uc < 3.6) or (i == 4 and uc < 4.2):
                    continue                                # pier / entrance bay
                if i >= 8:                                  # small punched windows in brick, as in photo
                    for fl in range(2):
                        ops.append(Opening(uc - .65, (zg - z0) + fl * FL + 1.05, 1.3, 1.5, .18))
                else:
                    ops.append(Opening(uc - .95, (zg - z0) + .9, 1.9, 2.7, .18))
                    ops.append(Opening(uc - .95, (zg - z0) + FL + .9, 1.9, 2.7, .18))
        cut = m.wall("clinker", w, ops, _tint(red, 1.0 if i % 2 else .96))
        if lod == 0:
            for o in cut:
                window(m, w, o.u, o.v, o.w, o.h, 0, "dark", r, sill=False)
        elif lod == 1 and i >= 8:
            for fl in range(2):
                m.panel("glass", w, .5, (zg - z0) + fl * FL + 1.0, w.L - 1.0, 1.7, .02, GLASS)

    for i in range(n):
        podium(i, [Opening(.5, zg - z0, 2.6, 2.75, .3)] if i == 4 and lod == 0 else ())

    # main entrance on edge 4 (data: main, at 0.0); its wall is podium(4) above
    w4 = wall(4, z0, POD)
    if lod == 0:
        m.panel("glass", w4, .55, zg - z0 + .05, 2.5, 2.65, -.12, "#41525e")     # lobby glass
        for uu in (1.35, 1.85, 2.35):
            m.block("metal_dark", w4, uu - .03, zg - z0, .06, 2.7, -.12, -.02, FRAME)
        m.block("concrete", w4, -.3, 3.85, 3.6, .18, 0, 1.7, CANOPY)             # canopy over the door
        m.block("concrete", w4, .2, zg - z0 - .06, 3.2, .1, 0, 1.9, "#8e8a80")   # landing
        for uu in (.05, 3.45):
            m.block("plastic", w4, uu, 2.95, .5, .12, .02, .1, WHITE)            # light boxes
    elif lod == 1:
        m.panel("glass", w4, .6, zg - z0, 2.4, 2.6, .04, GLASS)
        m.block("concrete", w4, -.3, 3.85, 3.6, .18, 0, 1.7, CANOPY)
    # service door on edge 7 podium (its wall is podium(7) above)
    w7p = wall(7, z0, POD)
    m.panel("metal_dark", w7p, 1.05, zg - z0 + .05, 1.2, 2.4, .04, "#4b4f53")

    # ------------------------------------------------------------ upper volume
    # flush red walls, edges 0..7; edge 7 gets the balcony door openings
    for i in range(8):
        ops = [Opening(.25, fl * FL + .3, 3.0, 2.55, .2) for fl in range(10)] if i == 7 else []
        wf = wall(i, POD, z1)
        m.wall("clinker", wf, ops, _tint(red, .97 + .03 * math.sin(i * 2.1)))
        if lod == 0 and i != 7:
            fl = 1                                          # floor-joint shadow lines break the flat brick
            while fl * FL < z1 - POD - .5:
                m.block("clinker", wf, 0, fl * FL - .04, wf.L, .08, .0, .03, _tint(red, .8))
                fl += 1
    # cantilevered walls, edges 8..14 (offset by CANT) + soffit + lights
    for i in range(8, 15):
        wo = wall(i, POD, BLUE0, CANT)
        ops = []
        if lod == 0:
            nb = max(1, round(L[i] / 3.4))
            s = L[i] / nb
            for k in range(nb):
                uc = (k + .5) * s
                if i == 8 and uc < 3.4:
                    continue                                # blank pier by the corner
                for fl in range(9):                          # floors 4..12, paired narrow windows (photo)
                    ops.append(Opening(uc - 1.12, fl * FL + .95, .92, 2.0, .16))
                    ops.append(Opening(uc + .20, fl * FL + .95, .92, 2.0, .16))
        cut = m.wall("clinker", wo, ops, _tint(red, .97 + .03 * math.sin(i * 2.1)))
        if lod == 0:
            for o in cut:
                window(m, wo, o.u, o.v, o.w, o.h, 0, "dark", r, sill=False)
            fl = 1                                          # floor-joint shadow lines
            while fl * FL < BLUE0 - POD - .5:
                m.block("clinker", wo, 0, fl * FL - .04, wo.L, .08, .0, .03, _tint(red, .8))
                fl += 1
        elif lod == 1:
            for fl in range(9):
                m.panel("glass", wo, .5, fl * FL + 1.0, L[i] - 1.0, 1.6, .02, GLASS)
        # top storey: blue curtain glass with mullions
        wg = wall(i, BLUE0, z1, CANT)
        m.wall("glass_curtain", wg, (), BLUE)
        if lod == 0:
            k = .85
            while k < L[i] - .3:
                m.panel("metal_dark", wg, k - .035, 0, .07, BLUE_H, .05, MULL)
                k += 1.7
            m.panel("metal_dark", wg, 0, BLUE_H * .52, L[i], .07, .05, MULL)
        # soffit strip under the cantilever
        p, q = np.asarray(R[i], float), np.asarray(R[(i + 1) % n], float)
        po, qo = p + NRM[i] * CANT, q + NRM[i] * CANT
        _quad(m, "concrete", (*p, POD), (*q, POD), (*qo, POD), (*po, POD), DARK, (0, 0, -1))
        if lod == 0:                                        # wall-washer lights
            for k in np.arange(1.6, L[i] - 1.0, 3.6):
                pt = p + (q - p) * (k / L[i]) + NRM[i] * (CANT - .35)
                m.box("metal_dark", (*pt, POD - .09), (.3, .3, .16), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))

    # corner facets of the cantilever: the offset walls step out at every corner,
    # so each step (and the two ends of the arc) needs a closing wall + soffit wedge
    ctr = np.asarray(b.centre[:2], float)
    for k in list(range(8, 15)) + [0]:
        if k == 8:                                                       # start of the arc, flush corner
            A = np.asarray(R[8], float)
            B = A + NRM[8] * CANT
        elif k == 0:                                                     # north corner, curtain wraps on
            A = np.asarray(R[0], float) + NRM[14] * CANT
            B = np.asarray(R[0], float)
        else:
            A = np.asarray(R[k], float) + NRM[k - 1] * CANT
            B = A + (NRM[k] - NRM[k - 1]) * CANT
        want = (*np.subtract((A + B) / 2, ctr), 0.0)
        for zz0, zz1, mat, col in ((POD, BLUE0, "clinker", _tint(red, .95)), (BLUE0, z1, "glass_curtain", BLUE)):
            _quad(m, mat, (*A, zz1), (*B, zz1), (*B, zz0), (*A, zz0), col, want)
        if 9 <= k <= 14:                                                 # soffit wedge under the step
            p0 = np.asarray(R[k], float)
            m.polygon("concrete", [tuple(p0), tuple(p0 + NRM[k - 1] * CANT), tuple(p0 + NRM[k] * CANT)],
                      POD, color=DARK, up=False)

    # ------------------------------------------------------------ silver volume, edge 7
    w7s = wall(7, POD, SLV, SIL_OFF)
    u0, u1 = 3.35, L[7] - 1.35
    m.wall("metal", w7s.sub(u0, u1), (), sil)
    if lod == 0:
        k = u0 + 1.7
        while k < u1 - .2:
            m.block("plastic", w7s, k - .02, 0, .04, SLV - POD, -.02, .05, SIL_J)
            k += 1.7
        v = 1.5
        while v < SLV - POD - .3:
            m.block("plastic", w7s, u0, v - .02, u1 - u0, .04, -.02, .05, SIL_J)
            v += 1.5
        # end caps of the proud silver volume (u0 faces the balconies, u1 the dark joint)
        for uu, sgn in ((u0, -1.0), (u1, 1.0)):
            _quad(m, "metal", w7s.at(uu, 0, -.44), w7s.at(uu, SLV - POD, -.44),
                  w7s.at(uu, SLV - POD, 0), w7s.at(uu, 0, 0), _tint(sil, .9),
                  (sgn * w7s.d[0], sgn * w7s.d[1], 0))
    # dark recessed joint at the corner end of edge 7
    m.panel("plastic", wall(7, POD, SLV), L[7] - 1.35, 0, 1.35, SLV - POD, .05, DARK)

    # ------------------------------------------------------------ parapet / sign band, edge 7
    wb = wall(7, SLV, BAND1, BAND_OFF)
    m.wall("clinker", wb, (), _tint(red, 1.0))
    # end caps so the band does not read as a thin sheet at the corners
    for uu, sgn in ((.02, -1.0), (L[7] - .02, 1.0)):
        _quad(m, "clinker", wb.at(uu, 0, -BAND_OFF), wb.at(uu, BAND_H, -BAND_OFF),
              wb.at(uu, BAND_H, 0), wb.at(uu, 0, 0), _tint(red, .96), (sgn * wb.d[0], sgn * wb.d[1], 0))
    if lod == 0:
        _text(m, wb, 5.9, .95, 1.0, "METROPOLITAN", WHITE, .04, .14)
        _text(m, wb, 9.0, .15, .55, "HOTEL", WHITE, .04, .13)
        u_l, v_l, s = 9.3, 1.95, 1.0                         # logo mark above the letters
        for (a0, b0, a1, b1) in ((0, 0, .17, .78), (.61, 0, .78, .78), (0, .60, .78, .78)):
            m.quad("plastic", wb.at(u_l + a0 * s, v_l + b0 * s, .04), wb.at(u_l + a1 * s, v_l + b0 * s, .04),
                   wb.at(u_l + a1 * s, v_l + b1 * s, .04), wb.at(u_l + a0 * s, v_l + b1 * s, .04), LOGO_R)
        m.quad("plastic", wb.at(u_l + .95 * s, v_l, .04), wb.at(u_l + 1.12 * s, v_l, .04),
               wb.at(u_l + 1.12 * s, v_l + .78 * s, .04), wb.at(u_l + .95 * s, v_l + .78 * s, .04), "#d8d8d4")

    # ------------------------------------------------------------ coping on the upper walls
    for i in list(range(7)) + list(range(8, 15)):
        w = wall(i, POD, z1) if i < 8 else wall(i, POD, z1, CANT)
        m.block("concrete", w, 0, z1 - POD, w.L, .45, -.02, .07, COPING)

    # ------------------------------------------------------------ curved balcony stack, edge 7 west end
    w7 = wall(7, POD, z1)
    cu, cv, ra, rb = 1.75, .02, 1.72, 1.92                  # half-ellipse in (u, n)
    for fl in range(10):                                     # floors 4..13
        base = fl * FL
        m.panel("glass", w7, .25, base + .3, 3.0, 2.55, -.02, GLASS_D)
        if lod >= 1:
            m.block("metal", w7, .03, base, 3.44, .24, 0, 1.95, _tint(sil, .95))
            m.block("metal", w7, .03, base + .24, 3.44, 1.0, 0, 1.15, _tint(sil, .9))   # visor band, no curve
            continue
        for uu in (1.25, 2.25):
            m.block("metal_dark", w7, uu - .03, base + .3, .06, 2.55, -.02, .02, FRAME)
        m.block("metal_dark", w7, .25, base + 2.78, 3.0, .07, -.02, .02, FRAME)
        top_z, bot_z = POD + base + .24, POD + base - .02
        pts = [(cu + ra * math.cos(t), cv + rb * math.sin(t)) for t in np.linspace(math.pi, 0, 9)]
        ring2 = [tuple((w7.p + w7.d * u + w7.n * v)[:2]) for u, v in [(0.03, 0.0)] + pts + [(3.47, 0.0)]]
        m.polygon("metal", ring2, top_z, color=_tint(sil, .98))
        m.polygon("metal", ring2, bot_z, color=_tint(sil, .8), up=False)
        for (ua, va), (ub, vb) in zip(ring2, ring2[1:]):
            mid = ((ua + ub) / 2, (va + vb) / 2)
            du, dv = mid[0] - (w7.p[0] + w7.d[0] * cu + w7.n[0] * cv), mid[1] - (w7.p[1] + w7.d[1] * cu + w7.n[1] * cv)
            _quad(m, "metal", (ua, va, bot_z), (ub, vb, bot_z), (ub, vb, top_z), (ua, va, top_z), _tint(sil, .9), (du, dv, 0))
        for (ua, va), (ub, vb) in zip(pts, pts[1:]):         # curved silver visor
            m.quad("metal", w7.at(ua, base + .24, va), w7.at(ub, base + .24, vb),
                   w7.at(ub, base + 1.34, vb), w7.at(ua, base + 1.34, va), _tint(sil, 1.0))
        rail = [w7.at(cu + ra * math.cos(t), base + 1.78, cv + rb * math.sin(t) * .97) for t in np.linspace(math.pi * .9, math.pi * .1, 5)]
        m.tube("metal", rail, .028, 5, "#cfd1d2")
        for t in np.linspace(math.pi * .86, math.pi * .14, 4):
            m.tube("metal", [w7.at(cu + ra * math.cos(t), base + 1.3, cv + rb * math.sin(t) * .97),
                             w7.at(cu + ra * math.cos(t), base + 1.78, cv + rb * math.sin(t) * .97)], .02, 4, "#cfd1d2")

    # ------------------------------------------------------------ roof, bulkhead, vents
    m.polygon("roof_bitumen", UP, z1, color=roof_c)
    m.box("concrete", (7760.5, -2272.0, z1 + 1.17), (5.6, 3.6, 2.3), 20, "#b9bcba")
    for (vx, vy) in ((7752.5, -2296.0), (7755.0, -2305.0), (7760.5, -2266.5)):
        m.box("metal", (vx, vy, z1 + .33), (1.3, .9, .6), 20, "#8d9194")
    m.cover(b.id)