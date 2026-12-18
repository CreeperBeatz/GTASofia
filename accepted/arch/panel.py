"""Prefab panel blocks (панелки), 1965-90: the most common archetype of Krasno Selo.

Long slabs of large prefabricated concrete sections, 15-20 m wide, each with its own
staircase and entrance; raised ground floor, loggia/balcony stacks, patchwork insulation,
some blocks fully renovated in two clean colours. Flat roof with parapet and lift houses.

Params: wall_color, wall_color2, accent, roof_color, roof ("flat" "gabled" "hipped"),
balcony ("open" "glazed" "mixed" "none"), shops (bool), levels, height,
insulated (0..1 share of flats with new insulation patches; 1 = renovated block),
window ("white" "brown" "dark"), style ("bare" = aggregate concrete, "painted" = render).
"""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, rng, ground
from ks.mesh import Mesh
from parts.entrances import entrance
from parts.roofs import flat_roof, pitched_roof
from parts.shops import shopfront
from parts.clutter import ac_unit, satellite, downpipe

# ---- sizes (m) ------------------------------------------------------------------
BAY = 3.3            # panel grid width (real: 3.2-3.6)
SEC = 17.5           # target width of a section (real: 15-20)
JOINT_W = 0.032      # width of the dark joint line
JOINT_N = 0.008      # joints stick this far out of the wall ("ribbons 1 cm in front")
STRIP_N = 0.03       # accent colour strip over a staircase section (renovated blocks)
PATCH_N = 0.06       # insulation plaster over one renovated flat
WIN_W, WIN_H, SILL = 1.9, 1.7, 0.9
STAIR_W, STAIR_H = 0.75, 1.25
BAL_D = 1.25         # balcony projection
LOG_D = 1.15         # loggia recess depth
GLASS = "#8496a2"
GLASS_D = "#46525b"
FRAME = {"white": "#e9e6df", "brown": "#5c4433", "dark": "#3a3d41"}
JOINT_C = "#514d46"
PLINTH_F = 0.85      # plinth colour = wall colour x this
PR_ABOVE = 0.75      # the dark base band rises this far above the local ground / pavement
PLINTH_N = 0.055     # ... and stands this far out: a real rough-cast / tiled step
GF_TONE = 0.90       # the first storey is a shade off the panel grid above
BASE_MATS = ("plaster_rough", "plaster_rough", "plaster_rough", "tiles", "tiles", "clinker")   # base materials, as on real blocks; clinker only a minority, its full-length bands read as painted rust
LIFT_W, LIFT_D, LIFT_H = 3.2, 2.5, 2.4
INSULATION = ["#e6e0cf", "#efe7cf", "#d6dad8", "#f2eee2", "#e3c88a", "#dfae7c", "#bcc9a4", "#b4c6d0", "#dcb3a0", "#e0d9c6"]   # sun-faded white/cream boards
CLEAN = ["#f0ece1", "#f1e6c4", "#e9cf86", "#e6b27a", "#cfd8dc", "#c7d4ac", "#e7c3b0", "#d9dee0", "#eadfb0"]        # renovated: two clean colours
ACCENT = ["#7a8894", "#a4543e", "#5f7465", "#8a5a44", "#4a6f8e", "#5d7a8c"]   # muted brick-red / olive / steel-blue: what refurbishment paint really looks like on Sofia panels


def _rgb(h):
    h = h.lstrip("#"); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def _hex(c): return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in c)
def _shade(h, f): return _hex([v * f for v in _rgb(h)])
def _mix(a, b, t): return _hex([x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b))])


class _B(dict):
    """Minimal building-like dict; flat_roof / pitched_roof only read ring, holes, area, poly, box."""
    __getattr__ = dict.get


def _q(m, mat, pts, color, want):
    """Quad through 4 points, flipped so its normal points along `want`."""
    p = [np.asarray(q, float) for q in pts]
    if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), want) < 0: pts = [pts[0], pts[3], pts[2], pts[1]]
    m.quad(mat, *pts, color)


def _ekey(R, i):
    return tuple(sorted([tuple(round(c, 2) for c in R[i]), tuple(round(c, 2) for c in R[(i + 1) % len(R)])]))


