"""Cell c58_-7 (Druzhba south fringe, trade base): concrete loading aprons around the
Унитрейд-Х wholesale hall (SW and NE fronts), oil-stained patches on the pours, a paved
forecourt along the Alfa Commerce office, bollards protecting the hall walls and a few
vans at the loading doors.  Nothing tall stands in the service-road lanes or in a
building footprint."""
import math
import shapely
from ks import ground, rng, roads, cell_box

APRON_Z = 0.13      # concrete apron surface above terrain, same as a pavement
STAIN_Z = 0.15      # oil / damp patches on the pour

# wall strips: (p, q, outward unit normal, apron width m)
STRIPS = [
    # Унитрейд-Х hall: SW loading front (kerb 2.4 m from the wall), NE fronts
    ((9805.54, -2903.65), (9879.72, -2937.53), (-0.415, -0.910), 2.2),
    ((9898.03, -2897.74), (9858.65, -2879.80), (0.415, 0.910), 3.4),
    ((9856.52, -2884.36), (9821.73, -2868.41), (0.417, 0.909), 3.4),
    # Alfa Commerce office: paved forecourt along the SW face
    ((9772.90, -2969.10), (9816.70, -3011.00), (-0.690, -0.720), 2.0),
]

STAIN = ("#8f8b83", "#9b968c", "#b3aea4")


def _strip(p, q, n, w):
    return shapely.Polygon([p, q, (q[0] + n[0] * w, q[1] + n[1] * w),
                            (p[0] + n[0] * w, p[1] + n[1] * w)])


def _angle(p, q):
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def _along(p, q, t, off, n):
    """point t along the wall, offset `off` metres to the outward normal n"""
    return (p[0] + (q[0] - p[0]) * t + n[0] * off,
            p[1] + (q[1] - p[1]) * t + n[1] * off)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "apron")
    lim = cell_box(cell).buffer(1.9)
    step = 4 if lod == 0 else 16
    for p, q, n, w in STRIPS:
        g = _strip(p, q, n, w).intersection(lim)
        if g.is_empty:
            continue
        m.drape("concrete", g, APRON_Z, step, "#a9a59d")
        if lod == 0:
            for _ in range(3):                      # oil stains and patched pours
                t = r.uniform(0.08, 0.92)
                cx, cy = _along(p, q, t, r.uniform(0.4, w - 0.4), n)
                s = r.uniform(0.35, 0.9)
                stain = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(lim)
                if not stain.is_empty:
                    m.drape("concrete", stain, STAIN_Z, 2, r.choice(STAIN))
    # expansion joints: thin darker lines across the SW apron every ~16 m
    p, q, n, w = STRIPS[0]
    if lod == 0:
        n0 = STRIPS[0][2]
        for t in (0.12, 0.3, 0.48, 0.66, 0.84):
            a = _along(p, q, t, 0.05, n0)
            b = _along(p, q, t, w - 0.05, n0)
            z = ground((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) + APRON_Z + 0.005
            m.tube("concrete", [(a[0], a[1], z), (b[0], b[1], z)], 0.02, 4, "#8d8981")


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    p0, q0 = (9805.54, -2903.65), (9879.72, -2937.53)     # hall SW wall
    n0 = (-0.415, -0.910)
    a0 = _angle(p0, q0)
    out = []
    for t in (0.10, 0.26, 0.42, 0.58, 0.74, 0.90):          # bollards off the wall, on the apron
        x, y = _along(p0, q0, t, 1.15, n0)
        out.append(("furniture/bollard", x, y, a0, 0.13))
    for t in (0.18, 0.42, 0.66, 0.86):                      # cars along the kerb (asphalt)
        x, y = _along(p0, q0, t, 2.35, n0)
        out.append((r.choice(("vehicles/hatch", "vehicles/punto", "vehicles/logan",
                             "vehicles/wagon")), x, y, a0 + 180, 0.0))
    p1, q1 = (9879.72, -2937.53), (9898.03, -2897.74)       # hall SE: vans at the doors
    n1 = (0.908, -0.418)
    a1 = _angle(p1, q1)
    for t in (0.28, 0.62):
        x, y = _along(p1, q1, t, 1.3, n1)
        out.append(("vehicles/ducato", x, y, a1, 0.0))
    p2, q2 = (9772.90, -2969.10), (9816.70, -3011.00)       # Alfa Commerce forecourt
    n2 = (-0.690, -0.720)
    a2 = _angle(p2, q2)
    out.append(("furniture/bin_steel", *_along(p2, q2, 0.30, 1.3, n2), a2, 0.13))
    out.append(("furniture/bin_steel", *_along(p2, q2, 0.36, 1.3, n2), a2 + 20, 0.13))
    out.append(("furniture/bike_rack", *_along(p2, q2, 0.62, 1.2, n2), a2, 0.13))
    # two street lamps on the free strips (outside the lane buffers)
    out.append(("lights/lamp_conc", *_along(p0, q0, 0.5, 1.3, n0), 0.0, 0.13))
    out.append(("lights/lamp_conc", *_along(STRIPS[1][0], STRIPS[1][1], 0.5, 2.0, STRIPS[1][2]), 0.0, 0.13))
    for n, x, y, rot, dz in out:
        if not n.startswith("vehicles/") and roads.in_lane(x, y, margin=0.3):
            continue
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-4, 4), 1.0