"""Houses of the old neighbourhoods: 1-3 floor single and semi-detached houses.
Plaster or bare brick, some half finished; hipped/gabled tile roofs with chimneys and
dormers, stone plinth, wooden or PVC windows with shutters, outside concrete stairs,
terraces with metal rails, small porches, lean-to extensions, vines. Tiny single-floor
ones read as summer kitchens or sheds.

Wall plaster follows the age of the building: pre-1975 (or era unknown, which is most
village houses here) gets warm lime-wash cream / ochre / faded white; buildings with a
known year of 1975 or later keep the greyer sun-faded mix. wall_color2 / accent tint
the repaint patches.

Params: wall_color, wall_color2, accent, roof_color, roof (flat|gabled|hipped|mansard),
levels, height, window (white|brown|dark), style.
wall_color implies a plastered facade (mat switches to plaster, as in brick.py): an
explicit colour is a request for lime-wash, not a tint on random brick texture.
"""
import math
import shapely
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, rng, kit
from parts.windows import window
from parts.clutter import downpipe
import style

PLASTER = style.PLASTER + ["#cbb08e", "#d3b49c", "#c4c0b2", "#d9c9a8", "#b8ab97", "#cfa98f", "#d6c3b0"]
LIME = ["#f0ebdc", "#ece4d2", "#e6dcc4", "#e0cfa0", "#e2c98a", "#d9bd7c",        # lime-wash of the old village
        "#d8ad7e", "#d9c9a8", "#cbb08e", "#d3b49c", "#cfa98f", "#e8d9b8"]        # houses: cream, ochre, faded white
HALF = ["#b7b3ab", "#a8a49c", "#c0bcb2", "#9d9a92"]                      # bare concrete, half finished
def _hex(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def _dusty(c, k=.6, g=(122, 114, 106), s=.88):              # real tiles are sun-faded: desaturate, darken a bit
    return "#" + "".join(f"{min(255, round((x * (1 - k) + y * k) * s)):02x}" for x, y in zip(_hex(c), g))


def _shade(c, k):                                           # k>0 lighter, k<0 darker: patchwork plaster per flat
    return "#" + "".join(f"{min(255, round(x * (1 + k))):02x}" for x in _hex(c))


ROOF = [_dusty(c) for c in style.ROOF_TILE]
BRICK = [_dusty(c, .3, (133, 127, 119), 1.0) for c in ["#a87e64", "#9e755c", "#96705a", "#ab8268", "#a07860", "#916b58"]]   # mixed toward grey: nothing glows orange under the warm sun
METAL_ROOF = ["#7d8288", "#6f7a80", "#8a5a44", "#5d666c"]
SHUTTER = ["#5a675d", "#6a5847", "#5e6970", "#7c7e7e", "#6d5a49"]      # already weathered greens/browns
WOOD = style.WOOD
STONE = [_shade(c, -.17) for c in ["#a29b91", "#aaa398", "#989187", "#aea79b"]]   # calm ashlar tints, decades old: darker than new paving
FLAT_ROOF = "#8d8981"                                                    # dusty bitumen membrane, not white
PLY = ["#c9b795", "#d2c2a0", "#bfae8e", "#d8c9ab"]                      # sun-bleached plywood sheets
PLY_BATTEN, PLASTIC = "#a8946f", "#d8d4c6"                              # battens over the sheets, construction plastic


def _age(c, wallc, k=.38):
    """Mix a trim colour toward the faded wall tone: new paint must not read as new paint."""
    a, b = _hex(c), _hex(wallc)
    return "#" + "".join(f"{min(255, round(x * (1 - k) + y * k)):02x}" for x, y in zip(a, b))

SILL, WW, WH = .9, 1.3, 1.45          # window sill above floor, width, height
OVER, PLINTH = .45, .65               # roof overhang, plinth height


def _walls(ring, z0, z1, holes=()):
    """(edge index or None, Wall) for outline and courtyards; every Wall faces outwards."""
    R = list(ring)
    for i in range(len(R)): yield i, Wall(R[i], R[(i + 1) % len(R)], z0, z1)
    for h in holes:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h)))
        h = h if a < 0 else h[::-1]
        for i in range(len(h)): yield None, Wall(h[i], h[(i + 1) % len(h)], z0, z1)


