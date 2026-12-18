"""Structures: bridges (deck, walkways, railings, piers, abutments), underpasses (real floor below the
terrain, retaining walls, roof slab with portals, lamps) and metro entrances.

Heights and areas come from ks.roads (bridges(), piers(), under_area(), under_walls(), portals(), floor_z()),
the same data the car drives on: change shapes here, never positions or heights.
Long objects are cut into 3 m pieces; every piece is built by the cell that contains its middle."""
import math
import numpy as np
import mapbox_earcut as earcut
import shapely
from shapely.geometry import LineString
from ks import D, rng, ground, cell_box, surfaces
from ks import roads as R

import ground.terrain as T
T.DONE |= {"cut"}                                        # the open ramps have no ground of their own

TH, TH_FOOT = 1.0, 0.45                                  # deck thickness: road, footbridge
EDGE = 0.42                                              # height of the edge beam
RAIL_H = 1.1                                             # railing above the walkway
ROAD_Z, PAINT = 0.006, 0.022                             # same stack as carriageway.py / markings.py
CONC = ("#b6b2aa", "#aca8a0", "#c0bcb4", "#a29e96")      # sun-faded concrete
RAILCOL = "#5d6b60"                                      # grey-green railing paint
WALL_T = 0.35                                            # top width of a retaining wall
CAN_W, CAN_D, CAN_H = 4.4, 3.4, 2.9                      # metro canopy
SIGN_H = 2.5                                             # M sign post height
KERB_W, KERB_LIP = 0.28, 0.17                            # concrete plinth round the stair opening: width, top above the paving
MOUTH_DZ = 0.06                                          # stair mouth this far above the paving: the plinth wall above it reads as depth
LINING, MOUTH = "#55524d", "#2a2a2e"                      # worn plinth lining, stair mouth in shadow
SURF_DZ = {"carriageway": .0, "parking": .0, "tram_bed": .0, "pavement": .13, "path_paved": .13,
           "cycleway": .13, "steps": .13, "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06,
           "bare": .06, "building": .06, "water": -.6}   # surface height over the terrain, as in CONTRACT
V = lambda *a: np.array(a, float)


def _q(m, mat, a, b, c, d, color=None, want=None):
    """Quad with a known facing: want = direction the front face must look at."""
    a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
    if want is not None:
        want = np.asarray(want, float)
        if want.size == 2:
            want = np.array([want[0], want[1], 0.0])
        if float(np.dot(np.cross(b - a, c - a), want)) < 0:
            b, c = c, b
    m.quad(mat, a, b, c, d, color)


# ---------------------------------------------------------------- strips along a road
class Path:
    """Stations along a road with a cross-section frame: point(s, offset to the left, height)."""
    def __init__(s, p, inside):
        s.p, s.inside, s.n = p, inside, len(p) - 1
        s.keep = [inside((p[i, 0] + p[i + 1, 0]) / 2, (p[i, 1] + p[i + 1, 1]) / 2) for i in range(s.n)]
    def at(s, i, o, h): r = s.p[i]; return (r[0] - r[4] * o, r[1] + r[3] * o, r[2] + h)
    def lerp(s, t, o, h): r = [np.interp(t, s.p[:, 5], s.p[:, k]) for k in range(5)]; return (r[0] - r[4] * o, r[1] + r[3] * o, r[2] + h)
    def skin(s, m, mat, a, b, color=None, plan=False):
        """Surface between two section points a = (offset, height) and b; from left to right it faces up."""
        for i in range(s.n):
            if s.keep[i]:
                q = [s.at(i, *a), s.at(i, *b), s.at(i + 1, *b), s.at(i + 1, *a)]
                m.quad(mat, *q, color, [v[:2] for v in q] if plan else None)
    def paint(s, m, off, width, dash=None, color="#d8d8d4", s0=0.0, s1=1e9):
        """Line of road paint, dash = (line, gap)."""
        L = min(s1, s.p[-1, 5]); t = s0; on, gap = dash or (3.0, 0.0)
        while t < L - .2:
            u = min(L, t + on); a, b, c, d = (s.lerp(t, off + width / 2, PAINT), s.lerp(t, off - width / 2, PAINT), s.lerp(u, off - width / 2, PAINT), s.lerp(u, off + width / 2, PAINT))
            if s.inside((a[0] + c[0]) / 2, (a[1] + c[1]) / 2): m.quad("marking", a, b, c, d, color)
            t = u + gap


