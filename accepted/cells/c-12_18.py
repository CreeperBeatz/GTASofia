"""c-12_18: the west end of Dolni Smardan - a dirt lane through villa plots, Suhodolska
along the south with its service roads, and farm yards behind. What the generic modules
leave empty: gravel drives from the lane to each gate, concrete aprons by the shop and
the garages, low wire and sheet fences along the roadside plots, clothes lines,
vegetable plots, wood piles, barrels, tyres, brick stacks by the unfinished houses,
parking pads and a few cars standing in the yards where people actually park."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---------------------------------------------------------------- constants
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_ORDER = ("building", "carriageway", "pavement", "path_paved", "cycleway", "path_unpaved",
          "wood", "grass", "flowerbed", "playground", "pitch", "parking", "bare", "industrial", "yard")

SHEET = ["#8a8f8c", "#7d8286", "#94897b", "#7c6a54", "#6e7d84", "#87908a"]   # faded sheet fencing
WOODC = ["#6b4a33", "#86643f", "#54402f"]
POSTC = ["#5c5f5c", "#6a6258", "#77807e"]
CLOTH = ["#9a6548", "#7a8894", "#b0a998", "#6d7a6a", "#8d5f52"]
BARREL = ["#5c6e76", "#7c6a54", "#5f6e5a", "#6e7a82"]
GRAVEL = ["#a89a7e", "#b0a289", "#9d9078"]
CARS = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "wagon", "vaz", "minivan"]


class Ctx:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        for g in self.sf.values():
            if g is not None:
                shapely.prepare(g)
        x0, y0, x1, y1 = D.cells[cell]["bounds"]
        self.bx = (x0, y0, x1, y1)
        self.incell = sbox(x0, y0, x1, y1)
        near = []
        for c, v in D.cells.items():
            b = v["bounds"]
            if b[0] < x1 + 80 and b[2] > x0 - 80 and b[1] < y1 + 80 and b[3] > y0 - 80:
                near.append(c)
        self.roads, seen = [], set()
        for c in near:
            for r in D.in_cell("roads", c):
                if r["id"] in seen or len(r.get("pts") or []) < 2:
                    continue
                if r["kind"] not in ("residential", "service", "tertiary", "tertiary_link",
                                     "unclassified", "living_street", "track"):
                    continue
                seen.add(r["id"])
                ln = LineString([p[:2] for p in r["pts"]])
                if not ln.intersects(self.incell.buffer(90)):
                    continue
                self.roads.append((ln, float(r.get("width") or 5.0), r["kind"], r))
        self.bld = []
        for b in D.buildings:
            cx, cy = b["centre"]
            if x0 - 60 < cx < x1 + 60 and y0 - 60 < cy < y1 + 60:
                self.bld.append((Polygon(b["ring"]), b))
        self._sf_ready = True

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _ORDER:
            g = self.sf.get(k)
            if g is not None and g.contains(pt):
                return k
        return None

    def zsurf(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)

    def zpath(self, xs, ys):
        """what a gravel drive rides on: above every ground patch, above pavement"""
        xs = np.atleast_1d(np.asarray(xs, float)); ys = np.atleast_1d(np.asarray(ys, float))
        g = np.asarray(ground(xs, ys), float)
        out = g + .08
        for i in range(len(xs)):
            if self.cls(xs[i], ys[i]) in ("pavement", "path_paved", "cycleway", "steps"):
                out[i] = max(out[i], g[i] + .15)
        return out

    def zpad(self, xs, ys):
        """concrete apron: a couple of cm above the pavement it may touch"""
        xs = np.atleast_1d(np.asarray(xs, float)); ys = np.atleast_1d(np.asarray(ys, float))
        g = np.asarray(ground(xs, ys), float)
        out = g + .145
        for i in range(len(xs)):
            if self.cls(xs[i], ys[i]) in ("pavement", "path_paved", "cycleway", "steps"):
                out[i] = max(out[i], g[i] + .16)
        return out

    def near_road(self, x, y, maxd=42.0):
        pt = Point(x, y); best = None
        for ln, w, kind, r in self.roads:
            if not ln.intersects(pt.buffer(maxd)):
                continue
            d = pt.distance(ln)
            if d > maxd:
                continue
            q = nearest_points(pt, ln)[1]
            if best is None or d < best[0]:
                best = (d, q.x, q.y, ln, w, kind, r)
        return best

    def blocked(self, x, y, self_id, pad=.8):
        pt = Point(x, y)
        for poly, b in self.bld:
            if b["id"] == self_id:
                continue
            if poly.buffer(pad).contains(pt):
                return True
        return False

    def hits(self, x, y, pad=0.0):
        """True where the point falls in ANY building, the cell's own included"""
        pt = Point(x, y)
        for poly, b in self.bld:
            if poly.buffer(pad).contains(pt):
                return True
        return False

    def seg_hits(self, p0, p1, pad=0.0):
        """True where the segment crosses ANY building, the cell's own included"""
        seg = LineString([p0, p1])
        for poly, b in self.bld:
            if seg.intersects(poly.buffer(pad)):
                return True
        return False


