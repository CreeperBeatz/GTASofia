"""Garages, sheds, transformer stations, industry, carports, construction sites, guard huts.
Rusty, dusty, practical: concrete and corrugated sheet, metal doors, flat or sawtooth roofs.

Params: wall_color, wall_color2, accent, roof_color, style ("garage" "shed" "substation" "hall"
"carport" "construction" "kiosk" "guard" "greenhouse"), roof ("flat" "gable" "sawtooth" "mono"),
levels, height, doors (bool)."""
import math
import numpy as np
from ks import Wall, Opening

CONC = ["#b3aea2", "#a8a49a", "#bcb7aa", "#9d9a92", "#b0aca0"]            # dusty concrete
PLAST = ["#c9c2b2", "#b9b5aa", "#cfc8b8", "#aca89e", "#c4bda9"]           # faded plaster / kiosk
RUST = ["#8a5f43", "#7c6a54", "#6f7a70", "#94897b", "#7f5638", "#8d8578", "#6e7d84"]   # sheeting, faded
DOOR = ["#8f8a7e", "#989084", "#84796b", "#8e8a80", "#9a9284", "#7d7466", "#8a8578"]   # garage / shutter steel: dusty beige-grey, never blue glass
SHEDD = ["#6f675c", "#7a6a52", "#675f54", "#77685a", "#6d655a"]                        # weathered wood / zinc shed doors
ROOFM = ["#6f7a76", "#7d7466", "#5f6a6e", "#84705a", "#71787a"]            # rusty sheet roofs (sheds only)
GRAYR = ["#909595", "#9a9c96", "#878c8d", "#a0a29a", "#93989a"]            # weathered grey flat roofs
CANOPY = ["#c8cbcc", "#c3c7c8", "#ced1d1", "#bfc4c5", "#d2d4d3"]           # light grey canopy decks:
# no petrol canopy or market hall is tiled - a flat pale metal deck is the norm
DARK = "#3a3d40"


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def walls(ring, holes, z0, z1):
    """(edge record or None, Wall) for outline and courtyards; every Wall faces outwards."""
    R = _ccw(ring); out = []
    for i in range(len(R)): out.append((None, Wall(R[i], R[(i + 1) % len(R)], z0, z1)))
    for h in holes or []:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h)))
        h = h if a < 0 else h[::-1]
        for i in range(len(h)): out.append((None, Wall(h[i], h[(i + 1) % len(h)], z0, z1)))
    return out


def road_wall(b, ws, min_len=0):
    """The wall that faces the nearest street (door side); falls back to the longest free wall.
    min_len: walls shorter than this (garage doors 2.7-3.2 m) are skipped first."""
    E = {e["i"]: e for e in b.get("edges") or []}
    if not E: return max(ws, key=lambda t: t[1].L)[1]
    def free(e, i): return e["party"] < .5
    def roomy(e, i): return free(e, i) and i < len(ws) and ws[i][1].L >= min_len
    for cond in (lambda e, i: roomy(e, i) and e.get("road_dist", 99) < 60, roomy, free):
        cand = [(e, i) for i, e in E.items() if cond(e, i)]
        if cand:
            e = min(cand, key=lambda t: t[0].get("road_dist", 99))[0]
            return ws[e["i"]][1] if e["i"] < len(ws) else None
    cand = [(e, i) for i, e in E.items()]
    e = min(cand, key=lambda t: t[0].get("road_dist", 99))[0]
    return ws[e["i"]][1] if e["i"] < len(ws) else None


def _frame(ring):
    """(angle deg of the longest edge, centre, local bounds of the ring around the centre)."""
    R = np.array(_ccw(ring), float); d = np.roll(R, -1, 0) - R
    L = np.hypot(d[:, 0], d[:, 1]); i = int(np.argmax(L))
    ang = math.degrees(math.atan2(d[i, 1], d[i, 0])); c = math.radians(-ang)
    ca, sa = math.cos(c), math.sin(c); ctr = (float(R[:, 0].mean()), float(R[:, 1].mean()))
    u = (R[:, 0] - ctr[0]) * ca - (R[:, 1] - ctr[1]) * sa; v = (R[:, 0] - ctr[0]) * sa + (R[:, 1] - ctr[1]) * ca
    return ang, ctr, (float(u.min()), float(v.min()), float(u.max()), float(v.max()))


def _l2w(centre, ang):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang)); cx, cy = centre
    return lambda u, v, z=0: (cx + u * ca - v * sa, cy + u * sa + v * ca, z)


def same(w1, w2):
    """Two walls are the same facade edge."""
    return np.allclose(w1.p, w2.p, atol=1e-6) and np.allclose(w1.q, w2.q, atol=1e-6)


def _tint(c, f):
    """Colour c multiplied by f (>1 lighter, <1 darker / dirtier)."""
    c = c.lstrip("#"); v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, int(x * f))):02x}" for x in v)


def _weather(m, w, r, color, zg, op=(), mat="plaster", draw=True):
    """Street grime so walls stop looking factory-clean: rain streaks under the eaves,
    a dust band at the base, now and then a poster and a faded tag. Skips openings.
    draw=False keeps the random draws (same pattern on every lod) but adds no geometry."""
    if w.L < 1.2 or w.H < 1.6: return
    gv = max(0.0, zg - w.z0)
    def hit(u, v, pw, ph):
        return any(not (u + pw < o.u or u > o.u + o.w or v + ph < o.v or v > o.v + o.h) for o in op)
    for k in range(r.randint(1, 3)):                       # rain streaks from the eaves
        pw = r.uniform(.07, .18); hgt = r.uniform(.6, min(2.2, w.H * .55))
        pu = r.uniform(.15, max(.2, w.L - .15 - pw)); pv = w.H - hgt
        st = r.uniform(.76, .9)
        if draw and not hit(pu, pv, pw, hgt): m.panel(mat, w, pu, pv, pw, hgt, .02, _tint(color, st))
    ph = r.uniform(.22, .4)                                # dust / splash band at the base
    if draw and not hit(0, gv, w.L, ph): m.panel(mat, w, 0, gv, w.L, ph, .02, _tint(color, 1.07))
    if r.random() < .35 and w.L > 2.2:                     # poster, maybe a tag beside it
        pw = r.uniform(.3, .5); ph = pw * r.uniform(1.2, 1.5)
        pu = r.uniform(.4, max(.5, w.L - .4 - pw)); pv = gv + r.uniform(.9, 1.4)
        tag = r.random(); cc = r.choice(["#c8c2b4", "#b9ae9a", "#a8b0ac", "#c2aea0"])
        tu = r.uniform(.5, .9); tv = r.uniform(.12, .2); tc = r.choice(["#7d6a68", "#5f6d74", "#6d7460"])
        if draw and not hit(pu, pv, pw, ph):
            m.panel("flat", w, pu, pv, pw, ph, .03, cc)
            if tag < .4:
                m.panel("flat", w, min(w.L - .3, pu + pw + .15), pv + .1, tu, tv, .03, tc)


