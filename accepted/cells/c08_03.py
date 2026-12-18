"""c08_03 - Borovo west: the EPK towers block (228A/229/230), the Bulgaria mini-complex,
the volleyball pitch and the three concrete playgrounds between Solun and Poduevo.
Details the generic modules skip: a volleyball net on the pitch, benches and bins at the
playgrounds, a small plaza at the Bulgaria complex, lines and tyres at the old houses.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box as SBox
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "grass": .06, "wood": .06,
       "playground": .06, "flowerbed": .06, "pitch": .06, "path_unpaved": .02}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
FLOWERS = ["#8f4526", "#a89060", "#8a3050", "#c4b078", "#6f3a2e", "#9a3c2c"]
LEAF = "#5f6b42"


class Site:
    def __init__(self, cell):
        self.cell, self.sf = cell, surfaces(cell)
        self.bx = SBox(*D.cells[cell]["bounds"])
        near = self.bx.buffer(25)
        lanes = [R.line(r).buffer(r["width"] / 2 - .05, cap_style=2) for r in R.drivable()
                 if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)]
        self.lane = shapely.union_all(lanes) if lanes else SBox(1e9, 1e9, 1e9 + 1, 1e9 + 1)
        hs = [b.poly() for b in D.buildings if b.poly().intersects(near)]
        self.hs = shapely.union_all(hs) if hs else self.lane

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y, kinds=None):
        pt = Point(x, y)
        if not self.bx.buffer(-1).contains(pt): return False
        if self.lane.contains(pt) or self.hs.contains(pt): return False
        if kinds is None: return self.cls(x, y) not in _BLOCK
        return self.cls(x, y) in kinds

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y) or "", 0.0)

    def foot(self, pts, kinds=None):
        """every point of a piece's footprint must be on free ground"""
        return all(self.ok(x, y, kinds) for x, y in pts)
    def spot(self, cx, cy, rad, r, kinds=None, tries=60):
        for _ in range(tries):
            a = r.uniform(0, 2 * math.pi); d = rad * math.sqrt(r.random())
            x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
            if self.ok(x, y, kinds): return x, y
        return None


# ------------------------------------------------------------------ pieces

def flowerbed(m, S, x, y, rx, ry, r, ang=0.0, kinds=None):
    t = np.linspace(0, 2 * math.pi, 16)[:-1]
    wob = 1 + .12 * np.sin(t * 3 + r.uniform(0, 6))
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(x + rx * wob[i] * math.cos(t[i]) * ca - ry * wob[i] * math.sin(t[i]) * sa,
            y + rx * wob[i] * math.cos(t[i]) * sa + ry * wob[i] * math.sin(t[i]) * ca) for i in range(len(t))]
    if not S.foot(pts + [(x, y)], kinds): return False
    poly = Polygon(pts)
    m.drape("soil", poly, .12, 2.0)
    ring3 = [(px, py, float(ground(px, py)) + .14) for px, py in pts]
    m.tube("kerb", ring3 + ring3[:1], .085, 4, caps=False)
    inner = poly.buffer(-.25)
    if inner.is_empty: return
    x0, y0, x1, y1 = inner.bounds
    for _ in range(int(poly.area / .7)):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)): break
        else: continue
        leafy = r.random() < .38
        col = LEAF if leafy else r.choice(FLOWERS)
        for _k in range(r.randint(9, 13)):                      # crossed quads: a tuft reads as a mass
            a = r.uniform(0, 6.28); rd = r.uniform(0, .34)
            fx, fy = cx + math.cos(a) * rd, cy + math.sin(a) * rd
            if not inner.contains(Point(fx, fy)): continue
            w = r.uniform(.16, .28) if leafy else r.uniform(.13, .24)
            h = r.uniform(.14, .22) if leafy else r.uniform(.24, .46)
            fz = .1 + ground(fx, fy)
            for rot in (r.uniform(0, 3.14), r.uniform(0, 3.14) + 1.3):
                c2, s2 = math.cos(rot), math.sin(rot); dx, dy = c2 * w / 2, s2 * w / 2
                m.quad("plastic", (fx - dx, fy - dy, fz), (fx + dx, fy + dy, fz),
                       (fx + dx, fy + dy, fz + h), (fx - dx, fy - dy, fz + h), color=col)

    return True


