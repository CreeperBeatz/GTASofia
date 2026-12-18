"""c33_-8: the university block on Prof. Dr Dimitar Dobrev, its yard and the
Student Park edge to the east. Worn paths people actually walk (parking -> park ->
park edge), benches and bins on them, bike racks at the institute doors."""
import math
import numpy as np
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

PARK_WALK = [(4824, -3178), (4850, -3182), (4880, -3175), (4910, -3160),
             (4935, -3140), (4955, -3115), (4975, -3090), (4985, -3060)]
PARK_BRANCH = [(4975, -3090), (4990, -3112), (4995, -3132)]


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


def _drape_path(m, S, pts, width=1.6, mat="gravel", extra=0.0):
    """A worn path: the line buffered, then laid 2.5 cm above whatever ground it
    crosses so it reads on top of yard, grass and pavement alike."""
    strip = LineString(pts).buffer(width / 2, cap_style=2, join_style=1)
    for k, g in S.items():
        if g is None or k in ("building", "carriageway", "water"):
            continue
        part = strip.intersection(g)
        for poly in getattr(part, "geoms", [part]):
            if poly.geom_type != "Polygon" or poly.area < 0.5:
                continue
            m.drape(mat, poly, DZ.get(k, 0.06) + 0.025 + extra, 2.0, color=TINT.get(mat))


def _doors(b):
    """The mapped entrance doors of the institute, as (x, y, outward normal)."""
    out = []
    for en in (b["entrances"] or []):
        e = b["edges"][en["edge"]]
        i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        t = (en.get("at") or 0.5 * e["len"]) / e["len"]
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, e["normal"]))
    return out


def _spots(cell):
    """Furniture: benches and bins stand on the worn park path, racks at the
    institute doors on the pavement."""
    S, cls, z = _site(cell)
    r = rng(cell, "spots")
    out = []
    ln = LineString(PARK_WALK)

    def frame(s):
        """Point on the walk plus its tangent angle and left normal."""
        p = ln.interpolate(s)
        a = ln.interpolate(min(s + 3, ln.length)); b = ln.interpolate(max(s - 3, 0))
        ang = math.degrees(math.atan2(a.y - b.y, a.x - b.x))
        return p, ang, (-math.sin(math.radians(ang)), math.cos(math.radians(ang)))

    for i in range(4):
        p, ang, (nx, ny) = frame(ln.length * (0.16 + 0.66 * i / 3))
        side = 1 if i % 2 else -1          # benches at the path edge, not on it
        out.append(("furniture/bench", p.x + nx * 1.5 * side, p.y + ny * 1.5 * side,
                    ang + r.uniform(-6, 6), r.uniform(0.92, 1.05)))
    for i, s in enumerate((0.08, 0.45, 0.82)):
        p, ang, (nx, ny) = frame(ln.length * s)
        side = 1 if i % 2 else -1
        out.append(("furniture/bin_steel", p.x + nx * 1.1 * side, p.y + ny * 1.1 * side,
                    r.uniform(0, 360), 1.0))
    # benches on the pavement strip between the block and the park, looking east
    for (x, y) in ((4869, -3100), (4869, -3080)):
        if cls(x, y) == "pavement":
            out.append(("furniture/bench", x, y, 0.0 + r.uniform(-5, 5), 1.0))
    # bike racks at the institute entrances
    b = D.by_id["r2264042"]
    for (x, y, nrm) in _doors(b)[:3]:
        x += nrm[0] * 2.4; y += nrm[1] * 2.4
        if cls(x, y) in ("yard", "pavement", "path_paved") and not R.in_lane(x, y):
            out.append(("furniture/bike_rack", x, y, math.degrees(math.atan2(nrm[1], nrm[0])), 1.0))
    return [(n_, x, y, z(x, y), rot, sc) for n_, x, y, rot, sc in out if not R.in_lane(x, y)]


def build(cell, m, lod):
    if lod > 1:
        return
    S, cls, z = _site(cell)
    # worn path: parking lot -> park -> park edge under the trees
    _drape_path(m, S, PARK_WALK, 1.7)
    # wishbone to the north-east, through the grass to the next gate
    _drape_path(m, S, PARK_BRANCH, 1.4, extra=0.05)
    # paved apron at the institute doors on the service side
    S = surfaces(cell)
    for (x, y, nrm) in _doors(D.by_id["r2264042"])[:2]:
        apron = LineString([(x, y), (x + nrm[0] * 4.0, y + nrm[1] * 4.0)]).buffer(2.2, cap_style=2)
        for k in ("yard", "pavement", "path_paved"):
            g = S.get(k)
            if g is None:
                continue
            for poly in getattr(apron.intersection(g), "geoms", [apron.intersection(g)]):
                if poly.geom_type == "Polygon" and poly.area > 0.5:
                    m.drape("paving", poly, DZ.get(k, 0.06) + 0.02, 2.0, color=TINT.get("paving"))


def place(cell):
    for n, x, y, z, rot, sc in _spots(cell):
        yield n, x, y, z, rot, sc