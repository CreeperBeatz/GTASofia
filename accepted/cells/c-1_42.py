"""Cell c-1_42, Obelya South: the villa streets around "62. ОУ Христо Ботев".

Hand details the shared modules leave out of this cell:
  - the school yard: its perimeter fence (metal bars on a concrete base, the standard
    Sofia school fence), the gate with open leaves, slab paths gate -> school doors
    -> the zebra on Ефрем Чучков, a flag pole, two flower beds, gate bollards;
  - worn gravel paths from the pavement to every house door on the five streets;
  - a low kerb around the asphalt pitch (its west half lies in the next cell) and
    benches by its east side;
  - a concrete apron in front of the garage row by Асенов мост.
All geometry stays inside the cell box; the school and pitch areas reach past the
western edge, so their fences/kerbs are cut at x = -2000.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, kit, Wall
from ks import roads as R

X0, Y0, X1, Y1 = -2000.0, 6800.0, -1800.0, 7000.0
CONCRETE, METAL, METAL_D, RUST = "#b2aea5", "#7d8388", "#666c72", "#7d6b55"
KERB_C = "#a5a199"
BOX = Polygon([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)])

# the school yard ring (amenity=school); the yard itself lies south-east of the school
# buildings. The west part of the complex (w363233948) belongs to the next cell and its
# corner reaches x=-1994.9, so the fence starts east of it and the north side, along
# Асенов мост, stays open. The east edge carries the main gate by the zebra crossing.
GATE_C = (-1958.96, 6898.50)
_U = (0.2637, 0.9647)                             # east-edge direction (unit, south -> north)
_N = (-0.9647, 0.2637)                            # ... inward normal (towards the yard)
GA = (GATE_C[0] - _U[0] * 1.9, GATE_C[1] - _U[1] * 1.9)
GB = (GATE_C[0] + _U[0] * 1.9, GATE_C[1] + _U[1] * 1.9)
RUNS = [[(-1999.9, 6880.08), (-1995.0, 6878.9), (-1966.30, 6871.65), GA],
        [GB, (-1953.4, 6929.6)]]                  # ... ends at the gym's south-east corner
# pitch ring clipped at the cell edge (leisure=pitch, asphalt)
PITCH_KERB = [(-1999.93, 6873.15), (-1974.88, 6866.71), (-1988.55, 6813.89), (-1999.93, 6816.83)]
GARAGES = "m1800226812"


def _rs(P, step):
    """Polyline resampled to <= step-metre pieces, original vertices kept."""
    P = np.asarray(P, float)
    s = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(round(s[-1] / step)) + 1)
    k = np.linspace(0, s[-1], n)
    i = np.clip(np.searchsorted(s, k, "right") - 1, 0, len(P) - 2)
    t = (k - s[i]) / np.maximum(1e-9, s[i + 1] - s[i])
    return np.column_stack([P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t,
                            P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t])


def _gz(P):
    return np.asarray(ground(np.asarray(P)[:, 0], np.asarray(P)[:, 1]), float)


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _fence(m, runs, h=1.9, lod=0, r=None):
    """Vertical metal bars on a low concrete base, top rail; posts every ~4.5 m."""
    for P in runs:
        Q = _rs(P, 5.0 if lod else 2.5)
        Z = _gz(Q)
        if lod:
            for a, b, za, zb in zip(Q[:-1], Q[1:], Z[:-1], Z[1:]):
                _ds(m, "metal", (a[0], a[1], za + .25), (b[0], b[1], zb + .25),
                    (b[0], b[1], zb + h), (a[0], a[1], za + h), METAL_D)
            continue
        hb = .42
        for i in range(len(Q) - 1):
            a, b = Q[i], Q[i + 1]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1e-9
            nx, ny = -dy / L, dx / L
            za, zb = Z[i], Z[i + 1]
            for sg in (1, -1):                                    # base, both faces
                ox, oy = nx * .16 * sg, ny * .16 * sg
                _ds(m, "concrete", (a[0] + ox, a[1] + oy, za - .12), (b[0] + ox, b[1] + oy, zb - .12),
                    (b[0] + ox, b[1] + oy, zb + hb), (a[0] + ox, a[1] + oy, za + hb), CONCRETE)
            m.quad("concrete", (a[0] + nx * .16, a[1] + ny * .16, za + hb), (b[0] + nx * .16, b[1] + ny * .16, zb + hb),
                   (b[0] - nx * .16, b[1] - ny * .16, zb + hb), (a[0] - nx * .16, a[1] - ny * .16, za + hb), CONCRETE)
            _ds(m, "metal", (a[0], a[1], za + h - .03), (b[0], b[1], zb + h - .03),
                (b[0], b[1], zb + h + .04), (a[0], a[1], za + h + .04), METAL_D)   # top rail
            col = METAL if r.random() < .6 else METAL_D
            nb = max(1, int(round(L / .55)))
            for j in range(1, nb):
                t = j / nb
                x, y = a[0] + dx * t, a[1] + dy * t
                z = za + (zb - za) * t + hb
                _ds(m, "metal", (x - nx * .022, y - ny * .022, z), (x + nx * .022, y + ny * .022, z),
                    (x + nx * .022, y + ny * .022, z + h - hb - .07), (x - nx * .022, y - ny * .022, z + h - hb - .07),
                    RUST if r.random() < .10 else col)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
        for k in np.linspace(0, s[-1], max(2, int(round(s[-1] / 4.5)) + 1)):
            i = min(max(int(np.searchsorted(s, k, "right")) - 1, 0), len(Q) - 2)
            t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
            x = Q[i, 0] + (Q[i + 1, 0] - Q[i, 0]) * t
            y = Q[i, 1] + (Q[i + 1, 1] - Q[i, 1]) * t
            m.box("metal", (x, y, Z[i] + (Z[i + 1] - Z[i]) * t + h / 2), (.1, .1, h), color=METAL_D, bottom=False)


def _gate_leaves(m, h=1.9):
    """Two barred leaves standing half open into the yard, hinges at the gate posts:
    stiles, top and bottom rail, vertical bars every ~16 cm - the fence pattern."""
    for hinge, sgn in ((GA, 1), (GB, -1)):
        z = ground(*hinge)
        d = (-_U[0] * sgn * math.cos(.9) + _N[0] * math.sin(.9),
             -_U[1] * sgn * math.cos(.9) + _N[1] * math.sin(.9))
        e = (hinge[0] + d[0] * 1.8, hinge[1] + d[1] * 1.8)
        zb, zt = z + .12, z + h - .18
        mid = ((hinge[0] + e[0]) / 2, (hinge[1] + e[1]) / 2)
        ang = math.degrees(math.atan2(e[1] - hinge[1], e[0] - hinge[0]))
        for pt in (hinge, e):                                       # stiles
            m.box("metal", (pt[0], pt[1], (zb + zt) / 2), (.035, .035, zt - zb), ang, METAL_D, bottom=False)
        for zz in (zb + .03, zt - .03):                             # rails
            m.box("metal", (mid[0], mid[1], zz), (.9, .03, .03), ang, METAL_D, bottom=False)
        nx, ny = -d[1], d[0]
        nb = 11
        for j in range(1, nb):                                      # bars
            t = j / nb
            x, y = hinge[0] + (e[0] - hinge[0]) * t, hinge[1] + (e[1] - hinge[1]) * t
            _ds(m, "metal", (x - nx * .02, y - ny * .02, zb + .05), (x + nx * .02, y + ny * .02, zb + .05),
                (x + nx * .02, y + ny * .02, zt - .05), (x - nx * .02, y - ny * .02, zt - .05), METAL)
        for sg in (1, -1):                                        # gate posts, a size up
            m.box("metal", (hinge[0] - _U[0] * .12 * sgn, hinge[1] - _U[1] * .12 * sgn, z + (h + .25) / 2),
                  (.14, .14, h + .25), color=METAL_D, bottom=False)


def _path(m, a, b, w, mat, dz, lod=0):
    g = LineString([a, b]).buffer(w / 2, cap_style=2, join_style=2).intersection(BOX.buffer(-.02))
    for q in (g.geoms if g.geom_type.startswith("Multi") else [g]):
        if q.is_empty or q.geom_type != "Polygon":
            continue
        if lod:
            p = LineString([a, b]).interpolate(.5)
            m.polygon(mat, list(q.exterior.coords)[:-1], ground(p.x, p.y) + dz)
        else:
            m.drape(mat, q, dz=dz, step=1.2)


def _door(b):
    """Midpoint of the edge that faces the street."""
    e = b.main_edge()
    ring = b["ring"]
    i = e["i"] % len(ring)
    p = ((ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2,
         (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2)
    n = tuple(e["normal"])
    if b.poly().contains(Point(p[0] + n[0] * .4, p[1] + n[1] * .4)):
        n = (-n[0], -n[1])
    return p, n


def _kerb(m, P, h=.16, w=.28, lod=0):
    Q = _rs(P, 2.0)
    Z = _gz(Q)
    for i in range(len(Q) - 1):
        a, b = Q[i], Q[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1e-9
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        za, zb = Z[i], Z[i + 1]
        _ds(m, "kerb", (a[0] + nx, a[1] + ny, za - .05), (b[0] + nx, b[1] + ny, zb - .05),
            (b[0] + nx, b[1] + ny, zb + h), (a[0] + nx, a[1] + ny, za + h), KERB_C)
        _ds(m, "kerb", (a[0] - nx, a[1] - ny, za - .05), (b[0] - nx, b[1] - ny, zb - .05),
            (b[0] - nx, b[1] - ny, zb + h), (a[0] - nx, a[1] - ny, za + h), KERB_C)
        m.quad("kerb", (a[0] + nx, a[1] + ny, za + h), (b[0] + nx, b[1] + ny, zb + h),
               (b[0] - nx, b[1] - ny, zb + h), (a[0] - nx, a[1] - ny, za + h), KERB_C)


def _flagpole(m, x, y, lod=0):
    z = ground(x, y)
    m.box("concrete", (x, y, z + .13), (.62, .62, .26), color=CONCRETE)
    if lod:
        m.box("metal", (x, y, z + 4.6), (.09, .09, 9.0), color=METAL)
        return
    m.tube("metal", [(x, y, z + .2), (x, y, z + 9.0)], .055, 6, METAL)
    m.revolve("metal", [(.05, z + 9.0), (.03, z + 9.12), (.004, z + 9.2)], (x, y, 0), 6, METAL)
    w, z0 = 1.5, z + 7.7                                     # the tricolour, hanging from its halyard
    for k, c in enumerate(("#e8e4da", "#3f7d5a", "#a84a3c")):
        za = z0 + (2 - k) * .32
        m.quad("flat", (x + .07, y - .02, za), (x + .07, y - .02 - w, za),
               (x + .07, y - .02 - w, za + .30), (x + .07, y - .02, za + .30), c)


def _bed(m, cx, cy, w, d, lod, r):
    """Flower bed: soil, a low clipped hedge rim, mounds of colour."""
    ring = [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)]
    g = Polygon(ring)
    if lod:
        m.polygon("soil", ring, ground(cx, cy) + .1)
        return
    m.drape("soil", g, dz=.10, step=1.5)
    P = np.array(ring + [ring[0]])
    kit.hedge(m, _rs(P, 1.2), _gz(_rs(P, 1.2)), .5, lod, r, half=.28)
    for _ in range(9):
        x, y = cx + r.uniform(-w / 2 + .4, w / 2 - .4), cy + r.uniform(-d / 2 + .4, d / 2 - .4)
        s = r.uniform(.22, .4)
        m.box("plastic", (x, y, ground(x, y) + .1 + s / 2), (s, s, s), r.uniform(0, 90),
              r.choice(("#8f4a38", "#a8823b", "#7d5a6e", "#b06048", "#c2b8a0")), bottom=False)


def _tint(c, f):
    """Colour c multiplied by f (>1 lighter, <1 darker): shutter slat shading."""
    c = c.lstrip("#"); v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, int(x * f))):02x}" for x in v)


def _garage_doors(m, lod, r):
    """The utility module hangs the row's shutter doors on the wall nearest the mapped
    road - here the 6 m end cap - and leaves the 31 m face blank. Draw the shutters on
    the north-east face, the one the yard, the apron and the bus stop open onto."""
    b = D.by_id[GARAGES]
    ring = b["ring"]
    best = None
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        if -ux > .3 and (best is None or L > best[2]):      # outward normal (uy, -ux) points north-east
            best = (p, q, L, ux, uy)
    if best is None:
        return
    p, q, L, ux, uy = best
    nx, ny = uy, -ux
    zg = b.zg
    w = Wall((p[0] + nx * .02, p[1] + ny * .02), (q[0] + nx * .02, q[1] + ny * .02), zg - .3, zg + 2.9)
    DOORS = ("#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a", "#6e7a72")
    n = max(1, round(L / 3.2)); s = L / n; wd = min(2.6, s - .5)
    u_lim = (p[0] - X0 - .15) / -ux                       # the row runs past the cell edge: stop at x = X0
    for k in range(n):
        u0 = k * s + (s - wd) / 2
        if u0 + wd + .14 > u_lim:
            continue
        c = r.choice(DOORS)
        m.panel("pvc", w, u0, .35, wd, 2.15, .035, c)                     # the leaf, just proud of the wall
        if not lod:
            for i in range(1, 10):                                           # rolled-steel slats
                m.panel("pvc", w, u0, .35 + i * .21, wd, .15, .05,
                        _tint(c, 1.09 if i % 2 else .9))
            m.block("metal_dark", w, u0 + wd / 2 - .1, .55, .2, .06, .04, .05, "#3f4245")   # handle
        m.panel("concrete", w, u0 - .14, 2.5, wd + .28, .16, .05, "#a19d93")               # lintel
        m.panel("metal_dark", w, u0, .28, wd, .12, .05, "#43474a")                        # bottom bar


def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng("c-1_42", "yard")

    # ---- school yard: fence, gate, paths
    _fence(m, RUNS, lod=lod, r=r)
    if not lod:
        _gate_leaves(m)
    door1, _ = _door(D.by_id["w166930826"])
    door2, _ = _door(D.by_id["w546441736"])
    _path(m, GATE_C, door1, 2.6, "paving_slab", .14, lod)
    _path(m, door1, door2, 1.6, "paving_slab", .14, lod)
    _path(m, GATE_C, (-1952.4, 6898.66), 1.8, "paving_slab", .14, lod)    # ends at the kerb, by the zebra
    if not lod:
        _flagpole(m, -1966.8, 6895.6)
        _bed(m, -1963.8, 6902.8, 3.0, 1.3, lod, rng("c-1_42", "bed1"))
        _bed(m, -1966.2, 6891.8, 3.0, 1.3, lod, rng("c-1_42", "bed2"))

    # ---- the pitch: kerb on the three sides that lie in this cell
    _kerb(m, PITCH_KERB, lod=lod)

    # ---- worn paths from the pavement to the house doors
    school = next(a for a in D.in_cell("areas", cell) if a["kind"] == "amenity=school")
    skip = [Polygon(school["ring"]),
            Polygon([(-2006.63, 6874.86), (-2020.29, 6822.04), (-1988.55, 6813.89), (-1974.88, 6866.71)])]
    polys = [b.poly() for b in D.in_cell("buildings", cell)]
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("detached", "semidetached_house", "house", "bungalow", "apartments"):
            continue
        if not b.get("addr"):
            continue
        p, n = _door(b)
        if any(g.contains(Point(p)) for g in skip):
            continue
        x, y, end = p[0], p[1], 0.0
        while end < 6.0:
            end += .4
            x, y = p[0] + n[0] * end, p[1] + n[1] * end
            if R.in_lane(x, y, .15) or any(g.contains(Point(x, y)) for g in polys) \
                    or any(g.contains(Point(x, y)) for g in skip):
                end -= .4
                break
        if end > 1.4:
            x, y = p[0] + n[0] * end, p[1] + n[1] * end
            _path(m, p, (x, y), 1.1, "gravel", .08, lod)

    # ---- concrete apron in front of the garage row
    g = D.by_id[GARAGES].poly().buffer(2.8).intersection(BOX.buffer(-.03))
    if not g.is_empty:
        if lod:
            m.polygon("concrete", list(g.exterior.coords)[:-1], ground(g.centroid.x, g.centroid.y) + .07)
        else:
            m.drape("concrete", g, dz=.07, step=2.0)
    _garage_doors(m, lod, r)


def place(cell):
    """Benches, a bike rack and a bin by the school; benches and a cabinet by the pitch."""
    out = [(-1961.6, 6905.5, 185, "bench_iron"), (-1963.0, 6891.5, 170, "bench_iron"),
           (-1971.5, 6939.0, 205, "bench"), (-1961.3, 6896.6, 90, "bike_rack"),
           (-1960.4, 6900.4, 0, "bin_steel"), (-1960.1, 6896.3, 0, "bollard"),
           (-1958.8, 6901.0, 0, "bollard"),
           (-1979.3, 6840.0, 195, "bench_iron"), (-1983.8, 6826.5, 205, "bench_iron"),
           (-1977.6, 6819.8, 160, "cabinet")]
    for x, y, rot, name in out:
        if not (X0 + .3 < x < X1 - .3 and Y0 + .3 < y < Y1 - .3) or R.in_lane(x, y, .3):
            continue
        yield "furniture/" + name, x, y, ground(x, y) + .02, rot, 1.0