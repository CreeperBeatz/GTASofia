# All of Sofia: how the pieces fit (project lead's spec; every builder follows it)
Goal: the whole city of Sofia, explorable AND drivable in a browser at smooth frame rates, updated live while agents improve it neighbourhood by neighbourhood. Public at maps.karaoke.rodeo. Quality first, then speed of delivery (the server is ours for today).

## Frame and names
- Same frame as before: local tmerc metres (origin 42.6775 N 23.2885 E), x east, y north, z up, Z0 = 580 m. three.js: (x, z, -y).
- GRID0 = (-1800, -1600). Cell = 200 m: col = floor((x+1800)/200), row = floor((y+1600)/200), name f"c{col:02d}_{row:02d}". Outside Krasno Selo numbers go negative or above 99: "c-12_05", "c102_07". Existing names stay valid. Parse with c([-0-9]+)_([-0-9]+).
- Region = 2000 m = 10 x 10 cells: I = floor((x+1800)/2000), J likewise, name f"r{I}_{J}".
- Area (unit of agent work, "neighbourhood tile") = 1000 m = 5 x 5 cells: name f"a{A}_{B}", A = floor((x+1800)/1000). `city/areas.json` gives each a human name (OSM quarter).

## Data on the server: /srv/krasno/city/
- `regions/rI_J/`: exactly the same files and formats as project/data (buildings.json, roads.json, areas.json, lines.json, points.json, tram.json, cells.json, meta.json, surfaces.pkl, roadnet.pkl, terrain.npy, photos.json ...), covering the region plus a 300 m halo, so roads, kerbs, facades are identical on both sides of a region border. cells.json lists owned cells only. Records in the halo are present in the files (for context) but belong to cells not listed. meta.json has "grid": [-1800,-1600], "region".
- `index.json`: {"regions": {rI_J: {bounds, cells: [...], buildings: n}}, ...}; `ids.json` or sqlite: building id -> region, cell. `areas.json`: ordered list of areas with name, bounds, cells, building count.
- Project/data stays as it is: the small Krasno Selo sample that module agents develop on.
- ks/data.py: one process works in exactly ONE dataset: env KS_REGION=rI_J (or D.use("rI_J") before anything is loaded) selects the folder; unset = project/data. ks CLI picks the region by itself from --cell/--building/--at/area arguments.

## Website data: /srv/krasno/site/
- `world.json` (small root: version, grid, extent, regions with their version, focus area) + `w/rI_J.json` (tiles of a region, same record form [file, tris, bytes]) + `tiles/`. Far terrain of the surroundings (Vitosha, Lyulin, Balkan foothills) as static low-poly tiles.
- `city/rI_J/{terrain.f32, surf.bin, lite.json, drive.json}` per region, same formats as the old site/data files, no halo duplicates in lite/drive (terrain.f32 includes the shared border row/column). `city/index.json`: which exist, sizes. `city/search.json` or split files: names/addresses for search.
- `focus.json`: {"area": "a3_2", "name": "...", "bounds": [...], "agents": n, "done": n, "total": n, "next": [...]} written by tools/run.py.

## Live rebuild policy (ks/live.py)
Modules change all day, the city has thousands of cells. The focus area (focus.json) and its neighbours are rebuilt immediately when a module or override changes; everything else is (re)built in the background in rings around the focus area, plain LODs of the whole city first so that the city is complete early, then detail. A cell already built with slightly older modules is fine until its turn comes. The website must always show a complete, consistent state: never remove a tile that open pages may still use.

## Who owns which file
| builder | files |
|---|---|
| data | tools/prep_city*.py, ks/data.py, tools/prep_surfaces.py, /srv/krasno/raw, /srv/krasno/city |
| engine | ks/live.py, ks/build.py, tools/site_city.py (site/city files), web/engine/world.js, web/engine/glb.js, tools/stress.py, tools/lodcheck.py |
| roads | ks/roads.py, tools/prep_roads.py, web/engine/ground.js, web/engine/drive.js, docs/ROADS.md, gen/ground/structures.py |
| kit | ks/kit.py, gen/assets/kit, gen/props/trees.py, gen/props/furniture.py, gen/props/vehicles.py, tools/kit_*.py |
| web | web/index.html, web/main.js, web/engine/sky.js, web/engine/materials.js, web/ui/* |
| lead | tools/run.py, tools/tasks*.py, ks/cli.py, ks/classify.py, docs, hosting, systemd |
Need a change in somebody else's file: send that builder (or the lead) a short message, don't edit it.

## Working rules
- Local master of the code: C:/Users/dani/AppData/Local/Temp/claude/s/814734398837/scratchpad/proj (edit your files there), then copy ONLY your own files to the server (/srv/krasno/project/..., owner krasno). Never unpack a whole proj.tar over the server. Web files also go to /srv/krasno/site/.
- Run things on the server with S=that scratchpad: `S/r.sh < script.sh` (user jensen) or `S/r.sh -s < script.sh` (root; then `su krasno -s /bin/bash -c '. /srv/krasno/env.sh; ...'`), `S/up.sh FILE` copies to ~jensen/in/. Commands over ~30 KB: write a script file first. Long jobs: systemd-run or nohup with a log, not a hanging ssh.
- If you take over a file that agents changed on the server (gen/, web/), start from the server's accepted version, not from the local one.
- Keep 28 AI agents and the model running: use `nice -n 10`, at most 12 processes for batch jobs, RAM below 80 GB in total, GPU only lightly. Never touch docker, the qwen containers, gpu-guard, the router, power limits. Only the 1 TB SSD (/), never the other disks.
- The PC has little free disk space: no tiles, models or data sets on it, small pictures only, delete them afterwards.
- Anything sent to outside services: generic User-Agent, no names, no e-mail, no project details. Survey photos (photos/survey) are for looking only: never in textures or on the website. Only open licences (CC0, CC-BY, ODbL, city open data); add every source to city/CREDITS.json {name, licence, url}.
- Prove results with pictures and numbers you looked at yourself. Report briefly: what works, what is measured, what is missing.
