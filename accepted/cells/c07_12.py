"""Cell c07_12 - the ОЦ Земляне industrial estate: worn gravel tracks between the sheds,
parked work vehicles by the halls, waste containers, a couple of street lamps.

Nothing here invents map facts: the tracks follow the buildings the data already has,
the cars stand on the old asphalt of the yard, out of the traffic lanes."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import D, ground, rng, surfaces, cell_box
import ks.roads as R

TRACK_DZ = .078          # clear of every terrain patch (asphalt .02, slabs .04, yard paving .055); aprons (.08) never overlap: tracks stop 0.7 m short
TRACK_W = (1.1, 1.7)     # half-width range of a worn track, m


def _bs(cell):
    return [(b, Polygon(b["ring"])) for b in D.in_cell("buildings", cell)]


def _roads():
    out = []
    for r in R.drivable():
        if r.get("bridge"): continue
        ln = LineString([p[:2] for p in r["pts"]])
        out.append((ln, r["width"] / 2 + .3))
    return out


def build(cell, m, lod):
    sf = surfaces(cell)
    water = sf.get("water")
    bs = _bs(cell)
    roads = _roads()
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    clip = Polygon([(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)])
    road_union = shapely.union_all([ln.buffer(w) for ln, w in roads]) if roads else None

    # worn gravel tracks: every building towards the nearest service road
    for b, poly in bs:
        r = rng(b["id"], "track")
        c = poly.representative_point()
        ln = min(roads, key=lambda t: t[0].distance(c), default=(None,))[0]
        if ln is None: continue
        d = ln.distance(c)
        if not 5 < d < 130: continue
        q = ln.interpolate(ln.project(c))
        seg = LineString([c.coords[0], (q.x, q.y)]).buffer(r.uniform(*TRACK_W), cap_style=2)
        seg = seg.difference(shapely.union_all([p.buffer(1.4) for _b, p in bs]))   # stop before the apron
        seg = seg.intersection(clip)                                                # stay inside the cell
        if road_union is not None: seg = seg.difference(road_union)                 # never cross a real road
        if water is not None and not water.is_empty: seg = seg.difference(water.buffer(.5))
        for g in getattr(seg, "geoms", [seg]):
            if g.is_empty or g.area < 4: continue
            m.drape("gravel", g, TRACK_DZ, 4, r.choice(["#d0cec8", "#c4c2bc"]))


CAR_KINDS = []          # vehicles/hatch_* & friends are geometrically broken right now
                        # (ks shot --prop vehicles/hatch_white): no cars until the shared module is fixed


def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell)
    bs = _bs(cell)
    x0, y0, x1, y1 = box.bounds

    def free(x, y, gap=1.0):
        """In the cell, out of the lanes, not touching a building."""
        if not (x0 + 2 < x < x1 - 2 and y0 + 2 < y < y1 - 2): return False
        if R.in_lane(x, y, .4): return False
        return all(p.distance(Point(x, y)) > gap for _b, p in bs)

    for b, poly in bs:
        r = rng(b["id"], "yard")
        area = b["area"]; lv = b.get("levels") or 1
        cx, cy = poly.centroid.x, poly.centroid.y
        # ---- waste containers by the big sheds, bins by the small ones
        if area > 380 and r.random() < .7:
            ring = b["ring"]; n = len(ring)
            i = r.randrange(n); p = np.array(ring[i], float); q = np.array(ring[(i + 1) % n], float)
            d = (q - p) / max(1e-6, np.hypot(*(q - p))); nrm = np.array([-d[1], d[0]])
            if shapely.contains(poly, shapely.Point((p + q) / 2 + nrm * 2)): nrm = -nrm
            base = (p + q) / 2 + nrm * 2.6
            ang = math.degrees(math.atan2(d[1], d[0]))
            for k in range(1 + (r.random() < .4)):
                x, y = base + d * 1.6 * k
                if free(x, y, 1.8):
                    yield "furniture/container", x, y, ground(x, y) + .03, ang + r.uniform(-6, 6), 1.0
        elif area < 120 and r.random() < .5:
            x, y = cx + r.uniform(-6, 6), cy + r.uniform(-6, 6)
            if free(x, y, 1.5):
                yield "furniture/bin_steel", x, y, ground(x, y) + .03, r.uniform(0, 360), 1.0
        # ---- office-like buildings (3+ floors): bollards in front, a bench
        if lv >= 3:
            ring = b["ring"]; n = len(ring)
            best = max(range(n), key=lambda i: np.hypot(*(np.array(ring[(i + 1) % n], float) - np.array(ring[i], float))))
            p = np.array(ring[best], float); q = np.array(ring[(best + 1) % n], float)
            d = (q - p) / np.hypot(*(q - p)); nrm = np.array([-d[1], d[0]])
            if shapely.contains(poly, shapely.Point((p + q) / 2 + nrm * 2)): nrm = -nrm
            for k in range(4):
                t = (k + .5) / 4
                x, y = p + (q - p) * t + nrm * 1.8
                if free(x, y, 1.2):
                    yield "furniture/bollard", x, y, ground(x, y) + .03, 0, 1.0
            x, y = (p + q) / 2 + nrm * 4.5
            if free(x, y, 2.0):
                yield "furniture/bench_iron", x, y, ground(x, y) + .03, math.degrees(math.atan2(-nrm[1], -nrm[0])), 1.0
    # ---- a few street lamps along the service roads (the zone has none in the data)
    rl = rng(cell, "lamps")
    for ln, w in _roads():
        s = 8.0
        while s < ln.length - 8:
            if x0 < ln.interpolate(s).x < x1 and y0 < ln.interpolate(s).y < y1:
                p = ln.interpolate(s); p2 = ln.interpolate(min(ln.length, s + 1))
                nrm = np.array([-(p2.y - p.y), p2.x - p.x]); nrm /= max(1e-9, np.hypot(*nrm))
                for sgn in ((1,) if rl.random() < .5 else (-1, 1)):
                    x, y = p.x + nrm[0] * sgn * (w + .8), p.y + nrm[1] * sgn * (w + .8)
                    if free(x, y, 2.5):
                        yield "lights/lamp_conc", x, y, ground(x, y) + .03, math.degrees(math.atan2(-nrm[1] * sgn, -nrm[0] * sgn)), 1.0
                s += 34
            else:
                s += 8
    # ---- fire hydrant where a road passes a hall
    for b, poly in bs:
        if b["area"] < 300: continue
        rr = rng(b["id"], "hydrant")
        if rr.random() < .5: continue
        c = poly.representative_point()
        ln = min(_roads(), key=lambda t: t[0].distance(c), default=(None,))[0]
        if ln is None: continue
        q = ln.interpolate(ln.project(c))
        d = np.array([q.x - c.x, q.y - c.y]); d /= max(1e-9, np.hypot(*d))
        x, y = c.x + d[0] * 8, c.y + d[1] * 8
        if free(x, y, 2.0):
            yield "furniture/hydrant", x, y, ground(x, y) + .03, rr.uniform(0, 360), 1.0