"""Compares trees as models (lod 0, lod 1) and as far pictures in the real engine: mean colour of the tree pixels in the same view. kit_treecmp.py OUT.jpg x y height yaw pitch [hour]"""
import sys, os, io, json, base64, numpy as np; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
from PIL import Image
from ks import ground
out, x, y, h, yaw, pitch = sys.argv[1], *map(float, sys.argv[2:7]); hour = sys.argv[7] if len(sys.argv) > 7 else "13"
JS = """async m => { const w = T.world, t = w.trees; T.auto(true); w.__up ??= t.update.bind(t); for (const [n, p] of w.props) if (n.startsWith('trees/')) { p.__l ??= p.lod; p.lod = m === 'lod0' ? [600, 600, 600] : m === 'lod1' ? [0, 600, 600] : m === 'real' ? p.__l : [0, 0, 0]; }
 t.update = c => { w.__up(c); if (m === 'none') for (const o of t.tiles.values()) o.mesh.visible = false; }; w.propsDirty = true; T.mats.sway.value = 0; for (let i = 0; i < 60; i++) { w.propsDirty = true; await T.sleep(60); } await T.settle(20000); await T.sleep(600); T.auto(false); T.draw(.0001); const c = {}; w.root.traverse(o => { if (o.isInstancedMesh && o.visible && o.count) c[o.name || o.material?.name] = (c[o.name || o.material?.name] || 0) + o.count; }); window.CNT = c; return T.r.domElement.toDataURL('image/png'); }"""
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=vulkan", "--enable-features=Vulkan", "--disable-vulkan-surface", "--ignore-gpu-blocklist", "--enable-gpu"]); g = b.new_page(viewport=dict(width=1000, height=600)); g.on("console", lambda m: print("browser", m.text[:200]) if m.type == "error" and "404" not in m.text else None)
    g.goto(f"http://127.0.0.1:8091/web/t.html?hour={hour}&cam={x},{y},{ground(x, y) + h},{yaw},{pitch}"); g.wait_for_function("window.ready", timeout=60000); g.evaluate("T.settle(40000)"); I = {}
    for m in ("lod0", "lod1", "lod0", "lod1", "none", "pics", "real"):
        I[m] = np.asarray(Image.open(io.BytesIO(base64.b64decode(g.evaluate(JS, m).split(",")[1]))).convert("RGB")).astype(float)
        if m in ("lod0", "lod1", "pics"): print(m, g.evaluate("JSON.stringify(Object.fromEntries(Object.entries(CNT).filter(([k]) => /leaf|bark|tree/.test(k))))")[:200])
    print("stats", g.evaluate("JSON.stringify(T.world.stats)")[:300]); b.close()
lin = lambda a: (a / 255) ** 2.2
for m in ("lod0", "lod1", "pics", "real"): k = np.abs(I[m] - I["none"]).max(-1) > 10; c = lin(I[m])[k].mean(0); print(f"{m}: tree pixels {k.mean():.3f}, linear rgb {c.round(4)}, brightness {c @ [.2126, .7152, .0722]:.4f}, r/g {c[0] / c[1]:.3f}, b/g {c[2] / c[1]:.3f}")
W = np.vstack([np.hstack([I["lod0"], I["lod1"]]), np.hstack([I["pics"], I["real"]])]).astype(np.uint8); Image.fromarray(W).save(out, quality=88)
