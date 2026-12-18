"""c08_04 — Borovo east: the 34. ОУ „Стою Шишков“ school with its big bare yard, blk 225/226,
the Родопски извор / Топли дол apartment rows and the ТП substation.

Adds: paved paths and flower beds in the school yard (the data has bare dirt only), the
courtyard paving around blk 225/226 connecting the staircase entrances, and a few extra
benches / bins / shrubs / bike racks.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, cell_box
from ks import roads

PAV_Z = 0.08          # over the yard patches (those reach 0.055 m)
DIRT_Z = 0.08
PAV_COL = "#b2aca1"
SOIL_COL = "#8a7355"

KEEP = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "playground",
        "parking", "water", "pitch", "steps", "cycleway", "tram_bed")


def _keep(sf):
    parts = [sf[k] for k in KEEP if sf.get(k) is not None and not sf[k].is_empty]
    return unary_union(parts) if parts else Point(1e9, 1e9)


def build(cell, m, lod):
    sf = surfaces(cell)
    keep = _keep(sf)
    bx = cell_box(cell).buffer(2.0)
    r = rng(cell, "cells")
    step = 8 if lod == 0 else 16
    ground_area = unary_union([sf[k] for k in ("yard", "grass", "wood", "bare") if sf.get(k) is not None and not sf[k].is_empty])

    # ============================================================ 34. ОУ „Стою Шишков“
    school = next((Polygon(a["ring"], a["holes"]) for a in D.areas if a["id"] == "w363475466"), None)
    sch = [b for b in D.in_cell("buildings", cell) if b["kind"] == "school"]
    if school is not None and sch:
        zone = school.buffer(14.0).intersection(bx)
        paths = []
        # aprons around both school wings
        for b in sch:
            paths.append(b.poly().buffer(1.6, join_style=2))
        # main walk from the gate at the north (guard house / fence opening) to both wings
        gate = Point(-166, -640)
        spine = LineString([(-172, -700), (-178, -716), (-186, -730), (-190, -745)])
        paths.append(spine.buffer(1.6, join_style=2))
        paths.append(LineString([gate, (-172, -700)]).buffer(1.4, join_style=2))
        # cross walk between the two wings and to the east edge of the yard
        c1 = sch[0].poly().centroid
        c2 = sch[1].poly().centroid if len(sch) > 1 else c1
        paths.append(LineString([c1, c2]).buffer(1.3, join_style=2))
        walk = unary_union(paths).intersection(zone).difference(keep)
        walk = walk.difference(unary_union([b.poly() for b in sch]))
        if not walk.is_empty:
            m.drape("paving", walk, PAV_Z, step, PAV_COL)
            for b in sch:
                m.cover(b["id"])
            m.cover("w363475466")
        # flower beds along the street faces of both wings
        beds = []
        for b in sch:
            bp = b.poly()
            x0, y0, x1, y1 = bp.bounds
            for sx, sy in (((x0 + x1) / 2, y0 - 2.6), ((x0 + x1) / 2, y1 + 2.6),
                           (x0 - 2.6, (y0 + y1) / 2), (x1 + 2.6, (y0 + y1) / 2)):
                for t in (-0.3, 0.0, 0.3):
                    if abs(sx - (x0 + x1) / 2) > 0.1:
                        cx, cy = sx, (y0 + y1) / 2 + t * (y1 - y0)
                    else:
                        cx, cy = (x0 + x1) / 2 + t * (x1 - x0), sy
                    bed = Point(cx, cy).buffer(1.6).difference(keep).intersection(zone)
                    if not bed.is_empty and bed.area > 2:
                        beds.append(bed)
        if beds:
            m.drape("soil", unary_union(beds), DIRT_Z, step, SOIL_COL)

    # ============================================================ blk 225 / 226 courtyards
    for bid in ("w166218555", "w166218564"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        skirt = b.poly().buffer(1.5, join_style=2).difference(b.poly().buffer(-0.2))
        paths = skirt.intersection(ground_area).difference(keep).intersection(bx)
        if not paths.is_empty:
            m.drape("paving", paths, PAV_Z, step, PAV_COL)
            m.cover(bid)

    # ============================================================ Родопски извор forecourts
    row = [b for b in D.in_cell("buildings", cell)
           if (b.get("addr") or "").startswith(("Родопски извор", "Топли дол"))]
    for b in row:
        skirt = b.poly().buffer(1.1, join_style=2).difference(b.poly().buffer(-0.2))
        fore = skirt.intersection(ground_area).difference(keep).intersection(bx)
        if not fore.is_empty and fore.area > 8:
            m.drape("paving", fore, PAV_Z, step, "#b6b0a5")
            m.cover(b["id"])


def place(cell):
    r = rng(cell, "extra")
    hs = unary_union([b.poly().buffer(-0.3) for b in D.buildings])

    def ok(x, y):
        return not roads.in_lane(x, y, 0.4) and not hs.contains(Point(x, y))

    # school: benches + bins by the main walk, shrubs in the beds
    for x, y, rot in ((-181, -722, 250), (-188, -742, 250), (-172, -706, 160)):
        if ok(x, y):
            yield "furniture/bench_flat", x, y, ground(x, y) + 0.07, rot + r.uniform(-6, 6), 1.0
    for x, y in ((-176, -712), (-194, -752)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, ground(x, y) + 0.07, r.uniform(0, 360), 1.0
    for i in range(8):
        x = -216 + i * 8 + r.uniform(-1, 1)
        y = -806 + r.uniform(-1, 1)
        if ok(x, y):
            yield "trees/shrub", x, y, ground(x, y) + 0.07, r.uniform(0, 360), r.uniform(0.8, 1.4)
    for i in range(2):
        x, y = -169 + i * 5, -636 + r.uniform(-2, 2)
        if ok(x, y):
            yield "furniture/bike_rack", x, y, ground(x, y) + 0.13, r.uniform(0, 180), 1.0
    # blk 225 courtyard: benches and a bin on the new paving
    for x, y, rot in ((-120, -640, 20), (-90, -630, 200), (-70, -650, 110)):
        if ok(x, y):
            yield "furniture/bench_flat", x, y, ground(x, y) + 0.07, rot + r.uniform(-6, 6), 1.0
    if ok(-105, -635):
        yield "furniture/bin_steel", -105, -635, ground(-105, -635) + 0.07, 40.0, 1.0