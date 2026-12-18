"""Brick and plaster co-op blocks, 1930-1980, 3-7 floors.
Faded warm plaster or facing brick, stone-plaster plinth, string courses, strong cornice at the eaves,
tall windows with surrounds, boxy or rounded balconies with metal rails, stairwell glass strips,
red tile roof with dormers and chimneys (or flat roof), shops on the ground floor where b.pois says so,
weathering stains under sills and near the ground.

Params: wall_color, wall_color2 / accent (trim, string courses, cornice), roof_color,
roof ("flat" "gabled" "hipped" "mansard"), balcony ("open" "glazed" "mixed" "none"), shops (bool),
levels, height, insulated (0..1), window ("white" "brown" "dark"), style (free string; colour words honoured).
"""
import math
from ks import Wall, Opening, rng
from parts.windows import window
from parts.balconies import balcony
from parts.entrances import entrance
from parts.roofs import flat_roof, pitched_roof
from parts.shops import shopfront
from parts.clutter import ac_unit, downpipe, satellite, patch
import style

BRICK = ["#b57560", "#aa6a52", "#a0604a", "#b87e66", "#9c6350", "#ae7458", "#986450", "#b8826b", "#a97a62"]
PLINTH = ["#a99d87", "#9f968a", "#b3a78f", "#a39a8b"]                  # stone plaster, dusty
TRIM = ["#e8e2d2", "#ddd6c2", "#e3ddca"]                               # surrounds, courses, cornice
DARK_GLASS = "#5f6f7c"
GLASS_TONES = ["#42505a", "#4e5d68", "#6c7f90", "#93a0a6"]              # dark sky glass, some lit curtains
BASE = ["#c8bca6", "#bfb39d", "#cfc6b1", "#b7ab94", "#c4b8a2"]          # stone-beige ground storey
ROOFWEAR = ["#7b7a76", "#8b8a86", "#93928b", "#716f6b"]                 # weathered bitumen patches
STAIN = "#96907f"                                                      # tints the texture -> dirt
COLOR_WORDS = dict(pink="#d7b6ad", yellow="#dcc98f", grey="#c2c3bd", gray="#c2c3bd", white="#e4ded2",
                   green="#b9c4ae", ochre="#d3b87f", cream="#e0d5b8", red="#c08a72", beige="#d9cbb0",
                   blue="#b7c3cc", brown="#b39377")
SILL_H, PLINTH_H, CORNICE_H, CORNICE_D = .9, .85, .5, .6                # deep eaves, like the real blocks
BALC_D, RAIL_H, DORM_D, DORM_W = 1.2, 1.0, 1.6, 1.7
LOG_D, LOG_POST = .55, .22                                              # loggia slab projection, post width


def walls(b):
    """(edge record or None, Wall) for the outline and the courtyards; every Wall faces outwards."""
    R = b.ring; E = {e["i"]: e for e in b.edges}
    for i in range(len(R)):
        yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)
    for h in b.holes:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h))); h = h if a < 0 else h[::-1]
        for i in range(len(h)):
            yield None, Wall(h[i], h[(i + 1) % len(h)], b.z0, b.z1)


def ground_shop(p):
    lv = p.get("level")
    try: zero = lv is None or lv == "" or float(lv) == 0
    except (TypeError, ValueError): zero = False
    return p["kind"].startswith("shop=") and zero


def shop_spans(pois, edge_i, L):
    """[(u0, u1, name, kind)] of ground-floor shop clusters on one wall."""
    ps = sorted([p for p in pois if p["edge"] == edge_i and ground_shop(p) and 1.2 < p["at"] < L - 1.2], key=lambda p: p["at"])
    out = []
    for p in ps:
        k = p["kind"].split("=", 1)[-1]
        if out and p["at"] - out[-1][1] < 3.0: out[-1][1] = max(out[-1][1], p["at"] + 2.2); out[-1][2] = out[-1][2] or p.get("name"); out[-1][3] = out[-1][3] or k
        else: out.append([p["at"] - 2.2, p["at"] + 2.2, p.get("name"), k])
    return [(max(.3, a), min(L - .3, min(b_, a + 11)), n, k) for a, b_, n, k in out]