def _mrr(ring):
    """(origin, u dir, width, length) of an almost-rectangular outline, or None."""
    P = Polygon(ring); R = P.minimum_rotated_rectangle
    if P.area / R.area < .93: return None
    if R.difference(P.buffer(.5)).area > 1.0: return None      # hip roof would hang far past the footprint
    c = list(R.exterior.coords)[:-1]
    if sum(c[i][0] * c[(i + 1) % 4][1] - c[(i + 1) % 4][0] * c[i][1] for i in range(4)) < 0: c = c[::-1]
    e = [math.dist(c[i], c[(i + 1) % 4]) for i in range(4)]
    i = 0 if e[0] >= e[1] else 1
    o = np.asarray(c[i], dtype=float); U = (np.asarray(c[(i + 1) % 4]) - o) / e[i]
    return o, U, e[(i + 1) % 4], e[i]


def _bkey(w):
    """Stable key of a wall's position, to remember its opening bays for later (vines)."""
    return (round(w.p[0], 1), round(w.p[1], 1), round(w.q[0], 1), round(w.q[1], 1), round(w.L, 1))


def _leaf(m, w, u, v, n=.2, s=1.0, k=3, avoid=()):
    """Climbing plant of small leaf twigs: grows from the ground at the wall corner nearest to u, up to about v + k * .6.
    avoid: (u0, u1) ranges of openings; the strip jumps to the other corner or is skipped instead of growing over glass."""
    if w.L < 2.4: return
    c = .65 if u + .4 < w.L / 2 else w.L - .65
    if any(a - .7 < c < b + .7 for a, b in avoid):
        c = w.L - .65 if c < w.L / 2 else .65
        if any(a - .7 < c < b + .7 for a, b in avoid): return
    kit.vine(m, w, c, 0, 1.25, max(2.2, min(w.H - .3, v + k * .6)), min(n, .08), rng("vine", round(w.at(c, 0, 0)[0], 1), round(w.at(c, 0, 0)[1], 1)))


def _plinth(m, w, a, b, z0, zb, pcol, r, lod=0):
    """Plinth band of a few large staggered ashlar units over a mortar backing. The small-stone
    texture tiles at ~25 cm and reads as confetti from the street; ~1 m units keep it calm."""
    if b - a < .1: return
    m.wall("concrete", Wall(w.p + w.d * a, w.p + w.d * b, z0, zb), color=_shade(pcol, -.34))
    if lod: return                                                           # far away: one calm band is enough
    ch = (zb - z0) / 2
    uw = 1.0 + r.random() * .35
    for c in range(2):
        u = a - uw * .5 * c                                              # stagger the courses
        while u < b - .1:
            u0, u1 = max(u, a), min(u + uw, b); u += uw + .035
            if u1 - u0 > .12:
                m.block("concrete", w, u0, c * ch, u1 - u0, ch - .035, -.02, .05,
                        _shade(pcol, r.uniform(-.10, .05) - .12 * c))     # every stone a shade off, bottom course damp and grimy


def _rail(m, pts, posts):
    """Metal railing: top + mid tube .95/.5 m above the tread/terrace level carried in pts,
    square posts from the tread up past the top tube (they must reach the tubes they carry)."""
    for h in (.95, .5):
        m.tube("rail", [[p[0], p[1], p[2] + h] for p in pts], .025, 4)
    for p in posts: m.box("metal", (p[0], p[1], p[2] + .42), (.05, .05, 1.16), 0, "#6d7073")


