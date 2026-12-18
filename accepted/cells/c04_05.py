"""Hand-made details for c04_05: the ж.к. Бъкстон / Красно село 201 panel estate.

What the cell lacks without this file: bare lawn between the five panel blocks, no worn
paths to the stair doors, no pads under the recycling containers, nothing leading to the
picnic corner, and no small front gardens by the old Ген. Суворов houses. Adds:
  - paved walkway strips along the street-facing side of the five panels, the Интерпред
    office and the 2006 tower, with connectors to the pavement;
  - worn dirt ellipses at the stair doors;
  - gravel pads under the three recycling-container spots;
  - a paved path from the pavement to the picnic tables;
  - front gardens (worn soil + low hedge) by the village houses on Ген. Суворов / Бъкстон;
  - clothes lines in the back courts between panel blocks;
  - benches / bins that no D.point covers.
All ground detail is lod 0 only (lod 1 would exceed the 2,500-triangle cell budget).
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng
from ks import roads as RO

# ---- sizes (m) ------------------------------------------------------------------
WALK_W = 3.0          # paved strip width in front of the blocks
WALK_GAP = 3.5        # ... this far off the wall
DZ_WALK = 0.09        # 3 cm above the yard drape (0.06), 4 cm below pavement (0.13)
DZ_WORN = 0.08        # worn dirt, 2 cm above yard
DZ_GRAVEL = 0.10      # gravel pad
BED_H = 0.45          # front-garden hedge height
LINE_H = 2.1          # clothes-line post height
LINE_L = 7.0          # distance between posts
WALK_COL = "#b3aea2"  # light concrete slabs, a touch below the fresh pavement

PANELS = ("w166217865", "w166218713", "w166218457", "w166218496", "w166218497")
OFFICES = ("w310184214", "w1324641156")
HOUSES = ("w1354994065", "w1354994066", "w313091695", "w313091704",
          "w313091712", "w363225525", "w1196398969", "w313091716", "m14")
RECYCLE = ((-971, -546), (-942, -447), (-803, -531))
PICNIC = (-896.5, -485)


def _roads_near(cell, rmax=60.0):
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    out = []
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        w = r.get("width") or 0
        if w < 3.5:
            continue
        ln = RO.line(r)
        if ln.intersects(near):
            out.append((ln, w))
    return out


def _front(P, roads, rmax=60.0):
    """Centroid, unit vector to the nearest road, and that road's width."""
    c = P.centroid
    best, bw, bd = None, 6.0, rmax
    for ln, w in roads:
        d = c.distance(ln)
        if d < bd:
            best, bw, bd = ln, w, d
    if best is None:
        return c, np.array([1.0, 0.0]), 6.0
    q = best.interpolate(best.project(shapely.Point(c)))
    v = np.array([q.x - c.x, q.y - c.y])
    n = np.linalg.norm(v)
    return c, (v / n if n > 1e-6 else np.array([1.0, 0.0])), bw


def _strip(P, roads, cell, width=WALK_W, gap=WALK_GAP):
    """Paved band along the road-facing side of P, clear of every carriageway."""
    c, n, _ = _front(P, roads)
    ring = shapely.Polygon(P)
    band = ring.buffer(gap + width, join_style=2).difference(ring.buffer(gap, join_style=2))
    ang = math.degrees(math.atan2(n[1], n[0]))
    half = shapely.affinity.rotate(shapely.box(-80, -80, 80, 80), ang, origin=(0, 0))
    half = shapely.affinity.translate(half, c.x + n[0] * 80, c.y + n[1] * 80)
    band = band.intersection(half)
    band = shapely.union_all([band.difference(ln.buffer(w / 2 + 3.2)) for ln, w in roads])
    bx = D.cells[cell]["bounds"]
    return band.intersection(shapely.box(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1))


