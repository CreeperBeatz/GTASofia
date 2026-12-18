"""A building from a measured facade spec (see SCHEMA.md): build_spec(S, b, m, lod, r). Lod 0 cuts every opening, lod 1 draws glass panels, lod 2 plain coloured walls."""
import math
from shapely.geometry import Polygon
from ks import Wall, Opening, rng
from parts.roofs import flat_roof

GLASS = ("#6c7f90", "#62758a", "#758797", "#5b6b7b", "#7d8d98")
BLIND = ("#d9d6cc", "#cfcbbf", "#c5beb0")
RAILGLASS, RAIL, SLAB = "#56616b", "#4b5055", "#d8d6d0"
MATS = {"plaster", "plaster_rough", "concrete", "concrete_panel", "brick", "clinker", "stone", "tiles", "metal", "metal_dark", "wood", "glass", "glass_curtain", "glass_shop", "pvc", "flat"}

def _l(v): return list(v) if isinstance(v, (list, tuple)) else [v]
def items(gs):
    """Groups -> single things [(x, z, group)]."""
    return [(float(x), float(z), g) for g in gs or [] for z in _l(g.get("z", 0)) for x in _l(g["x"])]
def _mul(c, f): h = c.lstrip("#"); return "#%02x%02x%02x" % tuple(max(0, min(255, int(int(h[i:i + 2], 16) * f))) for i in (0, 2, 4))
def _mix(a, b, t): a, b = a.lstrip("#"), b.lstrip("#"); return "#%02x%02x%02x" % tuple(int(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))

TEX = dict(plaster=.67, plaster_rough=.68, concrete_panel=.62, concrete=.67, clinker=.68, stone=.68, brick=.54)      # mean reflectance of the textures: colours are measured, so it is divided out
def _lift(mat, c):
    t = TEX.get(mat)
    if not t or not isinstance(c, str): return c
    h = c.lstrip("#"); o = []
    for i in (0, 2, 4): v = int(h[i:i + 2], 16) / 255; l = min(1., (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) / t); o.append(round(255 * (l * 12.92 if l <= .0031308 else 1.055 * l ** (1 / 2.4) - .055)))
    return "#%02x%02x%02x" % tuple(o)
class _M:
    """The mesh, with measured colours kept true on textured materials."""
    def __init__(s, m): s.m = m
    def wall(s, mat, w, op=(), color=None, **k): return s.m.wall(mat, w, op, color=_lift(mat, color), **k)
    def panel(s, mat, w, u, v, a, b, d, color=None, *r, **k): return s.m.panel(mat, w, u, v, a, b, d, _lift(mat, color), *r, **k)
    def block(s, mat, w, u, v, a, b, d0, d1, color=None, *r, **k): return s.m.block(mat, w, u, v, a, b, d0, d1, _lift(mat, color), *r, **k)
    def __getattr__(s, n): return getattr(s.m, n)

class _Vol:
    """Stand-in for a building record: one volume."""
    def __init__(s, b, ring, top): s.id, s.ring, s.holes, s.z0, s.zg, s.z1, s.area, s.b = b.id, ring, [], b.z0, b.zg, b.zg + top, Polygon(ring).area, b; s.levels, s.edges, s.pois, s.entrances, s.name, s.kind = b.levels, [], [], [], None, b.kind
    def poly(s): return Polygon(s.ring)
    def main_edge(s): return s.b.main_edge()