def _roof_rect(m, org, U, Wd, L, z1, kind, color, t, lod, wallmat, wallc):
    """True-ridge roof over a rectangle: gable or hip. Returns ridge z."""
    o = OVER; zr = z1 + (Wd / 2 + o) * t; V = np.array([-U[1], U[0]])
    P = lambda u, v, z=None: [float(org[0] + U[0] * u + V[0] * v), float(org[1] + U[1] * u + V[1] * v), z if z is not None else z1]
    if kind == "gable":
        m.quad("roof_tile", P(-o, -o, z1), P(L + o, -o, z1), P(L + o, Wd / 2, zr), P(-o, Wd / 2, zr), color)
        m.quad("roof_tile", P(-o, Wd + o, z1), P(-o, Wd / 2, zr), P(L + o, Wd / 2, zr), P(L + o, Wd + o, z1), color)
        m.tri(wallmat, [P(-o, Wd + o, z1), P(-o, -o, z1), P(-o, Wd / 2, zr)], None, wallc)
        m.tri(wallmat, [P(L + o, -o, z1), P(L + o, Wd + o, z1), P(L + o, Wd / 2, zr)], None, wallc)
    else:
        k = min(Wd / 2 + o, L * .45)
        m.quad("roof_tile", P(-o, -o, z1), P(L + o, -o, z1), P(L + o - k, Wd / 2, zr), P(-o + k, Wd / 2, zr), color)
        m.quad("roof_tile", P(-o, Wd + o, z1), P(-o + k, Wd / 2, zr), P(L + o - k, Wd / 2, zr), P(L + o, Wd + o, z1), color)
        m.tri("roof_tile", [P(-o, Wd + o, z1), P(-o, -o, z1), P(-o + k, Wd / 2, zr)], None, color)
        m.tri("roof_tile", [P(L + o, -o, z1), P(L + o, Wd + o, z1), P(L + o - k, Wd / 2, zr)], None, color)
    if lod == 0: m.polygon("wood", [P(-o, -o)[:2], P(L + o, -o)[:2], P(L + o, Wd + o)[:2], P(-o, Wd + o)[:2]], z1 - .02, up=False, color="#8a7a68")
    return zr


def _dormer(m, org, U, Wd, L, z1, t, color, r):
    """Small dormer with its own cap and a window, standing on the long slope."""
    V = np.array([-U[1], U[0]]); dw = 1.35; s = r.choice([-1, 1])
    vf = -OVER + (Wd / 2 + OVER) * .55 if s < 0 else Wd + OVER - (Wd / 2 + OVER) * .55
    zb = z1 + (min(vf, Wd - vf) + OVER) * t - .3; zt = min(z1 + (Wd / 2 + OVER) * t - .15, zb + 1.5)
    uc = L * r.choice([.3, .5, .7]); v1 = vf + (1.1 if s < 0 else -1.1)
    pt = lambda u, v, z=None: (float(org[0] + U[0] * u + V[0] * v), float(org[1] + U[1] * u + V[1] * v), z if z is not None else 0.0)
    w = Wall(pt(uc - dw / 2, vf)[:2], pt(uc + dw / 2, vf)[:2], zb, zt)
    m.quad("wood", pt(uc - dw / 2, vf, zt), pt(uc + dw / 2, vf, zt), pt(uc + dw / 2, v1, zt + .5), pt(uc - dw / 2, v1, zt + .5), color)
    for u, rev in ((uc - dw / 2, True), (uc + dw / 2, False)):
        tri = [pt(u, v1, zt + .5), pt(u, v1, zt), pt(u, vf, zt)]
        m.tri("wood", tri[::-1] if rev else tri, None, color)
    window(m, w, .15, .2, dw - .3, min(1.0, zt - zb - .45), 0, "white")


def _roof(m, ring, holes, z1, lod, r, kind, color, pitch, wallmat, wallc, area):
    """Roof over any outline; rectangular ones get a true ridge, the rest stepped hips."""
    t = math.tan(math.radians(pitch))
    if kind == "flat":
        m.polygon("roof_bitumen", ring, z1, holes, color)                      # dusty bitumen membrane, not white paint
        if lod: return z1
        m.prism("plaster", ring, z1, z1 + .4, holes, top=False, color=wallc)
        if area > 120: m.box("plaster", (float(np.mean([p[0] for p in ring])), float(np.mean([p[1] for p in ring])), z1 + .95), (2.2, 2.2, 2.5), 0, "#a9a59c")   # stair box: its walls run 30 cm down into the deck
        return z1
    if lod == 2: return z1
    rr = _mrr(ring)
    if rr:
        org, U, Wd, L = rr
        zr = _roof_rect(m, org, U, Wd, L, z1, kind, color, t, lod, wallmat, wallc)
        if lod == 0:
            deg = math.degrees(math.atan2(U[1], U[0]))
            if r.random() < .75:                                                  # chimney on the ridge
                uc = L * r.choice([.28, .72]); x, y = (org + U * uc + np.array([-U[1], U[0]]) * (Wd / 2))[:2]
                h = zr + .55 - (z1 - .9)
                m.box("brick", (x, y, z1 - .9 + h / 2), (.62, .62, h), deg, "#8d5a45")
                m.box("concrete", (x, y, zr + .61), (.84, .84, .12), deg, "#b3aea5")
            if kind == "hip" and area > 130 and r.random() < .5: _dormer(m, org, U, Wd, L, z1, t, color, r)
        return zr
    hz = _roof_grid(m, ring, holes, z1, t, color, lod, r)
    return hz


