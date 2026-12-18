"""c53_08: the П. Михайлов и Ко ООД industrial yard (three warehouses + one office) on the
eastern fringe: service roads loop between the halls, the yard is worn dirt and gravel, not
lawn. What this file adds on top of the ground modules: worn soil paths and door aprons from
the service roads to every hall, a transformer kiosk (ТП) on a gravel pad, oil drums and
pallets by the doors, a company-name board at the yard entrance, bollards and a couple of
parked vans / cars. The rail-free east strip stays grass until the Tangenta."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from signs import sign_uv

DZ_PATH = .09          # worn gravel over whatever ground module laid: > 2 cm clear of it
DZ_PAD = .09
PATH_COL = "#c7c0b2"   # worn, dusty gravel; the soil texture turns any mid tint orange
GRAV_COL = "#c2bdb2"
RUST = ("#8a5f43", "#77685a", "#6f7a70", "#94897b", "#7d5a40", "#8d8578")
WOOD = "#6b5a44"

KIOSK = (8894.0, 26.0)          # ТП on the grass strip east of w339447589
SIGN = (8836.0, 24.5)           # company board at the yard entrance, facing the road


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _drums(m, x, y, n, r, col, dx=1.0, dy=0.0, h=.92):
    """A row of oil drums lying along (dx, dy)."""
    for k in range(n):
        ox, oy = x + k * .68 * dx, y + k * .68 * dy
        g = float(ground(ox, oy))
        ring = [(ox + r * math.cos(i * math.pi / 4 + .3), oy + r * math.sin(i * math.pi / 4 + .3)) for i in range(8)]
        m.prism("metal", ring, g - .04, g + h, [], color=col, top=True, top_color="#5d5348")


def _lane(cell):
    """The traffic lane the checker keeps clear: buffer of every drivable road centreline."""
    cb = cell_box(cell).buffer(30)
    ls = []
    for r2 in R.drivable():
        if r2.get("tunnel") or r2.get("bridge"): continue
        ln = LineString([p[:2] for p in r2["pts"]])
        if not ln.intersects(cb): continue
        ls.append(ln.buffer(r2["width"] / 2 - .1, cap_style=2))
    return shapely.union_all(ls) if ls else None


def _pallet(m, x, y, rot, lod):
    g = float(ground(x, y))
    m.box("wood", (x, y, g + .07), (1.2, .8, .14), rot, WOOD)
    if lod == 0: m.box("wood", (x + .1, y, g + .38), (.8, .6, .5), rot, "#9a8468")


def build(cell, m, lod):
    r = rng(cell, "yard")
    cb = cell_box(cell)
    sf = surfaces(cell)
    road_sf = sf.get("carriageway")
    driv = [(LineString([p[:2] for p in r2["pts"]]), r2) for r2 in R.drivable()]

    # ---- worn soil: door aprons on every road-facing side + connectors to the service road
    for b in D.in_cell("buildings", cell):
        rr = _ccw(b["ring"])
        for e in b.get("edges") or []:
            if e.get("party", 0) > .5 or not e.get("road") or e.get("road_dist", 99) < 3.0: continue
            depth = min(4.5, e["road_dist"] - 2.2)
            if depth < 1.6: continue
            p, q = rr[e["i"]], rr[(e["i"] + 1) % len(rr)]
            nx, ny = e["normal"]
            ap = Polygon([p, q, (q[0] + nx * depth, q[1] + ny * depth), (p[0] + nx * depth, p[1] + ny * depth)])
            if road_sf is not None: ap = ap.difference(road_sf.buffer(.4))
            ap = ap.intersection(cb.buffer(1.8))
            if ap.is_empty or ap.area < 4: continue
            m.drape("gravel", ap, DZ_PATH, 2, PATH_COL)
            mid = ap.centroid
            line = min(driv, key=lambda t: t[0].distance(mid))[0]
            conn = LineString([tuple(mid.coords)[0], tuple(line.interpolate(line.project(mid)).coords)[0]])
            cg = conn.buffer(1.3).difference(road_sf.buffer(.2) if road_sf is not None else Polygon())
            if not cg.is_empty: m.drape("gravel", cg, DZ_PATH, 2, PATH_COL)

    # ---- transformer kiosk on a gravel pad
    gx, gy = KIOSK
    g = float(ground(gx, gy))
    pad = SBox(gx - 1.7, gy - 1.3, gx + 1.7, gy + 1.3)
    m.drape("gravel", pad, DZ_PAD, 2, GRAV_COL)
    m.box("metal_dark", (gx, gy, g + DZ_PAD + 1.15), (1.5, 1.2, 2.3), 0, "#78827a")
    m.box("metal", (gx, gy, g + DZ_PAD + 2.34), (1.7, 1.4, .1), 0, "#8f9498")
    m.box("metal_dark", (gx + .76, gy, g + DZ_PAD + 1.0), (.04, .5, .8), 0, "#5d6b60")

    # ---- oil drums and pallets by the hall walls, kept clear of the traffic lane:
    #      road-facing wall first (that is where the doors are), the quiet yard side as fallback
    lane = _lane(cell)
    cbm = cell_box(cell).buffer(1.2)               # keep every object inside the cell (limit is +2 m)
    clear = lambda x, y, d: (lane is None or lane.distance(Point(x, y)) >= d) and cbm.contains(Point(x, y))
    for bid, u0 in (("w339447589", .35), ("w339447590", .5), ("w339447585", .6)):
        b = D.by_id[bid]
        rr = _ccw(b["ring"])
        road_edges = [e for e in b["edges"] if e.get("road") and e.get("party", 0) < .5]
        if not road_edges: continue
        best = min(road_edges, key=lambda e: e.get("road_dist", 99))
        col = r.choice(RUST); ndrum = 2 + r.randrange(2)
        cands = sorted(road_edges, key=lambda e: -e.get("road_dist", 0))
        cands += [e for e in b["edges"] if e.get("party", 0) < .5 and not e.get("road")]
        placed = False
        for e in cands:
            p, q = rr[e["i"]], rr[(e["i"] + 1) % len(rr)]
            nx, ny = e["normal"]
            L = math.hypot(q[0] - p[0], q[1] - p[1]); ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            offs = (min(1.3, e.get("road_dist", 99) - 2.6), 1.1, .9, .7, .55, .42) if e is best else (1.3,)
            for off in offs:
                if off < .4: continue
                for u in (u0, u0 - 1.3 / L, u0 + 1.3 / L, u0 - 2.6 / L, u0 + 2.6 / L):
                    u = min(max(u, .08), .92)
                    x, y = p[0] + (q[0] - p[0]) * u + nx * off, p[1] + (q[1] - p[1]) * u + ny * off
                    if not all(clear(x + k * .68 * ux, y + k * .68 * uy, .55) for k in range(ndrum)): continue
                    _drums(m, x, y, ndrum, .3, col, ux, uy)
                    if lod == 0:                       # the pallet lies along the wall, behind the drums
                        px, py = x - ux * 1.6, y - uy * 1.6
                        if clear(px, py, .9): _pallet(m, px, py, math.degrees(math.atan2(uy, ux)), lod)
                    placed = True; break
                if placed: break
            if placed: break

    # ---- company board at the entrance: two posts + a fascia panel with the atlas sign,
    #      face turned at the driver coming in on the yard road (west-south-west)
    sx, sy = SIGN
    g = float(ground(sx, sy))
    uv = sign_uv("П. Михайлов и Ко ООД")
    nx, ny = -.96, .28              # face normal, towards oncoming traffic
    tx, ty = -.28, -.96             # viewer's right on that face
    for s in (-1.3, 1.3):
        m.box("metal_dark", (sx + tx * s - nx * .12, sy + ty * s - ny * .12, g + .8), (.12, .12, 1.6), 0, "#4a4d50")
    m.quad("sign", (sx - tx * 1.6 + nx * .02, sy - ty * 1.6 + ny * .02, g + 1.5),
           (sx + tx * 1.6 + nx * .02, sy + ty * 1.6 + ny * .02, g + 1.5),
           (sx + tx * 1.6 + nx * .02, sy + ty * 1.6 + ny * .02, g + 2.3),
           (sx - tx * 1.6 + nx * .02, sy - ty * 1.6 + ny * .02, g + 2.3), None, uv)
    m.box("metal_dark", (sx - nx * .16, sy - ny * .16, g + 2.36), (3.3, .1, .08),
          math.degrees(math.atan2(ty, tx)), "#4a4d50")


def place(cell):
    g = lambda x, y: float(ground(x, y))
    # bollards guarding the ТП kiosk
    for x, y in ((8892.4, 24.6), (8895.6, 24.6), (8892.4, 27.4), (8895.6, 27.4)):
        yield "furniture/bollard", x, y, g(x, y), 0, 1.0
    # parking row by the office: along the yard road, clear of the halls and of the lane
    for x, y in ((8888.0, 112.0), (8890.0, 110.0), (8892.0, 108.0)):
        yield "furniture/bollard", x, y, g(x, y), 0, 1.0
    yield "furniture/container_green", 8912.0, 66.0, g(8912, 66), 20, 1.0
    yield "furniture/container", 8830.0, 64.0, g(8830, 64), 105, 1.0
    yield "vehicles/ducato", 8909.0, 60.0, g(8909, 60), 0, 1.0
    yield "vehicles/hatch", 8909.5, 66.5, g(8909.5, 66.5), 0, 1.0
    yield "vehicles/hatch", 8890.5, 111.0, g(8890.5, 111), 133, 1.0