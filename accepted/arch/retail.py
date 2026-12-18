"""Shops, markets, kiosks, supermarkets, restaurants, malls.

Low boxes with big fascia signs, glazed shopfronts along every street side,
glass entrances, loading docks, trolley shelters, terraces, kiosks and
multi-volume complexes (b.parts built at their own heights).

Params: wall_color, wall_color2, accent, roof_color, shops (bool), style,
name (tenant name for the fascia light-boxes), kind (shop=/amenity= kind for the
sign text), sign (literal sign text, wins over name)
(style: auto | kiosk | pavilion | eat | super | market | mall | block | plain)
"""
import math
from types import SimpleNamespace
import shapely
from ks import Mesh, Wall, rng
from parts.shops import shopfront
from parts.windows import facade
from parts.entrances import entrance
from parts.roofs import pitched_roof
from parts.clutter import ac_unit, downpipe
import style as ST

# ---- colours: muted plaster for walls, saturated only on signs/fascias ----
WALL = ["#d9d2c0", "#cbc9bc", "#c3c9c2", "#d6c8ad", "#c8bfae", "#bfc6cb", "#d3d6cd", "#c9c2b4", "#ded5c2",
        "#6e7071", "#5d6063"]   # some rows are dark fibre-cement cladding (underpass shops, wikimedia)
SUPWALL = ["#d8d5cb", "#ccd2cc", "#c7ccd1", "#d9cfba", "#cfd3cd"]          # supermarket boxes: light, dusty
ALU = ["#b4b7b5", "#adb1b2", "#bcbfb9"]                                    # kiosk aluminium cladding
FASS = ["#8a3d32", "#31588c", "#3c6e46", "#b08a2e", "#5b6770", "#8a4a3a", "#466e77"]   # sign/fascia colours
SIGN = {"shop=chemist": "#2e7d4f", "amenity=pharmacy": "#2e7d4f", "amenity=cafe": "#8a4a3a",
        "amenity=restaurant": "#8a4a3a", "amenity=fast_food": "#b0562e", "shop=bakery": "#b0562e",
        "shop=pastry": "#b0562e", "shop=confectionery": "#a63d5e", "shop=alcohol": "#7c3f62",
        "shop=electronics": "#2f5f9a", "shop=telecommunication": "#2f5f9a", "amenity=bar": "#5b6770",
        "shop=butcher": "#a63d32", "shop=greengrocer": "#3c6e46", "shop=florist": "#3c6e46",
        "shop=optician": "#466e77", "amenity=car_repair": "#5b6770", "shop=toys": "#b0562e"}
GLASS = "#6f7f88"
MULL = "#3a3e42"
ROOF = "#8b8a86"
ROOFS = ["#8b8a86", "#7e8083", "#98948c", "#93999d", "#87847c"]     # dusty roof membranes: aerials should not all read the same grey
FASS_BRIGHT = ["#a8483a", "#2e6db4", "#3c8f4e", "#d09030", "#b8452e"]   # saturated fascia colours, only used against dark walls
KFASS = ["#c23b2e", "#2e6db4", "#2f8f4e", "#d06a2c", "#b03a56", "#e0a02c"]   # kiosk light-boxes: bright, like the photo
CLAD = ["#b9b4a6", "#a9a79c", "#b5aca0", "#9fa39c", "#c2bcae", "#ada89e"]    # dusty cladding for pavilion upper floors
# OSM/register kind -> the atlas kind, so a restaurant never wears a barber's light-box
EATK = {"restaurant": "amenity=restaurant", "cafe": "amenity=cafe", "fast_food": "amenity=fast_food",
        "bar": "amenity=bar", "pub": "amenity=pub", "biergarten": "amenity=pub",
        "ice_cream": "amenity=cafe", "internet_cafe": "amenity=cafe", "food_court": "amenity=fast_food"}


def _lum(c):
    """Relative luminance of a #rrggbb colour."""
    try:
        c = str(c).lstrip("#"); return (.2126 * int(c[0:2], 16) + .7152 * int(c[2:4], 16) + .0722 * int(c[4:6], 16)) / 255.
    except ValueError:
        return .8


def _lvl(p):
    try: return float(p.get("level") or 0)
    except (TypeError, ValueError): return 0.0


def _pois0(b):
    return [p for p in (b.pois or []) if abs(_lvl(p)) < .5]


def _kind(b):
    """(kind, name) from the OSM tags, for buildings without mapped shopfront pois.
    Falls back to the register/OSM kind (b.kind): a restaurant building whose tags
    are empty still gets mehana/cafe sign texts, not a random barber's light-box."""
    t = b.tags or {}
    for k in ("shop", "amenity", "craft", "office"):
        if t.get(k): return f"{k}={t[k]}", b.name
    k = b.kind or ""
    if k in EATK: return EATK[k], b.name
    return None, None


def _tenant(P, b, tk, tn):
    """Sign defaults for this building: the Params override wins, then the map kind.
    P name/kind/sign document in the docstring: a cell can set the business kind or
    the literal sign text when the data has none."""
    return P.get("kind") or tk, P.get("sign") or P.get("name") or tn