def seg_proj(w, pt):
    """(u along the wall, distance from the wall line) of a 2D point."""
    v = (pt[0] - w.p[0], pt[1] - w.p[1]); u = v[0] * w.d[0] + v[1] * w.d[1]
    return u, math.hypot(v[0] - u * w.d[0], v[1] - u * w.d[1])


def _dusty(c, k=.6, g=(122, 114, 106), s=.88):        # as in house.py: real tiles are sun-faded
    return "#" + "".join("%02x" % min(255, round((x * (1 - k) + y * k) * s))
                         for x, y in zip((int(c[i:i + 2], 16) for i in (1, 3, 5)), g))


def _mute(hexcol, keep=.5):
    """Pull a hex colour toward grey (keep = share of saturation left).

    The brick texture already carries a warm red cast and the renderer's tone curve pushes
    saturation further, so the palette colours must be desaturated before they multiply the
    texture, otherwise #b8826b & friends land as vivid terracotta instead of weathered brick."""
    c = hexcol.lstrip("#")
    rgb = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    mx, mn = max(rgb), min(rgb)
    v = mx; d = mx - mn
    if d < 1e-6: return hexcol
    s = d / mx
    h = ((rgb[1] - rgb[2]) / d % 6) if mx == rgb[0] else ((rgb[3 - 1] - rgb[0]) / d + 2) if mx == rgb[1] else ((rgb[0] - rgb[1]) / d + 4)
    h /= 6
    s *= keep
    i = int(h * 6); f = h * 6 - i
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r_, g_, b_ = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i % 6]
    return "#%02x%02x%02x" % tuple(round(255 * x) for x in (r_, g_, b_))


def palette(r, P):
    st = (P.get("style") or "").lower()
    wall = P.get("wall_color") or next((c for w, c in COLOR_WORDS.items() if w in st), None)
    brick = wall is None and r.random() < .45
    if wall is None: wall = r.choice(BRICK) if brick else r.choice(style.PLASTER)
    if brick: wall = _mute(wall, .5)
    return dict(wall=wall, brick=brick,
                trim=P.get("wall_color2") or P.get("accent") or r.choice(TRIM),
                mat="brick" if brick else "plaster", plinth=r.choice(PLINTH), base=r.choice(BASE),
                roof=_dusty(P.get("roof_color") or r.choice(style.ROOF_TILE)),
                fstyle=P.get("window") or r.choice(["white", "white", "white", "brown", "dark"]))


def roof_weather(m, poly, z, rr):
    """lod0 only: weathered bitumen patches and a vent, so a flat roof is not a blank sheet."""
    import shapely
    bx = poly.bounds; W, D = bx[2] - bx[0], bx[3] - bx[1]
    if W < 6 or D < 6: return
    for _ in range(2):
        pw, pd = min(9.0, W * .45), min(9.0, D * .45)
        x0, y0 = bx[0] + rr.uniform(0, max(.5, W - pw)), bx[1] + rr.uniform(0, max(.5, D - pd))
        q = poly.intersection(shapely.geometry.box(x0, y0, x0 + pw, y0 + pd))
        if getattr(q, "geom_type", "") != "Polygon" or q.area < 6: continue
        m.polygon("roof_bitumen", list(q.exterior.coords)[:-1], z + .02, color=rr.choice(ROOFWEAR))
    c = poly.representative_point()
    m.box("concrete", (c.x, c.y, z + .45), (.9, .7, .9), 0, "#9a968c")


def round_balcony(m, w, u, wd, v, dep):
    """Semicircular-front balcony: slab + curved metal rail (lod 0 only)."""
    R = min(wd / 2, dep); side = dep - R; cen = w.p + w.d * (u + wd / 2) + w.n * side
    v += w.z0                                                              # prism/sweep take absolute z
    arc = [(cen[0] + R * (math.cos(a) * w.d[0] + math.sin(a) * w.n[0]),
            cen[1] + R * (math.cos(a) * w.d[1] + math.sin(a) * w.n[1]))
           for a in [math.pi - i * math.pi / 7 for i in range(8)]]
    pt = lambda a, n: tuple((w.p + w.d * a + w.n * n)[:2])
    ring = [pt(u, 0), pt(u + wd, 0), pt(u + wd, side)] + arc[1:] + [pt(u, side)]
    m.prism("concrete", ring, v - .14, v, top=True, color="#b5b1a8")
    path = [pt(u + wd, 0), pt(u + wd, side)] + arc + [pt(u, side), pt(u, 0)]
    m.sweep("metal", [(0, 0), (0, RAIL_H)], path, v, caps=False, color="#767b80")
    m.sweep("metal", [(-.02, RAIL_H), (.06, RAIL_H)], path, v, caps=False, color="#8a8f94")