def _segs(L, cuts):
    """[0, L] minus the cut intervals (shops, entrance portals): the base band runs between them."""
    cuts = sorted((max(0.0, a), min(L, b)) for a, b in cuts if b > a)
    out, u = [], 0.0
    for a, b in cuts:
        if a > u + 1e-6: out.append((u, a))
        u = max(u, b)
    if u < L - 1e-6: out.append((u, L))
    return [(a, b) for a, b in out if b - a > .05]


def _p_top(C, w):
    """Top of the base band: a fixed height above the local terrain, clamped into sane bounds."""
    x, y = w.at(w.L / 2, 0)[:2]
    return min(max(ground(x, y) + PR_ABOVE - w.z0, .35), w.H - .6)


def _base(m, C, w, cuts):
    """The ground-floor plinth: a darker rough-cast / tiled / clinker band standing PLINTH_N out,
    from below grade up to PR_ABOVE above the ground, so the base reads apart from the grid."""
    if C.get("lite") and w.L < 8: return                      # zigzag returns: the step is not visible
    vt = _p_top(C, w)
    for a, b in _segs(w.L, cuts):
        m.panel(C["p_mat"], w, a, 0, b - a, vt, PLINTH_N, C["p_col"])


def _wall_zones(m, C, w, ops, color):
    """The wall in two colour zones: first storey a shade off the panel grid, change of tone at the
    first-floor line; openings are clipped to their own zone."""
    g, st = C["g"], C["st"]
    if w.H < g + st + .5:                                   # single-storey stub: all first storey
        m.wall(C["mat"], w, ops, color=C["gf"]); return
    zb = w.z0 + g + st
    m.wall(C["mat"], Wall(w.p, w.q, w.z0, zb), [o for o in ops if o.v + o.h <= g + st + .01], color=C["gf"])
    m.wall(C["mat"], Wall(w.p, w.q, zb, w.z1), [o for o in ops if o.v >= g + st - .01], color=color)


def build(b, m, lod, r, P):
    bid = b["id"]
    rc = rng(bid, "cols")
    # ---- the look of the whole block (every rng decision comes before any lod branch)
    renovated = (P.get("insulated") or 0) >= 1 or rc.random() < 0.26
    style = P.get("style") or rc.choice(["bare", "bare", "painted"])
    color = P.get("wall_color") or (rc.choice(CLEAN) if renovated else
                                    rc.choice(["#b7b2a6", "#aeaaa0", "#c2bcae", "#b5b5b0", "#a9a79f", "#c5beb3", "#cfc8b8", "#bfb9ab"]))
    accent = P.get("accent") or P.get("wall_color2") or (rc.choice(ACCENT) if renovated else _shade(color, PLINTH_F))
    win_style = P.get("window") or rc.choice(["white", "white", "white", "brown", "dark"])
    bal_mix = P.get("balcony") or rc.choice(["mixed", "mixed", "mixed", "open", "glazed", "none"])
    share = 1.0 if renovated else (P.get("insulated") if P.get("insulated") is not None else round(.15 + rc.random() * .25, 2))
    pals = [rc.choice(INSULATION) for _ in range(3)]     # each block reuses two or three board colours
    levels = P.get("levels") or b["levels"] or 6
    parts = b.get("parts") or []
    pu = 0.0
    if parts:
        import shapely
        pu = shapely.union_all([Polygon(p["ring"]) for p in parts]).area / max(1.0, b["area"])
    htot = P.get("height") or b["height"]
    pfix = None
    if parts and pu <= .6: htot = max(htot, max(p["height"] for p in parts))   # the data's eaves follow the parts
    elif parts:                                   # the block's eaves sit ~a floor above the tallest part: lift it
        ti = max(range(len(parts)), key=lambda i: (parts[i].get("min_height") or 0) + parts[i]["height"])
        mh = parts[ti].get("min_height") or 0
        if 1.5 < htot - mh - parts[ti]["height"] <= 4.5: pfix = (ti, htot - mh)
    z1 = b.zg + htot
    st = max(2.4, min(3.6, (z1 - b.zg) / max(1, levels)))
    rb = rng(bid, "base")                       # the ground floor gets its own material and a darker step
    p_mat = rb.choice(BASE_MATS)
    p_col = (_shade(color, .62) if p_mat == "plaster_rough" else
             _shade(color, .52) if p_mat == "tiles" else _mix(_shade(color, .55), "#6b4a3c", .18))   # clinker: weathered dark brick, never a saturated rust ribbon
    C = dict(id=bid, lod=lod, mat="flat" if lod == 2 else ("concrete_panel" if style == "bare" else "plaster"),
             color=color, gf=_shade(color, .93 if renovated else GF_TONE), p_mat=p_mat, p_col=p_col,
             accent=accent, fr=FRAME[win_style], bal_mix=bal_mix, share=share, renovated=renovated,
             st=st, g=b.zg - b.z0, htot=htot, levels=levels, pu=pu, pfix=pfix, pals=pals,
             roof_c=P.get("roof_color") or "#8b8a86", roof_kind=P.get("roof") or "flat",
             shops_on=P.get("shops", True), budget=26000 * max(1, b["area"] / 1500) * .8, extras=True, lift=[],
             joint=JOINT_C if not renovated else _shade(color, .62))

    lim = {0: 26000, 1: 1800, 2: 140}[lod] * max(1, b["area"] / 1500)
    for rough in (False, True):                            # build; if over the triangle limit, rebuild coarser
        s = Mesh()
        Cr = dict(C, rough=rough, budget=lim * (.7 if rough else .9))
        if rough: Cr["share"], Cr["extras"] = 0.0, False
        _emit(b, s, Cr)
        if rough or s.tris <= lim * .9:
            for k, v in s.b.items(): m.b.setdefault(k, []).extend(v)
            return


