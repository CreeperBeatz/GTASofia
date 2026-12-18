"""УМБАЛСМ „Н. И. Пирогов“ (Pirogov university hospital, Sofia): the 1970s concrete campus at
бул. Ген. Тотлебен / Лайош Кошут. Data gives 13 volumes (parts): the 11-storey 40 m inpatient
tower (w251844234) plus low wards and courtyard wings of 1-6 storeys.

Look (photos r5658853_1..5): pale warm-grey plaster, flat roofs with thin parapets, a regular
grid of white PVC windows. The tower's SW long face is a full-width band of recessed loggias
with white floor slabs and railings on every floor above the ground; its NE face has the
punched window grid with a stack of small balconies. On the roof, big red stroke letters
"ПИРОГОВ" with the winged-rod emblem, double-sided (SW and NE). Main entrance with a flat
canopy on the SW face (data: edge 43), emergency door on the west (edge 45).

Params: wall_color, roof_color, accent (sign red), height, levels."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground
from arch.utility import _ccw, walls, same, _weather, _tint, _Shim
from parts.windows import window, facade, GLASS
from parts.entrances import entrance
from parts.roofs import flat_roof

WALL = "#d2cec2"          # sun-faded warm-grey plaster, tower
WING = "#c8c4b6"          # wards, a touch greysier
SLAB = "#dcd8cc"          # white floor-slab bands / balcony slabs
PIER = "#d6d2c6"          # loggia piers
RECESS = "#8f8d84"        # shadow inside the loggias
RAIL = "#9aa0a3"          # railing steel
ROOF = "#6f6e68"          # bitumen deck
SIGN = "#c2342b"          # ПИРОГОВ red (real sign, photos 1/2/3/5)
METAL = "#8f9296"
GLASS_T = "#5f7480"       # slightly teal loggia glazing


# ------------------------------------------------------------------ stroke lettering
# Segments in units of the cap height (x right, y up); width .59 per letter.
GLYPHS = {
    "П": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .93), (.59, 0))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.55, .93))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.45, .93)), ((.45, .93), (.45, .5)), ((0, .5), (.45, .5)),
          ((.45, .5), (.45, 0)), ((0, 0), (.45, 0))],
}


def _text_width(s, h):
    return sum(.72 * h for _ in s[:-1]) + .62 * h


def _stroke(m, w, a, b, t, n, color):
    """One letter stroke as a flat quad on the wall from a to b (wall uv, metres)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n, t=.12):
    x = u
    for ch in s:
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), t * h, n, color)
        x += .72 * h


def emblem(m, w, u, v, h, color, n):
    """Winged-rod of Aesculap, simplified: central staff with three wing bars each side."""
    t = .10 * h
    _stroke(m, w, (u, v), (u, v + 1.55 * h), t * 1.3, n, color)                 # staff
    for k, wl in enumerate((1.5, 1.15, .8)):                                     # wings
        zz = v + (1.02 + .17 * k) * h
        _stroke(m, w, (u - wl * h, zz), (u - .09 * h, zz + .07 * h), t, n, color)
        _stroke(m, w, (u + .09 * h, zz + .07 * h), (u + wl * h, zz), t, n, color)


def roof_sign(m, w, zt, color, anchor="mid"):
    """Standing red letters + emblem on the parapet line of wall w (reads from outside w).
    anchor 'start': emblem hard at the w.p end, word just after it (SW face, photo 5);
    anchor 'end': word ends ~1.5 m before the w.q corner (NE face, photos 1/2)."""
    h = 2.15
    ws = Wall(w.p, w.q, zt, zt + 3.0)
    tw = _text_width("ПИРОГОВ", h)
    if anchor == "start":
        u0, eu = 3.45, 1.55
    elif anchor == "end":
        u0 = w.L - tw - 1.65
        eu = max(u0 - 2.3, 1.0)
    else:
        u0 = (w.L - tw) / 2 - .55
        eu = u0 - 1.1
    emblem(m, ws, eu, zt - ws.z0 + .12, h * .62, color, -.12)
    sign_text(m, ws, u0 + .15, zt - ws.z0 + .12, h, "ПИРОГОВ", color, -.12)


def _rust(m, w, u0, u1, r, n=5):
    """Rain-washed rust streaks running down from the parapet line near one end of the wall
    (photo 2): narrow, muted, never saturated."""
    cols = ("#8a6248", "#96704f", "#7d5a42")
    for _k in range(r.randint(3, n)):
        wid = r.uniform(.06, .15)
        ln = r.uniform(5.0, 14.0)
        u = r.uniform(u0, max(u0 + .01, u1 - wid))
        m.panel("plaster", w, u, w.H - ln, wid, ln, .07, cols[r.randint(0, 2)])