class F:
    """One stretch of a wall: outline wall i from x0 to x1. u = x - x0, v = z + dz."""
    def __init__(s, m, w, x0, dz, lod, r, color, mat, glass=None): s.glass = glass; s.m, s.w, s.x0, s.dz, s.lod, s.r, s.color, s.mat = _M(m), w, x0, dz, lod, r, color, mat
    def fit(s, x, z, wd, h):
        """Clipped to the wall -> (u, v, w, h) or None."""
        u0, u1, v0, v1 = max(x - s.x0, .03), min(x - s.x0 + wd, s.w.L - .03), max(z + s.dz, .02), min(z + s.dz + h, s.w.H - .03)
        return (u0, v0, u1 - u0, v1 - v0) if u1 - u0 > min(.25, wd * .6) and v1 - v0 > .1 else None
    def pane(s, w, u, v, wd, h, g, n, mat="glass"):
        """Frame, bars and glass in an opening whose glass sits n metres out (negative = in)."""
        m, r = s.m, s.r; f, c = min(.07, wd / 8), g.get("frame") or "#e6e4de"; cm = "metal_dark" if sum(int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) < 330 else "pvc"; k = n + .035
        m.panel(mat, w, u, v, wd, h, n, g["glass"] if isinstance(g.get("glass"), str) else _mul(s.glass, r.uniform(.8, 1.2)) if s.glass else r.choice(GLASS))
        for a, b, p, q in ((u, v, wd, f), (u, v + h - f, wd, f), (u, v + f, f, h - 2 * f), (u + wd - f, v + f, f, h - 2 * f)): m.panel(cm, w, a, b, p, q, k, c)
        cs = g.get("cols") or max(1, round(wd / .9)); cs = [i / cs for i in range(1, int(cs))] if not isinstance(cs, list) else cs
        for t in cs: m.panel(cm, w, u + wd * t - f * .4, v + f, f * .8, h - 2 * f, k, c)
        for t in _l(g.get("rows") or []):
            if .05 < t < .95: m.panel(cm, w, u + f, v + h * t - f * .4, wd - 2 * f, f * .8, k + .004, c)
        if g.get("blinds", True) and h < 2.6 and r.random() < .16: bh = (h - 2 * f) * r.choice((.25, .4, .6, 1)); m.panel("fabric", w, u + f, v + h - f - bh, wd - 2 * f, bh, n + .012, r.choice(BLIND))
    def rail(s, w, u, v, wd, kind, color, n, h=1.05):
        m = s.m
        if kind in (None, "none"): return
        if kind == "solid": m.block("plaster", w, u, v, wd, h, n - .08, n, color or s.color); return
        if kind == "glass": m.panel("glass", w, u, v + .08, wd, h - .12, n - .02, color or RAILGLASS); m.panel("glass", _back(w), w.L - u - wd, v + .08, wd, h - .12, -n + .03, color or RAILGLASS)
        else:
            k = min(36, max(2, round(wd / .16)))
            for i in range(k): m.panel("metal_dark", w, u + (i + .3) * wd / k, v + .06, .03, h - .1, n - .02, color or RAIL)
        m.block("metal_dark", w, u, v + h - .05, wd, .05, n - .05, n, color if kind == "metal" and color else RAIL)
    def opening(s, kind, x, z, g):
        """-> Opening and the drawing of what is in it."""
        q = s.fit(x, z, g["w"], g["h"])
        if not q: return None
        u, v, wd, h = q; m, w = s.m, s.w
        if kind == "recesses":
            D = min(float(g.get("depth") or 1.2), 2.2); bc = g.get("color") or _mul(s.color, .92); o = Opening(u, v, wd, h, D)
            def draw():
                B = w.sub(u, u + wd, w.z0 + v, w.z0 + v + h, -D); L = []
                for t in g.get("inner") or []:
                    for ix in _l(t["x"]):
                        a, c = max(.04, ix), max(.02, float(t.get("z") or 0)); p = min(t["w"], wd - a - .04); e = min(t["h"], h - c - .04)
                        if p > .25 and e > .3: L.append((a, c, p, e, t))
                m.wall("plaster" if D > .3 else s.mat, B, [Opening(a, c, p, e, .1) for a, c, p, e, _ in L], color=bc)
                for a, c, p, e, t in L: s.pane(B, a, c, p, e, dict(frame=g.get("frame") or "#3b3f44", blinds=False) | t, -.08)
                if g.get("glazed"): s.pane(w, u, v + .02, wd, h - .04, dict(frame=g.get("frame") or "#e6e4de", cols=max(2, round(wd / .85)), rows=[.36], blinds=False), -.06)
                elif D > .4: s.rail(w, u, v, wd, g.get("rail"), g.get("rail_color"), 0. if not g.get("slab") else g["slab"][0] - .04)
                if g.get("slab"): so, sh, sc = g["slab"]; m.block("plaster", w, u - min(.2, so), v - sh, wd + 2 * min(.2, so), sh, 0, so, sc, True)
            return o, draw
        d = .1 if kind == "shops" else .16; o = Opening(u, v, wd, h, d)
        def draw():
            if kind == "doors" and not g.get("glass"): m.panel("door", w, u, v, wd, h, -.12, g.get("color") or "#5a5048"); return
            s.pane(w, u, v, wd, h, dict(g, frame=g.get("frame") or g.get("color") or "#44484c", blinds=False) if kind != "windows" else g, -d + .03, "glass" if kind != "shops" else "glass_shop")
            if kind == "windows" and g.get("sill", True): m.block("metal", w, u - .04, v - .04, wd + .08, .04, 0, .06, g.get("sill_color") or _mul(s.color, .95))
        return o, draw
    def draw(s, W):
        m, w, lod = s.m, s.w, s.lod
        if lod == 2:
            m.wall("flat", w, color=_avg(s, W))
            for k, (x, z, g) in enumerate(items(W.get("zones"))):
                q = s.fit(x, z, g["w"], g["h"])
                if q and q[2] * q[3] > 14: m.panel("flat", w, *q, .05 + .02 * k + min(.4, g.get("out") or 0), g["color"])
            return
        mt = lambda a: a if a in MATS else "plaster"; Z = items(W.get("zones")); flat = [(x, z, g) for x, z, g in Z if (g.get("out") or 0) <= .05]
        if lod == 1:
            m.wall(mt(s.mat), w, color=s.color)
            for k, (x, z, g) in enumerate(flat):
                q = s.fit(x, z, g["w"], g["h"]); q and m.panel(mt(g.get("mat") or s.mat), w, *q, .03 + .008 * k, g["color"])
            n = .04 + .008 * len(flat)
            for kind in ("recesses", "shops", "doors", "windows"):
                for x, z, g in items(W.get(kind)):
                    q = s.fit(x, z, g["w"], g["h"])
                    if not q: continue
                    c = s.glass or GLASS[0] if kind != "recesses" else _mix(_mul(g.get("color") or s.color, .6), GLASS[3], .45) if (g.get("depth") or 1) > .4 else g.get("color") or s.color
                    m.panel("glass" if kind in ("windows", "shops") else "plaster", w, *q, n + (.02 if kind == "recesses" and (g.get("depth") or 1) <= .4 else .03 if kind != "recesses" else .02), c)
                    if g.get("slab"): so, sh, sc = g["slab"]; m.block("plaster", w, q[0], q[1] - sh, q[2], sh, 0, so + .08, sc)
        else:
            R = [t for t in (s.opening(k, x, z, g) for k in ("recesses", "shops", "doors", "windows") for x, z, g in items(W.get(k))) if t]
            cut = {id(o) for o in m.wall(mt(s.mat), w, [o for o, _ in R], color=s.color)}
            for o, f in R:
                if id(o) in cut: f()
            for k, (x, z, g) in enumerate(flat):                                 # colour fields: a skin 2 cm in front, with the same openings
                q = s.fit(x, z, g["w"], g["h"])
                if not q: continue
                u, v, wd, h = q; B = w.sub(u, u + wd, w.z0 + v, w.z0 + v + h, .02 + .006 * k); L = [Opening(o.u - u, o.v - v, o.w, o.h, .03 + .006 * k) for o, _ in R if id(o) in cut and o.u < u + wd and o.u + o.w > u and o.v < v + h and o.v + o.h > v]
                L = [Opening(max(0, o.u), max(0, o.v), min(o.u + o.w, wd) - max(0, o.u), min(o.v + o.h, h) - max(0, o.v), o.depth) for o in L]; m.wall(mt(g.get("mat") or s.mat), B, L, color=g["color"])
        for x, z, g in Z:
            t = g.get("out") or 0
            if t <= .05: continue
            q = s.fit(x, z, g["w"], g["h"]); over = z + g["h"] + s.dz > s.w.H + .02 and -.3 < x - s.x0 and x - s.x0 + g["w"] < s.w.L + .3
            if over: q = (x - s.x0, max(z + s.dz, .02), g["w"], z + s.dz + g["h"] - max(z + s.dz, .02))      # signs and letters may stand above the roof edge
            if q: m.block(mt(g.get("mat") or "plaster"), w, *q, g.get("from_wall", 0), min(t, 2.5), g["color"], True)
        for x, z, g in items(W.get("balconies")):
            q = s.fit(x, z, g["w"], g.get("h") or 2.6)
            if not q: continue
            u, v, wd, h = q; D = min(float(g.get("depth") or 1.2), 2.2); sh, sc = g.get("slab") or (.16, SLAB)
            m.block("concrete", w, u, v - sh, wd, sh, 0, D, sc, True)
            if lod == 1: m.block("plaster", w, u, v, wd, h if g.get("kind") == "glazed" else 1.0, 0, D, _mix(g.get("color") or s.color, GLASS[0], .4) if g.get("kind") == "glazed" or g.get("rail") == "glass" else g.get("color") or s.color); continue
            A, B2 = _side(w, u, D, 0), _side(w, u + wd, D, 1); fr = w.sub(u, u + wd, None, None, D)
            if g.get("kind") == "glazed":
                pc = g.get("color") or s.color
                for W2, L in ((fr, wd), (A, D), (B2, D)): m.panel("plaster", W2, 0, v, L, .95, 0, pc); s.pane(W2, 0, v + .95, L, h - .95, dict(frame=g.get("frame") or "#e6e4de", cols=max(1, round(L / .85)), blinds=False), .0)
                m.block("plaster", w, u, v + h, wd, .06, 0, D, sc)
            else:
                for W2, L in ((fr, wd), (A, D), (B2, D)): s.rail(W2, 0, v, L, g.get("rail") or "metal", g.get("rail_color") or (g.get("color") if g.get("rail") == "solid" else None), 0)
        if lod == 0:
            from parts.clutter import ac_unit, satellite
            for x, z in W.get("ac") or []:
                q = s.fit(x, z, .8, .6); q and ac_unit(m, w, q[0], q[1], s.r)
            for x, z in W.get("dish") or []:
                q = s.fit(x, z, .8, .6); q and satellite(m, w, q[0], q[1], s.r)