def _street_edges(b, roads, min_len=6.0):
    """The two outline edges whose midpoints sit closest to a road (stair-door side)."""
    R = b["ring"]
    out = [shapely.LineString([R[i], R[(i + 1) % len(R)]]) for i in range(len(R))]
    out = [e for e in out if e.length >= min_len]
    if not out:
        return out
    lines = [ln for ln, _ in roads]

    def score(e):
        mid = e.interpolate(.5)
        return min(mid.distance(ln.interpolate(ln.project(mid))) for ln in lines)
    return sorted(out, key=score)[:2]


def build(cell, m, lod):
    if lod:
        return                                        # near-view detail only
    roads = _roads_near(cell)
    walks, worn, connectors, gardens = [], [], [], []
    for bid in PANELS + OFFICES:
        b = D.by_id.get(bid)
        if not b:
            continue
        P = shapely.Polygon(b["ring"])
        c, n, fw = _front(P, roads)
        fl = min(roads, key=lambda t: c.distance(t[0]))[0]
        s = _strip(P, roads, cell)
        if not s.is_empty and s.area > 12:
            walks.append(s)
        # connector from the strip to the pavement edge
        q = fl.interpolate(fl.project(shapely.Point(c)))
        a = shapely.Point(c.x + n[0] * (WALK_GAP + WALK_W * .5), c.y + n[1] * (WALK_GAP + WALK_W * .5))
        con = shapely.LineString([(a.x, a.y), (q.x, q.y)]).buffer(1.0, cap_style=2)
        con = con.difference(P.buffer(0.2)).difference(fl.buffer(fw / 2 + 2.6))
        con = con.intersection(shapely.box(*D.cells[cell]["bounds"]))
        if not con.is_empty:
            connectors.append(con)
        for e in _street_edges(b, roads, min_len=6.0):     # worn dirt at the stair doors
            mid = e.interpolate(.5)
            worn.append(shapely.Point(mid.x, mid.y).buffer(1.6))

    # front gardens of the old village houses: worn soil + a low hedge along the street edge
    for bid in HOUSES:
        b = D.by_id.get(bid)
        if not b:
            continue
        P = shapely.Polygon(b["ring"])
        s = _strip(P, roads, cell, width=2.0, gap=1.2)
        if not s.is_empty and s.area > 4:
            gardens.append(s)
        for e in _street_edges(b, roads, min_len=3.0)[:1]:
            mid = e.interpolate(.5)
            worn.append(shapely.Point(mid.x, mid.y).buffer(1.2))

    # path from the pavement to the picnic tables
    pic = shapely.Point(*PICNIC)
    near = min(roads, key=lambda t: pic.distance(t[0]), default=None)
    picnic_path = None
    if near is not None:
        ln, w = near
        q = ln.interpolate(ln.project(pic))
        picnic_path = shapely.LineString([(q.x, q.y), PICNIC]).buffer(1.1, cap_style=2)
        picnic_path = picnic_path.difference(ln.buffer(w / 2 + 1.5))

    # gravel pads under the recycling containers
    pads = [shapely.Point(x, y).buffer(1.8, resolution=8) for x, y in RECYCLE]

    bx = D.cells[cell]["bounds"]
    clip = shapely.box(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1)
    m.drape("paving_slab", shapely.union_all(walks + connectors), DZ_WALK, 4, WALK_COL)
    soil = worn + gardens
    if soil:
        m.drape("soil", shapely.union_all(soil).intersection(clip), DZ_WORN, 2)
    if picnic_path is not None and not picnic_path.is_empty:
        m.drape("paving_slab", picnic_path, DZ_WALK, 2, WALK_COL)
    m.drape("gravel", shapely.union_all(pads), DZ_GRAVEL, 2)

    # low hedges framing the front gardens of three houses
    for bid in ("w1354994065", "w313091695", "w313091712"):
        b = D.by_id.get(bid)
        if not b:
            continue
        for e in _street_edges(b, roads, min_len=3.0)[:1]:
            c0 = np.array(e.coords)[[0, -1]]
            d = c0[1] - c0[0]
            L = float(np.linalg.norm(d))
            if L < 4:
                continue
            d /= L
            nrm = np.array([-d[1], d[0]])
            cen = np.array(shapely.Polygon(b["ring"]).centroid.coords[0])
            pi = e.interpolate(L * .5)
            if np.dot(nrm, np.array([pi.x, pi.y]) - cen) < 0:
                nrm = -nrm                            # away from the building
            side = np.array([pi.x, pi.y]) + nrm * 1.0
            if any(shapely.Polygon(x["ring"]).buffer(-.3).contains(shapely.Point(*side))
                   for x in D.in_cell("buildings", cell)):
                continue                              # party wall: no room for a hedge
            ang = math.degrees(math.atan2(d[1], d[0]))
            z = ground(side[0], side[1])
            m.box("hedge", (side[0], side[1], z + DZ_WORN + BED_H / 2), (L * .8, .35, BED_H), ang, "#5a7247")

    # clothes lines in the back courts between panel blocks
    pairs = [("w166218713", "w166218457"), ("w166218497", "w166217865"), ("w166218457", "w166217865")]
    for a, bb in pairs:
        A, B = shapely.Polygon(D.by_id[a]["ring"]), shapely.Polygon(D.by_id[bb]["ring"])
        ca, cb = np.array(A.centroid.coords[0]), np.array(B.centroid.coords[0])
        best, bd = None, -1
        for t in np.linspace(.3, .7, 9):
            p = shapely.Point(*(ca + (cb - ca) * t))
            d = min(p.distance(A), p.distance(B))
            if d > bd and not RO.in_lane(p.x, p.y, 1.0):
                best, bd = p, d
        if best is None or bd < 5:
            continue
        v = cb - ca
        v /= np.linalg.norm(v)
        p0 = np.array([best.x, best.y]) - v * LINE_L / 2
        p1 = np.array([best.x, best.y]) + v * LINE_L / 2
        if RO.in_lane(p0[0], p0[1], .5) or RO.in_lane(p1[0], p1[1], .5):
            continue
        if any(shapely.Polygon(x["ring"]).buffer(.8).contains(shapely.Point(*p0)) or
               shapely.Polygon(x["ring"]).buffer(.8).contains(shapely.Point(*p1))
               for x in D.in_cell("buildings", cell)):
            continue
        z0, z1 = ground(*p0), ground(*p1)
        ang = math.degrees(math.atan2(v[1], v[0]))
        for p, z in ((p0, z0), (p1, z1)):
            m.box("metal_dark", (p[0], p[1], z + LINE_H / 2), (.06, .06, LINE_H), 0)
        for h in (LINE_H - .1, LINE_H - .5):
            m.box("metal_dark", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (z0 + z1) / 2 + h),
                  (LINE_L, .015, .015), ang)