def _deck(m, ring, holes, z, lod, r, color, wall=None, parapet=.35, mat="roof_bitumen"):
    """Flat utility roof: deck plus a low parapet with a metal cap. Nothing else: a garage,
    a kiosk or a substation gets no stair house on the roof (parts.roofs.flat_roof adds a
    3.2 x 2.6 m bunkhouse with a brown door even when details=False)."""
    m.polygon(mat, _ccw(ring), z, holes, color)
    if parapet > .05 and lod < 2:
        R = _ccw(ring); t = .12; col = _tint(wall or color, 1.06)
        m.sweep("plaster", [(-t, 0.), (-t, parapet), (t, parapet), (t, 0.)], R, z, closed=True, color=col)
        m.sweep("metal_dark", [(-.17, parapet - .02), (-.17, parapet + .045), (.17, parapet + .045), (.17, parapet - .02)],
                R, z, closed=True, color="#5c5f63")


def _bands(m, w, op, color, mat="concrete", ph=.45):
    """Plinth at the base and a light line under the eaves, split around the openings:
    long blank garage walls stop reading as one sheet of concrete."""
    if w.L < 1.2 or w.H < 1.5: return
    def run(v0, v1, tint):
        xs = sorted(set([0.0, w.L] + [max(0., min(o.u, w.L)) for o in op] + [max(0., min(o.u + o.w, w.L)) for o in op]))
        for a, b in zip(xs, xs[1:]):
            if b - a < .08: continue
            mid = (a + b) / 2
            if any(o.u - 1e-6 < mid < o.u + o.w + 1e-6 and o.v - 1e-6 < v1 and v0 < o.v + o.h - 1e-6 for o in op): continue
            m.panel(mat, w, a, v0, b - a, v1 - v0, .04, _tint(color, tint))
    run(0., min(ph, w.H * .3), .8)                          # plinth: darker painted base
    run(w.H - .13, w.H - .01, 1.12)                         # eaves line


def _win(m, w, u, v, wd, h):
    """Small workshop window in an already cut opening: recessed glass, painted frame."""
    m.panel("glass", w, u, v, wd, h, -.06, "#4c565c")
    m.block("pvc", w, u - .06, v - .06, wd + .12, .08, 0, .05, "#d9d6ce")
    m.block("pvc", w, u - .06, v + h - .02, wd + .12, .08, 0, .05, "#d9d6ce")
    m.block("pvc", w, u - .06, v, .08, h, 0, .05, "#d9d6ce")
    m.block("pvc", w, u + wd - .02, v, .08, h, 0, .05, "#d9d6ce")


def _simp(ring, tol=.6):
    from shapely.geometry import Polygon
    q = Polygon(ring).simplify(tol)
    return list(q.exterior.coords)[:-1] if q.geom_type == "Polygon" else ring


# ---------------------------------------------------------------- small pieces
def corrugated(m, mat, w, color, step=.3, amp=.025):
    """Wavy sheeting covering wall w: alternating ribs out and in."""
    n = max(2, int(w.L / step)); us = np.linspace(0, w.L, n + 1)
    off = [amp if i % 2 else -amp * .3 for i in range(n + 1)]
    for i in range(n):
        m.quad(mat, w.at(us[i], 0, off[i]), w.at(us[i + 1], 0, off[i + 1]), w.at(us[i + 1], w.H, off[i + 1]), w.at(us[i], w.H, off[i]), color)


def metal_door(m, w, u, v, wd, h, lod, color, r=None):
    """Roller shutter / sheet door: recessed slatted leaf in a concrete surround.
    Painted steel (pvc, no metallic sheen): a garage door must not read as blue glass."""
    if lod == 0:
        m.block("concrete", w, u - .1, v, wd + .2, .12, -.16, .02, "#a19d93")                 # lintel
        m.block("concrete", w, u - .1, v, .1, h, -.16, .02, "#a19d93"); m.block("concrete", w, u + wd, v, .1, h, -.16, .02, "#a19d93")
        m.panel("pvc", w, u, v, wd, h, -.14, _tint(color, .8))
        k = max(4, int(h / .4)); bh = h / k
        for i in range(k):                       # slats: alternating light / dark bands, rolled steel
            m.panel("pvc", w, u, v + i * bh + bh * .06, wd, bh * .82, -.12, _tint(color, 1.12 if i % 2 else .86))
        m.block("metal_dark", w, u, v, wd, .12, -.13, -.05, "#43474a")                        # bottom bar
        m.block("metal_dark", w, u + wd / 2 - .1, v + .16, .2, .06, -.11, -.05, "#3f4245")    # handle
    else:
        m.panel("pvc", w, u, v, wd, h, -.02, color)
        for i in range(1, 4):                    # slat lines: the leaf still reads as a shutter far off
            m.panel("pvc", w, u, v + h * i / 4 - .015, wd, .03, 0., _tint(color, .7))


def louvre(m, w, u, v, wd, h, lod, color):
    """Steel door with louvre slats (transformer station)."""
    if lod == 0:
        m.block("concrete", w, u - .1, v - .02, wd + .2, h + .12, -.16, .02, "#8f8b81")       # concrete surround
        m.panel("metal", w, u, v, wd, h, -.12, _tint(color, .72))
        n = max(4, int(h / .26))
        for i in range(n):                       # slats stand proud and dark: read as louvres from the street
            m.block("metal_dark", w, u + .05, v + .1 + i * h / n, wd - .1, h / n * .55, -.11, .02,
                    _tint(color, .55 if i % 2 else .7))
        m.block("metal_dark", w, u + wd / 2 - .025, v, .05, h, -.11, .03, "#33383a")          # centre gap
        m.block("metal_dark", w, u + wd - .32, v + h * .42, .14, .06, -.11, .02, "#3a3d40")   # handle plate
    else:
        m.panel("metal", w, u, v, wd, h, -.02, color)


