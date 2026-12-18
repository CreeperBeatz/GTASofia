"""c46_16: the numbered-street quarter (502-ра, 507-ма ...): small self-built houses with
gardens between them, garages on the service road, kindergarten "Zornitsa".
What the shared modules leave empty: worn dirt tracks from each gate to the street,
clothes lines and vegetable patches in the side yards, the kindergarten yard with its
playground and benches, waste containers by the garages."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
import shapely.ops
from ks import D, ground, rng, surfaces, roads as R

PATH_Z = .075          # worn track over the yard drapes (grass .06, yard patches .02-.06)
PATH_W = .85
LINE_H = 1.85          # clothes line height
CLOTH = ["#c9c5bb", "#aeb6bd", "#d2c9b6", "#b9ada0", "#9fa8ad"]
SOIL_TINT = "#a9c0d2"      # cool tint kills the rust of the soil texture
GRAVEL_TINT = "#e4e0d6"


def _near_roads(bx):
    box = shapely.box(*bx).buffer(60)
    out = []
    for r in D.roads:
        if r.get("tunnel") or r.get("bridge"): continue
        ls = LineString(r["pts"])
        if ls.intersects(box): out.append(ls)
    return out


def _clear(x, y, pav, near, margin=.4):
    """Free standing spot: not in a traffic lane, not on pavement, not in a building."""
    if R.in_lane(x, y, margin): return False
    if pav is not None and pav.contains(Point(x, y)): return False
    for p in near:
        if p.contains(Point(x, y)): return False
    return True


def build(cell, m, lod):
    if lod: return                                    # lod 1: the yards read from far away as they are
    bx = D.cells[cell]["bounds"]
    box2 = shapely.box(*bx).buffer(1.0)
    roads = _near_roads(bx)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    allb = [(Polygon(b["ring"]), b) for b in D.buildings]
    near_all = [p for p, b in allb if p.intersects(shapely.box(*bx).buffer(30))]
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("garages", "garage", "shed", "kindergarten"): continue
        poly = Polygon(b["ring"])
        r = rng(b["id"], "yard")
        ring = b["ring"]
        ed = b.get("entrances") or []
        if ed and ed[0].get("edge") is not None:
            i = ed[0]["edge"]; p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q); t = max(0., min(1., (ed[0].get("at") or L / 2) / L)) if L else 0.
            door = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        else:
            i = (b.main_edge() or {}).get("i") or 0
            p, q = ring[i], ring[(i + 1) % len(ring)]
            door = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        near = [p for p in near_all if p.centroid.distance(Point(door)) < 30 and not p.equals(poly)]
        # ---- worn track from the gate to the nearest street
        best = min((ls.distance(Point(door)), ls) for ls in roads) if roads else (9e9, None)
        if best[1] is not None and best[0] < 45:
            ls = best[1]
            ip = ls.interpolate(ls.project(Point(door))); tx, ty = ip.x, ip.y
            seg = LineString([door, (tx, ty)])
            if pav is not None: seg = seg.difference(pav.buffer(.12))   # stop at the pavement edge
            seg = seg.difference((sf.get("carriageway") or shapely.Point(1e9, 1e9)).buffer(.15))  # ... and at the asphalt
            for ob in near: seg = seg.difference(ob.buffer(.25))
            for part in shapely.get_parts(seg.intersection(box2)):
                if part.geom_type == "LineString" and part.length > 1.5:
                    m.ribbon("gravel", list(part.coords), PATH_W,
                             lambda x, y: ground(x, y) + PATH_Z, GRAVEL_TINT)
        # ---- side-yard details on a free wall
        walls = []
        for e in b.get("edges") or []:
            if e["party"] > .5: continue
            i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 4: continue
            walls.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (q[0] - p[0]) / L, (q[1] - p[1]) / L, e["normal"]))
        r.shuffle(walls)
        for mx, my, ux, uy, nrm in walls[:2]:
            nx, ny = nrm
            mid = (mx, my)
            a = (mid[0] + nx * 1.7 + ux * 1.3, mid[1] + ny * 1.7 + uy * 1.3)
            c = (mid[0] + nx * 1.7 - ux * 1.3, mid[1] + ny * 1.7 - uy * 1.3)
            if not (box2.contains(Point(*a)) and box2.contains(Point(*c))): continue
            if not (_clear(*a, pav, near) and _clear(*c, pav, near)): continue
            if r.random() < .55:                                          # clothes line
                za = ground(*a); zb = ground(*c)
                for (x, y, z) in ((a[0], a[1], za), (c[0], c[1], zb)):
                    m.box("wood", (x, y, z + .95), (.08, .08, 1.9), 0, "#8a7a68")
                m.tube("metal_dark", [(a[0], a[1], za + LINE_H), (c[0], c[1], zb + LINE_H)], .012, 4, "#6d7073")
                for t in (.3, .62):
                    x = a[0] + (c[0] - a[0]) * t; y = a[1] + (c[1] - a[1]) * t
                    z = za + (zb - za) * t + LINE_H
                    w = .38
                    m.quad("fabric", (x - ux * w, y - uy * w, z - .04), (x + ux * w, y + uy * w, z - .04),
                           (x + ux * w + nx * .06, y + uy * w + ny * .06, z - .82),
                           (x - ux * w + nx * .06, y - uy * w + ny * .06, z - .82), r.choice(CLOTH))
            else:                                                         # vegetable patch
                g = Polygon([(mid[0] + nx * 2.1 + ux * 1.5, mid[1] + ny * 2.1 + uy * 1.5),
                             (mid[0] + nx * 2.1 + ux * -1.5, mid[1] + ny * 2.1 + uy * -1.5),
                             (mid[0] + nx * 3.3 + ux * -1.5, mid[1] + ny * 3.3 + uy * -1.5),
                             (mid[0] + nx * 3.3 + ux * 1.5, mid[1] + ny * 3.3 + uy * 1.5)])
                cc = g.centroid
                if box2.contains(cc) and _clear(cc.x, cc.y, pav, near, 1.0):
                    m.drape("soil", g, .10, 2.0, SOIL_TINT)
        # ---- kindergarten yard: worn path from the gate to the entrance
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "amenity=kindergarten": continue
        g = Polygon(a["ring"])
        kb = [p for p, b in allb if b["kind"] == "kindergarten"]
        if not kb: continue
        kp = kb[0]
        kb = [b for b in D.in_cell("buildings", cell) if b["kind"] == "kindergarten"]
        ent = kp.representative_point()
        if kb and kb[0].get("entrances"):                      # the path meets the mapped door
            e = kb[0]["entrances"][0]; rr = kb[0]["ring"]; i = e["edge"]
            p, q = rr[i], rr[(i + 1) % len(rr)]
            L = math.dist(p, q); t = max(0., min(1., (e.get("at") or L / 2) / L)) if L else 0.
            ent = Point(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        gate = shapely.ops.nearest_points(g.boundary, ent)[0]   # from the yard edge to the door
        line = LineString([gate, (ent.x, ent.y)]).difference(kp.buffer(.4))
        for part in shapely.get_parts(line.intersection(shapely.box(*bx).buffer(1.0))):
            if part.geom_type == "LineString" and part.length > 1.0:
                m.ribbon("gravel", list(part.coords), 1.2, lambda x, y: ground(x, y) + PATH_Z, GRAVEL_TINT)


def place(cell):
    bx = D.cells[cell]["bounds"]
    sf = surfaces(cell)
    pav = sf.get("pavement")
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "amenity=kindergarten": continue
        g = Polygon(a["ring"])
        kp = [Polygon(b["ring"]) for b in D.by_id.values() if b["cell"] == cell and b["kind"] == "kindergarten"]
        yard = g.difference(kp[0].buffer(.8)) if kp else g
        r = rng(cell, "kg")
        spots = []
        for _ in range(400):                                    # spread-out free spots in the yard
            x0, y0, x1, y1 = g.bounds
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if not yard.contains(Point(x, y)): continue
            if all(math.hypot(x - sx, y - sy) > 5 for sx, sy in spots): spots.append((x, y))
            if len(spots) == 5: break
        kinds = [("furniture/slide", 35), ("furniture/swing", -25), ("furniture/climbing_frame", 8),
                 ("furniture/bench_iron", 180), ("furniture/bench_iron", 20)]
        for (name, rot), (x, y) in zip(kinds, spots):
            yield name, x, y, ground(x, y) + .06, rot, 1.0
    # waste containers where the service road bends by the big garage row
    for a in D.in_cell("roads", cell):
        if a.get("kind") != "service": continue
        ls = LineString(a["pts"])
        if ls.length < 30: continue
        p = ls.interpolate(ls.length * .55)
        q = ls.interpolate(ls.length * .55 + 6)
        d = shapely.Point(p.x, p.y)
        nx, ny = shapely.Point(q.x, q.y).x - p.x, shapely.Point(q.x, q.y).y - p.y
        L = math.hypot(nx, ny) or 1
        for s in (1, -1):
            x, y = p.x + -ny / L * 3.0 * s, p.y + nx / L * 3.0 * s
            if not R.in_lane(x, y, .6) and (pav is None or not pav.contains(Point(x, y))):
                yield "furniture/container", x, y, ground(x, y) + .06, math.degrees(math.atan2(ny, nx)), 1.0
                break
    # a bin by the shop pavilion
    yield "furniture/bin_steel", 7421.5, 1681.0, ground(7421.5, 1681.0) + .06, 0, 1.0