def _emit(b, m, C):
    bid, lod = C["id"], C["lod"]
    if C["pu"] > .6 and b.get("parts"):                   # the parts really describe the block
        parts = b["parts"]
        owners = {}
        for pi, p in enumerate(parts):
            for i in range(len(p["ring"])): owners.setdefault(_ekey(p["ring"], i), []).append((pi, p["height"]))
        shared = {k: max(ow, key=lambda o: o[1])[0] for k, ow in owners.items() if len({o[0] for o in ow}) > 1}
        for pi, p in enumerate(parts):
            mh = p.get("min_height") or 0
            h = p["height"]
            if C["pfix"] and C["pfix"][0] == pi: h = C["pfix"][1]
            v = _vol(b, p["ring"], p.get("holes") or [], b.z0 + mh, b.zg + mh, b.zg + mh + h,
                     p.get("levels") or max(2, round(h / 2.8)))
            _volume(m, C, v, shared, pi)
        return
    _volume(m, C, _B(id=bid, ring=b.ring, holes=b.holes, z0=b.z0, zg=b.zg, z1=b.zg + C["htot"], levels=C["levels"],
                     area=b["area"], poly=b.poly, edges=b.edges, entrances=b.entrances, pois=b.pois,
                     main_edge=b.main_edge), None, 0)


def _vol(b, ring, holes, z0, zg, z1, levels):
    """Building-like record of one volume (the block itself, or one of its parts)."""
    edges = []
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]; L = math.dist(p, q)
        if L > 1e-6:
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); edges.append(dict(i=i, len=L, normal=[d[1], -d[0]], party=0.0))
    return _B(id=b["id"], ring=ring, holes=holes, z0=z0, zg=zg, z1=z1, levels=levels, area=Polygon(ring).area,
              poly=lambda: Polygon(ring, holes), edges=edges, entrances=[], pois=[],
              main_edge=lambda: max(edges, key=lambda e: e["len"]))


