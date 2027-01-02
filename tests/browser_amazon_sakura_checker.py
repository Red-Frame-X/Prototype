"""Playwright と Chromium で実行するサクラチェッカーの手動回帰テスト。"""

import unittest
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

SCRIPT = Path(__file__).resolve().parents[1] / "UserScript/amazon-sakura-checker-enhancer.user.js"
SCORE = '<div class="item-rating"><span>72%</span></div>'


class SakuraCheckerTest(unittest.TestCase):
    def setUp(self):
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch(executable_path=which("chromium"))
        self.addCleanup(browser.close)
        self.page = browser.new_page()
        self.page.route("**/*", lambda route: route.abort())
        self.page.set_content('<div id="centerCol" data-asin="B000000001"></div>')

    def check_score(self, html, expected, trigger_load=True):
        page = self.page
        page.evaluate("""html => {
            window.calls = [];
            window.GM_xmlhttpRequest = request => {
                calls.push(request.url);
                request.onload({status: 200, responseText: html});
            };
        }""", html)
        page.add_script_tag(path=str(SCRIPT))
        if trigger_load:
            page.evaluate("window.dispatchEvent(new Event('load'))")
        score = page.locator(".sakuraCheckerEmbed strong + span")
        self.assertEqual(score.inner_text(timeout=3000), expected)
        page.evaluate("document.body.append(document.createElement('div'))")
        page.wait_for_timeout(500)  # MutationObserver の遅延処理後も重複しないこと
        self.assertEqual(page.locator(".sakuraCheckerEmbed").count(), 1)
        self.assertEqual(page.evaluate("calls"), ["https://sakura-checker.jp/search/B000000001"])

    def test_after_load_without_dom_changes(self):
        self.check_score(SCORE, "72%", trigger_load=False)

    def test_text_score(self):
        self.check_score(SCORE, "72%")

    def test_image_score(self):
        self.check_score('<div class="image sakura-rating"><img src="lv72.png"></div>', "72%")

    def test_unknown_score(self):
        self.check_score("<div></div>", "？")


if __name__ == "__main__":
    unittest.main()