def warn_sign(m, w, u, v, s=.42, lod=0):
    """Electrical warning: yellow triangle with a dark bolt."""
    a = w.at(u, v, .04); b = w.at(u + s, v, .04); c = w.at(u + s / 2, v + s * .9, .04)
    m.tri("sign", [a, b, c], None, "#d8b52a")
    if lod == 0:
        p = w.at(u + s / 2, v + s * .18, .05); q = w.at(u + s / 2 + .05, v + s * .55, .05); t = w.at(u + s / 2 - .04, v + s * .5, .05)
        m.quad("metal_dark", p, q, w.at(u + s / 2 - .01, v + s * .62, .05), t, color="#2c2c2c")


def window_band(m, w, lod, r, glass="#4c565c"):
    """High band of industrial glazing near the eaves: recessed glass with mullions."""
    bh = min(1.4, w.H * .32); v0 = w.H - bh - .45
    if v0 < .3 or w.L < 2: return
    m.panel("glass", w, .35, v0, w.L - .7, bh, -.06, glass)
    if lod == 0:
        n = max(2, int(w.L / 1.7))
        for i in range(1, n): m.block("metal", w, i * w.L / n - .03, v0 - .03, .06, bh + .06, -.05, .01, "#8f9089")
        m.block("concrete", w, .15, v0 + bh, w.L - .3, .1, 0, .08, "#a8a49a")                  # drip edge


def _rect4(ring):
    """True rectangle? (corners of the local frame then coincide with ring vertices)"""
    R = np.array(_ccw(ring), float)
    if len(R) != 4: return False
    d = np.roll(R, -1, 0) - R; d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    return all(abs(d[i] @ d[(i + 1) % 4]) < .09 for i in range(4))


def mono_roof(m, ring, holes, zlo, rise, lod, color, ang, centre):
    """Lean-to roof: a plane over the (optionally buffered) outline, high at local v0."""
    _, _, (u0, v0, u1, v1) = _frame(ring); k = rise / max(.5, v1 - v0)
    cx, cy = centre; ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def zf(x, y):
        v = (np.asarray(x) - cx) * sa + (np.asarray(y) - cy) * ca
        return zlo + rise - k * np.clip(v - v0, 0, v1 - v0)
    from shapely.geometry import Polygon
    g = Polygon(_ccw(ring))
    m.polygon("flat" if lod == 2 else "roof_metal", list(g.exterior.coords)[:-1], zf, [list(h.coords)[:-1] for h in g.interiors], color)


def shed_wall_top(vp, v0, v1, zlo, rise):
    return zlo + rise - rise * np.clip((vp - v0) / max(.5, v1 - v0), 0, 1)


def sawtooth(m, ring, z, lod, r, color):
    """Rows of north-light teeth over a hall. z = eaves level."""
    ang, centre, (u0, v0, u1, v1) = _frame(ring); f = _l2w(centre, ang)
    u0, v0, u1, v1 = u0 + .8, v0 + .8, u1 - .8, v1 - .8
    if u1 - u0 < 3 or v1 - v0 < 3: return
    from shapely.geometry import Polygon
    poly = Polygon(_ccw(ring)); ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def world_rect(a, b, c, d):  # local rect -> world Polygon
        return Polygon([f(a, c)[:2], f(b, c)[:2], f(b, d)[:2], f(a, d)[:2]])
    def local_v(g):  # v-range of a world geometry in local coords
        P = np.asarray(g.exterior.coords) - np.array(centre)
        return (-P[:, 0] * sa + P[:, 1] * ca).min(), (-P[:, 0] * sa + P[:, 1] * ca).max()
    rh = min(1.8, (v1 - v0) / 3); tw = 4.0
    n = max(1, int((u1 - u0) / tw)); tw = (u1 - u0) / n
    mat = "flat" if lod == 2 else "roof_metal"
    for i in range(n):
        a = u0 + i * tw; band = poly.intersection(world_rect(a, a + tw, v0 - 1, v1 + 1))
        if band.is_empty: continue
        # one closed prism per contiguous piece of the band: a tooth must never span a
        # notch of an irregular plan, or its slope floats over sky
        for g in (band.geoms if band.geom_type == "MultiPolygon" else [band]):
            if g.area < 2: continue
            va, vb = local_v(g); va, vb = va + .25, vb - .25
            if vb - va < 1.2: continue
            ut = a + tw * .7
            m.quad(mat, f(a, va, z), f(ut, va, z + rh), f(ut, vb, z + rh), f(a, vb, z), color)               # slope
            m.quad("glass", f(ut, va, z), f(ut, vb, z), f(ut, vb, z + rh), f(ut, va, z + rh), color="#59646a")  # north-light glazing
            if lod == 0:   # solid side walls close the prism; mullions divide the glazing
                m.tri("concrete", [f(a, va, z), f(ut, va, z), f(ut, va, z + rh)], None, "#a9a59b")
                m.tri("concrete", [f(a, vb, z), f(ut, vb, z), f(ut, vb, z + rh)], None, "#a9a59b")
                wr = Wall(f(ut, va, 0)[:2], f(ut, vb, 0)[:2], z, z + rh)
                nk = max(2, int((vb - va) / 1.6))
                for k in range(1, nk):
                    m.block("metal", wr, (vb - va) * k / nk - .03, 0, .06, rh, -.05, .02, "#8f9089")


def gable(m, ring, z, lod, r, color, ang, centre):
    """Shallow gable over a rectangular hall. z = eaves."""
    _, _, (u0, v0, u1, v1) = _frame(ring); f = _l2w(centre, ang)
    rise = min(2.2, (v1 - v0) * .14); vm = (v0 + v1) / 2
    mat = "flat" if lod == 2 else "roof_metal"
    m.quad(mat, f(u0, v0, z), f(u1, v0, z), f(u1, vm, z + rise), f(u0, vm, z + rise), color)
    m.quad(mat, f(u0, vm, z + rise), f(u1, vm, z + rise), f(u1, v1, z), f(u0, v1, z), color)
    m.tri("concrete", [f(u0, v0, z), f(u0, vm, z + rise), f(u0, v1, z)], None, "#a9a59b")
    m.tri("concrete", [f(u1, v0, z), f(u1, v1, z), f(u1, vm, z + rise)], None, "#a9a59b")


