# Data (read it through `ks info` or `from ks import D`)
- `D.buildings` / `D.by_id[id]`: id, cell, in_district, centre, ring (counter-clockwise), holes, area, box [length, width], height (to the eaves), levels, height_src (osm_* = mapped; others are estimates), min_height, ground_min, ground_max, kind, year_est, name, addr, roof {shape, material, levels, colour}, edges, pois, entrances, parts, tags, photos.
  Helpers: b.z0, b.zg, b.z1, b.storey (floor height), b.poly(), b.main_edge().
  - edges[k]: i (edge from ring[i] to ring[i+1]), len, normal, party (share touching a neighbour), road, road_dist.
  - pois: shops and offices at the facade {kind "shop=bakery", name, edge, at (metres along the edge), level}. entrances: {kind, edge, at}.
  - parts: volumes with their own height (min_height, height, ring). If present, model these instead of one block.
  - photos: [{file, px [x0, x1] = where it appears in the 960 px wide picture, dist}]
- `D.in_cell("roads", cell)`: kind (primary ... residential, service, footway, steps, cycleway, rail_tram, rail_subway), pts, z, width, bridge, tunnel, layer, tags (name, surface, lanes, oneway, sidewalk, crossing ...)
- `D.in_cell("areas", cell)`, `D.in_cell("lines", cell)` (barrier=fence/wall/hedge, waterway=*, power=*), `D.tram` (track centre lines), `D.points[kind]` lists with x, y, z, cell: tree (h, crown, leaf, species), light_pole (h, arms, arm_dir), crossing, traffic_signals, bus_stop, bench, waste_disposal ...; `road_dir` = direction of the nearest street in degrees.
- `surfaces(cell)`, `ground(x, y)`, `D.photos`

# The whole city (one region = one dataset of the same form)
`KS_REGION=r3_2 python ...` or `D.use("r3_2")` before anything is loaded; nothing set = the Krasno Selo sample in data/. `from ks.data import locate, region_of, cell_at`: `locate("w123")` or `locate("c-12_05")` -> (region, cell); region None = the sample, (None, None) = unknown.
- Records and formats are the same as above. A region folder holds everything that touches its 2 km square + 300 m; `D.cells` and `D.in_cell(...)` give what belongs to a cell, so nothing is built twice. Roads, areas and lines are always whole, so they may leave the square. `surfaces.pkl` also has the neighbour cells around the region.
- Extra in buildings: `cad` = official building register (2019): floors, flats, use (100 one-family house, 110 block of flats; other codes as in the cadastre), year (census), series (prefab type, e.g. "ЕПЖС - БС 69 СФ/УД/"). `year_est` is this year, or OSM start_date. height_src: osm_height > osm_levels > cadastre_floors > similar_neighbours > eubucco_estimate > type_default > default. 60 % of the buildings rest on mapped or registered floors.
- Extra in roads: `own_sidewalk` = its pavements are mapped as separate ways.
- Files of the city: city/index.json (regions, bounds, cells), areas.json (1 km squares with a name), landmarks.json (with photos), photos/index.json (author, licence), far_terrain.npy + json (60 x 60 km, 75 m), CREDITS.json.
- The geometry is FROZEN since 17 Dec 2026 (buildings, surfaces, roads, terrain): every change rebuilds tiles. Only photos, landmarks, names and credits may be added.
- Extent: 8,221 cells = 328.8 km2 in 106 regions (official building boundary + everything inside the Ring Road + 250 m).
- kind: if OSM only says "yes", the use from the building register is taken (`kind_src` = "register"). Surface "grass" includes the city's own map of green plots between buildings.
- Heights, typical error (median, rms) against buildings with known floors: register 0.0 / 2.7 m, neighbours 1.4 / 4.6 m, raw EUBUCCO 2.6 / 4.2 m (3.3 m too high for low houses, corrected with known buildings). `height_src` says which one was used.
- Terrain: rms 0.5 m against the 1 m model where that exists; cuttings, river beds and underpasses without trees are too soft.
- Rebuild everything in a staging folder and swap it in: `tools/prep_city_all.sh` (add `terrain` when raw/ds656.zip has arrived). Photos: `tools/prep_city_landmarks.py photos`, look at them, `weed FILE...`, `attach`.
