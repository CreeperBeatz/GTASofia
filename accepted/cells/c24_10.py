"""c24_10 Centre/Sredets-west: the last village quarter before the ring road.
Narrow 3.7-6 m streets, 1920s-60s houses with their own gardens, 4-6 floor brick blocks,
one 1989 panel block, 1997-99 infill. What the generic modules leave empty here:
the little public space between the streets - the playground at the Dobur yunak /
Rozova dolina junction, worn dirt paths through the yards, garden fences and
clothes lines in the backyards, a bus sign at the mapped stop on Cangov Cerkovski.
Nothing is placed in a traffic lane or inside a building; heights from ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c24_10"
_X0, _Y0, _X1, _Y1 = 3000, 400, 3200, 600
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02, "parking": 0.0, "bare": .02}

# the mapped playground node (D.points['playground']), no area around it
PG = (3027.3, 486.1)

def _sf(cell):
    return surfaces(cell)

def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in ("building", "cut", "carriageway", "tram_bed", "water") and g is not None and shapely.covers(g, pt): return k
    return None

def _free(sf, x, y, margin=.35, ok=("grass", "yard", "pavement", "path_paved", "path_unpaved", "bare")):
    """A spot a person or a post can stand on: not in a lane, not in a building, on ground we know."""
    if R.in_lane(x, y, margin): return False
    c = _cls(sf, x, y)
    return c in ok

def _spot(sf, x, y, r=6.0, step=0.8, **kw):
    """Nearest free spot within r metres of (x, y), else None."""
    if _free(sf, x, y, **kw): return x, y
    for rr in (1.2, 2.4, 3.6, 4.8, 6.0):
        for a in range(0, 360, 45):
            xx, yy = x + rr * math.cos(math.radians(a)), y + rr * math.sin(math.radians(a))
            if _X0 + 1 < xx < _X1 - 1 and _Y0 + 1 < yy < _Y1 - 1 and _free(sf, xx, yy, **kw): return xx, yy
    return None

def _rot_to(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))

# ---------------------------------------------------------------- build: lod 0 only
def build(cell, m, lod):
    if lod > 0: return                                                  # far away: nothing worth 2.5k triangles
    sf = _sf(cell)
    clip = sbox(_X0, _Y0, _X1, _Y1)
    r = rng(cell, "detail")

    # ---- playground: a sand bed, worn paths to it from two streets
    pg = Point(PG)
    sand = pg.buffer(4.6, 16).intersection(clip)
    m.drape("sand", sand, .12, step=2.0)          # above the grass sheet (+.06)
    for a, b in ((pg, (3043.5, 486.5)), (pg, (3029.0, 470.0)), (pg, (3022.0, 494.0))):
        _path(m, a, b, 1.1)
    # a bench and a bin by the sand, facing the equipment
    bx, by = _spot(sf, 3032.6, 489.4) or (None, None)
    if bx: m.box("concrete", (bx, by, ground(bx, by) + .24), (1.5, .4, .48), rot=_rot_to(bx, by, *PG) + 90, color="#a8a49a")

    # ---- worn dirt paths through the big yards (where people really walk)
    for a, b, w in (
        ((3139, 552), (3152, 566), 1.2),          # from the Akacia pavement into the north yard
        ((3152, 566), (3168, 585), 1.0),
        ((3093, 549), (3084, 556), 1.0),          # Akacia 14/15 door to its yard
        ((3186, 434), (3196, 424), 1.0),          # recycling corner to the Denica gate
    ):
        _path(m, a, b, w)

    # ---- garden fences: low posts + two wires around a few mapped green plots
    plots = [(3181, 460, 3200, 494), (3022, 561, 3044, 588), (3082, 512, 3100, 536),
             (3014, 400, 3038, 411), (3124, 582, 3160, 600)]
    for x0, y0, x1, y1 in plots:
        g = sbox(x0 + .4, y0 + .4, x1 - .4, y1 - .4).intersection(clip)
        if g.is_empty or g.area < 40: continue
        _wire_fence(m, g, sf)

    # ---- clothes lines in three backyards (the middle one keeps clear of the
    # service road that ends at 3165, 590)
    for cx, cy, ang, ln in ((3121, 586, 20, 9), (3150, 593, 12, 8), (3036, 572, 65, 7)):
        _clothesline(m, cx, cy, ang, ln, r, sf)

def _path(m, a, b, w):
    """A worn strip: soil-coloured drape a little above the ground it crosses."""
    line = LineString([a, b])
    mid = line.interpolate(line.length / 2)
    q = (line.interpolate(.25), mid, line.interpolate(.75))
    pts = [a] + [(p.x + .35, p.y - .3) for p in q] + [b]
    g = LineString(pts).buffer(w / 2, 6).intersection(sbox(_X0 + .5, _Y0 + .5, _X1 - .5, _Y1 - .5))
    if g.is_empty: return
    m.drape("soil", g, .10, step=2.0)             # above grass, under pavement (.13)

def _wire_fence(m, g, sf):
    """Posts every ~2.4 m and two wires, following a plot border; segments that
    cross a lane or run into a house are left open (that is where the gate is)."""
    ring = list(g.exterior.coords)
    seg = []
    for a, b in zip(ring, ring[1:]):
        L = math.dist(a, b)
        if L < .3: continue
        n = max(1, round(L / 2.4))
        for i in range(n):
            p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            q = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
            seg.append((p, q))
    posts, wires = [], [[], []]
    for p, q in seg:
        bad = any(R.in_lane(*pt, .25) or _cls(sf, *pt) in ("building", "carriageway", None) for pt in (p, q))
        if bad:
            posts.append(None); wires[0].append(None); wires[1].append(None); continue
        z = ground(*p)
        posts.append((p[0], p[1], z))
        wires[0].append((p[0], p[1], z + .55)); wires[1].append((p[0], p[1], z + .85))
    for p in posts:
        if p: m.tube("metal_dark", [(p[0], p[1], p[2]), (p[0], p[1], p[2] + .95)], .03, 4, "#6e7370")
    for w in wires:
        run = []
        for p in w + [None]:
            if p is None:
                if len(run) > 1: m.tube("metal_dark", run, .011, 4, "#84898c")
                run = []
            else: run.append(p)

def _clothesline(m, x, y, ang, ln, r, sf):
    """Two steel poles and a sagging wire, sometimes with a sheet on it.
    Skipped whole if a pole or the middle of the wire is in the way."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    p1 = (x - ca * ln / 2, y - sa * ln / 2); p2 = (x + ca * ln / 2, y + sa * ln / 2)
    mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
    for pt in (p1, p2, mid):
        if not _free(sf, pt[0], pt[1], margin=.3): return
    z1, z2 = ground(*p1), ground(*p2)
    for p, z in ((p1, z1), (p2, z2)):
        m.tube("metal", [(p[0], p[1], z), (p[0], p[1], z + 2.3)], .035, 6, "#9aa0a3")
    pts = []
    for i in range(7):
        t = i / 6
        px, py = p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t
        pts.append((px, py, z1 + (z2 - z1) * t + 2.25 - .35 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .008, 4, "#7d8285")
    if r.random() < .7:                                              # one sheet of laundry
        t0 = .3 + .25 * r.random(); t1 = min(t0 + .16, .95)
        q0, q1 = pts[int(t0 * 6)], pts[min(int(t1 * 6), 6)]
        c = r.choice(["#c9c2b4", "#a8b4c0", "#b9a48e", "#d5cbb8"])
        m.quad("fabric", (q0[0], q0[1], q0[2]), (q1[0], q1[1], q1[2]),
               (q1[0], q1[1], q1[2] - .8), (q0[0], q0[1], q0[2] - .8), color=c)

# ---------------------------------------------------------------- place: props
def place(cell):
    sf = _sf(cell)
    # ---- playground equipment (the mapped node has no area, the furniture module skips it)
    items = (("swing", (3025.6, 487.6), 15), ("slide", (3029.9, 485.0), 190),
             ("climbing_frame", (3026.2, 483.4), 100))
    for name, (x, y), rot in items:
        s = _spot(sf, x, y, ok=("grass", "yard", "bare"))
        if s: yield "furniture/" + name, s[0], s[1], float(ground(*s)) + .06, rot, .9
    s = _spot(sf, 3032.4, 489.6, ok=("grass", "yard", "bare"))
    if s: yield "furniture/bench_iron", s[0], s[1], float(ground(*s)) + .06, _rot_to(s[0], s[1], *PG), 1.0
    s = _spot(sf, 3033.4, 488.0, ok=("grass", "yard", "bare"))
    if s: yield "furniture/bin_steel", s[0], s[1], float(ground(*s)) + .06, 30, 1.0

    # ---- bus sign at the mapped stop on Cangov Cerkovski (kind "stop", no shelter mapped);
    # the stop sits on the centre line, so walk it to the kerb first
    for p in D.points.get("stop", ()):
        if p.get("cell") != cell: continue
        for d in (.5, 1.0, 1.5, 2.0, 2.5, 3.0):
            q = R.push_out(p["x"], p["y"], d) or (p["x"], p["y"])
            if R.in_lane(*q, .25): continue
            c = _cls(sf, q[0], q[1])
            if c in ("building", "carriageway", None): continue
            yield "furniture/bus_sign", q[0], q[1], float(ground(*q)) + _DZ.get(c, .06), _rot_to(q[0], q[1], p["x"], p["y"]), 1.0
            break

    # ---- two benches under the trees on Krum Popov, facing the street
    for x, y in ((3147.5, 505.5), (3160.0, 524.0)):
        s = _spot(sf, x, y)
        if s: yield "furniture/bench", s[0], s[1], float(ground(*s)) + _DZ.get(_cls(sf, *s), .06), _rot_to(s[0], s[1], 3157, 505) + rng(cell, x, y).uniform(-6, 6), .95

    # ---- a bin by the north-yard path where the carts stop
    s = _spot(sf, 3150.0, 563.0)
    if s: yield "furniture/bin_stone", s[0], s[1], float(ground(*s)) + _DZ.get(_cls(sf, *s), .06), 0, 1.0