def _roof_grid(m, ring, holes, z1, t, color, lod, r=None):
    """Any outline: slopes z = z1 + tan(pitch) * distance to the (overhung) outline;
    grid cells clipped exactly to the footprint, smooth normals. Returns ridge-ish z."""
    import mapbox_earcut as earcut
    g = Polygon(ring, holes).buffer(OVER, join_style=2)
    cs = .8 + g.area / 700 if lod == 0 else 2.0
    x0, y0, x1, y1 = g.bounds
    fx = np.arange(math.floor(x0 / cs) * cs, x1 + cs, cs); fy = np.arange(math.floor(y0 / cs) * cs, y1 + cs, cs)
    if len(fx) < 2 or len(fy) < 2: return z1
    X, Y = np.meshgrid(fx[:-1], fy[:-1]); X, Y = X.ravel(), Y.ravel()
    T = np.stack([np.stack([X, Y], 1), np.stack([X + cs, Y], 1), np.stack([X + cs, Y + cs], 1), np.stack([X, Y + cs], 1)], 1)
    tr = shapely.polygons(T); shapely.prepare(g)
    full = shapely.contains_properly(g, tr)
    fc = T[full]
    groups = [np.stack([fc[:, 0], fc[:, 1], fc[:, 2], fc[:, 0], fc[:, 2], fc[:, 3]], 1).reshape(-1, 3, 2)]
    for q in shapely.get_parts(shapely.intersection(tr[~full], g)):
        if q.geom_type != "Polygon" or q.area < 1e-4: continue
        rs = [np.asarray(rr.coords)[:-1] for rr in (q.exterior, *q.interiors)]
        v = np.concatenate(rs)
        groups.append(v[earcut.triangulate_float64(v, np.cumsum([len(rr) for rr in rs]).astype(np.uint32))].reshape(-1, 3, 2))
    V = np.vstack([q for q in groups if len(q)]) if any(len(q) for q in groups) else None
    if V is None: return z1
    bnd = g.boundary
    xy = V.reshape(-1, 2); pts = shapely.points(xy[:, 0], xy[:, 1])
    d = shapely.distance(bnd, pts); z = z1 + t * d
    lp = shapely.line_locate_point(bnd, pts)
    q = shapely.line_interpolate_point(bnd, lp)
    gx = t * (xy[:, 0] - shapely.get_x(q)) / np.maximum(d, 1e-6)
    gy = t * (xy[:, 1] - shapely.get_y(q)) / np.maximum(d, 1e-6)
    n = np.column_stack([-gx, -gy, np.ones(len(xy))]); n /= np.linalg.norm(n, axis=1)[:, None]
    hz = lambda a, b: z1 + t * shapely.distance(bnd, shapely.points(a, b))
    m.tri("roof_tile", np.column_stack([xy, z]).reshape(-1, 3), None, color, n)
    cc = np.asarray((g.exterior if g.geom_type == "Polygon" else max(g.geoms, key=lambda q: q.area).exterior).simplify(.04).coords)                      # fascia board under the eaves
    if len(cc) > 3 and not np.all(cc[0, :2] == cc[-1, :2]): cc = np.vstack([cc, cc[0]])
    a, bb = cc[:-1, :2], cc[1:, :2]; lo = z1 - .38
    d = bb - a; nr = np.column_stack([d[:, 1], -d[:, 0], np.zeros(len(a))])
    ln = np.linalg.norm(nr, axis=1); ok = ln > 1e-9; a, bb, nr, lo2 = a[ok], bb[ok], nr[ok] / ln[ok, None], lo
    V6 = np.stack([np.column_stack([a, np.full(len(a), lo2)]), np.column_stack([bb, np.full(len(bb), lo2)]),
                   np.column_stack([bb, np.full(len(bb), z1)]), np.column_stack([a, np.full(len(a), lo2)]),
                   np.column_stack([bb, np.full(len(bb), z1)]), np.column_stack([a, np.full(len(a), z1)])])
    m.tri("wood", V6.transpose(1, 0, 2).reshape(-1, 3), None, "#7a6a56", np.repeat(nr, 6, axis=0))
    if lod == 0:                                                                                      # soffit closes the eave overhang from below
        for gp in (shapely.get_parts(g) if g.geom_type.startswith("Multi") else [g]):
            m.polygon("wood", [tuple(c) for c in np.asarray(gp.exterior.coords)[:-1]], z1 - .02,
                      [[tuple(c) for c in np.asarray(rr.coords)[:-1]] for rr in gp.interiors], "#6e5f4e", up=False)
    if lod == 0 and r is not None and r.random() < .7:                            # chimney on the high point
        x, y = Polygon(ring).representative_point().coords[0]
        h = hz(x, y)
        m.box("brick", (x, y, h + .1), (.6, .6, 1.6), 0, "#8d5a45"); m.box("concrete", (x, y, h + .95), (.8, .8, .12), 0, "#b3aea5")
    return z1 + t * min(x1 - x0, y1 - y0) / 2


