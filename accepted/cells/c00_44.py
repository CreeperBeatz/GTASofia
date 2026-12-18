"""Cell c00_44 (Обеля 1): the south-west corner of the district - old village houses on
"8-ма" / "12-та", a church and a chapel, two small shops and rows of garage / shed yards.

The ground modules already lay grass, yards, pavements and the garden fences; what is
missing here is the wear and the street life of a garage quarter:
  * gravel aprons worn into the dirt in front of the big garage and shed rows,
  * a worn footpath between the two churches,
  * the small playground that the map data marks but nobody furnished,
  * benches, bins, waste containers and the bus-stop sign the data asks for.
Everything stands on grass, yard or playground ground, never in a traffic lane and
never inside a building footprint.
"""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, surfaces

CELL = "c00_44"
Z_YARD = 0.06                     # what ground/terrain lays on "yard" and "grass"
Z_GRAVEL = 0.08                   # worn gravel 2 cm above the yard it sits in

# garage / shed rows that get a worn gravel apron in front of them
ROWS = ["w546199633", "w544236294", "m1827427302", "w546199667", "w544236251", "w546208638", "w546199529"]
APRON = 2.2                       # how far the worn ground runs past the walls

# the worn footpath: church "Успение Пресвети Богородици" -> chapel "Параклис на Честния кръст"
PATH = [(-1727.0, 7241.0), (-1738.0, 7243.5), (-1748.0, 7245.5), (-1755.0, 7247.5)]
PATH_W = 1.4


def build(cell, m, lod):
    step = 3.0 if lod == 0 else 9.0
    box = shapely.box(*D.cells[cell]["bounds"])               # nothing may leave the cell
    for i in ROWS:
        b = D.by_id.get(i)
        if b is None: continue
        g = shapely.Polygon(b["ring"]).buffer(APRON, join_style=2).intersection(box)
        if g.is_empty: continue
        m.drape("gravel", g, Z_GRAVEL, step)
    line = LineString(PATH)
    m.drape("gravel", line.buffer(PATH_W / 2, cap_style=2), Z_GRAVEL, step if lod == 0 else 12.0)


def place(cell):
    z = lambda x, y: float(ground(x, y)) + Z_YARD
    # the playground the data marks (a thin strip of sand at -1776, 7212): one small set
    yield "furniture/swing", -1776.5, 7212.0, z(-1776.5, 7212.0), 200.0, 1.0
    yield "furniture/spring_rider", -1778.5, 7214.0, z(-1778.5, 7214.0), 200.0, 1.0
    yield "furniture/slide", -1773.4, 7217.2, z(-1773.4, 7217.2), 150.0, 1.0
    yield "furniture/seesaw", -1770.5, 7217.5, z(-1770.5, 7217.5), 120.0, 1.0
    # benches: one looking over the playground, one in the church yard
    yield "furniture/bench_iron", -1766.0, 7212.0, z(-1766.0, 7212.0), 180.0, 1.0
    yield "furniture/bench_iron", -1715.8, 7238.2, z(-1715.8, 7238.2), 180.0, 1.0
    # bins by the two shops, waste containers at the edges of the garage rows
    yield "furniture/bin_steel", -1757.2, 7230.5, z(-1757.2, 7230.5), 40.0, 1.0
    yield "furniture/bin_steel", -1740.2, 7273.9, z(-1740.2, 7273.9), 130.0, 1.0
    yield "furniture/container_green", -1720.2, 7299.6, z(-1720.2, 7299.6), 0.0, 1.0
    yield "furniture/container_green", -1737.4, 7319.7, z(-1737.4, 7319.7), 90.0, 1.0
    yield "furniture/container", -1628.8, 7379.6, z(-1628.8, 7379.6), 90.0, 1.0
    # the bus stop on "ул. 9" has a shelter but no sign
    yield "furniture/bus_sign", -1602.8, 7261.9, z(-1602.8, 7261.9), 270.0, 1.0