"""Tower blocks: EPK / slip-form concrete, 9-20 floors.

Visible parts (see photos/wikimedia/085, survey doiran/boulevard):
  - vertical ribs / light columns between the window bays, full height (bare slip-form concrete)
  - stacked balconies (or loggia strips) in columns at the corners, mostly glazed in, differently per floor
  - darker recessed strips: some bays are one dark recess full height with the windows in it
  - stairwell / lift core rising 2.3-3.6 m above the flat roof, narrow windows, cap slab, aerial
  - technical top floor: small windows, no balconies, cornice band at the eaves
  - ground floor: entrance with canopy, sometimes shops (pois), darker plinth
  - mix of bare ribbed concrete and renovated plaster colours, patchwork insulation on single flats

Params: wall_color, wall_color2, accent, roof_color, balcony ("open"|"glazed"|"mixed"|"none"),
        shops (bool), levels, height, insulated (0..1), window ("white"|"brown"|"dark"), style ("bare"|"renovated").
"""
import math
from shapely.geometry import Polygon, LineString
from ks import Wall, Opening, rng
from parts.windows import window
from parts.balconies import balcony
from parts.entrances import entrance
from parts.roofs import flat_roof
from parts.shops import shopfront
from parts.clutter import ac_unit, satellite, patch, vent
import style

BARE = ["#8d8172", "#999080", "#857a6b", "#a2968a", "#7b7264", "#95897b", "#8a7466", "#7d7568", "#a89c8c"]   # sun-faded slip-form concrete
RENOV = style.PLASTER + ["#b9cfd6", "#c9d3b0", "#d3cfc4"]
RIB_W, RIB_OUT = .45, .16        # vertical rib: width, how far it sticks out
BAND_TAN = "#b7a07c"             # painted spandrel band between floor lines (survey s0690)
STRIP_W = 1.5                    # window inside the dark recessed strip
WIN_W, WIN_H, SILL = 1.85, 1.6, .9
TOP_W, TOP_H, TOP_SILL = 1.1, 1.05, 1.15        # technical floor
BALC_D, BALC_M = 1.25, .3                        # balcony depth, margin each side
CORNICE_H, CORNICE_OUT = .34, .12
PLINTH_N = .015
GLASS = "#5f6d79"              # glass: dark blue-grey, matches window()'s recessed glass in shade
SHOPGL = "#39434b"             # ground-floor shop glazing: darker than window glass
ROOF = "#75736c"
DOOR = "#4a3b2f"


def _dark(c, f):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(int(c[i:i + 2], 16) * f))) for i in (0, 2, 4))


def _lum(c):
    c = c.lstrip("#")
    return sum(w * int(c[i:i + 2], 16) for w, i in ((.21, 0), (.72, 2), (.07, 4))) / 255


