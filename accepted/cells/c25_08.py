"""c25_08 - the southern half of Lozenets north: the school block at Kliment Ohridski
with its painted wall, the Св. Наум footway, Petar Beron's restaurant terrace above
the Миджур ruins, the park below the hill, the kindergarten corner, and the bare
lot where the old quarter's houses used to stand.

What the ground modules already draw here (measured):
- the school yard is mottled yard (terrain), with a concrete apron 0.7 m wide at .08;
- the park and the kindergarten corner are grass / grass_dry at .06;
- the customers' car park is a worn concrete plate at .05;
- the barriers module draws the low fence along the school's pavement edge.

So the cell adds, all of it standing 0.10-0.16 m above the ground patches
(the paths sit above the 0.13 pavement sheets so they never sink under them):
- worn soil paths: the school yard gate-to-gate cut, the park diagonal, the
  terrace apron in front of Petar Beron;
- the mural on the school's north wall: flat muted colour blocks 3 cm off the
  wall (no pixels copied - the colours only);
- two flower beds with timber curbs at the park entrance;
- the construction hoarding around the bare lot, its site container and two
  soil mounds;
- Petar Beron's terrace: three round tables, two parasols, two planters;
- the kindergarten sand patch under its swing and slide;
- the customers' parking sign at the car park entrance.

Nothing is placed inside a traffic lane; heights come from ground(x, y)."""

import math
from shapely import affinity
from shapely.geometry import Point, Polygon

from ks import D, Wall, ground, rng, surfaces

CELL = "c25_08"

# ------------------------------------------------------------------ helpers (copied, standalone)
def _resample(pts, step):
    """Polyline with every edge cut into <= step-metre pieces (original vertices kept)."""
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        n = max(1, int(math.ceil(L / step)))
        for i in range(1, n + 1):
            P.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    return P


def _circle(cx, cy, r, n=18):
    return Polygon([(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)])


_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "bare": 0.05, "parking": 0.0}


def _z(x, y):
    """Standing height: terrain + the dz of the surface class it stands on (same map as furniture)."""
    sf = surfaces(CELL)
    pt = Point(x, y)
    c = None
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and g.covers(pt): c = k
    if c is None:
        for k, g in sf.items():
            if g is not None and g.covers(pt): c = k
    return float(ground(x, y)) + _DZ.get(c, 0.06)


def _path(m, pts, width, seed, lod, dz=0.15):
    """A worn earth path: resampled, lightly jittered ribbon following the terrain."""
    r = rng(CELL, seed)
    pp = _resample(pts, 2.2 if lod == 0 else 4.0)
    pp = [(x + (r.uniform(-.22, .22) if 0 < i < len(pp) - 1 else 0),
           y + (r.uniform(-.22, .22) if 0 < i < len(pp) - 1 else 0)) for i, (x, y) in enumerate(pp)]
    m.ribbon("soil", pp, width, lambda xs, ys: ground(xs, ys) + dz, color="#a0b8cc")