def gable_cap(m, w, u, wd, v, h, n0, n1, mat, color):
    """Triangular prism (gable): eaves at v, ridge v + h, from n0 to n1."""
    um = u + wd / 2
    m.tri(mat, [w.at(u, v, n0), w.at(u + wd, v, n0), w.at(um, v + h, n0)], color=color)
    m.tri(mat, [w.at(um, v + h, n1), w.at(u + wd, v, n1), w.at(u, v, n1)], color=color)
    m.quad(mat, w.at(u, v, n0), w.at(u, v, n1), w.at(um, v + h, n1), w.at(um, v + h, n0), color)
    m.quad(mat, w.at(um, v + h, n0), w.at(um, v + h, n1), w.at(u + wd, v, n1), w.at(u + wd, v, n0), color)


def dormer(m, w, uc, ctx, t):
    """Dormer on a pitched roof above wall w: front wall with window, sides, gable cap. uc = centre."""
    h = min(2.2, .8 + t * (DORM_D + .8)); zb = w.H - .75; u0, u1 = uc - DORM_W / 2, uc + DORM_W / 2
    n0, n1 = .15, -DORM_D; mat, color = ctx["mat"], ctx["wall"]
    dw = Wall(tuple(w.at(u0, 0, n0)[:2]), tuple(w.at(u1, 0, n0)[:2]), w.z0 + zb, w.z0 + zb + h)
    wh = min(1.4, h - .75); uv = DORM_W / 2 - .45
    m.wall(mat, dw, [Opening(uv, .25, .9, wh, .12)], color=color)
    if ctx["lod"] == 0: window(m, dw, uv, .25, .9, wh, 0, ctx["fstyle"])
    else: m.panel("glass", dw, uv, .25, .9, wh, .02, DARK_GLASS)
    m.quad(mat, w.at(u0, zb, n1), w.at(u0, zb, n0), w.at(u0, zb + h, n0), w.at(u0, zb + h, n1), color)
    m.quad(mat, w.at(u1, zb, n0), w.at(u1, zb, n1), w.at(u1, zb + h, n1), w.at(u1, zb + h, n0), color)
    gable_cap(m, w, u0, DORM_W, zb + h, .7, n0, n1, mat, color)
    m.block("plaster", w, uc - .12, zb + h + .64, .24, .1, n1 - .1, n0 + .1, ctx["trim"])   # ridge cap along the gable