def _mix(c1, c2, f):
    a = [int(c1.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    c = [int(c2.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(round(a[i] + (c[i] - a[i]) * f) for i in range(3))


PATCH_CH = 14                     # max chroma (0-255) a patch may exceed its wall by


def _chroma(c):
    v = [int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return max(v) - min(v)


def _ins_col(col, tint, f):
    """Insulation-patch colour: the tint blended into the wall colour, kept near it.
    Streets reported saturated INSULATION swatches on renovated towers as toy-colour
    stickers from 100 m; real renovated towers are near-uniform. Two clamps keep a
    patch within one tone of its neighbours: _mix is linear in luminance, so
    f * |L(tint) - L(col)| <= .15 keeps the patch within 15 % lightness of the wall;
    then the result is pulled toward its own grey until its chroma is at most the
    wall's chroma + PATCH_CH, so a yellow or green board on a grey wall stays a
    muted plaster variant, never a coloured sticker."""
    dl = abs(_lum(tint) - _lum(col))
    if dl > 1e-6:
        f = min(f, .15 / dl)
    out = _mix(col, tint, f)
    co = _chroma(out)
    if co - _chroma(col) > PATCH_CH:
        gv = round(_lum(out) * 255)
        out = _mix(out, "#%02x%02x%02x" % (gv, gv, gv), 1.0 - (_chroma(col) + PATCH_CH) / co)
    return out


def _lv0(p):
    return str(p.get("level") if p.get("level") is not None else "0") in ("0", "0.0", "ground", "0.5")


def _ccw(ring):
    r = [tuple(q[:2]) for q in ring]
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


def _walls_of(ring, z0, z1, holes=()):
    """(Wall) per outline edge and per courtyard edge, all facing outwards."""
    R = _ccw(ring)
    for i in range(len(R)): yield Wall(R[i], R[(i + 1) % len(R)], z0, z1)
    for h in holes:
        h = _ccw(h)
        for i in range(len(h)): yield Wall(h[i], h[(i + 1) % len(h)], z0, z1)


def _pt_seg(p, a, b):
    """distance from point p to segment ab, and u along it."""
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy), t * math.sqrt(L2)


def _on_line(w, p, tol=.2):
    """(is p within tol of wall w's line, u of p along the line in metres, unclamped)."""
    dx, dy = w.q[0] - w.p[0], w.q[1] - w.p[1]; L2 = dx * dx + dy * dy or 1e-9; L = math.sqrt(L2)
    u = ((p[0] - w.p[0]) * dx + (p[1] - w.p[1]) * dy) / L
    cross = dx * (p[1] - w.p[1]) - dy * (p[0] - w.p[0])
    return abs(cross) / L < tol, u


def _coll(w, a, bq):
    """True when segment ab lies on wall w's plane and overlaps it by more than .3 m."""
    da, ua = _on_line(w, a); db, ub = _on_line(w, bq)
    if not (da or db): return False
    return min(max(ua, ub), w.L) - max(min(ua, ub), 0.0) > .3


def _shared(w, segs):
    """True when another part (or the outline) has an edge collinear with (part of) this wall."""
    return any(_coll(w, lc[j], lc[j + 1]) for lc in segs for j in range(len(lc) - 1))


def _simp(ring, holes, maxv=36):
    P = Polygon(ring, holes or []); t = .3
    while t < 2:
        q = P.simplify(t)
        if len(q.exterior.coords) - 1 <= maxv: return q
        t *= 1.7
    return q


class _Shim:                                   # so flat_roof() works on a part
    def __init__(s, ring, holes): s.ring, s.holes, s.area = ring, holes, Polygon(_ccw(ring)).area
    def poly(s): return Polygon(_ccw(s.ring))
    def __contains__(s, k): return False


def _match(rec, edges, ring, w, maxd=2.5):
    """where a poi / entrance record (on a main-ring edge) lands on wall w; None if too far."""
    e = edges.get(rec["edge"])
    if not e: return None
    R = _ccw(ring); a, bq = R[e["i"]], R[(e["i"] + 1) % len(R)]
    at = rec.get("at") or 0
    px, py = a[0] + (bq[0] - a[0]) * at / (e["len"] or 1), a[1] + (bq[1] - a[1]) * at / (e["len"] or 1)
    d, u = _pt_seg((px, py), w.p, w.q)
    return (min(u, w.L - 1.0), rec.get("name")) if d < maxd else None


# ---------------------------------------------------------------- one facade wall
def _face(m, b, w, ctx, tag, pois, ents, lod, pdet=None, balc=True):
    """pois: [(u_along_wall, name)] ground-floor shops; ents: [u] entrance centres.
    pdet: share of bay columns that get real framed windows (the rest: dark glass on the wall).
    balc: this wall carries one of the building's stacked-balcony columns."""
    mat, col, g, st, lv = ctx["mat"], ctx["col"], ctx["g"], ctx["st"], ctx["lv"]
    v1 = w.H
    if w.L < 1.2:
        m.wall(mat, w, color=col); return
    pdet = ctx["pdet"] if pdet is None else pdet
    n = max(1, round(w.L / 3.2)); s = w.L / n
    wW = min(WIN_W, s - .3)                        # window width, clamped to its bay
    shop_at = {}
    for u, name in pois:
        if 0 <= u < w.L + .5: shop_at.setdefault(min(n - 1, max(0, int(u / s))), []).append(name)
    k_ent = min(n - 1, max(0, int(ents[0] / s))) if ents else n // 2
    ent = n >= 3 and k_ent not in shop_at and not ctx.get("noent")
    bbays = set()
    if balc and ctx["balc"] and w.L > 6 and n >= 2:
        bbays = {0, n - 1}
        if w.L > 12 and rng(b.id, "bm2", tag).random() < .8:
            bbays.add(rng(b.id, "bm3", tag).randrange(1, n - 1))
        bbays.discard(k_ent)
    sbays = {k for k in range(n) if k not in bbays and k != k_ent and rng(b.id, "sb", tag, k).random() < ctx["strip_p"]}
    dets = [rng(b.id, "det", tag, k).random() < pdet for k in range(n)]
    if lod == 1:                                     # cheap: solid wall, one glass band per floor
        m.wall(mat, w, color=col)
        if w.L >= 3.0:
            for f in range(1, lv): m.panel("glass", w, .35, g + f * st + .95, w.L - .7, .9, .02, GLASS)
        if balc and ctx["balc"] and w.L >= 8 and n >= 2 and lv >= 3:
            for k in bbays or (0, n - 1):            # one full-height column box instead of a stack
                m.block(mat, w, k * s + BALC_M, g + st, s - 2 * BALC_M, (lv - 2) * st, 0, 1.15, ctx["slab"])
        if ent: entrance(m, w, k_ent * s + s / 2, g, 1, "panel")
        m.panel(mat, w, 0, 0, w.L, g, PLINTH_N, ctx["col2"])
        return
    ops = []
    # ---- ground floor
    for k in range(n):
        u = k * s
        if k in shop_at:
            for name in shop_at[k]:
                if name: shopfront(m, w, u + .12, u + s - .12, g, min(st, 3.3), 0, None, name=name)
                else: m.panel("glass", w, u + .15, g + .3, s - .3, min(st, 3.3) - .7, .03, SHOPGL)   # vacant: dark, no blank sign
            continue
        if ent and k == k_ent:
            entrance(m, w, u + s / 2, g, 0, "panel")
            for u0 in (u + .18, u + s - .63): m.panel("glass", w, u0, g + .95, .45, 1.35, .02, GLASS)
            continue
        if ctx["shopfront"] and pdet >= .3 and rng(b.id, "sf", tag, k).random() < .72:
            m.panel("glass", w, u + .14, g + .12, s - .28, min(st, 3.4) - .55, .03, SHOPGL)   # shop glazing run
            continue
        if k not in bbays and rng(b.id, "gw", tag, k).random() < .55:   # no windows under the balcony stack
            gW = min(1.4, s - .25)
            if dets[k]: ops.append(Opening(u + (s - gW) / 2, g + .95, gW, 1.6, .15))
            else: m.panel("glass", w, u + (s - gW) / 2, g + .95, gW, 1.6, .02, GLASS)
    # ---- upper floors
    for f in range(1, lv):
        vf = g + f * st; top = (f == lv - 1)
        m.panel(mat, w, 0, vf - .02, w.L, .8, .03, ctx["band"])       # spandrel band on the floor line
        for k in range(n):
            u = k * s
            if top:
                if dets[k]: ops.append(Opening(u + (s - TOP_W) / 2, vf + TOP_SILL, TOP_W, TOP_H, .15))
                else: m.panel("glass", w, u + (s - TOP_W) / 2, vf + TOP_SILL, TOP_W, TOP_H, .02, GLASS)
                continue
            if k in bbays:
                kind = ctx["bkind"] if ctx["bkind"] != "mixed" else ("glazed" if rng(b.id, "bk", tag, f, k).random() < .45 else "open")
                rk = "solid" if rng(b.id, "br", tag, f, k).random() < .7 else "metal"
                balcony(m, w, u + BALC_M, vf, s - 2 * BALC_M, BALC_D, 0, kind, None,
                        rk, ctx["band"] if rk == "solid" else None, ctx["slab"], h=min(st - .12, 2.8))
                continue
            if k in sbays:
                m.panel(mat, w, u + .22, vf + .06, s - .44, st - .34, .045, ctx["strip"])
                m.panel("glass", w, u + (s - STRIP_W) / 2, vf + .95, STRIP_W, 1.5, .06, GLASS)
                continue
            if ctx["ins"] > 0 and rng(b.id, "ins", tag, f, k).random() < ctx["ins"]:
                tint = rng(b.id, "insc", tag, f, k).choice(style.INSULATION)
                fmix = rng(b.id, "insf", tag, f, k).uniform(.14, .26)
                patch(m, w, u + .05, u + s - .05, vf + .02, vf + st - .14,
                      _ins_col(col, tint, fmix), .05)
                m.panel("glass", w, u + (s - 1.2) / 2, vf + 1.0, 1.2, 1.35, .08, GLASS)
                if rng(b.id, "ac", tag, f, k).random() < .3: ac_unit(m, w, u + .1, vf + .15)
                continue
            if dets[k]:
                ops.append(Opening(u + (s - wW) / 2, vf + SILL, wW, WIN_H, .15))
                if rng(b.id, "ac", tag, f, k).random() < .07: ac_unit(m, w, u + .12, vf + .18)
                if not ctx["bare"] and rng(b.id, "dish", tag, f, k).random() < .05: satellite(m, w, u + s - .72, vf + st - .8)
            else:                                            # cheap bay: two dark panes, wall mullion between
                pw = (wW - .16) / 2
                for pu in (u + (s - wW) / 2, u + (s + wW) / 2 - pw):
                    m.panel("glass", w, pu, vf + SILL, pw, WIN_H, .035, GLASS)
    m.wall(mat, w, ops, color=col)
    for o in ops: window(m, w, o.u, o.v, o.w, o.h, 0, ctx["wstyle"], None)
    if ctx["bare"] and w.L > 5:
        for k in range(1, n): m.block(mat, w, k * s - RIB_W / 2, g + .02, RIB_W, v1 - CORNICE_H - g - .02, 0, RIB_OUT, ctx["rib"])
    m.panel(mat, w, 0, 0, w.L, g, PLINTH_N, ctx["col2"])
    m.block(mat, w, 0, v1 - CORNICE_H, w.L, CORNICE_H, 0, CORNICE_OUT, ctx["trim"])


# ---------------------------------------------------------------- stair / lift core above the roof
def _core(m, b, ctx, ring, z1, lod):
    r = rng(b.id, "core")
    P = Polygon(_ccw(ring)); c = P.representative_point()
    R = list(P.exterior.coords)[:-1]
    i = max(range(len(R)), key=lambda k: math.dist(R[k], R[(k + 1) % len(R)]))
    dx, dy = R[(i + 1) % len(R)][0] - R[i][0], R[(i + 1) % len(R)][1] - R[i][1]
    L = math.hypot(dx, dy) or 1; dx, dy = dx / L, dy / L
    nx, ny = -dy, dx
    cw, cd = 3.4 + r.random() * 1.4, 3.0 + r.random() * 1.2
    ch = 2.3 + r.random() * 1.3
    deg = math.degrees(math.atan2(dy, dx))
    fmat = "flat" if lod == 2 else ctx["mat"]
    m.box(fmat, (c.x, c.y, z1 + ch / 2), (cw, cd, ch), deg, ctx["col"], bottom=False)
    m.box(fmat, (c.x, c.y, z1 + ch + .06), (cw + .26, cd + .26, .12), deg, ctx["trim"], bottom=False)
    if lod == 2: return
    for sgn in (1, -1):                                # narrow windows on the two long sides
        fx, fy = c.x + nx * sgn * (cd / 2 + .02), c.y + ny * sgn * (cd / 2 + .02)
        wdx, wdy = (-dx, -dy) if sgn > 0 else (dx, dy)
        wf = Wall((fx - wdx * cw / 2, fy - wdy * cw / 2), (fx + wdx * cw / 2, fy + wdy * cw / 2), z1, z1 + ch)
        for su in (-.85, .85): m.panel("glass", wf, cw / 2 + su - .28, .75, .56, 1.45, .02, GLASS)
    ex, ey = c.x + dx * (cw / 2 + .02), c.y + dy * (cw / 2 + .02)   # door on one end
    wf = Wall((ex - nx * cd / 2, ey - ny * cd / 2), (ex + nx * cd / 2, ey + ny * cd / 2), z1, z1 + ch)
    m.panel("door", wf, cd / 2 - .48, .02, .96, 2.05, .02, DOOR)
    if lod == 0:
        vent(m, c.x + cw / 4, c.y + cd / 4, z1 + ch + .12)
        m.tube("metal_dark", [(c.x - cw / 3, c.y - cd / 4, z1 + ch + .12), (c.x - cw / 3, c.y - cd / 4, z1 + ch + 2.9)], .025, 5)


# ---------------------------------------------------------------- one volume
def _balc_walls(pairs, key):
    """tags of the longest walls that carry a stacked-balcony column (2, sometimes 3). pairs: [(L, tag)]"""
    cand = sorted(((L, k) for L, k in pairs if L > 6), reverse=True)
    bt = {k for _, k in cand[:2]}
    if len(cand) > 2 and cand[2][0] > 12 and rng(*key).random() < .4: bt.add(cand[2][1])
    return bt


def _volume(b, m, lod, r, ctx, ring, holes, z0, z1, lv, edges=None, main=None):
    walls = list(_walls_of(ring, z0, z1, holes))
    def party(k): return bool(edges) and k < len(ring) and edges[k]["party"] > .5
    def road(k):
        e = edges[k] if edges and k < len(ring) else None
        return bool(e and (e is main or (e.get("road_dist") or 99) < 45))
    # balcony columns: the longest walls, road-facing ones first
    bt = _balc_walls([(walls[k].L + (8.0 if road(k) else 0.0), k)
                      for k in range(min(len(ring), len(walls))) if not party(k) and walls[k].L > 6],
                     (b.id, "bw"))
    for k, w in enumerate(walls):
        if party(k) or w.L < 1.2:
            m.wall(ctx["mat"], w, color=ctx["col"])
            if w.L >= 1.2 and lod < 2: m.panel(ctx["mat"], w, 0, 0, w.L, ctx["g"], PLINTH_N, ctx["col2"])
            continue
        pois = [(p["at"], p.get("name")) for p in b.pois or [] if edges and k < len(ring) and edges[k] and p["edge"] == k and _lv0(p) and ctx["shops_ok"]]
        ents = [en["at"] for en in (b.entrances or []) if main and edges and k < len(ring) and edges[k] is main and en["edge"] == k]
        e = edges[k] if edges and k < len(ring) else None
        pdet = .34 if e and (e is main or (e.get("road_dist") or 99) < 45) else .15
        _face(m, b, w, ctx, k, pois, ents, lod, pdet=pdet, balc=k in bt)
    flat_roof(m, _Shim(ring, holes), z1, lod, r, parapet=.45, color=ctx["roof"], details=False)


def _volume_far(b, m, ctx, ring, holes, z0, z1, shrink=0.0, maxv=36):
    """lod 2: one flat-coloured prism + roof (+ a small core block)."""
    q = _simp(ring, holes, maxv)
    if shrink:
        q2 = q.buffer(-shrink, join_style=2)
        if not q2.is_empty and q2.area > 4: q = q2
    m.prism("flat", list(q.exterior.coords)[:-1], z0, z1, [list(h.coords)[:-1] for h in q.interiors],
            color=ctx["col"], top_color=ctx["roof"])


# ---------------------------------------------------------------- parts of a building
def _ptop(b, p, st):
    """absolute top z of a part."""
    return b.zg + (float(p["height"]) if p.get("height") and p["height"] > 1 else (p.get("levels") or 1) * st)


def _annex(m, b, ctx, r, g, ah, i, others, lod, maxv=36):
    """low mass filling a stretch of the outline that no part covers, so the footprint stays closed."""
    z1a = b.zg + ah
    if lod == 2:
        q = g.buffer(-.05, join_style=2)
        for q2 in ([q] if q.geom_type == "Polygon" else list(getattr(q, "geoms", []))):
            if q2.is_empty or q2.geom_type != "Polygon" or q2.area < 4: continue
            _volume_far(b, m, ctx, list(q2.exterior.coords)[:-1], [list(hh.coords)[:-1] for hh in q2.interiors], b.z0, z1a, maxv=maxv)
        return
    rr = _ccw(list(g.exterior.coords)[:-1]); holes = [list(hh.coords)[:-1] for hh in g.interiors]
    lv_a = max(1, round(ah / 2.9))
    ca = dict(ctx, lv=lv_a, st=ah / lv_a, noent=True)
    segs = [[tuple(q2[:2]) for q2 in o] + [tuple(o[0][:2])] for o in others]
    for k, w in enumerate(_walls_of(rr, b.z0, z1a, holes)):
        if _shared(w, segs): w = w.sub(0, w.L, n=-.05)     # on a part's wall: pushed into the annex
        _face(m, b, w, ca, -100000 - i * 100 - k, [], [], lod, pdet=.12, balc=False)
    flat_roof(m, _Shim(rr, holes), z1a, lod, r, parapet=.4, color=ctx["roof"], details=False)


def _part(b, m, lod, r, ctx, p, i, others, st_main, edges, ring):
    rr = _ccw(p["ring"]); holes = [list(h) for h in (p.get("holes") or [])]
    z0 = b.z0
    z1 = _ptop(b, p, st_main)
    lv = max(1, int(p.get("levels") or round((z1 - b.zg) / st_main)))
    c2 = dict(ctx, lv=lv, st=(z1 - b.zg) / lv)
    segs = [[tuple(q[:2]) for q in o] + [tuple(o[0][:2])] for o in others]
    walls = list(_walls_of(rr, z0, z1, holes))
    bt = _balc_walls([(w.L, k) for k, w in enumerate(walls)], (b.id, "bw", i))
    for k, w in enumerate(walls):
        if w.L < 1.2:
            m.wall(c2["mat"], w, color=c2["col"]); continue
        if _shared(w, segs):                          # coincides with a neighbour part: plain, pushed in
            m.wall(c2["mat"], w.sub(0, w.L, n=-(.02 + .025 * i)), color=c2["col"]); continue
        pois = []
        for rec in (b.pois or []):
            if not _lv0(rec) or not ctx["shops_ok"]: continue
            hit = _match(rec, edges, ring, w)
            if hit: pois.append(hit)
        ents = [u[0] for u in (_match(en, edges, ring, w, 3.0) for en in (b.entrances or [])) if u]
        _face(m, b, w, c2, -1 - i * 1000 - k, pois, ents, lod, pdet=.16, balc=k in bt)
    flat_roof(m, _Shim(rr, holes), z1, lod, r, parapet=.45, color=c2["roof"], details=False)
    return rr, z1


# ---------------------------------------------------------------- entry point
def build(b, m, lod, r, P):
    lv = max(2, int(P.get("levels") or b.levels or 10))
    z1 = b.zg + float(P.get("height") or b.height or lv * 2.85)
    st = (z1 - b.zg) / lv
    bare = P.get("style") == "bare" or (P.get("wall_color") is None and rng(b.id, "t", "bare").random() < .45)
    col = P.get("wall_color") or rng(b.id, "t", "col").choice(BARE if bare else RENOV)
    if not bare and not P.get("wall_color"):
        col = _mix(col, "#eae5d9", rng(b.id, "t", "lt").uniform(.2, .5))   # sun-bleached cream walls
    ctx = dict(
        mat="concrete" if bare else "plaster",
        col=col, col2=P.get("wall_color2") or _dark(col, .78),
        rib=_dark(col, 1.12) if bare else _dark(col, .9),
        trim=_dark(col, .88), strip=P.get("accent") or (_dark(col, .72) if bare else _dark(col, .5)),
        band=(BAND_TAN if _lum(col) >= .68 else _dark(col, .74)) if not bare else _dark(col, .86),
        roof=P.get("roof_color") or ROOF,
        g=b.zg - b.z0, st=st, lv=lv,
        bare=bare,
        balc=P.get("balcony", "mixed") != "none",
        bkind={"open": "open", "glazed": "glazed"}.get(P.get("balcony"), "mixed"),
        slab="#b5b1a8",
        strip_p=.0 if rng(b.id, "t", "nostrip").random() < .25 else (.16 if bare else .3),
        ins=P.get("insulated") if P.get("insulated") is not None else (0.0 if bare else rng(b.id, "t", "ins").random() * .12),
        wstyle=P.get("window") or ("white" if not bare else rng(b.id, "t", "ws").choice(["white", "white", "brown", "dark"])),
        shops_ok=P.get("shops", True),
        shopfront=len(b.pois or []) >= 4 and (P.get("shops", True)),
    )
    edges = {e["i"]: e for e in b.edges}
    ring = [tuple(q[:2]) for q in b.ring]
    ps = sorted(b.parts or [], key=lambda p: p["id"])
    tops = [_ptop(b, p, st) for p in ps]
    lim2 = 140 * max(1, b["area"] / 1500)             # the checker's lod2 budget: keep prisms inside it
    mv = max(6, min(36, int((lim2 - 60) / max(1, 3 * len(ps))))) if ps else max(8, min(36, int((lim2 - 40) / 3)))
    if ps and max(tops) + 1.5 >= z1:                  # the parts explain the eaves: build them ...
        top, ring_t = b.zg, ring
        ah = min(7.0, max(3.2, min(t - b.zg for t in tops) * .55))   # annex height: low wing
        try:                                          # ... plus a low annex where no part covers the outline
            from shapely.ops import unary_union
            miss = Polygon(ring, [list(h) for h in (b.holes or [])]).difference(
                unary_union([Polygon(p["ring"], [list(h) for h in (p.get("holes") or [])]) for p in ps]))
        except Exception:
            miss = None
        if miss is not None and not miss.is_empty:
            for j, g in enumerate([miss] if miss.geom_type == "Polygon" else list(getattr(miss, "geoms", []))):
                if g.is_empty or g.geom_type != "Polygon" or g.area < 12: continue
                _annex(m, b, ctx, r, g, ah, j, [p["ring"] for p in ps], lod, maxv=mv)
        others = [[tuple(q[:2]) for q in p["ring"]] for p in ps]
        for i, p in enumerate(ps):
            rr = _ccw(p["ring"]); holes = [list(h) for h in (p.get("holes") or [])]
            if lod == 2:
                _volume_far(b, m, ctx, rr, holes, b.z0, tops[i], shrink=.02 + .025 * i, maxv=mv)
            else:
                rr, _ = _part(b, m, lod, r, ctx, p, i, [o for j, o in enumerate(others) if j != i], st, edges, ring)
            if tops[i] > top: top, ring_t = tops[i], rr
    elif lod == 2:
        _volume_far(b, m, ctx, ring, b.holes or [], b.z0, z1, maxv=mv)
        _core(m, b, ctx, ring, z1, 2)
        m.cover(b["id"]); return
    else:
        _volume(b, m, lod, r, ctx, ring, b.holes or [], b.z0, z1, lv, edges=edges, main=b.main_edge())
        top, ring_t = z1, ring
    _core(m, b, ctx, ring_t, top, lod)
    m.cover(b["id"])