# ---------------------------------------------------------------- building types
class _Shim:
    """What parts.roofs wants from a building."""
    def __init__(s, ring, holes, rc):
        s.ring, s.holes, s.roof_colour = ring, holes, rc
        s.area = 0.0; s.box = [0, 0]
    def poly(s):
        from shapely.geometry import Polygon
        return Polygon(_ccw(s.ring), s.holes)


def garage(m, ring, holes, z0, zg, z1, lod, r, dwall, P):
    """Row of concrete garages: shutter doors on the street side, plinth and eaves bands
    so the blank walls are not one grey sheet. A tall garage block (several storeys) gets
    the shutters on the ground floor and a row of small windows on every storey above,
    plus piers between the shutters, so no face is a monolithic blank wall."""
    color = P.get("wall_color") or r.choice(CONC); rc = P.get("roof_color") or r.choice(GRAYR)
    H = z1 - zg; doors = P.get("doors", True)
    ws = walls(ring, holes, z0, z1)
    party = P.get("_party") or frozenset(); road = P.get("_road") or frozenset()
    floors = max(1, round(H / 3.0)) if H > 4.2 else 1; fh = H / floors
    if lod == 2:
        m.prism("flat", _simp(ring), z0, z1, [], color=color, top_mat="flat", top_color=rc); return
    mat = "concrete" if lod == 0 else "flat"
    for i, (e, w) in enumerate(ws):
        if w.L < .4: continue
        op = []; cols = []; wins = []
        isdoor = doors and dwall is not None and same(w, dwall) and H > 2.2 and w.L > 1.2
        if isdoor:
            n = max(1, round(w.L / 3.2)); s = w.L / n; wd = min(3.0, s - .35)
            for k in range(n):
                u = k * s + (s - wd) / 2
                op.append(Opening(u, zg - z0, wd, min(2.45, fh - .45), .16)); cols.append(r.choice(DOOR))
            for f in range(1, floors):   # one small window per shutter bay on the storeys above
                wh = min(1.25, fh - 1.5)
                if wh < .5: continue
                v = zg - z0 + f * fh + .95
                for k in range(n):
                    ww = min(1.3, s - 1.2); u = k * s + (s - ww) / 2
                    if u < .3 or u + ww > w.L - .3: continue
                    o = Opening(u, v, ww, wh, .15); op.append(o); wins.append(o)
        elif i not in party and w.L > 2.4 and H > 2.5:   # windows break a blank wall (never on a party wall)
            if floors > 1:
                for f in range(floors):
                    wh = .7 if f == 0 else min(1.25, fh - 1.5)
                    v = zg - z0 + (1.45 if f == 0 else f * fh + .95)
                    ww = min(1.1, w.L - 1.4); u = r.uniform(.5, max(.6, w.L - ww - .5))
                    o = Opening(u, v, ww, wh, .15); op.append(o); wins.append(o)
            elif r.random() < (.8 if i in road else .45):
                wd = min(.9, w.L - 1.2); u = r.uniform(.5, max(.6, w.L - wd - .5))
                o = Opening(u, zg - z0 + 1.45, wd, .7, .15); op.append(o); wins.append(o)
        m.wall(mat, w, op, color)
        if isdoor and floors > 1 and lod == 0 and w.L > 4:   # piers between the shutters
            s = w.L / max(1, round(w.L / 3.2)); gap = s - min(3.0, s - .35)
            for k in range(round(w.L / 3.2) - 1):
                m.panel("concrete", w, k * s + s - gap * .3, 0, gap * .6, H, .03, _tint(color, .9))
        if lod == 1:
            for o, c in zip(op, cols): m.panel("pvc", w, o.u, o.v, o.w, o.h, -.02, c)
            for o in wins: m.panel("glass", w, o.u, o.v, o.w, o.h, .02, "#4c565c")
        else:
            for o, c in zip(op, cols): metal_door(m, w, o.u, o.v, o.w, o.h, 0, c, r)
            for o in wins: _win(m, w, o.u, o.v, o.w, o.h)
        vu = r.uniform(.3, max(.4, w.L - 1.3)); vv = r.random()
        if w.L > 3 and vv < .5 and lod == 0:  # vent slot
            m.panel("metal_dark", w, vu, w.H - .5, 1.0, .18, .05, "#6b675e")
        _bands(m, w, op, color, mat)
        _weather(m, w, r, color, zg, op, mat)
    _deck(m, ring, holes, z1, lod, r, rc, wall=color, parapet=.4)


def substation(m, ring, holes, z0, zg, z1, lod, r, dwall, P):
    """Transformer station (ТП): plastered kiosk, louvre steel door, warning sign, gravel pad."""
    color = P.get("wall_color") or r.choice(["#c6c4b6", "#b9bcb2", "#cdc9ba", "#b3b6ad"]); rc = P.get("roof_color") or "#8b8a86"
    H = z1 - zg; ws = walls(ring, holes, z0, z1)
    if lod == 2:
        m.prism("flat", _simp(ring), z0, z1, [], color=color, top_mat="flat", top_color=rc); return
    for e, w in ws:
        if w.L < .4: continue
        op = []
        if dwall is not None and same(w, dwall) and w.L > 1.4:
            wd = min(1.7, w.L - .6); op.append(Opening((w.L - wd) / 2, zg - z0, wd, min(2.15, H - .7), .15))
        m.wall("plaster" if lod == 0 else "flat", w, op, color)
        if lod >= 1 and dwall is not None and same(w, dwall) and op:
            m.panel("pvc", w, op[0].u, op[0].v, op[0].w, op[0].h, -.02, "#66716d")
        if lod == 0 and op:
            louvre(m, w, op[0].u, op[0].v, op[0].w, op[0].h, 0, "#66716d")
            su = op[0].u + op[0].w + .3 if op[0].u + op[0].w + .95 < w.L else max(.1, op[0].u - .85)
            warn_sign(m, w, su, zg - z0 + 1.15, .55, 0)
            for k in range(2):  # high vent grilles: concrete frame, dark inside, slats
                u = .4 + k * (w.L - 1.4) / 2
                m.block("concrete", w, u - .07, w.H - .6, 1.14, .4, 0, .05, "#9b978d")
                m.panel("metal_dark", w, u, w.H - .52, 1.0, .26, .06, "#45433d")
                for j in range(3): m.block("metal", w, u + .03, w.H - .5 + j * .08, .94, .03, .07, .1, "#77756c")
        if lod == 0: _weather(m, w, r, color, zg, op, "plaster")
    _deck(m, ring, holes, z1, lod, r, rc, wall=color, parapet=.3)
    if lod == 0:  # gravel pad around the kiosk
        from shapely.geometry import Polygon
        m.drape("gravel", Polygon(_ccw(ring)).buffer(.8), .04, 2.0)