def place(cell):
    """Benches and bins the D.points do not cover."""
    roads = _roads_near(cell)
    spots = []
    for bid in ("w166218496", "w166218497", "w166217865", "w166218457", "w310184214"):
        b = D.by_id.get(bid)
        if not b:
            continue
        strip = _strip(shapely.Polygon(b["ring"]), roads, cell)
        if strip.is_empty or strip.area < 20:
            continue
        c, n, _ = _front(shapely.Polygon(b["ring"]), roads)
        ang = math.atan2(n[1], n[0])
        poly = strip if strip.geom_type == "Polygon" else max(strip.geoms, key=lambda g: g.area)
        q = poly.representative_point()
        if RO.in_lane(q.x, q.y, .8) or any(shapely.Polygon(x["ring"]).buffer(.6).contains(q)
                                           for x in D.in_cell("buildings", cell)):
            continue
        spots.append((q.x, q.y, ang))
    for j, (x, y, ang) in enumerate(spots):
        yield "furniture/bench_iron", x, y, ground(x, y), math.degrees(ang), 1.0
        if j % 2 == 0:
            bx, by = x + 2.5 * math.cos(ang + math.pi / 2), y + 2.5 * math.sin(ang + math.pi / 2)
            if not RO.in_lane(bx, by, .5):
                yield "furniture/bin_steel", bx, by, ground(bx, by), math.degrees(ang), 1.0