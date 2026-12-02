import asyncio, pathlib
HERE=pathlib.Path(__file__).resolve().parent
PAGE=(HERE.parent/'dist'/'vocal-pitch-trainer.html').as_uri()
WAV=str(HERE/'fixtures'/'c4.wav')
OUT=HERE/'out';OUT.mkdir(exist_ok=True)
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(channel='chrome',headless=True,args=['--no-sandbox','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--use-file-for-fake-audio-capture='+WAV,'--autoplay-policy=no-user-gesture-required'])
        pg=await (await b.new_context(viewport={'width':1100,'height':1000})).new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
        await pg.goto(PAGE)
        await pg.wait_for_function('pianoSamples.length>0',timeout=20000)
        await pg.click('#demoBtn')
        st=lambda: pg.evaluate("[SPAN,pitchZ,vOff,viewT,secA,secB,running,$('loopOn').checked,$('guide').checked]")
        print('init',await st())
        await pg.keyboard.press('+'); await pg.keyboard.press('+'); print('zoom in',await st())
        await pg.keyboard.press('-'); print('zoom out',await st())
        await pg.keyboard.press('ArrowUp'); await pg.keyboard.press('ArrowUp'); print('pitch zoom',await st())
        await pg.keyboard.press('Alt+ArrowUp'); print('pan',await st())
        await pg.screenshot(path=str(OUT/'t_zoom.png'))
        await pg.keyboard.press('ArrowRight'); print('scroll',await st())
        await pg.keyboard.press('['); await pg.keyboard.press('ArrowRight');await pg.keyboard.press('ArrowRight'); await pg.keyboard.press(']'); print('section',await st())
        await pg.keyboard.press('l'); await pg.keyboard.press('m'); print('toggles',await st())
        await pg.keyboard.press('0'); print('reset',await st())
        await pg.keyboard.press('ArrowUp')
        await pg.keyboard.press(' '); await pg.wait_for_timeout(3500); print('running',await st())
        await pg.screenshot(path=str(OUT/'t_zoom_run.png'))
        await pg.keyboard.press(' '); await pg.wait_for_timeout(500); print('stopped',await st(), 'results:',await pg.evaluate("!$('results').hidden"))
        await pg.click('#zTimeIn'); await pg.click('#zPitchIn'); await pg.click('#zReset'); print('buttons',await st())
        # ctrl wheel
        box=await pg.eval_on_selector('#cv','e=>{const r=e.getBoundingClientRect();return [r.x+300,r.y+150]}')
        await pg.mouse.move(*box); await pg.keyboard.down('Control'); await pg.mouse.wheel(0,-200); await pg.keyboard.up('Control'); print('ctrl wheel',await st())
        # typing in input must not trigger
        await pg.fill('#secFrom','1'); await pg.focus('#secFrom'); await pg.keyboard.type('l '); print('typing safe',await st())
        print('errors',errs)
        await b.close()
asyncio.run(main())
