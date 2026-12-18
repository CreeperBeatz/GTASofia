"""c03_43 - Obelya 1 village core: the wedge between ул. 275-та and ул. Трайчо Синапов.

Old Obelya: small self-built houses (1960s-2000s) with gardens, worn dirt paths along the
road behind low wire fences, clothes lines in the yards, the two small old blocks (130, 131),
a row of shops and the metro station building on бул. Панчо Владигеров.

build(): worn paths (auto-offset from the two residential streets + gate spurs), low wire
fences, clothes lines, a paved forecourt in front of бл. 131, the metro entrance vestibule
with the М icon, bollards.  All lod 0 only (lod 1 and up: nothing, the budget is tiny).
place(): benches, bins, a waste collection point, bike racks, fitness-area furniture.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from signs import sign_uv

X0, Y0, X1, Y1 = -1200.0, 7000.0, -1000.0, 7200.0     # cell box, geometry stays inside
BOX = sbox(X0 + 1.0, Y0 + 1.0, X1 - 1.0, Y1 - 1.0)

PATH_DZ = .13          # above grass (.06) and yard patches (<= .115)
PATH_W = 1.3
SPUR_W = 1.0
GRAVEL = "#c6c2ba"     # light tint on the gravel texture: dusty, not orange
FENCE_OFF = 8.6        # plot fences: between the worn path and the houses
POST_H = 1.25
WIRE_R = .02


# ------------------------------------------------------------------ helpers (local copies)
def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _offset_line(pts, off):
    """Polyline offset `off` m to the LEFT of travel (normal = (-dy, dx)/L)."""
    p = np.asarray(pts, dtype=float)
    out = []
    for i in range(len(p)):
        a = p[max(i - 1, 0)]; b = p[min(i + 1, len(p) - 1)]
        d = b - a; L = math.hypot(*d)
        if L < 1e-9: continue
        out.append((p[i][0] - d[1] / L * off, p[i][1] + d[0] / L * off))
    return out


def _clip(pts):
    """Cut a polyline to the cell box, keep the parts inside."""
    ln = LineString(pts)
    g = ln.intersection(BOX)
    parts = [g] if g.geom_type == "LineString" else list(getattr(g, "geoms", []))
    return [list(q.coords) for q in parts if q.geom_type == "LineString" and q.length > 3]


def _houses(cell):
    return [b for b in D.buildings if b.cell == cell]


def _g(x, y):
    return ground(x, y)


# ------------------------------------------------------------------ worn paths
def _side_with_houses(cell, pts):
    """Sign of the offset so the strip runs on the side where most houses are."""
    hs = _houses(cell)
    best, bo = 0, 0.0
    for off in (6.2, -6.2):
        o = _offset_line(pts, off)
        n = sum(1 for b in hs if min(math.dist((b.centre[0], b.centre[1]), q) for q in o) < 30)
        if n > best: best, bo = n, off
    return bo


def _path(m, pts, w=PATH_W, keep_out=None):
    """Worn strip: buffer the polyline, cut away buildings and carriageways, drape on the ground."""
    line = LineString(pts)
    if keep_out is not None and not keep_out.is_empty:
        poly = line.buffer(w / 2, cap_style=2, join_style=1).difference(keep_out)
    else:
        poly = line.buffer(w / 2, cap_style=2, join_style=1)
    poly = poly.intersection(BOX)
    if poly.is_empty: return
    m.drape("gravel", poly, PATH_DZ, 2.0, GRAVEL)


def _keep_out(cell):
    """Union of everything a worn path may not stand on: buildings + carriageways."""
    S = surfaces(cell)
    parts = [S.get(k) for k in ("building", "carriageway", "parking", "water") if S.get(k) is not None]
    parts = [p for p in parts if p is not None and not p.is_empty]
    return shapely.union_all(parts) if parts else shapely.GeometryCollection()


def paths(cell, m):
    keep = _keep_out(cell)
    named = {}
    for r in D.in_cell("roads", cell):
        if r.get("kind") != "residential": continue
        nm = (r.get("tags") or {}).get("name")
        if nm: named[nm] = [p[:2] for p in r["pts"]]
    for nm, pts in named.items():
        off = _side_with_houses(cell, pts)
        o = _offset_line(pts, off)
        _path(m, o, keep_out=keep)
        # gate spurs: from the worn path to houses that sit behind it
        hs = _houses(cell)
        for b in hs:
            c = (b.centre[0], b.centre[1])
            ln = LineString(o)
            d = ln.distance(Point(c))
            if not (4 < d < 16): continue
            q = ln.interpolate(ln.project(Point(c)))
            q = (q.x, q.y)
            r2 = rng(b.id, "spur")
            a = math.atan2(c[1] - q[1], c[0] - q[0])
            mid = ((q[0] + c[0]) / 2 + r2.uniform(-.6, .6), (q[1] + c[1]) / 2 + r2.uniform(-.6, .6))
            end = (q[0] + (c[0] - q[0]) * .62, q[1] + (c[1] - q[1]) * .62)
            _path(m, [list(q), list(mid), list(end)], SPUR_W, keep_out=keep)
    # fitness area (leisure=fitness_station) south of the houses, off the grass track
    _path(m, [(-1084.5, 7041.0), (-1087.0, 7024.0), (-1089.0, 7007.5), (-1089.5, 7004.0)], keep_out=keep)
    # loop behind бл. 131 towards the 275-та houses
    _path(m, [(-1041.0, 7111.0), (-1049.0, 7106.0), (-1056.0, 7104.0), (-1063.0, 7106.5)], keep_out=keep)
    # along Воденичарски път (service) to its junction with 275-та
    _path(m, [(-1127.0, 7193.0), (-1110.0, 7193.6), (-1094.0, 7194.0), (-1091.0, 7196.5)], keep_out=keep)


# ------------------------------------------------------------------ low wire fences
def _fence_run(m, pts, gate_at=None, keep=None):
    """Concrete posts + 3 wire strands along a polyline; optional gate gap (fraction 0..1)."""
    pts = np.asarray(pts, dtype=float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    s = np.r_[0, np.cumsum(seg)]
    total = s[-1]
    n = max(2, int(total / 2.4) + 1)
    posts = []
    for i in range(n):
        t = total * i / (n - 1)
        p = np.array([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])])
        if gate_at is not None and abs(t - gate_at * total) < 1.1: continue
        if R.in_lane(p[0], p[1], 0.5): continue
        if keep is not None and keep.contains(Point(p[0], p[1])): continue
        posts.append(p)
    for p in posts:
        z = _g(p[0], p[1])
        m.box("concrete", (p[0], p[1], z + POST_H / 2 - .1), (.09, .09, POST_H), 0, "#b5b1a6", bottom=False)
    for h in (.42, .72, 1.02, 1.22):
        run = []
        for i in range(len(posts) - 1):
            a, b = posts[i], posts[i + 1]
            if math.dist(a, b) > 3.5:                 # gate gap: wire sags to a post
                mid = (a + b) / 2
                if (keep is not None and keep.contains(Point(mid[0], mid[1]))) or R.in_lane(mid[0], mid[1], .3):
                    continue                          # a filtered post: no wire over the gap
                za = _g(*a) + h; zb = _g(*b) + h
                m.tube("metal_dark", [(*a, za), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, za - .12), (*b, zb)], WIRE_R, 4)
                continue
            for k in range(3):
                t0, t1 = k / 3, (k + 1) / 3
                p = a + (b - a) * np.array([t0, t1])
                run.append((*p, _g(p[0], p[1]) + h))
            if run:
                m.tube("metal_dark", run[-6:], WIRE_R, 4)
                run = []


def _fence_line(m, pts, gate_at=None, keep=None):
    """Cut the fence line where roads are (R.clear), then fence every remaining piece.
    gate_at (fraction of the whole line) becomes a post gap on the piece holding it."""
    ln = LineString(pts)
    gate_s = None if gate_at is None else gate_at * ln.length
    for chunk in R.clear(pts, .5):
        cl = LineString(chunk)
        if cl.length < 2.5: continue
        frac = None
        if gate_s is not None:
            s0 = ln.project(Point(chunk[0]))
            if 0 <= gate_s - s0 <= cl.length:
                frac = (gate_s - s0) / cl.length
        _fence_run(m, chunk, gate_at=frac, keep=keep)


def fences(cell, m):
    named = {}
    for r in D.in_cell("roads", cell):
        if r.get("kind") != "residential": continue
        nm = (r.get("tags") or {}).get("name")
        if nm: named[nm] = [p[:2] for p in r["pts"]]
    keep = _keep_out(cell)
    r275 = named.get("275-та")
    if r275:
        # front gardens of the 275-та houses, east (left) side: two runs along the road
        o = _offset_line(r275, FENCE_OFF)
        _fence_line(m, o[10:15], gate_at=.5, keep=keep)     # y 7104 -> 7057, in front of 275-та 5..11
        _fence_line(m, o[7:11], keep=keep)                  # y 7139 -> 7104
    rt = named.get("Трайчо Синапов")
    if rt:
        # west side, in front of the Трайчо Синапов 22..25А houses
        _fence_line(m, _offset_line(rt, FENCE_OFF)[3:8], gate_at=.3, keep=keep)


def clotheslines(cell, m):
    """A couple of lines in the shared yards of the wedge (posts + slack line)."""
    keep = _keep_out(cell)
    r = rng(cell, "lines")
    for (a, b) in [((-1090.0, 7106.5), (-1085.0, 7104.8)),
                   ((-1075.5, 7118.0), (-1070.5, 7120.5)),
                   ((-1063.5, 7141.0), (-1059.0, 7139.0))]:
        # both poles must stand in open ground, not in a house or the road
        bad = False
        for p in (a, b):
            if keep.contains(Point(p[0], p[1])) or R.in_lane(p[0], p[1], .3): bad = True
        if bad: continue
        for p in (a, b):
            z = _g(*p)
            m.tube("metal", [(*p, z), (*p, z + 1.5)], .03, 5)
        za, zb = _g(*a) + 1.45, _g(*b) + 1.45
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 - .08)
        m.tube("metal_dark", [(*a, za), mid, (*b, zb)], .006, 4)


# ------------------------------------------------------------------ forecourt in front of бл. 131
def forecourt(cell, m):
    for b in _houses(cell):
        if b.id != "w542666284": continue
        e = max((e for e in b.edges if (e.get("road") or "").startswith("Трайчо")), key=lambda e: e["len"])
        i = e["i"]; p, q = np.asarray(b.ring[i]), np.asarray(b.ring[(i + 1) % len(b.ring)])
        n = np.asarray(e["normal"]); d = (q - p) / np.linalg.norm(q - p)
        wd, dp = 7.0, 2.4                                # paved apron along the entrance wall
        a = p + d * ((e["len"] - wd) / 2) + n * .15
        ring = [tuple(a), tuple(a + d * wd), tuple(a + d * wd + n * dp), tuple(a + n * dp)]
        m.drape("paving_slab", shapely.geometry.Polygon(ring), PATH_DZ, 2.0, "#c9c5bb")


# ------------------------------------------------------------------ metro entrance (station on бул. Панчо Владигеров)
def metro_vestibule(cell, m):
    st = D.by_id.get("w300868820")
    if st is None: return
    best = None
    inner = sbox(X0, Y0, X1 - 1.6, Y1)                    # the part of a wall that is in this cell
    for e in st.edges:
        if not (e.get("road") or "").startswith("бул"): continue
        i = e["i"]; p = np.asarray(st.ring[i]); q = np.asarray(st.ring[(i + 1) % len(st.ring)])
        seg = LineString([tuple(p), tuple(q)]).intersection(inner)
        if seg.is_empty or seg.length < 5: continue
        mid = np.array([seg.centroid.x, seg.centroid.y])
        n = np.asarray(e["normal"]); d = (q - p) / np.linalg.norm(q - p)
        c = mid + n * (2.8 / 2 + .55)                     # vestibule centre, 0.55 m off the wall
        if R.in_lane(c[0], c[1], 1.0): continue           # must not land in the traffic
        if best is None or seg.length > best[0]: best = (seg.length, mid, n, d)
    if best is None: return
    _, mid, n, d = best
    ang = math.degrees(math.atan2(d[1], d[0]))
    W_, Dp, H = 4.4, 2.8, 2.95                              # width along wall, depth out, height
    c = mid + n * (Dp / 2 + .55)                            # vestibule centre, 0.55 m off the wall
    z = _g(c[0], c[1])
    r = rng("w300868820", "vest")
    # four steel posts
    for su in (-1, 1):
        for sn in (-1, 1):
            p = c + d * (su * (W_ / 2 - .08)) + n * (sn * (Dp / 2 - .08))
            m.box("metal", (p[0], p[1], z + H / 2 - .15), (.16, .16, H + .3), ang, "#5d666c", bottom=False)
    # glass walls on the two long sides and the back; the front is a glass door wall
    GLASSC = "#4e5f6b"
    for sn in (-1, 1):
        p0 = c - d * (W_ / 2 - .16) + n * (sn * (Dp / 2 - .08))
        p1 = c + d * (W_ / 2 - .16) + n * (sn * (Dp / 2 - .08))
        m.quad("glass", (*p0, z + .1), (*p1, z + .1), (*p1, z + H - .1), (*p0, z + H - .1), color=GLASSC)
        m.box("metal", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, z + .12), (np.linalg.norm(p1 - p0), .1, .24), ang, "#5d666c", bottom=False)
    pb0 = c - d * (W_ / 2 - .08) - n * (Dp / 2 - .08)
    pb1 = c + d * (W_ / 2 - .08) - n * (Dp / 2 - .08)
    m.quad("glass", (*pb0, z + .1), (*pb1, z + .1), (*pb1, z + H - .1), (*pb0, z + H - .1), color=GLASSC)
    m.box("metal", ((pb0[0] + pb1[0]) / 2, (pb0[1] + pb1[1]) / 2, z + .12), (np.linalg.norm(pb1 - pb0), .1, .24), ang, "#5d666c", bottom=False)
    # double door on the front (boulevard) side: two slim mullions + a transom
    pf = c + n * (Dp / 2 - .06)
    for su in (-1, 1):
        p = pf + d * (su * W_ / 4)
        m.box("metal", (p[0], p[1], z + (H - .2) / 2 + .05), (.09, .09, H - .2), ang, "#4a4f52", bottom=False)
    p = pf
    m.box("metal", (p[0], p[1], z + 2.15), (W_ - .2, .09, .1), ang, "#4a4f52", bottom=False)
    # flat metal roof with a fascia band
    m.box("metal", (c[0], c[1], z + H + .02), (W_ + .5, Dp + .5, .22), ang, "#8a8f92", bottom=False)
    m.box("metal_dark", (c[0], c[1], z + H - .18), (W_ + .52, Dp + .52, .3), ang, "#4a4f52", bottom=False)
    # М icon on the fascia facing the boulevard + on both side fascias
    uv = sign_uv("metro")
    fc = c + n * (Dp / 2 + .26)
    s = .62
    a0 = fc - d * (s / 2); a1 = fc + d * (s / 2)
    zt = z + H + .11; zb = zt - s
    m.quad("sign", (*a0, zb), (*a1, zb), (*a1, zt), (*a0, zt), uv=uv)
    for su in (-1, 1):
        p = c + d * (su * (W_ / 2 + .26))
        b0 = p - n * (s / 2); b1 = p + n * (s / 2)
        m.quad("sign", (*b0, zb), (*b1, zb), (*b1, zt), (*b0, zt), uv=uv)
    # two low steps down in front, on the boulevard side
    top = c + n * (Dp / 2 + .26)
    for k, (h, wdt) in enumerate(((.18, W_ * .6), (.09, W_ * .7))):
        p = top + n * (.3 + k * .38)
        m.box("concrete", (p[0], p[1], z + h / 2 - .02), (wdt, .38, h), ang, "#b3aea6", bottom=False)


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    if lod: return
    paths(cell, m)
    fences(cell, m)
    clotheslines(cell, m)
    forecourt(cell, m)
    metro_vestibule(cell, m)


def place(cell):
    z = lambda x, y: float(ground(x, y)) + .06
    # fitness area: benches and a drinking fountain round the equipment
    fx, fy = -1088.9, 7005.9
    yield "furniture/bench_iron", fx - 4.5, fy + 1.0, z(fx - 4.5, fy + 1.0), 200, 1.0
    yield "furniture/bench_iron", fx + 4.0, fy - 2.5, z(fx + 4.0, fy - 2.5), 20, 1.0
    yield "furniture/drinking_fountain", fx - 1.5, fy - 4.0, z(fx - 1.5, fy - 4.0), 90, 1.0
    # metro station front: benches, bins, bike racks (kept out of the traffic lane)
    for x, y, rot in [(-995.6, 7021.5, 135), (-993.0, 7024.5, 135)]:
        p = R.push_out(x, y, .8) or (x, y)
        yield "furniture/bench", p[0], p[1], z(*p), rot, 1.0
    for x, y in [(-994.6, 7022.6), (-992.0, 7025.6)]:
        p = R.push_out(x, y, .6) or (x, y)
        yield "furniture/bin_steel", p[0], p[1], z(*p), 0, 1.0
    p = R.push_out(-991.5, 7028.5, .8) or (-991.5, 7028.5)
    yield "furniture/bike_rack", p[0], p[1], z(*p), 135, 1.0
    # shops row (w542666291): bins and a rack by the entrance
    for x, y in [(-1000.6, 7072.4), (-999.4, 7073.6)]:
        p = R.push_out(x, y, .6) or (x, y)
        yield "furniture/bin_steel", p[0], p[1], z(*p), 0, 1.0
    p = R.push_out(-998.2, 7071.2, .8) or (-998.2, 7071.2)
    yield "furniture/bike_rack", p[0], p[1], z(*p), 45, 1.0
    # waste collection point on the open (west) side of 275-та, away from the houses
    cx, cy = -1113.5, 7101.0
    p = R.push_out(cx, cy, 1.2) or (cx, cy)
    yield "furniture/container_green", p[0], p[1], z(*p), 28, 1.0
    yield "furniture/bell_green", p[0] + 1.4, p[1] + 2.6, z(p[0] + 1.4, p[1] + 2.6), 28, 1.0
    yield "furniture/bell_blue", p[0] - 2.8, p[1] + 5.2, z(p[0] - 2.8, p[1] + 5.2), 28, 1.0
    yield "furniture/bin_steel", p[0] - 1.8, p[1] - 1.2, z(p[0] - 1.8, p[1] - 1.2), 0, 1.0
    # bench by бл. 130 on the 275-та side
    yield "furniture/bench", -1128.0, 7157.0, z(-1128.0, 7157.0), 95, 1.0
    # postbox where the village used to post letters: by the shops
    p = R.push_out(-999.8, 7075.5, .6) or (-999.8, 7075.5)
    yield "furniture/postbox", p[0], p[1], z(*p), 135, 1.0
    # bollards along the station front, against cars mounting the pavement
    for k, t in enumerate(np.linspace(-1.8, 1.8, 4)):
        x, y = -994.9 + t * .74, 7019.4 + t * .67
        p = R.push_out(x, y, .5) or (x, y)
        yield "furniture/bollard", p[0], p[1], z(*p), 0, 1.0