# ---------------------------------------------------------------- small props
def _tube(m, mat, x, y, z0, h, r, color, sides=5):
    m.tube(mat, [(x, y, z0), (x, y, z0 + h)], r, sides, color)


def wire_fence(m, C, p0, p1, r, h=1.05, gate=None):
    """posts + 3 taut wires between two points; gate = (t0, t1) fraction left open"""
    L = math.dist(p0, p1)
    if L < 1.2:
        return
    n = max(1, round(L / 2.6))
    pts = [(p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n) for i in range(n + 1)]
    posts = []
    for i, (x, y) in enumerate(pts):
        if gate and gate[0] * L < (i / n) * L < gate[1] * L:
            continue
        if not C.incell.buffer(-.5).contains(Point(x, y)) or RO.in_lane(x, y, .5):
            continue
        z = float(ground(x, y))
        _tube(m, "metal_dark", x, y, z - .05, h + .05, .045, r.choice(POSTC), 5)
        posts.append((x, y, z, i))
    for a, b in zip(posts, posts[1:]):
        if b[3] - a[3] > 1 or not C.incell.buffer(-.5).contains(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)):
            continue
        for hh in (.42, .72, 1.0):
            m.tube("metal_dark", [(a[0], a[1], a[2] + hh), (b[0], b[1], b[2] + hh)], .012, 4, "#43464a")


def sheet_fence(m, C, p0, p1, r):
    """panels of faded corrugated sheet between steel posts - the common plot fence"""
    L = math.dist(p0, p1)
    if L < 1.5:
        return
    n = max(1, round(L / 2.5))
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    col = r.choice(SHEET)
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        x0, y0 = p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0
        x1, y1 = p0[0] + (p1[0] - p0[0]) * t1, p0[1] + (p1[1] - p0[1]) * t1
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if not C.incell.buffer(-.5).contains(Point(mx, my)) or RO.in_lane(mx, my, .5):
            continue
        z = float(ground(mx, my))
        pl = min(math.dist((x0, y0), (x1, y1)), 2.44)
        m.box("metal", (mx, my, z + .83), (pl, .04, 1.66), ang, col)
        _tube(m, "metal_dark", x0, y0, z - .05, 1.78, .04, r.choice(POSTC), 5)