def _volume(m, C, v, shared, pi):
    """One volume: every outer and courtyard wall with the panel treatment, then the roof."""
    bid, lod, g = C["id"], C["lod"], C["g"]
    R = v.ring
    if lod == 2 and len(R) > 12:                         # far away: a simplified outline is enough
        try:
            smp = Polygon(R).simplify(1.0)
            if smp.geom_type == "Polygon" and 0 < len(smp.exterior.coords) - 1 < len(R):
                R = [tuple(c) for c in list(smp.exterior.coords)[:-1]]; v = _B(v, ring=R, edges=[])
        except Exception: pass
    ws = []
    E = {e["i"]: e for e in v["edges"]}
    for i in range(len(R)): ws.append((E.get(i), Wall(R[i], R[(i + 1) % len(R)], v.z0, v.z1)))
    for h in v.holes:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h))); h = h if a < 0 else h[::-1]
        for i in range(len(h)): ws.append((None, Wall(h[i], h[(i + 1) % len(h)], v.z0, v.z1)))
    # the block's long axis: walls across it are the blind end walls of the slab
    long_e = max(v["edges"], key=lambda e: e["len"]) if v["edges"] else None
    axis = None
    if long_e:
        i = long_e["i"]; q = R[(i + 1) % len(R)]; L = math.dist(R[i], q) or 1
        axis = ((q[0] - R[i][0]) / L, (q[1] - R[i][1]) / L)
    bay = BAY + (rng(bid, "bay").random() * .4 if not C["renovated"] else .1)
    if C.get("rough"): bay *= 1.7
    nfl = lambda w: max(1, round((w.H - g) / C["st"]))
    big = [(e, w) for e, w in ws if not (e and e["party"] > .5) and w.L >= 8]
    # budget guard for huge blocks: widen the grid, drop the small parts
    est = sum(max(1, round(w.L / bay)) * nfl(w) for e, w in big) * 30
    if est > C["budget"]:
        bay *= min(1.9, math.sqrt(est / C["budget"])); C["extras"] = False
    C["bands"] = (lod == 1 and C.get("rough")) or (lod == 1 and sum(max(1, round(w.L / bay)) * nfl(w) for e, w in big) * 2 > C["budget"] * .5)
    # jagged rings (zigzag slabs, 30+ walls) blow the lod1 budget on joints, plinths and parapet
    # that a viewer 150+ m away cannot see: drop exactly those, keep walls, windows and the base step
    C["lite"] = lod == 1 and len(R) > 30
    C["lift"] = []
    for k, (e, w) in enumerate(ws):
        if shared and k < len(R) and shared.get(_ekey(R, k), pi) != pi: continue   # only the tallest part keeps a shared edge
        if w.L < 1.2 or (e and e["party"] > .5): m.wall(C["mat"], w, color=C["color"]); continue
        ents = sorted(x["at"] for x in (v["entrances"] or []) if e and x.get("edge") == e["i"] and x.get("kind") in ("staircase", "yes", None)) if e else []
        end = bool(axis) and abs(w.n[0] * axis[0] + w.n[1] * axis[1]) > .7 and w.L < 17 and w.L < .35 * long_e["len"] and not ents
        _facade(m, C, w, e, k, bay, end, ents, v["pois"])
    if lod == 2:
        m.polygon("flat", v.ring, v.z1, v.holes, C["roof_c"]); return
    if C["roof_kind"] in ("gabled", "hipped"):
        xs = [p[0] for p in v.ring]; ys = [p[1] for p in v.ring]
        pitched_roof(m, _B(ring=v.ring, holes=v.holes, box=[max(xs) - min(xs), max(ys) - min(ys)]), v.z1, lod, rng(bid, "roof"), "hipped", 30, .4)
    else:
        flat_roof(m, _B(ring=v.ring, holes=v.holes, area=v["area"], poly=v["poly"]), v.z1, lod, rng(bid, "roof"),
                  parapet=0 if C.get("lite") else .45, color=C["roof_c"], details=False)
        if lod == 0: _roof_bits(m, C, v)