def hall(m, ring, holes, z0, zg, z1, lod, r, dwall, P):
    """Warehouse / factory hall: high glazing band, loading doors, sawtooth or shallow roof."""
    color = P.get("wall_color") or r.choice(CONC + PLAST); rc = P.get("roof_color") or r.choice(GRAYR)
    H = z1 - zg; ws = walls(ring, holes, z0, z1)
    ang, centre, bb = _frame(ring)
    style = P.get("roof")
    # sawtooth only over big near-rectangular halls: on small or irregular plans the teeth
    # read as debris, and a shallow hall gets a closed flat or gable roof instead
    if not style:
        if P.get("_area", 0) > 600 and P.get("_nearrect") and r.random() < .7: style = "sawtooth"
        elif P.get("_rect") and r.random() < .6: style = "gable"
        else: style = "flat"
    if lod == 2:
        m.prism("flat", _simp(ring), z0, z1, [], color=color, top_mat="flat", top_color=rc); return
    main = dwall if dwall is not None and any(same(w, dwall) for _e, w in ws) else max(ws, key=lambda t: t[1].L)[1]
    for e, w in ws:
        if w.L < .4: continue
        op = []
        bh = min(1.4, H * .32); bv = w.H - bh - .45
        band = H >= 5.0 and w.L > 2.5 and same(w, main)   # glazing band on the main facade only, and only when tall enough
        if band and bv > .3: op.append(Opening(.35, bv, w.L - .7, bh, .18))
        if dwall is not None and same(w, dwall) and P.get("doors", True):
            hcap = min(3.6, H - 1.6, bv - .35) if band else min(3.6, H - 1.6)   # stay clear of the band glass
            if hcap > 1.0:
                n = max(1, round(w.L / 8)); s = w.L / n
                for k in range(n):
                    wd = min(3.6, s - 1.5); op.append(Opening(k * s + (s - wd) / 2, zg - z0, wd, hcap, .18))
        m.wall("concrete_panel" if lod == 0 else "flat", w, op, color)
        if band: window_band(m, w, lod, r)
        if lod == 0:
            for k in range(1, max(2, int(w.L / 3.4))):  # panel joints
                m.block("concrete", w, k * w.L / max(2, int(w.L / 3.4)) - .02, .1, .05, w.H - .2, .005, .03, "#8f8b81")
            if r.random() < .8 and w.L > 3:  # weathering patches: small, near-wall tone, clear of glazing and doors
                vhi = (w.H - min(1.4, w.H * .32) - .6) if band else w.H * .8
                for k in range(r.randint(1, 3)):
                    pw, ph = r.uniform(.6, 1.6), r.uniform(.5, 1.3)
                    pu = r.uniform(0, max(.1, w.L - pw)); pv = r.uniform(.2, max(.3, vhi - ph))
                    if any(not (pu + pw < o.u or pu > o.u + o.w or pv + ph < o.v or pv > o.v + o.h) for o in op): continue
                    m.panel("concrete_panel", w, pu, pv, pw, ph, .02, _tint(color, r.choice([.78, .86, .92, 1.0])))
            if dwall is not None and same(w, dwall) and P.get("doors", True):
                for o in op:
                    if o.v < 1 and o.h > 1.0:  # loading door: any opening that is a door gets a leaf
                        metal_door(m, w, o.u, o.v, o.w, o.h, 0, r.choice(DOOR), r)
                        if o.h > 2.2:
                            m.block("concrete", w, o.u - .3, o.v + o.h + .15, o.w + .6, .12, 0, .8, "#a5a199")   # canopy
            if r.random() < .6 and w.L > 4:  # downpipe
                m.block("metal", w, r.uniform(.5, w.L - .6), 0, .09, w.H - .2, .04, .14, "#8e8b83")
            _weather(m, w, r, color, zg, op, "concrete_panel")
    if style == "sawtooth":
        sawtooth(m, ring, z1, lod, r, rc)
        m.polygon("roof_bitumen", ring, z1, holes, rc)     # deck under the teeth, every lod
    elif style == "gable":
        gable(m, ring, z1, lod, r, rc, ang, centre)
    else:
        _deck(m, ring, holes, z1, lod, r, rc, wall=color, parapet=.35)


