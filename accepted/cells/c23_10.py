"""c23_10: Sredets west around the Бисер tower - low 1930s-1970s blocks, two kindergartens,
the little park by Капитан Андреев and the church Храм Преображение Господне (Ралица 2).

The church is the landmark of the cell: the photos show a modest one-storey white-plastered
church with a red-tile hipped roof, an arched porch on the street (south) side and a white
bell tower - square shaft, octagonal arched colonnade, red pyramid roof and a cross - rising
over the crossing. The arch module draws the plain body; this file adds the tower, the porch,
the low iron fence of the churchyard with its gate arch, the worn path to the footway and a
few benches. The park gets a gravel walk, benches and two flower beds.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, Wall, Opening, ground, rng, surfaces
from ks.build import mod as _bmod
B = _bmod("ground.barriers")          # the shared fence builders

CHURCH = "w286668692"
PARK = "w360430409"
WHITE = "#ece8dc"
WHITE2 = "#f6f4ea"
TILE = "#a5523c"
TILE_D = "#8c4636"
IRON = "#4a4440"
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
GRAVEL = "#c6c2b8"
SOIL = "#c4b294"


def _ribbon(pts, w):
    """polygon strip of width w along a polyline"""
    left, right = [], []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)]; o = pts[max(i - 1, 0)]
        d = np.array([q[0] - o[0], q[1] - o[1]]); d = d / (np.hypot(*d) or 1)
        nrm = np.array([-d[1], d[0]])
        left.append((p[0] + nrm[0] * w / 2, p[1] + nrm[1] * w / 2))
        right.append((p[0] - nrm[0] * w / 2, p[1] - nrm[1] * w / 2))
    return Polygon(left + right[::-1])


def _bezier(a, m, b, n=9):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * m[0] + t ** 2 * b[0],
                    (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * m[1] + t ** 2 * b[1]))
    return out


def _clip(g, bx, pad=1.0):
    c = g.intersection(SBox(*bx).buffer(pad))
    return c if not c.is_empty else None


def _grow(ring, g):
    from shapely.geometry import Polygon as _P
    return list(_P(ring).buffer(g).exterior.coords)[:-1]


def _clump(m, x, y, z, w, h, color):
    """two crossed double-sided quads: a flower clump"""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        a, b, c, d = (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h)
        m.quad("plastic", a, b, c, d, color)
        m.quad("plastic", d, c, b, a, color)


def _flowerbed(m, g, r, lod):
    m.drape("soil", g, .06, 3)
    if lod: return
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .18), (-.06, .18)], list(g.exterior.coords), closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.2)
    x0, y0, x1, y1 = inner.bounds
    for k in range(max(6, min(30, int(g.area / 6)))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)): break
        else: continue
        _clump(m, cx, cy, ground(cx, cy) + .06, r.uniform(.5, .9), r.uniform(.22, .4), r.choice(FLOWERS))


def _church_frame(b):
    """u along the nave (west->east), n its right-hand (south) normal, A the SW corner"""
    ring = [tuple(p[:2]) for p in b["ring"]]
    A = np.array(ring[0], float); Bq = np.array(ring[1], float)
    u = Bq - A; u = u / np.hypot(*u)
    n = np.array([u[1], -u[0]])
    return ring, A, u, n


# ------------------------------------------------------------------ the church

def _bell_tower(m, tc, z1, lod):
    """white square shaft, cornice, octagonal arched colonnade, red pyramid roof, cross"""
    h = 1.7
    ring = [(tc[0] + a, tc[1] + b) for a, b in ((-h, -h), (h, -h), (h, h), (-h, h))]
    zs = z1 + 11.0                                        # top of the shaft
    if lod:
        m.prism("plaster", ring, z1, zs, color=WHITE)
    else:
        for i in range(4):                                # one narrow lancet slot per face, above the roof
            w = Wall(ring[i], ring[(i + 1) % 4], z1, zs)
            m.wall("plaster", w, [Opening(1.45, 8.6, .5, 1.5, .1)], color=WHITE)
    m.prism("plaster", _grow(ring, .35), zs, zs + .3, color=WHITE2)        # cornice
    zc = zs + .3
    if not lod:
        for k in range(8):                                # eight piers of the colonnade
            a = math.pi / 8 + k * math.pi / 4
            m.box("plaster", (tc[0] + 1.62 * math.cos(a), tc[1] + 1.62 * math.sin(a), zc + 1.35),
                  (.34, .34, 2.7), k * 45, WHITE)
        m.tube("metal_dark", [(tc[0], tc[1], zc + 2.5), (tc[0], tc[1], zc + 1.7)], .03, 4, "#5a5148")
        m.revolve("metal_dark", [(.05, 0), (.3, -.45), (.34, -.68)], (tc[0], tc[1], zc + 1.75), 8, "#6d5a3a")
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):  # small tile caps over the shaft corners
            m.revolve("roof_tile", [(.6, 0), (.05, .65)], (tc[0] + a * (h + .15), tc[1] + b * (h + .15), zc - .05),
                      4, TILE_D, smooth=False)
    zr = zc + 2.7
    m.revolve("roof_tile", [(2.05, 0), (2.05, .18), (.06, 2.45)], (tc[0], tc[1], zr), 8, TILE, smooth=False)
    zt = zr + 2.45
    m.box("plaster", (tc[0], tc[1], zt + .1), (.28, .28, .28), 0, WHITE2)
    m.box("metal", (tc[0], tc[1], zt + .95), (.07, .07, 1.3), 0, "#8f8f88")
    m.box("metal", (tc[0], tc[1], zt + 1.15), (.6, .07, .07), 0, "#8f8f88")


def _porch(m, p0, u, n, lod):
    """porch against the street (south) wall: three posts, entablature, low tile roof"""
    u = np.array(u, float); n = np.array(n, float)
    hw, dep, ht = 2.9, 2.3, 3.3
    fwd = p0 + n * dep
    posts = [fwd + u * s * (hw - .2) for s in (-1, 0, 1)]
    zt = max(ground(q[0], q[1]) for q in posts) + ht        # entablature soffit, above the highest post top
    for q in posts:                                        # posts run from below ground up to zt
        gz = ground(q[0], q[1]) - .1
        m.box("plaster", (q[0], q[1], (gz + zt) / 2), (.3, .3, zt - gz), 0, WHITE)
    ring = [tuple(p) for p in (p0 - n * .15 - u * hw, fwd - u * (hw + .25), fwd + u * (hw + .25), p0 - n * .15 + u * hw)]
    m.prism("plaster", ring, zt, zt + .42, color=WHITE2)   # entablature (back edge buried in the wall)
    # low gable roof over the porch, ridge along the wall
    ze = zt + .44; zr = ze + 1.05
    e1, e2 = p0 - n * .12 - u * hw, p0 - n * .12 + u * hw  # back eaves just inside the wall
    f1, f2 = fwd - u * (hw + .25), fwd + u * (hw + .25)    # front eaves
    c = (p0 + fwd) / 2
    r1, r2 = c - u * (hw - .6), c + u * (hw - .6)
    m.quad("roof_tile", (*f1, ze), (*f2, ze), (*r2, zr), (*r1, zr), TILE)
    m.quad("roof_tile", (*e2, ze), (*e1, ze), (*r1, zr), (*r2, zr), TILE)
    m.tri("roof_tile", [(*e1, ze), (*f1, ze), (*r1, zr)], color=TILE)
    m.tri("roof_tile", [(*f2, ze), (*e2, ze), (*r2, zr)], color=TILE)


def _church(m, lod, bx):
    b = D.by_id[CHURCH]
    ring, A, u, n = _church_frame(b)
    ringN = np.array(ring[3], float)                      # NW corner
    tc = (A + ringN) / 2 + u * 5.0                        # tower over the west crossing
    _bell_tower(m, tuple(tc), b.z1, lod)
    t = 6.0
    p0 = A + u * t                                       # porch against the street wall
    _porch(m, tuple(p0), tuple(u), tuple(n), lod)
    # churchyard fence: low iron bars 3.5 m off the walls, gate gap in front of the porch.
    # Neighbour houses press on the west and south, so fence points that would stand in a
    # building or touch one are dropped and the run simply stops there.
    near = SBox(*bx).buffer(30)
    bld = shapely.union_all([o.poly().buffer(.8) for o in D.buildings
                             if o["id"] != CHURCH and o.poly().intersects(near)])
    shapely.prepare(bld)
    off = list(Polygon(ring).buffer(3.5).exterior.coords)[:-1]
    gate = A + u * t + n * 4.8
    runs, run = [], []
    for p in off + [off[0]]:
        if (p[1] > bx[3] + 1.2 or math.dist(p, tuple(gate)) < 1.6 or bld.contains(Point(p))
                or bld.distance(Point(p)) < .6):          # north of the cell, gate, neighbours
            if len(run) > 1: runs.append(run)
            run = []
            continue
        run.append(tuple(p))
    if len(run) > 1: runs.append(run)
    for run in runs:
        P = np.asarray(run)
        if B is None: continue
        z = B._gz(P)
        if lod: B._faces(m, "flat", P, z, 0, 1.15, IRON)
        else: B._bar_fence(m, P, z, 1.15, lod, rng(CHURCH, "fence"))
    # gate posts and the wrought-iron arch over the path (posts along the fence line, i.e. across u)
    if not lod and B is not None:
        ax, ay = u[0] * 1.45, u[1] * 1.45
        zz = ground(*gate)
        for s in (-1, 1):
            q = (gate[0] + s * ax, gate[1] + s * ay)
            m.box("concrete", (q[0], q[1], zz + .8), (.2, .2, 1.7), 0, "#b3aea5")
        arc = [(gate[0] + ax * math.cos(a), gate[1] + ay * math.sin(a), zz + 1.35 + .95 * math.sin(a))
               for a in np.linspace(math.pi, 0, 13)]
        m.tube("metal_dark", arc, .03, 5, IRON)
    # worn path from the gate to the footway
    fw = LineString([(2934.3, 599.6), (2876.3, 570.8)])
    q = fw.interpolate(fw.project(Point(gate)))
    end = (q.x - n[0] * .6, q.y - n[1] * .6)
    mid = ((gate[0] + end[0]) / 2 + .5, (gate[1] + end[1]) / 2 - .3)
    g2 = _clip(_ribbon(_bezier(tuple(gate), mid, end, 7), 1.5), bx)
    if g2 is not None: m.drape("soil", g2, .09, 2.0, SOIL)


# ------------------------------------------------------------------ the little park

def _park_poly(bx):
    near = SBox(*bx).buffer(30)
    bld = shapely.union_all([o.poly() for o in D.buildings if o.poly().intersects(near)])
    for a in D.in_cell("areas", "c23_10"):
        if a["id"] == PARK:
            g = Polygon(a["ring"], a.get("holes") or ()).intersection(SBox(*bx)).difference(bld)
            return g if not g.is_empty else None
    return None


def _park_walk(park):
    """the gravel walk through the park, the same in build() and place()"""
    r = rng(PARK, "park")
    x0, y0, x1, y1 = park.bounds
    a = np.array([x0 + 2.5, y0 + (y1 - y0) * .28])
    b = np.array([x1 - 2.5, y0 + (y1 - y0) * .62])
    mid = (a + b) / 2 + np.array([r.uniform(-3, 3), r.uniform(-4, 4)])
    return LineString(_bezier(tuple(a), tuple(mid), tuple(b), 12))


def _park(m, lod, bx):
    park = _park_poly(bx)
    if park is None: return
    r = rng(PARK, "bed")
    ln = _park_walk(park)
    g = _clip(_ribbon(list(ln.coords), 1.8), bx)
    if g is not None: m.drape("gravel", g, .02, 3.0, GRAVEL)
    for f, side in ((.32, 1), (.66, -1)):
        c = ln.interpolate(ln.length * f)
        q = ln.interpolate(min(ln.length, ln.length * f + .8)); q0 = ln.interpolate(max(0, ln.length * f - .8))
        dx, dy = q.x - q0.x, q.y - q0.y; dl = math.hypot(dx, dy) or 1
        cx, cy = c.x - dy / dl * 5.2 * side, c.y + dx / dl * 5.2 * side
        bed = Point(cx, cy).buffer(2.5).intersection(park.buffer(-2.0))
        if bed.is_empty or getattr(bed, "geom_type", "") != "Polygon" or bed.area < 6: continue
        _flowerbed(m, bed, r, lod)


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    _church(m, lod, bx)
    _park(m, lod, bx)


def place(cell):
    """benches in the churchyard and along the park walk (this cell has no bench points)"""
    bx = D.cells[cell]["bounds"]
    b = D.by_id[CHURCH]
    ring, A, u, n = _church_frame(b)
    for t in (9.5, 12.5):
        p = A + u * t + n * 2.5
        x, y = float(p[0]), float(p[1])
        if not (bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1): continue
        rot = math.degrees(math.atan2(-n[1], -n[0]))      # turned towards the church
        yield "furniture/bench_iron", x, y, ground(x, y) + .06, rot, 1.0
    park = _park_poly(bx)
    if park is not None:
        ln = _park_walk(park)
        for f in (.3, .55, .8):
            c = ln.interpolate(ln.length * f)
            q = ln.interpolate(min(ln.length, ln.length * f + .8)); q0 = ln.interpolate(max(0, ln.length * f - .8))
            dx, dy = q.x - q0.x, q.y - q0.y; dl = math.hypot(dx, dy) or 1
            x, y = c.x - dy / dl * 1.5, c.y + dx / dl * 1.5
            if not park.buffer(-1.2).contains(Point(x, y)): continue
            if not (bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1): continue
            rot = math.degrees(math.atan2(-dy, dx)) + 90  # facing the walk
            yield "furniture/bench", x, y, ground(x, y) + .06, rot, 1.0