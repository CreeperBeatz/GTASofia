"""Cell c22_12 (Centre / Sredets west, around pl. Bash Bulgaria park edge, bul. Vasil Levski,
Dr Petar Beron, Lyuben Karavelov and Prof. Fritiof Nansen streets): a dense block of 1920s-70s
plastered masonry with big shared courts between the rows.

What the generic modules leave empty and this file adds (lod 0 only):
  - worn paved ribbons and clothes lines in the block courts (from the yard surfaces),
  - pavement cafe terraces (tables, parasols, chairs) in front of the mapped cafe / restaurant /
    bar doors, pushed out of the traffic lanes,
  - the two mapped billboards (no shared module draws them), plain poster panels, no brands,
  - a gravel look-out and spur path at the "Part of the Berlin Wall" memorial by the park,
  - a concrete apron and barrier arm at the NDC-parking guard hut,
  - planters by the pl. Bulgaria pavilion, benches and bike racks (place()).
Nothing goes into a traffic lane or inside a building; every height comes from ground(x, y).
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "parking": 0.0, "grass": 0.06, "wood": 0.06, "yard": 0.06}
PAVE = ("pavement", "path_paved", "cycleway", "steps")

CLOTH = ("#b9b2a4", "#a8b0b6", "#c4b8a8", "#8f9aa3", "#b5a48e", "#9d8a80")     # muted sheets
PARASOL = ("#a34f3e", "#77806b", "#b08a4e", "#8d9aa5", "#b5b0a2")               # faded canvas
POSTER = (("#b9ae94", "#6d7a84", "#a56a4e"), ("#8f9aa0", "#c2b9a2", "#5f6a70"), ("#c0b494", "#94574a", "#77806b"))


class Site:
    """surface lookup + z for one cell (small copy, cells stand alone)"""

    def __init__(self, cell):
        self.sf = surfaces(cell)
        self._prep = {k: shapely.prepare(g) for k, g in self.sf.items() if g is not None}

    def cls(self, x, y):
        pt = Point(x, y)
        for k in BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y):
        return self.cls(x, y) not in BLOCK

    def z(self, x, y, c=None):
        return float(ground(x, y)) + DZ.get(c if c is not None else self.cls(x, y), 0.0)


def _pois_ground(b):
    """[(x, y, ux, uy, kind, name)] of ground-floor cafe-ish POIs on the facade, u along the wall."""
    out = []
    ring = b.ring
    n = len(ring)
    for p in b.get("pois") or []:
        lv = p.get("level")
        if lv not in (None, "", 0, "0"): continue
        k = p.get("kind", "")
        if not k.startswith(("amenity=cafe", "amenity=restaurant", "amenity=fast_food", "amenity=bar", "amenity=ice_cream", "amenity=biergarten")): continue
        i = p.get("edge")
        if i is None or i >= n: continue
        p0, p1 = ring[i], ring[(i + 1) % n]
        L = math.dist(p0, p1)
        if L < 1e-6: continue
        d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
        e = next((e for e in b.edges if e["i"] == i), None)
        if e and e.get("normal"):
            nrm = tuple(e["normal"])
        else:
            nrm = (d[1], -d[0])
        out.append((p0[0] + d[0] * p["at"], p0[1] + d[1] * p["at"], nrm[0], nrm[1], d, k, p.get("name")))
    return out


# ================================================================ pieces
def _parasol_set(m, x, y, z, ang, r):
    """One cafe table with parasol and up to two chairs; ang = group rotation in degrees."""
    rad = math.radians(ang)
    sx, sy = -math.sin(rad), math.cos(rad)              # side axis of the group
    m.revolve("metal_dark", [(0.16, 0.0), (0.16, 0.03), (0.028, 0.05), (0.028, 2.58), (0.0, 2.58)], (x, y, z), 6, "#5d5f5c")
    m.revolve("fabric", [(1.32, 2.28), (0.86, 2.42), (0.34, 2.54), (0.03, 2.6)], (x, y, z), 8, r.choice(PARASOL))
    m.revolve("plastic", [(0.23, 0.0), (0.23, 0.035), (0.05, 0.06), (0.05, 0.71), (0.4, 0.72), (0.4, 0.755), (0.0, 0.755)], (x, y, z), 8, "#c9c5ba")
    for s in (1, -1):
        if s < 0 and r.random() < 0.45: continue
        cx, cy = x + sx * s * 0.72, y + sy * s * 0.72   # chair beside the table
        rot = math.degrees(math.atan2(-sy * s, -sx * s))  # chair faces the table
        m.box("plastic", (cx, cy, z + 0.45), (0.4, 0.42, 0.05), rot, "#7d8288", bottom=False)
        m.box("plastic", (cx + sx * s * 0.17, cy + sy * s * 0.17, z + 0.68), (0.05, 0.42, 0.42), rot, "#7d8288", bottom=False)


def _terrace(m, S, b, pois, r):
    """tables + parasols on the pavement in front of ground-floor cafe POIs of one building"""
    # group POIs that share a wall
    groups = {}
    for p in pois:
        groups.setdefault((round(p[0] * 9), round(p[1] * 9)), []).append(p)
    for key, ps in groups.items():
        # spread along the wall direction of the first POI
        ux, uy = ps[0][4]
        span = max(abs((q[0] - ps[0][0]) * ux + (q[1] - ps[0][1]) * uy) for q in ps)
        n = max(1, min(3, int((span + 4.5) / 3.0)))
        nx, ny = ps[0][2], ps[0][3]
        for k in range(n):
            t = (k - (n - 1) / 2) * 2.7
            x = ps[0][0] + ux * t + nx * 1.9
            y = ps[0][1] + uy * t + ny * 1.9
            c = S.cls(x, y)
            if c not in PAVE or R.in_lane(x, y, 0.6):     # tables belong on the pavement, not lawns
                q = R.push_out(x, y, 0.8)
                if q is None: continue
                x, y = q
                c = S.cls(x, y)
                if c not in PAVE: continue
            z = S.z(x, y, c)
            _parasol_set(m, x, y, z, math.degrees(math.atan2(-ny, -nx)) + 90, r)


def _courtyard(m, S, poly, r, lines):
    """worn paved ribbons through one block court + maybe a clothes line"""
    bx = poly.bounds
    W, Dp = bx[2] - bx[0], bx[3] - bx[1]
    if max(W, Dp) < 13: return
    cx, cy = poly.representative_point().x, poly.representative_point().y
    inner = poly.buffer(-1.1)
    segs = []
    if W >= 13:
        g = LineString([(bx[0] - 2, cy), (bx[2] + 2, cy)]).intersection(poly)
        segs += _long(g)
    if Dp >= 13:
        g = LineString([(cx, bx[1] - 2), (cx, bx[3] + 2)]).intersection(poly)
        segs += _long(g)
    for g in segs:
        if g.is_empty: continue
        ribbon = g.buffer(0.85, cap_style=1).intersection(inner)
        if ribbon.is_empty or ribbon.area < 8: continue
        tint = r.choice(("#c7c3b8", "#c2beb3", "#cbc7bc"))
        m.drape("paving_slab", ribbon, 0.12, 2, tint)
        for _ in range(max(2, int(ribbon.area / 40))):
            pt = g.interpolate(r.uniform(0.06, 0.94) * g.length)
            q = ribbon.intersection(Point(pt.x, pt.y).buffer(r.uniform(1.0, 2.4)))
            if q.is_empty or q.area < 0.5: continue
            m.drape("paving_slab", q, 0.145, 2, r.choice(("#b6b2a7", "#d2cec3", "#ada99e")))
    if poly.area > 420 and len(lines) < 2:
        # clothes line across the court, away from the walls
        a = r.uniform(0, math.pi)
        dx, dy = math.cos(a), math.sin(a)
        for L in (9.0, 7.0, 5.0):
            p0 = (cx - dx * L / 2, cy - dy * L / 2)
            p1 = (cx + dx * L / 2, cy + dy * L / 2)
            if all(S.ok(*p) and not R.in_lane(*p, 0.3) for p in (p0, p1, (cx, cy))):
                _clothesline(m, p0, p1, r)
                lines.append(1)
                break


def _long(g):
    """longest LineString parts of a geometry"""
    if g.is_empty: return []
    if g.geom_type == "LineString": return [g]
    ps = [p for p in shapely.get_parts(g) if p.geom_type == "LineString" and p.length > 5]
    ps.sort(key=lambda p: -p.length)
    return ps[:2]


def _clothesline(m, p0, p1, r):
    z0 = float(ground(*p0)) + 0.06
    z1 = float(ground(*p1)) + 0.06
    for (x, y, z) in (p0 + (z0,), p1 + (z1,)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.15)], 0.035, 6, "#6a6d68")
    m.tube("metal_dark", [(p0[0], p0[1], z0 + 2.1), (p1[0], p1[1], z1 + 2.1)], 0.008, 4, "#3f423f")
    L = math.dist(p0, p1)
    for k in range(3 + int(r.random() * 2)):
        t = r.uniform(0.12, 0.88)
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t
        z = z0 + (z1 - z0) * t + 2.08
        w = r.uniform(0.7, 1.15)
        h = r.uniform(0.75, 1.0)
        a = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) + math.pi / 2
        ax, ay = math.cos(a) * w / 2, math.sin(a) * w / 2
        col = r.choice(CLOTH)
        p = [(x - ax, y - ay, z), (x + ax, y + ay, z), (x + ax * 0.8, y + ay * 0.8, z - h), (x - ax * 0.8, y - ay * 0.8, z - h)]
        m.tri("fabric", [p[0], p[1], p[2]], color=col)
        m.tri("fabric", [p[0], p[2], p[3]], color=col)
        m.tri("fabric", [p[1], p[3], p[2]], color=col)
        m.tri("fabric", [p[1], p[0], p[3]], color=col)


def _billboards(m, cell):
    for p in D.points.get("billboard", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        if not R.push_out(x, y, 0.5): continue
        z = float(ground(x, y)) + 0.06
        r = rng(x, y, "billboard")
        rot = r.uniform(0, 180)
        a = math.radians(rot)
        ux, uy = math.cos(a), math.sin(a)               # panel width direction
        nx, ny = -uy, ux                                # panel normal
        Wp, Hp, zb = 4.0, 2.9, 2.35
        for s in (1, -1):
            lx, ly = x + ux * s * 1.3, y + uy * s * 1.3
            m.box("metal_dark", (lx, ly, z + zb / 2 + 0.1), (0.16, 0.16, zb + 0.2), rot, "#5c5f5c")
        # frame + poster, 12 cm thick
        m.box("metal_dark", (x, y, z + zb + Hp / 2), (Wp + 0.16, 0.14, Hp + 0.16), rot, "#63665f")
        cols = POSTER[r.randrange(len(POSTER))]
        for k in range(3):
            w = Wp / 3
            px, py = x + ux * (k - 1) * w, y + uy * (k - 1) * w
            ox, oy = nx * 0.09, ny * 0.09                   # 2 cm clear of the frame face
            z0, z1 = z + zb + 0.06, z + zb + Hp - 0.06
            m.quad("flat", (px - ux * w / 2 + ox, py - uy * w / 2 + oy, z0),
                   (px - ux * w / 2 + ox, py - uy * w / 2 + oy, z1),
                   (px + ux * w / 2 + ox, py + uy * w / 2 + oy, z1),
                   (px + ux * w / 2 + ox, py + uy * w / 2 + oy, z0), color=cols[k])


def _memorial(m, cell, S):
    for p in D.points.get("memorial", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        # gravel look-out around it and a worn spur from the park path (west);
        # dz above the grass cover so it stays visible
        m.drape("gravel", Point(x, y).buffer(2.7, resolution=8), 0.1, 2, "#c9c0aa")
        path = LineString([(x - 9.5, y + 2.2), (x - 5, y + 1.2), (x - 1.6, y + 0.2)]).buffer(0.75, cap_style=1)
        m.drape("gravel", path, 0.095, 2, "#c6bda7")


def _parking_hut(m, S):
    """concrete apron + barrier arm at the NDC-parking guard hut (west cell edge)"""
    b = D.by_id.get("w1367387483")
    if not b: return
    # pad in front of the west door, kept inside the cell (bounds start at x = 2600)
    zone = Point(2600.9, 890.9).buffer(2.7, resolution=6)
    for k in BLOCK:
        g = S.sf.get(k)
        if g is not None: zone = zone.difference(g)
    if zone.is_empty or zone.area < 4: return
    m.drape("concrete", zone, 0.13, 2, "#b7b3a8")
    # barrier arm across the drive in front of the door, hinge at its north end
    hx, hy = 2599.7, 892.55
    hz = float(ground(hx, hy)) + 1.15
    m.box("metal", (hx, hy, hz - 0.55), (0.22, 0.22, 1.1), 0, "#8a8d88")
    for k in range(4):
        m.tube("flat", [(hx, 892.55 - k * 0.8, hz), (hx, 891.75 - k * 0.8, hz)], 0.045, 6,
               "#a8493c" if k % 2 == 0 else "#d8d4ca")


def _planters(m, S, r):
    """concrete planters with shrub cards flanking the pl. Bulgaria pavilion"""
    b = D.by_id.get("w297386396")
    if not b: return
    ring, edges = b["ring"], b["edges"]
    n = len(ring)
    front = b.main_edge()["i"]                       # the side facing the square
    spots = []
    for i in (front % n, (front + 1) % n):           # the two corners of that side
        px, py = ring[i]
        # outward direction: averaged normal of the two edges meeting at this corner
        e0 = next((e for e in edges if e["i"] == (i - 1) % n), None)
        e1 = next((e for e in edges if e["i"] == i), None)
        if not (e0 and e1): continue
        vx, vy = e0["normal"][0] + e1["normal"][0], e0["normal"][1] + e1["normal"][1]
        L = math.hypot(vx, vy)
        if L < 1e-6: continue
        x, y = px + vx / L * 2.3, py + vy / L * 2.3
        if S.ok(x, y) and not R.in_lane(x, y, 0.5): spots.append((x, y))
    for (x, y) in spots:
        z = S.z(x, y)
        m.box("concrete", (x, y, z + 0.26), (1.15, 1.15, 0.52), 0, "#b3aea2")
        m.box("soil", (x, y, z + 0.5), (1.0, 1.0, 0.06), 0, "#6d5f4c")
        for k in range(3):
            sx, sy = x + r.uniform(-0.28, 0.28), y + r.uniform(-0.28, 0.28)
            s = r.uniform(0.5, 0.75)
            m.quad("leaf", (sx - s, sy, z + 0.5), (sx + s, sy, z + 0.5), (sx + s * 0.7, sy, z + 0.5 + s * 1.5), (sx - s * 0.7, sy, z + 0.5 + s * 1.5), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            m.quad("leaf", (sx, sy - s, z + 0.5), (sx, sy + s, z + 0.5), (sx, sy + s * 0.7, z + 0.5 + s * 1.5), (sx, sy - s * 0.7, z + 0.5 + s * 1.5), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


# ================================================================ entry points
def build(cell, m, lod):
    if lod > 0: return
    S = Site(cell)
    r = rng(cell, "courts")
    lines = []
    yard = S.sf.get("yard")
    if yard is not None:
        for poly in shapely.get_parts(yard):
            if poly.geom_type == "Polygon" and poly.area > 120:
                _courtyard(m, S, poly, r, lines)
    for b in D.buildings:
        if b["cell"] != cell or b.get("kind") == "retail": continue
        pois = _pois_ground(b)
        if pois:
            _terrace(m, S, b, pois, rng(b["id"], "terrace"))
    _billboards(m, cell)
    _memorial(m, cell, S)
    _parking_hut(m, S)
    _planters(m, S, rng(cell, "planters"))


def place(cell):
    """benches and bike racks the data does not name"""
    S = Site(cell)
    # look-out benches by the Berlin Wall memorial, facing the city (east)
    for p in D.points.get("memorial", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        for dy in (2.0, -2.0):
            bx, by = x - 1.2, y + dy
            if S.ok(bx, by):
                yield "furniture/bench_iron", bx, by, S.z(bx, by), 8.0 + dy * 3, 1.0
    # one bench in each big court, on the worn path
    yard = S.sf.get("yard")
    if yard is not None:
        for poly in shapely.get_parts(yard):
            if poly.geom_type == "Polygon" and poly.area > 420:
                c = poly.representative_point()
                bx, by = c.x + 1.4, c.y
                if S.ok(bx, by) and not R.in_lane(bx, by, 0.3):
                    yield "furniture/bench", bx, by, S.z(bx, by), rng(bx, by, "seat").uniform(0, 360), 1.0
    # bike racks by the busiest cafe doors
    for bid in ("w692315915", "w65699526", "w692315921"):
        b = D.by_id.get(bid)
        if not b: continue
        pois = _pois_ground(b)
        if not pois: continue
        px, py, nx, ny, d, k, name = pois[0]
        x, y = px + nx * 1.3 + d[0] * 2.6, py + ny * 1.3 + d[1] * 2.6
        if S.ok(x, y) and not R.in_lane(x, y, 0.4):
            yield "furniture/bike_rack", x, y, S.z(x, y), math.degrees(math.atan2(ny, nx)), 1.0