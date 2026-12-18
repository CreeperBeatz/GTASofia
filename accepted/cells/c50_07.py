"""c50_07: the service yard and shop row north of the Искърско шосе service roads.

A retail row along the north-east service road, a warehouse and a couple of huts in a
worked gravel/asphalt yard, criss-crossed by unnamed service roads and a rail spur. The
generic ground leaves the yard as one flat patch, so this module lays what a working yard
accumulates: worn aprons along the shopfronts and the hall doors, dirt driveways from the
service roads to them, gravel and oil-dark patches where trucks turn, and a kerb-line of
bollards in front of the shops. The place() list adds the things that stand around a yard:
parked vans and cars, steel bins and a shipping container by the hall, lamp posts on the
service roads (the data has no light_pole points here), shrubs by the restaurant door.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R
from ks.build import arch_of

DZ = .08                      # every drape of this module: 2 cm above the grass, clear of pavement
GR = "#c6c2b8"                # worn gravel tint
SOIL = "#c4b294"              # dirt of a thousand tyres
PAV = None


def _ctx(cell):
    bx = D.cells[cell]["bounds"]; B0 = SBox(*bx); near = B0.buffer(28)
    roads = []
    for r in D.roads:
        pts = r.get("pts") or []
        if len(pts) < 2: continue
        g = LineString([p[:2] for p in pts])
        if g.intersects(near): roads.append((g, r))
    blds = [b for b in D.buildings if Polygon(b["ring"]).intersects(near)]
    lane = shapely.union_all([g.buffer(r.get("width", 4) / 2 - .1, cap_style=2)
                              for g, r in roads if r["kind"] in R.DRIVE and not r["tunnel"] and not r["bridge"]]
                             or [Point(1e7, 1e7)])
    foot = shapely.union_all([Polygon(b["ring"]).buffer(.25) for b in blds] or [Point(1e7, 1e7)])
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if B0.buffer(6).contains(Point(p["x"], p["y"]))]
    shapely.prepare(lane); shapely.prepare(foot)
    return bx, B0, surfaces(cell), roads, blds, lane, foot, trees


def _street_edge(b):
    """the wall that faces a street: (edge, A, B, outward normal); longest free wall as fallback."""
    ring = b["ring"]; free = [e for e in b.get("edges") or [] if e["party"] < .5] or b.get("edges") or []
    e = min(free, key=lambda e: (e.get("road_dist", 1e6), -e["len"])) if free else None
    if e is None:
        e = max(b.get("edges") or [{"i": 0}], key=lambda e: e["len"])
    A, B = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    return e, A, B, np.array(e["normal"], float)


def _z(x, y): return ground(x, y) + DZ


def _cls_dz(sf, x, y):
    for k in ("pavement", "path_paved", "cycleway"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return .13
    g = sf.get("path_unpaved")
    if g is not None and g.contains(Point(x, y)): return .02
    g = sf.get("carriageway")
    if g is not None and g.contains(Point(x, y)): return 0.0
    return .06


def build(cell, m, lod):
    bx, B0, sf, roads, blds, lane, foot, trees = _ctx(cell)
    clip = lambda g: (lambda q: q if not q.is_empty else None)(g.intersection(B0.buffer(1.0)))
    step = 2.0 if not lod else 8.0
    solid, hard = [], []                                    # hard ground already laid, to keep drapes apart
    for b in blds:
        r = rng(b["id"], "yard")
        arch = arch_of(b)
        e, A, B, n = _street_edge(b)
        M = np.array([(A[0] + B[0]) / 2, (A[1] + B[1]) / 2])
        L = e["len"]
        tang = np.array([B[0] - A[0], B[1] - A[1]]); tang = tang / (np.hypot(*tang) or 1)
        ring = Polygon(b["ring"])
        parts = []
        if arch == "retail":
            d = 3.2 if L > 8 else 2.0
            parts.append(Polygon([A, B, (B[0] + n[0] * d, B[1] + n[1] * d), (A[0] + n[0] * d, A[1] + n[1] * d)]))
            mat, tint = "paving", PAV
        elif arch in ("utility", "office") or (b["area"] or 0) > 400:
            d = 5.0
            parts.append(Polygon([A, B, (B[0] + n[0] * d, B[1] + n[1] * d), (A[0] + n[0] * d, A[1] + n[1] * d)]))
            mat, tint = ("gravel", GR) if r.random() < .5 else ("asphalt_old", None)
            parts.append(ring.buffer(2.2).difference(ring))       # worn apron hugging every wall
        else:                                                     # houses and huts: worn dirt around them
            d = 0.0
            g2 = clip(ring.buffer(1.7).difference(ring).difference(lane.buffer(.15)).difference(foot))
            if g2 is not None and g2.area > 4: solid.append(g2); m.drape("soil", g2, DZ, step, "#c9bda2")
        # driveway from the street to the apron
        g, rd = min(((g, rd) for g, rd in roads), key=lambda t: t[0].distance(Point(M)))
        q = g.interpolate(g.project(Point(M))); u = np.array([q.x - M[0], q.y - M[1]])
        dist = float(np.hypot(*u))
        if dist > 5 and d > 0:
            u /= dist
            end = np.array([q.x, q.y]) - u * (rd.get("width", 4) / 2 + .5)
            start = M + n * (d * .6)
            w = 3.4 if arch != "retail" else 2.6
            parts.append(LineString([start, end]).buffer(w / 2, cap_style=2))
            if arch in ("utility", "office"):                     # wheel tracks curving off the driveway
                mid = (start + end) / 2 + np.array([-u[1], u[0]]) * r.uniform(-1.2, 1.2)
                g3 = clip(LineString([start + n * .4, mid, end]).buffer(.55, cap_style=1).difference(lane.buffer(.15)))
                if g3 is not None and g3.area > 3: m.drape("soil", g3, DZ + .025, step, SOIL)
        if not parts:
            if arch in ("house", "utility") and (b["area"] or 0) < 200 and dist > 3:
                u = u / dist
                end = np.array([q.x, q.y]) - u * (rd.get("width", 4) / 2 + .4)
                g2 = clip(LineString([M, end]).buffer(.62, cap_style=1).difference(lane.buffer(.15)))
                if g2 is not None: m.drape("soil", g2, DZ + .02, step, SOIL)
            continue
        g2 = clip(shapely.union_all(parts).difference(lane.buffer(.15)).difference(foot))
        if g2 is not None: solid.append(g2); m.drape(mat, g2, DZ, step, tint)
        if arch == "utility" and (b["area"] or 0) > 250:          # oil-dark patches before the doors
            for k in range(r.randint(1, 2)):
                x, y = M + n * r.uniform(1.2, 2.8) + tang * r.uniform(-.3, .3) * L
                blob = clip(Point(x, y).buffer(r.uniform(.9, 1.7)).difference(foot))
                if blob is not None and blob.area > 1.5:
                    m.drape("soil", blob, DZ + .05, step, "#847c70")
    yd = shapely.union_all([g for k, g in sf.items() if k in ("yard", "grass", "industrial") and g is not None])
    drop = lambda g: g.difference(shapely.union_all(solid + hard))
    # trodden hardstand: open ground beside the service roads is worked flat into gravel by
    # turning trucks, so lay big overlapping blobs along each road, not random specks
    for g, rd in roads:
        if rd["kind"] not in R.DRIVE or not SBox(*bx).intersects(g): continue
        ln = g.length; s0, s1 = g.project(Point(bx[0], bx[1])), g.project(Point(bx[2], bx[3]))
        s0, s1 = max(8.0, s0 - 25), min(ln - 8, s1 + 25)
        if s1 <= s0: continue
        r2 = rng(g.coords[0][0], g.coords[0][1], "hard")
        for t in np.arange(s0, s1, 24.0 if not lod else 36.0):
            q = g.interpolate(t); a2 = g.interpolate(max(0, t - .5)); b2 = g.interpolate(min(ln, t + .5))
            dv = np.array([b2.x - a2.x, b2.y - a2.y]); dv = dv / (np.hypot(*dv) or 1)
            nrm = np.array([-dv[1], dv[0]])
            for s in (1, -1):
                c = np.array([q.x, q.y]) + nrm * s * (rd.get("width", 4) / 2 + r2.uniform(6, 11))
                p = Point(c)
                if not yd.contains(p) or lane.contains(p) or foot.contains(p): continue
                blob = clip(p.buffer(r2.uniform(7, 13) if not lod else r2.uniform(9, 14)).intersection(yd)
                            .difference(foot).difference(lane.buffer(.15)))
                if blob is None or blob.area < 40: continue
                blob = clip(drop(blob))
                if blob is not None and blob.area > 40:
                    hard.append(blob); m.drape("gravel", blob, DZ, step, r2.choice([GR, "#b8b4a8", "#c9c3b4"]))
                break
    # worn patches where machines turn: gravel blobs over the open yard
    r = rng(cell, "patches")
    for k in range(13 if not lod else 6):
        x = r.uniform(bx[0] + 8, bx[2] - 8); y = r.uniform(bx[1] + 8, bx[3] - 8)
        p = Point(x, y)
        if not yd.contains(p) or lane.contains(p) or foot.contains(p): continue
        rad = r.uniform(2.0, 7.5)
        blob = clip(drop(Point(x, y).buffer(rad).intersection(yd).difference(foot)))
        if blob is not None and blob.area > 6: m.drape("gravel", blob, DZ, step, r.choice([GR, "#b8b4a8", "#c9c3b4", "#bfb9ac"]))


def place(cell):
    bx, B0, sf, roads, blds, lane, foot, trees = _ctx(cell)
    out = []
    zof = lambda x, y: ground(x, y) + _cls_dz(sf, x, y)
    free = lambda x, y: (B0.contains(Point(x, y)) and not lane.contains(Point(x, y))
                         and not foot.contains(Point(x, y)) and not R.in_lane(x, y, .3)
                         and all(math.hypot(x - t[0], y - t[1]) > 1.6 for t in trees))
    for b in blds:
        if b["cell"] != cell: continue
        r = rng(b["id"], "props")
        arch = arch_of(b)
        e, A, B, n = _street_edge(b)
        ring = Polygon(b["ring"])
        M = np.array([(A[0] + B[0]) / 2, (A[1] + B[1]) / 2])
        L = e["len"]; tang = np.array([(B[0] - A[0]), (B[1] - A[1])]); tang /= np.hypot(*tang)
        ang = math.degrees(math.atan2(tang[1], tang[0]))
        if arch == "retail":
            for k in (-1, 1):                                    # bins and a bench by the doors
                x, y = M + tang * (L * .22 * k) + n * 1.1
                if free(x, y): out.append(("furniture/bin_steel", x, y, zof(x, y), ang + r.uniform(-8, 8), 1.0))
                if r.random() < .6: out.append(("furniture/trashbag", x + .7, y + .2, zof(x + .7, y + .2), r.uniform(0, 360), 1.0))
            for t in np.arange(.12, .92, 2.8 / L):               # bollard line at the apron edge
                x, y = M + tang * (L * (t - .5)) + n * 3.0
                if free(x, y): out.append(("furniture/bollard", x, y, zof(x, y), ang, 1.0))
            g, rd = min(((g, rd) for g, rd in roads), key=lambda t: t[0].distance(Point(M)))
            q = g.interpolate(g.project(Point(M))); u = np.array([q.x - M[0], q.y - M[1]]); dist = float(np.hypot(*u))
            if dist > 6:
                u /= dist
                for k in range(r.randint(1, 2)):                 # cars parked at the kerb
                    x, y = np.array([q.x, q.y]) - u * (rd.get("width", 4) / 2 + 1.7) + tang * r.uniform(-6, 6)
                    if free(x, y):
                        out.append(("vehicles/" + r.choice(["compact", "hatch", "saloon", "logan", "wagon"]),
                                    x, y, ground(x, y) + .02, math.degrees(math.atan2(tang[1], tang[0])) + r.uniform(-4, 4), 1.0))
        elif arch in ("utility", "office"):
            d = 5.0
            if (b["area"] or 0) > 300:
                x, y = M + tang * (r.uniform(-.25, .25) * L) + n * (d - 1.6)
                if free(x, y):
                    out.append(("furniture/" + r.choice(["container", "container_green"]), x, y, zof(x, y), ang + (0 if r.random() < .5 else 90), 1.0))
                    if r.random() < .7: out.append(("furniture/bin_steel", x + 2.2, y + .8, zof(x + 2.2, y + .8), ang, 1.0))
            g, rd = min(((g, rd) for g, rd in roads), key=lambda t: t[0].distance(Point(M)))
            q = g.interpolate(g.project(Point(M))); u = np.array([q.x - M[0], q.y - M[1]]); dist = float(np.hypot(*u))
            if dist > 6:
                u /= dist
                for k in range(r.randint(0, 2)):
                    x, y = np.array([q.x, q.y]) - u * (rd.get("width", 4) / 2 + 1.8) + tang * r.uniform(-8, 8)
                    if free(x, y):
                        out.append(("vehicles/" + r.choice(["ducato", "compact", "hatch5", "vaz", "tucson"]),
                                    x, y, ground(x, y) + .02, math.degrees(math.atan2(u[1], u[0])) + r.uniform(-6, 6), 1.0))
        else:                                                     # huts and the old house
            for k in (-1, 1):
                x, y = M + tang * (L * .4 * k) + n * 1.2
                if free(x, y) and r.random() < .7:
                    out.append(("trees/shrub" if r.random() < .7 else "trees/shrub_b", x, y, zof(x, y), r.uniform(0, 360), r.uniform(.8, 1.2)))
            if arch == "house" or (b["name"] or ""):
                x, y = M + n * 1.6
                if free(x, y): out.append(("furniture/bench", x, y, zof(x, y), ang + 180, 1.0))
    # lamp posts on the service roads: the data carries no light poles in this cell
    seen = set()
    for g, rd in roads:
        if rd["kind"] not in R.DRIVE or not SBox(*bx).intersects(g): continue
        ln = g.length; s0, s1 = g.project(Point(bx[0], bx[1])), g.project(Point(bx[2], bx[3]))
        for t in np.linspace(max(6, s0), min(ln - 6, s1), 3):
            q = g.interpolate(t); a2 = g.interpolate(max(0, t - .5)); b2 = g.interpolate(min(ln, t + .5))
            dv = np.array([b2.x - a2.x, b2.y - a2.y]); dv /= np.hypot(*dv) or 1
            nrm = np.array([-dv[1], dv[0]])
            for s in (1, -1):
                x, y = q.x + nrm[0] * s * (rd.get("width", 4) / 2 + .7), q.y + nrm[1] * s * (rd.get("width", 4) / 2 + .7)
                if not B0.buffer(2).contains(Point(x, y)) or (round(x), round(y)) in seen: continue
                if lane.contains(Point(x, y)) or foot.contains(Point(x, y)) or R.in_lane(x, y, .3): continue
                if not free(x, y): continue
                seen.add((round(x), round(y)))
                out.append(("lights/" + rng(x, y, "lamp").choice(["street_003", "street_011", "street_024", "street_038", "street_052"]),
                            x, y, ground(x, y) + (0 if sf.get("carriageway") and sf["carriageway"].contains(Point(x, y)) else .06),
                            math.degrees(math.atan2(-nrm[0] * s, -nrm[1] * s)), 1.0))
                break
    # one hydrant and a cabinet per cell, in open ground
    r = rng(cell, "misc")
    for k in range(30):
        x = r.uniform(bx[0] + 6, bx[2] - 6); y = r.uniform(bx[1] + 6, bx[3] - 6)
        if free(x, y):
            out.append(("furniture/" + r.choice(["hydrant", "cabinet_s"]), x, y, zof(x, y), r.uniform(0, 360), 1.0))
            break
    return out