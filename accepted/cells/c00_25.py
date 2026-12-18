"""c00_25 - the north edge of the Zapaden Park wood: two old warehouse halls, the
petrol station at the service road and the foot of the Юкатан path.

What this adds:
  - the petrol canopy the data implies (amenity=fuel): pale metal deck on two posts,
    two pump islands with pumps under it, a price pylon by the road
  - the paved apron from the station door to the road
  - a bench, a bin and an info board where the path meets the clearing
  - containers by the warehouse doors

Sizes in metres, heights from ground(x, y). Nothing in a traffic lane.
"""
import math
import shapely
import shapely.ops
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FUEL = "w26649889"
WH = ("w26673164", "w26672579")

CAN_W, CAN_D = 13.0, 6.4         # canopy deck: along, across
CAN_Z = 4.6                      # clear height under the deck
CAN_T = 0.55                     # deck thickness
POST = 0.42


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


def _canopy(m, cx, cy, ang, z, lod, r):
    """pale metal deck on two posts, two pump islands, all under it"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def F(u, v):
        return (cx + ca * u - sa * v, cy + sa * u + ca * v)

    deck = [F(-CAN_W / 2 - 0.4, -CAN_D / 2 - 0.4), F(CAN_W / 2 + 0.4, -CAN_D / 2 - 0.4),
            F(CAN_W / 2 + 0.4, CAN_D / 2 + 0.4), F(-CAN_W / 2 - 0.4, CAN_D / 2 + 0.4)]
    # posts
    for u in (-CAN_W / 4, CAN_W / 4):
        px, py = F(u, 0)
        m.box("concrete", (px, py, z + CAN_Z / 2), (POST, POST, CAN_Z), ang, "#a5a199")
    # deck with a deep fascia band around it
    m.prism("metal", deck, z + CAN_Z, z + CAN_Z + CAN_T, color="#c8cbcc", top_mat="roof_metal", top_color="#c3c7c8")
    for i in range(4):
        p, q = deck[i], deck[(i + 1) % 4]
        w = math.hypot(q[0] - p[0], q[1] - p[1])
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        m.box("metal", (mid[0], mid[1], z + CAN_Z + 0.06), (w + 0.12, 0.10, 0.62), a, "#aeb2b3", bottom=False)
    # two pump islands: low curb + two pumps each, pale body with a dark head and a muted band
    for u in (-CAN_W / 4, CAN_W / 4):
        ix, iy = F(u, 0)
        m.box("concrete", (ix, iy, z + 0.09), (3.6, 0.7, 0.18), ang, "#b0aca0")
        for k in (-0.8, 0.8):
            px, py = F(u + k, 0)
            m.box("plastic", (px, py, z + 0.18 + 0.75), (0.82, 0.52, 1.5), ang, "#d2cfc5")
            if lod == 0:
                m.box("plastic", (px, py, z + 0.18 + 1.12), (0.84, 0.54, 0.22), ang, r.choice(["#8a5240", "#4c5c6e", "#55654f"]))
                m.box("flat", (px, py, z + 0.18 + 1.56), (0.88, 0.58, 0.12), ang, "#565a5e")   # dark head + light hood
                m.box("flat", (px, py, z + 0.18 + 1.66), (0.9, 0.6, 0.08), ang, "#d8d5cb")
    # light strip under the deck
    if lod == 0:
        for u in (-CAN_W / 4, CAN_W / 4):
            lx, ly = F(u, 0)
            m.box("lamp", (lx, ly, z + CAN_Z - 0.02), (2.2, 0.14, 0.04), ang, "#e8e6da", bottom=False)


def build(cell, m, lod):
    box = cell_box(cell)
    sf = _sf(cell)
    r = rng(FUEL, "fuel")

    # ---- the station: canopy on the road side of the shop building --------
    b = D.by_id.get(FUEL)
    if b is not None and box.contains(Point(b.centre[0], b.centre[1])):
        poly = Polygon(b.ring)
        best = None
        for road in D.in_cell("roads", cell):
            if road["kind"] != "service" or len(road["pts"]) < 2:
                continue
            ln = LineString(road["pts"])
            q = shapely.ops.nearest_points(poly, ln)[1]
            if best is None or poly.distance(ln) < best[0]:
                best = (poly.distance(ln), q, ln, road.get("width", 4.0))
        if best is not None:
            d, q, ln, w = best
            loc = shapely.line_locate_point(ln, q)
            p2 = ln.interpolate(min(loc + 3, ln.length))
            p1 = ln.interpolate(max(loc - 3, 0))
            ang = math.degrees(math.atan2(p2.y - p1.y, p2.x - p1.x))
            nx, ny = math.sin(math.radians(ang)), -math.cos(math.radians(ang))
            # canopy: on the free side of the road line, ~5 m clear of the kerb
            cx = q.x + nx * (w / 2 + 3.6)
            cy = q.y + ny * (w / 2 + 3.6)
            if _cls(sf, cx, cy) not in ("building", "tram_bed", "water") and box.contains(Point(cx, cy)):
                _canopy(m, cx, cy, ang, float(ground(cx, cy)), lod, r)
                # paved apron from the shop door to the pumps
                door = shapely.ops.nearest_points(Point(cx, cy), poly)[1]
                apron = LineString([(door.x, door.y), (cx, cy)]).buffer(2.0, cap_style=2)
                for k in ("building", "carriageway", "tram_bed", "water"):
                    g = sf.get(k)
                    if g is not None:
                        apron = apron.difference(g)
                apron = apron.intersection(box)
                if not apron.is_empty and getattr(apron, "area", 0) > 2:
                    m.drape("paving_slab", apron, 0.13, 2.0)
                # price pylon at the road entry
                px, py = q.x - math.cos(math.radians(ang)) * (w / 2 + 1.6), q.y - math.sin(math.radians(ang)) * (w / 2 + 1.6)
                if box.contains(Point(px, py)) and _cls(sf, px, py) not in ("carriageway", "building", "tram_bed"):
                    z = float(ground(px, py))
                    m.box("metal", (px, py, z + 3.1), (0.24, 0.24, 6.2), ang, "#8e9194")
                    m.box("sign", (px, py, z + 5.3), (2.6, 0.18, 1.9), ang, "#e8e4d8")
                    if lod == 0:
                        m.box("flat", (px, py, z + 6.3), (2.64, 0.2, 0.26), ang, "#96503c")

    # ---- containers by the warehouse doors --------------------------------
    for bid in WH:
        wb = D.by_id.get(bid)
        if wb is None or not box.contains(Point(wb.centre[0], wb.centre[1])):
            continue
        rr = rng(bid, "yard")
        poly = Polygon(wb.ring)
        # doors face the longest free edge; stand containers a few metres out from it
        e = max((e for e in wb.edges if e["party"] < 0.5 and e["len"] > 8), key=lambda e: e["len"], default=None)
        if e is None:
            continue
        i = e["i"]
        p, q = wb.ring[i], wb.ring[(i + 1) % len(wb.ring)]
        L = math.dist(p, q)
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = -dy, dx                       # try both sides, keep the free one
        for s in (1, -1):
            x = (p[0] + q[0]) / 2 + nx * s * 4.0
            y = (p[1] + q[1]) / 2 + ny * s * 4.0
            if not box.contains(Point(x, y)) or R.in_lane(x, y, 0.5):
                continue
            c = _cls(sf, x, y)
            if c in ("building", "carriageway", "water", "tram_bed"):
                continue
            z = float(ground(x, y)) + 0.02
            ang = math.degrees(math.atan2(dy, dx))
            m.box("metal_dark", (x, y, z + 1.15), (6.1, 2.2, 2.3), ang, "#6f7a70")
            m.box("metal", (x, y, z + 2.34), (6.2, 2.3, 0.08), ang, "#7d8286")
            if rr.random() < 0.6:
                break


def place(cell):
    """the park foot: bench, bin, info board where the Юкатан path comes out"""
    box = cell_box(cell)
    sf = _sf(cell)
    path = None
    for road in D.in_cell("roads", cell):
        if road["kind"] == "path":
            path = LineString(road["pts"])
            break
    if path is None:
        return
    # the point of the path inside this cell that is closest to the service road
    svc = None
    for road in D.in_cell("roads", cell):
        if road["kind"] == "service" and len(road["pts"]) > 1:
            svc = LineString(road["pts"])
            break
    if svc is None:
        return
    q = shapely.ops.nearest_points(path, svc)[1]
    r = rng(1, "park")
    a = math.degrees(math.atan2(svc.bounds[1] - svc.bounds[3], svc.bounds[2] - svc.bounds[0]))
    for i, (nm, off) in enumerate((("furniture/bench_iron", 3.0), ("furniture/bin_steel", 1.6))):
        bx = q.x - 4 + i * 0.0
        by = q.y - 4 + i * 2.4
        bx += r.uniform(-0.5, 0.5); by += r.uniform(-0.5, 0.5)
        if not box.contains(Point(bx, by)) or R.in_lane(bx, by, 0.5):
            continue
        c = _cls(sf, bx, by)
        if c in ("building", "carriageway", "water", "tram_bed", "cut"):
            continue
        dz = {"pavement": 0.13, "path_paved": 0.13, "path_unpaved": 0.02}.get(c, 0.06)
        yield nm, bx, by, float(ground(bx, by)) + dz, a + 180 + r.uniform(-8, 8), 1.0
    ix, iy = q.x - 6.5, q.y - 6.5
    if box.contains(Point(ix, iy)) and not R.in_lane(ix, iy, 0.5):
        c = _cls(sf, ix, iy)
        if c not in ("building", "carriageway", "water"):
            yield "furniture/info_board", ix, iy, float(ground(ix, iy)) + 0.06, a, 1.0