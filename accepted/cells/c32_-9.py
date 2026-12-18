"""c32_-9: the garage and warehouse rows between Prof. Atanas Ishirkov and
Acad. Stefan Mladenov, plus blk. 20 tower and the two shop-fronted blocks.
Worn dirt aprons where the garage doors meet the alley, a shelter at the mapped
bus stop (none is there now), benches and racks in front of the mapped shop
doors and seats in the yard of blk. 20."""
import math

from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces
from ks import roads as R

TINT = {"gravel": "#a4977f", "paving": "#b6afa2", "paving_slab": "#b6afa2",
        "soil": "#9b8a72", "grass": "#7d8a55"}

DZ = {"carriageway": 0.0, "parking": 0.0, "markings": 0.015, "tram_bed": 0.0,
      "pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "gravel": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
      "bare": 0.0, "industrial": 0.0, "water": -0.6}
ORDER = ["building", "carriageway", "tram_bed", "water", "steps", "cycleway", "pavement",
         "path_paved", "gravel", "parking", "pitch", "playground", "flowerbed",
         "wood", "grass", "bare", "industrial", "yard"]

STOP = (4687.22, -3345.18)          # bus stop "Студентски град", no shelter mapped
ROWS = ("w170132170", "w170132168", "w170132176", "w170132169", "w66479458",
        "w170132163", "w170132166", "w170132160", "w170132175")


def _site(cell):
    S = surfaces(cell)

    def cls(x, y):
        p = Point(x, y)
        for k in ORDER:
            g = S.get(k)
            if g is not None and g.contains(p):
                return k
        return "yard"

    def z(x, y):
        return ground(x, y) + DZ.get(cls(x, y), 0.06)

    return S, cls, z


def _drape(m, S, strip, mat, dz, step=2.0):
    """lay a strip 2.5 cm above whatever ground it crosses (yards, grass, asphalt)"""
    for k, g in S.items():
        if g is None or k in ("building", "water"):
            continue
        for poly in getattr(strip.intersection(g), "geoms", [strip.intersection(g)]):
            if poly.geom_type == "Polygon" and poly.area > 0.4:
                m.drape(mat, poly, DZ.get(k, 0.06) + dz, step, color=TINT.get(mat))


def _edge_pt(b, e, t=0.5):
    i = e["i"]
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    a = (e.get("at") or t * e["len"]) / e["len"]
    return p[0] + (q[0] - p[0]) * a, p[1] + (q[1] - p[1]) * a


def _spots(cell):
    S, cls, z = _site(cell)
    r = rng(cell, "spots")
    out = []
    # shelter and a rack at the mapped bus stop, on the pavement side of the road
    # (the road runs NW-SE here, so the pavement is to the SW of the stop point)
    x, y = STOP
    ux, uy = -0.5547, -0.8320
    for t in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0):
        xx, yy = x + ux * t, y + uy * t
        if cls(xx, yy) in ("pavement", "path_paved") and not R.in_lane(xx, yy):
            out.append(("furniture/shelter", xx, yy, 71.6, 1.0))
            out.append(("furniture/bike_rack", xx - 0.316 * 2.4, yy - 0.949 * 2.4, 71.6, 1.0))
            break
    # seats and a bin in the yard beside blk. 20
    for (x, y, nm) in ((4662, -3250, "furniture/bench"), (4666, -3243, "furniture/bench"), (4660, -3246, "furniture/bin_steel")):
        if cls(x, y) in ("yard", "grass", "pavement") and not R.in_lane(x, y):
            out.append((nm, x, y, 200.0 + r.uniform(-8, 8), r.uniform(0.92, 1.0)))
    # benches and racks in front of the mapped shop doors
    for bid in ("w461976716", "w220310062"):
        b = D.by_id[bid]
        seen = 0
        for p in b["pois"]:
            e = next((e for e in b["edges"] if e["i"] == p["edge"]), None)
            if e is None or seen >= 2:
                continue
            x, y = _edge_pt(b, e, 0.5)
            x += e["normal"][0] * 3.0; y += e["normal"][1] * 3.0
            if cls(x, y) not in ("pavement", "path_paved", "yard") or R.in_lane(x, y):
                continue
            seen += 1
            ang = math.degrees(math.atan2(e["normal"][1], e["normal"][0]))
            out.append(("furniture/bike_rack", x, y, ang, 1.0))
            out.append(("furniture/bench", x + 1.8, y + 1.8, ang, 1.0))
    return [(n, x, y, z(x, y), rot, sc) for n, x, y, rot, sc in out if not R.in_lane(x, y)]


def build(cell, m, lod):
    if lod > 1:
        return
    S, cls, z = _site(cell)
    r = rng(cell, "aprons")
    # worn dirt aprons where the garage doors meet the alley, and where cars turn
    for bid in ROWS:
        b = D.by_id[bid]
        es = [e for e in b["edges"] if e["party"] < .5 and e["len"] > 10]
        if not es:
            continue
        e = max(es, key=lambda e: e["len"])
        x, y = _edge_pt(b, e, 0.5)
        nx, ny = e["normal"][0], e["normal"][1]
        tx, ty = ny, -nx                      # along the facade
        half = min(e["len"] * .35, 6.0)
        cx, cy = x + nx * 2.6, y + ny * 2.6
        strip = LineString([(cx - tx * half, cy - ty * half), (cx + tx * half, cy + ty * half)])
        _drape(m, S, strip.buffer(1.6, cap_style=2), "gravel", 0.02 + r.uniform(0, .01))
    # paved apron and worn patch around the bus stop
    _drape(m, S, LineString([(STOP[0] - 2.4, STOP[1] - 3.6), (STOP[0], STOP[1])]).buffer(1.6, cap_style=2),
           "paving", 0.02)
    # yard path along the service front of blk. 20 and the modern block
    _drape(m, S, LineString([(4662, -3262), (4666, -3252), (4670, -3242), (4674, -3232)]).buffer(.9, cap_style=2),
           "gravel", 0.025)


def place(cell):
    for n, x, y, z, rot, sc in _spots(cell):
        yield n, x, y, z, rot, sc