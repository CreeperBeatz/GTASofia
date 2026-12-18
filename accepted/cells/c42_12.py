"""c42_12 place details: worn dirt paths growing out of every free facade (a band along
the wall plus radial trails), benches around the athletics track of the Geo Milev park,
a playground at DG 154, clothes lines in the house yards on Marko Bochar, bins by the
stairwells and a transformer hut at the west end of bl.45.

Standalone file: the Site helper and the little mesh builders are copied into every cell
file on purpose (gen/cells files never import from each other).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_OPEN = ("grass", "yard", "wood", "playground", "pitch", "flowerbed", "bare", "industrial")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_WALK = 0.105            # the worn earth sheet above terrain (the concrete apron is 0.08)
_SOIL = "#b0c4d6"        # cool tint over the russet soil texture: dusty grey earth
_SAND = "#dee3e2"        # pale playground sand
_SKIP = ("path_paved", "path_unpaved", "pavement", "cycleway", "steps", "building",
         "cut", "carriageway", "tram_bed", "water", "pitch", "parking")
_STOP = ("building", "cut", "carriageway", "tram_bed", "water", "parking")


class Site:
    """Surface lookup, free-spot search and facade sampling for one cell."""

    def __init__(self, cell):
        self.cell = cell
        self.sf = {k: v for k, v in surfaces(cell).items() if v is not None}
        self.clip = sbox(*D.cells[cell]["bounds"])
        self.blds = [b for b in D.buildings if b.poly().intersects(self.clip.buffer(25))]
        self.bunion = unary_union([b.poly() for b in self.blds])

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        for k, g in self.sf.items():
            if k not in _BLOCK and shapely.covers(g, pt):
                return k
        return None

    def z(self, x, y, dz=0.0):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0) + dz

    def free(self, x, y, kinds=_OPEN):
        """A standing spot: inside the cell, on open ground, out of the lanes and the buildings."""
        pt = Point(x, y)
        if not self.clip.buffer(1.5).covers(pt):
            return False
        if self.cls(x, y) not in kinds:
            return False
        if roads.in_lane(x, y, 0.25):
            return False
        if shapely.distance(self.bunion, pt) < 0.45:
            return False
        return True

    def spot(self, x, y, rmax=12.0, step=0.8, kinds=_OPEN):
        """Nearest free standing spot around (x, y) - a deterministic spiral, so build()
        and place() always agree."""
        if self.free(x, y, kinds):
            return float(x), float(y)
        for rr in np.arange(step, rmax, step):
            for a in np.linspace(0, 2 * math.pi, max(10, int(2 * math.pi * rr / step)), endpoint=False):
                xx, yy = x + rr * math.cos(a), y + rr * math.sin(a)
                if self.free(xx, yy, kinds):
                    return float(xx), float(yy)
        return None

    def edges(self):
        """(building, p, q, outward normal) of every free edge longer than 3 m."""
        for b in self.blds:
            ring = [tuple(p[:2]) for p in b.ring]
            n = len(ring)
            for e in b.get("edges", []):
                if e.get("party", 0) > 0.5:
                    continue
                L = e.get("len", 0)
                if L < 3.0:
                    continue
                p = np.array(ring[e["i"]], float)
                q = np.array(ring[(e["i"] + 1) % n], float)
                nrm = np.array(e["normal"], float)
                yield b, p, q, nrm / (np.hypot(*nrm) or 1.0)

    def face_out(self, x, y):
        """Rotation (deg) so +x points away from the nearest building."""
        q = nearest_points(Point(x, y), self.bunion)[1]
        return math.degrees(math.atan2(y - q.y, x - q.x))


def worn_paths(site):
    """The social-trail network: a dirt band along every free facade plus radial trails
    walking out of it until a building, a road, a parking lot or the cell edge stops them."""
    bands, trails = [], []
    for b, p, q, nrm in site.edges():
        L = float(np.hypot(*(q - p)))
        u = (q - p) / L
        r = rng(b.id, "walk", site.cell)
        bands.append(LineString([p + nrm * 1.1, q + nrm * 1.1]).buffer(r.uniform(0.8, 1.05), cap_style=2))
        for t in np.arange(2.5, L - 1.0, 5.0):
            s = p + u * t + nrm * 1.1
            dmax = r.uniform(9.0, 34.0)
            pts, d = [s], 0.0
            while d < dmax:
                w = s + nrm * (d + 0.8)
                if not site.clip.buffer(-1.2).covers(Point(*w)):
                    break
                if site.cls(*w) in _STOP:
                    break
                pts.append(w)
                d += 0.8
            if d >= 3.0:
                trails.append(LineString(pts).buffer(r.uniform(0.65, 0.95)))
    worn = unary_union(bands + trails).intersection(site.clip)
    skip = [site.sf[k] for k in _SKIP if site.sf.get(k) is not None]
    if skip:
        worn = worn.difference(unary_union(skip))
    return worn


def clothesline(m, site, p, q):
    """Two steel poles and two sagging lines between them (yard clothes lines)."""
    zp, zq = float(ground(*p)), float(ground(*q))
    for (x, y), zg in ((p, zp), (q, zq)):
        m.tube("metal_dark", [(x, y, zg - 0.05), (x, y, zg + 2.15)], 0.03, sides=6, color="#63666a")
    for h, sag in ((1.95, 0.14), (1.5, 0.11)):
        pts = []
        for t in np.linspace(0, 1, 9):
            x = p[0] + (q[0] - p[0]) * t
            y = p[1] + (q[1] - p[1]) * t
            z = zp + (zq - zp) * t + h - sag * math.sin(math.pi * t)
            pts.append((x, y, z))
        m.tube("metal_dark", pts, 0.007, sides=4, color="#54575b")


def pair(site, ax, ay, seed):
    """Two free poles 5-8.5 m apart with a clear line between them."""
    r = rng(site.cell, "line", seed)
    p = site.spot(ax, ay, rmax=8.0)
    if p is None:
        return None
    for _ in range(16):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(5.0, 8.5)
        q = (p[0] + d * math.cos(a), p[1] + d * math.sin(a))
        if not site.free(*q):
            continue
        ok = True
        for t in np.linspace(0, 1, 11):
            if not site.free(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t):
                ok = False
                break
        if ok:
            return p, q
    return None


def hut(m, site, ax, ay, seed):
    """A small concrete transformer box on the yard edge."""
    r = rng(site.cell, "hut", seed)
    s = site.spot(ax, ay, rmax=10.0)
    if s is None:
        return
    x, y = s
    rot = r.uniform(0, 180)
    c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u, v in ((-0.68, -0.5), (0.68, -0.5), (0.68, 0.5), (-0.68, 0.5)):
        if not site.free(x + u * c - v * sn, y + u * sn + v * c):
            return
    zg = float(ground(x, y))
    m.box("concrete", (x, y, zg + 0.875), (1.15, 0.8, 1.75), rot=rot, color="#b6b4ad")
    m.box("concrete", (x, y, zg + 1.79), (1.35, 1.0, 0.08), rot=rot, color="#a5a39c")
    m.box("metal_dark", (x + 0.59 * c, y + 0.59 * sn, zg + 0.72), (0.03, 0.6, 1.3), rot=rot, color="#4c4f52")


def build(cell, m, lod):
    if lod:
        return
    site = Site(cell)
    worn = worn_paths(site)
    # ---- the DG 154 playground: a sand circle, worn paths kept off it
    plays = [(6776, 944, 4.8)]
    for ax, ay, sr in plays:
        s = site.spot(ax, ay, rmax=9.0, kinds=("grass", "yard", "playground"))
        if s is None:
            continue
        g = Point(*s).buffer(sr, resolution=24)
        worn = worn.difference(g)
        m.drape("sand", g, 0.085, 4, _SAND)
    # ---- clothes lines in the house yards on Marko Bochar
    for ax, ay in ((6764, 970), (6783, 987)):
        pr = pair(site, ax, ay, (ax, ay))
        if pr:
            clothesline(m, site, *pr)
    # ---- transformer hut at the west end of bl.45
    hut(m, site, 6758, 814, "bl45")
    m.drape("soil", worn, _WALK, 2, _SOIL)


def place(cell):
    site = Site(cell)
    out = []
    # ---- bins (and the odd trash bag) along the free facades, near the stairwells
    for b, p, q, nrm in site.edges():
        L = float(np.hypot(*(q - p)))
        if L < 7:
            continue
        u = (q - p) / L
        rr = rng(b.id, "bin", cell)
        for k in range(max(1, int(L / 17))):
            t = (k + 0.5) * L / max(1, int(L / 17)) + rr.uniform(-2.5, 2.5)
            if t < 1.0 or t > L - 1.0:
                continue
            s = p + u * t + nrm * rr.uniform(1.7, 2.7)
            if not site.free(*s):
                continue
            nm = "furniture/bin_steel" if rr.random() < 0.6 else "furniture/bin_stone"
            out.append((nm, float(s[0]), float(s[1]), site.z(*s), rr.uniform(0, 360), 1.0))
            if rr.random() < 0.3:
                g = s + nrm * 0.8 + u * rr.uniform(-0.7, 0.7)
                if site.free(*g):
                    out.append(("furniture/trashbag", float(g[0]), float(g[1]), site.z(*g), rr.uniform(0, 360), rr.uniform(0.8, 1.1)))
    # ---- benches around the athletics track of the park
    g = site.sf.get("pitch")
    for part in getattr(g, "geoms", [g]) if g is not None else []:
        if part.geom_type != "Polygon" or part.area < 400:
            continue
        c = part.centroid
        n = max(4, int(part.length / 16))
        for i in range(n):
            pt = part.exterior.interpolate(i * part.length / n + 4)
            d = np.array([pt.x - c.x, pt.y - c.y])
            d = d / (np.hypot(*d) or 1)
            s = np.array([pt.x, pt.y]) + d * 1.9
            if not site.free(*s, kinds=("grass", "wood")):
                continue
            rr = rng(cell, "trackbench", round(s[0], 1), round(s[1], 1))
            nm = rr.choice(["furniture/bench", "furniture/bench_iron", "furniture/bench_flat", "furniture/bench_iron_flat"])
            rot = math.degrees(math.atan2(c.y - s[1], c.x - s[0])) + rr.uniform(-8, 8)
            out.append((nm, float(s[0]), float(s[1]), site.z(*s), rot, rr.uniform(0.94, 1.05)))
    # ---- playground equipment at DG 154 (on the sand, 3.3 m apart, facing the middle)
    s = site.spot(6776, 944, rmax=9.0, kinds=("grass", "yard", "playground"))
    if s:
        cx, cy = s
        placed = []
        for nm in ("furniture/swing", "furniture/slide", "furniture/seesaw", "furniture/spring_rider"):
            got = None
            for rr in np.arange(2.2, 4.5, 0.55):
                for a in np.linspace(0.7, 2 * math.pi, max(8, int(2 * math.pi * rr / 0.8)), endpoint=False):
                    x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
                    if not site.free(x, y, kinds=("grass", "yard", "playground")):
                        continue
                    if any(math.hypot(x - px, y - py) < 3.3 for px, py in placed):
                        continue
                    got = (x, y)
                    break
                if got:
                    break
            if not got:
                continue
            x, y = got
            placed.append(got)
            rr = rng(cell, "play", nm)
            z = float(ground(x, y)) + 0.08
            rot = math.degrees(math.atan2(cy - y, cx - x)) + rr.uniform(-25, 25)
            out.append((nm, x, y, z, rot, rr.uniform(0.95, 1.05)))
        # two bike racks at the edge of the yard
        for bx, by in ((6771, 951), (6781, 950)):
            b = site.spot(bx, by, rmax=5.0, kinds=("grass", "yard"))
            if b:
                rr = rng(cell, "rack", bx, by)
                out.append(("furniture/bike_rack", b[0], b[1], site.z(*b), site.face_out(*b) + rr.uniform(-15, 15), 1.0))
    # ---- a few benches facing the blocks
    for ax, ay in ((6791, 882), (6640, 864), (6688, 824)):
        b = site.spot(ax, ay, rmax=7.0, kinds=("grass", "yard"))
        if b:
            rr = rng(cell, "bench", ax, ay)
            nm = rr.choice(["furniture/bench", "furniture/bench_iron", "furniture/bench_flat"])
            out.append((nm, b[0], b[1], site.z(*b), site.face_out(*b) + rr.uniform(-12, 12), rr.uniform(0.95, 1.05)))
    return out