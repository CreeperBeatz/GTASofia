"""Same as ./ks, but renders in a fresh browser page (newest shaders) instead of the shared render service. kit_shot.py shot --prop ..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
from ks import cli
S = {}
def post(j):
    if not S:
        S["w"] = sync_playwright().start(); S["b"] = S["w"].chromium.launch(args=["--use-angle=vulkan", "--enable-features=Vulkan", "--disable-vulkan-surface", "--ignore-gpu-blocklist", "--enable-gpu"]); p = S["p"] = S["b"].new_page(); p.logs = []; p.on("console", lambda m: p.logs.append(m.text) if m.type in ("error", "warning") else None); p.goto("http://127.0.0.1:8091/web/shot.html"); p.wait_for_function("window.ready")
    p = S["p"]; p.logs.clear(); r = p.evaluate("j=>window.render(j)", j); r["log"] = [l for l in p.logs if "GPU stall" not in l][:8]; return r
cli.post = post; cli.main()
if S: S["b"].close(); S["w"].stop()
