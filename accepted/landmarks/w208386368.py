"""Поликомп (Polycomp, office=company, WD Q139555636): a three-storey production-administrative
building of a socialist-era industrial enterprise in the Mladost 1 SE quarter (next to the БНБ
printing works), on a plot of about 61 x 56 m rotated ~46 deg. The SE street elevation carries a
26.6 m wing that projects 8.2 m towards бул. Боян Дамянов: the main entrance (metal-glass doors,
concrete slab canopy) sits in its middle with the painted name "ПОЛИКОМП" in dark-blue stroke
lettering above. The long NW wall (49.7 m) and the recessed SE wall (34.4 m) carry a regular
3.4 m bay grid - taller windows on the ground floor, white frames with a few dark/brown ones;
the SW gable (56 m, service road) has three roller-shutter loading bays with drip canopies;
the NE gable (43.4 m, 1.6 m from the service drive) has a second entrance with a smaller sign.
Pale sage-grey plaster on a darker plinth, thin concrete bands on the floor lines, a light
cornice under the 0.55 m parapet; flat grey membrane roof with two stair bulkheads, vent pipes,
an AC box and TV aerials; concrete apron round the building; rain streaks and dust bands.

Params: wall_color, wall_color2, accent, roof_color, levels, height."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Opening, Wall, rng, ground
from arch.utility import _ccw, walls, _weather, _tint, metal_door, _deck
from parts.windows import window, GLASS, _style
from parts.entrances import entrance

WALL = "#b5b9a8"        # pale sage-grey plaster, sun-faded
PLINTH = "#82857a"      # darker painted base
BAND = "#9a9d8a"        # floor-line bands, a shade down so they cast a line
CORNICE = "#ced1c1"     # light line under the parapet
ROOF = "#6e7370"        # grey membrane
SIGN = "#2e4a66"        # dark-blue painted lettering
SHUT = "#77857b"        # loading shutter steel, muted green-grey
CONC = "#a5a199"        # canopies, copings
APRON = "#9b968b"
PAR = .55               # parapet height
BAY = 3.4               # window bay spacing
NAME = "ПОЛИКОМП"


# ------------------------------------------------------------------ small helpers
def _bulkhead(m, cen, d, n_out, z, W, D, H, col, lod=0):
    """Stair core on the roof: plaster box, concrete coping, brown door on one side."""
    ang = math.degrees(math.atan2(d[1], d[0]))
    m.box("plaster", (cen[0], cen[1], z + H / 2), (W, D, H), ang, col)
    m.box("concrete", (cen[0], cen[1], z + H + .04), (W + .12, D + .12, .08), ang, "#a8a49b")
    if lod:
        return
    fp = np.asarray(cen) + np.asarray(n_out) * (D / 2 + .02)
    p, q = fp - np.asarray(d) * .55, fp + np.asarray(d) * .55
    w = Wall(tuple(p), tuple(q), z, z + 2.12)
    if w.n @ np.asarray(n_out) < 0:
        w = Wall(tuple(q), tuple(p), z, z + 2.12)
    u0 = (w.L - .92) / 2
    m.wall("plaster", w, [Opening(u0, 0., .92, 2.02, .08)], color=_tint(col, .94))
    m.panel("door", w, u0 + .03, .02, .86, 1.96, -.055, color="#5d4630")   # recessed clear of the box face
    m.block("concrete", w, u0 - .08, 2.06, 1.08, .07, .05, .12, "#a8a49b")


def _aerial(m, x, y, z, h, ang):
    """Rooftop TV aerial: thin mast with two cross bars."""
    m.tube("metal_dark", [(x, y, z + .02), (x, y, z + h)], .028, 5, "#4e5155")
    ux, uy = math.cos(ang) * .38, math.sin(ang) * .38
    for zz in (z + h - .18, z + h - .50):
        m.tube("metal_dark", [(x - ux, y - uy, zz), (x + ux, y + uy, zz)], .016, 4, "#4e5155")


def _long_axis(ring):
    """(angle deg of the long side of the minimum-area bounding box, centre, lengths)."""
    R = np.asarray(ring, float); c = R.mean(0); best = None
    for adeg in range(0, 180, 2):
        a = math.radians(adeg); ca, sa = math.cos(a), math.sin(a)
        du = (R[:, 0] - c[0]) * ca + (R[:, 1] - c[1]) * sa
        dv = -(R[:, 0] - c[0]) * sa + (R[:, 1] - c[1]) * ca
        area = (du.max() - du.min()) * (dv.max() - dv.min())
        if best is None or area < best[0]:
            best = (area, adeg, du.max() - du.min(), dv.max() - dv.min(), c)
    _, adeg, lu, lv, c = best
    if lu < lv:
        adeg += 90
    a = math.radians(adeg)
    return adeg, (math.cos(a), math.sin(a)), c, max(lu, lv), min(lu, lv)


# ------------------------------------------------------------------ painted lettering
# Stroke segments ((x0, y0), (x1, y1)) in units of the cap height.
GLYPHS = {
    "П": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, .93))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.62, 0))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "М": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.295, .40)), ((.295, .40), (.59, .93))],
}


def _text_width(s, h):
    adv = sum((.38 if ch == " " else .72) * h for ch in s[:-1])
    return adv + .62 * h


def _stroke(m, w, a, b, t, color):
    """One letter stroke as a flat painted quad on the wall from a to b (wall uv, metres)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("flat", w.at(a[0] - px, a[1] - py, .03), w.at(b[0] - px, b[1] - py, .03),
           w.at(b[0] + px, b[1] + py, .03), w.at(a[0] + px, a[1] + py, .03), color)


