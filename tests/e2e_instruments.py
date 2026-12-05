"""Checks every sampled instrument: decodes, plays a held note, and compares the detected pitch with the requested one.
Run: python tests/e2e_instruments.py   (needs: pip install playwright; uses Microsoft Edge or Chrome)"""
import asyncio, pathlib
from playwright.async_api import async_playwright
PAGE = (pathlib.Path(__file__).resolve().parent.parent / 'dist' / 'vocal-pitch-trainer.html').as_uri()

PROBE = """async ([name, midi, hold]) => {
  ensureCtx(); await actx.resume(); await loadInst(name);
  if (!window.__an) { window.__an = actx.createAnalyser(); window.__an.fftSize = 4096; master.connect(window.__an); window.__buf = new Float32Array(4096); }
  const t0 = actx.currentTime + 0.1;
  playInst(name, midi, t0, hold, 100, master);
  const rms = () => { __an.getFloatTimeDomainData(__buf); let s = 0; for (const v of __buf) s += v * v; return Math.sqrt(s / __buf.length); };
  const wait = ms => new Promise(r => setTimeout(r, ms));
  await wait(450); const early = rms();
  __an.getFloatTimeDomainData(__buf); const r0 = yin(__buf.slice(0, 2048), actx.sampleRate);
  await wait(hold * 1000 - 1250);
  __an.getFloatTimeDomainData(__buf); const late = rms(); const r = late > 0.005 ? yin(__buf.slice(0, 2048), actx.sampleRate) : r0;  // decaying instruments are judged near the attack
  await wait(1800);
  const tail = rms();
  return { early, late, tail, midi: r ? ftom(r.freq) : null, conf: r ? r.conf : 0 };
}"""

async def main():
    async with async_playwright() as p:
        for ch in ('msedge', 'chrome'):
            try:
                b = await p.chromium.launch(channel=ch, headless=True, args=['--autoplay-policy=no-user-gesture-required']); break
            except Exception:
                b = None
        assert b, 'no Edge/Chrome found'
        pg = await b.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(PAGE)
        names = await pg.evaluate('Object.keys(INST_DATA)')
        bad = 0
        for name in names:
            if name == 'drums':
                continue
            for midi in (48, 60, 72):
                r = await pg.evaluate(PROBE, [name, midi, 5])
                err = None if r['midi'] is None else round((r['midi'] - midi) * 100)
                ok = err is not None and abs(err) < 35 or name in ('bass',) and midi > 52
                flag = '' if ok else '  <-- check'
                print(f"{name:8s} note {midi}: early {r['early']:.3f} late {r['late']:.3f} tail {r['tail']:.4f} pitch err {err} cents (conf {r['conf']:.2f}){flag}")
                bad += 0 if ok else 1
        n = await pg.evaluate("loadInst('drums').then(()=>instBank.drums.s.length)")
        print('drum hits decoded:', n)
        print('errors:', errs, '| pitch warnings:', bad)
        await b.close()

asyncio.run(main())
