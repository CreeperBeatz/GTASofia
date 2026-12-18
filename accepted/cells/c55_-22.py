"""c55_-22 - Gorublyane South self-build quarter: streets and courtyards.

Dense 1-2 floor houses of the 1960s-2000s on narrow streets (Борис Рангелов, Витоша,
Детелина, Васил Пешев), rows of concrete garages, small rental blocks. What the generic
modules leave empty here is the ground level of a self-build neighbourhood:

* worn earth paths from every front door to the street it belongs to (the yard module
  paints the mottle, but nobody walks on a mottle - people walk on lines),
* gravel aprons in front of the garage rows, where cars turn into the gates,
* clothes lines (перци) in the side yards, posts + wire + a few cloths,
* a bench or two under the big street trees.

Nothing is mapped as a path here, so every line is guessed from the building edges and
the street centre lines, kept off the carriageway and out of the houses.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

UT = {"garage", "garages", "carport", "shed", "warehouse", "industrial", "hangar", "roof",
      "guardhouse", "construction", "greenhouse", "static_caravan", "toilets", "parking",
      "abandoned", "annexe", "service"}          # "yes" stays out: most of those are houses

PATH_DZ = 0.11          # above the terrain: over the 6 cm yard grass, under the 20 cm check line
GRAVEL_DZ = 0.10
W_PATH = (0.8, 1.4)     # width of a worn path, m


def _roads_near(cell):
    """Drivable street centre lines within 60 m of the cell, as (LineString, width, name)."""
    x0, y0, x1, y1 = cell_box(cell).bounds
    near = sbox(x0 - 60, y0 - 60, x1 + 60, y1 + 60)
    out = []
    for r in R.drivable():
        g = LineString([p[:2] for p in r["pts"]])
        if g.intersects(near):
            out.append((g, r["width"], (r.get("tags") or {}).get("name")))
    return out


def _strip(m, mat, line, w, dz, step, color=None):
    """A worn path: the line buffered to a strip, draped on the ground."""
    g = line.buffer(w / 2, cap_style=2, join_style=1)
    m.drape(mat, g, dz, step, color)


def _free_of_buildings(m, polys, g, min_area=1.5):
    """True when the strip only grazes houses (< min_area m2 inside one)."""
    for p in polys:
        if g.within(p.buffer(-0.3)):
            return False
        try:
            if g.intersection(p.buffer(-0.3)).area > min_area:
                return False
        except shapely.errors.GEOSException:
            continue
    return True


def build(cell, m, lod):
    x0, y0, x1, y1 = cell_box(cell).bounds
    clip = sbox(x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5)
    roads = _roads_near(cell)
    bs = D.in_cell("buildings", cell)
    # house polygons near the cell, for the "not through a house" test
    hs = [b.poly() for b in D.buildings
          if shapely.box(x0 - 30, y0 - 30, x1 + 30, y1 + 30).intersects(b.poly())]

    named = {"Борис Рангелов", "Витоша", "Детелина", "Васил Пешев", "Прогледец", "Люляк"}

    for b in bs:
        kind = (b.get("kind") or "").lower()
        r = rng(b["id"], "cell")
        edges = [e for e in b.get("edges") or [] if e.get("road") and e.get("road_dist") is not None]
        if not edges:
            continue
        e = min(edges, key=lambda e: e["road_dist"])
        if e["party"] > 0.5 or e["road_dist"] > 26:
            continue
        ring = b["ring"]
        i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        mid = (p + q) / 2
        n = np.asarray(e["normal"], float)
        # nearest point on the street it belongs to
        best = None
        for g, w, name in roads:
            if name != e["road"]:
                continue
            k = g.project(Point(mid))
            pt = np.asarray(g.interpolate(k).coords[0], float)
            d = float(np.hypot(*(pt - mid)))
            if best is None or d < best[0]:
                best = (d, pt, w, g, name)
        if best is None:
            continue
        _d, pt, w, g, name = best
        u = (mid - pt)
        u = u / (np.hypot(*u) or 1)
        start = mid + n * 1.1
        end = pt + u * (w / 2 + 0.25)
        if np.hypot(*(end - start)) < 1.5:
            continue
        # a worn path is never straight: one or two bends
        lat = np.array([-u[1], u[0]])
        pts = [start]
        for t in (0.35, 0.7):
            pts.append(start + (end - start) * t + lat * r.uniform(-1.6, 1.6))
        pts.append(end)
        line = LineString([tuple(p) for p in pts])
        wpick = r.uniform(*W_PATH)
        strip = line.buffer(wpick / 2, cap_style=2, join_style=1).intersection(clip)
        if strip.is_empty or strip.area < 2:
            continue

        if kind in UT:
            continue        # garages get their apron below; sheds and yards stay open

        main = lod == 0 or (name in named and e["road_dist"] < 15)
        if not main:
            continue
        if not _free_of_buildings(m, hs, strip):
            continue
        tint = r.choice(("#d6d0c2", "#ccc6b8", "#ded8ca", "#c6bfae"))
        _strip(m, "gravel", line, wpick, PATH_DZ, 2 if lod == 0 else 8, tint)

    # ---- gravel aprons in front of the garage rows, where the gates meet the street
    for b in bs:
        if (b.get("kind") or "").lower() not in ("garage", "garages"):
            continue
        r = rng(b["id"], "apron")
        edges = [e for e in b.get("edges") or [] if e.get("road") and e.get("road_dist") is not None]
        if not edges:
            continue
        e = min(edges, key=lambda e: e["road_dist"])
        if e["party"] > 0.5 or e["road_dist"] > 16 or e["len"] < 3:
            continue
        ring = b["ring"]; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        mid = (p + q) / 2; n = np.asarray(e["normal"], float)
        best = None
        for g, w, name in roads:
            if name != e["road"]:
                continue
            k = g.project(Point(mid))
            pt = np.asarray(g.interpolate(k).coords[0], float)
            d = float(np.hypot(*(pt - mid)))
            if best is None or d < best[0]:
                best = (d, pt, w)
        if best is None:
            continue
        _d, pt, w = best
        u = (mid - pt); u = u / (np.hypot(*u) or 1)
        start = mid + n * 0.4
        end = pt + u * (w / 2 + 0.2)
        line = LineString([tuple(start), tuple(end)])
        strip = line.buffer(min(e["len"], 7.0) / 2, cap_style=2, join_style=1).intersection(clip)
        if strip.is_empty or strip.area < 3:
            continue
        if not _free_of_buildings(m, hs, strip, 3.0):
            continue
        _strip(m, "gravel", line, min(e["len"], 7.0), GRAVEL_DZ, 2 if lod == 0 else 8,
               r.choice(("#c8c4ba", "#bcb8ae", "#d0ccc2")))

    if lod:
        return        # clothes lines and posts only up close

    # ---- clothes lines in the side yards of a share of the houses
    houses = [b for b in bs if (b.get("kind") or "").lower() not in UT
              and (b.get("levels") or 1) >= 1 and b["area"] > 60]
    r0 = rng(cell, "perci")
    n_pl = max(4, int(len(houses) * 0.16))
    pick = r0.sample(houses, min(n_pl, len(houses)))
    for b in pick:
        r = rng(b["id"], "perci")
        cand = [e for e in b.get("edges") or []
                if e["party"] < 0.5 and not e.get("road") and e["len"] > 5]
        if not cand:
            continue
        e = r.choice(cand)
        ring = b["ring"]; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        mid = (p + q) / 2; n = np.asarray(e["normal"], float)
        d = (q - p) / (np.hypot(*(q - p)) or 1)
        for off in (2.6, 4.2):
            c = mid + n * off
            if not (x0 + 1 < c[0] < x1 - 1 and y0 + 1 < c[1] < y1 - 1):
                continue
            if R.in_lane(c[0], c[1], 0.6):
                continue
            if any(shapely.contains(p_, Point(c)) for p_ in hs):
                continue
            a = c - d * 1.7; bpt = c + d * 1.7
            if any(R.in_lane(pt_[0], pt_[1], 0.6) for pt_ in (a, bpt)):
                continue
            if any(any(shapely.contains(p_, Point(t)) for t in (a, bpt)) for p_ in hs):
                continue
            za, zb = ground(*a), ground(*bpt)
            if max(za, zb) - min(za, zb) > 0.8:
                continue
            ang = math.degrees(math.atan2(d[1], d[0]))
            wood = r.choice(("#8a7a68", "#7c6c5a", "#9a8a74"))
            for pt_, z0 in ((a, za), (bpt, zb)):
                m.box("wood", (pt_[0], pt_[1], z0 + 0.95), (0.09, 0.09, 1.9), ang, wood)
            m.tube("metal_dark", [(a[0], a[1], za + 1.82), (bpt[0], bpt[1], zb + 1.82)], 0.008, 4, "#6b675e")
            # a few cloths on the line
            for t in r.sample([0.2, 0.4, 0.6, 0.8], r.randint(2, 4)):
                cp = a + (bpt - a) * t
                zt = za + (zb - za) * t + 1.78
                cw, ch = r.uniform(0.6, 0.95), r.uniform(0.7, 1.1)
                col = r.choice(("#b9c4cc", "#c9c2b2", "#a8b0a0", "#c4b7a6", "#8fa0b0", "#d0c8b8"))
                m.box("fabric", (cp[0], cp[1], zt - ch / 2), (cw, 0.03, ch), ang, col)
            break


# ---------------------------------------------------------------- props
def place(cell):
    x0, y0, x1, y1 = cell_box(cell).bounds
    roads = _roads_near(cell)
    hs = [b.poly() for b in D.buildings
          if shapely.box(x0 - 30, y0 - 30, x1 + 30, y1 + 30).intersects(b.poly())]
    S = surfaces(cell)
    yards = [g for g in (S.get("yard"), S.get("building")) if g is not None and not g.is_empty]
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell and p.get("crown", 0) >= 10]
    trees.sort(key=lambda p: (round(p["x"] / 50), round(p["y"] / 50)))
    out = 0
    for p in trees:
        if out >= 8:
            break
        x, y = p["x"], p["y"]
        if any(g.contains(Point(x, y)) for g in yards):
            continue                      # tree stands in a private yard, not by the street
        best = None
        for g, w, name in roads:
            k = g.project(Point(x, y))
            pt = np.asarray(g.interpolate(k).coords[0], float)
            d = float(np.hypot(pt[0] - x, pt[1] - y))
            if d < 14 and (best is None or d < best[0]):
                best = (d, pt)
        if best is None:
            continue
        d, pt = best
        if d < 4.5:
            continue                      # trunk already in the carriageway's grip
        u = np.array([pt[0] - x, pt[1] - y]); u = u / (np.hypot(*u) or 1)
        bx, by = x + u[0] * 1.6, y + u[1] * 1.6
        if R.in_lane(bx, by, 0.5) or any(g.contains(Point(bx, by)) for g in yards):
            continue
        if not (x0 + 1 < bx < x1 - 1 and y0 + 1 < by < y1 - 1):
            continue
        rot = math.degrees(math.atan2(-u[1], -u[0]))     # bench faces the street
        yield "furniture/bench", bx, by, ground(bx, by) + 0.06, rot, 1.0
        out += 1