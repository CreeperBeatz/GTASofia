"""w1346220611 — бул. Джеймс Баучер 51, Лозенец (cell c23_05).

A 20-storey office tower standing at the corner of бул. Джеймс Баучер and
ул. Кораб планина, beside a one-storey glass shopfront podium (ЦКБ bank, a
stationery shop, a bankomat and a parcel locker along the boulevard).  The
two cadastre parts tile the outline exactly: the tower ring (20 levels,
58.5 m) closes the Кораб планина / service corner, the podium ring (1 level,
4.0 m) wraps the boulevard - so the tower's street walls get the lobby and
the office entrance, and its other walls rise straight out of the podium
roof.  Nothing is redrawn here; every outline comes from b["parts"].

There are no photos of this building, so the design is the standard Sofia
2000s office idiom: light concrete band facade with blue-grey ribbon glass
per floor behind thin continuous mullions; a dark-glass tower lobby under a
steel canopy; an aluminium-grid shopfront podium with plinth, fascia
light-boxes and a flat roof with parapet, plant box and mast.

Local frame: wall-local u along the wall, v up from b.z0 (metres), n out
from the wall face.  Sizes are named constants below.
"""
import math
from ks import Wall
from signs import sign_uv

# ---- palette (sun-faded, dusty greys - muted like a 2000s office building)
CONC    = "#c9c3b3"    # warm light concrete bands
CONC_D  = "#b1ab9b"    # shaded concrete, plinth, plant box
CONC_P  = "#d7d1c1"    # corner piers, sun-bleached
GLASS   = "#5d6d7a"    # blue-grey office glass
GLASS_D = "#303c46"    # lobby and entrance glass (darker)
DOORGL  = "#3a4650"    # door leaves
SHOPG   = "#3c4850"    # shopfront tinted film (matte: mirror glass showed ugly bay patches)
METAL   = "#565a5e"    # mullions, frames, coping
METAL_D = "#33363a"    # canopies, shadow gaps, mast
ROOF    = "#57544c"    # bitumen roofs (not black - sun-faded gravel)
PLINTH  = "#98948a"    # dusty plinth band
FASCIA  = "#d9d4c6"    # fascia light-box
LOCKER  = "#596054"    # parcel locker cabinet, dusty olive
SPAND   = "#39434d"    # dark spandrel panel behind the tower ribbon glass
MIXED   = "#8b9096"    # lod2: whole tower, one flat colour
PODM2   = "#4d565e"    # lod2: whole podium

PIER     = .55         # tower corner pier width
BAND     = 1.55        # ribbon glass height per floor
GFH      = 3.6         # tower ground-floor height (lobby level)
MULL_SP  = 2.1         # tower mullion spacing target, m
SHOP_BAY = 1.45        # shopfront mullion spacing target, m
PLINTH_H = .35         # plinth reveal above the ground-floor level

# fascia sign sizes (4:1 atlas cells), keyed by OSM kind
SIGN_SZ = {"amenity=bank": (2.4, .60),
           "shop=stationery": (2.0, .50),
           "amenity=atm": (1.6, .40)}
# per podium wall shop-glass tint - fixed, no rng (lod0 and lod1 must agree)
SHOP_MULT = [1.0, .92, .96, .88, .94]
# podium roof AC positions (x, y, rot deg) - verified >= 3.4 m inside the podium roof
POD_UNITS = [((2850.0, -559.0), 21), ((2846.0, -563.0), 21), ((2822.0, -544.0), 21)]


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def _door(m, w, uc, v0, wd, h):
    """Glass door leaf + metal frame, 9/10 cm proud of the shop glass."""
    m.panel("plastic", w, uc - wd / 2, v0, wd, h, .09, DOORGL)
    m.panel("metal", w, uc - wd / 2 - .07, v0, .07, h + .07, .10, METAL)
    m.panel("metal", w, uc + wd / 2, v0, .07, h + .07, .10, METAL)
    m.panel("metal", w, uc - wd / 2 - .07, v0 + h, wd + .14, .07, .10, METAL)