def sign_text(m, w, u, v, h, s, color):
    """The enterprise name painted straight on the plaster: stroke lettering, 3 cm proud."""
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h; continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .14 * h, color)
        x += .72 * h


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    wc2 = P.get("wall_color2") or _tint(wc, .96)
    sc = P.get("accent") or SIGN
    rc = P.get("roof_color") or ROOF
    levels = max(1, int(P.get("levels") or b.get("levels") or 3))
    st = (z1 - zg) / levels
    v0 = zg - z0

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    R = list(b.ring); n = len(R)
    a2 = sum(R[i][0] * R[(i + 1) % n][1] - R[(i + 1) % n][0] * R[i][1] for i in range(n))
    rev = a2 < 0                                      # data edge i -> wall index of _ccw order
    ws = walls(ring, holes, z0, z1)
    E = {(n - 2 - e["i"]) % n if rev else e["i"]: e for e in (b.get("edges") or [])}

    # roles: the named-street wall gets the main entrance, the closest service edge the yard
    # door, the longest service edge the loading bays
    named = [i for i, e in E.items() if (e.get("road") or "service") != "service"]
    serv = [i for i, e in E.items() if e.get("road") == "service"]
    main_i = max(named, key=lambda i: E[i]["len"]) if named else max(E, key=lambda i: E[i]["len"])
    serv_by_d = sorted(serv, key=lambda i: E[i].get("road_dist", 99))
    entry2_i = serv_by_d[0] if serv_by_d else None
    load_i = max(serv, key=lambda i: E[i]["len"]) if serv else None

    skip = {i: [] for i in range(n)}
    um = ws[main_i][1].L / 2
    skip[main_i].append((um - 2.7, um + 2.7))
    u2 = ws[entry2_i][1].L * .5 if entry2_i is not None else 0.
    if entry2_i is not None:
        skip[entry2_i].append((u2 - 2.0, u2 + 2.0))
    shut_u = []
    if load_i is not None:
        wl = ws[load_i][1].L
        for tf in (.30, .58, .84):
            shut_u.append(tf * wl - 1.7)
            skip[load_i].append((tf * wl - 2.0, tf * wl + 2.0))

    for i, (_e0, w) in enumerate(ws):
        if w.L < .4:
            continue
        e = E.get(i) or {}
        if e.get("party", 0) > .5:
            m.wall("plaster" if lod == 0 else "flat", w, [], wc2)
            continue
        rr = rng(b.id, "w", i)
        wct = _tint(wc, rr.uniform(.97, 1.03)) if lod == 0 else wc
        cut = skip.get(i) or []
        ops, wins = [], []
        rw = rng(b.id, "wn", i)
        if w.L >= 1.2:
            nb = max(1, round(w.L / BAY)); s = w.L / nb
            for f in range(levels):
                if f == 0:                      # solid 70s ground floor: small windows, high sills
                    ww, wh, vv = min(1.7, s - 1.2), 1.7, v0 + 1.35
                else:
                    ww, wh, vv = min(2.0, s - .9), 1.9, v0 + f * st + .9
                if ww < .5:
                    continue
                for k in range(nb):
                    u = k * s + (s - ww) / 2
                    if any(u - .15 < c1 and u + ww + .15 > c0 for c0, c1 in cut):
                        continue
                    if rw.random() < (.10 if f < 2 else .04):        # a bricked-up bay
                        m.panel("plaster", w, u - .12, vv - .12, ww + .24, wh + .24, .025,
                                _tint(wct, rw.choice([.96, 1.0, 1.05])))
                        continue
                    wwb = ww * rw.uniform(.82, 1.0) if rw.random() < .3 else ww
                    uu = u + (ww - wwb) / 2
                    wins.append((uu, vv, wwb, wh, f))
                    if lod == 0:
                        ops.append(Opening(uu, vv, wwb, wh, .16))
        shut = shut_u if (lod <= 1 and load_i == i and w.L > 8) else []
        for u in shut:
            ops.append(Opening(u, v0, 3.4, 3.1, .18))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wct)

        # windows: one frame type per wall per floor, a few dark/brown among the white
        base = "dark" if rw.random() < .18 else "white"
        fstyle = {f: _style(rw, base) for f in range(levels)}
        for (u, vv, ww, wh, f) in wins:
            if lod == 0:
                sty = fstyle[f] if rw.random() < .78 else _style(rw, base)   # a few odd frames per bay
                window(m, w, u, vv, ww, wh, 0, sty, rw,
                       sill=rw.random() < .85, blind=rw.random() < .2 and rw.uniform(.12, .55))
                if rw.random() < .42:                       # grime streak under the sill
                    m.panel("plaster", w, u + ww * .12, vv - .60, ww * .76, .54, .025, _tint(wct, .93))
            else:
                m.panel("glass", w, u, vv, ww, wh, .02, GLASS)
        for u in shut:
            metal_door(m, w, u, v0, 3.4, 3.1, lod, SHUT, rw)
            if lod == 0:
                # concrete surround: jambs, lintel, drip canopy; two bollards on the apron
                m.block("concrete", w, u - .22, v0, .22, 3.10, 0, .07, "#9c988e")
                m.block("concrete", w, u + 3.4, v0, .22, 3.10, 0, .07, "#9c988e")
                m.block("concrete", w, u - .22, v0 + 3.10, 3.84, .06, 0, .07, "#9c988e")
                m.block("concrete", w, u - .25, v0 + 3.16, 3.9, .10, 0, .55, CONC)
                ang = math.degrees(math.atan2(w.d[1], w.d[0]))
                for s in (-1.15, 1.15):
                    p = w.at(u + 1.7 + s, 0, 1.05)
                    gz = ground(p[0], p[1])
                    m.box("concrete", (p[0], p[1], gz + .40), (.26, .26, .80), ang, "#a19d92")

        if lod == 0:
            # plinth, split around doors and shutters; ground-floor windows start above it
            cuts = sorted((max(0., c0), min(w.L, c1)) for c0, c1 in cut)
            u = 0.
            for c0, c1 in cuts:
                if c0 > u:
                    m.block("plaster", w, u, 0, c0 - u, v0 + .35, 0, .045, PLINTH)
                u = max(u, c1)
            if u < w.L:
                m.block("plaster", w, u, 0, w.L - u, v0 + .35, 0, .045, PLINTH)
            # floor bands and the cornice under the eaves: deep enough to cast a line
            for f in range(1, levels):
                m.block("concrete", w, 0, v0 + f * st - .13, w.L, .18, 0, .06, BAND)
            if w.H > 3.5:
                m.block("concrete", w, 0, w.H - .55, w.L, .26, 0, .09, CORNICE)
            # repaint patches: spandrel bands between the window rows, and piers between bays
            if w.L > 6 and levels > 2:
                for _ in range(rw.randint(1, 2)):
                    f = rw.randint(0, levels - 1)
                    pw = rw.uniform(3.5, 7.5)
                    m.panel("plaster", w, rw.uniform(.3, max(.4, w.L - pw - .3)),
                            v0 + f * st + 3.0, pw, .52, .025, _tint(wct, rw.choice([.94, .97, 1.04, 1.08])))
                if rw.random() < .7:
                    k = rw.randint(0, nb - 1)
                    pu = k * s + (s + min(2.0, s - .9)) / 2 + .1
                    m.panel("plaster", w, pu, v0 + rw.randint(0, levels - 1) * st + .35,
                            min(1.15, s - 2.1), st - .6, .025, _tint(wct, rw.choice([.93, .97])))
            # AC units under some upper-floor windows
            for (u, vv, ww, wh, f) in wins:
                if f >= 1 and rw.random() < .13:
                    uc = u + ww / 2
                    m.block("metal", w, uc - .325, vv - .58, .65, .42, .04, .32, "#c9c6bd")
                    m.panel("metal_dark", w, uc - .26, vv - .52, .52, .28, .345, "#8f8d85")
            # downpipe near one end of the longer walls
            if w.L > 10 and rw.random() < .6:
                up = rw.choice([.16, w.L - .25])
                m.block("metal", w, up, 0, .09, w.H - .6, .03, .13, "#8e8b83")
            _weather(m, w, rw, wct, zg, tuple(ops), "plaster")

    # ---- entrances: main on the street wing, yard door on the closest service wall
    ren = rng(b.id, "ent3")        # seeds picked so both door frames come out grey, not rust-brown
    wmain = ws[main_i][1]
    entrance(m, wmain, um, v0, lod, "panel", ren)
    if lod == 0:
        sign_text(m, wmain, um - _text_width(NAME, .70) / 2, v0 + 2.70, .70, NAME, sc)
    else:
        sign_text(m, wmain, um - _text_width(NAME, .55) / 2, v0 + 2.74, .55, NAME, sc)
    if entry2_i is not None and entry2_i != main_i:
        w2 = ws[entry2_i][1]
        entrance(m, w2, u2, v0, lod, "panel", rng(b.id, "ent3b"))
        if lod <= 1:
            sign_text(m, w2, u2 - _text_width(NAME, .42) / 2, v0 + 2.76, .42, NAME, sc)

    # concrete apron all round: an enterprise stands on a paved yard, not on raw grass
    m.drape("concrete", Polygon(ring).buffer(1.25), .04, 2.0 if lod == 0 else 4.0, APRON)

    # ---- flat roof: grey deck, plaster parapet in the building tone, metal cap
    _deck(m, ring, holes, z1, lod, r, rc, wall=wc, parapet=PAR)
    if lod == 0:
        adeg, d, c, lu, lv = _long_axis(ring)
        poly = Polygon(ring)
        nrm = (-d[1], d[0])                                   # pick the side towards a long wall
        def fits(t):
            return all(poly.contains(Point(t[0] + d[0] * sx * 1.7 + nrm[0] * sy * 1.4,
                                           t[1] + d[1] * sx * 1.7 + nrm[1] * sy * 1.4))
                       for sx in (-1, 1) for sy in (-1, 1))
        for sgn in (.30, -.30):
            cen = np.array(c, float) + np.array(d) * (sgn * lu * .30)
            for off in (lv * .16, -lv * .16, 0.):
                t = cen + np.array(nrm) * off
                if fits(t):
                    cen = t; break
            _bulkhead(m, cen, d, tuple(-np.array(nrm)), z1, 3.2, 2.6, 2.6, _tint(wc, .95))
        for k, off in enumerate((-.12 * lu, 0., .12 * lu)):
            vx, vy = c[0] + d[0] * off, c[1] + d[1] * off
            m.tube("metal", [(vx, vy, z1), (vx, vy, z1 + .65)], .12, 8, "#7c7970")
            m.tube("metal_dark", [(vx, vy, z1 + .65), (vx, vy, z1 + .72)], .17, 8, "#5c5f63")
        m.box("metal", (c[0] + d[0] * .05 * lu - nrm[0] * lv * .1, c[1] + d[1] * .05 * lu - nrm[1] * lv * .1, z1 + .55),
              (1.9, 1.3, 1.1), adeg, "#b9b6ae")
        m.box("metal_dark", (c[0] + d[0] * .05 * lu - nrm[0] * lv * .1, c[1] + d[1] * .05 * lu - nrm[1] * lv * .1, z1 + 1.13),
              (1.6, 1.0, .06), adeg, "#8f8d85")
        for sgn, hh in ((.34, 2.4), (-.36, 1.9)):
            ax, ay = c[0] + d[0] * sgn * lu, c[1] + d[1] * sgn * lu
            if poly.contains(Point(ax, ay)):
                _aerial(m, ax, ay, z1, hh, math.radians(adeg))
        # roof seen from above must not be an empty plate: skylights, conduits, felt patches
        rr = rng(b.id, "roof2")
        for fo, vo in ((-.36, .20), (-.13, -.22), (.13, .20), (.36, -.20)):
            sx = c[0] + d[0] * fo * lu - nrm[0] * vo * lv
            sy = c[1] + d[1] * fo * lu - nrm[1] * vo * lv
            if poly.contains(Point(sx, sy)):
                m.box("concrete", (sx, sy, z1 + .12), (1.35, 1.35, .28), adeg, "#a8a49b")
                m.box("glass", (sx, sy, z1 + .28), (1.15, 1.15, .08), adeg, "#7e8d96")
        for vo in (.30, -.30):
            px, py = c[0] - nrm[0] * vo * lv, c[1] - nrm[1] * vo * lv
            m.tube("metal", [(px - d[0] * lu * .30, py - d[1] * lu * .30, z1 + .05),
                             (px + d[0] * lu * .30, py + d[1] * lu * .30, z1 + .05)], .09, 6, "#8e8b83")
        for fo, vo, swd, sdp in ((-.22, .05, 6.0, 3.6), (.10, -.18, 7.5, 4.2), (.30, .12, 4.0, 5.0)):
            mx = c[0] + d[0] * fo * lu - nrm[0] * vo * lv
            my = c[1] + d[1] * fo * lu - nrm[1] * vo * lv
            if poly.contains(Point(mx, my)):
                m.box("roof_bitumen", (mx, my, z1), (swd, sdp, .12), adeg, _tint(rc, rr.choice([.86, .92, .96])))