def _facade(m, C, w, e, k, bay, end, ents, vpois=None):
    """One outer wall: panel grid and joints, sections with staircases, balconies, shops."""
    bid, lod, st, g, color, mat = C["id"], C["lod"], C["st"], C["g"], C["color"], C["mat"]
    L = w.L
    nfl = max(1, round((w.H - g) / st))
    if lod == 2:
        m.wall(mat, w, color=color); return
    n = max(1, round(L / bay)); s = L / n
    # ---- blind end walls and stubby side walls: plain, maybe one column of small windows
    if end or L < 8:
        col = (not end) or rng(bid, "endc", k).random() < .45
        openings = [Opening(L / 2 - .4, g + f * st + .8, .8, 1.2, .16) for f in range(1, nfl)] if col else []
        _wall_zones(m, C, w, openings if lod == 0 else (), color)
        _base(m, C, w, [(cu - 1.5, cu + 1.5) for cu in ents])
        if not C.get("lite"):
            for f in range(nfl): m.panel("flat", w, 0, g + f * st - (0 if f else JOINT_W / 2), L, JOINT_W, JOINT_N, C["joint"])
        if lod == 0:
            for f in range(1, nfl):
                if col: _win(m, w, L / 2 - .4, g + f * st + .8, .8, 1.2, C["fr"], GLASS)
        elif lod == 1 and col:
            for f in range(1, nfl): m.panel("glass", w, L / 2 - .35, g + f * st + .85, .7, 1.1, .02, "#5f6f7c")
        return
    # ---- sections: staircase entrances from the data, else a 15-20 m grid
    if not ents:
        ns = max(1, round(L / SEC)); ents = [(j + .5) * L / ns for j in range(ns)]
    bounds = [0] + [(ents[j] + ents[j + 1]) / 2 for j in range(len(ents) - 1)] + [L]
    sections = [(bounds[j], bounds[j + 1], min(max(ents[j], bounds[j] + .8), bounds[j + 1] - .8)) for j in range(len(bounds) - 1)]
    core = {si: min(max(round(cu / s - .5), 0), n - 1) for si, (a0, a1, cu) in enumerate(sections)}
    core_cu = {v: sections[si][2] for si, v in core.items()}
    # ---- what stands in each bay: staircase / balcony / loggia / window
    pat = {}
    for si, (a0, a1, cu) in enumerate(sections):
        sr = rng(bid, "sec", k, si)
        parity, lk = sr.randrange(2), None
        k0, k1 = max(0, int(math.floor(a0 / s - 1e-6))), min(n - 1, int(math.ceil(a1 / s)) - 1)
        for kb in range(k0, k1 + 1):
            if kb == core[si]: pat[kb] = "stair"; continue
            mid = (kb + .5) * s
            if lk is None and abs(kb - core[si]) >= 1 and a0 + 1 < mid < a1 - 1 and sr.random() < .5:
                lk = kb; pat[kb] = "loggia"; continue
            pat[kb] = "balc" if (kb % 2 == parity and s > 2.6) else "win"
    # ---- shops: merge the bays the pois fall into
    shop_spans = []
    pois = [p for p in (vpois or []) if e and p["edge"] == e["i"] and str(p.get("level") or 0) in ("0", "")] if C["shops_on"] else []
    if pois and not end:
        run = None
        for p in sorted(pois, key=lambda p: p["at"]):
            kb = min(max(int(p["at"] / s), 0), n - 1)
            if run and kb == run[1] + 1: run[1] = kb
            else:
                if run: shop_spans.append(run)
                run = [kb, kb, p]
        if run: shop_spans.append(run)
    shop_bays = {kb for a, b_, _ in shop_spans for kb in range(a, b_ + 1)}
    # the base band stops at shop fronts and entrance portals, like a real plinth
    cuts = [(a * s - .02, (b_ + 1) * s + .02) for a, b_, _ in shop_spans] + \
           [(cu - 1.5, cu + 1.5) for _, _, cu in sections]
    # ---- openings and what to draw in them; job = (kind, uc, fv, wv, ww, wh, span, glass, pcol, poi)
    openings, jobs = [], []
    for f in range(nfl):
        vf = g + f * st
        for kb in range(n):
            uc = (kb + .5) * s; kind = pat.get(kb, "win")
            if f == 0:
                if kb in shop_bays or kind == "stair": continue
                if kind != "loggia" and rng(bid, "gf", k, kb).random() < .45:
                    openings.append(Opening(uc - .45, vf + .8, .9, 1.2, .16)); jobs.append(("win", uc, vf, vf + .8, .9, 1.2, s - .06, GLASS, None, None))
                continue
            rr = rng(bid, "cell", k, kb, f)
            patched = (not C["renovated"]) and kind != "stair" and kind != "balc" and kind != "loggia" and rr.random() < C["share"]
            pcol = _mix(rr.choice(C["pals"]), C["color"], .35) if patched else None   # boards fade toward the wall
            if kind == "stair":
                cu = core_cu.get(kb, uc)
                if vf + .7 + STAIR_H > w.H - .06: continue
                openings.append(Opening(cu - STAIR_W / 2, vf + .7, STAIR_W, STAIR_H, .16))
                jobs.append(("win", cu, vf, vf + .7, STAIR_W, STAIR_H, STAIR_W, GLASS_D, pcol, None))
            elif kind == "balc":
                if vf + 2.37 > w.H - .06: continue
                openings.append(Opening(uc - 1, vf + .02, 2, 2.35, .16)); jobs.append(("balc", uc, vf, vf, 2, 2.35, s - .24, None, pcol, None))
            elif kind == "loggia":
                if vf + 2.47 > w.H - .06: continue
                openings.append(Opening(uc - (s - .5) / 2, vf + .02, s - .5, 2.45, .16)); jobs.append(("loggia", uc, vf, vf, s - .5, 2.45, s - .5, None, pcol, None))
            else:
                ww = min(WIN_W, s - .6); wh = min(WIN_H, st - SILL - .3)
                if ww < .5 or wh < .5 or vf + SILL + wh > w.H - .06: continue
                openings.append(Opening(uc - ww / 2, vf + SILL, ww, wh, .16))
                jobs.append(("win", uc, vf, vf + SILL, ww, wh, s - .06, GLASS, pcol, None))
    for a, b_, p in shop_spans:
        jobs.append(("shop", (a + b_ + 1) * s / 2, g, g, (b_ - a + 1) * s, min(st, 3.4), (b_ - a + 1) * s, None, None, p))
    # ---- the wall itself (two tone zones) and the plinth step
    if lod == 1:
        _wall_zones(m, C, w, (), color)
        _base(m, C, w, cuts)
        if C["bands"]:
            for f in range(1, nfl): m.panel("glass", w, .15, g + f * st + SILL, L - .3, 1.3, .02, "#5f6f7c")
        else:
            for kind, uc, fv, wv, ww, wh, span, glass, pcol, poi in jobs:
                if kind == "shop": m.panel("glass_shop", w, uc - ww / 2 + .2, fv + .15, ww - .4, 2.3, .02, "#5f6f7c")
                elif kind in ("balc", "loggia"): m.panel("glass", w, uc - .9, fv + .15, 1.8, 2.1, .02, "#5f6f7c")
                else: m.panel("glass", w, uc - ww / 2 + .05, wv + .05, ww - .1, wh - .1, .02, "#5f6f7c")
        for si, (a0, a1, cu) in enumerate(sections): entrance(m, w, cu, g, lod, "panel", rng(bid, "ent", k, si))
        return
    _wall_zones(m, C, w, openings, color)
    _base(m, C, w, cuts)
    # ---- panel joints: horizontal every floor, vertical every bay (thin dark ribbons)
    cus = [cu for _, _, cu in sections]
    for f in range(nfl):
        m.panel("flat", w, 0, g + f * st - (0 if f else JOINT_W), L, JOINT_W, JOINT_N, C["joint"])
    for kb in range(1, n):
        if any(abs(kb * s - cu) < .65 for cu in cus): continue
        m.panel("flat", w, kb * s - JOINT_W / 2, g, JOINT_W, w.H - g, JOINT_N, C["joint"])
    # ---- renovated blocks: a clean accent strip over every staircase section
    if C["renovated"]:
        for si, (a0, a1, cu) in enumerate(sections):
            kc = core[si]; sw = w.sub(kc * s, (kc + 1) * s, w.z0 + g, w.z1, STRIP_N)
            m.wall("plaster", sw, [Opening(s / 2 - STAIR_W / 2, f * st + .7, STAIR_W, STAIR_H, 0) for f in range(1, nfl)], color=C["accent"])
    # ---- what stands in the openings
    for kind, uc, fv, wv, ww, wh, span, glass, pcol, poi in jobs:
        if kind == "shop":
            shopfront(m, w, uc - ww / 2 + .15, uc + ww / 2 - .15, fv, wh, lod, rng(bid, "shop", k, int(uc)), poi.get("name"), poi.get("kind")); continue
        base = PATCH_N if pcol else 0
        if pcol:                                          # this flat's bay wrapped in its own insulation board
            pu0, pu1 = uc - span / 2, uc + span / 2       # full bay, joint to joint, like real boards
            sv = min(fv + .02, w.H - .3)
            if f == 0: sv = max(sv, _p_top(C, w) + .02)   # boards on the first storey start above the plinth
            sw = w.sub(pu0, pu1, w.z0 + sv, min(w.z1, w.z0 + fv + st - .02), PATCH_N)
            ov, owh = (ww + .2, wh + .12) if kind == "win" else (span - .1, 2.5)
            m.wall("plaster", sw, [Opening(uc - ov / 2 - pu0, wv - .06 - sv, ov, owh, 0)] if kind == "win"
                   else [Opening(uc - ov / 2 - pu0, 0, ov, owh, 0)], color=pcol)
        if kind == "win": _win(m, w, uc - ww / 2, wv, ww, wh, C["fr"], glass, base)
        elif kind == "balc": _balc(m, w, uc, fv, span, BAL_D, C, pcol)
        elif kind == "loggia": _loggia(m, w, uc, fv, span, C, pcol)
    # ---- small extras: AC units, satellites, downpipes, basement vents
    if C["extras"]:
        for f in range(1, nfl):
            for kb in range(n):
                if pat.get(kb) != "win": continue
                rr = rng(bid, "ac", k, kb, f)
                if rr.random() < .12: ac_unit(m, w, (kb + .5) * s - .4, g + f * st + .3, rr)
                elif rr.random() < .06: satellite(m, w, (kb + .5) * s + WIN_W / 2 + .15, g + f * st + 1.2, rr)
        for si, (a0, a1, cu) in enumerate(sections):
            kb = round(cu / s)
            if 1 <= kb <= n - 1 and abs(kb * s - cu) >= .65: downpipe(m, w, kb * s, .1, w.H - .4)
            if g > .5: m.panel("flat", w, cu - .3, g * .5 - .16, .6, .32, .035, "#3a3733")
    # ---- entrances, and where the lift house goes on the roof
    for si, (a0, a1, cu) in enumerate(sections):
        entrance(m, w, cu, g, lod, "panel", rng(bid, "ent", k, si))
        p = w.at(cu, 0, -1.55); C["lift"].append((p[0], p[1], w.angle, w.z1))