# ------------------------------------------------------------------ tower
def tower_loggia(m, w, v0, fh, nf, r, ops, glass=GLASS_T):
    """Full-width recessed loggia band per floor above the ground floor (photo 3):
    real openings per floor, recessed glazing behind, white slab band, railing, piers.
    `ops` (ground-floor openings) are merged into the single wall call."""
    n = max(1, round(w.L / 4.2))
    s = w.L / n
    ops = list(ops) + [Opening(.06, v0 + f * fh + .02, w.L - .12, fh - .38, .30) for f in range(1, nf)]
    m.wall("plaster", w, ops, SLAB)
    for f in range(1, nf):
        vf = v0 + f * fh
        m.block("plaster", w, 0, vf - .34, w.L, .36, 0, .09, SLAB)              # white slab band
        m.panel("rail", w, .05, vf + .04, w.L - .10, .92, .05, "#b4b8b9")       # railing
        m.panel("metal", w, .05, vf + .96, w.L - .10, .06, .07, "#c6c9ca")      # handrail cap
        for k in range(n):                                                       # glazing per bay, photo 5
            ug = k * s + .14
            m.panel("glass", w, ug, vf + .02, s - .28, fh - .42, -.34, _tint(glass, r.uniform(.9, 1.1)))
            if r.random() < .30:                                                 # blind half lowered
                bh = (fh - .42) * .48
                m.panel("pvc", w, ug + .03, vf + .02 + (fh - .42) - bh, s - .34, bh, -.30, "#c9c5ba")
        for k in range(1, n):                                                   # white piers / mullions
            m.block("plaster", w, k * s - .13, vf - .34, .26, fh - .02, 0, .14, PIER)
        if r.random() < .55:                                                    # AC unit in one loggia
            au = s * r.randint(1, n - 1) + .3
            m.block("metal", w, au, vf + .06, .62, .42, -.32, -.06, "#c6c4bd")
            m.panel("metal_dark", w, au + .06, vf + .12, .5, .28, -.055, "#8f8d85")
    for k in range(n + 1):                                                      # full-height corner piers
        u = min(max(k * s - .15, 0), w.L - .30)
        m.block("plaster", w, u, v0, .30, w.H, 0, .16, PIER)


