"""c24_-4 - Filip Kutev divided boulevard cutting through the middle: village
houses and small industry to the north, farmland, a 6-floor modern office and
the Autoxpert tyre shop to the south.

The map carries 100 trees, the lamps, the hydrants and 13 parked cars along
the side street; this file adds what the boulevard and the yards are missing:
a row of thuja and shrubs in the grass median (the mapped trees only cover
its east end), cars in the forecourts of the office and the tyre shop, a bench
at the Могилата bus stop, more lamps on the south pavement, bins by the kiosk,
container groups by the sheds - and in build() a few clotheslines in the
village yards, because a village without them is a photo of nowhere."""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads

CARS = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "q7", "minivan", "vaz", "ducato"]
OFFICE = "m2313517633"                                  # 6-floor modern, forecourt to the north
TYRES = "w1283744083"                                   # Autoxpert, forecourt to the south
LINES = [(3044.0, -2284.5, 8.0), (3057.0, -2282.5, -14.0), (3068.0, -2283.5, 4.0)]   # village clotheslines
FABRIC = ["#b9c3c9", "#c6b8a7", "#a3b19d", "#d2cfc3", "#a8483e"]
LAMPS = [(3030.0, -2331.5), (3050.0, -2331.0), (3140.0, -2334.5), (3175.0, -2334.0)]
BENCH = (3141.5, -2305.2)                               # Могилата stop, facing the road
KIOSK_BIN = (3191.5, -2340.5)
CONTAINERS = [(3084.0, -2265.5, 71.0), (3159.0, -2271.5, -19.0)]
OKZ = ("yard", "bare", "grass", "industrial", "pavement", "path_paved", "path_unpaved")


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        try:
            if g.contains(p): return k
        except Exception:
            pass
    return None


def _poly(b):
    return b.poly() if callable(getattr(b, "poly", None)) else b.poly