def _win(m, w, u, v, ww, wh, fr, glass, base=0):
    """Recessed window: glass 12 cm in, flat frame 2 cm out of the (patch) surface."""
    m.panel("glass", w, u + .05, v + .05, ww - .1, wh - .1, base - .12, glass)
    f, nn = .07, base + .02
    m.panel("pvc", w, u, v, ww, f, nn, fr)
    m.panel("pvc", w, u, v + wh - f, ww, f, nn, fr)
    m.panel("pvc", w, u, v + f, f, wh - 2 * f, nn, fr)
    m.panel("pvc", w, u + ww - f, v + f, f, wh - 2 * f, nn, fr)
    if ww > 1.8: m.panel("pvc", w, u + ww / 2 - .03, v + f, .06, wh - 2 * f, nn, fr)


def _balc(m, w, uc, vf, span, depth, C, pcol):
    """One balcony of a stack: slab + railing, open or glazed in, in the flat's colour."""
    u0, wd = uc - span / 2, span
    slab_c = pcol or "#b3afa6"
    m.block("concrete", w, u0, vf - .16, wd, .18, 0, depth, slab_c)
    if C["bal_mix"] == "glazed" or (C["bal_mix"] == "mixed" and rng(C["id"], "bz", w.p[0], round(uc, 2)).random() < .55):
        f = _mix(pcol or C["fr"], "#e9e7e0", .55); h = 2.3     # one style per stack, glazed-in: light frames
        m.panel("glass", w, u0 + .05, vf + .12, wd - .1, h - .2, depth - .05, "#98a8b2")
        m.panel("pvc", w, u0, vf + .02, wd, .1, depth, f)
        m.panel("pvc", w, u0, vf + h - .06, wd, .06, depth, f)
        m.panel("pvc", w, u0, vf + .02, .08, h, depth, f)
        m.panel("pvc", w, u0 + wd - .08, vf + .02, .08, h, depth, f)
        for t in (1, 2):                                      # aluminium mullions: three lights, not one mirror
            m.panel("pvc", w, u0 + wd * t / 3 - .025, vf + .08, .05, h - .12, depth, f)
        m.panel("pvc", w, u0 + .04, vf + 1.05, wd - .08, .05, depth, f)
    else:
        rail = _mix(slab_c, "#6f6d66", .5)
        m.panel("metal", w, u0, vf + .02, wd, .38, depth - .04, _mix(slab_c, "#8a877f", .35))  # sheet-metal apron
        m.panel("metal", w, u0, vf + .90, wd, .06, depth - .02, rail)                          # thin top rail
        for t in range(1, 5):                                                                  # slim posts, see-through
            m.panel("metal", w, u0 + wd * t / 5 - .02, vf + .38, .04, .54, depth - .03, rail)