def tower_build(m, ring, holes, z0, zg, zt, fh, nf, r, wc, ent_u):
    """The 11-floor inpatient tower: loggia face SW, punched grid + balconies NE."""
    R = _ccw(ring)
    ws = [(None, Wall(R[i], R[(i + 1) % len(R)], z0, zt)) for i in range(len(R))]
    v0 = zg - z0
    w_sw = None
    w_ne = []
    for _e, w in ws:
        if w.L < 1.2:
            continue
        if w.n[0] * -.815 + w.n[1] * -.579 > .95 and w.L > 28:
            w_sw = w
        elif w.n[0] * .82 + w.n[1] * .57 > .95:
            w_ne.append(w)
    # --- SW face: ground floor windows + full loggias above
    if w_sw is not None:
        w = w_sw
        nb = max(1, round(w.L / 3.2))
        s = w.L / nb
        ops = []
        for k in range(nb):
            u = k * s + (s - 1.7) / 2
            if abs(u + .85 - ent_u) < 4.0:
                continue                                    # entrance zone
            ops.append(Opening(u, v0 + .95, 1.7, 1.75, .16))
        tower_loggia(m, w, v0, fh, nf, r, ops)
        for o in ops[:nb]:
            window(m, w, o.u, o.v, o.w, o.h, 0, "white", r, sill=r.random() < .5)
        _weather(m, w, r, SLAB, zg)
        # main entrance (photo 4): dark mullioned glass front + charcoal wedge canopy
        cu = min(max(ent_u, 4.6), w.L - 4.6)
        m.panel("glass", w, cu - 3.8, v0, 7.6, 2.85, -.05, "#45565f")
        for k in range(1, 7):
            m.block("metal_dark", w, cu - 3.8 + k * 7.6 / 7 - .04, v0, .08, 2.85, 0, .07, "#2e3337")
        m.block("metal_dark", w, cu - 3.90, v0, .14, 2.92, 0, .10, "#2e3337")
        m.block("metal_dark", w, cu + 3.76, v0, .14, 2.92, 0, .10, "#2e3337")
        m.panel("door", w, cu - 1.7, v0, 3.4, 2.4, -.02, "#39464e")
        # wedge canopy: half-width 3.7 at the wall flaring to 4.5 at the outer edge, 3.5 m deep
        zc = zg + 3.0
        a0 = w.at(cu - 3.7, 0, .02); a1 = w.at(cu + 3.7, 0, .02)
        b1 = w.at(cu + 4.5, 0, 3.5); b0 = w.at(cu - 4.5, 0, 3.5)
        m.polygon("metal", [(p[0], p[1]) for p in (a0, a1, b1, b0)], zc + .14, color="#4b4f53")
        m.quad("metal_dark", (*b0, zc), (*b1, zc), (*b1, zc + .14), (*b0, zc + .14), "#3a3e42")
        for s0, s1 in ((a0, b0), (a1, b1)):
            m.quad("metal_dark", (*s0, zc), (*s1, zc), (*s1, zc + .14), (*s0, zc + .14), "#3a3e42")
        for sgn in (-1, 1):
            cp = w.at(cu + sgn * 4.0, 0, 3.15)
            m.tube("metal_dark", [(cp[0], cp[1], ground(cp[0], cp[1])), (cp[0], cp[1], zc)], .055, 8, "#3c4044")
    # --- NE face(s): punched grid, one stack of small balconies
    vent_v = v0 + (nf - 1) * fh + fh - 1.0
    for w in (w_ne or []):
        nb = max(1, round(w.L / 3.2))
        facade(m, w, 0, r, "plaster", wc, nf, nb, fh, v0, ww=1.55, wh=1.62, sillh=.92, style="white")
        _weather(m, w, r, wc, zg)
        s = w.L / nb
        for k in range(nb):                                                   # high vents under the parapet
            m.panel("metal_dark", w, k * s + (s - .55) / 2, vent_v, .55, .62, .045, "#33383c")
        if w is max(w_ne, key=lambda t: t.L):
            bk = max(1, min(nb - 2, int(nb * .38)))                           # balcony stack pinned ~1/3 in
            for f in range(4, nf):                          # balcony stack, floors 4..top
                u = bk * s + (s - 2.1) / 2
                vf = v0 + f * fh
                m.block("plaster", w, u - .12, vf - .10, 2.34, .26, 0, .62, SLAB)
                m.panel("rail", w, u, vf + .16, 2.1, .82, .60, RAIL)
                m.panel("metal", w, u - .02, vf + .98, 2.14, .05, .62, "#b9bdbe")
            # AC units beside some windows
            for f in range(1, nf):
                for k in range(nb):
                    if r.random() < .22:
                        u = k * s + (s + 1.55) / 2 + .12
                        vf = v0 + f * fh + .92
                        m.block("metal", w, u, vf - .30, .58, .40, .02, .30, "#c9c6bd")
            _rust(m, w, w.L - 3.2, w.L - .25, r)                              # streaks from the parapet
    # --- end faces: plain punched grid. The NW end (its q meets the loggia corner) keeps a
    # blank strip beside that corner and narrow windows elsewhere (photos 2/4)
    for _e, w in ws:
        if w.L < 1.2 or (w_sw is not None and same(w, w_sw)) or (w_ne and any(same(w, t) for t in w_ne)):
            continue
        if w_sw is not None and math.hypot(w.q[0] - w_sw.p[0], w.q[1] - w_sw.p[1]) < .6:
            ops = []
            u = .7
            while u + 1.3 <= w.L - 3.4:
                for f in range(nf):
                    ops.append(Opening(u, v0 + f * fh + .92, 1.3, 1.62, .16))
                m.panel("metal_dark", w, u + (1.3 - .55) / 2, vent_v, .55, .62, .045, "#33383c")
                u += 2.3
            m.wall("plaster", w, ops, wc)
            for o in ops:
                window(m, w, o.u, o.v, o.w, o.h, 0, "white", r)
            _weather(m, w, r, wc, zg)
            _rust(m, w, w.L - 3.2, w.L - .25, r)
        else:
            nb = max(1, round(w.L / 3.2))
            facade(m, w, 0, r, "plaster", wc, nf, nb, fh, v0, ww=1.45, wh=1.55, sillh=.92, style="white")
            _weather(m, w, r, wc, zg)
            s = w.L / nb
            for k in range(nb):
                m.panel("metal_dark", w, k * s + (s - .55) / 2, vent_v, .55, .62, .045, "#33383c")
            for f in range(1, nf):
                for k in range(nb):
                    if r.random() < .18:
                        m.block("metal", w, k * s + (s + 1.45) / 2 + .1, v0 + f * fh + .62, .58, .40, .02, .30, "#c9c6bd")
    return ws, w_sw


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    parts = b.get("parts") or [dict(id=b["id"], ring=b["ring"], holes=b.holes, levels=b["levels"], height=b["height"])]
    zg, z0 = b.zg, b.z0
    wc = P.get("wall_color") or WALL
    wgc = P.get("wall_color2") or WING
    rc = P.get("roof_color") or ROOF
    sc = P.get("accent") or SIGN
    hmul = (P.get("height") or 0) / 40.0 if P.get("height") else 1.0

    if lod == 2:
        for p in parts:
            zt = zg + (p.get("height") or b.height) * (hmul if p["id"] == "w251844234" else 1.0)
            m.prism("flat", _ccw(p["ring"]), z0, zt, [], color=wc, top_mat="flat", top_color=rc)
        return

    tower = next((p for p in parts if p["id"] == "w251844234"), None)
    ent_u = 10.5
    for p in parts:
        ring = _ccw(p["ring"]); holes = p.get("holes") or []
        ht = p.get("height") or b.height
        if p is tower:
            ht = ht * hmul
        zt = zg + ht
        lv = p.get("levels")
        nf = max(1, int(lv) if lv else round(ht / 3.8))
        fh = ht / nf
        v0 = zg - z0
        if p is tower:
            if lod == 0:
                tws, w_sw = tower_build(m, ring, holes, z0, zg, zt, fh, nf, r, wc, ent_u)
                if w_sw is not None:
                    roof_sign(m, w_sw, zt, sc, anchor="start")    # ПИРОГОВ at the north end, photo 5
                w_ne = [w for _e, w in tws if w.L > 12 and w.n[0] * .82 + w.n[1] * .57 > .95]
                if w_ne:
                    roof_sign(m, max(w_ne, key=lambda t: t.L), zt, sc, anchor="end")
                # white stair bulkhead + antenna masts on the tower roof (photos 2 and 4),
                # masts kept at the NW corner (photo 5) and clear of the sign letters
                aw = max(tws, key=lambda t: t[1].L)[1]
                w_e7 = next((w for _e, w in tws if w_sw is not None and
                             math.hypot(w.q[0] - w_sw.p[0], w.q[1] - w_sw.p[1]) < .6), None)
                masts = [(aw, aw.L - 4.0)]
                if w_e7 is not None:
                    masts.insert(0, (w_e7, w_e7.L - 0.6))
                for mw, uu in masts:
                    cp = mw.at(uu, 0, -3.2)
                    m.tube("metal_dark", [(cp[0], cp[1], zt), (cp[0], cp[1], zt + 4.6)], .05, 6, "#5c5f63")
                    for k in range(2):
                        zz = zt + 3.4 + k * .8
                        m.tube("metal_dark", [(cp[0] - .45, cp[1], zz), (cp[0] + .45, cp[1], zz)], .022, 4, "#5c5f63")
                        m.box("metal", (cp[0] + .3, cp[1], zz + .35), (.5, .06, .34), 0, "#cfd2d4")
                pw = aw.at(aw.L - 8, 0, -3.4)
                m.box("plaster", (pw[0], pw[1], zt + 1.3), (3.2, 2.4, 2.6), aw.angle, "#d9d6cc")
            else:
                m.prism("flat", ring, z0, zt, [], color=wc, top_mat="flat", top_color=rc)
        else:
            ws = walls(ring, holes, z0, zt)
            for _e, w in ws:
                if w.L < .5:
                    continue
                nb = max(1, round(w.L / 3.2))
                if lod == 0:
                    facade(m, w, 0, r, "plaster", wgc, nf, nb, fh, v0, ww=1.5, wh=1.6, sillh=.88)
                    _weather(m, w, r, wgc, zg)
                else:
                    facade(m, w, 1, r, "flat", wgc, nf, nb, fh, v0, ww=1.5, wh=1.6, sillh=.88)
        flat_roof(m, _Shim(ring, holes, rc), zt, lod, r,
                  parapet=.5 if p is tower else .42, color=rc, details=False)

    if lod == 0:
        # paved yard around the whole campus
        m.drape("paving", Polygon(b.ring).buffer(1.2), .05, 2.5, "#a29d92")