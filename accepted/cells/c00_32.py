"""c00_32 — streets and courtyards of a village suburb (Moderno predgradie, SW).

The map gives 61 buildings: a 9-storey panel block on the west edge, a cluster of
4-7 storey brick/modern blocks in the NW, two industrial sheds, one concrete
construction shell, and between them ~40 small 1-2 storey houses with tiny
garages and sheds on big grass plots. This file adds the hand-made ground story
on top of that: worn dirt paths from doors and garage doors to the pavement,
gravel aprons, back-yard clotheslines, kitchen gardens (gradina), firewood
stacks, two transformer cabinets, and a few benches by the panel block.

Everything is placed from the map data with rng(b.id, ...), stays out of traffic
lanes and out of buildings, and follows ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points, unary_union
from ks import D, ground, rng, surfaces, cell_box, roads

# ------------------------------------------------------------------ sizes (m)
PATH_W = 1.15          # worn dirt path from a door to the pavement
PATH_DZ = .085         # above grass (0.06), below the pavement (0.13)
APRON_DZ = .07         # gravel fan in front of a garage door
POLE_H = 2.05          # clothesline pole
WIRE_Z = 1.86          # clothesline wire height
BED_W = .85            # gradina soil bed width
BED_GAP = 1.15         # spacing between beds
ROW_DZ = .16           # vegetable rows on top of the beds
WOOD_H = 1.0           # firewood stack height
CAB = (1.1, .85, 1.8)  # transformer cabinet

CLOTH = ("#9b8f7d", "#7d8a96", "#a0524d", "#8a9b7d", "#b5b0a4", "#6f7d8a")   # sun-faded sheets


def _ctx(cell):
    """Surfaces and building outlines this cell's details are placed on."""
    sf = surfaces(cell)
    car = sf.get("carriageway") or Polygon()
    box = cell_box(cell).buffer(-5)                      # keep details 5 m inside the cell
    near = cell_box(cell).buffer(30)
    blds = [b for b in D.in_cell("buildings", cell) if box.contains(b.poly().centroid)]
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(hs)
    return dict(sf=sf, car=car, pav=sf.get("pavement"), box=box, blds=blds, hs=hs,
                open_=unary_union([sf[k] for k in ("yard", "grass", "bare") if k in sf]))


def _free_edges(b):
    """Longest free (not party) edges of a building, outward, as (p, q, n, L)."""
    ring = [tuple(p[:2]) for p in b["ring"]]
    out = []
    for e in b["edges"]:
        if e["party"] > .5: continue
        i = e["i"] % len(ring)
        p = np.array(ring[i]); q = np.array(ring[(i + 1) % len(ring)])
        L = float(np.hypot(*(q - p)))
        if L < 1.2: continue
        out.append((p, q, np.array(e["normal"], float), L))
    out.sort(key=lambda t: -t[3])
    return out


def _safe(ctx, x, y, margin=.8, rad=.0):
    """Not in a traffic lane, not inside (or touching) a building, on open ground."""
    if roads.in_lane(x, y, margin): return False
    if not ctx["open_"].contains(Point(x, y)): return False
    if rad and ctx["hs"].intersects(Point(x, y).buffer(rad)): return False
    return True


def _path(m, ctx, b):
    """A worn dirt path from the most street-like free edge to the nearest pavement."""
    r = rng(b.id, "path")
    pav = ctx["pav"]
    if pav is None: return
    for p, q, n, L in _free_edges(b)[:2]:
        if L < 4: continue
        e = (p + q) / 2 + n * .4
        T = nearest_points(Point(*e), pav)[1]
        d = np.array([T.x - e[0], T.y - e[1]]); dist = float(np.hypot(*d))
        if not 3 < dist < 34: continue
        seg = LineString([e, T])
        if seg.intersects(ctx["car"]): continue                       # never across the road
        if any(seg.intersects(bb.poly()) for bb in ctx["blds"] if bb is not b): continue
        mid = (e + np.array([T.x, T.y])) / 2 + np.array([-d[1], d[0]]) / dist * r.uniform(-1.6, 1.6)
        m.ribbon(r.choice(["soil", "soil", "gravel"]), [e, mid, (T.x, T.y)], PATH_W * r.uniform(.85, 1.1),
                 z=lambda xs, ys: ground(xs, ys) + PATH_DZ)
        return