def clothesline(m, C, p0, p1, r):
    """two wooden poles with a sagging line, one or two pieces of washing"""
    L = math.dist(p0, p1)
    if L < 3:
        return
    z0 = float(ground(*p0)); z1 = float(ground(*p1))
    wc = r.choice(WOODC)
    _tube(m, "wood", p0[0], p0[1], z0 - .05, 2.35, .05, wc, 6)
    _tube(m, "wood", p1[0], p1[1], z1 - .05, 2.35, .05, wc, 6)
    top = 2.2
    pts = []
    for i in range(5):
        t = i / 4
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        pts.append((x, y, z0 + (z1 - z0) * t + top - .28 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .011, 4, "#3c3f42")
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for k in range(r.randint(1, 3)):
        t = .25 + .5 * r.random()
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        z = z0 + (z1 - z0) * t + top - .28 * math.sin(math.pi * t)
        wd = .5 + .3 * r.random()
        m.box("fabric", (x, y, z - .45), (wd, .03, .9), ang, r.choice(CLOTH))


def veg_plot(m, C, cx, cy, ang, r):
    """a small fenced plot: soil, low wire fence, two rows of crops"""
    w, h = 6.5 + 3 * r.random(), 4.0 + 1.5 * r.random()
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ring = [(cx + u * c - v * s, cy + u * s + v * c) for u, v in
            ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    poly = Polygon(ring)
    for k in ("building", "carriageway", "pavement", "wood", "path_paved"):
        g = C.sf.get(k)
        if g is not None and poly.intersects(g):
            return
    for gp, b in C.bld:
        if gp.buffer(.5).intersects(poly):
            return
    if not C.incell.buffer(-2).contains(poly):
        return
    z = float(ground(cx, cy))
    m.drape("soil", poly, dz=.09, step=2, color="#8a7658")
    wire_fence(m, C, ring[0], ring[1], r, h=.85)
    wire_fence(m, C, ring[3], ring[2], r, h=.85)
    for i in range(2):
        uu = (-w / 2 + 1.2) + i * (w - 2.4)
        x, y = cx + uu * c, cy + uu * s
        m.box("grass", (x, y, z + .22), (w - 2.4, .45, .26), math.degrees(ang), "#59744a")


def barrel(m, x, y, r):
    z = float(ground(x, y))
    m.revolve("plastic", [(0, 0), (.3, 0), (.3, .9), (.27, .95), (0, .95)], (x, y, z), 10, r.choice(BARREL))


def tyre(m, x, y, r):
    z = float(ground(x, y))
    for i in range(r.randint(1, 3)):
        m.revolve("rubber", [(0, i * .24), (.34, i * .24), (.34, i * .24 + .22), (0, i * .24 + .22)],
                  (x + r.uniform(-.06, .06), y + r.uniform(-.06, .06), z), 10, "#34373b")


def woodpile(m, x, y, ang, r):
    z = float(ground(x, y))
    m.box("wood", (x, y, z + .23), (1.3, .85, .46), ang, r.choice(WOODC))
    if r.random() < .7:
        m.box("wood", (x, y, z + .66), (1.15, .75, .4), ang + r.uniform(-6, 6), r.choice(WOODC))


def brick_stack(m, x, y, ang, r):
    """a pallet of blocks / bricks waiting by a house that is not finished"""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .09), (1.0, .8, .18), ang, "#8f8776")          # the pallet
    for i in range(r.randint(2, 4)):
        m.box("concrete", (x + r.uniform(-.05, .05), y + r.uniform(-.05, .05), z + .18 + .12 + i * .24),
              (.95 - .06 * i, .72, .24), ang + r.uniform(-4, 4), "#a49b8b" if i % 2 else "#98907f")


def _ribbon(m, mat, pts, width, zfun, color=None):
    p = np.asarray(pts, float)
    out = [tuple(p[0])]                                                   # resample to ~2 m
    for a, b in zip(p, p[1:]):
        n = max(1, int(math.dist(a, b) / 2.0))
        for i in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    m.ribbon(mat, out, width, zfun, color)


