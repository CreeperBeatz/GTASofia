"""Offices and hotels: curtain-wall glass business centres, 1970-80s ribbon-window offices,
stone-clad business centres, hotels with regular windows and an entrance canopy.
Roof plant, big name sign on the top edge, entrance hall with glass doors, flags.

Params: style ("curtain" | "ribbon" | "stone" | "hotel"), sign (sign text), wall_color, wall_color2,
accent, roof_color, shops (bool), flags (bool), canopy (bool), levels, height.
"""
from ks import Wall, Opening, rng
from parts.windows import facade
from parts.roofs import flat_roof, _parapet, _shade, _stairhouse, _prep, _poly, PLASTER, DECK
from parts.clutter import ac_unit, vent
from signs import sign_uv
from shapely.geometry import Polygon, Point
import math

BAY = 1.5          # curtain-wall module, m
MULL_W = 0.10      # mullion width
SPAND = 0.85       # dark spandrel band height over each floor slab
RIB_BAY = 1.6      # ribbon-window divider spacing
RIB_H = 1.55       # ribbon glass height
SILL = 0.95        # ribbon sill height above floor
GH = 4.0           # typical ground-floor height
VOUT = 1.3         # glazed vestibule projection

CURTAIN_GLASS = ["#a7bcc6", "#b2c4cc", "#98b0bc", "#bccdd3", "#a4bac2"]
RIBBON_WALL = ["#cfc8b8", "#c9c4b8", "#d3ccb8", "#c2c0b6", "#c8bfa8", "#d8cdb4", "#bdb9ae"]
STONE = ["#c9bfa2", "#cfc6ad", "#b9b3a4", "#d3c9b0", "#c4bda9"]
HOTEL = ["#ddd3bf", "#d8cdb4", "#e0d8c6", "#cfc3a6", "#d9d2c3"]
BGF = ["#e9e7e0", "#009663", "#d62612"]            # white, green, red


def dark(hexc, f):
    h = hexc.lstrip("#"); return "#%02x%02x%02x" % tuple(int(int(h[i:i + 2], 16) * f) for i in (0, 2, 4))


def _area(ring):
    R = ring
    return abs(sum(R[i][0] * R[(i + 1) % len(R)][1] - R[(i + 1) % len(R)][0] * R[i][1] for i in range(len(R)))) / 2


class _Vol:
    """Minimal stand-in for a Building record, for b.parts volumes."""
    def __init__(self, ring, holes, z0, zg, z1, levels, edges=(), id=None):
        self.ring, self.holes, self.z0, self.zg, self.z1 = ring, holes, z0, zg, z1
        self.id = id
        self.area = _area(ring)
        self.levels = levels
        self.edges = list(edges)
        self.pois, self.entrances, self.name, self.kind = [], [], None, None
    def poly(self): return Polygon(self.ring, self.holes)
    def __contains__(self, k): return False


def _walls(ring, holes, z0, z1):
    """(edge record or None, Wall) for the outline and the courtyards; every Wall faces outwards."""
    R = ring; out = []
    for i in range(len(R)):
        out.append((i, Wall(R[i], R[(i + 1) % len(R)], z0, z1)))
    for h in holes:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h)))
        h = h if a < 0 else h[::-1]
        for i in range(len(h)):
            out.append((None, Wall(h[i], h[(i + 1) % len(h)], z0, z1)))
    return out


def _pick(b, r):
    s = (getattr(b, "kind", None) or "")
    nm = (getattr(b, "name", None) or "").lower()
    lv = b.levels or 1
    if s == "hotel" or "hotel" in nm or "хотел" in nm: return "hotel"
    if lv >= 8: return "curtain"
    if lv >= 4 and r.random() < 0.3: return "stone"
    return "ribbon"


def _win_budget(b, area):
    """Detailed window frames only when the whole building fits its triangle budget."""
    return 55 * _nwin(b) <= 26000 * area / 1500 * .8


def _nwin(b):
    lv = max(1, int(b.levels or 1))
    R = b.ring
    per = sum(math.dist(R[i], R[(i + 1) % len(R)]) for i in range(len(R)))
    return max(0, lv - 1) * max(1, round(per / 3.4))