def _park(sf, blds, bid, face, offset, spacing, keep, tag):
    """Cars along the edges of one building whose outward normal points to `face`
    (-1 south, +1 north), `offset` metres out, parallel to the wall."""
    b = D.by_id.get(bid)
    if not b: return
    poly = _poly(b)
    R = list(poly.exterior.coords)
    rr = rng(bid, tag)
    for i in range(len(R) - 1):
        p0, p1 = R[i], R[i + 1]
        L = math.dist(p0, p1)
        if L < 8: continue
        ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        nx, ny = uy, -ux                                    # ring is CCW: outward
        if ny * face <= 0.3: continue
        ang = math.degrees(math.atan2(uy, ux))
        for k in range(int(L // spacing)):
            if rr.random() > keep: continue
            u = (k + 0.5) * L * spacing / L + rr.uniform(-.4, .4)
            px, py = p0[0] + ux * u + nx * offset, p0[1] + uy * u + ny * offset
            if _cls(sf, px, py) not in OKZ or roads.in_lane(px, py, .4): continue
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            ok = True
            for du, dv in ((2.2, .95), (2.2, -.95), (-2.2, .95), (-2.2, -.95)):
                qx, qy = px + ca * du - sa * dv, py + sa * du + ca * dv
                if roads.in_lane(qx, qy, .2) or any(g.buffer(.3).contains(Point(qx, qy)) for g, _ in blds):
                    ok = False; break
            if not ok: continue
            yield "vehicles/" + rr.choice(CARS), px, py, ground(px, py) + .02, ang + rr.uniform(-3, 3), 1.0


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    for lx, ly, rot in LINES:
        z = ground(lx, ly)
        if _cls(sf, lx, ly) not in OKZ or roads.in_lane(lx, ly, .5): continue
        a = math.radians(rot)
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = -uy, ux
        rr = rng(lx, ly, "line")
        # two wooden poles and the sagging wire between them
        for s in (-2.1, 2.1):
            px, py = lx + ux * s, ly + uy * s
            if roads.in_lane(px, py, .3): continue
            m.tube("wood", [(px, py, z), (px, py, z + 1.85)], .045, 6, "#7a6a54")
        wire = []
        for t in [i / 8 for i in range(9)]:
            px, py = lx + ux * (-2.1 + 4.2 * t), ly + uy * (-2.1 + 4.2 * t)
            wire.append((px, py, z + 1.8 - .16 * math.sin(math.pi * t)))
        m.tube("metal", wire, .012, 4, "#8f9294")
        # laundry: two-sided quads hanging from the wire
        for u0 in (-1.5, -0.45, 0.7):
            if rr.random() > 0.8: continue
            u1 = u0 + rr.uniform(.7, .95)
            if u1 > 1.9: continue
            col = rr.choice(FABRIC)
            h = rr.uniform(.95, 1.2)
            pts = []
            for u in (u0, u1):
                px, py = lx + ux * u, ly + uy * u
                t = (u + 2.1) / 4.2
                pts.append((px, py, z + 1.8 - .16 * math.sin(math.pi * t)))
            for sgn in (1, -1):                              # both faces, 4 cm apart
                ax, ay = pts[0][0] + nx * .02 * sgn, pts[0][1] + ny * .02 * sgn
                bx, by = pts[1][0] + nx * .02 * sgn, pts[1][1] + ny * .02 * sgn
                if sgn > 0:
                    m.quad("fabric", (ax, ay, pts[0][2]), (bx, by, pts[1][2]), (bx, by, pts[1][2] - h), (ax, ay, pts[0][2] - h), color=col)
                else:
                    m.quad("fabric", (ax, ay, pts[0][2] - h), (bx, by, pts[1][2] - h), (bx, by, pts[1][2]), (ax, ay, pts[0][2]), color=col)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a4")
    mapped = [(p["x"], p["y"]) for p in D.points.get("tree", [])
              if 2995 <= p["x"] <= 3205 and -2400 <= p["y"] <= -2200]
    blds = [(_poly(b), b.id) for b in D.buildings]

    # ---- thuja and shrubs in the grass median of Filip Kutev (mapped trees
    #      only cover x 3120-3193; the west half and the gaps are bare)
    G = sf.get("grass")
    if G is not None:
        med = None
        for g in getattr(G, "geoms", [G]):
            b = g.bounds
            if b[2] - b[0] > 100 and b[1] > -2330 and b[3] < -2305:
                med = g; break
        if med is not None:
            n = 0
            for gx in range(3005, 3174):
                px = gx + r.uniform(-1.3, 1.3)
                if any(math.dist((px, -2319), t) < 5.0 for t in mapped): continue
                if r.random() > 0.78: continue
                # find the grass band at this x: contiguous inside & out of the lanes
                runs, run = [], []
                for yi in range(60):
                    y = -2324.5 + yi * 0.25
                    if med.contains(Point(px, y)) and not roads.in_lane(px, y, .8):
                        run.append(y)
                    elif run:
                        runs.append(run); run = []
                if run: runs.append(run)
                if not runs: continue
                band = max(runs, key=len)
                if len(band) * 0.25 < 2.0: continue
                py = band[len(band) // 2]
                name = r.choice(["thuja", "thuja", "shrub_b", "shrub"])
                sc = r.uniform(.46, .6) if name == "thuja" else r.uniform(.55, .78)
                yield "trees/" + name, px, py, ground(px, py) + .06, r.uniform(0, 360), sc
                n += 1
                if n >= 22: break

    # ---- cars in the two forecourts: office to the north, tyre shop to the south
    yield from _park(sf, blds, OFFICE, +1, 3.4, 5.5, 0.75, "a4carsN")
    yield from _park(sf, blds, TYRES, -1, 3.4, 5.5, 0.7, "a4carsS")

    # ---- bench at the Могилата bus stop (the second stop sits on the cycleway)
    bx, by = BENCH
    if _cls(sf, bx, by) in OKZ and not roads.in_lane(bx, by, .3):
        yield "furniture/bench_iron", bx, by, ground(bx, by) + .04, -90 + r.uniform(-4, 4), 0.95

    # ---- lamps on the south pavement (only one is mapped, at x 3098)
    mapped_lamp = [(p["x"], p["y"]) for p in D.points.get("light_pole", [])
                   if 2995 <= p["x"] <= 3205 and -2400 <= p["y"] <= -2200]
    for lx, ly in LAMPS:
        if any(math.dist((lx, ly), t) < 12.0 for t in mapped_lamp): continue
        if _cls(sf, lx, ly) != "pavement" or roads.in_lane(lx, ly, .4): continue
        px, py = lx + r.uniform(-1, 1), ly + r.uniform(-.6, .6)
        if _cls(sf, px, py) != "pavement" or roads.in_lane(px, py, .4): continue
        yield "lights/lamp_conc", px, py, ground(px, py) + .12, r.uniform(0, 360), 1.0

    # ---- bin by the kiosk, container groups by the sheds
    kx, ky = KIOSK_BIN
    if _cls(sf, kx, ky) in OKZ and not roads.in_lane(kx, ky, .3):
        yield "furniture/bin_steel", kx, ky, ground(kx, ky) + .06, r.uniform(0, 360), 1.0
    for cx, cy, rot in CONTAINERS:
        if _cls(sf, cx, cy) not in OKZ or roads.in_lane(cx, cy, .4): continue
        rr = rng(cx, cy, "cont")
        nm = "container_green" if rr.random() < 0.3 else "container"
        yield "furniture/" + nm, cx, cy, ground(cx, cy) + .02, rot + rr.uniform(-4, 4), 1.0
        ox, oy = cx + math.cos(math.radians(rot)) * 1.7, cy + math.sin(math.radians(rot)) * 1.7
        if rr.random() < 0.6 and _cls(sf, ox, oy) in OKZ and not roads.in_lane(ox, oy, .4):
            nm = "container_green" if rr.random() < 0.3 else "container"
            yield "furniture/" + nm, ox, oy, ground(ox, oy) + .02, rot + rr.uniform(-6, 6), 1.0