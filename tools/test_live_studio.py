"""Optional live packaged Studio smoke test. Requires Playwright and Chromium."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tests.compare_releases import Studio,HEADINGS
from tools.build_dist import build
from playwright.sync_api import sync_playwright,expect

def main():
    with ExitStack() as stack:
        folder=Path(stack.enter_context(TemporaryDirectory(prefix='ahab-live-')))
        archive=folder/'runtime.zip';build(archive)
        with ZipFile(archive) as z:z.extractall(folder)
        studio=Studio(folder/'ahab-ui');studio.start(stack)
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=sys.argv[1] if len(sys.argv)>1 else None,args=['--no-sandbox']);page=browser.new_page(accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(studio.url)
            expect(page.locator('#status')).to_have_text('Ready');page.locator('button[data-family="mail"][data-gen="2"]').click();page.locator('#size').select_option('64');page.locator('#options summary').click();page.locator('#count').fill('1');page.locator('#count').press('Tab');page.locator('#masts').check();page.locator('#generate').click();expect(page.locator('#status')).to_contain_text('Complete · 1 candidates',timeout=120000);expect(page.locator('.candidate')).to_have_count(1)
            assert page.evaluate('!!items[0].recipe.house_graph.mail_cargo')
            page.locator('[data-inspect="0"]').click();expect(page.locator('#inspectImages img').first).to_be_visible(timeout=120000);assert page.evaluate('Object.keys(items[0].inspection.images).length')==8;page.locator('#close').click()
            before=page.evaluate('items[0].run');page.locator('[data-reroll="0"]').click();expect(page.locator('#status')).to_contain_text('Reroll complete',timeout=120000);assert page.evaluate('items[0].run')!=before
            page.locator('[data-select="0"]').check()
            with page.expect_download(timeout=120000) as dl:page.locator('#export').click()
            with ZipFile(dl.value.path()) as z:
                assert z.testzip() is None
                manifest=json.loads(z.read('manifest.json'));assert set(manifest['items'][0]['production_images'])==HEADINGS
            assert not errors,errors;browser.close();print('PASS live packaged Chromium: Gen 2 mail generation, eight-heading inspection, reroll, export ZIP.',flush=True)
if __name__=='__main__':main()