def build(b, m, lod, r, P):
    parts = getattr(b, "parts", None)
    maxH = max([float(p.get("height") or 0) for p in parts] or [0])
    if parts and maxH + 1.5 >= float(b.height or 0):      # parts explain the eaves: build them
        st = P.get("style") or _pick(b, r)
        area = getattr(b, "area", 0) or _area(b.ring)
        tot = 0
        for p in parts:
            h = float(p.get("height") or 0) or float(b.z1 - b.zg)
            lv = p.get("levels") or max(1, round(h / 3.1))
            R = p["ring"]
            per = sum(math.dist(R[i], R[(i + 1) % len(R)]) for i in range(len(R)))
            tot += max(0, lv - 1) * max(1, round(per / 3.4))
        P2 = dict(P, style=st, whole=(getattr(b, "area", 0) or _area(b.ring)), cheap=(lod == 1))
        if 55 * tot > 26000 * area / 1500 * .8: P2["dense"] = True   # one shared style, cheap windows everywhere
        if lod == 2:                                               # far away: one flat box at the tallest part height
            _body(m, _Vol(b.ring, b.holes or [], b.z0, b.zg, b.zg + maxH, 1, id=b.id + ":far"), lod, r, P2)
            return
        minH = min([float(p.get("height") or 0) or float(b.z1 - b.zg) for p in b.parts] or [8])
        # a wing of the outline that no part covers becomes a low annex, so the footprint is covered
        try:
            from shapely.ops import unary_union
            miss = Polygon(b.ring, b.holes or []).difference(unary_union([Polygon(p["ring"], p.get("holes") or []) for p in b.parts]))
            ah = min(7.0, max(3.2, minH * .55))
            for g in ([miss] if miss.geom_type == "Polygon" else list(miss.geoms)):
                if g.is_empty or g.area < 15: continue
                _body(m, _Vol(list(g.exterior.coords)[:-1], [list(hh.coords)[:-1] for hh in g.interiors],
                              b.z0, b.zg, b.zg + ah, max(1, round(ah / 3.1)), id="%s:annex" % b.id), lod, r, P2)
        except Exception: pass
        for k, p in enumerate(b.parts):
            h = float(p.get("height") or 0) or float(b.z1 - b.zg)
            lv = p.get("levels") or max(1, round(h / 3.1))
            _body(m, _Vol(p["ring"], p.get("holes") or [], b.z0 + (p.get("min_height") or 0), b.zg,
                          b.zg + h, lv, id="%s:p%d" % (b.id, k)), lod, r, P2)
        return
    _body(m, b, lod, r, P)


