"""c06_15 — Razsadnik: the old village (lime-wash houses, 1923-1952) on the
south side and the new blocks (337В, 2010s) on the north, with the warehouse
halls between.

build(): the village yards get their back and side fences (the pavement-side
ones are already built by ground/barriers), clothes lines, soil beds; the
warehouse yard gets nothing decorative.
place(): bins and a container where the map has no points: warehouse door,
the doors of block 337В and of the shop row.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, cell_box, surfaces, roads, kit

# ---------------------------------------------------------------- helpers (copied, cells are standalone)
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}

PLASTER = ("#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#c6c0b0", "#d1c7b3", "#b8b0a1", "#cabfae")
WOOD = ("#98826a", "#8b765e", "#a18d73")
BRICK = ("#96604a", "#8a5642", "#9c6a52", "#7f5040")
CAP = "#b5b1a8"
METAL = "#7d8388"
CONCRETE = "#b2aea5"

HOUSES = ("w392868338", "w312242787", "w392869623", "w392869616", "w392869605",
          "w392869615", "w392869607", "w1162440328", "m21", "w1199747791", "w392869614")


def _cls(x, y, sf):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _spot(sf, x, y, want):
    if roads.in_lane(x, y, .25): return None
    c = _cls(x, y, sf)
    if c not in want: return None
    return x, y, float(ground(x, y)) + _DZ.get(c, 0.0)


def _connect(pts, allhp, box):
    """Reach each open end of a fence run towards the wall it belongs to, so it
    does not stand as a stub in the grass (max 2.7 m)."""
    out = [tuple(p) for p in pts]
    for idx in (0, -1):
        p, q = out[idx], out[1 if idx == 0 else -2]
        dx, dy = p[0] - q[0], p[1] - q[1]
        n = math.hypot(dx, dy) or 1.0
        dx, dy = dx / n, dy / n
        for t in np.arange(.3, 2.8, .3):
            x, y = p[0] + dx * t, p[1] + dy * t
            if not box.contains(Point(x, y)): break
            if allhp.distance(Point(x, y)) <= .25:
                (out.insert(0, (x, y)) if idx == 0 else out.append((x, y)))
                break
    return out


# ---------------------------------------------------------------- fences
def _run(m, P, kind, r):
    """One fence run from P[0] to P[1] (2D), standing on the terrain."""
    P = np.asarray(P, float)
    L = math.hypot(*(P[1] - P[0]))
    if L < 1.2: return
    ang = math.degrees(math.atan2(P[1, 1] - P[0, 1], P[1, 0] - P[0, 0]))
    if kind == "hedge":
        kit.hedge(m, P, ground(P[:, 0], P[:, 1]), 1.1, 0, r, half=.36)
        return
    h, w = {"wall": (1.0, .18), "wall_rail": (.85, .16), "plank": (1.5, .07),
            "brick": (1.2, .22), "bars": (1.55, .2)}[kind]
    col = {"wall": r.choice(PLASTER), "wall_rail": r.choice(PLASTER), "plank": r.choice(WOOD),
           "brick": r.choice(BRICK), "bars": None}[kind]
    n = max(1, int(round(L / 2.2)))
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        ax, ay = P[0] + (P[1] - P[0]) * t0
        bx, by = P[0] + (P[1] - P[0]) * t1
        mx, my = (ax + bx) / 2, (ay + by) / 2
        seg = L / n
        zm = float(ground(mx, my))
        if kind == "bars":
            m.box("concrete", (mx, my, zm + .13), (seg * .98, .2, .38), ang, color=CONCRETE, bottom=False)
            nb = max(2, int(round(seg / .55)))
            for j in range(nb):
                t = (j + .5) / nb
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                zp = float(ground(px, py))
                m.box("metal", (px, py, zp + .32 + (h - .32) / 2), (.05, .05, h - .32), ang,
                      color=METAL if r.random() > .15 else "#7d6b55", bottom=False)
            za, zb = float(ground(ax, ay)), float(ground(bx, by))
            m.tube("metal", [(ax, ay, za + h), (bx, by, zb + h)], .022, 4, color=METAL)
            continue
        mat = "brick" if kind == "brick" else "wood" if kind == "plank" else "plaster"
        cc = r.uniform(.86, 1.0)
        m.box(mat, (mx, my, zm + h / 2 - .06), (seg * .97, w, h), ang,
              color=tuple(min(1.0, v * cc) for v in _rgb(col)), bottom=False)
        if kind in ("wall", "brick"):
            m.box("plaster", (mx, my, zm + h + .01), (seg * .97, w + .12, .07), ang, color=CAP, bottom=False)
        if kind == "wall_rail":
            za, zb = float(ground(ax, ay)), float(ground(bx, by))
            m.tube("metal", [(ax, ay, za + h + .5), (bx, by, zb + h + .5)], .02, 4, color=METAL)
            m.tube("metal", [(ax, ay, za + h + .22), (bx, by, zb + h + .22)], .016, 4, color=METAL)
            for t in (.15, .5, .85):
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                zp = float(ground(px, py))
                m.box("metal", (px, py, zp + h + .25), (.05, .05, .5), ang, color=METAL, bottom=False)


_RGB = {}


def _rgb(h):
    v = _RGB.get(h)
    if v is None:
        v = _RGB[h] = tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return v


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-0.8)
    pave = sf.get("pavement")
    parts = [sf.get(k) for k in ("carriageway", "tram_bed", "parking")]
    drive = unary_union([g for g in parts if g is not None and not g.is_empty]) if any(g is not None and not g.is_empty for g in parts) else None
    mapped = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if str(l.get("kind", "")).startswith("barrier")]
    allhp = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    accepted = []
    recs = [D.by_id[i] for i in HOUSES if D.by_id.get(i) is not None]

    # --- back and side fences of the village plots
    for b in recs:
        r = rng(b.id, "yard")
        hp = Polygon(b["ring"])
        plot = hp.buffer(2.6).difference(allhp.buffer(.7)).intersection(box)
        if plot.is_empty: continue
        polys = [plot] if plot.geom_type == "Polygon" else list(plot.geoms)
        for pg in polys:
            if pg.area < 40 or pg.geom_type != "Polygon": continue
            ring = list(pg.exterior.coords)
            kinds = []
            for i in range(len(ring) - 1):
                a, c = ring[i], ring[i + 1]
                L = math.dist(a, c)
                kind = None
                if L >= 2.0:
                    mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
                    dx, dy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
                    nx, ny = dy, -dx
                    if pg.contains(Point(mx + nx * .3, my + ny * .3)): nx, ny = -nx, -ny
                    p = Point(mx, my)
                    if drive is not None and drive.distance(p) < 1.8: pass        # street side: barriers already fences it
                    elif pave is not None and pave.distance(p) < 2.6: pass        # ... and the pavement-side wall too
                    elif allhp.distance(p) < .8: pass
                    elif any(mp.distance(p) < 1.3 for mp in mapped): pass
                    elif any(ls.distance(p) < 1.2 for ls in accepted): pass
                    else: kind = r.choices(("wall", "brick", "bars", "plank", "wall_rail", "hedge"), (34, 22, 16, 10, 10, 8))[0]
                kinds.append(kind)
            # chain consecutive kept edges into one polyline; drop the leftovers
            start = None
            for i in range(len(kinds) + 1):
                if i < len(kinds) and kinds[i] and start is None: start = i
                if (i == len(kinds) or not kinds[i]) and start is not None:
                    end = i if (i < len(kinds) and kinds[i]) else i - 1
                    pts = [ring[j] for j in range(start, end + 2)]
                    L = sum(math.dist(pts[k], pts[k + 1]) for k in range(len(pts) - 1))
                    if L >= 4.0 and not any(ls.distance(Point(pts[0])) < 1.2 for ls in accepted):
                        kind = kinds[start]
                        pts = _connect(pts, allhp, box)
                        for k in range(len(pts) - 1): _run(m, (pts[k], pts[k + 1]), kind, r)
                        accepted.append(LineString(pts))
                    start = None

    # --- clothes lines in a few yards, behind the house away from the street
    for b in recs:
        r = rng(b.id, "clothes")
        if r.random() > .45 or drive is None: continue
        hp = Polygon(b["ring"]); c = hp.centroid
        _, q = nearest_points(c, drive)
        vx, vy = c.x - q.x, c.y - q.y
        d = math.hypot(vx, vy) or 1.0
        vx, vy = vx / d, vy / d
        for dist in (7.5, 6.0, 9.0):
            x, y = c.x + vx * dist, c.y + vy * dist
            if _cls(x, y, sf) not in ("yard", "grass") or roads.in_lane(x, y, .5): continue
            if allhp.distance(Point(x, y)) < 1.2: continue
            px, py = -vy, vx
            tops = []
            ok = True
            for s in (-2.6, 2.6):
                tx, ty = x + px * s, y + py * s
                if _cls(tx, ty, sf) not in ("yard", "grass") or roads.in_lane(tx, ty, .3): ok = False; break
                zg = float(ground(tx, ty))
                m.tube("metal", [(tx, ty, zg - .05), (tx, ty, zg + 1.85)], .035, 5, color="#8b8f92")
                tops.append((tx, ty, zg + 1.72))
            if not ok: break
            for hz in (0.0, -.18):
                m.tube("rail", [(tops[0][0], tops[0][1], tops[0][2] + hz),
                                (tops[1][0], tops[1][1], tops[1][2] + hz)], .007, 4, color="#c9c9c4")
            break

    # --- soil beds in front of a few houses (above the yard drape)
    for b in recs:
        r = rng(b.id, "beds")
        if r.random() > .65 or drive is None: continue
        hp = Polygon(b["ring"]); c = hp.centroid
        _, q = nearest_points(c, drive)
        vx, vy = q.x - c.x, q.y - c.y
        d = math.hypot(vx, vy) or 1.0
        vx, vy = vx / d, vy / d
        x, y = c.x + vx * min(d * .55, d - 2.6), c.y + vy * min(d * .55, d - 2.6)
        if _cls(x, y, sf) not in ("yard", "grass"): continue
        if roads.in_lane(x, y, .4) or allhp.distance(Point(x, y)) < 1.3: continue
        rad = r.uniform(1.1, 1.7)
        m.drape("soil", Point(x, y).buffer(rad, quad_segs=8), .09, 1.0)


# ---------------------------------------------------------------- place
def place(cell):
    sf = surfaces(cell)
    YARD = ("yard", "industrial", "grass", "bare")

    def add(name, s, rot=None, scale=1.0):
        if s is None: return
        r = rng(name, round(s[0]), round(s[1]))
        yield "furniture/" + name, s[0], s[1], s[2], rot if rot is not None else r.uniform(0, 360), scale

    # --- warehouse yard: container and bags where the lane leaves room
    for cx, cy in ((-544, 1482), (-543, 1481), (-545, 1484), (-542.5, 1483)):
        s = _spot(sf, cx, cy, YARD)
        if s is not None:
            yield from add("container", s)
            break
    yield from add("trashbag", _spot(sf, -543.4, 1484.6, YARD))
    for cx, cy in ((-546.3, 1481.9), (-545.5, 1485.5), (-542.2, 1482.2), (-544.5, 1485.8)):
        s = _spot(sf, cx, cy, YARD)
        if s is not None:
            yield from add("trashbag", s)
            break

    # --- block 337В: bench and bin at its street door (the mapped doors are
    #     on the far side of the cell border, in the next cell)
    b = D.by_id.get("w167325831")
    if b is not None:
        e = b.main_edge()
        ring = b["ring"]; a, c = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        nx, ny = e["normal"]
        rot = math.degrees(math.atan2(-ny, -nx))
        s = None
        for off in (2.0, 2.9, 3.8):
            s = _spot(sf, mx + nx * off - ny * 2.5, my + ny * off + nx * 2.5, ("pavement", "path_paved", "yard", "grass"))
            if s is not None: break
        yield from add("bench_iron", s, rot)
        s = None
        for off in (2.0, 2.9, 3.8):
            s = _spot(sf, mx + nx * off + ny * 2.5, my + ny * off - nx * 2.5, ("pavement", "path_paved", "yard", "grass"))
            if s is not None: break
        yield from add("bin_steel", s, rot)

    # --- shop row (Fitness / Persi): a bin by the door
    b = D.by_id.get("w392869613")
    if b is not None:
        e = b.main_edge()
        ring = b["ring"]; a, c = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        nx, ny = e["normal"]
        s = None
        for off in (1.8, 2.6, 3.5):
            s = _spot(sf, mx + nx * off, my + ny * off, ("pavement", "path_paved", "yard", "grass"))
            if s is not None: break
        yield from add("bin_steel", s, math.degrees(math.atan2(-ny, -nx)))

    # --- the two modern blocks: one bin each at the street door
    for bid in ("w167324477", "w392869609"):
        b = D.by_id.get(bid)
        if b is None: continue
        e = b.main_edge()
        ring = b["ring"]; a, c = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        nx, ny = e["normal"]
        s = None
        for off in (2.0, 2.8, 3.7):
            s = _spot(sf, mx + nx * off + ny * 2.0, my + ny * off - nx * 2.0, ("pavement", "path_paved", "yard", "grass"))
            if s is not None: break
        yield from add("bin_steel", s)