# ---------------------------------------------------------------- drives
def _drives(C, m):
    """gravel drives from the lane to every gate, concrete aprons by the shop,
    the warehouses and the garages. Adds the ribbons; yields what build() needs."""
    for poly, b in C.bld:
        cx, cy = b["centre"]
        if not (C.bx[0] - 30 < cx < C.bx[2] + 30 and C.bx[1] - 30 < cy < C.bx[3] + 30):
            continue
        r = rng(b["id"], "drive")
        near = C.near_road(cx, cy)
        if not near:
            continue
        d, qx, qy, ln, w, kind, tags = near
        shop = b["kind"] in ("yes", "warehouse", "commercial", "retail") and b["area"] > 120 and b["levels"] <= 2
        garage = b["kind"] in ("yes", "warehouse", "shed") and b["area"] < 700 and d < 16
        big = b["kind"] in ("yes", "warehouse") and b["area"] > 250
        if d > (20 if (shop or garage) else 30) or d < 1.0:
            continue
        q = nearest_points(poly, Point(qx, qy))[0]                        # point on the wall
        ux, uy = qx - q.x, qy - q.y
        L = math.hypot(ux, uy)
        if L < 1e-3:
            continue
        ux, uy = ux / L, uy / L
        start = (qx - ux * (w / 2 + .25), qy - uy * (w / 2 + .25))        # at the road edge
        end = (q.x + ux * 1.7, q.y + uy * 1.7)                            # 1.7 m off the wall
        if math.dist(start, end) < 2.5:
            continue
        seg = LineString([start, end])
        if seg.intersects(poly.buffer(.4)) or C.seg_hits(start, end, 1.0):
            continue
        if not all(C.incell.buffer(-1.5).contains(Point(p)) for p in (start, end)):
            continue
        mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2         # a little bend
        mx += -uy * r.uniform(-1.1, 1.1); my += ux * r.uniform(-1.1, 1.1)
        if shop or garage or big:
            _ribbon(m, "concrete", [start, (mx, my), end], 4.6 + .8 * r.random(), C.zpad, "#b0aca2")
            mat = "concrete"
        else:
            _ribbon(m, "gravel", [start, (mx, my), end], 3.0 + .6 * r.random(), C.zpath, r.choice(GRAVEL))
            mat = "gravel"
        yield b, poly, near, (start, end), r, mat


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    C = Ctx(cell)
    drives = list(_drives(C, m))
    if lod >= 1:
        return                                     # far away: the drives are enough
    for b, poly, near, (start, end), r, mat in drives:
        d, qx, qy, ln, w, kind, tags = near
        cx, cy = b["centre"]
        ux, uy = qx - end[0], qy - end[1]
        L = math.hypot(ux, uy) or 1
        ux, uy = ux / L, uy / L
        px, py = -uy, ux
        # gate posts where the drive meets the lane
        if r.random() < .5:
            for s in (1, -1):
                gx, gy = start[0] + px * s * 1.9, start[1] + py * s * 1.9
                if C.incell.buffer(-1).contains(Point(gx, gy)) and not C.hits(gx, gy, .3) \
                        and C.cls(gx, gy) not in ("carriageway", "building"):
                    m.box("concrete", (gx, gy, float(ground(gx, gy)) + .5), (.26, .26, 1.0), 0, "#a9a49a")
        # roadside plot fence for the houses whose plot has room for one
        if b["kind"] in ("house", "yes") and 8 < d < 26 and b["area"] < 420 and r.random() < .6:
            dx, dy = qx - cx, qy - cy
            dl = math.hypot(dx, dy) or 1
            dx, dy = dx / dl, dy / dl
            along = [(p[0] - qx) * dx + (p[1] - qy) * dy for p in poly.exterior.coords]
            ss = [(p[0] - qx) * -dy + (p[1] - qy) * dx for p in poly.exterior.coords]
            off = w / 2 + 2.2
            if -max(along) > off + .8:                                  # wall stands behind the fence line
                adx, ady = -dy, dx                                      # along the road
                cs = (cx - qx) * adx + (cy - qy) * ady
                half = (max(ss) - min(ss)) / 2 + 1.2
                f0 = (qx - dx * off + adx * (cs - half), qy - dy * off + ady * (cs - half))
                f1 = (qx - dx * off + adx * (cs + half), qy - dy * off + ady * (cs + half))
                if not C.seg_hits(f0, f1, .6) and not RO.in_lane(*f0, .6) and not RO.in_lane(*f1, .6):
                    gt = None                                           # leave a gap where the drive crosses
                    dm = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
                    fl = LineString([f0, f1])
                    if fl.distance(Point(dm)) < 3.0:
                        t = fl.project(Point(dm)) / fl.length
                        gt = (max(0, t - 2.4 / fl.length), min(1, t + 2.4 / fl.length))
                    kf = r.random()
                    if kf < .55:
                        wire_fence(m, C, f0, f1, r, gate=gt)
                    elif kf < .85:
                        if gt:
                            gp = fl.interpolate((gt[0] + gt[1]) / 2)
                            sheet_fence(m, C, f0, (gp.x, gp.y), r)
                            sheet_fence(m, C, (gp.x, gp.y), f1, r)
                        else:
                            sheet_fence(m, C, f0, f1, r)
        # parking pad beside the drive, draped on the ground so it never cuts a corner into a wall
        if r.random() < .42:
            s = 1 if r.random() < .5 else -1
            ax, ay = end[0] + px * s * 3.4, end[1] + py * s * 3.4
            ang = math.atan2(end[1] - start[1], end[0] - start[0])
            ca, sa = math.cos(ang), math.sin(ang)
            corners = [(ax + u * ca - v * sa, ay + u * sa + v * ca) for u, v in ((-2.7, -1.45), (2.7, -1.45), (2.7, 1.45), (-2.7, 1.45))]
            if all(C.incell.buffer(-1.5).contains(Point(p)) and not C.hits(p[0], p[1], .3)
                   and C.cls(p[0], p[1]) in ("grass", "yard", "bare", "industrial") for p in corners):
                m.drape("paving_slab", Polygon(corners), dz=.09, step=2, color="#b3ada2")
        # clothes line in the side yard
        if r.random() < .34:
            ring = list(poly.exterior.coords)[:-1]
            i0 = r.randrange(len(ring))
            p0, p1 = ring[i0], ring[(i0 + 1) % len(ring)]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            dl = math.hypot(dx, dy)
            if dl > 4:
                dx, dy = dx / dl, dy / dl
                nx, ny = dy, -dx
                if nx * ((p0[0] + p1[0]) / 2 - cx) + ny * ((p0[1] + p1[1]) / 2 - cy) < 0:
                    nx, ny = -nx, -ny
                a0 = ((p0[0] + p1[0]) / 2 + nx * 3.6 - dx * min(2.5, dl / 3), (p0[1] + p1[1]) / 2 + ny * 3.6 - dy * min(2.5, dl / 3))
                a1 = ((p0[0] + p1[0]) / 2 + nx * 3.6 + dx * min(2.5, dl / 3), (p0[1] + p1[1]) / 2 + ny * 3.6 + dy * min(2.5, dl / 3))
                if all(C.incell.buffer(-1.5).contains(Point(p)) for p in (a0, a1)) \
                        and not C.hits(a0[0], a0[1], .5) and not C.hits(a1[0], a1[1], .5) \
                        and not C.seg_hits(a0, a1, .5) \
                        and not RO.in_lane(*a0, .8) and not RO.in_lane(*a1, .8) \
                        and C.cls(*a0) not in ("carriageway", "pavement", "building") and C.cls(*a1) not in ("carriageway", "pavement", "building"):
                    clothesline(m, C, a0, a1, r)
        # vegetable plot behind the house, for the deeper plots
        if d > 13 and b["area"] < 300 and r.random() < .5:
            vx, vy = cx - qx, cy - qy
            vl = math.hypot(vx, vy) or 1
            vx, vy = vx / vl, vy / vl
            px2, py2 = cx + vx * (10 + 7 * r.random()), cy + vy * (10 + 7 * r.random())
            ang = math.degrees(math.atan2(qy - cy, qx - cx)) + r.uniform(-14, 14)
            veg_plot(m, C, px2, py2, ang, r)
        # barrels, tyres and brick stacks by the walls
        if r.random() < .4:
            ring = list(poly.exterior.coords)[:-1]
            i0 = r.randrange(len(ring))
            p0, p1 = ring[i0], ring[(i0 + 1) % len(ring)]
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            dl = math.dist(p0, p1) or 1
            nx, ny = (p1[1] - p0[1]) / dl, -(p1[0] - p0[0]) / dl
            if nx * (mx - cx) + ny * (my - cy) < 0:
                nx, ny = -nx, -ny
            bx, by = mx + nx * 1.6, my + ny * 1.6
            if C.incell.buffer(-1.5).contains(Point(bx, by)) and not C.hits(bx, by, .6) \
                    and not RO.in_lane(bx, by, .8) and C.cls(bx, by) in ("grass", "yard", "bare"):
                wk = rng(b["id"]).random()                             # the house module's material draw
                roll = r.random()
                if .84 <= wk < .94 and roll < .5:
                    brick_stack(m, bx, by, math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])), r)
                elif roll < .55:
                    barrel(m, bx, by, r)
                else:
                    tyre(m, bx, by, r)
    # wood piles by the small outbuildings
    for poly, b in C.bld:
        if b["kind"] not in ("yes", "shed", "warehouse") or b["area"] > 140:
            continue
        r = rng(b["id"], "pile")
        if r.random() > .5:
            continue
        cx, cy = b["centre"]
        ring = list(poly.exterior.coords)[:-1]
        i0 = r.randrange(len(ring))
        p0, p1 = ring[i0], ring[(i0 + 1) % len(ring)]
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        dl = math.dist(p0, p1) or 1
        nx, ny = (p1[1] - p0[1]) / dl, -(p1[0] - p0[0]) / dl
        if nx * (mx - cx) + ny * (my - cy) < 0:
            nx, ny = -nx, -ny
        x, y = mx + nx * 1.7, my + ny * 1.7
        if C.incell.buffer(-1.5).contains(Point(x, y)) and not C.hits(x, y, .8) \
                and not RO.in_lane(x, y, .8) and C.cls(x, y) in ("grass", "yard", "bare", "industrial"):
            woodpile(m, x, y, math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])), r)