def lane_paint(path, m, r, trim=0.0):
    ls = R.lanes(r); w = r["width"]; e = path.p[-1, 5]
    if R._surf(r) == "cobble" or r["kind"] in ("service", "living_street", "residential") and w < 6: return
    for s in (1, -1): path.paint(m, s * (w / 2 - .22), .13, None, s0=trim, s1=e - trim)
    for (o, d), (o2, d2) in zip(ls, ls[1:]):
        c = (o + o2) / 2
        if d == d2: path.paint(m, c, .13, (3.0, 6.0))
        elif w >= 10: path.paint(m, c + .14, .13); path.paint(m, c - .14, .13)
        else: path.paint(m, c, .13)


# ---------------------------------------------------------------- bridges
def railing(m, path, off, h0, lod, kind="metal"):
    """Railing along the deck edge: posts every other station, hand rail and bars; motorways get a concrete parapet."""
    if kind == "parapet":
        path.skin(m, "concrete", (off + .12, h0 + .95), (off - .12, h0 + .95), CONC[1]); path.skin(m, "concrete", (off - .12, h0 + .95), (off - .2, h0), CONC[0]); path.skin(m, "concrete", (off + .2, h0), (off + .12, h0 + .95), CONC[0]); return
    if lod: path.skin(m, "metal", (off, h0 + RAIL_H), (off - .01, h0 + RAIL_H - .12), RAILCOL); path.skin(m, "metal", (off + .01, h0 + RAIL_H - .12), (off, h0 + RAIL_H), RAILCOL); return
    for h, t in ((RAIL_H, .04), (.82, .02), (.56, .02), (.3, .02)):
        z = h0 + h
        path.skin(m, "metal", (off + t, z), (off - t, z), RAILCOL); path.skin(m, "metal", (off - t, z), (off - t, z - 2 * t), RAILCOL); path.skin(m, "metal", (off + t, z - 2 * t), (off + t, z), RAILCOL)
    for i in range(path.n):
        if path.keep[i]:
            for f in (0, .5):
                a, b = np.array(path.at(i, off, h0)), np.array(path.at(i + 1, off, h0)); c = a + (b - a) * f; m.box("metal", (c[0], c[1], c[2] + RAIL_H / 2), (.06, .06, RAIL_H), math.degrees(math.atan2(path.p[i, 4], path.p[i, 3])), RAILCOL, bottom=False)


