"""c48_22 - Vasil Levski East, the old mahala between Botevgradsko shose and the railway.

What lives here: 1-2 floor village houses with gardens along Baba Tonka, Gen. Inzov,
Knyaginya Tamara, Letostruy and Konstantin Fotinov; small 2-4 floor brick blocks of the
1960-80s; one 7-floor brick block with a courier office; garden sheds and a garage row.

What the generic modules leave empty and this file adds (lod 0 only, ~3-4k triangles):
- worn concrete-slab / dirt paths from every house and block gate to its street,
  the way people actually walk across the yard (clipped off the pavement and the road);
- paved forecourts in front of the apartment blocks' entrances;
- clothes lines in the side yards between houses and their sheds;
- benches and an info board at the blocks and by the tram stop (place()).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c48_22"
KINDS = {"house", "yes", "apartments", "detached", "semidetached_house", "residential"}


def _cache():
    if not hasattr(_cache, "k"):
        sf = surfaces(CELL)
        g = lambda *k: unary_union([sf[q] for q in k if sf.get(q) is not None]) if any(sf.get(q) is not None for q in k) else Polygon()
        off = g("carriageway", "tram_bed", "pedestrian" if sf.get("pedestrian") else "carriageway")
        _cache.k = dict(sf=sf, off=off, pave=g("pavement", "path_paved", "cycleway"),
                        blds=[b for b in D.in_cell("buildings", CELL)
                              if b["kind"] in KINDS or (b.get("levels") or 0) >= 3])
        x0, y0, x1, y1 = D.cells[CELL]["bounds"]
        b = SBox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
        rr = []
        for r in D.roads:
            if r["kind"] in ("primary", "secondary", "tertiary", "residential", "service",
                             "unclassified", "living_street", "pedestrian") and not r.get("tunnel") and len(r["pts"]) > 1:
                l = LineString(r["pts"])
                if l.intersects(b):
                    rr.append((r.get("tags", {}).get("name"), l, float(r.get("width") or 6)))
        _cache.k["roads"] = rr
    return _cache.k


def _path(m, a, b, wd, mat, dz, clip):
    """A worn strip from a to b, cut away from roads, pavement and buildings, draped on the ground."""
    s = LineString([a, b]).buffer(wd / 2, cap_style=2).difference(clip.buffer(.06))
    if s.is_empty or s.area < .5:
        return
    parts = shapely.get_parts(s) if s.geom_type != "Polygon" else [s]
    for p in parts:
        if p.area < .5:
            continue
        m.drape(mat, p, dz, 2)


def build(cell, m, lod):
    if lod > 0:
        return
    K = _cache()
    r = rng(cell, "yard")
    clip = unary_union([K["off"], K["pave"]] + [Polygon(b["ring"]) for b in K["blds"]])

    # ---- worn paths: gate of every building to the street it fronts
    for b in K["blds"]:
        poly = Polygon(b["ring"])
        edges = [e for e in b.get("edges", []) if e.get("party", 0) < .5 and e.get("road")]
        if not edges:
            continue
        e = max(edges, key=lambda e: e["len"])
        i = e["i"]
        p0 = np.asarray(b["ring"][i], float)
        p1 = np.asarray(b["ring"][(i + 1) % len(b["ring"])], float)
        gate = (p0 + p1) / 2
        name, line, wd = None, None, 6
        for n, l, w in K["roads"]:
            if n == e["road"]:
                name, line, wd = n, l, w
                break
        if line is None:
            continue
        # end at the far (garden) side of the pavement: project the gate on the road, step back
        s = line.project(Point(gate))
        toward = np.array(line.interpolate(min(s + 2, line.length)).coords[0]) - np.array(line.interpolate(max(s - 2, 0)).coords[0])
        end = np.array(line.interpolate(s).coords[0])
        # stop where the pavement ends: walk from the gate towards the road until off the pavement
        d = end - gate
        nrm = np.array([-d[1], d[0]]) / (np.hypot(*d) or 1)
        hit = None
        for t in np.arange(0, 1.01, .05):
            p = gate + d * t
            if not K["pave"].contains(Point(*p)):
                hit = p
                break
        if hit is None:
            continue
        dist = float(np.hypot(*(hit - gate)))
        if dist < 2.5 or dist > 30:
            continue
        mat = "paving_slab" if r.random() < .72 else "path_unpaved"
        _path(m, gate, hit, 1.15 if mat == "paving_slab" else .9, mat, .09 if mat == "paving_slab" else .03, clip)

    # ---- paved forecourts in front of the apartment blocks (3+ floors)
    for b in K["blds"]:
        if (b.get("levels") or 0) < 3:
            continue
        e = max(b.get("edges", []), key=lambda e: e["len"] * (2.0 if e.get("road_dist", 99) < 20 else 1))
        i = e["i"]
        p0, p1 = np.asarray(b["ring"][i], float), np.asarray(b["ring"][(i + 1) % len(b["ring"])], float)
        n = np.array([p1[1] - p0[1], -(p1[0] - p0[0])])
        L = float(np.hypot(*n))
        if L < 4:
            continue
        n = n / L
        # outwards = away from the building centre
        c = np.asarray(b["centre"], float)
        if np.dot(n, (p0 + p1) / 2 - c) < 0:
            n = -n
        q = Polygon([tuple(p0 + n * .25), tuple(p1 + n * .25), tuple(p1 + n * 2.6), tuple(p0 + n * 2.6)])
        q = q.difference(clip.buffer(.06)).difference(K["off"].buffer(.3))
        if q.is_empty or q.area < 2:
            continue
        m.drape("paving_slab", q, .10, 2)

    # ---- clothes lines in side yards: house and its shed, shed behind the house
    sheds = [b for b in D.in_cell("buildings", CELL) if b["kind"] in ("shed", "garage")]
    houses = [b for b in K["blds"] if (b.get("levels") or 0) <= 2]
    for h in houses:
        hc = np.asarray(h["centre"], float)
        near = sorted((math.dist(hc, s["centre"]), s) for s in sheds if 7 < math.dist(hc, s["centre"]) < 20)
        if not near:
            continue
        d, s = near[0]
        sc = np.asarray(s["centre"], float)
        # shed must be roughly behind the house (far side from its street)
        edges = [e for e in h.get("edges", []) if e.get("road")]
        if not edges:
            continue
        e = max(edges, key=lambda e: e["len"])
        n = np.array(e["normal"], float)
        if np.dot(sc - hc, n) > -2:
            continue
        # the visible span: from just outside the house wall to just outside the shed
        seg = LineString([hc, sc]).difference(Polygon(h["ring"]).buffer(.4)).difference(Polygon(s["ring"]).buffer(.4))
        seg = [p for p in shapely.get_parts(seg) if p.geom_type == "LineString" and p.length > 3.5]
        if not seg:
            continue
        seg = max(seg, key=lambda p: p.length)
        a = np.asarray(seg.coords[0]); b2 = np.asarray(seg.coords[-1])
        za, zb = ground(*a), ground(*b2)
        if zb - za > 1.2 or za - zb > 1.2:
            continue
        if R.in_lane(*a, .4) or R.in_lane(*b2, .4):
            continue
        hgt = 2.1
        for p, z in ((a, za), (b2, zb)):
            m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + hgt)], .028, 5)
        for k, sag in ((.0, .16), (.12, .13)):
            mid = (a + b2) / 2 + np.array([k * (b2[1] - a[1]), -k * (b2[0] - a[0])]) * .3
            zm = (za + zb) / 2 + hgt - sag
            pts = [(a[0], a[1], za + hgt - k), (mid[0], mid[1], zm), (b2[0], b2[1], zb + hgt - k)]
            m.tube("metal_dark", pts, .009, 3)
        # one or two small pieces of laundry, hung from the top wire: a single big sheet
        # reads as a floating panel from the street, three little ones read as a clothes line
        for _ in range(r.choice((0, 1, 1, 2))):
            t = r.uniform(.15, .85)
            p = a + (b2 - a) * t
            h = r.uniform(.4, .65)
            m.box("fabric", (p[0], p[1], za + hgt - .16 - h / 2), (r.uniform(.38, .55), .035, h),
                  r.uniform(0, 180), r.choice(["#c8c2b4", "#8fa2ad", "#b0644a", "#d8d2c2", "#a8a294"]),
                  bottom=False)


def place(cell):
    K = _cache()
    r = rng(cell, "props")
    z = lambda x, y: float(ground(x, y))
    out = []

    def bench(x, y, rot, kind="bench"):
        x, y2 = R.push_out(x, y, .6) or (x, y)
        if R.in_lane(x, y2, .4):
            return
        out.append(("furniture/" + kind, x, y2, z(x, y2), rot, 1.0))

    # blocks: a bench and a board by the entrance side, on the free side of the facade
    for b in K["blds"]:
        if (b.get("levels") or 0) < 3:
            continue
        e = max(b.get("edges", []), key=lambda e: e["len"] * (2.0 if e.get("road_dist", 99) < 20 else 1))
        i = e["i"]
        p0, p1 = np.asarray(b["ring"][i], float), np.asarray(b["ring"][(i + 1) % len(b["ring"])], float)
        mid = (p0 + p1) / 2
        n = np.array([p1[1] - p0[1], -(p1[0] - p0[0])])
        L = float(np.hypot(*n))
        if L < 4:
            continue
        n = n / L
        c = np.asarray(b["centre"], float)
        if np.dot(n, mid - c) < 0:
            n = -n
        rot = math.degrees(math.atan2(-n[1], -n[0]))       # face away from the wall
        p = mid + n * 3.4
        if R.in_lane(*p, .8) or any(Polygon(bb["ring"]).contains(Point(*p)) for bb in K["blds"]):
            continue
        bench(*p, rot + r.uniform(-6, 6), "bench_iron" if r.random() < .5 else "bench")
        if b["id"] == "w178165556":
            q = mid + n * 3.4 + (p1 - p0) / L * 4.5
            if not R.in_lane(*q, .8) and not any(Polygon(bb["ring"]).contains(Point(*q)) for bb in K["blds"]):
                out.append(("furniture/info_board", q[0], q[1], z(*q), rot, 1.0))

    # one bench on the grass verge by the tram stop, facing the tracks
    p = (7985.5, 2843.5)
    if not R.in_lane(*p, .8):
        bench(*p, 180 + r.uniform(-5, 5), "bench_iron")
    return iter(out)