def carport(m, ring, holes, z0, zg, z1, lod, r, dwall, P):
    """Roof-only structure: columns, a deep edge beam and the slab standing on a ground pad.
    The deck is light grey metal - that is what a petrol or market canopy looks like."""
    rc = P.get("roof_color") or r.choice(CANOPY); t = .3
    ang, centre, (u0, v0, u1, v1) = _frame(ring)
    if lod == 2:
        from shapely.geometry import Polygon
        hull = list(Polygon(_ccw(ring)).convex_hull.exterior.coords)[:-1]
        m.prism("flat", hull, z1 - t, z1, [], color=rc, top_mat="flat", top_color=rc)
        R = _ccw(ring)
        for p in [R[i] for i in range(0, len(R), max(1, len(R) // 3))]:
            m.box("flat", (p[0], p[1], (z0 + z1 - t) / 2), (.2, .2, z1 - t - z0), ang, "#a5a199", bottom=False)
        return
    from shapely.geometry import Polygon, Point
    poly = Polygon(_ccw(ring)); inner = poly.buffer(-.5)
    f = _l2w(centre, ang); cols = []
    wide = v1 - v0 > 9
    rows = [v0 + .7, v1 - .7] + ([ (v0 + v1) / 2] if wide else [])
    for v in rows:
        for u in np.arange(u0 + .7, u1 - .6, 5.5):
            p = f(u, v, 0)
            if inner.contains(Point(p[0], p[1])): cols.append((p[0], p[1]))
    if not cols:
        R = _ccw(ring); cols = [(R[i][0], R[i][1]) for i in range(len(R))]
    steel = r.random() < .4
    for x, y in cols:                       # proper posts, not tent poles
        if steel: m.tube("metal_dark", [(x, y, z0), (x, y, z1 - t)], .15, 6, "#565a5c")
        else: m.box("concrete", (x, y, (z0 + z1 - t) / 2), (.32, .32, z1 - t - z0), ang, "#a5a199", bottom=False)
    if lod == 0: m.drape("gravel", poly.buffer(.35), .05, 2.0)   # ground pad: it stands on something
    roof = list(poly.buffer(.3).exterior.coords)[:-1]            # slab overhangs the posts
    m.prism("metal", roof, z1 - t, z1, [], color=rc, top_mat="roof_metal", top_color=rc)
    if lod == 0:  # deep edge beam / fascia all round
        R = _ccw(roof)
        for i in range(len(R)):
            w2 = Wall(R[i], R[(i + 1) % len(R)], z1 - t - .42, z1 - t)
            if w2.L > .5: m.block("metal_dark", w2, 0, 0, w2.L, .42, 0, .08, "#5c5f5e")


def construction(m, ring, holes, z0, zg, z1, lod, r, dwall, P):
    """Bare concrete frame of slabs and columns, brick infill on lower floors, scaffolding."""
    levels = P.get("levels") or max(1, round((z1 - zg) / 3.2)); st = (z1 - zg) / levels
    R = _ccw(ring)
    ang, centre, bb = _frame(ring)
    if lod == 2:
        m.prism("flat", _simp(ring, 1.0), z0, z1, [], color="#b0aca2", top_mat="flat", top_color="#9b978d"); return
    for f in range(levels + 1):  # slabs
        z = min(zg + f * st, z1) - .22
        m.prism("concrete", ring, z, z + .22, holes, color="#9d9990", top=False)
    col = []  # columns at the corners and edge midpoints
    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]; L = math.dist(p, q); col.append(p)
        if L > 7:
            t = np.linspace(0, 1, max(2, int(L / 7) + 1))
            col += [tuple(np.array(p) + (np.array(q) - np.array(p)) * t[k]) for k in range(1, len(t) - 1)]
    for x, y in col:
        m.box("concrete", (x, y, (z0 + z1) / 2), (.3, .3, z1 - z0), ang, "#949087", bottom=False)
    ws = walls(ring, holes, z0, z1)
    for e, w in ws:  # brick infill on the lower storeys, irregular. Every lod: the walls are
        if w.L < 1.5: continue                      # the silhouette lod 1 has to keep
        for f in range(min(2, levels)):
            if f and r.random() < .45: continue     # the ground floor always closes a wall:
            # a site that is only a cage reads as an empty scaffold
            z0f, z1f = zg + f * st, zg + (f + 1) * st - .22
            frac = r.uniform(.55, .95); u0 = r.uniform(0, max(.01, w.L * (1 - frac)))
            w2 = w.sub(u0, u0 + w.L * frac, z0f, z1f)
            m.wall("brick" if lod == 0 else "flat", w2, color=r.choice(["#b0644a", "#a85f47", "#b56a50"]))
            if f == 0 and r.random() < .5 and lod == 0:
                m.panel("metal_dark", w2, w2.L / 2 - .6, 0, 1.2, min(2.1, w2.H - .2), .03, "#4c4f52")
    if lod == 0:
        order = sorted(range(len(ws)), key=lambda i: -ws[i][1].L)[:2]  # scaffolding on the two longest faces
        for i in order:
            w = ws[i][1]
            if w.L < 3: continue
            w = w.sub(0, w.L, n=-.45)   # stand 0.45 m inside the plot line: a hoarding or
                                        # fence on the boundary stays unbroken
            n = max(2, int(w.L / 2.4)); s = w.L / n; top = zg + min(levels, 3) * st
            for k in range(n + 1):
                p = w.at(k * s, 0, 0); m.tube("metal", [(p[0], p[1], z0), (p[0], p[1], top)], .04, 5, "#6a6d66")
            for lv in np.arange(.4, top - z0, 2.0):
                a, b = w.at(0, 0, 0), w.at(w.L, 0, 0)
                m.tube("metal", [(a[0], a[1], z0 + lv), (b[0], b[1], z0 + lv)], .04, 5, "#6a6d66")
            for k in range(0, n - 1, 2):  # plank platform
                p0, p1 = w.at(k * s + .1, 0, 0), w.at((k + 1) * s - .1, 0, 0)
                m.box("wood", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, z0 + 2.2), (s - .2, .9, .05), w.angle, "#8a6f4d")
            a, b = w.at(0, 0, 0), w.at(s, 0, 0)
            m.tube("metal", [(a[0], a[1], z0 + .3), (b[0], b[1], z0 + 2.1)], .035, 5, "#6a6d66")


def hut(m, ring, holes, z0, zg, z1, lod, r, dwall, P, kind="kiosk"):
    """Guard hut / kiosk / toilets: small practical box with a door and a window.
    Openings are filled on every lod (pvc shutter leaf / dark glass at lod 1) so the
    hut never turns into an open frame when the small details drop off."""
    color = P.get("wall_color") or r.choice(PLAST + CONC); rc = P.get("roof_color") or r.choice(GRAYR)
    H = z1 - zg; ws = walls(ring, holes, z0, z1)
    if lod == 2:
        m.prism("flat", _simp(ring), z0, z1, [], color=color, top_mat="flat", top_color=rc); return
    for i, (e, w) in enumerate(ws):
        if w.L < .4: continue
        op = []
        if dwall is not None and same(w, dwall) and w.L > 1.2:
            if kind == "guard":
                wd = min(2.6, w.L - 1.6); op.append(Opening(.35, zg - z0 + .9, wd, min(1.3, H - 1.4), .16))
                if w.L > 2.6: op.append(Opening(w.L - 1.25, zg - z0, .9, min(2.1, H - .6), .15))
            else:
                dw = min(1.0, w.L - .4); op.append(Opening((w.L - dw) / 2, zg - z0, dw, min(2.1, H - .5), .15))
                # a garden shed is not a shop: no window bay, only vent slots (see below)
                if w.L > 3 and P.get("_area", 1e9) >= 45: op.append(Opening(w.L - dw - 1.0, zg - z0 + 1.0, .8, .7, .15))
        dc = r.choice(DOOR)                                    # drawn on every lod: same pattern
        m.wall("plaster" if lod == 0 else "flat", w, op, color)
        if kind != "guard" and P.get("_area", 1e9) < 45 and w.L > 1.6 and lod == 0 and i not in (P.get("_party") or frozenset()):
            for k in range(2):   # vent slots: a shed breathes, it is not a shopfront
                m.panel("metal_dark", w, .3 + k * (w.L - 1.0), w.H - .55, .38, .16, .04, "#6b675e")
        for o in op:
            if o.h > 1.8:
                metal_door(m, w, o.u, o.v, o.w, o.h, lod, dc, r)
            elif lod == 0: _win(m, w, o.u, o.v, o.w, o.h)
            else: m.panel("glass", w, o.u, o.v, o.w, o.h, .02, "#4c565c")
        _weather(m, w, r, color, zg, op, "plaster", draw=lod == 0)
    _deck(m, ring, holes, z1, lod, r, rc, wall=color, parapet=.22)


def greenhouse(m, ring, holes, z0, zg, z1, lod, r, dwall, P):
    """Glass on a light frame over a low upstand."""
    up = min(.5, (z1 - zg) * .3); zb = zg + up; rc = "#77837f"
    if lod == 2:
        m.prism("flat", _simp(ring), z0, zb, [], color="#a9a59b", top_mat="flat", top_color="#9fb79a")
        ang, centre, (u0, v0, u1, v1) = _frame(ring); f = _l2w(centre, ang); vm = (v0 + v1) / 2
        m.quad("flat", f(u0, v0, zb), f(u1, v0, zb), f(u1, vm, z1), f(u0, vm, z1), "#9fb79a")
        m.quad("flat", f(u0, vm, z1), f(u1, vm, z1), f(u1, v1, zb), f(u0, v1, zb), "#9fb79a"); return
    for e, w in walls(ring, holes, z0, zb):
        if w.L < .3: continue
        m.wall("concrete", w, color="#a9a59b")
    ang, centre, (u0, v0, u1, v1) = _frame(ring); f = _l2w(centre, ang); vm = (v0 + v1) / 2
    m.quad("glass", f(u0, v0, zb), f(u1, v0, zb), f(u1, vm, z1), f(u0, vm, z1), color="#8fa8a0")
    m.quad("glass", f(u0, vm, z1), f(u1, vm, z1), f(u1, v1, zb), f(u0, v1, zb), color="#8fa8a0")
    m.tri("glass", [f(u0, v0, zb), f(u0, vm, z1), f(u0, v1, zb)], None, "#8fa8a0")
    m.tri("glass", [f(u1, v0, zb), f(u1, v1, zb), f(u1, vm, z1)], None, "#8fa8a0")
    n = max(2, int((u1 - u0) / 1.5))
    for k in range(n + 1):  # rafters + ridge
        u = u0 + (u1 - u0) * k / n
        m.tube("metal", [f(u, v0, zb), f(u, vm, z1), f(u, v1, zb)], .035, 5, rc)
    m.tube("metal", [f(u0, vm, z1), f(u1, vm, z1)], .05, 5, rc)


def shed(m, ring, holes, z0, zg, z1, lod, r, P):
    """Corrugated-sheet shed with a lean-to roof."""
    wc = P.get("wall_color") or r.choice(RUST + CONC); rc = P.get("roof_color") or r.choice(ROOFM)
    H = z1 - zg; rise = min(.9, H * .3)
    ang, centre, (u0, v0, u1, v1) = _frame(ring)
    if lod == 2:
        m.prism("flat", _simp(ring), z0, z1 - rise, [], color=wc, top_mat="flat", top_color=rc); return
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang)); cx, cy = centre
    R = _ccw(ring); party = P.get("_party") or frozenset()
    for i in range(len(R)):  # walls follow the roof line
        p, q = R[i], R[(i + 1) % len(R)]
        zt = lambda pt: z1 - rise * min(1, max(0, ((pt[0] - cx) * sa + (pt[1] - cy) * ca - v0) / max(.5, v1 - v0)))
        tp, tq = zt(p), zt(q); zmin = min(tp, tq)
        w = Wall(p, q, z0, zmin)
        if w.L < .3: continue
        corrugated(m, "metal", w, wc)
        if max(tp, tq) - zmin > .03:  # trapezoid up to the sloping eave
            m.quad("metal", w.at(0, zmin - z0), w.at(w.L, zmin - z0), w.at(w.L, tq - z0), w.at(0, tp - z0), wc)
        if lod == 0 and r.random() < .7 and w.L > 2:
            for k in range(r.randint(1, 3)):
                pu = r.uniform(.3, max(.4, w.L - .9)); pv = r.uniform(0, max(.1, w.H - .8))
                pw, ph = r.uniform(.25, .6), r.uniform(.2, .5); rc2 = _tint(r.choice(["#77503a", "#6e5a45", "#7a5138"]), .78)
                m.panel("metal_dark", w, pu, pv, pw, ph, .03, rc2)
                if r.random() < .5:  # rust bleeding down the sheeting
                    m.panel("metal_dark", w, pu + pw * .3, 0, .06, pv, .032, _tint(rc2, .8))
        if lod == 0 and w.L > 1.6 and r.random() < .8:  # rust weeping from the eaves, kept off the corners
            for k in range(r.randint(1, 2)):
                hgt = r.uniform(.8, min(2.2, w.H - .2)); pu = r.uniform(.4, max(.5, w.L - .6))
                m.panel("metal_dark", w, pu, w.H - hgt, r.uniform(.08, .2), hgt, .03, _tint(r.choice(["#77503a", "#6e5a45"]), .8))
        if lod == 0 and w.L > 1.6 and i not in party:  # sheet door: framed leaf set back in its frame
            dw = min(1.6, w.L - .4); u = (w.L - dw) / 2; dh = min(2.0, w.H - .3)
            fr = _tint(wc, .62); lf = _tint(r.choice(SHEDD), .85)   # weathered, not new plywood
            m.block("metal_dark", w, u - .08, 0, .08, dh + .08, .03, .06, fr)          # jambs stand proud
            m.block("metal_dark", w, u + dw, 0, .08, dh + .08, .03, .06, fr)
            m.block("metal_dark", w, u - .08, dh, dw + .16, .08, .03, .06, fr)         # head
            m.panel("metal", w, u, .02, dw, dh - .02, .04, lf)                         # leaf, recessed 2 cm
            for k in range(1, 4):  # plank / seam lines on the leaf
                m.panel("metal_dark", w, u + k * dw / 4 - .012, .04, .024, dh - .08, .045, _tint(lf, .76))
            m.block("metal_dark", w, u + dw - .14, dh * .45, .07, .12, .05, .07, "#3a3d40")   # handle
    if lod == 0:  # corner trim: closes the sheet gap and reads as real corner flashing
        for i in range(len(R)):
            p = R[i]; zc = z1 - rise * min(1, max(0, ((p[0] - cx) * sa + (p[1] - cy) * ca - v0) / max(.5, v1 - v0)))
            if zc - z0 < .3: continue
            m.box("metal_dark", (p[0], p[1], (z0 + zc) / 2), (.09, .09, zc - z0), ang, _tint(wc, .8), bottom=False)
    mono_roof(m, ring, holes, z1 - rise, rise, lod, rc, ang, centre)