def _back(w): return Wall(w.q, w.p, w.z0, w.z1)
def _side(w, u, D, right): a, b = w.p + w.d * u, w.p + w.d * u + w.n * D; return Wall(b, a, w.z0, w.z1) if not right else Wall(a, b, w.z0, w.z1)
def _avg(s, W):
    """Far away the windows melt into the wall: mix their colour in, so nothing changes its brightness."""
    a = sum(g["w"] * g["h"] for k in ("windows", "recesses", "shops") for *_, g in items(W.get(k))); return _mix(s.color, s.glass or GLASS[3], min(.55, .8 * a / max(1., s.w.L * s.w.H)))

def _rects(R):
    """Few rectangles (in the direction of the longest wall) that cover the outline -> [(4 corners)], counter-clockwise."""
    n = len(R); p, q = max(((R[i], R[(i + 1) % n]) for i in range(n)), key=lambda e: math.dist(*e)); a = math.atan2(q[1] - p[1], q[0] - p[0]); c, s = math.cos(a), math.sin(a); T = [(x * c + y * s, -x * s + y * c) for x, y in R]; g = Polygon(T).buffer(0)
    def lines(v):
        o = []
        for t in sorted(v):
            if not o or t - o[-1][-1] > .6: o.append([t])
            else: o[-1].append(t)
        o = [sum(k) / len(k) for k in o]; return o if len(o) <= 14 else [o[round(i * (len(o) - 1) / 13)] for i in range(14)]
    X, Y = lines([t[0] for t in T]), lines([t[1] for t in T]); C = []
    for i in range(len(X)):
        for j in range(i + 1, len(X)):
            for k in range(len(Y)):
                for l in range(k + 1, len(Y)):
                    A = (X[j] - X[i]) * (Y[l] - Y[k]); B = Polygon([(X[i], Y[k]), (X[j], Y[k]), (X[j], Y[l]), (X[i], Y[l])])
                    if A > 4 and B.intersection(g).area > .95 * A: C.append(B)
    o, rest = [], g
    while C and rest.area > .03 * g.area and len(o) < 8:
        b = max(C, key=lambda k: k.intersection(rest).area + .02 * k.area)
        if b.intersection(rest).area < .02 * g.area: break
        o.append(b); rest = rest.difference(b.buffer(.05))
    return [[(x * c - y * s, x * s + y * c) for x, y in list(b.exterior.coords)[:4]] for b in o]
