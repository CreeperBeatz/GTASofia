"""Център за източни езици и култури (Sofia University centre, бул. Тодор Александров 79).

A period academic block in the centre: four tall storeys under a low tiled roof, warm
sun-faded ochre plaster with cream trim, a rusticated base, a regular grid of tall white
windows, string courses and a deep cornice under the eaves. The main entrance (data:
edge 15, at 7.58 m, facing бул. Тодор Александров) is an arched portal - jambs, keystone,
entablature - with dark-green leaves and a fanlight, steps down to the pavement, and the
name in two lines of stroke lettering on a dark-green plate above the portal.

Params: wall_color, roof_color, height, levels."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon
from ks import Wall, Opening, ground
from arch.utility import _ccw, walls, same, _weather, _tint
from parts.windows import window, GLASS

WALL = "#d3bd92"        # warm sun-faded ochre plaster
TRIM = "#e7dec6"        # cream trim: string courses, cornice, portal
PLINTH = "#ab9468"      # rusticated ground floor
CORNICE = "#e2d8bd"
SIGN_BG = "#2e4638"     # dark bottle-green plate
SIGN_TX = "#ece7d4"     # off-white lettering
DOOR = "#3c4f42"        # dark green leaves
ROOF = "#9a4f3a"
GLASS_D = "#41505b"


# ------------------------------------------------------------------ stroke lettering
# Segments ((x0, y0), (x1, y1)) in units of the cap height.
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.44, .93)), ((.44, .93), (.44, .53)), ((.44, .53), (0, .53)),
          ((0, .53), (.5, .53)), ((.5, .53), (.5, 0)), ((0, 0), (.5, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "З": [((0, .93), (.48, .93)), ((.48, .93), (.48, .53)), ((.06, .53), (.48, .53)),
          ((.48, .53), (.48, .07)), ((.48, .07), (.04, .07))],
    "И": [((0, 0), (0, .93)), ((.55, 0), (.55, .93)), ((0, 0), (.55, .93))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "Т": [((0, .93), (.66, .93)), ((.33, 0), (.33, .93))],
    "Ц": [((0, 0), (0, .93)), ((.5, .06), (.5, .93)), ((0, .06), (.5, .06)), ((.5, .06), (.64, -.12))],
    "Ч": [((.52, 0), (.52, .93)), ((0, .46), (.52, .46)), ((0, .46), (0, .93))],
    "У": [((0, .93), (.42, .28)), ((.66, .93), (.24, 0))],
    "Ъ": [((.22, 0), (.22, .93)), ((0, .70), (.22, .70)), ((.22, .93), (.68, .93)),
          ((.68, .93), (.68, .42)), ((.68, .42), (.22, .42))],
}
ADV, SP = .72, .38


def _text_width(s, h):
    return sum((SP if c == " " else ADV) * h for c in s) - (ADV - .62) * h


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += SP * h; continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += ADV * h


# ------------------------------------------------------------------ portal arch
def arch_band(m, w, cu, cv, R, t, n, color, k=10):
    """Semicircular stone band over an opening, centre (cu, cv), radius R, thickness t."""
    for i in range(k):
        a0, a1 = math.pi * i / k, math.pi * (i + 1) / k
        m.quad("plaster",
               w.at(cu + R * math.cos(a0), cv + R * math.sin(a0), n),
               w.at(cu + (R + t) * math.cos(a0), cv + (R + t) * math.sin(a0), n),
               w.at(cu + (R + t) * math.cos(a1), cv + (R + t) * math.sin(a1), n),
               w.at(cu + R * math.cos(a1), cv + R * math.sin(a1), n), color)


def fanlight(m, w, cu, cv, R, n, spokes=5):
    """Half-disc of glass with radial bars over the door."""
    tri = []
    for i in range(spokes):
        a0, a1 = math.pi * i / spokes, math.pi * (i + 1) / spokes
        tri += [w.at(cu, cv, n),
                w.at(cu + R * math.cos(a0), cv + R * math.sin(a0), n),
                w.at(cu + R * math.cos(a1), cv + R * math.sin(a1), n)]
    m.tri("glass", tri, None, GLASS_D)
    for i in range(1, spokes):
        a = math.pi * i / spokes
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy * .02, dx * .02
        m.quad("plaster", w.at(cu + px, cv + py, n + .02), w.at(cu + dx * R + px, cv + dy * R + py, n + .02),
               w.at(cu + dx * R - px, cv + dy * R - py, n + .02), w.at(cu - px, cv - py, n + .02), TRIM)


# ------------------------------------------------------------------ entrance portal
def portal(m, w, eu, gw, lod, r):
    """Arched portal with jambs, keystone, entablature, name plate, steps. w = the wall."""
    DW, RH = 1.9, 2.25                 # door width, rectangular part height
    R = DW / 2
    if lod == 2:
        return
    if lod == 1:
        m.panel("door", w, eu - .8, gw, 1.6, 2.2, .03, DOOR)
        m.block("plastic", w, eu - 1.9, gw + 3.85, 3.8, 1.0, .02, .10, SIGN_BG)
        return
    if w.L < 4.0:
        return
    pc = TRIM
    # ---- surround: jambs + entablature standing 14 cm proud
    m.block("plaster", w, eu - R - .42, gw, .42, RH + R + .1, 0, .14, pc)
    m.block("plaster", w, eu + R, gw, .42, RH + R + .1, 0, .14, pc)
    arch_band(m, w, eu, gw + RH, R + .02, .40, .14, pc, 12)
    m.block("plaster", w, eu - .13, gw + RH + R - .02, .26, .34, .14, .24, _tint(pc, .92))   # keystone
    m.block("plaster", w, eu - R - .62, gw + RH + R + .12, DW + 1.24, .42, 0, .18, pc)       # entablature
    m.block("plaster", w, eu - R - .70, gw + RH + R + .54, DW + 1.40, .10, 0, .22, _tint(pc, .96))  # crown
    # ---- recessed door unit: leaves, fanlight, frame
    m.panel("door", w, eu - DW / 2 + .04, gw + .02, DW - .08, RH - .04, -.06, DOOR)
    m.block("plaster", w, eu - .03, gw, .06, RH, -.05, .0, _tint(DOOR, .7))
    for s in (-1, 1):
        m.panel("glass", w, eu + s * (DW / 4) - .30, gw + RH - .75, .60, .55, -.045, GLASS_D)   # upper glazing
        m.block("metal_dark", w, eu + s * .09 - .014, gw + .85, .028, .5, -.03, .02, "#8e8b80")  # handles
    fanlight(m, w, eu, gw + RH, R - .10, -.04)
    m.block("plaster", w, eu - R - .06, gw + RH - .03, DW + .12, .10, -.05, .06, pc)            # imposts
    # ---- name plate above the entablature: two lines of stroke lettering
    L1, L2 = "ЦЕНТЪР ЗА ИЗТОЧНИ", "ЕЗИЦИ И КУЛТУРИ"
    h = .26
    tw = max(_text_width(L1, h), _text_width(L2, h))
    v0 = gw + RH + R + .80
    m.block("plastic", w, eu - tw / 2 - .22, v0 - .16, tw + .44, 2 * h + .62, .02, .10, SIGN_BG)
    sign_text(m, w, eu - _text_width(L1, h) / 2, v0 + .16, h, L1, SIGN_TX, .115)
    sign_text(m, w, eu - _text_width(L2, h) / 2, v0 + .16 + h + .30, h, L2, SIGN_TX, .115)
    # ---- steps down to the pavement
    xf, yf = w.at(eu, gw, 1.4)[:2]
    d = (w.z0 + gw) - ground(xf, yf)
    if d > .12:
        n = max(1, min(6, round(d / .165)))
        rr = d / n
        sw = DW + 1.5
        vb = gw - d - .35
        for i in range(n):
            m.block("concrete", w, eu - sw / 2, vb, sw, gw - i * rr - vb, i * .30, (i + 1) * .30, "#b1aca1")


# ------------------------------------------------------------------ roof
def _roof_grid(m, ring, z1, r, color, ov=.45, pitch=20, step=.55):
    """Low tiled roof on this zigzag outline. The shared pitched_roof lower-envelope only works on
    convex-ish plans; here the roof is the grassfire surface h(p) = z1 + tan(pitch)*(sd(p) + ov),
    sd = signed distance from p to the eave line (inside +) - correct hips and valleys on any
    outline. Grid vertices outside the eave line snap onto it, so the eave stays a clean line."""
    P = Polygon(_ccw(ring))
    Q = shapely.make_valid(P.buffer(ov, join_style=2, mitre_limit=3.))
    if Q.is_empty:
        return
    t = math.tan(math.radians(pitch))
    bnd = shapely.boundary(P)
    x0, y0, x1, y1 = Q.bounds
    xs = np.arange(math.floor(x0 / step) * step, x1 + 2 * step, step)
    ys = np.arange(math.floor(y0 / step) * step, y1 + 2 * step, step)
    X, Y = np.meshgrid(xs, ys)
    px, py = X.ravel(), Y.ravel()
    pts = shapely.points(np.column_stack([px, py]))
    d = shapely.distance(bnd, pts)
    sd = np.where(shapely.contains_xy(P, px, py), d, -d)
    h = z1 + t * (sd + ov)
    inQ = shapely.contains_xy(Q, px, py)
    if (~inQ).any() and Q.geom_type == "Polygon":               # snap to the eave line, h = z1 there
        rg = np.asarray(Q.exterior.coords)[:-1]
        AB = np.roll(rg, -1, axis=0) - rg
        L2 = np.where((AB * AB).sum(1) > 1e-12, (AB * AB).sum(1), 1.0)
        op = np.column_stack([px[~inQ], py[~inQ]])
        tp = np.clip(((op[:, None, :] - rg[None]) * AB[None]).sum(2) / L2[None], 0, 1)
        pj = rg[None] + tp[..., None] * AB[None]
        best = ((op[:, None, :] - pj) ** 2).sum(2).argmin(1)
        ar = np.arange(len(best))
        qx, qy = px.copy(), py.copy()
        qx[~inQ], qy[~inQ] = pj[ar, best, 0], pj[ar, best, 1]
        px, py = qx, qy
        h = np.where(inQ, h, z1)
    nx, ny = len(xs), len(ys)
    ccx, ccy = (xs[:-1] + xs[1:]) / 2, (ys[:-1] + ys[1:]) / 2
    CX, CY = np.meshgrid(ccx, ccy)
    keep = shapely.contains_xy(Q.buffer(.8 * step), CX.ravel(), CY.ravel()).reshape(CX.shape)
    I, J = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1))          # (ny-1, nx-1), same order as keep
    k = keep.ravel()
    i0, j0 = I.ravel()[k], J.ravel()[k]

    def vi(i, j):
        return j * nx + i
    col = lambda i, j: np.column_stack([px[vi(i, j)], py[vi(i, j)], h[vi(i, j)]])
    a, b2, c, dd = col(i0, j0), col(i0 + 1, j0), col(i0 + 1, j0 + 1), col(i0, j0 + 1)
    pat = (i0 // 6 + j0 // 4) % 3                                        # weathered tile patches, ~3 m across
    for tt, fac in enumerate((1.0, .90, 1.07)):
        sel = pat == tt
        if not sel.any():
            continue
        tri = np.empty((2 * int(sel.sum()), 3, 3))
        tri[0::2] = np.stack([a[sel], b2[sel], c[sel]], 1)
        tri[1::2] = np.stack([a[sel], c[sel], dd[sel]], 1)
        m.tri("roof_tile", tri.reshape(-1, 3), None, _tint(color, fac))
    # soffit under the overhang, fascia up the 16 cm the lifted sheet stands above the wall top
    band = Q.difference(P)
    if not band.is_empty:
        m.shape("wood", band, z1 - .02, _tint(color, .5), up=False)
    rr = list(np.asarray(P.exterior.coords)[:-1])
    fz = z1 + t * ov + .02
    for i in range(len(rr)):
        p, q = np.asarray(rr[i]), np.asarray(rr[(i + 1) % len(rr)])
        L = float(math.hypot(*(q - p)))
        if L < 1e-6:
            continue
        ns = max(1, int(math.ceil(L / 1.2)))
        for kk in range(ns):
            u0, u1 = p + (q - p) * (kk / ns), p + (q - p) * ((kk + 1) / ns)
            m.quad("wood", (*u0, z1), (*u1, z1), (*u1, fz), (*u0, fz), _tint(color, .55))
    for i in range(len(rr)):                                               # rafter tails under the overhang, open-eave style
        p, q = np.asarray(rr[i]), np.asarray(rr[(i + 1) % len(rr)])
        L = float(math.hypot(*(q - p)))
        if L < .5:
            continue
        dv = (q - p) / L
        nv = np.array([dv[1], -dv[0]])
        ang = math.degrees(math.atan2(dv[1], dv[0]))
        nt = max(2, int(L / .75))
        for kk in range(nt):
            s = (kk + .5) * L / nt
            m.box("wood", (p[0] + dv[0] * s + nv[0] * ov * .5, p[1] + dv[1] * s + nv[1] * ov * .5, z1 - .10),
                  (ov + .14, .09, .06), rot=ang, color=_tint(color, .45))
    if Q.geom_type == "Polygon":                                # gutter channel around the eave
        m.sweep("metal_dark", [(-.12, .03), (-.12, -.27), (.12, -.27), (.12, .03)],
                [tuple(c2) for c2 in np.asarray(Q.exterior.coords)[:-1]], z=z1 - .02,
                closed=True, color="#66696d")
    # two brick chimneys near the highest ridges
    cand = np.where(shapely.contains_xy(P, px, py) & (sd > 1.6))[0]
    order = cand[np.argsort(-h[cand])]
    placed = []
    for ix in order:
        if len(placed) == 2:
            break
        cx, cy = px[ix], py[ix]
        if any(math.hypot(cx - u0, cy - v0) < 12 for u0, v0 in placed):
            continue
        placed.append((cx, cy))
        w, dp = .42 + r.uniform(-.04, .06), .34
        ca, sa = math.cos(math.radians(12)), math.sin(math.radians(12))
        ringc = [(cx + u0 * ca - v0 * sa, cy + u0 * sa + v0 * ca)
                 for u0, v0 in ((-w, -dp), (w, -dp), (w, dp), (-w, dp))]
        m.prism("brick", ringc, h[ix] - 1.2, h[ix] + .95, color="#8e5648")
        ringcap = [(cx + u0 * ca - v0 * sa, cy + u0 * sa + v0 * ca)
                   for u0, v0 in ((-w - .06, -dp - .06), (w + .06, -dp - .06), (w + .06, dp + .06), (-w - .06, dp + .06))]
        m.prism("stone", ringcap, h[ix] + .95, h[ix] + 1.07, color="#b3ac9e")


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    levels = max(1, int(P.get("levels") or b.get("levels") or 4))
    st = (z1 - zg) / levels
    v0 = zg - z0

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(ring, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}
    ent = next((e for e in b.get("entrances") or [] if e.get("kind") == "yes"), None)
    ew, eu = None, 0.0
    if ent is not None:
        i = ent.get("edge", -1)
        if 0 <= i < len(ring):
            for _e, w in ws:
                if np.allclose(w.p, ring[i], atol=1e-6) and np.allclose(w.q, ring[(i + 1) % len(ring)], atol=1e-6):
                    ew = w; break
        eu = float(ent.get("at") or (ew.L / 2 if ew else 0))

    for i, (e0, w) in enumerate(ws):
        if w.L < .4:
            continue
        e = E.get(i) or {}
        party = e.get("party", 0) > .5
        ops, wins = [], []
        if not party and w.L >= 1.2:
            n = max(1, round(w.L / 3.3)); s = w.L / n
            for f in range(levels):
                if f == 0:
                    vv, ww, wh = v0 + .85, min(1.7, s - .9), 2.35
                else:
                    vv, ww, wh = v0 + f * st + .95, min(1.55, s - .9), 2.0
                for k in range(n):
                    u = k * s + (s - ww) / 2
                    if ew is not None and same(w, ew) and abs(u + ww / 2 - eu) < 2.3 and (f == 0 or (f == 1 and vv < v0 + st + 2.6)):
                        continue                                   # portal, name plate and the blank panel above it
                    wins.append((u, vv, ww, wh, f))
                    if lod == 0:
                        ops.append(Opening(u, vv, ww, wh, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)
        for (u, vv, ww, wh, f) in wins:
            if lod == 0:
                window(m, w, u, vv, ww, wh, 0, "white", r)
                q = r.random()
                if f >= 1 and q < .26:                                   # blind pulled halfway down
                    m.panel("plaster", w, u + .03, vv + wh * .48, ww - .06, wh * .5 - .03, .015, _tint(GLASS, .72))
                elif q > .86:                                            # AC unit under one sill
                    m.block("metal", w, u + ww - .62, vv - .40, .55, .40, .05, .34, "#b6b3a8")
                elif f >= 1 and q > .62:                                 # juliet balcony: slab, rail, four posts
                    m.block("concrete", w, u - .08, vv - .05, ww + .16, .07, 0, .32, "#b1aca1")
                    m.block("metal", w, u - .06, vv + .72, ww + .12, .05, .28, .34, "#77746c")
                    for k in range(4):
                        m.block("metal", w, u - .04 + k * (ww + .08) / 3, vv - .02, .035, .72, .30, .36, "#77746c")
            else:
                m.panel("glass", w, u, vv, ww, wh, .02, GLASS)
        if lod == 0 and not party:
            # rusticated ground floor: base band + groove lines, kept clear of the portal
            segs = [(0, w.L)]
            if ew is not None and same(w, ew):
                segs = [(0, eu - 1.7), (eu + 1.7, w.L)]
            for a0, a1 in segs:
                if a1 - a0 < .5:
                    continue
                m.block("stone", w, a0, 0, a1 - a0, v0 + .38, 0, .05, PLINTH)
                for g in range(1, 4):
                    m.panel("plaster", w, a0, g * .42, a1 - a0, .045, .052, _tint(PLINTH, .82))
            # string course under every upper storey and the deep cornice at the eaves
            for f in range(1, levels):
                zf = v0 + f * st
                m.block("plaster", w, 0, zf - .06, w.L, .12, 0, .06, TRIM)
            m.block("plaster", w, 0, w.H - .55, w.L, .38, 0, .11, CORNICE)
            m.block("plaster", w, 0, w.H - .17, w.L, .10, 0, .15, _tint(CORNICE, .96))
            # stone sills + lintil bands over the tall ground-floor windows are done by window();
            # add a plain lintel strip over each upper window
            for (u, vv, ww, wh, f) in wins:
                if f >= 1:
                    m.block("plaster", w, u - .10, vv + wh, ww + .20, .10, 0, .05, TRIM)
            # downpipes at the ends of long walls
            if w.L > 6 and r.random() < .6:
                up = r.choice([.18, w.L - .27])
                m.block("metal", w, up, 0, .09, w.H - .6, .04, .15, "#8e8b83")
            _weather(m, w, r, wc, zg, tuple(ops))
        elif lod == 0 and party:
            _weather(m, w, r, wc, zg, (), "plaster")

    # ---- entrance portal on the boulevard facade
    if ew is not None:
        portal(m, ew, eu, v0, lod, r)

    # ---- paved apron all round: it stands on the pavement, not on raw grass
    if lod == 0:
        m.drape("concrete", Polygon(ring).buffer(.9), .04, 2.0, "#9d988c")

    # ---- low tiled roof on the real outline
    if lod == 0:
        _roof_grid(m, ring, z1, r, rc)
    else:
        m.shape("flat", Polygon(ring), z1 + .02, _tint(rc, .92))
    m.cover(b.id)