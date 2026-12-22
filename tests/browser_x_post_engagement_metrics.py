"""PlaywrightとChromiumで実行する、通信不要のDOM回帰テスト。"""

from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

SCRIPT = Path(__file__).resolve().parents[1] / "UserScript/x-post-engagement-metrics.user.js"
POST = """
<article data-testid="tweet"><a href="/demo/status/1"><time></time></a>
<div role="group">
<button data-testid="reply" aria-label="25 件の返信。返信する"></button>
<button data-testid="retweet" aria-label="50 件のリポスト件。リポスト"></button>
<button data-testid="like" aria-label="350 件のいいね。いいねする"></button>
<a href="/demo/status/1/analytics" aria-label="12,500 views">1.2万</a>
<button data-testid="bookmark" aria-label="12 bookmarks"></button>
</div></article>
"""
PANEL = "[data-rfx-metrics]"


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(viewport={"width": 320, "height": 640})
        errors = []
        page.on("pageerror", lambda error: errors.append(error))
        page.route("**/*", lambda route: route.fulfill(
            body='<meta charset="utf-8"><main id="react-root"></main>', content_type="text/html"))
        page.goto("https://x.com/home")
        page.add_script_tag(path=str(SCRIPT))
        main = page.locator("main")
        box = page.locator(PANEL)

        def check(*parts):
            page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            assert box.count() == 1
            actual = box.inner_text()
            assert all(part in actual for part in parts), actual

        for content in ("", "<img>", "<video></video>", '<div role="link">' + POST + "</div>",
                        "リポスト", "返信先", "固定", "広告"):
            main.evaluate("(m, html) => m.innerHTML = html", POST.replace("<a ", content + "<a ", 1))
            check("表示 12,500", "公開反応 425", "3.40%", "保存 12")
        for bg, fg in [("white", "black"), ("#15202b", "white"), ("black", "white")]:
            page.evaluate("css => document.body.style.cssText = css", f"background:{bg};color:{fg}")
            assert box.evaluate("""e => e.scrollWidth <= e.clientWidth &&
                getComputedStyle(e).textAlign === 'right' &&
                getComputedStyle(e).color === getComputedStyle(document.body).color""")
        page.evaluate("""() => {
          history.pushState({}, '', '/search?q=test');
          const like = document.querySelector('[data-testid=like]');
          like.dataset.testid = 'unlike';
          like.ariaLabel = '351 Likes. Liked';
          const rp = document.querySelector('[data-testid=retweet]');
          rp.dataset.testid = 'unretweet';
          rp.ariaLabel = '51 Reposts. Reposted';
        }""")
        check("公開反応 427", "3.42%")
        link = page.locator("a[href$=analytics]")
        for value, expected in [("0", "0"), ("1234", "1,234"), ("1.2K", "約1,200"),
                                ("1.2M", "約1,200,000"), ("1.2万", "約12,000"),
                                ("1.2億", "約120,000,000"), ("999999999999", "999,999,999,999")]:
            link.evaluate("(a, n) => {a.removeAttribute('aria-label'); a.textContent = n}", value)
            check("表示 " + expected, "公開反応率 —" if value == "0" else "%")
        page.evaluate("""() => {
          document.querySelector('time').parentNode.href = '/demo/status/2';
          document.querySelector('[data-testid=reply]').remove();
        }""")
        check("表示 —", "公開反応 —", "公開反応率 —")
        page.locator('[role=group]').evaluate("e => e.remove()")
        box.wait_for(state="detached")
        main.evaluate("""(m, html) => {
          for (let i=0; i<100; i++) {
            m.insertAdjacentHTML('beforeend', html);
            if (m.children.length > 10) m.firstElementChild.remove();
          }
        }""", POST)
        page.wait_for_function("document.querySelectorAll('[data-rfx-metrics]').length === 10")
        main.evaluate("(m, html) => m.innerHTML = html", POST)
        page.evaluate("""() => {
          history.pushState({}, '', '/demo/status/1');
          const link = document.querySelector('a[href$=analytics]');
          link.removeAttribute('aria-label');
          link.textContent = '40 件の表示';
        }""")
        check("表示 40")
        page.evaluate("""() => {
          history.pushState({}, '', '/home');
          document.querySelector('a[href$=analytics]').remove();
        }""")
        check("表示 約40")
        page.evaluate("() => document.querySelector('time').parentNode.href = '/demo/status/2'")
        check("表示 —")
        page.route("**/i/api/graphql/**", lambda route: route.fulfill(
            json={"data": {"tweet": {"__typename": "Tweet", "rest_id": "2",
                                     "views": {"count": "1000"}}}}))
        page.evaluate("() => fetch('/i/api/graphql/demo/Timeline').then(r => r.json())")
        page.wait_for_function("document.querySelector('[data-rfx-metrics]').textContent.includes('表示 1,000')")
        check("表示 1,000", "公開反応率 42.50%")
        page.evaluate("() => document.querySelector('time').parentNode.href = '/demo/status/3'")
        check("表示 —")
        # 通信を捕捉できず、返信の操作バーにも表示回数がない場合。
        page.evaluate("""() => {
          const article = document.querySelector('article');
          article.__reactFiber$demo = {return: {memoizedProps: {
            tweet: {id_str: '3', views: {count: '2500'}}
          }}};
          article.querySelector('time').parentNode.href = '/reply/status/3';
        }""")
        check("表示 2,500", "公開反応率 17.00%")
        page.locator('[role=group]').evaluate("e => e.ariaLabel = '5,000 views'")
        check("表示 5,000", "公開反応率 8.50%")
        page.evaluate("""() => {
          document.querySelector('[role=group]').removeAttribute('aria-label');
          document.querySelector('time').parentNode.href = '/reply/status/4';
        }""")
        check("表示 —", "公開反応率 —")
        # 通信中断後に同じXHRを再利用しても、成功応答を一度だけ読む。
        reads = page.evaluate("""async () => {
          const xhr = new XMLHttpRequest();
          const url = '/i/api/graphql/demo/Timeline';
          let reads = 0;
          Object.defineProperty(xhr, 'response', {get() {
            reads++;
            return {tweet: {__typename: 'Tweet', rest_id: '4', views: {count: '850'}}};
          }});
          xhr.open('GET', url);
          xhr.send();
          xhr.abort();
          xhr.open('GET', url);
          xhr.responseType = 'json';
          await new Promise((resolve, reject) => {
            xhr.onloadend = resolve;
            xhr.onerror = reject;
            xhr.send();
          });
          return reads;
        }""")
        assert reads == 1, reads
        check("表示 850", "公開反応率 50.00%")
        page.evaluate("""() => {
          const now = Date.now();
          Date.now = () => now + 300000;
          document.querySelector('time').parentNode.href = '/demo/status/4';
        }""")
        check("表示 —")
        page.evaluate("() => document.querySelector('time').parentNode.href = '/demo/status/1'")
        check("表示 —")
        main.evaluate("(m, html) => m.innerHTML = html", POST)
        for raw, expected in [("1", "1"), ("999", "999"), ("1,000", "1,000"),
                              ("12,345", "12,345"), ("1K", "約1,000"), ("1.5M", "約1,500,000"),
                              ("1万", "約10,000"), ("1億", "約100,000,000"),
                              ("1.5億", "約150,000,000"), ("", "—"), ("-1", "—"),
                              ("1,23", "—"), ("9007199254740992", "—")]:
            link.evaluate("(a, n) => {a.removeAttribute('aria-label'); a.textContent = n}", raw)
            check("表示 " + expected + " ｜")
        page.evaluate("""() => {
          history.pushState({}, '', '/demo/status/1');
          const a = document.querySelector('a[href$=analytics]');
          a.ariaLabel = '1.2K views';
          a.textContent = '1,234 views';
        }""")
        check("表示 1,234", "公開反応率 34.44%")
        page.evaluate("""() => {
          document.querySelector('a[href$=analytics]').remove();
          const article = document.querySelector('article');
          Object.defineProperty(article, '__reactFiber$broken', {get() { throw Error(); }});
          article.querySelector('time').parentNode.href = '/demo/status/5';
        }""")
        check("表示 —", "公開反応 425")
        # document-startで読み込み、257件のうち最古の1件だけが失効することを確認。
        page.add_init_script(path=str(SCRIPT))
        page.evaluate("() => history.replaceState({}, '', '/home')")
        page.reload()
        main.evaluate("(m, html) => m.innerHTML = html", POST)
        link.evaluate("a => a.remove()")
        check("表示 —")
        page.route("**/i/api/graphql/demo/Batch", lambda route: route.fulfill(json=[
            {"__typename": "Tweet", "rest_id": str(i), "views": {"count": str(i * 10)}}
            for i in range(257, 0, -1)
        ]))
        assert page.evaluate("""async () => {
          const response = await fetch('/i/api/graphql/demo/Batch');
          return (await response.json()).length;
        }""") == 257
        page.evaluate("() => document.querySelector('time').parentNode.href = '/demo/status/257'")
        page.wait_for_function("document.querySelector('[data-rfx-metrics]').textContent.includes('表示 2,570')")
        for post_id, expected in [(2, "20"), (1, "—")]:
            page.evaluate("id => document.querySelector('time').parentNode.href = '/demo/status/' + id", post_id)
            check("表示 " + expected + " ｜")
        page.route("**/i/api/graphql/demo/Invalid", lambda route: route.fulfill(body="invalid"))
        assert page.evaluate("() => fetch('/i/api/graphql/demo/Invalid').then(r => r.text())") == "invalid"
        check("表示 —")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    run()