def _hip(m, R, z, lod, pitch, oh, color, chimneys=0, kind="hipped"):
    """Hipped (or gabled) roof on any outline: one roof per rectangle, they run into each other. The project's pitched_roof leaves gaps on outlines with corners that point inwards."""
    mat = "roof_tile" if lod < 2 else "flat"; t = math.tan(math.radians(pitch)); m.polygon("flat", R, z - .03, (), _mul(color, .8)); Q = _rects(R)
    for q in Q:
        if math.dist(q[0], q[1]) < math.dist(q[1], q[2]): q = q[1:] + q[:1]
        L, B = math.dist(q[0], q[1]), math.dist(q[1], q[2]); d, e = [(q[1][k] - q[0][k]) / L for k in (0, 1)], [(q[2][k] - q[1][k]) / B for k in (0, 1)]; P = lambda u, v, h: (q[0][0] + d[0] * u + e[0] * v, q[0][1] + d[1] * u + e[1] * v, z + h)
        a, b, c, f = P(-oh, -oh, 0), P(L + oh, -oh, 0), P(L + oh, B + oh, 0), P(-oh, B + oh, 0); r = B / 2 + oh; i = r - oh if kind == "hipped" else -oh; g, k = P(min(i, L / 2 - .01), B / 2, r * t), P(max(L - i, L / 2 + .01), B / 2, r * t)
        m.quad(mat, a, b, k, g, color); m.quad(mat, c, f, g, k, color)
        for tri in ((b, c, k), (f, a, g)): m.tri(mat if kind == "hipped" else "plaster", tri, color=color if kind == "hipped" else "#d8d0c0")
        if lod < 2 and oh > .05:
            D = lambda p: (p[0], p[1], p[2] - .16)
            for p, o in ((a, b), (b, c), (c, f), (f, a)): m.quad("flat", D(p), D(o), o, p, "#5b4a40")
            m.quad("flat", D(f), D(c), D(b), D(a), "#8a7767")
    if lod == 0 and Q:
        q = max(Q, key=lambda q: Polygon(q).area); L, B = math.dist(q[0], q[1]), math.dist(q[1], q[2]); rot = math.degrees(math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]))
        for j in range(chimneys): u, v = (j + .8) / (chimneys + .6), .36 + .28 * (j % 2); x, y = [q[0][k] + (q[1][k] - q[0][k]) * u + (q[2][k] - q[1][k]) * v for k in (0, 1)]; h = z + (min(L, B) * .36) * t + .9; m.box("plaster", (x, y, (z + h) / 2), (.7, .55, h - z), rot, "#cfcac0"); m.box("flat", (x, y, h + .05), (.85, .7, .12), rot, "#9a9287")