def facade(m, w, ctx, b, lod, r, shops, strips, doors):
    """One wall of the block: plinth, courses, cornice, tall windows, balconies, weathering."""
    L, g, st, z1 = w.L, b.zg - b.z0, ctx["st"], ctx["z1"]
    mat = "flat" if lod == 2 else ctx["mat"]
    color, trim = ctx["wall"], ctx["trim"]
    if (ctx["edge"] and ctx["edge"]["party"] > .5) or L < 2.2:
        m.wall(mat, w, color=color); return
    div = 3.2 if (lod == 0 or ctx["rich"] or not ctx.get("lean")) else 6.4   # background view halves bays on lean blocks
    n = max(1, round(L / div)); s = L / n
    ww = min(1.75, s - 1.0); wh = min(2.05, st - .85)
    levels = ctx["levels"]
    def blocked(u, f):
        return (f == 0 and (any(s[0] - .2 < u < s[1] + .2 for s in shops) or any(abs(u - d) < 1.3 for d in doors))
                or any(abs(u - d) < 1.5 for d in strips))
    # windows: (bay, floor, u, v, w, h, strip?)  -- strips are the tall stairwell windows
    wins = [(k, f, k * s + (s - ww) / 2, g + f * st + SILL_H, ww, wh, False)
            for f in range(levels) for k in range(n) if not blocked(k * s + s / 2, f)]
    swd = .95
    for d in strips:
        for f in range(1, levels):
            wins.append((-1, f, d - swd / 2, g + f * st + .25, swd, min(2.0, st - .45), True))
    if lod == 2:
        m.wall(mat, w, color=color); return
    if lod == 1:
        m.wall(mat, w, color=color)
        for _, _, u, v, a, c, _ in wins:
            tt = rng(b.id, round(u * 7), round(v * 3)).random()
            m.panel("glass", w, u, v, a, c, .06, GLASS_TONES[0] if tt < .6 else GLASS_TONES[1] if tt < .85 else GLASS_TONES[2])
        if ctx["rich"]:
            m.block("stone", w, 0, 0, L, PLINTH_H + g, 0, .04, ctx["plinth"])
            m.block("plaster", w, 0, w.H - CORNICE_H, L, CORNICE_H, 0, .5, trim)
        for sp_ in shops:
            if sp_[1] - sp_[0] > 1: shopfront(m, w, sp_[0], sp_[1], g, min(st, 3.4), 1, r, sp_[2], sp_[3])
        for d in doors: entrance(m, w, d, g, 1, "brick", r)
        return
    # ---- lod 0
    rich = ctx["rich"]                                                       # dense facades drop per-window extras
    if ctx.get("base2") and levels >= 4:                                     # stone base storey, cut at the first course
        vs = g + st - .06
        segs = [(w.sub(0, L, w.z0, w.z0 + vs), [x for x in wins if x[3] < vs], 0.0, ctx["base"]),
                (w.sub(0, L, w.z0 + vs, w.z1), [x for x in wins if x[3] >= vs], vs, color)]
    else:
        segs = [(w, wins, 0.0, color)]
    for si, (wal, wl_wins, dv, col) in enumerate(segs):
        top = si == len(segs) - 1
        m.wall(mat, wal, [Opening(u, v - dv, a, c, .16) for _, _, u, v, a, c, _ in wl_wins], color=col)
        for _, f, u, v, a, c, strip in wl_wins:
            v -= dv
            q = rng(b.id, round(u * 7), round(v * 3))
            if strip:
                m.block("plaster", wal, u - .12, v - .1, a + .24, c + .2, 0, .05, trim)
                window(m, wal, u, v, a, c, 0, "dark", r)
            else:
                cheap = q.random() < ctx.get("cheapwin", 0)
                if cheap:
                    tt = q.random()                                          # recessed, tone varies per flat
                    m.panel("glass", wal, u + .03, v + .03, a - .06, c - .06, .08,
                            GLASS_TONES[0] if tt < .55 else GLASS_TONES[1] if tt < .8 else GLASS_TONES[2] if tt < .93 else GLASS_TONES[3])
                else:
                    window(m, wal, u, v, a, c, 0, ctx["fstyle"], r, sill=rich or (not ctx.get("lean") and q.random() < .8),
                           blind=(q.random() < .4) and q.uniform(.15, .6))
                if ctx["surr"] and not cheap and (rich or q.random() < .45):
                    m.block("plaster", wal, u - .13, v - .1, .13, c + .26, 0, .06, trim)
                    m.block("plaster", wal, u + a, v - .1, .13, c + .26, 0, .06, trim)
                    m.block("plaster", wal, u - .13, v + c + .1, a + .26, .14, 0, .09, trim)
                if not ctx.get("lean") and q.random() < .3: m.panel("plaster", wal, u - .12, v - .52, a + .24, .48, .015, STAIN)
            if ctx["insulated"] and rng(b.id, round(u), f).random() < ctx["insulated"] * .45:
                patch(m, wal, u - .25, u + a + .25, v - .25, v + c + .25, r.choice(style.INSULATION))
        if dv == 0:                                                          # ground storey: plinth, dirt, doors, shops
            m.block("stone", wal, 0, 0, L, PLINTH_H + g, 0, .045, ctx["plinth"])
            m.panel("plaster", wal, 0, 0, L, .28, .052, "#8d867a")
            for d in doors: entrance(m, wal, d, g, 0, "brick", r)
            for sp_ in shops:
                if sp_[1] - sp_[0] > 1: shopfront(m, wal, sp_[0], sp_[1], g, min(st, 3.4), 0, r, sp_[2], sp_[3])
        if top:
            if ctx["bands"] and not ctx.get("lean"):
                for f in range(1, levels):
                    if not (f == 1 and shops): m.block("plaster", wal, 0, g + f * st - .06 - dv, L, .13, 0, .05, trim)
            m.block("plaster", wal, 0, wal.H - CORNICE_H - .07, L, .07, 0, .3, "#6e675c")     # shadow under the eaves
            m.block("plaster", wal, 0, wal.H - CORNICE_H, L, CORNICE_H * .55, 0, CORNICE_D * .62, trim)
            m.block("plaster", wal, 0, wal.H - CORNICE_H * .45, L, CORNICE_H * .45, 0, CORNICE_D, trim)
            if ctx["loggia"]:                                                # loggia strip: deep slab band, posts, metal rail
                for f in range(1, levels):
                    vf = g + f * st - dv
                    m.block("plaster", wal, .05, vf - .40, L - .10, .44, 0, LOG_D, trim)      # painted slab edge
                    m.block("metal_dark", wal, .10, vf + RAIL_H - .05, L - .20, .05, LOG_D - .12, LOG_D - .04, "#565a5e")
                    m.block("metal_dark", wal, .10, vf + .12, L - .20, .04, LOG_D - .12, LOG_D - .06, "#565a5e")
                    if not ctx.get("lean"):
                        for k in range(n + 1):                                # posts at the bay divisions
                            u0 = min(max(.02, k * s - LOG_POST / 2), L - LOG_POST - .02)
                            m.block("plaster", wal, u0, vf - .40, LOG_POST,
                                    .44 + RAIL_H + .02, 0, LOG_D - .08, color)
                        nb = max(2, int((L - .4) / .5))                       # railing bars, flat quads
                        for i in range(nb + 1):
                            u = .2 + i * (L - .4) / nb
                            m.panel("metal_dark", wal, u - .025, vf + .16, .05, RAIL_H - .18, LOG_D - .08, "#565a5e")
            elif ctx["balc"] and levels >= 2 and L >= 7:                     # individual balconies on two of every bays
                bays = {k for k, f, *_ in wl_wins if f >= 1 and k >= 0}
                step = 4 if L > 30 else 3 if L > 12 else 2; phase = r.randrange(step); bw = min(ww + .5, s - .12)
                for k in sorted(bays):
                    if k % step != phase: continue
                    for f in range(1, levels):
                        u = max(.1, k * s + (s - bw) / 2); v = g + f * st - dv
                        if ctx["round"] and r.random() < .6: round_balcony(m, wal, u, bw, v, BALC_D)
                        else: balcony(m, wal, u, v, bw, BALC_D, 0, "glazed" if ctx["glazed"] and r.random() < .6 else "open", r, "metal", trim)
            for _, f, u, v, a, c, strip in wl_wins:
                if f >= 1:
                    q = rng(b.id, round(u * 7), round(v * 3))
                    if q.random() < (.1 if rich else .05): ac_unit(m, wal, u + a - .75, v - dv - .5, r)
                    elif q.random() < (.07 if rich else .03): satellite(m, wal, u - .15, v - dv + c + .35, r)
    if r.random() < .8: downpipe(m, w, .25 if r.random() < .5 else L - .35, g, w.H - CORNICE_H)