def _tuft(m, tx, ty, tz, r, n=3):
    """A few upright leaf cards - shrub herb, garden bed green."""
    for k in range(n):
        ang = r.uniform(0, math.pi)
        dx, dy = .30 * math.cos(ang), .30 * math.sin(ang)
        m.quad("leaf", (tx - dx, ty - dy, tz), (tx + dx, ty + dy, tz),
               (tx + dx * .7, ty + dy * .7, tz + .42), (tx - dx * .7, ty - dy * .7, tz + .42),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _bed(m, cx, cy, rx, ry, rot, seed, lod, tufts=True):
    """A raised garden bed: soil drape inside a low timber curb, a few leaf tufts."""
    g = _circle(0, 0, 1.0, 16)
    g = affinity.rotate(affinity.scale(g, rx, ry), rot, origin=(0, 0))
    g = affinity.translate(g, cx, cy)
    m.drape("soil", g, 0.10, 2.5 if lod == 0 else 6.0, color="#a0b8cc")
    if lod == 0:
        ring = list(g.exterior.coords)[:-1]
        prof = [(-0.06, 0.0), (-0.06, 0.18), (0.06, 0.18), (0.06, 0.0)]
        m.sweep("wood", prof, ring + [ring[0]], z=lambda xs, ys: ground(xs, ys) + 0.05,
                closed=True, color="#8a6f52")
        if tufts:
            r = rng(CELL, seed, "tuft")
            for _ in range(5):
                a, rr = r.uniform(0, 2 * math.pi), math.sqrt(r.random()) * .6
                _tuft(m, cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a),
                      float(ground(cx, cy)) + 0.10, r)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    # ---- worn paths: the school yard, gate to gate (people cut corners in straight lines)
    _path(m, [(3264.5, 49), (3268, 46), (3273, 46), (3278, 45.8),
              (3283, 45.5), (3288, 45), (3292, 44.6)], 1.6, "p_school", lod)

    # ---- the mural on the school's north wall (edge 19 of w166213063):
    # flat muted colour blocks, u 10.9..14.6 m along the wall, 3 cm off the plaster
    sch = D.by_id.get("w166213063")
    if sch is not None:
        p, q = sch.ring[19], sch.ring[20]
        w = Wall(p, q, sch.z0, sch.z1)
        v0 = float(ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) - sch.z0 + 0.35
        h = 2.6
        cols = ["#b3543f", "#d9c9a8", "#5f8a8b", "#c98d4b", "#77878f", "#8a9a6b"]
        u, i = 8.0, 0                      # kept clear of the entry stair (u > 13.3)
        while u + 0.9 <= 12.85:
            col = cols[i % len(cols)]
            m.quad("flat", w.at(u, v0, .03), w.at(u + .9, v0, .03),
                   w.at(u + .9, v0 + h, .03), w.at(u, v0 + h, .03), color=col)
            u += .98
            i += 1

    # ---- park: the diagonal worn path and two flower beds at the entrance
    _path(m, [(3346, 61.8), (3349, 63.2), (3354, 64.5), (3360, 67),
              (3365, 70), (3367.5, 74)], 1.8, "p_park", lod)
    _bed(m, 3348.8, 61.5, 1.3, .7, 12, "bed_park1", lod)
    _bed(m, 3366.5, 73.2, 1.2, .7, -28, "bed_park2", lod)

    # ---- Petar Beron's terrace apron: worn earth in front of the restaurant
    _path(m, [(3310, 46.5), (3316, 46.0), (3322, 46.3), (3328, 45.9),
              (3334, 45.7)], 1.8, "p_terrace", lod)

    # ---- the bare lot where the old houses stood: hoarding, container, mounds
    # (the loop keeps well inside the carriageways of the two surrounding roads
    # and 4 m clear of the two neighbouring blocks to the north-east)
    hoard = [(3296.0, 153.5), (3307.0, 153.5), (3311.0, 158.0), (3309.5, 166.0),
             (3305.0, 170.5), (3296.5, 170.0), (3293.0, 163.0), (3294.5, 156.0)]
    rh = rng(CELL, "hoard")
    boards = ["#c9c4b4", "#b8bcae", "#9fb0a8", "#c4b8a4", "#b8bcae"]
    panel_h = 2.0
    for i in range(len(hoard)):
        a, b = hoard[i], hoard[(i + 1) % len(hoard)]
        ln = math.dist(a, b)
        n = max(1, int(round(ln / 2.4)))
        za, zb = float(ground(*a)) + .05, float(ground(*b)) + .05
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            x0, y0 = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
            x1, y1 = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
            col = boards[int(rh.random() * len(boards))]
            m.quad("flat", (x0, y0, za), (x1, y1, zb), (x1, y1, zb + panel_h),
                   (x0, y0, za + panel_h), color=col)
        # corner post
        m.tube("metal_dark", [(a[0], a[1], float(ground(*a)) - .1),
                              (a[0], a[1], float(ground(*a)) + panel_h + .15)],
               .045, 6, color="#565c61")
    # the site container, turned 20 deg to the fence
    cx, cy = 3302.0, 162.0
    cz = float(ground(cx, cy))
    m.box("metal", (cx, cy, cz + .15 + 1.25), (6.0, 2.4, 2.5), 20.2, color="#8a978f")
    # two mounds of excavated earth
    for (mx, my, r0, hh) in ((3297.0, 160.0, 2.0, 1.35), (3305.0, 167.0, 2.2, 1.5)):
        mz = float(ground(mx, my))
        m.revolve("soil", [(r0, .02), (r0 * .62, hh * .63), (r0 * .18, hh * .96), (.03, hh)],
                  (mx, my, mz), 12, color="#cfc4b8")

    # ---- Petar Beron's terrace: tables, parasols, planters
    rt = rng(CELL, "terrace")
    for (tx, ty) in ((3324.5, 46.2), (3329.0, 45.9), (3333.5, 45.6)):
        tz = float(ground(tx, ty)) + .09
        m.revolve("wood", [(.07, 0), (.07, .72), (.46, .72), (.46, .77), (.02, .78)],
                  (tx, ty, tz), 10, color="#8a6f52")
    for (px, py, col) in ((3326.8, 46.6, "#b34a3e"), (3331.2, 46.1, "#8b9a83")):
        pz = float(ground(px, py)) + .09
        m.tube("metal_dark", [(px, py, pz - .1), (px, py, pz + 2.42)], .035, 6, color="#565c61")
        m.revolve("fabric", [(1.5, 1.72), (.03, 2.45)], (px, py, pz), 10, color=col)
    for (plx, ply) in ((3322.5, 46.8), (3335.5, 45.9)):
        pz = float(ground(plx, ply)) + .09
        m.box("concrete", (plx, ply, pz + .22), (.55, .55, .44), rt.uniform(-8, 8), color="#a5977f")
        for _ in range(3):
            _tuft(m, plx + rt.uniform(-.15, .15), ply + rt.uniform(-.15, .15), pz + .44, rt)

    # ---- kindergarten corner: the sand patch the swing and slide stand on
    m.drape("sand", _circle(3399.0, 12.5, 1.9, 16), 0.10, 2.5 if lod == 0 else 6.0)

    # ---- the customers' parking sign at the car park entrance, facing south
    sx, sy = 3308.5, 25.2
    sz = float(ground(sx, sy)) + .09
    m.tube("metal_dark", [(sx, sy, sz - .1), (sx, sy, sz + 2.2)], .04, 6, color="#565c61")
    from signs import sign_uv
    w = Wall((sx - .3, sy), (sx + .3, sy), sz + 1.55, sz + 2.15)   # normal points south
    uv = sign_uv("parking_p")
    m.quad("sign", w.at(0, 0, .02), w.at(.6, 0, .02), w.at(.6, .6, .02), w.at(0, .6, .02), uv=uv)


