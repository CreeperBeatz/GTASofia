"""Hand-made details for c04_06: the ж.к. Славия co-op estate (1957-63).

What the cell lacks without this file: the lawns between the six brick blocks and their
street are bare - no worn paths to the stair doors, no paved strips in front of the
blocks, nothing in the back yards. Adds:
  - a paved walkway strip along the street-facing side of every block and the tower,
    with short connectors down to the public pavement;
  - worn dirt ellipses at the stair entrances (the classic bare spots);
  - small soil flower beds flanking two entrances;
  - clothes lines in the back courts between block pairs;
  - a few benches / bins that no D.point covers.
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
DZ_BED = 0.10         # soil bed
BED_L, BED_W, BED_H = 2.2, 1.0, 0.45
LINE_H = 2.1          # clothes-line post height
LINE_L = 7.0          # distance between posts
WALK_COL = "#b3aea2"  # light concrete slabs, a touch below the fresh pavement

BLOCKS = ("w117070888", "w117070890", "w117070903", "w117070899",
          "w117070901", "w117070896", "w313091708", "w117070885", "w117070892")


def _roads_near(cell, rmax=60.0):
    """Drivable road lines near this cell, with their widths."""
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


def _strip(P, front_ln, fw, roads, cell, width=WALK_W, gap=WALK_GAP):
    """Paved band along the road-facing side of P, clear of every carriageway."""
    c, n = _front(P, roads)[:2]
    ring = shapely.Polygon(P)
    band = ring.buffer(gap + width, join_style=2).difference(ring.buffer(gap, join_style=2))
    ang = math.degrees(math.atan2(n[1], n[0]))
    half = shapely.affinity.rotate(shapely.box(-80, -80, 80, 80), ang, origin=(0, 0))
    half = shapely.affinity.translate(half, c.x + n[0] * 80, c.y + n[1] * 80)
    band = band.intersection(half)
    cuts = []
    for ln, w in roads:
        cuts.append(band.difference(ln.buffer(w / 2 + 3.2)))
    band = shapely.union_all(cuts)
    bx = D.cells[cell]["bounds"]
    return band.intersection(shapely.box(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1))


def _connector(P, front_ln, fw, roads, cell):
    """2 m wide path from the strip to the public pavement edge (not into the lane)."""
    c, n = _front(P, roads)[:2]
    ring = shapely.Polygon(P)
    q = front_ln.interpolate(front_ln.project(shapely.Point(c)))
    a = shapely.Point(c.x + n[0] * (WALK_GAP + WALK_W * .5), c.y + n[1] * (WALK_GAP + WALK_W * .5))
    ln = shapely.LineString([(a.x, a.y), (q.x, q.y)]).buffer(1.0, cap_style=2)
    ln = ln.difference(ring.buffer(0.2)).difference(front_ln.buffer(fw / 2 + 2.6))
    return ln.intersection(shapely.box(*D.cells[cell]["bounds"]))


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
    walks, worn, connectors, beds = [], [], [], []
    for bid in BLOCKS:
        b = D.by_id.get(bid)
        if not b:
            continue
        P = shapely.Polygon(b["ring"])
        c, n, fw = _front(P, roads)
        fl = min(roads, key=lambda t: c.distance(t[0]))[0]
        s = _strip(P, fl, fw, roads, cell)
        if not s.is_empty and s.area > 12:
            walks.append(s)
        con = _connector(P, fl, fw, roads, cell)
        if con is not None and not con.is_empty:
            connectors.append(con)
        for e in _street_edges(b, roads, min_len=6.0):     # worn dirt at the stair doors
            mid = e.interpolate(.5)
            worn.append(shapely.Point(mid.x, mid.y).buffer(1.6))

    # flower beds flanking the stair doors of the two biggest blocks
    for bid in ("w117070888", "w117070899"):
        b = D.by_id.get(bid)
        if not b:
            continue
        for e in _street_edges(b, roads, min_len=6.0)[:1]:
            c0 = np.array(e.coords)[[0, -1]]
            d = c0[1] - c0[0]
            L = float(np.linalg.norm(d))
            if L < BED_L + 1:
                continue
            d /= L
            nrm = np.array([-d[1], d[0]])
            cen = np.array(shapely.Polygon(b["ring"]).centroid.coords[0])
            pi = e.interpolate(L * .5)
            if np.dot(nrm, np.array([pi.x, pi.y]) - cen) < 0:
                nrm = -nrm                            # away from the building
            c0 = np.array([pi.x, pi.y]) + nrm * 1.6
            ang = math.degrees(math.atan2(d[1], d[0]))
            bed = shapely.affinity.rotate(shapely.box(-BED_L / 2, -BED_W / 2, BED_L / 2, BED_W / 2),
                                          ang, origin=(0, 0))
            bed = shapely.affinity.translate(bed, c0[0], c0[1])
            if any(shapely.Polygon(x["ring"]).buffer(.4).intersects(bed)
                   for x in D.in_cell("buildings", cell)):
                continue
            beds.append(bed)
            z = ground(c0[0], c0[1])
            m.box("hedge", (c0[0], c0[1], z + DZ_BED + BED_H / 2), (BED_L - .15, BED_W - .1, BED_H), ang, "#5a7247")

    m.drape("paving_slab", shapely.union_all(walks + connectors), DZ_WALK, 4, WALK_COL)
    bx = D.cells[cell]["bounds"]
    clip = shapely.box(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1)
    if worn:
        m.drape("soil", shapely.union_all(worn).intersection(clip), DZ_WORN, 2)
    if beds:
        m.drape("soil", shapely.union_all(beds).intersection(clip), DZ_BED, 2)

    # clothes lines in the back courts between block pairs
    pairs = [("w117070901", "w117070896"), ("w117070903", "w117070899"), ("w117070890", "w117070888")]
    for a, bb in pairs:
        A, B = shapely.Polygon(D.by_id[a]["ring"]), shapely.Polygon(D.by_id[bb]["ring"])
        ca, cb = np.array(A.centroid.coords[0]), np.array(B.centroid.coords[0])
        best, bd = None, -1
        for t in np.linspace(.25, .75, 11):
            p = shapely.Point(*(ca + (cb - ca) * t))
            d = min(p.distance(A), p.distance(B))
            if d > bd and not RO.in_lane(p.x, p.y, 1.0):
                best, bd = p, d
        if best is None or bd < 4:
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
    """Benches and bins the D.points do not cover: on the new walk strips, facing the street."""
    roads = _roads_near(cell)
    spots = []                                        # (x, y, facing rad)
    for bid in ("w117070890", "w117070903", "w117070899", "w117070901", "w117070896", "w313091708"):
        b = D.by_id.get(bid)
        if not b:
            continue
        P = shapely.Polygon(b["ring"])
        c, n, fw = _front(P, roads)
        fl = min(roads, key=lambda t: c.distance(t[0]))[0]
        strip = _strip(P, fl, fw, roads, cell)
        if strip.is_empty or strip.area < 20:
            continue
        ang = math.atan2(n[1], n[0])                  # bench faces +x: turn it to the street
        poly = strip if strip.geom_type == "Polygon" else max(strip.geoms, key=lambda g: g.area)
        q = poly.representative_point()
        if RO.in_lane(q.x, q.y, .8):
            continue
        if any(shapely.Polygon(x["ring"]).buffer(.6).contains(q) for x in D.in_cell("buildings", cell)):
            continue
        spots.append((q.x, q.y, ang))
    seen = set()
    for j, (x, y, ang) in enumerate(spots):
        yield "furniture/bench_iron", x, y, ground(x, y), math.degrees(ang), 1.0
        seen.add((round(x), round(y)))
        if j % 2 == 0:                                # a bin 2.5 m along the strip
            bx, by = x + 2.5 * math.cos(ang + math.pi / 2), y + 2.5 * math.sin(ang + math.pi / 2)
            if not RO.in_lane(bx, by, .5) and (round(bx), round(by)) not in seen:
                yield "furniture/bin_steel", bx, by, ground(bx, by), math.degrees(ang), 1.0