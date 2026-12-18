"""c55_-20: the old village core of the quarter - a small street of houses and garages by
Urvishka krepost / Vasil Peshev, a warehouse-and-workshop zone on the old commercial strip,
and two open construction plots on the hillside above.
Details here: sheet-steel hoarding around the construction plots, worn dirt paths from the
house gates to the street, a couple of clothes lines in the yards, benches, waste containers
and working cars around the warehouses."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

HERE = "c55_-20"

# ------------------------------------------------------------------ helpers (copied, not imported)

def _poly(b):
    return shapely.Polygon(b["ring"])


def _on_pave(sf, x, y):
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return True
    return False


def _walk_out(mx, my, nx, ny, limit):
    """Follow the outward normal from a wall until the traffic lane starts; return the
    last free point just before it (or None when the lane is never reached)."""
    step, x, y, px, py = .5, mx + nx * .4, my + ny * .4, mx, my
    for _ in range(int(limit / step) + 2):
        if R.in_lane(x, y, .1):
            return px, py
        px, py, x, y = x, y, x + nx * step, y + ny * step
    return None


# ------------------------------------------------------------------ build

def build(cell, m, lod):
    if cell != HERE or lod > 0:
        return
    bx = D.cells[cell]["bounds"]
    inside = sbox(bx[0] + .4, bx[1] + .4, bx[2] - .4, bx[3] - .4)
    sf = surfaces(cell)
    r = rng(cell, "details")

    _hoardings(m, r, inside)
    _worn_paths(m, r, inside, sf)
    _clothes_lines(m, sf, inside)


def _hoardings(m, r, inside):
    """Galvanised / concrete sheet hoarding around the two construction plots, stepped
    down the slope, with gaps wherever a drive crosses."""
    for a in D.in_cell("areas", HERE):
        if "construction" not in a["kind"]:
            continue
        ring = a["ring"]
        ln = LineString(list(ring) + [ring[0]])
        n = max(4, int(ln.length / 2.4))
        pts = [ln.interpolate(i / n, normalized=True) for i in range(n)]
        for i, p in enumerate(pts):
            q = pts[(i + 1) % n]
            mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2
            seg = LineString([(p.x, p.y), (q.x, q.y)])
            if not inside.intersects(seg.buffer(.2)):
                continue
            ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
            L = math.hypot(q.x - p.x, q.y - p.y)
            if L < .8:
                continue
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            hw = (L - .12) / 2
            corners = [(mx + ca * hw - sa * .3, my + sa * hw + ca * .3), (mx + ca * hw + sa * .3, my + sa * hw - ca * .3),
                       (mx - ca * hw - sa * .3, my - sa * hw + ca * .3), (mx - ca * hw + sa * .3, my - sa * hw - ca * .3)]
            if any(R.in_lane(x, y, .5) for x, y in corners):
                continue                                    # a gap where cars drive in
            gz = ground(mx, my)
            col = r.choice(["#b6b2a6", "#b6b2a6", "#a9ada4", "#9fb0b8", "#a8a49a", "#93a0a0"])
            m.box("concrete_panel", (mx, my, gz + .58), (L - .12, .06, 2.0), ang, col)
            if r.random() < .55:                            # a steel tube post every other sheet
                m.tube("metal_dark", [(p.x, p.y, ground(p.x, p.y) - .3), (p.x, p.y, ground(p.x, p.y) + 1.72)], .045, 5)


def _worn_paths(m, r, inside, sf):
    """Dirt worn from house gates to the street edge - the villagers' own shortcuts."""
    done = set()
    for b in sorted(D.in_cell("buildings", HERE), key=lambda b: b["id"]):
        if b["area"] > 380 or b.get("kind") in ("garages", "shed", "warehouse", "industrial"):
            continue
        for e in b["edges"]:
            if not e.get("road") or e.get("party", 0) > .5 or e["len"] < 3.5:
                continue
            if e.get("road_dist", 99) > 17:
                continue
            i = e["i"]
            R0, R1 = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            mx, my = (R0[0] + R1[0]) / 2, (R0[1] + R1[1]) / 2
            nx, ny = e["normal"]
            end = _walk_out(mx, my, nx, ny, 17)
            if not end:
                continue
            d = math.hypot(end[0] - mx, end[1] - my)
            if d < 1.6 or d > 16.5:
                continue
            key = (round(mx / 6), round(my / 6), round(nx, 1))
            if key in done:
                continue
            done.add(key)
            g = LineString([(mx, my), end]).buffer(.62, cap_style=2).intersection(inside)
            if g.is_empty or g.area < 2:
                continue
            m.drape(r.choice(["gravel", "soil", "gravel"]), g, dz=.09, step=2)