def build_spec(S, b, m, lod, r, P=None):
    walls = S["walls"]; R = [tuple(p) for p in b.ring]; n = len(R); dz = b.zg - b.z0; tops = [w["top"] for w in walls.values() if w.get("top")]; H = max(tops) if tops else b.z1 - b.zg
    dom = max(walls.values(), key=lambda w: (bool(w.get("seen")), w.get("conf", 0))); V = S.get("volumes") or [dict({"parapet": S.get("parapet", .5)}, ring=R, top=H, **(S.get("roof") or {}))]
    for q in V:
        ring = [tuple(p) for p in q["ring"]]; T = q["top"]
        for k in range(len(ring)):
            a, c = ring[k], ring[(k + 1) % len(ring)]; i, x0 = _on(R, a, c); w = Wall(a, c, b.z0, b.zg + T)
            if w.L < .05: continue
            W = walls.get(str(i)) or {}; f = F(m, w, x0, dz, lod, rng(b.id, "facade", k), W.get("color") or q.get("color") or dom["color"], W.get("mat") or dom.get("mat") or "plaster", W.get("glass") or dom.get("glass")); f.draw(W if i is not None else {})
        v = _Vol(b, ring, T); rc = q.get("roof_color")
        if q.get("roof") in ("hipped", "gabled"): _hip(m, ring, b.zg + T, lod, q.get("pitch", 25), q.get("overhang", .4), rc or "#a8573f", q.get("chimneys", 0), q["roof"])
        elif lod == 2 or not (q.get("details", S.get("roof_details"))):             # only what was seen: deck and rim, no invented stair houses
            pa = q.get("parapet", .5) if lod < 2 else 0; m.polygon("roof_bitumen" if lod < 2 else "flat", ring, b.zg + T - pa - .01, b.holes if ring == R else (), rc or "#77787a")
            if pa > .05 and lod < 2:
                for k in range(len(ring)):
                    w = Wall(ring[k], ring[(k + 1) % len(ring)], b.zg + T - pa, b.zg + T); rc2 = walls.get(str(_on(R, ring[k], ring[(k + 1) % len(ring)])[0]), {}).get("color") or dom["color"]
                    if w.L > .1: _M(m).panel("plaster", _back(w), 0, 0, w.L, pa, .22, rc2); m.quad("metal", (*w.p, b.zg + T), (*w.q, b.zg + T), (*(w.q - w.n * .22), b.zg + T), (*(w.p - w.n * .22), b.zg + T), "#8d8f90")
        else: flat_roof(m, v, b.zg + T - (.01 if lod == 2 else q.get("parapet", .5)), lod, r, 0 if lod == 2 else q.get("parapet", .5), rc, details=bool(q.get("details", S.get("roof_details", False))) and not S.get("attic"))
    A = S.get("attic")
    if A:
        g = Polygon(R).buffer(-A["inset"], join_style=2); g = max(getattr(g, "geoms", [g]), key=lambda x: x.area)
        if not g.is_empty and g.area > 20:
            g = g.simplify(.05); ring = list(g.exterior.coords)[:-1]; ring = ring if g.exterior.is_ccw else ring[::-1]; z0 = b.zg + H - .4; z1 = b.zg + A["top"]
            for k in range(len(ring)):
                w = Wall(ring[k], ring[(k + 1) % len(ring)], z0, z1); ww, wh, sp = A.get("win") or (1.8, 1.9, 3.2); nb = int((w.L - 1) / sp); G = dict(windows=[dict(x=[w.L / 2 + (i - (nb - 1) / 2) * sp - ww / 2 for i in range(nb)], z=[.45], w=ww, h=min(wh, z1 - z0 - .7), frame=A.get("frame") or "#3b3f44", cols=2, sill=False)]) if nb > 0 else {}
                F(m, w, 0, 0, lod, rng(b.id, "attic", k), A["color"], "plaster").draw(G)
            m.polygon("roof_bitumen" if lod < 2 else "flat", ring, z1 - .02, (), "#7d7f80")
            if A.get("rail") and A["rail"] != "none" and lod < 2:
                for k in range(n):
                    w = Wall(R[k], R[(k + 1) % n], b.zg + H, b.zg + H + 1.2)
                    if w.L > .6 and lod == 0: F(m, w, 0, 0, 0, r, A["color"], "plaster").rail(w, 0, 0, w.L, A["rail"], None, -.15, 1.0)
                    elif w.L > .6: m.panel("glass", w, 0, 0, w.L, 1.0, -.15, RAILGLASS)
def _on(R, a, c):
    """The outline wall that the edge a-c lies on, and where on it the edge starts."""
    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]; L = math.dist(p, q)
        if L < .05: continue
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); f = lambda t: ((t[0] - p[0]) * d[0] + (t[1] - p[1]) * d[1], abs((t[0] - p[0]) * d[1] - (t[1] - p[1]) * d[0])); (u0, e0), (u1, e1) = f(a), f(c)
        if max(e0, e1) < .15 and u1 > u0 and u0 > -.15 and u1 < L + .15: return i, max(0., u0)
    return None, 0.
