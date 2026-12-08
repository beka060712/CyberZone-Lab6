"""Capture actual evidence HTML, public GitHub runs, and the SQLite-backed UI."""
import json
import sys
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from cyberzone import create_app
BASE=ROOT/'docs/lab8'
with sync_playwright() as driver:
    exe=next((str(p) for p in [Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
                              Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')] if p.exists()),None)
    browser=driver.chromium.launch(executable_path=exe)
    page=browser.new_page(viewport={'width':1240,'height':920},device_scale_factor=1)
    for html in (BASE/'evidence').glob('*.html'):
        page.goto(html.as_uri())
        page.locator('main').screenshot(path=str(BASE/'screens'/('evidence-'+html.stem+'.png')))
    if '--evidence-only' in sys.argv:
        browser.close()
        raise SystemExit(0)
    ci=BASE/'verification/ci-runs.json'
    if ci.exists():
        for run in json.loads(ci.read_text(encoding='utf-8-sig')):
            page.goto(run['html_url'],wait_until='domcontentloaded',timeout=60000)
            page.get_by_text('Status',exact=True).first.wait_for(timeout=30000)
            page.wait_for_load_state('networkidle')
            page.screenshot(path=str(BASE/'screens'/('github-'+run['label']+'.png')),full_page=False)
    app=create_app({'DATABASE_PATH':ROOT/'instance/lab8-screen.sqlite3','LOG_DIR':ROOT/'instance/lab8-screen-logs'})
    server=make_server('127.0.0.1',0,app,threaded=True)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        base=f'http://127.0.0.1:{server.server_port}'
        for name,path in [('sqlite-home','/'),('sqlite-catalog','/computers')]:
            page.goto(base+path,wait_until='networkidle')
            page.screenshot(path=str(BASE/'screens'/(name+'.png')))
        page.goto(base+'/login')
        page.locator('[name=email]').fill('admin@club.test')
        page.locator('[name=password]').fill('CyberZone5!')
        page.get_by_role('button',name='Кіру',exact=True).click()
        page.wait_for_load_state('networkidle')
        page.screenshot(path=str(BASE/'screens'/'sqlite-admin.png'))
    finally:
        server.shutdown();server.server_close();thread.join();app.extensions['repository'].close()
        browser.close()
print('Screenshots captured.')