def bridge(b, m, lod, inside):
    r, w, l, rt = b["r"], b["w"], b["left"], b["right"]; path = Path(b["p"], inside); L = b["p"][-1, 5]
    if not any(path.keep): return
    m.cover(r["id"]); rail = r["kind"].startswith("rail")
    if b["kind"] == "rails":
        tracks(path, m, r); return
    foot = not rail and b["kind"] != "road"; th = TH_FOOT if foot else TH; A, B = w / 2 + l, -w / 2 - rt; hk = .13 if l > .2 or rt > .2 else .0
    surf = {"cobble": "cobble", "gravel": "gravel"}.get(R._surf(r), "asphalt") if b["kind"] == "road" else "ballast" if rail else "asphalt_old" if r["kind"] == "cycleway" else "paving_slab"
    path.skin(m, surf, (w / 2, ROAD_Z), (-w / 2, ROAD_Z), None if not foot else "#d5d2cb", plan=True)
    sides = {}
    for s, k in ((1, l), (-1, rt)):                      # kerb, walkway, edge beam: they end where another street joins
        sides[s] = side = Path(b["p"], inside); side.keep = [u and v for u, v in zip(path.keep, R.walk_keep(b, s))]; o0, o1 = s * w / 2, s * (w / 2 + k)
        if k > .2:
            side.skin(m, "kerb", *(((o0, 0), (o0, hk)) if s < 0 else ((o0, hk), (o0, 0)))); side.skin(m, "paving_slab" if k > .7 else "concrete", *(((o1, hk), (o0, hk)) if s > 0 else ((o0, hk), (o1, hk))), "#c9c6bf", plan=True)
        if k: side.skin(m, "concrete", *(((o1, -EDGE), (o1, hk + .02)) if s > 0 else ((o1, hk + .02), (o1, -EDGE))), CONC[0])
    for sg, k in ((1, l), (-1, rt)):                     # flat road surface where the walkway is left out
        if k:
            flat = Path(b["p"], inside); flat.keep = [u and not v for u, v in zip(path.keep, sides[sg].keep)]; i, o = sg * w / 2, sg * (w / 2 + k)
            flat.skin(m, surf, *(((o, ROAD_Z), (i, ROAD_Z)) if sg > 0 else ((i, ROAD_Z), (o, ROAD_Z))), None, plan=True); flat.skin(m, "concrete", *(((o, -EDGE), (o, ROAD_Z)) if sg > 0 else ((o, ROAD_Z), (o, -EDGE))), CONC[0])
    g = .9 if not foot else .25; X = max(.2, g)          # underside: thin edge, deep middle
    path.skin(m, "concrete", (B, -EDGE), (B + X, -EDGE - .08), CONC[3]); path.skin(m, "concrete", (B + X, -EDGE - .08), (B + X + .15, -th), CONC[1]); path.skin(m, "concrete", (B + X + .15, -th), (A - X - .15, -th), CONC[3])
    path.skin(m, "concrete", (A - X - .15, -th), (A - X, -EDGE - .08), CONC[1]); path.skin(m, "concrete", (A - X, -EDGE - .08), (A, -EDGE), CONC[3])
    for s, k in ((1, l), (-1, rt)):
        if not k: continue
        side = sides[s]
        railing(m, side, s * (w / 2 + k - .12), hk if k > .2 else 0, lod, "parapet" if r["kind"] in ("motorway", "trunk", "motorway_link", "trunk_link") else "metal")
    if b["kind"] == "road" and lod == 0: lane_paint(path, m, r)
    if rail: tracks(path, m, r)
    E = ends(b)                                          # abutments where the deck rests on the ground
    for k, d in ((0, 1), (-1, -1)):
        i = 0 if k == 0 else path.n; p = b["p"][i]
        if not E[k] or not inside(p[0], p[1]): continue
        zt = p[2] - .02; f = lambda s, o, z: (p[0] + p[3] * d * s - p[4] * o, p[1] + p[4] * d * s + p[3] * o, z)
        S, need = R.slab_of(r, 0 if k == 0 else 1) if b["kind"] == "road" else (0, 0); s1 = min(S - need + .1 if need else S + 3.4, L / 2); zb = [float(ground(*f(s, o, 0)[:2])) - .8 for s in (0, s1) for o in (A, B)]; low = min(zb)
        if foot and p[2] - float(ground(p[0], p[1])) > .6: stairs(m, p, d, w, lod); continue
        if foot: continue
        col = CONC[2]; q = lambda a, c, e, g_: _q(m, "concrete", *a, color=None)
        _q(m, "concrete", f(s1, A, low), f(s1, B, low), f(s1, B, zt - .5), f(s1, A, zt - .5), col, want=(p[3] * d, p[4] * d, 0))
        for o, sg in ((A, 1), (B, -1)):
            _q(m, "concrete", f(-.3, o, low), f(s1, o, low), f(s1, o, zt - .2), f(-.3, o, zt - .2), col, want=(-p[4] * sg, p[3] * sg, 0))


def ends(b):
    """Does the bridge rest on the ground at its first / last point? (False where the next bridge starts)"""
    p = b["p"]; o = {}
    for k in (0, -1):
        c = shapely.Point(p[k, 0], p[k, 1]); o[k] = not any(q["r"]["id"] != b["r"]["id"] and abs(q["p"][:, 0] - p[k, 0]).min() < 60 and LineString(q["p"][:, :2]).distance(c) < .6 for q in R.bridges())
    return o