def _style(b, r):
    tags = b.tags or {}; name = (b.name or "").lower()
    if tags.get("power") == "substation" or tags.get("amenity") in ("toilets", "parking"): return "plain"
    a, L = b.area or 0, b.levels or 1
    if b.kind == "kiosk" or a <= 20 and L <= 1: return "kiosk"
    if tags.get("shop") == "supermarket" or any(s in name for s in ("lidl", "fantastico", "billa", "kaufland", "terga")): return "super"
    pois = _pois0(b)
    eat = [p for p in pois if str(p.get("kind", "")).startswith(("amenity=restaurant", "amenity=cafe", "amenity=fast_food", "amenity=bar", "amenity=pub"))]
    if not eat and (tags.get("amenity") in ("restaurant", "cafe", "fast_food", "bar", "pub") or (b.kind or "") in EATK): eat = [1]
    if tags.get("shop") == "mall" or a > 2500 and len(pois) > 10: return "mall"
    if L <= 1:
        if a >= 900 or tags.get("amenity") == "marketplace": return "market"
        if eat: return "eat"
        return "pavilion"
    return "block"


def _walls(b):
    """(edge record or None, Wall) for the outline and the courtyards; every Wall faces outwards."""
    R = b.ring; E = {e["i"]: e for e in b.edges}
    for i in range(len(R)): yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)
    for h in b.holes:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h))); h = h if a < 0 else h[::-1]
        for i in range(len(h)): yield None, Wall(h[i], h[(i + 1) % len(h)], b.z0, b.z1)


def _street(e, w):
    """Edge faces a street and is long enough to treat?"""
    if not e or e["party"] > .5 or w.L < 2.5: return False
    return e.get("road") is not None or (e.get("road_dist") if e.get("road_dist") is not None else 99) < 30


def _front_walls(b):
    out = [(e, w) for e, w in _walls(b) if _street(e, w)]
    if not out:
        me = b.main_edge()
        for e, w in _walls(b):
            if e is me and e["party"] <= .5 and w.L >= 2.5: out = [(e, w)]
    return out


PIER = .5          # plaster pier left between two shopfront bays, so the glass breaks into shops
SGAP = .35         # gap between two per-shop sign light-boxes


def _fascia(m, w, v0, h, color, n=.10, mat="plastic"):
    """Plain sign band along a wall (no logos, just colour). Only for a single tenant.
    Kept well inside the wall ends: a band that runs off the corner reads as text
    cut mid-letter against the sky."""
    if h <= .05 or w.L < 1.6: return
    m.block(mat, w, .15, v0, w.L - .30, h, 0, n, color)


def _sign_col(r, kd, bright, accent=None):
    """Sign colour of one bay: the POI kind's colour when it has one, else a palette pick."""
    if accent is not None and r.random() < .35: return accent
    c = SIGN.get(kd)
    if c is not None and r.random() < .85: return c
    return r.choice(FASS_BRIGHT if bright else FASS)


def _signs_row(m, w, bays, g, v, H, r, bright, accent=None, hlo=.5, hhi=.78):
    """One sign light-box per shop bay instead of one continuous fascia strip: colour from
    the POI kind, height and the gap to the neighbour all vary, so a row of shops reads as
    many separate signs, not as painted sheet metal."""
    nb = len(bays)
    for k, (u0, u1, kd, _nm) in enumerate(bays):
        a = u0 + (SGAP if k else .12)
        b2 = u1 - (SGAP if k < nb - 1 else .12)
        if b2 - a < 1.0: continue
        h = r.uniform(hlo, hhi)
        vb = min(v + r.uniform(0, .1), H - .22 - h)
        if vb < g + 2.4: continue
        m.block("plastic", w, a, vb, b2 - a, h, .06, .17, _sign_col(r, kd, bright, accent))


def _door_leaf(m, w, u, v, r):
    """Door leaf for a shop bay too narrow for the shopfront part's own door."""
    m.panel("door", w, u, v, .92, 2.05, .05, r.choice(["#5a5f63", "#4a4e52", "#6b675f"]))
    for uu in (u - .07, u + .92):
        m.block("metal_dark", w, uu, v, .07, 2.12, 0, .1, MULL)
    m.block("metal_dark", w, u - .07, v + 2.05, 1.06, .07, 0, .1, MULL)
    m.block("metal", w, u + .76, v + .95, .05, .32, .06, .13, "#c9ccce")