# ------------------------------------------------------------------ place
def place(cell):
    # school yard benches, facing the wall with the mural
    yield "furniture/bench", 3270.0, 47.8, _z(3270.0, 47.8), -90.0, 1.0
    yield "furniture/bench", 3277.0, 47.3, _z(3277.0, 47.3), -90.0, 1.0
    yield "furniture/bench", 3284.0, 46.8, _z(3284.0, 46.8), -90.0, 1.0
    # bike racks by the service-road gate into the school yard
    yield "furniture/bike_rack", 3265.5, 49.2, _z(3265.5, 49.2), 90.0, 1.0
    yield "furniture/bike_rack", 3266.3, 47.2, _z(3266.3, 47.2), 90.0, 1.0
    # Св. Наум footway benches, looking east along the pavement
    yield "furniture/bench", 3310.5, 51.7, _z(3310.5, 51.7), 0.0, 1.0
    yield "furniture/bench", 3301.5, 52.1, _z(3301.5, 52.1), 0.0, 1.0
    # park: two benches and a picnic table along the dirt path
    yield "furniture/bench", 3353.0, 65.6, _z(3353.0, 65.6), -80.0, 1.0
    yield "furniture/bench", 3363.5, 70.8, _z(3363.5, 70.8), -80.0, 1.0
    yield "furniture/picnic_table", 3358.0, 66.8, _z(3358.0, 66.8), 25.0, 1.0
    # kindergarten: swing and slide on the sand
    yield "furniture/swing", 3398.6, 11.6, float(ground(3398.6, 11.6)) + .08, 180.0, 1.0
    yield "furniture/slide", 3399.8, 13.8, float(ground(3399.8, 13.8)) + .08, 270.0, 1.0