"""c09_03 - Borovo south: Bulgaria blvd offices, the Poduevo houses and the shops between.
Details the generic modules skip: cafe terraces at the street restaurants (Прованс, uhanie,
Павилион 24), bike racks and bins at the big shop blocks (Тортеса, Evea, Atera),
bench rows under the blvd trees, clothes lines and tyre beds at the old house rows.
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


def cafe_table(m, S, x, y, z, r, kinds=("pavement", "path_paved", "yard", "parking")):
    ang = r.uniform(0, 6.28)
    ring = [(x + math.cos(a) * 1.25, y + math.sin(a) * 1.25) for a in np.linspace(0, 6.28, 8, endpoint=False)]
    if not S.foot(ring, kinds): return False
    m.box("wood", (x, y, z + .72), (.72, .72, .045), rot=math.degrees(ang), color="#9a7a52")
    m.box("metal_dark", (x, y, z + .36), (.07, .07, .72))
    m.box("metal_dark", (x, y, z + .02), (.44, .44, .04))
    for side in (0, math.pi):                      # two chairs
        cx, cy = x + math.cos(ang + side) * .85, y + math.sin(ang + side) * .85
        a2 = ang + side
        m.box("wood", (cx, cy, z + .44), (.4, .4, .04), rot=math.degrees(a2), color="#8a6a48")
        bx, by = cx + math.cos(a2) * .18, cy + math.sin(a2) * .18
        m.box("wood", (bx, by, z + .68), (.4, .05, .45), rot=math.degrees(a2), color="#8a6a48")
        for dx, dy in ((.16, .16), (-.16, .16), (.16, -.16), (-.16, -.16)):
            m.box("metal_dark", (cx + dx, cy + dy, z + .21), (.035, .035, .42))
    return True


def terrace(m, S, bid, r, tables=3):
    """cafe tables 2.2 m out from a street edge of the building"""
    b = D.by_id.get(bid)
    if b is None or b.get("cell") != "c09_03": return
    for e in b.edges:
        if e["party"] > .5: continue
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        g = LineString([p, q])
        if g.length < 6: continue
        nx, ny = e["normal"]
        n = 0
        for t in np.linspace(.25, .75, 5):
            fx, fy = g.interpolate(float(t) * g.length).coords[0]
            tx, ty = fx + nx * 1.7, fy + ny * 1.7
            if S.ok(tx, ty, ("pavement", "path_paved", "yard", "parking")):
                if cafe_table(m, S, tx, ty, S.z(tx, ty), r):
                    n += 1
                if n >= tables: break
        if n: break


# ------------------------------------------------------------------ build

def build(cell, m, lod):
    if lod: return
    r = rng(cell, "detail")
    S = Site(cell)

    # ---- restaurant terraces at the street level
    terrace(m, S, "w446004343", r)                 # Прованс, bakery-cafe
    terrace(m, S, "w1548818390", r, tables=2)      # uhanie
    terrace(m, S, "w166217798", r, tables=2)       # Pavilion 24

    # ---- flowerbeds on the Bulgaria blvd strip (170..200, -1004..-937)
    for (bx, by) in ((174, -999), (183, -985), (192, -970)):
        if S.ok(bx, by, ("grass", "yard", "pavement", "path_paved")):
            flowerbed(m, S, bx, by, r.uniform(2.4, 3.4), r.uniform(1.6, 2.4), r, ang=r.uniform(0, 3.14))

    # ---- the old house rows: lines and tyre beds in the yards
    for hx, hy in ((151, -847), (171, -876), (18, -917), (24, -921)):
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

    # ---- benches in the shade of the big trees, turned to the tree
    n = 0
    for p in D.points.get("tree", []):
        if p.get("cell") != cell or n >= 8: continue
        h = p.get("h") or 0
        if h and h < 11: continue
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        for _ in range(3):
            a = r.uniform(0, 6.28)
            bx, by = x + math.cos(a) * 2.0, y + math.sin(a) * 2.0
            if S.ok(bx, by, ("grass", "yard", "wood", "pavement", "path_paved", "path_unpaved")):
                rot = math.degrees(math.atan2(y - by, x - bx)) + 90
                yield "furniture/bench_iron", bx, by, S.z(bx, by), rot, .95
                n += 1
                break

    # ---- bike racks and bins at the big shop blocks
    for bid in ("w166214760", "w1220144966", "w313320643", "w208238490", "w511569603", "w697631566"):
        b = D.by_id.get(bid)
        if b is None or b.get("cell") != cell: continue
        for kind, tx, ty, rot in shopfront(b, S):
            name = "furniture/bike_rack" if kind == "rack" else "furniture/bin_steel"
            yield name, tx, ty, S.z(tx, ty), rot, 1.0

    # ---- benches at the tower 231 entry and along the blvd strip
    for (bx, by, rot) in ((20, -990, 90), (24, -986, 120), (176, -996, 0), (186, -982, 30)):
        q = (bx, by) if S.ok(bx, by, ("pavement", "path_paved", "grass", "yard")) else S.spot(bx, by, 5, r, ("pavement", "path_paved", "grass", "yard"))
        if q:
            yield "furniture/bench_iron", q[0], q[1], S.z(q[0], q[1]), rot, .95

    # ---- shrubs on the grass strips and by the courtyards
    for (sx, sy) in ((173, -994), (178, -1000), (188, -975), (195, -965), (172, -988), (66, -940), (70, -936)):
        if S.ok(sx, sy, ("grass", "yard", "wood")):
            yield "trees/shrub_b", sx, sy, float(ground(sx, sy)) + .06, r.uniform(0, 360), r.uniform(.8, 1.3)