def _clothes_lines(m, sf, inside):
    """Two lines in the yards between the houses: poles, a sagging wire, a few things on it."""
    spots = [(9349.5, -5594.0, 20), (9336.0, -5553.5, -35)]
    for x, y, ang in spots:
        if not inside.contains(Point(x, y)) or R.in_lane(x, y, .6):
            continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        z0 = ground(x, y)
        ends = []
        for s in (1, -1):
            px, py = x + ca * 2.6 * s, y + sa * 2.6 * s
            if R.in_lane(px, py, .4) or not inside.contains(Point(px, py)):
                ends = None
                break
            m.tube("metal_dark", [(px, py, ground(px, py) - .1), (px, py, ground(px, py) + 2.25)], .035, 5)
            ends.append((px, py, ground(px, py) + 2.2))
        if not ends:
            continue
        (x1, y1, z1), (x2, y2, z2) = ends
        mid = ((x1 + x2) / 2, (y1 + y2) / 2, (z1 + z2) / 2 - .18)
        m.tube("metal_dark", [(x1, y1, z1), mid, (x2, y2, z2)], .012, 4)
        r = rng(x, y, "laundry")
        cols = ["#e8e4da", "#c9d4da", "#9c5a48", "#5c6167", "#d9c9a8", "#7a8f9c"]
        r.shuffle(cols)
        for k in range(r.randrange(3, 6)):
            t = .15 + .7 * r.random()
            px = x1 + (x2 - x1) * t
            py = y1 + (y2 - y1) * t
            pz = z1 + (z2 - z1) * t - .18 - .3 * math.sin(math.pi * t) * .0
            h = r.uniform(.55, .95)
            col = cols[k % len(cols)]
            m.box("pvc", (px, py, pz - h / 2 - .06), (.06, r.uniform(.45, .75), h), ang + 90, col)


# ------------------------------------------------------------------ props

def place(cell):
    if cell != HERE:
        return
    sf = surfaces(cell)
    z = lambda x, y: ground(x, y) + (.13 if _on_pave(sf, x, y) else .06)
    # bench by the big tree at the street corner, facing the road
    yield "furniture/bench", 9325.6, -5555.6, z(9325.6, -5555.6), 205, 1.0
    # grey waste containers at the entrance to the garage row
    yield "furniture/container", 9329.0, -5556.2, z(9329.0, -5556.2), 68, 1.0
    yield "furniture/container_green", 9330.6, -5555.0, z(9330.6, -5555.0), 68, 1.0
    yield "furniture/trashbag", 9328.0, -5555.0, z(9328.0, -5555.0), 140, 1.0
    # a bin by the shop block on the strip road
    yield "furniture/bin_steel", 9363.0, -5514.0, z(9363.0, -5514.0), 0, 1.0
    # working cars and a van around the warehouses
    yield "vehicles/ducato", 9343.5, -5501.5, ground(9343.5, -5501.5), 215, 1.0
    yield "vehicles/vaz", 9357.5, -5497.0, ground(9357.5, -5497.0), 35, 1.0
    yield "vehicles/minivan", 9296.0, -5519.5, ground(9296.0, -5519.5), 120, 1.0