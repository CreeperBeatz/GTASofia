"""c03_00 Buxton North: street-level wear and courtyard life on top of the generic ground.

The 1958 block row runs diagonally between bul. Bratyia Bukston (SW) and Boyanski
vazhod (NE); old 1930s houses line Boyanski vazhod, garages crowd the south end.
What the shared ground modules leave empty and this file adds:
  * worn desire paths across the grass between block entrances and the boulevards
  * flowerbeds with shrubs at the foot of each block, on the boulevard side
  * clothes lines in the courtyards between the blocks
  * wooden planter boxes and concrete tubs along the house row and the garages
All heights come from ground(x, y). Every detail is tested against the traffic
lanes, the building footprints and the cell bounds before it is drawn.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox

from ks import D, ground, rng, surfaces

CELL = "c03_00"
BLOCKS = ["w166217879", "w166218455", "w166218716", "w166218953", "w166219100"]
HOUSES = ["w305841980", "w1207894841", "w1207894843", "w305841982", "w305841959",
          "w1498913055", "w305841986", "w305841960", "w305841977", "w1207894842"]
GARAGES = ["w313430945", "w1250860608", "w1236351015", "w535029572", "m1899118547"]

PATH_W = 0.85           # worn path half-width
CLOTH = ["#b3ab9c", "#8fa3b8", "#b98d5f", "#a89f8d", "#7e93a8"]
SHRUB = ["#7d9a5e", "#86a065", "#75935a"]
WOOD = ["#6b4a33", "#7a5a3d", "#5d452f"]


def _guards(cell):
    """(lane, buildings, inner box) exactly the way the checker measures them."""
    from ks import roads as RO
    bx = D.cells[cell]["bounds"]
    near = sbox(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge")
                              and RO.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([shapely.Polygon(b["ring"]) for b in D.buildings
                            if shapely.Polygon(b["ring"]).intersects(near)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs, sbox(bx[0] + 3, bx[1] + 3, bx[2] - 3, bx[3] - 3)


def _ok(x, y, rad, lane, hs, inner):
    """A spot is fine when its disc stays off lanes, out of buildings and inside the cell."""
    q = Point(x, y).buffer(rad)
    if not inner.covers(q):
        return False
    if lane.intersects(q) or hs.intersects(q):
        return False
    return True


def _roads(cell):
    """Main street lines near the cell (service alleys excluded) as (LineString, name)."""
    from ks import roads as RO
    near = sbox(*D.cells[cell]["bounds"]).buffer(20)
    out = []
    for rd in RO.drivable():
        if rd.get("tunnel") or rd.get("bridge") or (rd.get("width") or 0) < 5.5:
            continue
        L = RO.line(rd)
        if L.intersects(near):
            out.append((L, (rd.get("tags") or {}).get("name") or ""))
    return out


def _toward(poly, lines, side=None):
    """Nearest point pair between a building polygon and a main road.
    side: +1 keep the road NE of the poly, -1 keep it SW. Returns (dist, pt_poly, pt_road, ang)."""
    best = None
    for L, name in lines:
        sl = shapely.shortest_line(L, poly)
        (ax, ay), (bx2, by2) = sl.coords[0], sl.coords[-1]   # a on road, b on poly
        p1, p2 = Point(ax, ay), Point(bx2, by2)
        if side is not None and side * ((p1.x - p2.x) + (p1.y - p2.y)) <= 0:
            continue
        if best is None or p1.distance(p2) < best[0]:
            best = (p1.distance(p2), p2, p1, math.atan2(p1.y - p2.y, p1.x - p2.x))
    return best


def _clothes_line(m, x, y, ang, r, lod):
    """Two posts, a sagging wire and a few hung cloths."""
    ux, uy = math.cos(ang), math.sin(ang)          # along the line
    nx, ny = -uy, ux                               # cloths hang to this side
    gz = ground(x, y)
    L = 8.0
    for s in (-1, 1):
        px, py = x + ux * L / 2 * s, y + uy * L / 2 * s
        g = ground(px, py)
        m.tube("metal", [(px, py, g - 0.05), (px, py, g + 1.9)], 0.035, 6, color="#787d82")
    wire = []
    for i in range(5):
        t = i / 4
        wire.append((x + ux * L * (t - 0.5), y + uy * L * (t - 0.5),
                     gz + 1.84 - 0.18 * math.sin(math.pi * t)))
    m.tube("metal_dark", wire, 0.012, 4, color="#3f4245")
    if lod:
        return
    for k in range(3):
        t0 = 0.14 + k * 0.27 + r.uniform(-0.03, 0.03)
        wd = r.uniform(0.9, 1.3)
        p0 = (x + ux * L * (t0 - 0.5), y + uy * L * (t0 - 0.5))
        p1 = (x + ux * L * (t0 + wd / L - 0.5), y + uy * L * (t0 + wd / L - 0.5))
        zt = gz + 1.80
        zb = zt - r.uniform(0.7, 1.0)
        bulge = r.uniform(0.06, 0.16)
        m.quad("fabric", (p0[0], p0[1], zt), (p1[0], p1[1], zt),
               (p1[0] + nx * bulge, p1[1] + ny * bulge, zb),
               (p0[0] + nx * bulge, p0[1] + ny * bulge, zb), r.choice(CLOTH))


def build(cell, m, lod):
    if cell != CELL:
        return
    S = surfaces(cell)
    grass = S.get("grass")
    r = rng(cell, "wear")
    lines = _roads(cell)
    lane, hs, inner = _guards(cell)

    # ---- worn desire paths: block entrances toward the nearer main road, on grass only
    if grass is not None and not grass.is_empty:
        step = 2 if lod == 0 else 8
        for bid in BLOCKS:
            poly = shapely.Polygon(D.by_id[bid]["ring"])
            t = _toward(poly, lines)
            if t is None or t[0] > 30:
                continue
            _, pp, pr, ang = t
            for k in range(2):                       # a couple of parallel ruts, slightly bent
                off = (k - 0.5) * 1.6
                a = (pp.x - math.sin(ang) * off, pp.y + math.cos(ang) * off)
                b = (pr.x - math.sin(ang) * off * 0.4, pr.y + math.cos(ang) * off * 0.4)
                mid = ((a[0] + b[0]) / 2 + math.cos(ang) * r.uniform(-1, 1),
                       (a[1] + b[1]) / 2 + math.sin(ang) * r.uniform(-1, 1))
                q = LineString([a, mid, b]).buffer(PATH_W, cap_style=2).intersection(grass)
                if q.is_empty or q.area < 2 or not inner.covers(q):
                    continue
                m.drape("soil", q, 0.11, step=step)

    if lod:
        return

    # ---- flowerbeds at the foot of each block, boulevard (SW) side
    for bid in BLOCKS:
        poly = shapely.Polygon(D.by_id[bid]["ring"])
        t = _toward(poly, lines, side=-1)
        if t is None or t[0] > 26:
            continue
        _, pp, pr, ang = t
        ca, sa = math.cos(ang), math.sin(ang)
        cx = pp.x + ca * 5.0 - sa * r.uniform(-8, 8)
        cy = pp.y + sa * 5.0 + ca * r.uniform(-8, 8)
        ring = [(cx + ca * u - sa * v, cy + sa * u + ca * v)
                for u, v in ((-2.6, -0.9), (2.6, -0.9), (2.6, 0.9), (-2.6, 0.9))]
        bed = shapely.Polygon(ring)
        if not inner.covers(bed) or lane.intersects(bed) or hs.intersects(bed):
            continue
        m.drape("soil", bed, 0.13, step=2)
        for u in (-1.7, 0.0, 1.7):
            sx, sy = cx + ca * u + r.uniform(-0.25, 0.25), cy + sa * u + r.uniform(-0.25, 0.25)
            h = r.uniform(0.35, 0.65)
            m.box("grass", (sx, sy, ground(sx, sy) + h / 2 + 0.1), (r.uniform(0.7, 1.0), r.uniform(0.7, 1.0), h),
                  ang * 180 / math.pi + r.uniform(-12, 12), r.choice(SHRUB))

    # ---- clothes lines in the courtyards between blocks (NE side)
    for a in BLOCKS[:-1]:
        poly = shapely.Polygon(D.by_id[a]["ring"])
        t = _toward(poly, lines, side=1)
        if t is None or t[0] > 30:
            continue
        _, pp, pr, ang = t
        x = pp.x + math.cos(ang) * 6.0
        y = pp.y + math.sin(ang) * 6.0
        if not _ok(x, y, 4.6, lane, hs, inner):
            continue
        _clothes_line(m, x, y, ang + math.pi / 2 + r.uniform(-0.2, 0.2), r, lod)

    # ---- planter boxes along the house row on Boyanski vazhod
    for i, bid in enumerate(HOUSES):
        if i % 2:
            continue
        poly = shapely.Polygon(D.by_id[bid]["ring"])
        t = _toward(poly, lines, side=1)
        if t is None or t[0] > 16:
            continue
        _, pp, pr, ang = t
        x = pp.x + math.cos(ang) * 3.0
        y = pp.y + math.sin(ang) * 3.0
        if not _ok(x, y, 1.2, lane, hs, inner):
            continue
        h = r.uniform(0.28, 0.4)
        m.box("wood", (x, y, ground(x, y) + h / 2), (1.7, 0.75, h), ang * 180 / math.pi, r.choice(WOOD))
        if r.random() < 0.6:                        # a shrub in the box
            m.box("grass", (x, y, ground(x, y) + h + 0.25), (0.7, 0.55, 0.5),
                  ang * 180 / math.pi, r.choice(SHRUB))

    # ---- concrete tubs and stacked tyres by the garages (south end)
    for i, bid in enumerate(GARAGES):
        poly = shapely.Polygon(D.by_id[bid]["ring"])
        t = _toward(poly, lines)
        if t is None or t[0] > 18:
            continue
        _, pp, pr, ang = t
        x = pp.x + math.cos(ang) * 3.5 - math.sin(ang) * (2.0 + 2.5 * (i % 2))
        y = pp.y + math.sin(ang) * 3.5 + math.cos(ang) * (2.0 + 2.5 * (i % 2))
        if not _ok(x, y, 1.4, lane, hs, inner):
            continue
        g0 = ground(x, y)
        m.box("concrete", (x, y, g0 + 0.3), (0.8, 0.8, 0.6), 0, "#a29d92")
        if i % 2:                                   # a stack of old tyres next to some tubs
            for k in range(3):
                m.revolve("rubber", [(0.30, 0), (0.32, 0.09), (0.30, 0.18), (0.22, 0.18), (0.20, 0.09), (0.22, 0)],
                          (x + 0.9, y + 0.2, g0 + k * 0.17), 10)


def place(cell):
    """Cabinets and benches on the boulevard side of the blocks (never in a lane)."""
    if cell != CELL:
        return
    lines = _roads(cell)
    lane, hs, inner = _guards(cell)
    for i, bid in enumerate((BLOCKS[0], BLOCKS[2], BLOCKS[4])):
        poly = shapely.Polygon(D.by_id[bid]["ring"])
        t = _toward(poly, lines, side=-1)
        if t is None or t[0] > 26:
            continue
        _, pp, pr, ang = t
        x = pp.x + math.cos(ang) * 5.0 - math.sin(ang) * (i - 1) * 9
        y = pp.y + math.sin(ang) * 5.0 + math.cos(ang) * (i - 1) * 9
        if not _ok(x, y, 0.8, lane, hs, inner):
            continue
        yield "furniture/cabinet", x, y, float(ground(x, y)), ang * 180 / math.pi + 180, 1.0
    for bid in (BLOCKS[1], BLOCKS[3]):
        poly = shapely.Polygon(D.by_id[bid]["ring"])
        t = _toward(poly, lines, side=-1)
        if t is None or t[0] > 26:
            continue
        _, pp, pr, ang = t
        x = pp.x + math.cos(ang) * 3.4
        y = pp.y + math.sin(ang) * 3.4
        if not _ok(x, y, 0.9, lane, hs, inner):
            continue
        yield "furniture/bench", x, y, float(ground(x, y)), ang * 180 / math.pi + 90, 1.0