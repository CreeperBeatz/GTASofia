"""c-9_-5: village edge - sports hall, old warehouses and sheds, the fenced village
green. Details the ground modules do not know: the stream ribbon with gravel banks
crossing the cell, a gravel picnic pad on the green and a concrete apron in front of
the sports hall door."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from ks import D, ground, rng

STREAMS = ("w591065368",)
PICNIC = (-3560.0, -2500.0)
APRON = (-3441.0, -2560.0)          # in front of the sports hall, west door

def _streams(cell):
    bx = box(*D.cells[cell]["bounds"]).buffer(1.0)
    out = []
    for l in D.lines:
        if l["kind"] != "waterway=stream": continue
        t = l.get("tags") or {}
        if t.get("tunnel") == "yes" or t.get("layer") == "-1": continue
        g = LineString(l["pts"]).intersection(bx)
        if g.is_empty: continue
        for q in (list(g.geoms) if g.geom_type == "MultiLineString" else [g]):
            if q.length > 2: out.append(q)
    return out

def build(cell, m, lod):
    if lod: return
    g = ground
    for s in _streams(cell):
        m.drape("gravel", s.buffer(1.5, cap_style=2), .08, 2.0)
        m.drape("water", s.buffer(.45, cap_style=2), .11, 2.0)
    # picnic pad on the village green
    m.drape("gravel", Polygon([(PICNIC[0] + 4 * math.cos(a), PICNIC[1] + 2.6 * math.sin(a))
                               for a in [math.radians(22.5 * i) for i in range(16)]]), .08, 2.0)
    # concrete apron at the sports hall
    m.drape("concrete", Polygon([(APRON[0] + 3 * math.cos(a), APRON[1] + 2 * math.sin(a))
                                 for a in [math.radians(30 * i) for i in range(12)]]), .08, 2.0)

def place(cell):
    g = ground
    for name, x, y, rot, dz in (
        ("furniture/picnic_table", -3560.0, -2500.0, 25, .08),
        ("furniture/bench", -3565.5, -2504.0, 120, .08),
        ("furniture/bench", -3445.0, -2551.0, 0, .06),           # by the sports hall door
        ("furniture/bin_steel", -3443.2, -2553.6, 0, .06),
    ):
        yield name, x, y, g(x, y) + dz, rot, 1.0