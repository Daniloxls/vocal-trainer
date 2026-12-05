"""PWA + teacher report check. Serves the repo root on localhost from inside the script (service workers need http).
Run: python tests/e2e_pwa.py   (needs: pip install playwright; uses Microsoft Edge or Chrome)"""
import asyncio, functools, http.server, json, pathlib, shutil, tempfile, threading, time
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'tests' / 'out'; OUT.mkdir(exist_ok=True)

SERVE = pathlib.Path(tempfile.mkdtemp(prefix='vpt-pwa-'))  # a copy, so the test can publish a 'new version'
for n in ('index.html', 'sw.js', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png'):
    shutil.copy(ROOT / n, SERVE / n)
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(SERVE))
handler.log_message = lambda *a, **k: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://localhost:{PORT}/'

now = int(time.time() * 1000); day = 86400000
LOG = [{'ts': now - i * day // 2, 'type': 'warmup' if i % 3 == 0 else 'song',
        'title': '' if i % 3 == 0 else ('Just A Man' if i % 2 else 'Maria'),
        'acc': 0.4 + 0.04 * (10 - i) / 2, 'passes': 2, 'secs': 600} for i in range(10)]
RANGE = {'ts': now, 'comf': {'low': 52, 'high': 72}, 'ext': {'low': 48, 'high': 77}}

async def main():
    async with async_playwright() as p:
        for ch in ('msedge', 'chrome'):
            try:
                b = await p.chromium.launch(channel=ch, headless=True); break
            except Exception:
                b = None
        assert b, 'no Edge/Chrome found'
        ctx = await b.new_context(viewport={'width': 420, 'height': 900})
        pg = await ctx.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(BASE + 'index.html')
        await pg.wait_for_function('pianoSamples.length>0', timeout=20000)
        state = await pg.evaluate('navigator.serviceWorker.ready.then(r=>r.active.state)')
        man = await pg.evaluate("fetch('manifest.webmanifest').then(r=>r.json()).then(j=>j.name+' / '+j.icons.length+' icons')")
        print('service worker:', state, '| manifest:', man)
        await pg.reload(); await pg.wait_for_timeout(500)
        await ctx.set_offline(True)
        await pg.reload(); await pg.wait_for_function('pianoSamples.length>0', timeout=20000)
        print('offline reload ok:', await pg.title())
        await ctx.set_offline(False)
        await pg.evaluate('([l,r])=>{localStorage.setItem("vpt-log",l);localStorage.setItem("vpt-range",r)}', [json.dumps(LOG), json.dumps(RANGE)])
        await pg.reload(); await pg.wait_for_function('pianoSamples.length>0', timeout=20000)
        await pg.click('#tabBtn-log'); await pg.click('#rpGen')
        print(await pg.inner_text('#rpText'))
        await pg.screenshot(path=str(OUT / 'report.png'), full_page=True)
        async with pg.expect_download() as d:
            await pg.click('#rpDl')
        dl = await d.value
        print('download:', dl.suggested_filename)
        # new version: change sw.js, ask the browser to check, expect the reload bar
        assert await pg.evaluate("document.getElementById('updBar').hidden") is True
        (SERVE / 'sw.js').write_text((SERVE / 'sw.js').read_text() + '\n// v2\n')
        await pg.evaluate("navigator.serviceWorker.ready.then(r=>r.update())")
        await pg.wait_for_function("!document.getElementById('updBar').hidden", timeout=15000)
        print('update bar shown after new sw.js')
        print('errors:', errs)
        await b.close()
    srv.shutdown(); shutil.rmtree(SERVE, ignore_errors=True)

asyncio.run(main())