def _volume(m, ring, holes, z0, zg, z1, levels, lod, r, P, edges=None, door_edge=None,
            roof_hint=None, rich=True, wcol=None, pal=None):
    """One house volume: walls, windows, door, porch, roof, stairs, terrace, lean-to, vines."""
    wk = r.random(); half = .84 <= wk < .94
    pal = pal or PLASTER                                            # era palette: lime-wash pre-1975, greyer mix after
    trim = P.get("wall_color2") or P.get("accent")                  # documented override: second facade tone
    if wk < .60: mat, wallc = "plaster", r.choice(pal)
    elif wk < .84: mat, wallc = "brick", r.choice(BRICK)
    elif half: mat, wallc = ("brick" if r.random() < .5 else "concrete"), r.choice(HALF)
    else: mat, wallc = "plaster_rough", r.choice(pal)
    if wcol: mat, wallc = "plaster", wcol                      # explicit colour = request for lime-wash, not a tint on brick
    pcol = r.choice(STONE); plinth = r.random() < .82 and not half
    roadside = any((e.get("road_dist") or 99) <= 15 for e in (edges or []))    # alley and courtyard faces: nobody sees them
    boarded = .07                                            # finished houses: a few closed shutters
    nb = 0                                                    # boarded count: at most 2 on a street, 1 in an alley
    cov = r.uniform(.30, .72) if half else 0.0                # half finished: share of openings wrapped, per building
    if not roadside: cov *= .35                               # deep alleys keep most of their openings glazed
    wstyle = P.get("window") or r.choice(["white", "white", "brown", "dark"])
    levels = max(1, min(levels or 1, 5)); storey = (z1 - zg) / levels
    tiny = levels == 1 and (z1 - zg) < 3.2 and "height" not in P
    rk = {"hipped": "hip", "gabled": "gable", "round": "hip", "flat": "flat", "mansard": "hip"}.get(roof_hint or "")
    if not rk: rk = r.choices(["hip", "gable", "flat", "metal"], [.3, .45, .05, .2] if tiny else [.40, .36, .10, .14])[0]
    rcol = r.choice(METAL_ROOF) if rk == "metal" else P.get("roof_color") or (FLAT_ROOF if rk == "flat" else r.choice(ROOF))
    pitch = 26 + r.random() * 8
    if lod == 2:                                                              # colours only, flat material
        m.prism("flat", ring, z0, z1, holes, color=wallc)
        rr = _mrr(ring)
        if rk in ("gable", "hip") and rr:
            org, U, Wd, L = rr; t = math.tan(math.radians(pitch)); zr = z1 + (Wd / 2 + OVER) * t; V = np.array([-U[1], U[0]])
            P2 = lambda u, v, z: [float(org[0] + U[0] * u + V[0] * v), float(org[1] + U[1] * u + V[1] * v), z]
            if rk == "gable":
                m.quad("flat", P2(-OVER, -OVER, z1), P2(L + OVER, -OVER, z1), P2(L + OVER, Wd / 2, zr), P2(-OVER, Wd / 2, zr), rcol)
                m.quad("flat", P2(-OVER, Wd + OVER, z1), P2(-OVER, Wd / 2, zr), P2(L + OVER, Wd / 2, zr), P2(L + OVER, Wd + OVER, z1), rcol)
            else:
                k = min(Wd / 2 + OVER, L * .45)
                m.quad("flat", P2(-OVER, -OVER, z1), P2(L + OVER, -OVER, z1), P2(L + OVER - k, Wd / 2, zr), P2(-OVER + k, Wd / 2, zr), rcol)
                m.quad("flat", P2(-OVER, Wd + OVER, z1), P2(-OVER + k, Wd / 2, zr), P2(L + OVER - k, Wd / 2, zr), P2(L + OVER, Wd + OVER, z1), rcol)
        else: m.polygon("flat", ring, z1 + .02, holes, rcol)                    # flat roof: membrane colour must match the near lods
        return
    party = {e["i"]: e for e in (edges or [])}
    bays = {}                                                 # opening u-ranges per wall, so vines can avoid glass
    frees = [(i, w) for i, w in _walls(ring, z0, z1, holes) if w.L >= 2.2 and not (party.get(i) and party[i]["party"] > .5)]
    for i, w in _walls(ring, z0, z1, holes):
        if w.L < 1.2: m.wall(mat, w, color=wallc); continue
        e = party.get(i); pw = bool(e and e["party"] > .5)
        n = max(1, round(w.L / (3.4 + .8 * min(1, max(0, (Polygon(ring).area - 160) / 120))))); s = w.L / n
        is_door = rich and i == door_edge and n >= 3 and not pw
        mid = n // 2; du = mid * s + (s - 1.0) / 2
        zb = zg + (PLINTH if plinth and not pw else 0)
        if plinth and not pw:                                                 # ashlar plinth, split at the door
            for a, b in ((0, du - .05), (du + 1.05, w.L)) if is_door else ((0, w.L),):
                _plinth(m, w, a, b, z0, zb, pcol, r, lod)
        wbase = zb if plinth and not pw else z0
        top = Wall(w.p, w.q, wbase, z1)
        if pw or w.L < 2.2:
            m.wall(mat, top, color=wallc); continue
        ww = min(WW + (r.random() - .5) * .3, s - .5); wh = WH + (r.random() - .5) * .2
        L = []
        for f in range(min(levels, 3)):
            v = zg + f * storey + SILL - wbase
            if v < 0 or v + wh > top.H - .25: continue
            for k in range(n):
                if f == 0 and is_door and k == mid: continue
                L.append((k * s + (s - ww) / 2, v))
        bays[_bkey(w)] = [(u, u + ww) for u, v in L] + ([(du, du + 1.0)] if is_door else [])
        if lod:
            m.wall(mat, top, color=wallc)
            for f in range(min(levels, 3)):
                v = zg + f * storey + SILL - wbase
                if 0 <= v and v + 1.2 < top.H: m.panel("glass", top, .7, v, w.L - 1.4, 1.2, .02, "#57646c")
        else:
            ops = [Opening(u, v, ww, wh, .16) for u, v in L]
            if is_door: ops.append(Opening(du, 0, 1.0, min((zg - wbase) + 2.15, top.H - .1), .16))
            m.wall(mat, top, ops, color=wallc)
            glazed = []
            for u, v in L:
                roll = r.random()
                if half and roll < cov:                                          # half finished: bleached ply sheet
                    m.panel("wood", top, u - .03, v - .03, ww + .06, wh + .06, .04, r.choice(PLY))
                    for k in range(2):                                           # battens screwed over the sheet
                        m.block("wood", top, u - .06, v - .03 + (wh + .06) * (.26 + .48 * k), ww + .12, .09, .04, .075, PLY_BATTEN)
                elif half and roll < cov + .22:                                  # ...or translucent construction plastic
                    m.panel("plastic", top, u - .02, v - .02, ww + .04, wh + .04, .03, PLASTIC)
                elif roll < boarded and nb < (2 if roadside else 1):
                    m.panel("wood", top, u - .02, v - .02, ww + .04, wh + .04, -.06, _shade(r.choice(SHUTTER), -.18))   # boarded up: weathered boards recessed into the reveal
                    for k in range(3):                                           # battens over the boards
                        m.block("wood", top, u - .05, v - .02 + (wh + .04) * (.18 + .32 * k), ww + .1, .08, -.05, -.01, PLY_BATTEN)
                    nb += 1
                else:
                    glazed.append((u, v))
                    window(m, top, u, v, ww, wh, 0, wstyle, r)
                    if r.random() < .35:
                        sc = _age(r.choice(SHUTTER), wallc)                      # weathered shutters, not new paint
                        for a in (u - .46, u + ww + .04): m.block("wood", top, a, v, .42, wh, .02, .07, sc)
            if is_door:
                full = Wall(w.p, w.q, z0, z1); dv = zg - z0
                m.panel("door", full, du, dv, 1.0, 2.1, -.02, r.choice(["#4a3a2c", "#5c4433", "#3f4a52"]))
                dp = 1.0 + r.random() * .3                                        # porch canopy depth
                m.block("concrete", top, du - .25, zg + 2.2 - wbase, 1.5, .12, 0, dp, "#b5b1a8")
                m.block("wood", top, du - .27, zg + 2.02 - wbase, 1.54, .18, dp - .06, dp, "#8a7a68")   # deep fascia board under its front edge
                sm = "plaster" if mat.startswith("plaster") else mat
                for a in (du - .15, du + 1.15):
                    q = top.at(a, 0, dp - .08); wc = r.choice(WOOD)
                    m.box("wood", (q[0], q[1], zg + 1.1), (.12, .12, 2.24), w.angle, wc)   # square post at the canopy's front corner
                    sq = top.at(a, 0, dp * .45)                                   # low solid side screen: a porch is a room, not a frame
                    m.box(sm, (sq[0], sq[1], zg + .46), (.1, dp * .9, .92), w.angle, _shade(wallc, -.10))
                for k in range(2):
                    q = top.at(du + .5, 0, .35 + .3 * k); m.box("concrete", (q[0], q[1], zg - .09 - .16 * k), (1.3 - .2 * k, .7, .18), w.angle, "#aaa69d")
            if mat.startswith("plaster") and levels >= 2:                       # floor course lines break up tall blank walls
                for f in range(1, min(levels, 4)):
                    vb = zg + f * storey - .12 - wbase
                    if .1 < vb < top.H - .4 and w.L > 2.4:
                        m.block(mat, top, .02, vb, w.L - .04, .13, -.01, .05, _shade(wallc, -.14))
                if glazed and r.random() < .55:                                 # one flat repainted a shade off:
                    u, v = r.choice(glazed); sh = r.choice([.06, -.07, .10])
                    pc = _age(trim, wallc, .45) if trim else _shade(wallc, sh)  # a measured trim weathered toward the wall, not screaming
                    e = min(.8, max(.06, (s - ww) / 2 - .03))                   # bands around the opening, never
                    u0, u1 = max(.05, u - e), min(w.L - .05, u + ww + e)        # over it or over the neighbour's
                    v0, v1 = max(.05, v - .55), min(top.H - .15, v + wh + .55)
                    for a, b, c, d in ((u0, u, v0, v1), (u + ww, u1, v0, v1), (u, u + ww, v0, v), (u, u + ww, v + wh, v1)):
                        if b - a > .06 and d - c > .06: m.block("plaster", top, a, c, b - a, d - c, -.01, .025, pc)
        if not pw and w.L > 4 and r.random() < .5:
            downpipe(m, w, r.choice([.15, w.L - .15]), z0 - w.z0, z1 - z0)
    _roof(m, ring, holes, z1, lod, r, rk, rcol, pitch, mat, wallc, Polygon(ring).area)
    if not rich or lod: return
    # ---- outside concrete stairs and terrace with metal rails to the first floor
    cand = [(i, w) for i, w in frees if w.L > 4.5 and levels >= 2]
    if levels >= 2 and r.random() < .42 and cand:
        i, w = r.choice(cand); sgn = 1 if r.random() < .5 else -1
        H = storey
        nst = max(6, math.ceil(H / .19)); rise, going = H / nst, .26
        run, tl = nst * going, 2.4                                        # stair+terrace must fit along the wall
        if sgn > 0: lo, hi = .6, w.L - .6 - run - tl
        else: lo, hi = run + tl + .6, w.L - .6
        if hi < lo:
            tl = w.L - 1.2 - run
            if sgn > 0: hi = w.L - .6 - run - tl
            else: lo = run + tl + .6
        if hi >= lo and tl >= 1.2:
            u0 = min(max(w.L * .5 - sgn * 1.0, lo), hi)
            ue = u0 + sgn * run
            for k in range(0, nst, 2):                                                     # paired steps, half the boxes
                q = w.at(u0 + sgn * (k + 1) * going, 0, .72)
                m.box("concrete", (q[0], q[1], (zg + (k + 2) * rise + zg - .3) / 2), (2 * going + .02, 1.1, (k + 2) * rise + .3), w.angle, "#b0aca3")
            q = w.at(ue + sgn * tl / 2, 0, .72); m.box("concrete", (q[0], q[1], zg + H - .08), (tl, 1.35, .16), w.angle, "#b5b1a8")
            a, b, c = (w.at(u0 - sgn * .3, 0, 1.25), w.at(ue, 0, 1.25), w.at(ue + sgn * tl, 0, 1.25))
            pts = [[a[0], a[1], zg + rise], [b[0], b[1], zg + H], [c[0], c[1], zg + H]]   # tread and terrace levels: _rail carries tubes and posts from these
            _rail(m, pts, pts)
            if r.random() < .6: _leaf(m, w, ue + sgn * tl * .6 - .5, zg + H - z0 + .2, .1, .8, 2, avoid=bays.get(_bkey(w), ()))
    # ---- lean-to extension
    if cand and r.random() < .4:
        i, w = r.choice([c for c in cand if c[0] != door_edge] or cand)
        u0, u1 = w.L * .12, w.L * .88; d = 1.4 + r.random() * .4; h1, h2 = 2.5 + r.random() * .3, 2.15
        rmat, rc = r.choice([("roof_tile", r.choice(ROOF)), ("roof_metal", r.choice(METAL_ROOF)), ("roof_bitumen", "#6e6a64")])
        m.quad(rmat, w.at(u0, h1, 0), w.at(u0, h2, d), w.at(u1, h2, d), w.at(u1, h1, 0), rc)
        m.quad("wood", w.at(u0, h2, d), w.at(u0, h2 - .14, d), w.at(u1, h2 - .14, d), w.at(u1, h2, d), "#8a7a68")
        if r.random() < .7:
            for u in (u0 + .25, (u0 + u1) / 2, u1 - .25):
                q = w.at(u, 0, d - .06); m.box(r.choice(["wood", "concrete"]), (q[0], q[1], zg + (h2 - .1) / 2), (.09, .09, h2 - .1), w.angle, r.choice(WOOD + ["#b0aca3"]))
        else:
            p, qq = w.at(u0, 0, d)[:2], w.at(u1, 0, d)[:2]
            m.wall("brick", Wall(p, qq, zg, zg + h2 - .15), color=_shade(wallc, -.15 - r.random() * .06))   # tinted from the house wall, not fresh brick
        if r.random() < .5: _leaf(m, w, (u0 + u1) / 2 - .5, .5, .12, .8, 2, avoid=bays.get(_bkey(w), ()))
    # ---- vines over the porch
    if r.random() < .35:
        for i, w in frees:
            if i == door_edge: _leaf(m, w, w.L * .4, zg - z0 + min(1.5, (z1 - zg) * .42), .1, .85, 3, avoid=bays.get(_bkey(w), ()))