def _apron(m, ctx, b):
    """Gravel fan in front of a garage / shed door."""
    r = rng(b.id, "apron")
    for p, q, n, L in _free_edges(b)[:1]:
        if not 2.5 < L < 9: continue
        w = min(L * .9, 4.5); c = (p + q) / 2
        a, bb2 = c - (q - p) / L * w / 2, c + (q - p) / L * w / 2
        d = 2.2 * r.uniform(.8, 1.2)
        ring = [a, bb2, bb2 + n * d, a + n * d]
        if not ctx["open_"].covers(Polygon(ring)): continue
        m.polygon(r.choice(["gravel", "gravel", "soil"]), ring, z=lambda xs, ys: ground(xs, ys) + APRON_DZ)
        return


def _clothesline(m, ctx, b):
    """Two poles and a sagging wire with a few sun-faded sheets, in the back yard."""
    r = rng(b.id, "line")
    for p, q, n, L in _free_edges(b):
        if L < 6: continue
        c = (p + q) / 2 + n * r.uniform(3.0, 3.8)
        t = (q - p) / L; a, b2 = c - t * 2.1, c + t * 2.1
        if not (_safe(ctx, *a, rad=.25) and _safe(ctx, *b2, rad=.25)): continue
        za, zb = ground(*a), ground(*b2)
        for (x, y), z in ((a, za), (b2, zb)):
            m.tube("metal_dark", [(x, y, z - .1), (x, y, z + POLE_H)], .035, 5, "#63676b")
        m.tube("metal_dark", [(*a, za + WIRE_Z), (*((a + b2) / 2), (za + zb) / 2 + WIRE_Z - .16), (*b2, zb + WIRE_Z)], .011, 4, "#8d9194")
        for k in range(r.randint(1, 4)):                             # sheets on the wire
            u = r.uniform(.15, .85); w = r.uniform(.55, .95); h = r.uniform(.7, 1.05)
            x = a[0] + (b2[0] - a[0]) * u; y = a[1] + (b2[1] - a[1]) * u
            z = za + (zb - za) * u + WIRE_Z - .16 * (1 - abs(2 * u - 1))
            m.box("fabric", (x, y, z - h / 2), (w, .03, h), rot=math.degrees(math.atan2(t[1], t[0])) + r.uniform(-8, 8), color=CLOTH[k % len(CLOTH)])
        return


def _gradina(m, ctx, b):
    """A kitchen garden: tilled soil beds with low green rows, behind the house."""
    r = rng(b.id, "gradina")
    for p, q, n, L in _free_edges(b):
        if L < 7: continue
        t = (q - p) / L; c = (p + q) / 2 + n * r.uniform(4.5, 6.0)
        ln = min(L * .8, r.uniform(5, 8)); a, b2 = c - t * ln / 2, c + t * ln / 2
        ring = [a - n * 1.6, a + n * 1.6, b2 + n * 1.6, b2 - n * 1.6]
        if not ctx["open_"].covers(Polygon(ring)): continue
        if any(LineString([a, b2]).intersects(bb2.poly()) for bb2 in ctx["blds"] if bb2 is not b): continue
        for i in range(4):
            o = (i - 1.5) * BED_GAP
            s, e2 = a + n * o, b2 + n * o
            m.ribbon("soil", [s, e2], BED_W, z=lambda xs, ys: ground(xs, ys) + .10)
            m.ribbon(r.choice(["grass", "grass_dry"]), [s, e2], BED_W * .55,
                     z=lambda xs, ys: ground(xs, ys) + ROW_DZ, color=r.choice([None, "#cdd6c2", "#e4e0d2"]))
        return


def _firewood(m, ctx, b):
    """A stack of firewood against a wall, sometimes with two extra logs on top."""
    r = rng(b.id, "wood")
    for p, q, n, L in _free_edges(b):
        if L < 4: continue
        c = (p + q) / 2 + n * .75
        if not _safe(ctx, *c, margin=.5, rad=.8): continue
        z = ground(*c)
        ang = math.degrees(math.atan2((q - p)[1], (q - p)[0]))
        m.box("wood", (*c, z + WOOD_H / 2), (min(L * .6, 1.3), .72, WOOD_H), rot=ang, color=r.choice(["#8a6a48", "#7d6244", "#94744f"]))
        if r.random() < .5:
            for k in range(2):
                o = (k - .5) * .5
                m.tube("bark", [(c[0] - math.cos(math.radians(ang)) * .55 - n[1] * o, c[1] - math.sin(math.radians(ang)) * .55 + n[0] * o, z + WOOD_H + .09),
                                (c[0] + math.cos(math.radians(ang)) * .55 - n[1] * o, c[1] + math.sin(math.radians(ang)) * .55 + n[0] * o, z + WOOD_H + .09)],
                       .09, 6, r.choice(["#6d5844", "#7b6650", "#5f4c3a"]))
        return


