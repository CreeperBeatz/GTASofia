"""What the kit costs per picture in the real engine: CPU milliseconds, draw calls and triangles with everything, without trees, without vehicles, without furniture. GPU times are only true on a machine whose graphics card is free (the server runs a language model), so they are not printed. kit_cost.py [WIDTH HEIGHT]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
from ks import ground
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1920, 1080)
V = {"street": (-84, -363, 1.7, .5, 0), "boulevard": (668, -247, 1.8, -.9, 0), "low flight": (100, 60, 35, .2, -.25)}
JS = """async k => { const w = T.world, t = w.trees; w.__up ??= t.update.bind(t); t.update = c => { w.__up(c); for (const o of t.tiles.values()) if (o.mesh) o.mesh.visible = k !== 'trees/'; };
 for (const [n, p] of w.props) { p.__l ??= p.lod; p.lod = k && n.startsWith(k) ? [0, 0, 0] : p.__l; } w.propsDirty = true; for (let i = 0; i < 10; i++) { w.propsDirty = true; await T.sleep(60); } await T.settle(6000); T.auto(false); const L = [], i = T.r.info.render; for (let j = 0; j < 14; j++) { const a = performance.now(); T.draw(.016); L.push([i.triangles, i.calls, performance.now() - a]); await T.sleep(20); } T.auto(true); L.sort((a, b) => a[0] - b[0]); return { tris: L[0][0], calls: L[0][1], cpu: +L.map(q => q[2]).sort((a, b) => a - b)[4].toFixed(1), tris_with_shadows: L[13][0] }; }"""
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=vulkan", "--enable-features=Vulkan", "--disable-vulkan-surface", "--ignore-gpu-blocklist", "--enable-gpu"]); g = b.new_page(viewport=dict(width=W, height=H))
    g.goto("http://127.0.0.1:8091/web/t.html?cam=0,0,100,0,0"); g.wait_for_function("window.ready", timeout=60000); print(g.evaluate("T.gpu()"), W, H, sorted({k.split("/")[0] for k in g.evaluate("[...T.world.props.keys()]")}))
    for n, (x, y, h, a, c) in V.items():
        g.evaluate("() => { T.world.frozen = false; }"); g.evaluate(f"T.go({x},{y},{ground(x, y) + h},{a},{c})"); o = 0
        for _ in range(4):                                           # until nothing is loading any more
            g.evaluate("T.settle(25000)"); g.wait_for_timeout(1500); q = g.evaluate(JS, None)["tris"]
            if abs(q - o) < q * .003: break
            o = q
        g.evaluate("() => { T.world.frozen = true; }")
        for k in (None, "trees/", "vehicles/", "furniture/", None): print(f"{n:11s} {'all' if k is None else 'no ' + k[:-1]:13s}", {i: v for i, v in g.evaluate(JS, k).items() }, flush=True)
    b.close()
