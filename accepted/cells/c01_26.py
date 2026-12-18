"""c01_26 - West Mall forecourt, the metro/tram interchange at Царица Йоанна and the
small pavilions behind it.

What this adds on top of the generic modules:
  - concrete planters with hedges along the mall facade (the car stops at them,
    not in front of the glass)
  - a paved forecourt from the WEST MALL door (edge 6) out to the boulevard kerb
  - benches and bins around the metro entrances and tram stops that the data marks

(Happy Bar's terrace sits at x ~ -1370, past the cell edge in the next cell - not ours.)

Sizes in metres. Nothing in a traffic lane, nothing floating.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

MALL = "w1025184332"
PLANTER = (1.1, 1.1, 0.55)       # planter box: w, d, h


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    dz = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "path_unpaved": 0.02,
          "grass": 0.06, "yard": 0.06, "parking": 0.0, "playground": 0.06}
    return float(ground(x, y)) + dz.get(c or "", 0.0)




def build(cell, m, lod):
    if lod > 1:
        return
    box = cell_box(cell)
    sf = _sf(cell)
    b = D.by_id.get(MALL)
    if b is None:
        return
    r = rng(MALL, "forecourt")

    # ---- paved forecourt at the WEST MALL door (edge 6, to the boulevard) --
    e6 = b.edges[6]
    rd = e6.get("road_dist") or 20.0
    reach = min(rd - 3.0, 26.0)                # stop before the kerb
    if reach > 4:
        p, q = b.ring[6], b.ring[7]
        L = math.dist(p, q)
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx                       # outwards for a CCW ring
        quad = [(p[0] - dx * 2, p[1] - dy * 2), (q[0] + dx * 2, q[1] + dy * 2),
                (q[0] + dx * 2 + nx * reach, q[1] + dy * 2 + ny * reach),
                (p[0] - dx * 2 + nx * reach, p[1] - dy * 2 + ny * reach)]
        court = Polygon(quad)
        for k in ("building", "carriageway", "tram_bed", "water"):
            g = sf.get(k)
            if g is not None:
                court = court.difference(g)
        court = court.intersection(box)
        if not court.is_empty and getattr(court, "area", 0) > 4:
            m.drape("paving_slab", court, 0.13, 2.5)

    # ---- planters along the mall facade on the parking side ---------------
    pw, pd, ph = PLANTER
    for e in (0, 5):
        p, q = b.ring[e], b.ring[(e + 1) % len(b.ring)]
        L = math.dist(p, q)
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx                        # outwards for a CCW ring
        n = int(L // 9)
        for i in range(n):
            s = (i + 0.5) * L / n
            x = p[0] + dx * s + nx * 2.2
            y = p[1] + dy * s + ny * 2.2
            if not box.contains(Point(x, y)) or R.in_lane(x, y, 0.4):
                continue
            c = _cls(sf, x, y)
            if c in ("building", "carriageway", "tram_bed", "parking"):
                continue
            z = float(ground(x, y))
            ang = math.degrees(math.atan2(dy, dx))
            m.box("concrete", (x, y, z + ph / 2), (pw, pd, ph), ang, "#b7b3a8")
            if lod == 0:
                m.box("hedge", (x, y, z + ph + 0.28), (pw - 0.15, pd - 0.15, 0.6), ang, "#4c6b3c")


def place(cell):
    """benches and bins where people wait: metro canopies, tram stops, mall doors"""
    box = cell_box(cell)
    sf = _sf(cell)
    spots = []
    for p in D.points.get("subway_entrance", []):
        if p.get("cell") == cell and box.contains(Point(p["x"], p["y"])):
            spots.append((p["x"], p["y"], 4.0, 1))
    for p in D.points.get("tram_stop", []) + D.points.get("bus_stop", []):
        if p.get("cell") == cell and box.contains(Point(p["x"], p["y"])):
            spots.append((p["x"], p["y"], 3.0, 1))
    for x, y, d, n in spots:
        r = rng(x, y, "wait")
        for i in range(2):
            a = r.uniform(0, 360)
            bx, by = x + math.cos(math.radians(a)) * r.uniform(d * 0.5, d), y + math.sin(math.radians(a)) * r.uniform(d * 0.5, d)
            if not box.contains(Point(bx, by)) or R.in_lane(bx, by, 0.5):
                continue
            c = _cls(sf, bx, by)
            if c in ("building", "cut", "carriageway", "tram_bed", "water", "parking"):
                continue
            yield "furniture/bin_steel" if i else "furniture/bench_iron", bx, by, _z(sf, bx, by), r.uniform(0, 360), 1.0