def build(b, m, lod, r, P):
    H = P.get("height") or b["height"]; zg, z0 = b.zg, b.z0; z1 = zg + H
    kind = (b.get("kind") or "").lower(); name = (b.get("name") or ""); tags = b.get("tags") or {}
    style = P.get("style")
    if not style:
        if kind in ("carport", "roof", "parking"): style = "carport"
        elif kind == "construction": style = "construction"
        elif kind == "greenhouse": style = "greenhouse"
        elif kind == "guardhouse": style = "guard"
        elif kind in ("garage", "garages"): style = "garage"
        elif kind in ("warehouse", "industrial", "hangar"): style = "hall"
        elif name.upper().startswith(("ТП", "МКТП")) or tags.get("power") == "substation": style = "substation"
        elif kind in ("shed", "annexe", "abandoned", "static_caravan"): style = "shed"
        elif kind == "toilets": style = "kiosk"
        else:
            # small unnamed box: a genuine sales kiosk is tiny in both directions;
            # everything else (garden sheds, summer kitchens, outbuildings) is a shed.
            # Garage rows come in as kind=garage, so they never land here.
            bx = b["box"]
            style = "kiosk" if max(bx) < 6 and b["area"] < 40 else "shed"
    if b.get("parts"):
        for p in b["parts"]:
            mh = p.get("min_height") or 0
            _run(m, lod, r, dict(P), p["ring"], p.get("holes") or [], z0, zg + mh, zg + mh + p["height"], style, b)
        _footprint(m, b, z0, zg, z1, r, lod)
        m.cover(b["id"]); return
    _run(m, lod, r, P, b["ring"], b.get("holes") or [], z0, zg, z1, style, b)
    m.cover(b["id"])