def build(b, m, lod, r, P):
    """House archetype entry point (docs/CONTRACT.md)."""
    y = b.year_est
    pal = PLASTER if y and y >= 1975 else LIME      # era unknown or pre-1975: warm lime-wash, grey only for later
    rh = P.get("roof") or ((b.get("roof") or {}).get("shape"))
    parts = b.get("parts") or []
    if parts:
        hs = [float(p.get("height") or 3) for p in parts]
        k = max(1.0, (b.z1 - b.zg) / max(hs)) if lod == 2 and max(hs) > 0 and b.z1 > b.zg else 1.0   # lod2 silhouette must reach the eaves
        for k2, p in enumerate(parts):
            z0 = min(b.z0, b.ground_min - .3)
            _volume(m, p["ring"], p.get("holes") or [], z0, b.zg, b.zg + hs[k2] * k, int(p.get("levels") or 2),
                    lod, rng(b.id, "part", k2), P, roof_hint=rh, rich=False, pal=pal)
        return
    ed = b.get("entrances") or []
    door = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    _volume(m, b.ring, b.holes, b.z0, b.zg, P.get("height") and b.zg + P["height"] or b.z1,
            P.get("levels") or b.levels, lod, r, P, edges=b.edges, door_edge=door, roof_hint=rh, wcol=P.get("wall_color"), pal=pal)