def _body(m, b, lod, r, P):
    levels = max(1, int(P.get("levels") or b.levels or 1))
    zg, z0 = b.zg, b.z0
    z1 = zg + float(P.get("height") or (b.z1 - zg))
    st = P.get("style") or _pick(b, r)
    ring, holes = b.ring, (b.holes or [])
    main = _main_edge(b)
    mi = main["i"] if main else 0
    E = {e["i"]: e for e in (b.edges or [])}
    # entrance: on the edge that has one, else the main edge
    ents = [x for x in (b.entrances or []) if 0 <= (x.get("edge") or -1) < len(ring) and E.get(x["edge"], {}).get("party", 0) < .5]
    ent_edge = ents[0]["edge"] if ents else mi
    walls = _walls(ring, holes, z0, z1)
    Ls = {i: w.L for i, w in walls}
    gh = min(4.4, max(3.0, (z1 - zg) / max(1, levels) * 1.2))
    gh = max(min(gh, (z1 - zg) - .4), min(1.5, (z1 - zg) * .55))   # never above the eaves of a low building
    area = getattr(b, "area", 0) or _area(ring)
    ctx = dict(style=st, lod=lod, r=r, levels=levels, zg=zg, z1=z1, gh=gh, bid=getattr(b, "id", None),
               land=(P.get("whole") or area) < 300,               # small: entrance slab/landing at every lod
               tiny=area < 60,                                    # kiosk: facade relief matters against its tiny outline
               name=(P.get("sign") or b.name or None), main_e=main, ent_edge=ent_edge)
    ctx["uh"] = (z1 - zg - ctx["gh"]) / max(1, levels - 1) if levels > 1 else 0.0
    ctx["dense"] = P.get("dense") or not _win_budget(_Vol(ring, holes, z0, zg, z1, levels), getattr(b, "area", 0) or _area(ring))
    if st == "curtain":
        ctx["wall"] = P.get("wall_color") or dark(P.get("wall_color2") or r.choice(CURTAIN_GLASS), .8)
        ctx["glass"] = P.get("wall_color2") or r.choice(CURTAIN_GLASS)
        ctx["spand"] = dark(ctx["glass"], .72)
        ctx["frame"] = dark(ctx["glass"], .66)          # silver mullions, not black ones (photo 019)
    elif st == "ribbon":
        ctx["wall"] = P.get("wall_color") or r.choice(RIBBON_WALL)
        ctx["glass"] = "#5d6c78"
        ctx["band"] = dark(ctx["wall"], .82)
    elif st == "stone":
        ctx["wall"] = P.get("wall_color") or r.choice(STONE)
        ctx["glass"] = "#5f6f7c"
        ctx["band"] = dark(ctx["wall"], .85)
    else:
        ctx["wall"] = P.get("wall_color") or r.choice(HOTEL)
        ctx["glass"] = "#5f6f7c"
        ctx["band"] = dark(ctx["wall"], .8)
    ctx.setdefault("frame", "#3c4147")
    for i, w in walls:
        e = E.get(i)
        ent_u = None
        if i == ent_edge:
            at = [x.get("at") for x in ents if x.get("edge") == i]
            ent_u = min(max(at[0], 2.5), w.L - 2.5) if at and w.L > 6 else (w.L / 2 if w.L > 6 else None)
        _face(m, w, e, ctx, ent_u)
    # roof: its own rng stream, so facade details consumed at lod 0 cannot shift parapet /
    # stairhouse between the levels (they must be identical or the outline pops on approach)
    rr = rng(getattr(b, "id", None) or "vol", "roof")
    cheap = lod == 1 and P.get("cheap")                           # parts tower: flat_roof's lod-1 kit
                                                                   # (parapet sweeps + stair house) alone
                                                                   # busts the lod-1 budget, draw the cheap one
    if area < 30:                                                  # kiosk: deck + parapet, no stair house box
        rf = _Roof(b)
        m.polygon("roof_bitumen" if lod < 2 else "flat", list(ring), z1, [list(hh) for hh in holes],
                  (P.get("roof_color") or DECK) if lod < 2 else _shade(P.get("roof_color") or DECK, 1.2))
        if lod < 2: (_parapet_lite if cheap else _parapet)(m, rf.poly(), z1, .45, rr)
    elif cheap:
        _flat_roof_lite(m, _Roof(b), z1, rr, P.get("roof_color"))
    else:
        flat_roof(m, _Roof(b), z1, lod, rr, parapet=.45, color=P.get("roof_color"))
    if st in ("curtain", "stone", "hotel"): _plant(m, b, z1, lod, lite=cheap)
    # name sign on the top edge and flags on the main wall
    mw = dict((i, w) for i, w in walls).get(mi)
    if mw and mw.L > 6 and not E.get(mi, {}).get("party", 0) > .5:
        if ctx["name"] and lod < 2: _sign(m, mw, ctx, z1 - z0, r)
        if lod == 0 and (st == "hotel" or P.get("flags") or r.random() < .45): _flags(m, mw, ctx["zg"] - z0, ctx)
    return m


class _Roof:
    def __init__(self, b):
        self.ring, self.holes, self.area = b.ring, (b.holes or []), b.area
    def poly(self): return Polygon(self.ring, self.holes)
    def __contains__(self, k): return False