def place(cell):
    """cars standing in the private yards, a bin by the sign-only stop"""
    C = Ctx(cell)
    for poly, b in C.bld:
        cx, cy = b["centre"]
        if not (C.bx[0] < cx < C.bx[2] and C.bx[1] < cy < C.bx[3]):
            continue
        r = rng(b["id"], "park")
        near = C.near_road(cx, cy)
        if not near or near[0] > 26 or near[0] < 4 or r.random() > .3:
            continue
        d, qx, qy, ln, w, kind, tags = near
        q = nearest_points(poly, Point(qx, qy))[0]
        ux, uy = qx - q.x, qy - q.y
        L = math.hypot(ux, uy) or 1
        ux, uy = ux / L, uy / L
        x, y = q.x + ux * 4.5, q.y + uy * 4.5
        if not C.incell.buffer(-3).contains(Point(x, y)) or C.blocked(x, y, b["id"], 2.2) or C.hits(x, y, .2):
            continue
        if C.cls(x, y) not in ("grass", "yard", "bare", "industrial", "path_unpaved"):
            continue
        if RO.in_lane(x, y, 1.2):
            continue
        ang = math.degrees(math.atan2(uy, ux)) + (180 if r.random() < .5 else 0)
        yield "vehicles/" + r.choice(CARS), x, y, float(ground(x, y)) + .07, ang + r.uniform(-4, 4), 1.0
    for s in D.points.get("bus_stop", []):
        if s["cell"] != cell or (s.get("tags") or {}).get("shelter") != "no":
            continue
        rd = math.radians((s.get("tags") or {}).get("road_dir") or 0)
        x, y = s["x"] + math.sin(rd) * 3.4, s["y"] + math.cos(rd) * 3.4
        if C.incell.buffer(-2).contains(Point(x, y)) and not RO.in_lane(x, y, 1.0) \
                and C.cls(x, y) in ("pavement", "path_paved", "grass", "path_unpaved") \
                and not C.blocked(x, y, "", 1.0):
            yield "furniture/bin_steel", x, y, C.zsurf(x, y), math.degrees(rd) + 90, 1.0