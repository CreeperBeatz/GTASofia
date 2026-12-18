"""Cell c-16_17 — Suhodol Centre: yard detail for the small-house district.

The houses stand in bare grass with nothing between them and the street. This adds what a
Sofia house block actually has: low front-yard fences (brick, concrete posts + rails,
corrugated sheet, plaster + rail) along the street side of the lots with a gate gap, worn
gravel paths from the gate to the front door, gravel drive aprons to garages and sheds,
clotheslines in the yards, and — through place() — a few yard-parked cars beside the
houses, fruit trees in the back yards, shrubs by the fences and bins by the gate.
Everything stands on ground(x, y); nothing enters carriageways, pavements, lanes or buildings.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-16_17"
HOUSE_STYLES = ["brick", "brick", "posts", "plaster", "sheet"]     # build() and place() must pick the same style the same way

# ---- muted, sun-faded palettes (fences are weathered, never new paint)
BRICK = ["#a8705a", "#9e6b52", "#b07a5e", "#96604e", "#a5765f"]
PLASTER = ["#cfc8b8", "#c6bfae", "#d6cfbe", "#c4bda9", "#d2c9b4"]
CONC = ["#b3aea2", "#a8a49a", "#9d9a92", "#aca79b"]
SHEET = ["#7d8288", "#6f7a80", "#8a6a52", "#5d666c", "#77807a", "#84705a"]
RAIL = "#5f6660"                       # weathered green-grey railing tube
CLOTH = ["#d8d4c6", "#b9c2b0", "#c9b795", "#a3b3bd", "#c9a8a0", "#b7b2a6", "#d6c3b0"]
COPING = "#b8b2a4"


def _uni(sf, keys):
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(g) if g else shapely.Polygon()


def _slice(line, u0, u1):
    """Sub-line of line between arc lengths u0..u1, or None."""
    if u1 - u0 < .05: return None
    return LineString([(line.interpolate(u0).xy[0][0], line.interpolate(u0).xy[1][0]),
                       (line.interpolate(u1).xy[0][0], line.interpolate(u1).xy[1][0])])


def _pieces(line, blocked, keepin, min_len=2.2):
    """Parts of line that stay clear of blocked geometry and inside keepin."""
    g = line.difference(blocked).intersection(keepin)
    return [q for q in shapely.get_parts(g) if q.geom_type == "LineString" and q.length >= min_len]


def _lot_style(kind, r):
    return r.choice(HOUSE_STYLES) if kind == "house" else ("sheet" if r.random() < .75 else "posts")


def _fence_off(kind, r):
    return r.uniform(1.5, 3.2)


def _seg(m, mat, p, q, t, z0, z1, color):
    """One straight fence panel: box from p to q, thickness t, z0..z1 (absolute z)."""
    L = math.dist(p, q)
    if L < .05: return
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    m.box(mat, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2), (L, t, z1 - z0), ang, color)


def _nodes(line, step):
    """Points along the line every ~step metres, ends included, with their ground z."""
    n = max(1, round(line.length / step))
    pts = [line.interpolate(line.length * i / n) for i in range(n + 1)]
    return [(p.x, p.y) for p in pts], [float(ground(p.x, p.y)) for p in pts]


def _fence_run(m, line, style, r):
    """A fence along one LineString piece, following the terrain."""
    if style == "sheet":
        h = r.uniform(1.85, 2.05)
        col = r.choice(SHEET)
        pts, zs = _nodes(line, 2.4)
        for i in range(len(pts) - 1):
            c = r.choice(SHEET) if r.random() < .3 else col
            _seg(m, "roof_metal", pts[i], pts[i + 1], .045, min(zs[i], zs[i + 1]) - .06, max(zs[i], zs[i + 1]) + h, c)
            m.box("metal", (pts[i][0], pts[i][1], zs[i] + h / 2), (.07, .07, h + .1), 0, "#6a6660")
    elif style == "posts":
        h = r.uniform(1.55, 1.75)
        col = r.choice(CONC)
        pts, zs = _nodes(line, 2.3)
        for (x, y), z in zip(pts, zs):
            m.box("concrete", (x, y, z + h / 2 - .05), (.09, .09, h + .1), 0, col)
        for hz in (.55, 1.05, h - .12):
            m.tube("rail", [(x, y, z + hz) for (x, y), z in zip(pts, zs)], .022, 4, RAIL)
    elif style == "plaster":
        hw = r.uniform(.95, 1.15)
        col = r.choice(PLASTER)
        pts, zs = _nodes(line, 3.0)
        _seg(m, "plaster", pts[0], pts[-1], .16, min(zs) - .08, max(zs) + hw, col)
        _seg(m, "concrete", pts[0], pts[-1], .24, max(zs) + hw, max(zs) + hw + .06, COPING)
        hr = r.uniform(1.6, 1.75)                            # railing on top of the wall
        pts2, zs2 = _nodes(line, 2.2)
        for (x, y), z in zip(pts2, zs2):
            m.box("metal", (x, y, z + hw + (hr - hw) / 2), (.04, .04, hr - hw + .05), 0, RAIL)
        for hz in (hw + .3, hr - .06):
            m.tube("rail", [(x, y, z + hz) for (x, y), z in zip(pts2, zs2)], .02, 4, RAIL)
    else:                                                    # "brick": solid low brick wall + coping
        h = r.uniform(1.3, 1.5)
        col = r.choice(BRICK)
        pts, zs = _nodes(line, 3.0)
        for i in range(len(pts) - 1):
            z0 = min(zs[i], zs[i + 1]) - .08
            _seg(m, "brick", pts[i], pts[i + 1], .15, z0, max(zs[i], zs[i + 1]) + h, col)
            _seg(m, "concrete", pts[i], pts[i + 1], .25, max(zs[i], zs[i + 1]) + h, max(zs[i], zs[i + 1]) + h + .07, COPING)
        if r.random() < .5:                                  # plastered over part of it, as often happens
            u = r.uniform(.25, .6)
            p, q = pts[0], line.interpolate(line.length * u)
            zp = [float(ground(*pts[0])), float(ground(q.x, q.y))]
            _seg(m, "plaster", pts[0], (q.x, q.y), .17, min(zp) - .02, max(zp) + h - .02, r.choice(PLASTER))


def _gate_posts(m, line, gd, gw, style, r, h):
    """Two posts marking the gate gap."""
    a, b = line.interpolate(gd - gw / 2), line.interpolate(gd + gw / 2)
    col = {"sheet": "#6a6660", "posts": r.choice(CONC), "plaster": r.choice(PLASTER), "brick": r.choice(BRICK)}[style]
    mat = {"sheet": "metal", "posts": "concrete", "plaster": "plaster", "brick": "brick"}[style]
    for p in (a, b):
        z = float(ground(p.x, p.y))
        m.box(mat, (p.x, p.y, z + (h + .18) / 2 - .05), (.17, .17, h + .18), 0, col)


def _lots(cell):
    """(building, kind) for house-like lots and small sheds/garages."""
    out = []
    for b in D.in_cell("buildings", cell):
        k = b.get("kind")
        if k in ("house", "yes", "apartments") and b["area"] <= 260:
            out.append((b, "house"))
        elif k in ("garage", "shed") and b["area"] <= 75:
            out.append((b, "shed"))
    return out


def _street_edges(b, ring, max_rd=26.0):
    n = len(b["ring"])
    return [e for e in b["edges"]
            if e.get("road") and e.get("road_dist", 99) < max_rd and e["party"] <= .5
            and e["len"] >= 3.0 and e["i"] < n]


def _side_edges(b, ring):
    """Edges away from the street (back / side yards): no fence there, room for cars and trees."""
    n = len(b["ring"])
    return [e for e in b["edges"] if e["party"] <= .5 and e["len"] >= 3.0 and e["i"] < n
            and not (e.get("road") and e.get("road_dist", 99) < 26.0)]


def build(cell, m, lod):
    if lod > 0:                                              # far away: the houses and streets say enough
        return
    sf = surfaces(cell)
    keepin = SBox(*D.cells[cell]["bounds"])
    hard = _uni(sf, ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "cycleway", "tram_bed", "water"))
    bitems = [(b["id"], b.poly()) for b in D.buildings if b.poly().intersects(keepin.buffer(15))]
    bld = shapely.union_all([p for _, p in bitems]) if bitems else shapely.Polygon()
    blocked = shapely.union_all([hard.buffer(.3), bld.buffer(.35)])
    shapely.prepare(blocked)
    soft = _uni(sf, ("grass", "yard", "bare", "soil", "flowerbed"))

    sheds = [(b["id"], Polygon(b["ring"])) for b in D.in_cell("buildings", cell)
             if b.get("kind") in ("garage", "shed") and b["area"] <= 75]
    aprons = 0
    for b, kind in _lots(cell):
        r = rng(b["id"], "yard")
        ring = Polygon(b["ring"])
        edges = _street_edges(b, ring)
        if not edges:
            continue
        style = _lot_style(kind, r)
        off = _fence_off(kind, r)
        runs = []
        for e in edges:
            i = e["i"]
            R0 = b["ring"]
            p, q = R0[i], R0[(i + 1) % len(R0)]
            nx, ny = e["normal"]
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy)
            ux, uy = dx / L, dy / L
            a = (p[0] + nx * off - ux * .35, p[1] + ny * off - uy * .35)
            c = (q[0] + nx * off + ux * .35, q[1] + ny * off + uy * .35)
            runs += _pieces(LineString([a, c]), blocked, keepin)
        if not runs:
            continue
        runs.sort(key=lambda q: -q.length)
        main = runs[0]
        # gate on the longest run (for a garage: in the middle, where its door is), worn path to the wall
        gd = main.length * .5 if kind == "shed" else main.length * r.uniform(.35, .65)
        gw = r.uniform(2.6, 3.2)
        G = main.interpolate(gd)
        h = {"sheet": 1.95, "posts": 1.65, "plaster": 1.7, "brick": 1.45}[style]
        _gate_posts(m, main, gd, gw, style, r, h)
        pieces = [_slice(main, 0, max(0, gd - gw / 2)), _slice(main, gd + gw / 2, main.length), *runs[1:]]
        for k, piece in enumerate(pieces):
            if piece is not None and piece.geom_type == "LineString" and piece.length >= 1.6:
                _fence_run(m, piece, style, rng(b["id"], f"fence{k}"))
        if kind == "house":
            wpt = ring.exterior.interpolate(ring.exterior.project(G))
            if wpt.distance(G) < 14:
                path = LineString([(G.x, G.y), (wpt.x, wpt.y)]).buffer(.55).difference(bld.buffer(.12)).intersection(keepin)
                if not path.is_empty and path.area > 1:
                    m.drape("gravel", path, dz=.085, step=2)
        # gravel drive apron towards a nearby garage / shed, if nothing stands in the way
        if kind == "house" and aprons < 10 and r.random() < .5:
            for sid, spoly in sheds:
                if sid == b["id"]: continue
                if math.dist(b["centre"], list(spoly.centroid.coords)[0]) > 30: continue
                line = LineString([(G.x, G.y), tuple(spoly.centroid.coords)[0]])
                if any(poly.intersects(line.buffer(1.2)) for bid, poly in bitems if bid not in (b["id"], sid)): continue
                if line.buffer(1.2).intersection(soft).is_empty: continue
                apron = line.buffer(1.35, cap_style=2).difference(bld.buffer(.1)).intersection(keepin)
                if not apron.is_empty and apron.area > 4:
                    m.drape("gravel", apron, dz=.08, step=2)
                    aprons += 1
                    break
        # clothesline in a side or back yard
        if kind == "house" and r.random() < .35:
            free = _side_edges(b, ring)
            if free:
                e = r.choice(free)
                i = e["i"]
                R0 = b["ring"]
                p, q = R0[i], R0[(i + 1) % len(R0)]
                nx, ny = e["normal"]
                d = r.uniform(2.2, 3.4)
                mid = ((p[0] + q[0]) / 2 + nx * d, (p[1] + q[1]) / 2 + ny * d)
                pm = Point(mid)
                if soft.contains(pm) and not bld.buffer(.4).contains(pm) and keepin.buffer(-1).contains(pm) \
                        and not R.in_lane(mid[0], mid[1], .5):
                    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
                    ln = r.uniform(4.5, 7.0)
                    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                    p1 = (mid[0] - ca * ln / 2, mid[1] - sa * ln / 2)
                    p2 = (mid[0] + ca * ln / 2, mid[1] + sa * ln / 2)
                    if keepin.buffer(-.5).contains(Point(p1)) and keepin.buffer(-.5).contains(Point(p2)):
                        z1, z2 = float(ground(*p1)), float(ground(*p2))
                        for pp, zz in ((p1, z1), (p2, z2)):
                            m.tube("metal", [(pp[0], pp[1], zz - .05), (pp[0], pp[1], zz + 2.25)], .03, 5, "#8a8f8c")
                        zm = (z1 + z2) / 2
                        m.tube("rail", [(p1[0], p1[1], zm + 2.15), (p2[0], p2[1], zm + 2.15)], .008, 3, "#c9c5b8")
                        for _ in range(r.randrange(2, 5)):   # a few pieces of laundry, muted
                            u = r.uniform(.15, .85)
                            cx, cy = p1[0] + (p2[0] - p1[0]) * u, p1[1] + (p2[1] - p1[1]) * u
                            wl = r.uniform(.5, .8)
                            h1, h2 = r.uniform(.6, .95), r.uniform(.6, .95)
                            m.quad("fabric", (cx - ca * wl / 2, cy - sa * wl / 2, zm + 2.12),
                                   (cx + ca * wl / 2, cy + sa * wl / 2, zm + 2.12),
                                   (cx + ca * wl / 2, cy + sa * wl / 2, zm + 2.12 - h2),
                                   (cx - ca * wl / 2, cy - sa * wl / 2, zm + 2.12 - h1),
                                   color=r.choice(CLOTH))


def place(cell):
    """Yard life: cars beside the houses, fruit trees behind, shrubs inside the fence, bins by the wall."""
    sf = surfaces(cell)
    keepin = SBox(*D.cells[cell]["bounds"])
    bitems = [(b["id"], b.poly()) for b in D.buildings if b.poly().intersects(keepin.buffer(15))]
    bld = shapely.union_all([p for _, p in bitems]) if bitems else shapely.Polygon()
    soft = _uni(sf, ("grass", "yard", "bare", "soil", "flowerbed"))
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    CAR = ["hatch", "hatch5", "saloon", "wagon", "compact", "logan", "punto", "suzuki", "merc", "vaz", "q7", "tucson", "minivan"]
    taken = []

    def free(x, y, gap):
        p = Point(x, y)
        if not keepin.contains(p) or R.in_lane(x, y, .5) or bld.buffer(.5).contains(p): return False
        if not soft.contains(p): return False
        return all(math.dist((x, y), t) > gap for t in taken) and all(math.dist((x, y), t) > 2.6 for t in trees)

    for b, kind in _lots(cell):
        r = rng(b["id"], "place")
        _lot_style(kind, r)                                  # keep the draw order of build()'s rng
        off = _fence_off(kind, r)
        ring = Polygon(b["ring"])
        sides = _side_edges(b, ring)
        # one car beside the house, parked along the side edge (like a drive next to the house)
        if kind == "house" and sides and r.random() < .5:
            e = r.choice(sides)
            i = e["i"]
            R0 = b["ring"]
            p, q = R0[i], R0[(i + 1) % len(R0)]
            nx, ny = e["normal"]
            d = r.uniform(2.5, 3.8)
            cx = (p[0] + q[0]) / 2 + nx * d
            cy = (p[1] + q[1]) / 2 + ny * d
            if free(cx, cy, 3.0):
                taken.append((cx, cy))
                ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
                yield "vehicles/" + r.choice(CAR), cx, cy, float(ground(cx, cy)), ang + r.uniform(-6, 6), 1.0
        # a fruit tree in the back or side yard
        if sides and r.random() < .45:
            e = r.choice(sides)
            i = e["i"]
            R0 = b["ring"]
            p, q = R0[i], R0[(i + 1) % len(R0)]
            nx, ny = e["normal"]
            d = r.uniform(2.4, 4.0)
            cx = (p[0] + q[0]) / 2 + nx * d
            cy = (p[1] + q[1]) / 2 + ny * d
            if free(cx, cy, 3.6):
                taken.append((cx, cy))
                yield "trees/fruit", cx, cy, float(ground(cx, cy)), rng(b["id"], "rot").uniform(0, 360), r.uniform(3.2, 5.2) / 5.5
        # shrubs just inside the street fence
        streets = _street_edges(b, ring)
        if kind == "house" and streets and off > 2.1 and r.random() < .5:
            e = r.choice(streets)
            i = e["i"]
            R0 = b["ring"]
            p, q = R0[i], R0[(i + 1) % len(R0)]
            nx, ny = e["normal"]
            for _ in range(r.randrange(1, 4)):
                u = r.uniform(.12, .88)
                d = off - r.uniform(.9, 1.3)
                cx = p[0] + (q[0] - p[0]) * u + nx * d
                cy = p[1] + (q[1] - p[1]) * u + ny * d
                if free(cx, cy, 2.4):
                    taken.append((cx, cy))
                    yield "trees/shrub", cx, cy, float(ground(cx, cy)), rng(cx, cy, "srot").uniform(0, 360), r.uniform(.6, 1.05)
        # bin by the wall near the street
        if kind == "house" and streets and r.random() < .3:
            e = r.choice(streets)
            i = e["i"]
            R0 = b["ring"]
            p, q = R0[i], R0[(i + 1) % len(R0)]
            nx, ny = e["normal"]
            u = r.uniform(.2, .8)
            cx = p[0] + (q[0] - p[0]) * u + nx * .95
            cy = p[1] + (q[1] - p[1]) * u + ny * .95
            if free(cx, cy, 1.6):
                taken.append((cx, cy))
                yield "furniture/bin_steel", cx, cy, float(ground(cx, cy)), rng(cx, cy, "brot").uniform(0, 360), 1.0
    # waste containers where the service roads serve the sheds (the data has no waste points here)
    for bid, dx, dy in (("w176522675", 6.5, -3.0), ("w176522597", 5.0, -6.0), ("w176522688", -6.0, -4.0)):
        b = D.by_id.get(bid)
        if not b: continue
        x, y = b["centre"][0] + dx, b["centre"][1] + dy
        if free(x, y, 3.0):
            taken.append((x, y))
            rot = rng(bid, "rot").uniform(0, 360)
            yield "furniture/container", x, y, float(ground(x, y)), rot, 1.0
            x2, y2 = x + math.cos(math.radians(rot)) * 1.8, y + math.sin(math.radians(rot)) * 1.8
            if free(x2, y2, 2.5):
                taken.append((x2, y2))
                yield "furniture/container_green", x2, y2, float(ground(x2, y2)), rot, 1.0