def _parapet_lite(m, P, z, h, r):
    """Parapet at lod 1: outer face + cap top only - same outline as the full sweep, a third of
    the triangles (the full kit costs ~1000 tris across the parts of one tower). Same rng draw as
    _parapet, so the stair house that follows lands in the same place at both lods."""
    col = r.choice(PLASTER)
    rings = [list(P.exterior.simplify(.08).coords)[:-1]]
    rings += [list(hh.simplify(.08).coords)[:-1] for hh in P.interiors]
    for ring in rings:
        if len(ring) < 3: continue
        m.sweep("plaster", [(-.15, 0.), (-.15, h)], ring, z, closed=True, color=col)
        m.sweep("metal_dark", [(-.22, h), (.22, h)], ring, z, closed=True, color="#5c5f63")


def _flat_roof_lite(m, b, z, r, color=None):
    """Flat roof at lod 1: deck, cheap parapet, stair house box - no gravel, no seam strips, no kit.
    Same rng consumption order as flat_roof's lod-1 path."""
    P = _prep(_poly(b.ring, b.holes))
    base = color or DECK
    if P is None:
        m.polygon("roof_bitumen", list(b.ring), z, [list(hh) for hh in (b.holes or [])], base)
        return
    m.polygon("roof_bitumen", list(P.exterior.coords)[:-1], z, [list(hh.coords)[:-1] for hh in P.interiors], base)
    _parapet_lite(m, P, z, .45, r)
    _stairhouse(m, P, z, r)


def _main_edge(b):
    E = b.edges or []
    free = [e for e in E if e["party"] < .5] or E
    return max(free, key=lambda e: e["len"] * (2.2 if e.get("road_dist", 99) < 20 else 1.4 if "road_dist" in e else 1)) if free else None


def _face(m, w, e, ctx, ent_u):
    st, lod = ctx["style"], ctx["lod"]
    party = e is not None and e["party"] > .5
    if w.L < 1.2:
        m.wall("flat" if lod == 2 else ("plaster" if st in ("ribbon", "hotel") else "stone"), w, color=ctx["wall"]); return
    if party:
        m.wall("flat" if lod == 2 else "plaster", w, color="#a29e96" if st == "curtain" else dark(ctx["wall"], .9)); return
    if st == "curtain": _curtain(m, w, ctx, ent_u)
    elif st == "ribbon": _ribbon(m, w, ctx, ent_u)
    elif st == "stone": _grid(m, w, ctx, ent_u, "stone", False)
    else: _grid(m, w, ctx, ent_u, "plaster", True)