def _run(m, lod, r, P, ring, holes, z0, zg, z1, style, b):
    """Dispatch one volume (building or part) to its builder."""
    E = b.get("edges") or []
    P = dict(P)
    P["_party"] = frozenset(e["i"] for e in E if e["party"] > .5)
    P["_road"] = frozenset(e["i"] for e in E if e.get("road_dist", 99) < 60)
    from shapely.geometry import Polygon
    poly = Polygon(_ccw(ring))
    P["_area"] = poly.area
    hull = poly.convex_hull
    near = hull.area > 0 and poly.area / hull.area > .93
    if near:   # and the plan fills its own bounding box: a sawtooth must sit on a real rectangle
        _, _, (u0, v0, u1, v1) = _frame(ring)
        near = poly.area / max(1e-6, (u1 - u0) * (v1 - v0)) > .8
    P["_nearrect"] = near
    if style == "shed": return shed(m, ring, holes, z0, zg, z1, lod, r, P)
    dwall = road_wall(b, walls(ring, holes, z0, z1), min_len=2.7 if style == "garage" else 0) if style != "carport" else None
    if style == "carport": carport(m, ring, holes, z0, zg, z1, lod, r, None, P)
    elif style == "construction": construction(m, ring, holes, z0, zg, z1, lod, r, None, P)
    elif style == "greenhouse": greenhouse(m, ring, holes, z0, zg, z1, lod, r, None, P)
    elif style in ("guard", "kiosk"): hut(m, ring, holes, z0, zg, z1, lod, r, dwall, P, style)
    elif style == "substation": substation(m, ring, holes, z0, zg, z1, lod, r, dwall, P)
    elif style == "hall":
        from shapely.geometry import Polygon
        P = dict(P); poly = Polygon(_ccw(ring))
        P["_area"] = poly.area; P["_rect"] = _rect4(ring)
        hall(m, ring, holes, z0, zg, z1, lod, r, dwall, P)
    else: garage(m, ring, holes, z0, zg, z1, lod, r, dwall, P)


def _footprint(m, b, z0, zg, z1, r, lod=0):
    """For part buildings: a foundation slab over the whole footprint and an exhaust stack
    on the tallest part so the model reaches the mapped height."""
    ring = _ccw(b["ring"]); mat = "flat" if lod == 2 else "concrete"
    m.prism(mat, ring, z0, z0 + .25, [], color="#a5a199", top=False)
    parts = b["parts"]; top = max(parts, key=lambda p: p["height"])
    gap = z1 - (zg + (top.get("min_height") or 0) + top["height"])
    if gap > .8 and lod <= 1:
        from shapely.geometry import Polygon
        p = Polygon(_ccw(top["ring"])).representative_point()
        m.tube("concrete", [(p.x, p.y, zg + top["height"]), (p.x, p.y, z1)], .25, 8, "#9b978d")
    elif gap > .8:
        from shapely.geometry import Polygon
        p = Polygon(_ccw(top["ring"])).representative_point()
        m.box("flat", (p.x, p.y, z1 - gap / 2), (.6, .6, gap), 0, "#9b978d")