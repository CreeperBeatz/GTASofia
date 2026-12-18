"""c36_-3: PE department (81 m square), faculty office, brick wing, small utility
house; sports fields and wood to the NE. Adds the paved forecourt and walk by the PE
department entrance, the gate apron and a gravel pad at the recycling point."""
from shapely.geometry import box
from ks import D, ground

def _pad(m, x0, y0, x1, y1, dz=.10, mat="paving_slab", step=4):
    m.drape(mat, box(x0, y0, x1, y1), dz, step)

def build(cell, m, lod):
    if lod:
        return
    # ---- forecourt at the PE department west entrance (5427, -2080)
    _pad(m, 5416, -2090, 5427.2, -2075)
    # ---- worn walk from the forecourt to the campus gate (5428, -2030)
    _pad(m, 5422, -2072, 5427.4, -2034, dz=.08)
    _pad(m, 5424, -2034, 5432, -2026)
    # ---- gravel pad at the recycling / waste-disposal point
    _pad(m, 5429, -2152, 5438, -2145, dz=.05, mat="gravel")

def place(cell):
    g = ground
    yield "furniture/bike_rack", 5429.6, -2027.6, g(5429.6, -2027.6) + .06, 0, 1.0
    yield "furniture/bike_rack", 5430.6, -2027.9, g(5430.6, -2027.9) + .06, 0, 1.0
    yield "furniture/bike_rack", 5459.5, -2156.5, g(5459.5, -2156.5) + .06, 90, 1.0
    yield "furniture/bin_steel", 5425.6, -2076.0, g(5425.6, -2076.0) + .10, 0, 1.0
    yield "furniture/bin_steel", 5458.5, -2155.5, g(5458.5, -2155.5) + .06, 0, 1.0
    yield "furniture/bench", 5514, -2041, g(5514, -2041) + .06, 60, 1.0
    yield "furniture/bench", 5470, -2030, g(5470, -2030) + .06, 75, 1.0