def _yard_apron(m, ctx, b):
    """A wide gravel yard in front of the construction shell."""
    for p, q, n, L in _free_edges(b)[:1]:
        if L < 8: continue
        t = (q - p) / L; w = min(L * .6, 12); c = (p + q) / 2
        a, b2 = c - t * w / 2, c + t * w / 2
        ring = [a, b2, b2 + n * 6.5, a + n * 6.5]
        if not ctx["open_"].covers(Polygon(ring)): continue
        m.polygon("gravel", ring, z=lambda xs, ys: ground(xs, ys) + APRON_DZ)
        return


def _cabinet(m, ctx, x, y, r):
    """A grey transformer cabinet with a steel door, near a light pole."""
    z = ground(x, y); w, d, h = CAB
    m.box("concrete", (x, y, z + h / 2), (w, d, h), rot=r.uniform(0, 180), color="#a9a79e")
    m.box("metal_dark", (x, y, z + h + .03), (w + .08, d + .08, .07), rot=r.uniform(0, 180), color="#6e7276")


def build(cell, m, lod):
    ctx = _ctx(cell)
    houses = [b for b in ctx["blds"] if b["levels"] <= 2 and b["height"] <= 7 and 55 <= b.poly().area <= 260]
    houses.sort(key=lambda b: b.id)
    garages = [b for b in ctx["blds"] if b["levels"] == 1 and b["height"] <= 3.5 and b.poly().area <= 30]
    garages.sort(key=lambda b: b.id)
    for b in houses:                                     # worn paths everywhere
        _path(m, ctx, b)
    for b in garages[:14]:
        _apron(m, ctx, b)
    shell = next((b for b in ctx["blds"] if b.poly().area > 500 and b["height"] < 6), None)
    if shell is not None:                                # the construction shell gets a big yard apron
        _yard_apron(m, ctx, shell)
    if lod == 0:
        for b in houses[::4][:8]:
            _clothesline(m, ctx, b)
        for b in houses[1::6][:5]:
            _gradina(m, ctx, b)
        for b in houses[2::5][:6]:
            _firewood(m, ctx, b)
        r = rng(cell, "cab")
        poles = [p for p in D.points.get("light_pole", []) if p.get("cell") == cell]
        for p in poles[::9][:2]:
            for ang in (r.uniform(0, 360), r.uniform(0, 360), r.uniform(0, 360)):
                x, y = p["x"] + 2.4 * math.cos(math.radians(ang)), p["y"] + 2.4 * math.sin(math.radians(ang))
                if _safe(ctx, x, y, 1.0, rad=.8):
                    _cabinet(m, ctx, x, y, r); break
    else:
        for b in houses[::8][:4]:
            _firewood(m, ctx, b)


def place(cell):
    """A few benches where people actually sit: by the panel block, by the 7-storey, under a tree."""
    ctx = _ctx(cell)
    pav = ctx["pav"]
    if pav is None: return
    anchors = []
    panel = D.by_id.get("w26665842")
    if panel is not None:                                 # entrance side of the 9-storey
        anchors.append((panel.poly().bounds[2] - 2, panel.poly().centroid.y))
    seven = D.by_id.get("w914158161")
    if seven is not None:
        anchors.append((seven.poly().centroid.x, seven.poly().bounds[3] + 3))
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    if trees:                                             # one bench near a tree by the village road
        t = trees[len(trees) // 3]
        anchors.append((t["x"], t["y"]))
    for ax, ay in anchors:
        best = None
        for part in getattr(pav, "geoms", [pav]):         # the pavement edge nearest the anchor,
            q = nearest_points(Point(ax, ay), part)[1]    # pushed out of the kerb line
            r = roads.push_out(q.x, q.y, .45)
            if r is None: continue
            x, y = r
            if roads.in_lane(x, y, .2) or ctx["hs"].intersects(Point(x, y).buffer(.4)): continue
            if pav.distance(Point(x, y)) > 1.0: continue
            d = (x - ax) ** 2 + (y - ay) ** 2
            if best is None or d < best[0]: best = (d, x, y)
        if best is None: continue
        _, x, y = best
        r = rng(round(x, 1), round(y, 1), "bench")
        road = min(roads.drivable(), key=lambda rr: roads.line(rr).distance(Point(x, y)))
        rp = nearest_points(roads.line(road), Point(x, y))[1].coords[0]
        rot = math.degrees(math.atan2(rp[1] - y, rp[0] - x))
        yield r.choice(["furniture/bench_iron", "furniture/bench", "furniture/bench_iron_flat"]), x, y, ground(x, y) + .13, rot + r.uniform(-6, 6), r.uniform(.95, 1.05)