def _loggia(m, w, uc, vf, span, C, pcol):
    """Recessed loggia: back panel, floor slab, parapet at the facade line, side walls."""
    u0, u1 = uc - span / 2, uc + span / 2
    d = w.d; d3 = (d[0], d[1], 0.0)
    m.panel("plaster", w, u0, vf, span, 2.45, -LOG_D, _shade(pcol or C["color"], .9))
    _q(m, "concrete", [w.at(u0, vf, 0), w.at(u1, vf, 0), w.at(u1, vf, -LOG_D), w.at(u0, vf, -LOG_D)], "#a5a199", [0, 0, 1])
    _q(m, "plaster", [w.at(u0, vf, 0), w.at(u0, vf + 2.45, 0), w.at(u0, vf + 2.45, -LOG_D), w.at(u0, vf, -LOG_D)], _shade(C["color"], .9), (-d3[0], -d3[1], 0.0))
    _q(m, "plaster", [w.at(u1, vf, 0), w.at(u1, vf + 2.45, 0), w.at(u1, vf + 2.45, -LOG_D), w.at(u1, vf, -LOG_D)], _shade(C["color"], .9), d3)
    m.panel("door", w, uc - span * .32, vf + .02, .82, 2.0, -LOG_D + .02, "#5a4a3c")           # the flat's door
    m.panel("glass", w, uc + span * .05, vf + SILL - .3, span * .38, 1.25, -LOG_D + .02, GLASS)  # and its window
    m.panel("pvc", w, uc + span * .05, vf + SILL + .3, span * .38, .05, -LOG_D + .03, "#ddd9d0")
    m.panel("plaster", w, u0, vf, span, 1.05, -.07, pcol or _shade(C["color"], .92))