def stairs(m, p, d, w, lod):
    """Steel stair down from the end of a raised footbridge."""
    z = p[2]; x, y = p[0], p[1]; u = V(-p[3] * d, -p[4] * d); n = V(-u[1], u[0]); g = float(ground(x + u[0] * 6, y + u[1] * 6)); h = z - g; run = h / .55; N = max(2, int(h / .17)) if lod == 0 else 1
    f = lambda s, o, zz: (x + u[0] * s + n[0] * o, y + u[1] * s + n[1] * o, zz); W = w / 2
    for i in range(N):
        s0, s1, zz = run * i / N, run * (i + 1) / N, z - h * (i + (1 if lod == 0 else 0)) / N; z2 = zz if lod == 0 else z - h
        _q(m, "concrete", f(s0, W, zz), f(s1, W, z2), f(s1, -W, z2), f(s0, -W, zz), CONC[0], want=(0, 0, 1))
        if lod == 0: _q(m, "concrete", f(s0, W, zz), f(s0, -W, zz), f(s0, -W, zz + h / N), f(s0, W, zz + h / N), CONC[3], want=u)
    for o in (W, -W):
        for s in (1, -1): _q(m, "metal", f(0, o, z - .35), f(run, o, g - .1), f(run, o, g + .2), f(0, o, z + .05), RAILCOL, want=n * s)
        m.tube("metal", [f(0, o, z + RAIL_H), f(run, o, g + RAIL_H)], .035, 4, RAILCOL)
        for k in range(int(run // 1.8) + 1): s = min(run, k * 1.8); zz = z - h * s / run; m.tube("metal", [f(s, o, zz), f(s, o, zz + RAIL_H)], .025, 4, RAILCOL, caps=False)


def tracks(path, m, r):
    g = {"1009": .52, "1435": .75}.get(str(r["tags"].get("gauge")), .75 if r["kind"] in ("rail", "rail_rail") else .52)
    for o in (g, -g): path.skin(m, "rail", (o + .035, .03), (o - .035, .03))


def pier(m, q, lod):
    x, y, a, w, z, g = q; t = .9 if w > 1 else .4; h = z - g + .6; n = max(1, round(w / 2.6)) if w > 1 else 1; c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    for k in range(n): o = (k - (n - 1) / 2) * w / n; m.prism("concrete", [(x - s * o + t / 2 * math.cos(i * math.pi / 4 + .39), y + c * o + t / 2 * math.sin(i * math.pi / 4 + .39)) for i in range(8)], g - .6, z - .02, top=False, color=CONC[2])
    if w > 1: m.box("concrete", (x, y, z - .3), (t + .3, w + .6, .6), a, CONC[1])


# ---------------------------------------------------------------- underpasses
def sheet(m, mat, g, zf, step=2.0, color=None, up=True):
    """Area laid on the height function zf(xs, ys), cut on a grid."""
    if g.is_empty: return
    x0, y0, x1, y1 = g.bounds; f = lambda a, b: np.arange(math.floor(a / step) * step, b, step); X, Y = (v.ravel() for v in np.meshgrid(f(x0, x1), f(y0, y1))); P = []
    for q in shapely.get_parts(shapely.intersection(shapely.box(X, Y, X + step, Y + step), g)):
        if q.geom_type == "Polygon" and q.area > 1e-4: rs = [np.asarray(c.coords)[:-1] for c in (q.exterior, *q.interiors)]; v = np.concatenate(rs); P.append(v[earcut.triangulate_float64(v, np.cumsum([len(c) for c in rs]).astype(np.uint32))])
    if not P: return
    v = np.concatenate(P); t = v.reshape(-1, 3, 2); e, h = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; s = (e[:, 0] * h[:, 1] - e[:, 1] * h[:, 0]) * (1 if up else -1) < 0; t[s] = t[s][:, ::-1]; v = t.reshape(-1, 2); n = np.tile(V(0, 0, 1 if up else -1), (len(v), 1))
    m.tri(mat, np.column_stack([v, zf(v[:, 0], v[:, 1])]), v, color, n)


def underpass(cell, m, lod, inside):
    op, rf = R.under_area(); cb = cell_box(cell)
    if not (op.intersects(cb) or rf.intersects(cb)): return
    floor = shapely.make_valid(shapely.union_all([op, rf.buffer(.05)]).intersection(cb)); sheet(m, "asphalt", floor, lambda x, y: R.floor_z(x, y) + ROAD_Z, 2.0 if lod == 0 else 8.0, "#c4c4c4")
    ceil = lambda x, y: np.minimum(R.floor_z(x, y) + R.CEIL, ground(x, y) - .4); sheet(m, "concrete", shapely.make_valid(rf.intersection(cb)), ceil, 4.0, "#8f8c85", up=False)
    rr = rng(cell, "cut"); pos = 0.0
    for a, b, zf, zt in R.under_walls(2.5):
        if not inside((a[0] + b[0]) / 2, (a[1] + b[1]) / 2): continue
        a, b = V(*a), V(*b); d = (b - a) / max(np.hypot(*(b - a)), 1e-9); n = V(-d[1], d[0]); L = np.hypot(*(b - a)); roof = min(zt[0] - zf[0], zt[1] - zf[1]) > 0 and bool(shapely.contains_xy(rf.buffer(.4), *((a + b) / 2))); up = 0.0 if roof else .28; f = lambda p, o, z: (*(p - n * o), z)
        m.quad("concrete_panel" if not roof else "tiles", f(b, 0, zf[1] - .3), f(a, 0, zf[0] - .3), f(a, 0, zt[0] + up), f(b, 0, zt[1] + up), rr.choice(CONC) if not roof else "#cfcabd", [(pos + L, 0), (pos, 0), (pos, zt[0] - zf[0] + .3 + up), (pos + L, zt[1] - zf[1] + .3 + up)])
        deep = min(zt[0] - zf[0], zt[1] - zf[1])
        if lod == 0 and deep > 1.3: m.quad("marking", f(b, -.015, zf[1] + .95), f(a, -.015, zf[0] + .95), f(a, -.015, zf[0] + 1.1), f(b, -.015, zf[1] + 1.1), "#c8a018")
        if lod == 0: m.quad("concrete", f(b, -.16, zf[1] + .02), f(a, -.16, zf[0] + .02), f(a, -.16, zf[0] + .3), f(b, -.16, zf[1] + .3), CONC[3]); m.quad("concrete", f(b, -.16, zf[1] + .3), f(a, -.16, zf[0] + .3), f(a, 0, zf[0] + .34), f(b, 0, zf[1] + .34), CONC[1])
        if not roof:
            m.quad("concrete", f(b, 0, zt[1] + up), f(a, 0, zt[0] + up), f(a, WALL_T, zt[0] + up), f(b, WALL_T, zt[1] + up), CONC[1]); m.quad("concrete", f(a, WALL_T, zt[0] - .5), f(b, WALL_T, zt[1] - .5), f(b, WALL_T, zt[1] + up), f(a, WALL_T, zt[0] + up), CONC[2])
            if deep > .9: guard(m, f(a, WALL_T / 2, zt[0] + up), f(b, WALL_T / 2, zt[1] + up), lod)
        pos += L
    for a, b, zc, zt in R.portals():                     # front edge of the roof slab
        if not inside((a[0] + b[0]) / 2, (a[1] + b[1]) / 2): continue
        a, b = V(*a), V(*b); d = (b - a) / np.hypot(*(b - a)); n = V(-d[1], d[0]); f = lambda p, o, z: (*(p + n * o), z)          # n points under the roof
        m.quad("concrete", f(a, -.1, zc[0] - .25), f(b, -.1, zc[1] - .25), f(b, -.1, zt[1] + .35), f(a, -.1, zt[0] + .35), CONC[0]); m.quad("concrete", f(a, -.1, zt[0] + .35), f(b, -.1, zt[1] + .35), f(b, .3, zt[1] + .35), f(a, .3, zt[0] + .35), CONC[1])
        m.quad("concrete", f(b, .3, zt[1] - .5), f(a, .3, zt[0] - .5), f(a, .3, zt[0] + .35), f(b, .3, zt[1] + .35), CONC[2]); m.quad("concrete", f(b, -.1, zc[1] - .25), f(a, -.1, zc[0] - .25), f(a, .5, zc[0] - .25), f(b, .5, zc[1] - .25), CONC[3]); m.quad("concrete", f(b, .5, zc[1] - .25), f(a, .5, zc[0] - .25), f(a, .5, zc[0] + .3), f(b, .5, zc[1] + .3), CONC[3])
        if lod == 0: m.quad("marking", f(a, -.115, zc[0] - .2), f(b, -.115, zc[1] - .2), f(b, -.115, zc[1] + .1), f(a, -.115, zc[0] + .1), "#c8a018")
        guard(m, f(a, .1, zt[0] + .35), f(b, .1, zt[1] + .35), lod)
    for i in R._net()["under"]:                          # paint and lamps
        r = R.by_id().get(i)
        if r is None: continue
        s0, s1 = R.under_span(r); p = R.profile(r, 3); p = p[(p[:, 5] >= s0 - .5) & (p[:, 5] <= s1 + .5)]
        if len(p) < 2: continue
        p = p.copy(); p[:, 5] -= p[0, 5]; path = Path(p, inside)
        if lod == 0: lane_paint(path, m, r)
        for s in np.arange(2.0, p[-1, 5], 5.0):
            for o in (r["width"] / 4, -r["width"] / 4):
                c = path.lerp(s, o, 0)
                if inside(c[0], c[1]) and shapely.contains_xy(rf.buffer(-.4), c[0], c[1]): m.box("lamp", (c[0], c[1], float(ceil(c[0], c[1])[0]) - .07), (1.5, .22, .1), math.degrees(math.atan2(np.interp(s, p[:, 5], p[:, 4]), np.interp(s, p[:, 5], p[:, 3]))))


def guard(m, a, b, lod):
    """Pipe railing between two points on top of a wall."""
    if lod: return
    a, b = np.array(a), np.array(b); U = V(0, 0, 1)
    for h in (1.0, .55): m.tube("metal", [a + U * h, b + U * h], .03, 4, RAILCOL, caps=False)
    for t in np.arange(0, 1, 1 / max(1, round(np.linalg.norm(b - a) / 2))): c = a + (b - a) * t; m.tube("metal", [c, c + U], .03, 4, RAILCOL, caps=False)


# ---------------------------------------------------------------- metro entrances
def metro(cell, m, lod):
    for p in D.points.get("subway_entrance", []):
        if p["cell"] != cell:
            continue
        entrance(p, m, lod)


def entrance(p, m, lod):
    x, y, z = p["x"], p["y"], p["z"]
    hd = math.radians(p.get("road_dir") or 0.0)
    u = np.array([math.sin(hd), math.cos(hd)])           # along the street
    n = np.array([-u[1], u[0]])
    rr = rng(p["x"], p["y"], "metro")
    W = lambda su, sn, zz: (x + u[0] * su + n[0] * sn, y + u[1] * su + n[1] * sn, zz)
    # stair opening: a raised concrete plinth with a worn lining and a dark mouth set below its top.
    # The ground modules drape opaque surface sheets (pavement +13 cm, steps pad -6 cm) across the
    # opening, so the recess cannot go below them; the plinth top stands clear above every sheet and
    # the mouth sits below the plinth top, so the lining wall between them is the depth cue that
    # makes the slot read as a recessed stair opening instead of a black slab lying on the ground.
    a, b = 1.6, 1.1                                        # half sizes of the opening
    dz = 0.0                                               # paving height over the terrain at the opening
    try:                                                    # highest surface sheet crossing the opening
        A0, B0 = a + KERB_W, b + KERB_W
        hole = shapely.box(x - A0 * abs(u[1]) - B0 * abs(u[0]), y - A0 * abs(u[0]) - B0 * abs(u[1]),
                           x + A0 * abs(u[1]) + B0 * abs(u[0]), y + A0 * abs(u[0]) + B0 * abs(u[1]))
        for k, g in surfaces(p["cell"]).items():
            if k in SURF_DZ and g is not None and shapely.intersects(g, hole): dz = max(dz, SURF_DZ[k])
    except Exception:
        pass
    h, A, B = z + dz + KERB_LIP, a + KERB_W, b + KERB_W    # plinth top, outer half sizes
    sides = (((-A, B), (A, B), (-a, b), (a, b)), ((A, -B), (-A, -B), (a, -b), (-a, -b)),
             ((A, B), (A, -B), (a, b), (a, -b)), ((-A, -B), (-A, B), (-a, -b), (-a, b)))
    for o0, o1, i0, i1 in sides:                           # plinth: raised top, outer face, worn inner face
        w = np.array(o1) - np.array(o0); outw = np.array([w[1], -w[0]]); outw /= max(np.hypot(*outw), 1e-6)
        if outw[0] * ((o0[0] + o1[0]) / 2) + outw[1] * ((o0[1] + o1[1]) / 2) < 0: outw = -outw
        _q(m, "concrete", W(*o0, h), W(*o1, h), W(*i1, h), W(*i0, h), rr.choice(CONC), want=(0, 0, 1))
        _q(m, "concrete", W(*o0, h), W(*o1, h), W(*o1, z + dz - .20), W(*o0, z + dz - .20), CONC[0], want=outw)
        _q(m, "concrete", W(*i0, h), W(*i1, h), W(*i1, z + dz - .20), W(*i0, z + dz - .20), LINING, want=-outw)
    # the mouth: dark and matte, 11 cm below the plinth top, so the worn lining reads as a wall round it
    _q(m, "concrete", W(-a, -b, z + dz + MOUTH_DZ), W(a, -b, z + dz + MOUTH_DZ), W(a, b, z + dz + MOUTH_DZ), W(-a, b, z + dz + MOUTH_DZ), MOUTH, want=(0, 0, 1))
    # glass balustrade around the hole (open on -u side), standing on the collar
    corners = [(-a, -b), (a, -b), (a, b), (-a, b)]
    for i in range(3):
        c0, c1 = np.array(corners[i]), np.array(corners[i + 1])
        w0 = np.array([x, y]) + u * c0[0] + n * c0[1]
        w1 = np.array([x, y]) + u * c1[0] + n * c1[1]
        outw = (u * (c0[0] + c1[0]) / 2 + n * (c0[1] + c1[1]) / 2) / max(np.hypot(*((c0 + c1) / 2)), 1e-6)
        _q(m, "glass", [w0[0], w0[1], h], [w1[0], w1[1], h], [w1[0], w1[1], h + 1.0], [w0[0], w0[1], h + 1.0], None, want=outw)
        m.tube("metal_dark", [[w0[0], w0[1], h + 1.0], [w1[0], w1[1], h + 1.0]], 0.03, sides=4)
    # glass canopy on steel posts: a 3 cm slab so it is seen from below as well as from above
    for su in (-1, 1):
        for sn in (-1, 1):
            c = np.array([x, y]) + u * su * (CAN_W / 2 - 0.15) + n * sn * (CAN_D / 2 - 0.15)
            m.tube("metal_dark", [[c[0], c[1], z], [c[0], c[1], z + CAN_H]], 0.07, sides=6)
    c = np.array([x, y])
    q = lambda su, sn, dz_: [c[0] + u[0] * su + n[0] * sn, c[1] + u[1] * su + n[1] * sn, z + dz_]
    _q(m, "glass", q(-CAN_W / 2, -CAN_D / 2, CAN_H), q(CAN_W / 2, -CAN_D / 2, CAN_H), q(CAN_W / 2, CAN_D / 2, CAN_H), q(-CAN_W / 2, CAN_D / 2, CAN_H), None, want=(0, 0, 1))
    _q(m, "glass", q(-CAN_W / 2, -CAN_D / 2, CAN_H - .03), q(-CAN_W / 2, CAN_D / 2, CAN_H - .03), q(CAN_W / 2, CAN_D / 2, CAN_H - .03), q(CAN_W / 2, -CAN_D / 2, CAN_H - .03), None, want=(0, 0, -1))
    for (s0, s1) in (((-CAN_W / 2, -CAN_D / 2), (CAN_W / 2, -CAN_D / 2)), ((CAN_W / 2, -CAN_D / 2), (CAN_W / 2, CAN_D / 2)),
                     ((CAN_W / 2, CAN_D / 2), (-CAN_W / 2, CAN_D / 2)), ((-CAN_W / 2, CAN_D / 2), (-CAN_W / 2, -CAN_D / 2))):
        w0 = np.array([x, y]) + u * s0[0] + n * s0[1]
        w1 = np.array([x, y]) + u * s1[0] + n * s1[1]
        outw = u * (s0[0] + s1[0]) / 2 + n * (s0[1] + s1[1]) / 2
        _q(m, "metal", [w0[0], w0[1], z + CAN_H - 0.35], [w1[0], w1[1], z + CAN_H - 0.35], [w1[0], w1[1], z + CAN_H], [w0[0], w0[1], z + CAN_H], None, want=outw)
        i0, i1 = (np.array(s0) * 0.985), (np.array(s1) * 0.985)     # glass edge, 2 cm inside the fascia: no shared plane
        g0, g1 = np.array([x, y]) + u * i0[0] + n * i0[1], np.array([x, y]) + u * i1[0] + n * i1[1]
        _q(m, "glass", [g0[0], g0[1], z + CAN_H - .03], [g1[0], g1[1], z + CAN_H - .03], [g1[0], g1[1], z + CAN_H], [g0[0], g0[1], z + CAN_H], None, want=outw)
    # M sign on a post beside the entrance
    c = np.array([x, y]) + u * (a + 1.2) - n * (b + 0.4)
    m.tube("metal_dark", [[c[0], c[1], z], [c[0], c[1], z + SIGN_H]], 0.05, sides=6)
    sc = np.array([c[0], c[1], z + SIGN_H - 0.45])
    e1, e2 = np.array([n[0], n[1], 0.0]), np.array([0, 0, 1.0])
    _q(m, "sign", sc - e1 * 0.45 - e2 * 0.45, sc + e1 * 0.45 - e2 * 0.45, sc + e1 * 0.45 + e2 * 0.45, sc - e1 * 0.45 + e2 * 0.45, "#a4343a", want=-u)
    if lod == 0:
        k = 0.02
        u3 = np.array([u[0], u[1], 0.0])
        f = lambda su, sv: sc - u3 * k + e1 * su * 0.45 + e2 * sv * 0.45
        wdt = 0.09
        for (s0, s1) in (((-0.7, -0.7), (-0.7, 0.7)), ((0.7, -0.7), (0.7, 0.7))):
            a0, a1 = f(s0[0] - wdt, s0[1]), f(s1[0] - wdt, s1[1])
            b0, b1 = f(s0[0] + wdt, s0[1]), f(s1[0] + wdt, s1[1])
            _q(m, "flat", a0, b0, b1, a1, "#f4f2ee", want=-u)
        for s in ((-0.7, 0.7), (0.7, -0.7)):
            a0, a1 = f(s[0] - wdt, s[1] * 0.7 - 0.1), f(s[0] + wdt, s[1] * 0.7 + 0.1)
            b0, b1 = f(s[0] + wdt, s[1] * 0.7 + 0.9), f(s[0] - wdt, s[1] * 0.7 + 1.1)
            _q(m, "flat", a0, b0, b1, a1, "#f4f2ee", want=-u)


# ---------------------------------------------------------------- entry point
def build(cell, m, lod):
    x0, y0, x1, y1 = cell_box(cell).bounds; inside = lambda x, y: x0 <= x < x1 and y0 <= y < y1
    for b in R.bridges():
        p = b["p"]
        if p[:, 0].max() > x0 - 4 and p[:, 0].min() < x1 + 4 and p[:, 1].max() > y0 - 4 and p[:, 1].min() < y1 + 4: bridge(b, m, lod, inside)
    for q in R.piers():
        if inside(q[0], q[1]): pier(m, q, lod)
    underpass(cell, m, lod, inside); metro(cell, m, lod)
# v6
