"""c02_26 (Lyulin East, foot of Zapaden park): the OMV forecourt at the west edge gets
its canopy and pump islands (plain pale slab, dark fascia - no brand lettering), the
mapped customers' playground gets the fence the data says it has (fence=yes), and two
benches plus a bin sit by the metro mouth. Everything else here is already drawn by
the ground/props modules (parking, tram bed, metro entrance)."""
import math
import shapely
from shapely.geometry import Point, Polygon, box
from ks import D, ground, roads as RO

# ---- fuel forecourt (area w669833056, name OMV) ----------------------------------
FUEL_C = (-1366.0, 3711.0)      # canopy centre, ~23 m inside the mapped ring
FUEL_ROT = -37.2                # long axis of the site, read off the mapped ring
CAN_L, CAN_W, CAN_H = 16.0, 9.0, 5.0        # canopy slab length/width, column height
ISLE_L, ISLE_W, ISLE_OFF = 7.0, 1.1, 2.3    # pump island length/width, offset either side
POST = 0.45                     # canopy column, square

# ---- playground fence (area w754049839, fence=yes, access=customers) -------------
FENCE_H, FENCE_POST = 1.30, 0.09
GATE_SIDE, GATE_W = 2, 2.0      # the one side left open towards the parking


def _area(aid):
    return next(a for a in D.areas if a["id"] == aid)


def _clearances(cell):
    """(lane, buildings) exactly as the checker measures them, so the fence never
    stands in a traffic lane or inside a neighbouring footprint."""
    nb = box(*D.cells[cell]["bounds"]).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                              and RO.line(r).intersects(nb)] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(nb)] or [Point(1e7, 1e7)])
    return lane, hs


def _rot(cx, cy, su, sn, ang):
    """Local (along, across) metres rotated by ang degrees around (cx, cy)."""
    a = math.radians(ang)
    return cx + su * math.cos(a) - sn * math.sin(a), cy + su * math.sin(a) + sn * math.cos(a)


def _fuel(m, lod):
    cx, cy = FUEL_C
    gz = ground(cx, cy)
    # canopy: pale slab inside a slightly bigger dark fascia band (no shared plane)
    m.box("plaster", (cx, cy, gz + CAN_H + 0.25), (CAN_L, CAN_W, 0.5), rot=FUEL_ROT, color="#c9cbc8")
    m.box("metal", (cx, cy, gz + CAN_H + 0.25), (CAN_L + 0.3, CAN_W + 0.3, 0.62), rot=FUEL_ROT, color="#6d7072")
    for su in (-1, 1):
        for sn in (-1, 1):
            x, y = _rot(cx, cy, su * (CAN_L / 2 - 2.0), sn * (CAN_W / 2 - 1.6), FUEL_ROT)
            z0 = ground(x, y) - 0.25
            m.box("concrete", (x, y, (z0 + gz + CAN_H) / 2), (POST, POST, gz + CAN_H - z0), rot=FUEL_ROT, color="#a6a49e")
    # two pump islands with two pumps each; pumps sunk a little into sloping ground
    for side in (-1, 1):
        ix, iy = _rot(cx, cy, 0.0, side * ISLE_OFF, FUEL_ROT)
        zg = ground(ix, iy)
        m.box("concrete", (ix, iy, zg + 0.02), (ISLE_L, ISLE_W, 0.34), rot=FUEL_ROT, color="#b0aca2")
        for su in (-1, 1):
            px, py = _rot(cx, cy, su * 1.7, side * ISLE_OFF, FUEL_ROT)
            zp = ground(px, py)
            col = "#8d4a3e" if side < 0 else "#77828a"      # dusty red / dusty grey pump bodies
            m.box("metal", (px, py, zp + 0.85), (0.56, 0.46, 1.9), rot=FUEL_ROT, color=col)
            m.box("plastic", (px, py, zp + 1.86), (0.64, 0.54, 0.22), rot=FUEL_ROT, color="#d8d6d0")


def _safe(u, p, q, L, lane, hs):
    """Clear of lane and buildings by a margin: the posts and rails are boxes that
    stick a few cm sideways off the fence line, so the centre line needs slack."""
    x, y = p[0] + (q[0] - p[0]) * u / L, p[1] + (q[1] - p[1]) * u / L
    q_ = Point(x, y)
    return lane.distance(q_) > 0.25 and hs.distance(q_) > 0.25


def _play_fence(m, lod, lane, hs):
    ring = _area("w754049839")["ring"]
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        if L < 1.2:
            continue
        # safe stretches of this side: clear of the lane and of neighbouring footprints,
        # and on the gate side also open in the middle
        spans, run, last = [], None, 0.0
        u = 0.0
        while u <= L + 1e-6:
            gate = i == GATE_SIDE and (L - GATE_W) / 2 < u < (L + GATE_W) / 2
            ok = _safe(u, p, q, L, lane, hs) and not gate
            if ok:
                if run is None:
                    run = u
                last = u
            elif run is not None:
                if last - run > 0.3:
                    spans.append((run, last))
                run = None
            u += 0.5
        if run is not None and last - run > 0.3:
            spans.append((run, last))
        # posts every ~2.3 m inside the safe stretches
        for a0, a1 in spans:
            u = a0
            while u <= a1 + 1e-6:
                if not _safe(u, p, q, L, lane, hs):
                    u += 0.5
                    continue
                x, y = p[0] + (q[0] - p[0]) * u / L, p[1] + (q[1] - p[1]) * u / L
                z0 = ground(x, y) - 0.2
                m.box("metal_dark", (x, y, z0 + FENCE_H / 2), (FENCE_POST, FENCE_POST, FENCE_H), rot=ang, color="#4a4f52")
                u += 2.3
            # two rails per stretch, kept 15 cm inside its ends
            a0, a1 = a0 + 0.15, a1 - 0.15
            if a1 - a0 < 0.3:
                continue
            mx, my = p[0] + (q[0] - p[0]) * (a0 + a1) / 2 / L, p[1] + (q[1] - p[1]) * (a0 + a1) / 2 / L
            for h in (0.45, 0.90, 1.25):
                zg = ground(mx, my)
                m.box("rail", (mx, my, zg + h), (a1 - a0, 0.07, 0.14), rot=ang, color="#565b5e")


def build(cell, m, lod):
    _fuel(m, lod)
    if not lod:
        _play_fence(m, lod, *_clearances(cell))


def place(cell):
    # seats for the metro mouth of Zapaden park, on the strip between the service road
    # and the entrance canopy (the service road w754055827 curves right past the mouth)
    for x, y, rot in ((-1394.5, 3720.3, 131.0), (-1394.2, 3724.6, 228.0)):
        yield "furniture/bench", x, y, float(ground(x, y)) + 0.10, rot, 0.95
    x, y = -1393.8, 3722.4
    yield "furniture/bin_steel", x, y, float(ground(x, y)) + 0.10, 30.0, 1.0