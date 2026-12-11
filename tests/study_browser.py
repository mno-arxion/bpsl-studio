"""Chromium end-to-end checks. Run from the project root with PYTHONPATH=."""
import json
import re
from pathlib import Path
from tempfile import gettempdir
from threading import Thread
from http.server import ThreadingHTTPServer

from playwright.sync_api import sync_playwright, expect
from app import Handler


def audit(page):
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            expect(page.locator('#source')).to_have_value(re.compile('PROCESS Procurement'))
            page.keyboard.press('Tab')
            expect(page.get_by_role('link',name='Skip to workspace')).to_be_focused()
            page.keyboard.press('Enter')
            expect(page.locator('#main')).to_be_focused()
            results = page.locator('#results')
            def run(action, expected):
                page.get_by_role('button', name=action, exact=True).click()
                expect(results).to_contain_text(expected)
            run('Check conformance', 'NON_CONFORMING')
            for status in ('CONFORMING', 'NON_CONFORMING', 'INCOMPLETE'):
                expect(results.get_by_role('cell',name=status,exact=True)).to_be_visible()
            with page.expect_download() as download:
                page.get_by_role('button', name='Export JSON').click()
            cases = json.loads(Path(download.value.path()).read_text(encoding='utf8'))['cases']
            assert [c['classification'] for c in cases] == ['CONFORMING','NON_CONFORMING','INCOMPLETE']
            assert cases[1]['violation']['position'] == 2
            page.screenshot(path=str(Path(gettempdir())/'bpsl-desktop.png'),full_page=True)
            run('Compile', 'Valid specification')
            run('Minimize DFA', 'Languages are equivalent')
            run('Trace PDA', 'Syntax accepted')
            run('Check conformance', 'CONFORMING')
            source = page.locator('#source')
            valid = source.input_value()
            source.fill(valid.replace(';','',1))
            run('Compile', 'Expected SEMICOLON')
            source.fill(valid)
            page.get_by_role('combobox', name='Format').select_option('csv')
            page.locator('#log').fill('case_id,event,sequence\nX,purchase,2\nX,approve,1\nX,pay,3\nX,complete,4')
            run('Check conformance','CONFORMING')
            expect(results.get_by_role('cell',name='CONFORMING',exact=True)).to_be_visible()
            page.get_by_role('combobox', name='Format').select_option('json')
            page.locator('#log').fill('[{"case_id":"X","events":["approve"]}]')
            run('Check conformance','INCOMPLETE')
            expect(results.get_by_role('cell',name='INCOMPLETE',exact=True)).to_be_visible()
            page.get_by_role('button',name='Automata lab').click()
            for action, expected in [('Build automata','Languages are equivalent'),
                                     ('Reduce DFA membership','Result'),
                                     ('Run Turing machine','ACCEPT'),
                                     ('Transform grammar','Cnf'),
                                     ('Construct graph','Satisfiable'),
                                     ('Run benchmark','Median (ms)')]:
                run(action,expected)
            page.get_by_label('Reduce transparency').check()
            assert page.locator('header').evaluate("(el) => getComputedStyle(el).backdropFilter") == 'none'
            page.set_viewport_size({'width':390,'height':844})
            page.emulate_media(color_scheme='dark')
            assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
            page.screenshot(path=str(Path(gettempdir())/'bpsl-mobile.png'),full_page=True)
        finally:
            server.shutdown()


if __name__ == '__main__':
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge')
        audit(browser.new_page(viewport={'width':1366,'height':900}))
        browser.close()
    print('Browser audit passed: 14 GUI operations, export, transparency fallback, and 390px dark layout.')