def _back_side(m, w, g, r, market, party=False):
    """High window band, posted notices and vents on a wall that faces no street - party
    walls included (the panels sit ON the solid wall, no holes, so a touching neighbour
    stays untouched): a 30 m market wall otherwise reads as a flat grey sheet."""
    L, H = w.L, w.H
    if L < 3 or H < 3.4: return
    n = max(1, round(L / 3.0)); seg = L / n
    vh = r.uniform(.7, .95); v = H - 1.25 - vh
    for k in range(n):
        uw = seg - .9
        if uw < .7: continue
        u = k * seg + .45
        m.panel("glass", w, u, v, uw, vh, .03, "#5f6f7c")
        m.block("metal", w, u - .04, v - .06, uw + .08, .06, 0, .09, "#8f9294")          # sill
        if r.random() < .25:                                                             # louvered vent in the band
            m.block("metal_dark", w, u + uw * r.uniform(.15, .6), v + .12, .55, vh - .24, .04, .08, MULL)
    for k in range(r.randrange(1, 3) if market else (1 if r.random() < .4 else 0)):
        nw, nh = r.uniform(.9, 1.3), r.uniform(.6, .85)
        u = r.uniform(.5, max(.6, L - nw - .5)); vn = r.uniform(1.45, 2.1)
        m.panel("plastic", w, u, vn, nw, nh, .05, r.choice(["#e8e6df", "#d9e2e6", "#e3d9b8", "#dcd8cc"]))
        m.block("metal", w, u - .05, vn + nh + .02, nw + .1, .05, 0, .13, "#8f9294")     # rain shield over the notices
    if market:
        for k in range(r.randrange(2, 5)):
            m.block("metal", w, r.uniform(.5, max(.6, L - 1.2)), H - 1.0, .7, .4, 0, .14, "#9aa0a2")
    if r.random() < .6: downpipe(m, w, w.L - .15, 0, H - .6)
    if r.random() < (.35 if party else .5): ac_unit(m, w, r.uniform(.5, max(.6, L - 1.5)), r.uniform(g + 2.6, g + 3.6), r)


def _upper_storey(m, w, g, H, r):
    """The second floor of a two-storey shop pavilion, so it is not one unbroken
    plaster sheet: one of three treatments per wall - a row of small high windows,
    a divided muted sign band, or a dusty cladding colour over the upper wall."""
    L = w.L; v0 = g + 3.5                                     # top of the shop floor
    up = H - v0
    if L < 2.0 or up < 1.1: return
    k = r.randrange(3)
    if k == 2:                                                # cladding, with a trim at the joint
        m.panel("concrete_panel", w, .02, v0, L - .04, up - .08, .03, r.choice(CLAD))
        m.block("metal", w, .02, v0 - .06, L - .04, .06, 0, .08, "#8f9294")
        return
    if k == 1:                                                # divided sign band, never full width
        n = max(2, round(L / 3.4)); h = min(.75, up - .8)
        if h < .3: return
        v = v0 + (up - h) * .5
        for i in range(n):
            a = i * L / n + .20; b2 = (i + 1) * L / n - .20
            if b2 - a < .8: continue
            m.block("plastic", w, a, v, b2 - a, h, .04, .16, r.choice(FASS))
        return
    n = max(2, round(L / 3.2)); vh = min(1.0, up - .8)        # row of small high windows
    if vh < .5: return
    v = H - 1.30 - vh
    for i in range(n):
        uw = L / n - 1.0
        if uw < .6: continue
        u = i * L / n + .5
        m.panel("glass", w, u, v, uw, vh, .03, "#5f6f7c")
        m.block("metal", w, u - .04, v - .05, uw + .08, .05, 0, .08, "#8f9294")
        m.block("concrete", w, u - .06, v - .10, uw + .12, .05, 0, .11, "#b6b1a6")


