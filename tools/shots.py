"""Render service on 127.0.0.1:8091: serves the project folder and turns JSON jobs into pictures with a few GPU browser pages."""
import asyncio, json, os, base64, mimetypes, urllib.parse
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); N = 5
async def main():
    pw = await async_playwright().start(); pages = asyncio.Queue()
    async def fresh():
        b = await pw.chromium.launch(args=["--use-angle=vulkan", "--enable-features=Vulkan", "--disable-vulkan-surface", "--ignore-gpu-blocklist", "--enable-gpu"]); p = await b.new_page(); p.logs = []; p.on("console", lambda m: p.logs.append(m.text) if m.type in ("error", "warning") else None); p.n = 0; await p.goto("http://127.0.0.1:8091/web/shot.html"); await p.wait_for_function("window.ready"); return p
    async def serve(rd, wr):
        try:
            line = (await rd.readline()).decode().split(); n = 0
            while (h := (await rd.readline()).decode().strip()):
                if h.lower().startswith("content-length:"): n = int(h[15:])
            body, code, ct = b"", 200, "application/json"
            if line[0] == "POST":
                j = json.loads(await rd.readexactly(n)); p = await pages.get()
                try: p.logs.clear(); r = await asyncio.wait_for(p.evaluate("j=>window.render(j)", j), 90); p.n += 1; r["log"] = [l for l in p.logs if "MISSING MATERIAL" not in l and "GPU stall" not in l][:8]; body = json.dumps(r).encode()
                except Exception as e: code, body, p.n = 500, json.dumps({"error": str(e)[:900], "log": p.logs[:8]}).encode(), 999
                if p.n > 150: 
                    try: await p.context.browser.close()
                    except Exception: pass
                    p = await fresh()
                pages.put_nowait(p)
            else:
                u = urllib.parse.unquote(line[1].split("?")[0]); f = next((q for q in (os.path.realpath(d + u) for d in (ROOT, "/srv/krasno", "/srv/krasno/site")) if q.startswith(("/srv/krasno/project/", "/srv/krasno/work/", "/srv/krasno/site/")) and os.path.isfile(q)), None)
                if f: body = open(f, "rb").read(); ct = {".js": "text/javascript", ".glb": "model/gltf-binary"}.get(os.path.splitext(f)[1]) or mimetypes.guess_type(f)[0] or "application/octet-stream"
                else: code = 404
            wr.write(f"HTTP/1.1 {code} X\r\nContent-Type: {ct}\r\nContent-Length: {len(body)}\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n".encode() + body); await wr.drain()
        except Exception as e: print("req", e, flush=True)
        finally: wr.close()
    s = await asyncio.start_server(serve, "127.0.0.1", 8091, limit=2**26)
    for _ in range(N): pages.put_nowait(await fresh())
    print("ready", flush=True); await s.serve_forever()
asyncio.run(main())