def _curtain(m, w, ctx, ent_u):
    lod, levels, r = ctx["lod"], ctx["levels"], ctx["r"]
    vg = ctx["zg"] - w.z0
    gh, uh = ctx["gh"], ctx["uh"]
    if lod == 2:
        m.wall("flat", w, color=ctx["glass"]); return
    ops = []
    # cut the opening only where the hall glass closes it: lod 0 always, lod 1 only on small
    # buildings - a big tower's hall stays near-only and an unclosed hole would show through
    if ent_u is not None and ent_u + 2.8 < w.L and (lod == 0 or ctx.get("land")):
        ops.append(Opening(ent_u - 2.6, vg, 5.2, min(3.2, gh - .5), 1.0))   # real 1 m reveal, hall glass sits at its back
    m.wall("glass_curtain", w, ops, color=ctx["glass"])
    if lod:
        stp = 2 if levels > 12 else 1                    # tall towers: merge two floors per stripe
        for f in range(1, levels, stp):                  # keep the glass / spandrel stripes, tone drifts per floor
            sp = dark(ctx["glass"], .64 + .1 * ((f + int(w.L)) % 3) / 2)
            m.panel("glass_curtain", w, .3, vg + gh + (f - 1) * uh, w.L - .6, SPAND * stp, .03, sp)
        m.panel("glass_curtain", w, .3, vg, w.L - .6, min(gh - .7, 3.4), .03, dark(ctx["glass"], .7))
        # the entrance canopy + landing are chunky enough to pop out of the outline on small
        # buildings: draw the whole hall at lod 1 too (~70 tris - its glass also closes the
        # wall opening), only the door leaves stay near-only
        if ent_u is not None and ent_u + 2.8 < w.L and ctx.get("land"): _hall(m, w, ent_u, vg, gh, ctx)
        return
    n = max(1, int(w.L // BAY))
    for k in range(n):                                   # mullion grid
        u = (k + .5) * w.L / n
        m.block("metal_dark", w, u - MULL_W / 2, vg - .25, MULL_W, (ctx["z1"] - w.z0) - (vg - .25), 0, .10, ctx["frame"])
    for f in range(1, levels):                           # spandrels over the slabs, tone drifts per floor
        sp = dark(ctx["glass"], .64 + .1 * ((f + int(w.L)) % 3) / 2)
        m.panel("glass_curtain", w, 0, vg + gh + (f - 1) * uh - .35, w.L, SPAND + .35, .03, sp)
    m.panel("glass_curtain", w, 0, vg, w.L, min(gh - .7, 3.4), .03, dark(ctx["glass"], .75))   # darker ground floor
    m.panel("flat", w, 0, vg + min(gh - .7, 3.4), w.L, .7, .05, ctx["frame"])                 # ground fascia
    m.panel("flat", w, 0, ctx["z1"] - w.z0 - .45, w.L, .45, .05, ctx["frame"])                # top fascia
    if ent_u is not None and ent_u + 2.8 < w.L: _hall(m, w, ent_u, vg, gh, ctx)


def _ribbon(m, w, ctx, ent_u):
    lod, levels = ctx["lod"], ctx["levels"]
    r = ctx["r"]
    vg = ctx["zg"] - w.z0
    gh, uh = ctx["gh"], ctx["uh"]
    if lod == 2:
        m.wall("flat", w, color=ctx["wall"]); return
    m.wall("plaster", w, color=ctx["wall"])
    # ground floor: glass band with piers
    m.panel("glass", w, .4, vg + .15, w.L - .8, gh - 1.0, .03, ctx["glass"])
    nb = max(1, round(w.L / 3.2))
    if lod == 0 or ctx.get("tiny"):                               # kiosk: the piers / band are its whole outline
        for k in range(nb + 1):
            u = k * w.L / nb
            m.panel("plaster", w, min(max(u - .45, 0), w.L - .9), vg, .9, gh - .35, .06, ctx["wall"])
        m.panel("concrete", w, 0, vg + gh - .35, w.L, .35, .06, "#a9a59c")
    stp = (3 if levels > 18 else 2 if levels > 4 else 1) if lod else 1   # distance: merge floors into strips
    for f in range(1, levels, stp):
        zf = vg + gh + (f - 1) * uh
        v0 = zf + SILL * .6
        vh = min(RIB_H * stp, uh * stp - SILL * .6 - .45)
        m.panel("glass", w, .35, v0, w.L - .7, vh, .03, ctx["glass"])
        if lod == 0:
            nd = max(1, int((w.L - .7) // RIB_BAY))
            for k in range(nd + 1):
                u = .35 + k * (w.L - .7) / nd
                m.panel("concrete", w, min(max(u - .06, .3), w.L - .42), v0 - .06, .12, vh + .12, .06, "#a19d94")
            ra = rng(ctx.get("bid"), "ac", round(w.L * 7))        # own stream: lod 1 draws no AC units
            for k in range(nb):                                                  # a few AC units
                if ra.random() < .08: ac_unit(m, w, (k + .5) * w.L / nb - .4, v0 + .1, ra)
        if stp == 1 or lod == 0:
            m.panel("concrete", w, 0, zf + uh * stp - .3, w.L, .3, .05, "#b3afa6")   # floor-line band
    if ent_u is not None: _hall(m, w, ent_u, vg, gh, ctx)


def _grid(m, w, ctx, ent_u, mat, hotel):
    """Regular punched-window grid: stone business centre or hotel."""
    lod, levels, r = ctx["lod"], ctx["levels"], ctx["r"]
    vg = ctx["zg"] - w.z0
    gh, uh = ctx["gh"], ctx["uh"]
    if lod == 2:
        m.wall("flat", w, color=ctx["wall"]); return
    bays = max(1, round(w.L / 3.4))
    ww, wh = 1.8, 1.75 if hotel else 2.0
    if lod == 1:
        m.wall(mat, w, color=ctx["wall"])
        stp = 2 if levels > 12 else 1                    # tall towers: merge two floors per strip
        for f in range(1, levels, stp):                                              # one glass strip per floor
            m.panel("glass", w, .4, vg + gh + (f - 1) * uh + .8, w.L - .8, min(1.8 * stp, uh * stp - .9), .03, ctx["glass"])
    elif levels > 1 and (levels - 1) * bays <= 90 and not ctx.get("dense"):
        # per-wall seed: lod-0-only rng use inside facade() must not re-roll the next wall's style
        fs = "white" if hotel else rng(ctx.get("bid"), "frame", round(w.L * 7)).choice(["white", "brown"])
        facade(m, w, lod, r, mat, ctx["wall"], levels - 1, bays, uh, gh,
               ww=ww, wh=wh, sillh=.95, style=fs)
    elif levels > 1:
        m.wall(mat, w, color=ctx["wall"])
        for f in range(1, levels):                                               # big buildings: flat glass, no part frames
            v = vg + gh + (f - 1) * uh + .95
            for k in range(bays):
                u = (k + .5) * w.L / bays - ww / 2
                if u < .3 or u + ww > w.L - .3: continue
                m.panel("pvc", w, u - .08, v - .08, ww + .16, wh + .16, .02, "#e5e2da")
                m.panel("glass", w, u, v, ww, wh, .045, ctx["glass"])
                m.panel("metal", w, u - .06, v - .12, ww + .12, .05, .02, "#b9b6ae")
    else:
        m.wall(mat, w, color=ctx["wall"])                                        # single storey: the wall itself, not floating panels
    # ground floor
    if lod == 0:
        m.panel(mat, w, 0, vg, w.L, gh - .3, .03, dark(ctx["wall"], .92))
        m.panel("concrete", w, 0, vg + gh - .3, w.L, .3, .06, "#b3afa6")
    if lod:
        m.panel("flat", w, .4, vg + .4, w.L - .8, min(2.8, gh - .9), .02, dark(ctx["wall"], .5))   # dark recess behind the shopfront
        m.panel("glass", w, .5, vg + .5, w.L - 1.0, min(2.6, gh - 1.2), .05, ctx["glass"])
        nbg = max(2, round(w.L / 3.0))
        for k in range(1, nbg):                                               # mullions break the band into panes
            m.panel("metal", w, k * w.L / nbg - .05, vg + .5, .1, min(2.6, gh - 1.2), .07, "#8f8b83")
    else:
        nb = max(1, round(w.L / 3.4))
        for k in range(nb):
            u = (k + .5) * w.L / nb
            if abs(u - (ent_u if ent_u is not None else -9)) < 2.6: continue
            m.panel("flat", w, u - 1.0, vg + .5, 2.0, min(2.6, gh - 1.1), .05, dark(ctx["wall"], .5))   # recess shadow
            m.panel("glass", w, u - .9, vg + .6, 1.8, min(2.4, gh - 1.3), .07, ctx["glass"])
        m.panel("glass", w, 0, vg + gh - 1.0, w.L, .55, .05, dark(ctx["glass"], 1.25))    # clerestory line
    if hotel:
        m.panel("plaster", w, 0, ctx["z1"] - w.z0 - .5, w.L, .5, .08, "#e6e1d5")          # cornice
    elif lod == 0:
        for f in range(1, levels):                                                         # string courses
            m.panel("concrete", w, 0, vg + gh + (f - 1) * uh - .12, w.L, .24, .06, "#c9c4b8")
    if ent_u is not None: _hall(m, w, ent_u, vg, gh, ctx, hotel=hotel)


def _hall(m, w, u, vg, gh, ctx, hotel=False):
    """Entrance hall with glass doors: recessed for curtain wall, glazed vestibule for the rest.
    ctx['land'] (small buildings): the slab and landing are drawn at every lod, there the
    projection is big against the footprint and the outline would pop. Big buildings: lod 0 only,
    the sliver is noise in the outline and lod 1 has no triangles to spare."""
    lod = ctx["lod"]
    wide = 6.4 if hotel else 5.0
    hh = min(3.1, gh - .6)
    dh = min(2.3, hh - .25)                                          # door leaves under the hall glass
    land = ctx.get("land") or lod == 0
    if lod == 2: return
    if ctx["style"] == "curtain":
        d = 1.0
        m.panel("glass", w, u - wide / 2, vg, wide, hh, -d, "#46525b")
        m.block("metal_dark", w, u - wide / 2 - .12, vg, .12, hh, -d, 0, ctx["frame"])
        m.block("metal_dark", w, u + wide / 2, vg, .12, hh, -d, 0, ctx["frame"])
        m.block("metal_dark", w, u - wide / 2, vg + hh - .1, wide, .1, -d, 0, ctx["frame"])
        if lod == 0:
            for u0 in (u - 1.0, u + .05):                                # two glass door leaves, near only
                m.panel("glass", w, u0, vg + .05, .95, dh, -d + .03, "#39434b")
                m.block("metal_dark", w, u0 - .03, vg, .06, dh + .12, -d, -d + .09, ctx["frame"])
            m.block("metal_dark", w, u - 1.03, vg + dh + .05, 2.06, .08, -d, -d + .09, ctx["frame"])
        m.block("concrete", w, u - wide / 2 - .8, vg + hh + .1, wide + 1.6, .16, 0, 2.2, "#b5b1a8")   # canopy
        for s in (-1, 1):                                               # two slim posts carry the canopy
            m.block("metal_dark", w, u + s * (wide / 2 + .45) - .06, vg, .12, hh + .1, 1.95, 2.09, ctx["frame"])
        pd = .5
    else:
        p = VOUT
        wide = min(wide, 4.4)                                             # a shopfront, not a blue monolith
        m.panel("glass", w, u - wide / 2, vg, wide, hh, p, "#5c6a75")
        if lod == 0:
            for u0 in (u - 1.0, u + .05):
                m.panel("glass", w, u0, vg + .05, .95, dh, p + .03, "#39434b")
                m.block("metal_dark", w, u0 - .03, vg, .06, dh + .12, p - .02, p + .09, ctx["frame"])
            m.block("metal_dark", w, u - 1.03, vg + dh + .05, 2.06, .08, p - .02, p + .09, ctx["frame"])
        for s in (-1, 1):                                                # glass sides, both windings
            a, b = w.at(u + s * wide / 2, vg, 0), w.at(u + s * wide / 2, vg + hh, 0)
            c, d = w.at(u + s * wide / 2, vg + hh, p), w.at(u + s * wide / 2, vg, p)
            m.quad("glass", a, b, c, d, color="#5c6a75"); m.quad("glass", d, c, b, a, color="#5c6a75")
            if lod == 0:                                                 # steel posts at the front corners carry the slab
                m.tube("metal", [w.at(u + s * (wide / 2 - .1), vg - .1, p - .08), w.at(u + s * (wide / 2 - .1), vg + hh, p - .08)], .07)
        if land:
            m.block("concrete", w, u - wide / 2 - .15, vg + hh, wide + .3, .16, 0, p + .15, "#b5b1a8")    # slab
        pd = p + .3
    if land:
        m.block("concrete", w, u - wide / 2 - .4, vg - .13, wide + .8, .13, 0, pd, "#aaa69d")          # landing


def _sign(m, w, ctx, vtop, r):
    """Big name sign on the top edge, material 'sign' (atlas cells are 4:1). Same size at every lod."""
    text = str(ctx["name"])
    hs = 1.6
    ws = min(w.L - 1.5, max(3.2, hs * 4))
    u0 = (w.L - ws) / 2
    v0 = vtop + .12
    m.block("flat", w, u0 - .1, v0 - .08, ws + .2, hs + .16, -.06, .34, "#e8e6e0")
    m.quad("sign", w.at(u0 + .06, v0 + .06, .35), w.at(u0 + ws - .06, v0 + .06, .35),
           w.at(u0 + ws - .06, v0 + hs - .06, .35), w.at(u0 + .06, v0 + hs - .06, .35),
           uv=sign_uv(text))
    if ctx["lod"] == 0:                                             # supports hide inside the sign block: no outline effect
        for u in (u0 + ws * .2, u0 + ws * .8):
            m.block("metal_dark", w, u - .05, vtop - .3, .1, .45, .1, .3, ctx.get("frame", "#3c4147"))


def _flags(m, w, vg, ctx):
    n = 2 if ctx["style"] == "hotel" else 1
    top = ctx["z1"] - w.z0                                         # pole stays below the eaves at every lod
    if top - vg < 3.4: return
    ph = min(5.8, top - vg - .45)
    for k in range(n):
        u = w.L / 2 + (-1 if k == 0 else 1) * (3.6 if n == 2 else 0)
        if u < 1 or u > w.L - 1: continue
        nb = 1.1                                       # pole stands clear of the wall, on two brackets
        m.tube("metal", [w.at(u, vg, nb), w.at(u, vg + ph, nb)], .05)
        for v in (vg + .15, vg + ph - .35):           # brackets anchoring the pole to the facade
            m.block("metal_dark", w, u - .045, v - .045, .09, .09, 0, nb + .05, ctx.get("frame", "#3c4147"))
        for i, col in enumerate(BGF):                  # white / green / red, hanging just in front of the pole
            vt = vg + ph - .2 - i * .32
            a, b = w.at(u - .7, vt, nb + .04), w.at(u - .7, vt - .32, nb + .04)
            e, f = w.at(u + .7, vt - .32, nb + .04), w.at(u + .7, vt, nb + .04)
            m.quad("fabric", a, b, e, f, color=col)


def _plant(m, b, z1, lod, lite=False):
    """Roof plant: metal boxes and vents set back from the parapet. Lod 1 keeps the boxes on
    parts towers (their roofs are the cheap lite kind anyway): there the boxes are the roofline
    the outline metric sees. Every box and vent draws from its own seeded stream, so nothing
    consumed elsewhere (facade details, lod-gated parts) can shift the plant between levels."""
    if lod == 2 or (lod and not lite): return
    q = b.poly().buffer(-3.5)
    if q.is_empty or q.area < 6: return
    x0, y0, x1, y1 = q.bounds
    pts = []
    for t in range(24):
        pt = Point(x0 + (x1 - x0) * ((t * .37 + .13) % 1), y0 + (y1 - y0) * ((t * .61 + .29) % 1))
        if not q.contains(pt) or any(abs(pt.x - a.x) + abs(pt.y - a.y) < 8 for a in pts): continue
        pts.append(pt)
        if len(pts) == 3: break
    if not pts: pts = [q.representative_point()]
    bid = getattr(b, "id", None) or "vol"
    for i, p in enumerate(pts):
        m.box("roof_metal", (p.x, p.y, z1 + 1.05), (3.6, 2.3, 2.1), rng(bid, "plant", i).uniform(0, 180), "#9aa0a4")
        m.box("metal_dark", (p.x, p.y, z1 + 2.16), (3.8, 2.5, .12), 0, "#7e8489")
        vent(m, p.x + 2.6, p.y - 1.2, z1, rng(bid, "vent", i), lod)


def demo(m):
    """Side-by-side sample of the four styles, for eyeballing."""
    from ks import Mesh
    specs = [("curtain", 10), ("ribbon", 6), ("stone", 5), ("hotel", 6)]
    for i, (st, lv) in enumerate(specs):
        ring = [(i * 40, 0), (i * 40 + 24, 0), (i * 40 + 24, 15), (i * 40, 15)]
        b = _Vol(ring, [], -0.3, 0, lv * 3.1, lv)
        b.name = ["UNION BUSINESS CENTER", "СТОПИАНСК", "ЦЕНТЪР", "ХОТЕЛ СОФИЯ"][i]
        _body(m, b, 0, rng("office-demo", st), {"style": st})