def build(b, m, lod, r, P):
    if P.get("height") or P.get("levels"):                                  # honour overrides
        b = type(b)(dict(b))
        if P.get("height"): b["height"] = P["height"]
        if P.get("levels"): b["levels"] = P["levels"]
    ctx = palette(rng(b.id, "palette"), P)
    bays_est = sum(e["len"] for e in (b.edges or []) if (e.get("party") or 0) < .5) / 3.2
    ctx.update(z1=b.z1, lod=lod, insulated=P.get("insulated") or 0, surr=r.random() < .65, bands=r.random() < .6,
               levels=b.levels or 4, st=b.storey, rich=bays_est * (b.levels or 4) < 160)
    bmode = P.get("balcony") or "mixed"
    ctx.update(balc=bmode != "none" and (b.levels or 0) >= 2 and b.kind in ("apartments", "residential", "yes", None),
               round=r.random() < .4, glazed=bmode == "glazed" or (bmode == "mixed" and r.random() < .5))
    lg, bs = rng(b.id, "loggia"), rng(b.id, "base")                         # own topics: must not shift the shared stream
    ctx["loggia"] = bool(ctx["balc"]) and (b.levels or 0) >= 3 and lg.random() < .5
    ctx["base2"] = bs.random() < .6 and (b.levels or 0) >= 4
    if ctx["loggia"]: ctx["balc"] = False
    pois, ents = b.pois or [], b.entrances or []
    force_shops = P.get("shops")

    def ring_walls(ring, z0, z1):
        R = ring
        return [Wall(R[i], R[(i + 1) % len(R)], z0, z1) for i in range(len(R))]

    def one_block(ring, holes, z0, z1, specs, levels=None):
        """Walls + courtyard walls of one volume, with per-wall facade specs keyed by edge index."""
        lv = levels or ctx["levels"]; st = ctx["st"]
        if levels:                                                          # part with its own height
            nf = max(1, round((z1 - b.zg) / st)); lv, st = nf, (z1 - b.zg) / nf
        cx = dict(ctx, z1=z1, levels=lv, st=st)
        ws = []
        for i, w in enumerate(ring_walls(ring, z0, z1)):
            sp = specs.get(i, {})
            e = dict(sp.get("edge") or {}, i=i, len=w.L, party=sp.get("party", 0.0))
            cx["edge"] = e
            shops = sp.get("shops", []) if (force_shops or sp.get("shops")) else []
            facade(m, w, cx, b, lod, r, shops, sp.get("strips", []), sp.get("doors", []))
            ws.append((e, w))
        for h in holes:
            a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h))); h = h if a < 0 else h[::-1]
            for i in range(len(h)):
                w = Wall(h[i], h[(i + 1) % len(h)], z0, z1); cx["edge"] = None
                facade(m, w, cx, b, lod, r, [], [], [])
                ws.append((None, w))
        return ws

    if b.parts:
        import shapely                                                       # wings, each with its own height
        U = shapely.union_all([shapely.geometry.Polygon(p["ring"]) for p in b.parts])
        if U.area > .6 * b["area"]:                                          # only if the parts really describe the block
            tot = sum(sum(max(1, round(w.L / 3.2)) for w in ring_walls(p["ring"], 0, 1))
                      * max(1, round(((p.get("min_height") or 0) + (p["height"] or b.height)) / ctx["st"])) for p in b.parts)
            ctx["rich"] = tot < 160                                          # the parts know the real storeys; b.levels can be stale
            ctx["lean"] = lean = not ctx["rich"] and tot > 300               # budget-tight: drop stains, sills, bands
            ctx["cheapwin"] = 0 if ctx["rich"] else min(.95 if tot > 1000 else .8, max(0.0, (tot - 130) / tot))
            if tot > 1200: ctx["balc"] = False                               # tower blocks: balconies cost more than they're worth
            pw = [(iw, k, w) for iw, p in enumerate(b.parts) for k, w in enumerate(ring_walls(p["ring"], b.z0, 1))]
            specs = {}
            for p in pois:
                e = next((e for e in b.edges if e["i"] == p["edge"]), None)
                if not e: continue
                pt = _ring_point(b.ring, e, p["at"])
                best = min(((seg_proj(w, pt), iw, k) for iw, k, w in pw), key=lambda x: x[0][1])
                (u, dist), iw, i = best
                if dist > 1.2: continue
                w = ring_walls(b.parts[iw]["ring"], b.z0, 1)[i]
                if not (1.2 < u < w.L - 1.2): continue
                k = p["kind"].split("=", 1)[-1]
                specs.setdefault(iw, {}).setdefault(i, []).append((max(.3, u - 2.2), min(w.L - .3, u + 2.2), p.get("name"), k))
            for iw, p in enumerate(b.parts):
                z1 = b.zg + (p.get("min_height") or 0) + (p["height"] or b.height)
                if z1 < b.z1 - 1.5 and (p.get("levels") or 0) >= 3: z1 = b.z1   # the block's eaves win for main volumes
                sp = {i: {"shops": v} for i, v in (specs.get(iw) or {}).items()}
                lv = max(1, round((z1 - b.zg) / ctx["st"]))
                one_block(p["ring"], p.get("holes") or [], b.z0, z1, sp, levels=lv)
                ring = p["ring"]
                if lod == 2:                                                 # far view: coarser cap, fits the tiny budget
                    cq = shapely.geometry.Polygon(ring).simplify(.8)
                    if getattr(cq, "geom_type", "") == "Polygon": ring = list(cq.exterior.coords)[:-1]
                m.polygon("flat" if lod == 2 else "roof_bitumen", ring, z1, [] if lod == 2 else (p.get("holes") or []), "#8b8a86")
                if lod == 0: roof_weather(m, shapely.geometry.Polygon(p["ring"]), z1, rng(b.id, "wear", iw))
                if lod == 0 and not p.get("holes"):
                    m.prism("concrete", p["ring"], z1, z1 + .5, top=False, color="#b9b5ac")
            return

    specs = {}
    for i, e in enumerate(b.edges):                                         # shops on the main ring
        w = Wall(b.ring[i], b.ring[(i + 1) % len(b.ring)], b.z0, b.z1)
        for s in shop_spans(pois, e["i"], w.L):
            specs.setdefault(i, {}).setdefault("shops", []).append(s)
    for en in ents:                                                         # stairwell glass strips and doors
        i = en["edge"]
        if not (0 <= i < len(b.ring)): continue
        w = Wall(b.ring[i], b.ring[(i + 1) % len(b.ring)], b.z0, b.z1)
        if not (.8 < en["at"] < w.L - .8): continue
        kind = en.get("kind")
        if kind == "staircase": specs.setdefault(i, {}).setdefault("strips", []).append(en["at"])
        elif kind in ("main", "yes", "entrance", "service"): specs.setdefault(i, {}).setdefault("doors", []).append(en["at"])
    tot = sum(max(1, round(w.L / 3.2)) for w in ring_walls(b.ring, 0, 1)) * (b.levels or 4)
    ctx["cheapwin"] = min(.8, max(0.0, (tot - 130) / tot)) if not ctx["rich"] else 0
    ws = one_block(b.ring, b.holes, b.z0, b.z1, specs)

    roof = P.get("roof") or (b.roof or {}).get("shape")
    y = b.year_est
    rr = rng(b.id, "roof")
    if not roof:
        pp = .8 if (y or 1955) < 1950 else .6 if (y or 1968) < 1968 else .4
        roof = "flat" if (b.holes or rr.random() > pp) else rr.choice(["hipped", "gabled", "hipped"])
    def towers():                                                         # stair/elevator parts rising above the roof
        import shapely
        for p in (b.parts or []):
            zt = b.zg + (p.get("height") or 0)
            if zt <= b.z1 + .3: continue
            ring = list(shapely.geometry.Polygon(p["ring"]).buffer(-.03, join_style=2).exterior.coords)[:-1]
            m.prism("flat" if lod == 2 else ctx["mat"], ring, b.z1, zt, color=ctx["wall"])
            if lod < 2: m.prism("concrete", ring, zt, zt + .3, color="#b9b5ac")

    if roof == "flat" or b.holes:
        flat_roof(m, b, b.z1, lod, r, .5, None, True)
        if lod == 0: roof_weather(m, b.poly(), b.z1, rng(b.id, "wear"))
        towers()
        return
    import shapely
    if lod == 2:                                                            # far view: one flat tile-coloured cap
        m.polygon("flat", b.ring, b.z1, color=ctx["roof"])
        towers()
        return
    from parts.roofs import Bld, _minplane, _prep, _roof_geom
    pitch = 45 if roof == "mansard" else rr.choice([28, 32, 35])
    D = min(b.box) / 2 + .5
    if roof != "mansard": pitch = min(pitch, math.degrees(math.atan(min(5.5, .5 * D) / D)))   # big footprints get low roofs
    t = math.tan(math.radians(pitch))
    # The eave-plane envelope of parts.roofs is exact on convex, rect, L and T outlines, but on a
    # concave one an eave plane runs past its own eave line and plunges below the eaves inside the
    # building: sheets, gutters and dormers then cross the facades diagonally. Detect that (the
    # envelope is linear per face, so its min over a face is at a vertex) and, where it bites,
    # build the roof on the convex hull of the footprint with the notches as courtyard holes:
    # over a hull every eave plane stays >= z, and the notches drain inwards like a lightwell.
    P0 = _prep(shapely.geometry.Polygon(b.ring, b.holes or []))
    rb, host = b, P0
    if P0 is not None:
        g0 = _roof_geom(P0, b.z1, t, .5)
        dip = False
        if g0:
            G0, C0 = g0["G"], g0["C"]
            for poly, i in g0["faces"]:
                for q in ([poly] if poly.geom_type == "Polygon" else shapely.get_parts(poly)):
                    for x, y in list(q.exterior.coords)[:-1]:
                        if float(C0[i] + G0[i, 0] * x + G0[i, 1] * y) < b.z1 - .08:
                            dip = True
        if dip:
            H = P0.convex_hull
            holes = [list(q.exterior.coords)[:-1] for q in shapely.get_parts(H.difference(P0))
                     if shapely.area(q) > .5]
            rb = Bld(list(H.exterior.coords)[:-1], z0=b.z0, z1=b.z1, zg=b.zg, holes=holes)
            rb.id, rb.box = b.id, [float(v) for v in b.box]
            host = shapely.geometry.Polygon(list(H.exterior.coords), holes)
    snap = ({k: list(v) for k, v in m._b.items()}, {k: list(v) for k, v in m._q.items()}, set(m.ids))
    zr = pitched_roof(m, rb, b.z1, lod, r, roof, pitch, .5, ctx["roof"])
    if zr > b.z1 + math.tan(math.radians(pitch)) * (D + 2.5) + 1.0 or m.bounds()[1][2] > zr + 2.0:
        # degenerate roof geometry on a very jagged ring (also: gable-end strips extrapolating
        # far above the ridge): roll back, flat tile cap instead
        m._b, m._q, m.ids = snap[0], snap[1], snap[2]
        m.polygon("roof_tile", b.ring, b.z1, color=ctx["roof"])
        roof = "flat"
    towers()
    if lod or b.holes or roof == "flat": return
    gu = None
    try: gu = _roof_geom(host, b.z1, t, .5)
    except Exception: pass
    RP = shapely.geometry.Polygon(b.ring).buffer(.5, join_style=2); P0 = b.poly()
    def roof_z(x, y):                                                       # true sheet height at a point
        if gu: return float(_minplane(gu, x, y))
        return b.z1 + t * min(shapely.distance(shapely.points(x, y), RP.boundary), .9 * D)
    inner = P0.buffer(-.55 * D)
    if not inner.is_empty:
        for _ in range(rr.randrange(1, 3)):                                 # chimneys near the ridge
            q = inner.representative_point()
            x, y2 = q.x + rr.uniform(-1.5, 1.5), q.y + rr.uniform(-1.5, 1.5)
            if not P0.buffer(-1.2).contains(shapely.points(x, y2)): continue
            zr = roof_z(x, y2)                                              # base .85 m into the sheet
            m.box("plaster", (x, y2, zr + .45), (.75, .75, 2.6), 0, "#c9c2b2")
            m.box("brick", (x, y2, zr + 1.6), (.92, .92, .5), 0, ctx["roof"])
    if ctx["levels"] >= 4 and b.area > 130:                                 # dormers on the longest free walls
        cand = sorted([(e, w) for e, w in ws if e and e["party"] < .5 and w.L > 9], key=lambda x: -x[1].L)[:2]
        for e, w in cand:
            nd = max(1, int(w.L // (9 if b.area < 600 else 12)))
            for i in range(nd):
                dormer(m, w, w.L * (i + .5) / nd, ctx, t)


def _ring_point(ring, e, at):
    i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]; L = math.dist(p, q) or 1
    f = min(max(at / L, 0), 1)
    return (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)