def _roof_bits(m, C, v):
    """Lift houses over some of the staircases, a few vents and aerials."""
    rl = rng(C["id"], "lifts")
    for x, y, ang, zt in C["lift"]:
        if rl.random() < .45: continue                     # lifts were a rarity: not every stair gets a house
        m.box("plaster", (x, y, zt + LIFT_H / 2 - .05), (LIFT_W, LIFT_D, LIFT_H), ang, _shade(C["color"], .96))
        c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        w = Wall((x - c * LIFT_W / 2, y - sn * LIFT_W / 2), (x + c * LIFT_W / 2, y + sn * LIFT_W / 2), zt, zt + LIFT_H)
        m.panel("door", w, LIFT_W / 2 - .45, .05, .9, 1.9, LIFT_D / 2 + .02, "#5a4a3c")
    rr = rng(C["id"], "roofdet")
    P = v["poly"](); inner = P.buffer(-3)
    for _ in range(3 if C["extras"] else 1):
        q = inner if (not inner.is_empty and rr.random() < .7) else P
        p = q.representative_point()
        m.box("concrete", (p.x, p.y, v.z1 + .5), (.9, .7, 1.0), rr.randrange(360), "#a9a59c")
    for _ in range(4 if C["extras"] else 0):
        q = P.buffer(-2.5)
        if q.is_empty: continue
        p = q.representative_point()
        m.box("metal_dark", (p.x, p.y, v.z1 + 1.3), (.07, .07, 2.6), 0, "#4b4842")
        m.box("metal_dark", (p.x, p.y, v.z1 + 2.35), (1.3, .05, .05), rr.randrange(180), "#4b4842")