def _shop_bays(w, pois, kind=None, name=None):
    """(u0, u1, kind, name) strips along the wall: per poi, one bay from the tags, or regular 3.2-4.5 m bays.
    A tag-only shop never gets one bay wider than ~12 m: a single 25 m bay would let the shared
    shopfront roll one giant shutter over the whole wall."""
    L = w.L; pts = sorted((p["at"], p) for p in pois if 0 <= p.get("at", -1) <= L)
    if not pts:
        if kind and L <= 12: return [(0.0, L, kind, name)]
        n = max(1, round(L / 3.8)); bays = [(k * L / n, (k + 1) * L / n, None, None) for k in range(n)]
        if kind and n > 1: bays[n // 2] = (bays[n // 2][0], bays[n // 2][1], kind, name)   # kind sign stays readable in the middle
        return bays
    bounds = [0.0] + [(a + c) / 2 for (a, _), (c, _) in zip(pts, pts[1:])] + [L]
    return [(bounds[i], bounds[i + 1], p.get("kind"), p.get("name")) for i, (_, p) in enumerate(pts)]


# The shopfront part draws its awning (1.1 m proud), granite steps, blade sign and AC unit
# at random inside the shared rng stream, which lod 1 never walks: the far model then loses
# them and the silhouette shrinks. To keep it, lod 1 runs the real shopfront once more into
# a throwaway mesh with its own per-bay seed - the same choices lod 0 made - and copies only
# the triangles standing proud of the wall: exact geometry, exact colours, ~10-70 tris per
# bay. Thresholds in metres of wall normal: metal/sign > .5 is the blade sign alone (frames
# and rails stay under .27), plastic > .35 the AC unit alone (the fascia reaches .26);
# fabric and concrete inside a shopfront are always awning and steps.
# PROUD_AREA: only small shops get the copies. The buildings that lost their silhouette were
# 20-70 m2 kiosks where one awning is a big share of the outline; on a 1000 m2 mall the far
# model keeps its outline anyway and the copies would blow the lod1 triangle budget.
PROUD = {"fabric": .0, "concrete": .0, "metal": .5, "sign": .5, "plastic": .35}
PROUD_AREA = 200.


def _shop_proud(m, w, u0, u1, v0, h, rs, name, kind):
    q = Mesh()
    shopfront(q, w, u0, u1, v0, h, 0, rs, name, kind)
    o, n = w.p, w.n
    for mat, lim in PROUD.items():
        for P, N, U, C in q.b.get(mat, ()):
            T = P.reshape(-1, 3, 3); k = ((T[:, :, :2] - o) @ n).max(1) > lim
            if k.any():
                m.tri(mat, T[k].reshape(-1, 3), U.reshape(-1, 3, 2)[k].reshape(-1, 2),
                      C.reshape(-1, 3, 3)[k].reshape(-1, 3), N.reshape(-1, 3, 3)[k].reshape(-1, 3))


def _shops(m, w, lod, r, pois, g, H, front, shops=True, kind=None, name=None, fas=True,
           bright=False, accent=None, b=None, dkind=None, dname=None):
    """Ground floor: one glazed shopfront per bay with the plaster pier left between
    (glass never runs bay into bay), a sign light-box per bay above the boards instead
    of one strip the length of the wall. Walls with no street in front and no mapped
    shop keep their plaster (and get the high windows of _back_side): a fascia on a
    windowless blank wall end reads as text cut mid-letter against the sky.
    Returns the bays [(u0, u1, kind, name)] built."""
    bays = _shop_bays(w, pois, kind, name)
    built = []
    wk = None if b is None else (b.id, round(float(w.p[0]), 3), round(float(w.p[1]), 3))
    if shops and (front or pois):
        nb = len(bays)
        for k, (u0, u1, kd, nm) in enumerate(bays):
            if u1 - u0 < 1.2: continue
            kd = kd or dkind; nm = nm or dname
            a = u0 + (PIER * .5 if k else .12)                  # the 0.5 m pier between two
            c = u1 - (PIER * .5 if k < nb - 1 else .12)         # shops stays plaster
            h = min(3.3, H - g - (.95 if front else .35))
            if c - a >= 1.2 and h > 1.8:
                rs = rng(*wk, k) if wk else r                   # per-bay seed: lod1's probe below sees the same choices
                shopfront(m, w, a, c, g, h, lod, rs, nm, kd)
                if lod == 1 and wk and (b.area or 0) <= PROUD_AREA: _shop_proud(m, w, a, c, g, h, rs, nm, kd)
                built.append((u0, u1, kd, nm))
            elif c - a >= 1.0 and h > 2.3:
                _door_leaf(m, w, (a + c) / 2 - .46, g, r)       # slot too narrow for glass: a door
                built.append((u0, u1, kd, nm))
    if front and fas and H - g > 2.2:
        if len(built) > 1:
            _signs_row(m, w, built, g, g + min(3.3, H - g - .95) - .06, H, r, bright, accent)
        elif built:
            kd = built[0][2]
            col = SIGN.get(kd) if kd in SIGN else (accent or r.choice(FASS))
            v0 = min(g + 3.45, H - 1.0)
            _fascia(m, w, v0, min(.55, H - v0 - .06), col)      # single tenant: a narrow band, not a storey of colour
    return built


def _glass_band(m, w, v0, h, lod, mull=2.8, n=.04, glass=GLASS):
    """Curtain of shop glass with dark mullions on a wall."""
    if h <= .1 or w.L < 1: return
    m.panel("flat" if lod == 2 else "glass_shop", w, .15, v0, w.L - .3, h, n, glass)
    if lod: return
    k = max(1, round(w.L / mull))
    for i in range(k + 1):
        u = min(max(w.L * i / k, .1), w.L - .25)
        m.block("metal_dark", w, u - .05, v0 - .05, .1, h + .1, 0, n + .03, MULL)
    m.block("metal_dark", w, .1, v0 - .06, w.L - .2, .08, 0, n + .03, MULL)


def _steps(m, w, g, lod, wd=2.4, col="#b5b1a8"):
    """Steps from the pavement up to a raised ground floor."""
    if lod == 2 or g <= .12 or w.L < 2: return
    nst = 2
    for k in range(nst):
        v = k * g / nst
        m.block("concrete", w, w.L / 2 - wd / 2 - .2 * (nst - k), v, wd + .4 * (nst - k), g / nst + .01, 0, .35 + .4 * k, col)


def _roofkit(m, ring, holes, z, lod, color, parapet=.5, hvac=0, r=None, skylight=0):
    """Flat roof for an arbitrary ring: membrane, parapet, AC boxes, skylight strips."""
    color = color or (r.choice(ROOFS) if r else ROOF)
    m.polygon("flat" if lod == 2 else "roof_bitumen", ring, z, holes, color)
    if lod == 2: return
    P = shapely.Polygon(ring, holes); q = P.buffer(-.25)
    if lod:                                                        # cheap parapet: one band on the outline
        if q.area > 4: m.prism("concrete", ring, z, z + parapet, top=False, color="#b9b5ac")
    else:
        if not q.is_empty and q.area > 4:
            g = P.difference(q)
            m.shape("concrete", g, z + parapet, "#b9b5ac")
            for k in ([g] if g.geom_type == "Polygon" else g.geoms):
                m.prism("concrete", list(k.exterior.coords)[:-1], z, z + parapet, [list(h.coords)[:-1] for h in k.interiors], top=False, color="#b9b5ac")
    if r and (hvac or skylight):                                   # AC boxes and skylights at lod0 and lod1: they stand on the skyline
        x0, y0, x1, y1 = P.bounds
        for i in range(hvac):
            x = r.uniform(x0 + .15 * (x1 - x0), x1 - .15 * (x1 - x0)); y = r.uniform(y0 + .15 * (y1 - y0), y1 - .15 * (y1 - y0))
            m.box("plastic", (x, y, z + .7), (r.uniform(1.6, 2.6), r.uniform(1.2, 1.8), 1.4), r.uniform(0, 90), "#c9c7c0")
        for i in range(skylight):
            x = r.uniform(x0 + .2 * (x1 - x0), x1 - .2 * (x1 - x0)); y = r.uniform(y0 + .2 * (y1 - y0), y1 - .2 * (y1 - y0))
            m.box("glass", (x, y, z + .13), (r.uniform(3, 6), r.uniform(1.2, 2), .25), r.uniform(0, 90), "#8b98a0")


def _simple(b, m, lod, r, wallc):
    """lod2: one flat prism, same colour as lod0 walls."""
    m.prism("flat", b.ring, b.z0, b.z1, top=True, color=wallc)


# ---- the styles ----

def _kiosk(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1; H = z1 - z0; g = zg - z0
    wallc = P.get("wall_color") or r.choice(ALU); col = P.get("accent") or r.choice(KFASS)
    ring2 = list(shapely.Polygon(b.ring).buffer(.18, join_style=2).exterior.coords)[:-1]
    if lod == 2:
        m.prism("flat", ring2, z0, z1 + .08, color=wallc); return
    door = None
    for e, w in _walls(b):
        if e and (door is None or (e.get("road_dist") if e.get("road_dist") is not None else 99) < (door[0].get("road_dist") if door[0].get("road_dist") is not None else 99)): door = (e, w)
    m.prism("metal", b.ring, z0, z1, top=False, color=wallc)
    m.prism("metal" if lod == 0 else "flat", ring2, z1 - .10, z1 + .08, top=True, color="#9fa3a3")
    for e, w in _walls(b):
        if w.L < 1.2: continue
        isdoor = door is not None and e is door[0]
        m.panel("plastic", w, .05, g + .02, w.L - .1, .68, .05, "#8f9294")            # plinth
        if isdoor:
            m.panel("glass_shop", w, w.L / 2 - .5, g + .1, 1.0, 2.05, .06, GLASS)
            m.block("metal_dark", w, w.L / 2 - .58, g + .05, .08, 2.15, 0, .09, MULL)
            m.block("metal_dark", w, w.L / 2 + .5, g + .05, .08, 2.15, 0, .09, MULL)
        else:
            _glass_band(m, w, g + .7, min(1.55, H - g - 1.15), lod, mull=1.4, n=.05)
            if lod == 0:                                                               # poster stickers
                for i in range(r.randrange(2, 4)):
                    u = r.uniform(.3, max(.4, w.L - 1.1)); v = g + r.uniform(.8, 1.55)
                    m.panel("plastic", w, u, v, r.uniform(.45, .8), r.uniform(.5, .72), .07, r.choice(["#e8e6df", "#e3d9b8", "#d9e2e6", "#e6d9d2"]))
        _fascia(m, w, H - .5, .42, col, .07)
    if door:                                                                   # vertical colour strip / corner light-box (kept at lod1)
        e, w = door
        m.block("plastic", w, .12, g + .35, .55, min(2.3, H - g - .9), 0, .3, col)


def _pavilion(b, m, lod, r, P, market=False):
    """Single-storey shop pavilion / market row: plaster, parapet, per-shop signs, shopfronts."""
    z0, zg, z1 = b.z0, b.zg, b.z1; H = z1 - z0; g = zg - z0
    wallc = P.get("wall_color") or r.choice(WALL)
    bright = _lum(wallc) < .5
    accent = P.get("accent") or (r.choice(FASS_BRIGHT) if bright else r.choice(FASS))   # dark cladding needs a bright sign
    shops = P.get("shops", True)
    if lod == 2: _simple(b, m, lod, r, wallc); return
    mat = "plaster"
    front = {(id(e), id(w)) for e, w in _front_walls(b)}
    pois0 = _pois0(b); tk, tn = (None, None) if pois0 else _kind(b)
    for e, w in _walls(b):
        if w.L < .8: continue
        m.wall(mat, w, color=wallc)
        if e and e["party"] > .5:
            if lod == 0: _back_side(m, w, g, r, market, party=True)   # panels on the solid wall, no openings
            continue
        f = (id(e), id(w)) in front
        # market walls carry their name boards on the parapet instead: a second row
        # right above the shop boards would overlap it face-to-face
        _shops(m, w, lod, r, [p for p in pois0 if e and p.get("edge") == e["i"]], g, H, f, shops, tk, tn, fas=not market, bright=bright, accent=accent, b=b)
        if f and lod == 0 and not shops:
            bays = _shop_bays(w, [], tk, tn)
            entrance(m, w, bays[len(bays) // 2][0] + .2, g, lod, "shop", r)
            _steps(m, w, g, lod)
        if not f and lod == 0: _back_side(m, w, g, r, market)
    if market and lod == 0:
        for e, w in _front_walls(b):                                  # name boards on the parapet, one per bay
            _signs_row(m, w, _shop_bays(w, [p for p in pois0 if e and p.get("edge") == e["i"]], tk, tn),
                       g, H - 1.35, H, r, bright, accent, .8, 1.1)
    _roofkit(m, b.ring, b.holes, z1, lod, P.get("roof_color"), parapet=.45 if not market else .6, hvac=2 if b.area > 400 else 0, r=r)


def _eat(b, m, lod, r, P):
    """Restaurant/cafe/fast-food: shopfront, per-shop signs and a covered terrace on the street side."""
    z0, zg, z1 = b.z0, b.zg, b.z1; H = z1 - z0; g = zg - z0
    wallc = P.get("wall_color") or r.choice(WALL)
    bright = _lum(wallc) < .5
    accent = P.get("accent") or (r.choice(FASS_BRIGHT) if bright else r.choice(FASS))
    shops = P.get("shops", True)
    if lod == 2: _simple(b, m, lod, r, wallc); return
    front = _front_walls(b); pois0 = _pois0(b); tk, tn = (None, None) if pois0 else _kind(b)
    for e, w in _walls(b):
        if w.L < .8: continue
        m.wall("plaster", w, color=wallc)
        if e and e["party"] > .5:
            if lod == 0: _back_side(m, w, g, r, False, party=True)
            continue
        f = any(e is fe for fe, _ in front)
        bays = _shops(m, w, lod, r, [p for p in pois0 if e and p.get("edge") == e["i"]], g, H, f, shops, tk, tn, fas=False, bright=bright, accent=accent, b=b)
        if f:
            if len(bays) > 1:
                _signs_row(m, w, bays, g, g + min(3.3, H - g - .95) - .06, H, r, bright, accent, .6, .95)
            else:
                _fascia(m, w, min(H - 1.15, g + 3.35), min(1.0, H - g - .55), accent, .12)
    if lod <= 1:
        # one covered terrace on the wall closest to a road (not on every side: canopies would collide at the corners)
        vfas = min(H - 1.15, g + 3.35)                                  # fascia bottom on this wall
        cand = [ew for ew in front if ew[1].L >= 8 and H - g >= 3.0 and (ew[0].get("road_dist") if ew[0].get("road_dist") is not None else 99) >= 2.5]
        if cand:
            e, w = min(cand, key=lambda ew: (0 if ew[0].get("road") else 1, ew[0].get("road_dist") if ew[0].get("road_dist") is not None else 99))
            u0, u1 = .5, w.L - .5; zb = zg + .16
            zc = min(g + 2.75, vfas - .18)                              # canopy just under the fascia, never through it
            quad = [w.at(u0, 0, 2.3), w.at(u1, 0, 2.3), w.at(u1, 0, 0), w.at(u0, 0, 0)]
            m.prism("paving_slab", [(p[0], p[1]) for p in quad], zb - .05, zb, color="#b9b4a8")
            m.block("metal", w, u0 - .15, zc, u1 - u0 + .3, .1, 0, 2.45, "#8e9094")
            n = max(2, round((u1 - u0) / 3.5))
            for k in range(n + 1):
                x, y, _ = w.at(u0 + (u1 - u0) * k / n, 0, 2.35)
                m.tube("metal", [(x, y, z0), (x, y, z0 + zc)], .055, 6, "#77797d")
            if lod == 0:
                nt = min(3, max(1, int((u1 - u0) / 6)))
                for k in range(nt):
                    x, y, _ = w.at(u0 + (u1 - u0) * (k + .5) / nt, 0, 1.3)
                    m.revolve("plastic", [(0, 0), (.36, 0), (.36, .72), (0, .72)], (x, y, zg), 8, "#c9c5ba")
    _roofkit(m, b.ring, b.holes, z1, lod, P.get("roof_color"), parapet=.45, hvac=1 if b.area > 300 else 0, r=r)


def _super(b, m, lod, r, P, mall=False):
    """Supermarket / mall box: glass front, plain name sign, loading dock, trolley shelter."""
    z0, zg, z1 = b.z0, b.zg, b.z1; H = z1 - z0; g = zg - z0; st = b.storey
    wallc = P.get("wall_color") or r.choice(SUPWALL if not mall else WALL)
    col = P.get("accent") or r.choice(["#a63d32", "#31588c", "#3c6e46", "#b08a2e", "#c05a2e"])
    if lod == 2: _simple(b, m, lod, r, wallc); return
    mat = "concrete_panel" if lod == 0 else "flat"
    front = _front_walls(b); fe = {id(e) for e, _ in front}
    # entrance: mapped one first, else the middle of the longest street wall
    ent = None
    for p in (b.entrances or []):
        if p.get("kind") in ("main", "yes", "entrance"):
            for e, w in _walls(b):
                if e is not None and e["i"] == p.get("edge"): ent = (e, w, p.get("at") or w.L / 2)
            if ent: break
    if ent is None and front:
        e, w = max(front, key=lambda ew: ew[1].L); ent = (e, w, w.L / 2)
    for e, w in _walls(b):
        if w.L < .8: continue
        if e and e["party"] > .5:
            m.wall(mat, w, color=wallc)
            if lod == 0: _back_side(m, w, g, r, False, party=True)
            continue
        f = e is not None and id(e) in fe
        up = b.levels and b.levels > 1
        if up:
            m.wall(mat, w.sub(0, w.L, b.z0, zg + st), color=wallc)             # ground floor band
            if not f: m.wall(mat, w.sub(0, w.L, zg + st, z1), color=wallc)     # blank upper wall (no windows on the sides, as in photos)
        else:
            m.wall(mat, w, color=wallc)
        if f:
            _glass_band(m, w, g + .15, min(3.0, H - g - 1.6), lod, mull=2.9)
            _fascia(m, w, min(g + 3.3, H - 1.15), min(1.0, H - g - 3.0), col, .12)
            if ent and ent[1] is w:
                u = min(max(ent[2], 3.4), w.L - 3.4)
                m.panel("glass", w, u - 2.6, g + .1, 5.2, 2.75, .07, "#5d6d76")
                m.block("metal_dark", w, u - 2.7, g + .05, .12, 2.9, 0, .1, MULL)
                m.block("metal_dark", w, u + 2.58, g + .05, .12, 2.9, 0, .1, MULL)
                m.block("metal_dark", w, u - 1.3, g + .05, .08, 2.6, .07, .12, MULL)
                m.block("metal_dark", w, u + 1.22, g + .05, .08, 2.6, .07, .12, MULL)
                m.block("concrete", w, u - 3.2, g + 3.05, 6.4, .14, 0, 2.1, "#c2beb4")     # entrance canopy (kept at lod1: it is the silhouette)
        elif not up:
            _glass_band(m, w, H - 1.9, .85, lod, mull=3.2, n=.03, glass="#5f6f7c")                      # clerestory
        if up and f and lod < 2:
            facade(m, w.sub(0, w.L, zg + st, z1), lod, r, mat, wallc, b.levels - 1, max(1, round(w.L / 3.2)), st, .15, ww=1.8, wh=1.7)
    if ent:                                                                                    # sign, shelter and dock at every close lod:
        e, w, eat = ent; u = min(max(eat, 4), w.L - 4)    # losing them at lod1 pops the skyline
        m.block("plastic", w, u - 3.6, H - .35, 7.2, min(2.4, 1.2 + .08 * H), .05, .45, col)            # big plain name sign
        if mall: m.block("plastic", w, u - 5.5, H - .3, 11.0, min(2.8, 1.4 + .08 * H), .05, .5, col)
        u2 = u + 5.5 if u + 7.5 < w.L else u - 5.5                                                      # trolley shelter
        if 1 < u2 < w.L - 1:
            m.block("metal", w, u2 - 1.7, g + 2.35, 3.4, .09, 0, 1.7, "#93969a")
            for uu in (u2 - 1.6, u2 + 1.6):
                x, y, _ = w.at(uu, 0, 1.6)
                m.tube("metal", [(x, y, z0), (x, y, zg + 2.35)], .05, 6, "#77797d")
            x, y, _ = w.at(u2 + 1.0, 0, .8)
            m.box("plastic", (x, y, zg + .5), (.9, .6, 1.0), w.angle, "#5f6468")                        # trolley cage
        back = [w for e, w in _walls(b) if not (e and e["party"] > .5) and w.L >= 9 and (e is None or id(e) not in fe)]
        if back:
            w = max(back, key=lambda w: w.L)
            u0, u1 = w.L / 2 - min(w.L * .3, 7), w.L / 2 + min(w.L * .3, 7)
            m.block("concrete", w, u0, g - .35, u1 - u0, 1.25, 0, 1.15, "#a8a49b")                      # dock platform
            for k in (-1, 1):
                uc = w.L / 2 + k * min(w.L * .18, 4.2)
                m.panel("plastic", w, uc - 1.15, g + .9, 2.3, 2.6, .06, "#6f7376")                      # dock doors
                m.block("rubber", w, uc - 1.35, g + .8, .2, .35, 1.15, 1.28, "#3a3c3e")
            m.block("metal", w, u0 - .2, g + 3.7, u1 - u0 + .4, .08, 0, 1.3, "#8e9094")                 # dock canopy
    _roofkit(m, b.ring, b.holes, z1, lod, P.get("roof_color"), parapet=.55,
             hvac=4 if b.area > 800 else 1 if b.area > 300 else 0, r=r,
             skylight=2 if mall else 0)


def _block(b, m, lod, r, P):
    """Two-plus storeys with shops on the ground floor."""
    z0, zg, z1 = b.z0, b.zg, b.z1; H = z1 - z0; g = zg - z0; st = b.storey
    wallc = P.get("wall_color") or r.choice(ST.PLASTER); mat = "plaster"
    shops = P.get("shops", True)
    if lod == 2: _simple(b, m, lod, r, wallc); return
    front = {(id(e), id(w)) for e, w in _front_walls(b)}
    pois0 = _pois0(b); tk, tn = (None, None) if pois0 else _kind(b)
    for e, w in _walls(b):
        if w.L < 1.2: continue
        if e and e["party"] > .5:
            m.wall(mat, w, color=wallc)
            if lod == 0: _back_side(m, w, g, r, False, party=True)
            continue
        f = (id(e), id(w)) in front
        pe = [p for p in pois0 if e and p.get("edge") == e["i"]]
        bays = _shop_bays(w, pe, tk, tn) if f and shops else []
        n = max(1, round(w.L / 3.2)); s = w.L / n
        door = bool(f and bays and any(abs((u0 + u1) / 2 - (n // 2 + .5) * s) < s * .6 for u0, u1, _, _ in bays))
        skip = (lambda fl, k: fl == 0 and (any(u0 - .3 <= k * s + s / 2 <= u1 + .3 for u0, u1, _, _ in bays) or door and k == n // 2))
        facade(m, w, lod, r, mat, wallc, b.levels, n, st, g, skip=skip)
        _shops(m, w, lod, r, pe, g, H, f, shops, tk, tn, bright=_lum(wallc) < .5, accent=P.get("accent"), b=b)
        if f and door and lod == 0: entrance(m, w, (n // 2 + .5) * s, g, lod, "shop", r)
        if lod == 0 and not f:
            for fl in range(1, b.levels):
                for k in range(n):
                    if rng(b.id, w.p[0], fl, k).random() < .1: ac_unit(m, w, k * s + .15, g + fl * st + .2, r)
    _roofkit(m, b.ring, b.holes, z1, lod, P.get("roof_color"), parapet=.5, hvac=1 if b.area > 600 else 0, r=r)


def _plain(b, m, lod, r, P):
    wallc = P.get("wall_color") or r.choice(ST.PANEL)
    if lod == 2: _simple(b, m, lod, r, wallc); return
    m.prism("concrete", b.ring, b.z0, b.z1, top=False, color=wallc)
    i = b.main_edge()["i"]; w = Wall(b.ring[i], b.ring[(i + 1) % len(b.ring)], b.z0, b.z1)
    m.panel("door", w, w.L / 2 - .6, b.zg - b.z0, 1.2, 2.1, .04, "#5a5f63")
    _roofkit(m, b.ring, b.holes, b.z1, lod, ROOF, parapet=.4)


# ---- parts: extra volumes standing at their own heights ----

def _tall_parts(b):
    out = []
    for p in (b.get("parts") or []):
        h = p.get("height") or 0; mh = p.get("min_height") or 0
        z1 = b.zg + mh + h
        if z1 > b.z1 + .1:
            ring = list(shapely.Polygon(p["ring"]).buffer(-.06, join_style=2).exterior.coords)[:-1]
            if len(ring) >= 4: out.append((p, ring, min(b.z0, b.z1 - .4), z1))
    return out


def _part_roof(m, ring, z, kind, lod, r):
    P = shapely.Polygon(ring); c = P.centroid; R = max(math.dist(c.coords[0], p) for p in P.exterior.coords)
    if kind == "round" and lod < 2 and R > 1.5:
        prof = [(R, 0), (R * .97, .1 * R), (R * .86, .24 * R), (R * .62, .38 * R), (R * .3, .46 * R), (0, .5 * R)]
        m.revolve("roof_metal", prof, (c.x, c.y, z), 14, "#93a0a2")
    elif kind in ("hipped", "gabled", "skillion") and lod < 2:
        l, w = P.bounds[2] - P.bounds[0], P.bounds[3] - P.bounds[1]
        rise = min(.32 * min(l, w), 3.2)
        shim = SimpleNamespace(ring=ring, holes=[], box=(max(l, w), min(l, w)))
        pitched_roof(m, shim, z, lod, r, "hipped", math.degrees(math.atan(rise / (min(l, w) / 2))), .15, "#7d8a8c")
    else:
        _roofkit(m, ring, [], z, lod, ROOF, parapet=.4)


def _parts(b, m, lod, r):
    for p, ring, pz0, pz1 in _tall_parts(b):
        kind = p.get("roof") or "flat"
        col2 = r.choice(["#c9c5ba", "#b9bdba", "#cfd2cb"])
        if lod == 2:
            m.prism("flat", ring, pz0, pz1, top=True, color=col2); continue
        m.prism("concrete_panel" if lod == 0 else "flat", ring, pz0, pz1, top=False, color=col2)
        # window bands every floor, above the main roof where the part rises out of it
        zb = max(pz0, b.z1 - .2)
        if lod == 0:
            nf = int((pz1 - zb - 1.2) / 3.2) + 1
            for i in range(0, len(ring), max(1, len(ring) // 4)):
                w = Wall(ring[i], ring[(i + 1) % len(ring)], pz0, pz1)
                if w.L < 4: continue
                for f in range(nf):
                    v = pz1 - pz0 - 1.9 - f * 3.2
                    if v < zb - pz0 + .5: break
                    m.panel("glass", w, .4, v, w.L - .8, 1.6, .03, "#5f6f7c")
        _part_roof(m, ring, pz1, kind, lod, r)


def build(b, m, lod, r, P):
    st = P.get("style") or _style(b, r)
    if st == "kiosk": _kiosk(b, m, lod, r, P)
    elif st == "super": _super(b, m, lod, r, P)
    elif st == "mall": _super(b, m, lod, r, P, mall=True)
    elif st == "market": _pavilion(b, m, lod, r, P, market=True)
    elif st == "eat": _eat(b, m, lod, r, P)
    elif st == "block": _block(b, m, lod, r, P)
    elif st == "plain": _plain(b, m, lod, r, P)
    else: _pavilion(b, m, lod, r, P)
    _parts(b, m, lod, r)