def sandbox(m, S, x, y, w, r, ang=0.0, kinds=None):
    z = float(ground(x, y)) + .06
    ca, sa = math.cos(ang), math.sin(ang)
    d = w * .8
    pts = [(x + ca * u * w / 2 - sa * v * d / 2, y + sa * u * w / 2 + ca * v * d / 2)
           for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    big = [(x + (px - x) * 1.25, y + (py - y) * 1.25) for px, py in pts]
    if not S.foot(big, kinds): return False
    m.polygon("sand", pts, z=z + .13)
    h = .3
    for i in range(4):
        p, q = pts[i], pts[(i + 1) % 4]
        m.wall("wood", Wall(p, q, z, z + h), color="#8a6a48")
    return True


def clothesline(m, S, x, y, ang, L, r, kinds=None):
    z = float(ground(x, y)) + .06
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    if not S.foot([(x + ca * L * i / 8, y + sa * L * i / 8) for i in range(9)], kinds): return False
    for s in (0.0, L):
        px, py = x + ca * s, y + sa * s
        m.tube("metal_dark", [(px, py, z), (px, py, z + 2.2)], .035, 5)
    for k, (dz, sag) in enumerate(((2.15, .18), (1.85, .22), (1.55, .16))):
        pts = []
        for i in range(8):
            t = i / 7.0
            pts.append((x + ca * L * t, y + sa * L * t, z + dz - sag * math.sin(math.pi * t)))
        m.tube("metal", pts, .007, 3, caps=False)
        if k == 0:
            for t in r.sample(range(1, 7), min(3 + k, r.randint(3, 5))):
                t /= 7.0
                cx, cy = x + ca * L * t, y + sa * L * t
                cz = z + dz - sag * math.sin(math.pi * t)
                w = r.uniform(.7, 1.1); h = r.uniform(.9, 1.4)
                col = r.choice(("#c8c2b4", "#9db28c", "#c9d4da", "#b5825a", "#d9cbb0"))
                nx, ny = -sa * w / 2, ca * w / 2
                m.quad("fabric", (cx - nx, cy - ny, cz), (cx + nx, cy + ny, cz),
                       (cx + nx + sa * .06, cy + ny - ca * .06, cz - h), (cx - nx + sa * .06, cy - ny - ca * .06, cz - h), color=col)
    return True


def tyre_stack(m, S, x, y, n, col, kinds=None):
    if not S.foot([(x + math.cos(a) * .42, y + math.sin(a) * .42) for a in np.linspace(0, 6.28, 8, endpoint=False)] + [(x, y)], kinds): return False
    z = float(ground(x, y)) + .06
    for i in range(n):
        m.revolve("rubber", [(.19, 0), (.34, .02), (.34, .20), (.19, .22)], (x, y, z + .22 * i), sides=8, color=col)
    return True


def volleyball_net(m, S, x, y, ang, r, kinds=None):
    """two steel posts + a see-through net across the pitch short axis:
    dark bands with gaps and thin vertical strings, both faces drawn"""
    z = float(ground(x, y)) + .06
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    half = 5.0                                   # 9 m net width + posts just outside
    if not S.foot([(x - ca * (half + .15), y - sa * (half + .15)), (x + ca * (half + .15), y + sa * (half + .15)), (x, y)], kinds): return False
    for s in (-half - .15, half + .15):
        px, py = x + ca * s, y + sa * s
        m.tube("metal_dark", [(px, py, z), (px, py, z + 2.43)], .05, 6)
    p0 = (x - ca * half, y - sa * half, z + 2.35)
    p1 = (x + ca * half, y + sa * half, z + 2.35)
    m.quad("metal", p0, p1, (p1[0], p1[1], z + 2.25), (p0[0], p0[1], z + 2.25), color="#e8e4da")   # white top band
    NET = "#4a463f"

    def band(u0, u1, z0, z1):                     # one horizontal mesh band, front and back
        a = (x + ca * u0, y + sa * u0, z0); b = (x + ca * u1, y + sa * u1, z0)
        c = (b[0], b[1], z1); d = (a[0], a[1], z1)
        m.quad("fabric", a, b, c, d, color=NET)
        m.quad("fabric", d, c, b, a, color=NET)

    zb = z + .16                                  # bands with 15 cm gaps: sky shows through
    while zb + .04 < z + 2.24:
        band(-half, half, zb, zb + .04)
        zb += .19
    for u in np.arange(-half, half + .01, .5):    # vertical strings
        px, py = x + ca * float(u), y + sa * float(u)
        m.tube("fabric", [(px, py, z + .14), (px, py, z + 2.3)], .009, 3, color=NET)


# ------------------------------------------------------------------ build

def build(cell, m, lod):
    if lod: return
    r = rng(cell, "detail")
    S = Site(cell)

    # ---- the volleyball pitch at the north edge: net across the middle
    p = S.spot(-179, -809, 5, r, ("pitch",))
    if p: volleyball_net(m, S, p[0], p[1], 0, r)

    # ---- the Bulgaria mini-complex plaza (-25,-982): one flowerbed, sandbox-ish beds
    for i, (bx, by) in enumerate(((-30, -978), (-20, -977))):
        if S.ok(bx, by, ("pavement", "path_paved", "yard", "parking", "grass")):
            flowerbed(m, S, bx, by, r.uniform(2.2, 3.2), r.uniform(1.5, 2.2), r, ang=r.uniform(0, 3.14))

    # ---- benches' shade at the old houses w445988248 / w313320942: lines, tyres
    for hx, hy in ((-71, -914), (-42, -912)):
        for _ in range(6):
            q = S.spot(hx, hy, 11, r, ("yard", "grass", "bare", "parking"))
            if not q: continue
            for _a in range(3):
                if clothesline(m, S, q[0], q[1], r.uniform(0, 180), r.uniform(4, 6), r): break
            else: continue
            break
        for _ in range(4):
            q = S.spot(hx, hy, 8, r, ("yard", "grass", "bare", "parking"))
            if q and tyre_stack(m, S, q[0], q[1], r.randint(1, 3), r.choice(("#3a3a3a", "#4a4238", "#5a4a3a"))): break

    # ---- a sandbox by the biggest playground (-113,-909)
    sb = S.spot(-113, -909, 7, r, ("grass", "yard", "playground"))
    if sb: sandbox(m, S, sb[0], sb[1], 2.6, r, ang=r.uniform(0, 1.5))


# ------------------------------------------------------------------ props


def shopfront(b, S):
    """bike rack + bin spots at a shop block: along the facade, off every ground-floor poi"""
    out = []
    gf = [p for p in (b.get("pois") or []) if str(p.get("level")) in ("0", "None", "-0.5", "0.5")]
    for p0 in sorted(gf, key=lambda p: p["at"])[:8]:
        e = next((e for e in b.edges if e["i"] == p0["edge"]), None)
        if e is None: continue
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        g = LineString([p, q])
        if g.length < 3: continue
        fx, fy = g.interpolate(min(max(p0["at"], 1.0), g.length - 1.0)).coords[0]
        nx, ny = e["normal"]
        rot = math.degrees(math.atan2(ny, nx)) + 90
        kind = "bin" if len(out) == 2 else "rack"
        tx, ty = fx + nx * 1.4, fy + ny * 1.4
        if S.ok(tx, ty, ("pavement", "path_paved")) and not any(math.dist((tx, ty), (u[1], u[2])) < 2.6 for u in out):
            out.append((kind, tx, ty, rot))
        if len(out) >= 3: break
    return out[:3]


def place(cell):
    r = rng(cell, "place")
    S = Site(cell)

    # ---- bench + bin at each playground, on the concrete edge or the grass beside it
    for px, py in ((-113, -909), (-156, -968), (-178, -942)):
        for _ in range(20):
            bx, by = S.spot(px, py, 8, r, ("playground", "pavement", "path_paved", "grass", "yard"))
            if bx is None: break
            # face back to the playground centre
            rot = math.degrees(math.atan2(py - by, px - bx)) + 90
            yield "furniture/bench_iron", bx, by, S.z(bx, by), rot, .95
            tx, ty = bx + 1.4, by + 1.4
            if S.ok(tx, ty, ("playground", "pavement", "path_paved", "grass", "yard")):
                yield "furniture/bin_steel", tx, ty, S.z(tx, ty), r.uniform(0, 360), 1.0
            break

    # ---- bike racks and bins at the shop blocks (supermarket Борово, БН Брадърс, Helios, Айрумова)
    for bid in ("w166215387", "w1224976713", "w166216905", "w1360164749", "w227097915"):
        b = D.by_id.get(bid)
        if b is None or b.get("cell") != cell: continue
        for kind, tx, ty, rot in shopfront(b, S):
            name = "furniture/bike_rack" if kind == "rack" else "furniture/bin_steel"
            yield name, tx, ty, S.z(tx, ty), rot, 1.0

    # ---- benches at the Bulgaria complex plaza and the tower entry (229, -140,-944)
    for (bx, by) in ((-28, -976), (-22, -976)):
        if S.ok(bx, by, ("pavement", "path_paved", "yard")):
            yield "furniture/bench_iron", bx, by, S.z(bx, by), r.uniform(0, 180), .95
    q = S.spot(-140, -938, 6, r, ("pavement", "path_paved", "yard"))
    if q:
        yield "furniture/bench_iron", q[0], q[1], S.z(q[0], q[1]), 90, .95
        q2 = S.spot(q[0] + 2, q[1], 3, r, ("pavement", "path_paved", "yard"))
        if q2: yield "furniture/bin_steel", q2[0], q2[1], S.z(q2[0], q2[1]), 20, 1.0

    # ---- shrubs and a picnic table where the grass strips are
    for (sx, sy) in ((-131, -930), (-126, -926), (-149, -913), (-146, -916), (-121, -866), (-125, -870), (-152, -862)):
        if S.ok(sx, sy, ("grass", "yard", "wood")):
            yield "trees/shrub_b", sx, sy, float(ground(sx, sy)) + .06, r.uniform(0, 360), r.uniform(.8, 1.3)
    if S.ok(-129, -927, ("grass", "yard")):
        yield "furniture/picnic_table", -129, -927, S.z(-129, -927), r.uniform(0, 180), 1.0