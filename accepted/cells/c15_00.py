"""c15_00 - the south end of the park: the two lakes ("Скритото езеро", "Островът с
папурите"), the beech wood, and at the west corner the church under construction and the
two little retail pavilions on Хенрик Ибсен.

What this file adds:
  * reed and papyrus clumps along the lake shores - the big lake is literally named
    "the island with the papyrus", so its edge grows the thing;
  * three picnic tables on the south shore (place());
  * benches, bins, lamps and trees come from the map data and the shared modules.
"""
import math
from shapely.geometry import Polygon, Point
from ks import D, cell_box, ground, rng

REEDS = ["#77854a", "#83904f", "#6d7a44", "#8d9455"]   # dry-summer reed greens
PAPYRS = ["#5f7a3a", "#556f34", "#688440"]


def _lakes(cell):
    out = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == "natural=water":
            out.append((a["tags"].get("name") or "", Polygon(a["ring"], a.get("holes") or [])))
    return out


def _clump(m, x, y, z, r, pap):
    """one reed / papyrus clump: blade cards, papyrus with an umbel on top"""
    col = r.choice(PAPYRS) if pap else r.choice(REEDS)
    h = r.uniform(1.9, 2.7) if pap else r.uniform(1.1, 1.8)
    for k in range(r.randint(7, 11)):
        a = r.uniform(0, 2 * math.pi)
        t = r.uniform(0.10, 0.38)
        dx, dy = math.cos(a) * t, math.sin(a) * t
        w = 0.05
        px, py = -dy * w, dx * w
        m.quad("leaf", (x - px, y - py, z), (x + px, y + py, z),
               (x + dx + px, y + dy + py, z + h), (x + dx - px, y + dy - py, z + h),
               color=col, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    if pap:
        for k in range(r.randint(7, 10)):
            a = k / 6 * 2 * math.pi + r.uniform(-0.2, 0.2)
            L = r.uniform(0.28, 0.42)
            dx, dy = math.cos(a) * L, math.sin(a) * L
            m.quad("leaf", (x, y, z + h), (x + dx * 0.4, y + dy * 0.4, z + h + 0.10),
                   (x + dx, y + dy, z + h - 0.02), (x, y, z + h),
                   color=col, uv=[(0, 0), (0.5, 1), (1, 0.4), (0, 0)])


def build(cell, m, lod):
    r = rng(cell, "reeds")
    if lod > 0:
        return
    inner = cell_box(cell).buffer(-1.0)   # keep clumps off the cell border
    for nm, g in _lakes(cell):
        pap = "папур" in nm
        ring = list(g.exterior.coords)[:-1]
        cx, cy = g.centroid.x, g.centroid.y
        acc, nxt = 0.0, 0.0
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 1e-6:
                continue
            s = nxt
            while s <= L:
                t = s / L
                x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                # step out of the water, onto the bank; two rows so the edge reads dense
                vx, vy = x - cx, y - cy
                d = math.hypot(vx, vy) or 1.0
                for off in (0.9, 2.3):
                    bx, by = x + vx / d * off, y + vy / d * off
                    if not g.contains(Point(bx, by)) and inner.contains(Point(bx, by)):
                        zg = float(ground(bx, by))
                        _clump(m, bx + r.uniform(-0.3, 0.3), by + r.uniform(-0.3, 0.3),
                               zg, r, pap or r.random() < 0.25)
                s += r.uniform(1.8, 3.2)
            nxt = s - L


def place(cell):
    r = rng(cell, "picnic")
    g = next((g for nm, g in _lakes(cell) if "Скритото" in nm), None)
    if g is None:
        return
    ring = list(g.exterior.coords)[:-1]
    cx, cy = g.centroid.x, g.centroid.y
    n = len(ring)
    for k in (int(n * 0.15), int(n * 0.45), int(n * 0.75)):
        x, y = ring[k]
        vx, vy = x - cx, y - cy
        d = math.hypot(vx, vy) or 1.0
        px, py = x + vx / d * 4.0, y + vy / d * 4.0
        if not g.contains(Point(px, py)):
            yield "furniture/picnic_table", px, py, float(ground(px, py)) + 0.06, \
                math.degrees(math.atan2(cy - py, cx - px)), 1.0