def _sign(m, w, uc, kind, fv0, fv1):
    """One fascia sign: textured quad from the district atlas, 13 cm proud."""
    wd, h = SIGN_SZ.get(kind, (1.8, .45))
    v0 = fv0 + (fv1 - fv0 - h) / 2
    m.quad("sign", w.at(uc - wd / 2, v0, .13), w.at(uc + wd / 2, v0, .13),
           w.at(uc + wd / 2, v0 + h, .13), w.at(uc - wd / 2, v0 + h, .13), uv=sign_uv(kind))


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    parts = sorted(b["parts"], key=lambda p: (p["levels"], p["height"]))
    pp, tp = parts[0], parts[-1]                       # podium part, tower part
    pod = [tuple(p) for p in pp["ring"]]
    tow = [tuple(p) for p in tp["ring"]]
    R = [tuple(p) for p in b["ring"]]
    VG = zg - z0                                       # ground-floor level above the wall base
    zp = zg + pp["height"]; PH = zp - z0               # podium roof / top of its walls
    zt = zg + tp["height"]; ztv = zt - z0              # tower eaves
    NUP = int(tp["levels"]) - 1                        # upper floors above the ground floor
    uh = (tp["height"] - GFH) / NUP                    # upper floor height

    # ---- per-floor glass tints: drawn FIRST, in the same order for every
    # ---- lod, so lod0 and lod1 show identical colours.
    tints = []
    for f in range(NUP):
        k = .90 + .16 * r.random()          # wider range: floors must not read as one flat sheet
        if r.random() < .18: k *= .85       # occasional darker floor, like replaced glazing
        tints.append(k)

    # ---- walls.  Tower: all four, full height (the stretches that face the
    # ---- podium are occluded by it below zp).  Podium: only its outer edges
    # ---- (the ones lying on the outline); its inner edges are the tower.
    tw = [Wall(tow[i], tow[(i + 1) % len(tow)], z0, zt) for i in range(len(tow))]
    # per-bay glazing jitter, drawn in the same order for every lod: the ribbon
    # is real bay-by-bay curtain wall, not one sheet, and the jitter hides the
    # viewer's mirror patches inside controlled variation
    nms = [max(1, int(round((w.L - 2 * PIER) / MULL_SP))) for w in tw]
    jit = [[.97 + .06 * r.random() for _ in range(nms[wi])]
           for wi in range(len(tw)) for f in range(NUP)]
    near = lambda p, q: abs(p[0] - q[0]) < .06 and abs(p[1] - q[1]) < .06
    outer = [any(near(pod[i], R[k]) and near(pod[(i + 1) % len(pod)], R[(k + 1) % len(R)])
                 for k in range(len(R))) for i in range(len(pod))]
    pw = [Wall(pod[i], pod[(i + 1) % len(pod)], z0, zp) for i in range(len(pod)) if outer[i]]
    inner = [(pod[i], pod[(i + 1) % len(pod)]) for i in range(len(pod)) if not outer[i]]

    def on_wall(pt, w):
        dx, dy = pt[0] - w.p[0], pt[1] - w.p[1]
        return dx * w.n[0] + dy * w.n[1], dx * w.d[0] + dy * w.d[1]    # (signed perp, u)

    # ---- which stretches of each tower wall face the podium (shared)
    def shared_spans(w):
        out = []
        for a, c in inner:
            pa, ua = on_wall(a, w); pc, uc = on_wall(c, w)
            if abs(pa) <= .08 and abs(pc) <= .08 and \
               abs(w.d[0] * (c[1] - a[1]) - w.d[1] * (c[0] - a[0])) <= .1:
                out.append((min(ua, uc), max(ua, uc)))
        return out

    def exposed_spans(w, spans):
        res = [(0.0, w.L)]
        for u0, u1 in sorted(spans):
            nxt = []
            for a0, a1 in res:
                if u1 <= a0 + 1e-6 or u0 >= a1 - 1e-6: nxt.append((a0, a1))
                else:
                    if u0 > a0 + 1e-6: nxt.append((a0, u0))
                    if u1 < a1 - 1e-6: nxt.append((u1, a1))
            res = nxt
        return res

    tow_exp = [exposed_spans(w, shared_spans(w)) for w in tw]

    # ---- tenants: project each POI / entrance point onto the walls.
    # ---- Tower walls first: the Енергопроект office sits on outline edge 0,
    # ---- which is the tower's service wall (u 23.2), not the podium corner.
    def edge_point(ei, at):
        a, c = R[ei], R[(ei + 1) % len(R)]
        dx, dy = c[0] - a[0], c[1] - a[1]
        L = math.hypot(dx, dy)
        return (a[0] + dx / L * at, a[1] + dy / L * at)

    def place(pt):
        for tag, walls in (("tow", tw), ("pod", pw)):
            for wi, w in enumerate(walls):
                perp, u = on_wall(pt, w)
                if abs(perp) <= .08 and -.01 <= u <= w.L + .01:
                    return tag, wi, min(max(u, 0.0), w.L)
        return None, None, None

    ten = {"tow": {i: [] for i in range(len(tw))}, "pod": {i: [] for i in range(len(pw))}}

    def add_tenant(tag, wi, u, kind):
        if tag is not None: ten[tag][wi].append((u, kind))

    for poi in b.get("pois") or []:
        add_tenant(*place(edge_point(poi["edge"], poi["at"])), poi["kind"])
    for e in b.get("entrances") or []:
        if e.get("kind") == "main":
            add_tenant(*place(edge_point(e["edge"], e["at"])), "main")

    # ============================== lod 2: two flat prisms
    if lod == 2:
        m.prism("flat", pod, z0, zp, color=PODM2)
        m.prism("flat", tow, z0, zt, color=MIXED)
        return

    # ============================== lod 1: prisms + the two colour bands
    if lod == 1:
        m.prism("concrete", tow, z0, zt, color=CONC, top_color=ROOF)
        for wi, w in enumerate(tw):
            bay = (w.L - 2 * PIER) / nms[wi]
            for f in range(NUP):
                v0 = VG + GFH + f * uh + .90
                m.panel("concrete", w, PIER, v0, w.L - 2 * PIER, BAND, .025, _tint(SPAND, tints[f]))
                for k in range(nms[wi]):
                    m.panel("glass", w, PIER + k * bay, v0, bay, BAND, .05,
                            _tint(GLASS, tints[f] * jit[wi * NUP + f][k]))
        m.prism("plaster", pod, z0, zp, color=CONC, top_color=ROOF)
        for wi, w in enumerate(pw):
            m.panel("concrete", w, 0, 0, w.L, VG + PLINTH_H, .02, PLINTH)
            m.panel("plastic", w, 0, VG + PLINTH_H, w.L, 2.8, .05, _tint(SHOPG, SHOP_MULT[wi % len(SHOP_MULT)]))
            m.panel("plastic", w, 0, VG + 3.15, w.L, .7, .05, FASCIA)
            m.panel("metal", w, 0, VG + 3.85, w.L, .15, .07, METAL_D)
            m.block("concrete", w, 0, PH, w.L, .85, -.12, .12, CONC_D)
            for (u, kind) in ten["pod"][wi]:
                if kind in SIGN_SZ: _sign(m, w, u, kind, VG + 3.15, VG + 3.85)
        return

    # ============================== lod 0 ==============================
    # ---- tower: concrete walls, plinth, corner piers, ground floor
    for wi, w in enumerate(tw):
        m.wall("concrete", w, color=CONC)
        m.panel("concrete", w, 0, 0, w.L, VG, .02, CONC_D)
        m.block("concrete", w, 0, 0, PIER, ztv, 0, .09, CONC_P)
        m.block("concrete", w, w.L - PIER, 0, PIER, ztv, 0, .09, CONC_P)
        here = ten["tow"][wi]
        for (e0, e1) in tow_exp[wi]:
            el = e1 - e0
            if el < 1.2: continue
            if not shared_spans(w) and el >= 6:        # fully exposed: the tower lobby
                m.panel("plastic", w, PIER, VG + .08, w.L - 2 * PIER, 2.92, .045, GLASS_D)
                uc = w.L / 2
                _door(m, w, uc, VG + .08, 2.4, 2.5)
                m.block("metal_dark", w, uc - 2.2, VG + 3.05, 4.4, .22, 0, 1.8, METAL_D)
                for su in (uc - 1.9, uc + 1.9):        # canopy columns
                    m.box("metal_dark", w.at(su, VG + 1.525, 1.58), (.16, .16, 3.05), 0, METAL_D)
            elif any(k == "office=yes" for (_, k) in here):   # service-side office entrance
                up = [u for (u, k) in here if k == "office=yes"][0]
                uc = min(max(up, e0 + 1.2), e1 - 1.2)
                m.panel("plastic", w, uc - .6, VG + .08, 1.2, 2.2, .09, DOORGL)     # door
                m.panel("plastic", w, uc + .8, VG + .08, 1.8, 2.2, .045, GLASS_D)   # sidelight
                for fu in (uc - .67, uc + .6, uc + 2.6):
                    m.panel("metal", w, fu, VG + .08, .07, 2.27, .10, METAL)
                m.panel("metal", w, uc - .67, VG + 2.28, 3.34, .07, .10, METAL)
                m.block("metal_dark", w, uc - .9, VG + 2.5, 3.8, .12, 0, .9, METAL_D)
            else:                                      # plain office windows
                nb = max(1, int(round(el / 3.2)))
                ww = min(1.6, el / nb - .6)
                for k in range(nb):
                    wc = e0 + (k + .5) * el / nb
                    m.panel("plastic", w, wc - ww / 2, VG + .9, ww, 1.5, .045, GLASS)
                    m.panel("metal", w, wc - ww / 2 - .06, VG + .9, .06, 1.56, .05, METAL)
                    m.panel("metal", w, wc + ww / 2, VG + .9, .06, 1.56, .05, METAL)
                    m.panel("metal", w, wc - ww / 2 - .06, VG + 2.4, ww + .12, .06, .05, METAL)
        # ---- ribbon glass per floor, shadow lines, continuous mullions
        nm = nms[wi]; bay = (w.L - 2 * PIER) / nm
        for f in range(NUP):
            v0 = VG + GFH + f * uh + .90
            m.panel("concrete", w, PIER, v0, w.L - 2 * PIER, BAND, .025, _tint(SPAND, tints[f]))
            for k in range(nm):
                m.panel("glass", w, PIER + k * bay, v0, bay, BAND, .05,
                        _tint(GLASS, tints[f] * jit[wi * NUP + f][k]))
            m.panel("metal_dark", w, PIER, v0 - .07, w.L - 2 * PIER, .07, .075, METAL_D)
            m.panel("metal_dark", w, PIER, v0 + BAND, w.L - 2 * PIER, .07, .075, METAL_D)
        for k in range(1, nm):
            m.panel("metal", w, PIER + k * bay - .04, VG + GFH, .08, ztv - VG - GFH, .10, METAL)

    # ---- tower roof: bitumen, parapet, plant box, mast, AC units
    m.polygon("roof_bitumen", tow, zt, color=ROOF)
    for w in tw:
        m.block("concrete", w, 0, ztv, w.L, .9, 0, .12, CONC)
    wA = tw[0]                                          # positions verified inside the ring
    pb = wA.at(wA.L / 2, 0, -15.4)
    m.box("concrete", (pb[0], pb[1], zt + 1.0), (6.5, 4.5, 2.0), wA.angle, CONC_D)
    ms = wA.at(wA.L / 2 + 5.0, 0, -9.0)
    m.box("metal_dark", (ms[0], ms[1], zt + 1.75), (.14, .14, 3.5), 0, METAL_D)
    for au, an in ((6.5, -8.0), (5.8, -12.5)):
        ap = wA.at(au, 0, an)
        m.box("metal", (ap[0], ap[1], zt + .5), (1.4, 1.0, 1.0), wA.angle, METAL)

    # ---- podium roof: bitumen + AC units on the verified spots
    m.polygon("roof_bitumen", pod, zp, color=ROOF)
    for (uxy, rot) in POD_UNITS:
        m.box("metal", (uxy[0], uxy[1], zp + .45), (1.6, 1.1, .9), rot, METAL)

    # ---- shopfront podium: plinth, glass, mullions, fascia, coping, parapet
    for wi, w in enumerate(pw):
        m.wall("plaster", w, color=CONC)
        m.panel("concrete", w, 0, 0, w.L, VG + PLINTH_H, .02, PLINTH)
        m.panel("plastic", w, 0, VG + PLINTH_H, w.L, 2.8, .05, _tint(SHOPG, SHOP_MULT[wi % len(SHOP_MULT)]))
        zones = [(u, 1.2, True) for (u, k) in ten["pod"][wi] if k in ("main", "amenity=bank", "shop=stationery")]
        zones += [(u, 1.0, True) for (u, k) in ten["pod"][wi] if k == "amenity=parcel_locker"]
        zones += [(u, .8, False) for (u, k) in ten["pod"][wi] if k == "amenity=atm"]
        nb = max(2, int(round(w.L / SHOP_BAY)))
        bay = w.L / nb
        for k in range(nb + 1):
            u = min(max(k * bay - .035, 0), w.L - .07)
            if any(abs(u + .035 - zc) < cl for zc, cl, _ in zones): continue
            m.panel("metal", w, u, VG + PLINTH_H, .07, 2.8, .075, METAL)
        for k in range(nb):                                  # transom rail: two registers, not one mirror sheet
            uc = (k + .5) * bay
            if any(abs(uc - zc) < cl + .1 for zc, cl, cross in zones if cross): continue
            m.panel("metal_dark", w, k * bay + .07, VG + 2.32, bay - .14, .06, .095, METAL_D)
        m.panel("plastic", w, 0, VG + 3.15, w.L, .7, .05, FASCIA)
        m.panel("metal", w, 0, VG + 3.85, w.L, .15, .07, METAL_D)
        m.block("concrete", w, 0, PH, w.L, .85, -.12, .12, CONC_D)
        # ---- tenants: doors, signs, locker, bankomat
        for (u, kind) in ten["pod"][wi]:
            if kind == "main":
                _door(m, w, u, VG + PLINTH_H, 2.0, 2.5)
                m.block("metal_dark", w, u - 1.5, VG + 2.95, 3.0, .12, 0, 1.0, METAL_D)   # entrance canopy
                for su in (u - 1.35, u + 1.35):
                    m.box("metal", w.at(su, VG + 1.475, .9), (.1, .1, 2.95), 0, METAL)
            elif kind in ("amenity=bank", "shop=stationery"): _door(m, w, u, VG + PLINTH_H, 1.8, 2.4)
            elif kind == "amenity=atm":
                m.block("metal", w, u - .45, VG + PLINTH_H, .9, 1.4, .05, .55, "#4d5257")
                m.panel("metal_dark", w, u - .3, VG + 1.05, .6, .45, .57, "#1e2226")
            elif kind == "amenity=parcel_locker":
                m.block("plastic", w, u - .6, VG + PLINTH_H, 1.2, 2.2, .05, .55, LOCKER)
                m.panel("metal_dark", w, u - .2, VG + 1.15, .4, .3, .57, "#22262a")
            if kind in SIGN_SZ: _sign(m, w, u, kind, VG + 3.15, VG + 3.85)