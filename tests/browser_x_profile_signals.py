"""手動のDOM回帰テスト。PlaywrightとChromiumを用意して実行する。"""

from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

SCRIPT = Path(__file__).resolve().parents[1] / "UserScript/x-profile-signals.user.js"
FIXTURE = """
<html lang="ja"><body><main>
<a role="tab" aria-selected="true" href="/demo/followers"></a>
<section><ul><li><div role="link" data-href="/sample">
<a href="/sample"><div dir="auto">投資</div></a><a href="/sample">@sample</a>
<button data-slot="xds-button" aria-label="@sample"></button>
<div dir="auto" id="bio">公式ＬＩＮＥ 投資 &lt;b&gt;🌸</div>
</div></li></ul></section></main></body></html>
"""


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(viewport={"width": 360, "height": 720})
        errors = []
        page.on("pageerror", lambda error: errors.append(error))
        page.route("**/*", lambda route: route.fulfill(body=FIXTURE, content_type="text/html; charset=utf-8"))
        page.goto("https://x.com/demo/followers")
        page.evaluate("""() => {
          window.GM_getValue = () => 4;
          window.GM_setValue = (_, n) => window.saved = n;
          window.GM_registerMenuCommand = (name, fn) => {
            if (!name.includes('しきい値')) throw new Error('Unexpected menu: ' + name);
            window.menu = fn;
          };
          window.GM_addValueChangeListener = (_, fn) => window.changed = fn;
          window.prompt = () => '6';
        }""")
        page.add_script_tag(path=str(SCRIPT))
        bar = page.locator("[data-rfx-signals]")
        bar.wait_for(timeout=3000)
        assert "要確認 4点" in bar.inner_text()
        assert bar.locator("mark").count() == 2
        assert page.locator("#bio b").count() == 0
        page.evaluate("menu()")
        assert page.evaluate("saved") == 6 and "要確認" not in bar.inner_text()
        page.evaluate("changed('', 6, 4, true)")
        assert "要確認" in bar.inner_text()
        toggle = bar.locator("button")
        toggle.press("Enter")
        assert "点" not in bar.inner_text()
        toggle.click()
        assert "4点" in bar.inner_text()
        # 表示名の「投資」2点を含む。同じ分類の重複と注意喚起、URLの扱いを確認。
        for bio, score, terms in [
            ("セフレ募集 🔞動画販売 詳細はDM", 6, ["セフレ募集", "🔞動画販売", "詳細はDM"]),
            ("ＦＸ自動売買 Ｌ・Ｉ・Ｎ・Ｅ追\u200b加", 4, ["FX自動売買", "L・I・N・E追加"]),
            ("ホワイトな高額案件 テレグラムで連絡", 6, ["ホワイトな高額案件", "テレグラムで連絡"]),
            ("必ずもうかる 必ず儲けが出ます", 6, ["必ずもうかる", "必ず儲けが出ます"]),
            ("即日即金 海外で儲かる仕事", 4, ["即金", "海外で儲かる仕事"]),
            ("電子マネーカードのコード番号を送って", 6, ["電子マネーカードのコード番号を送って"]),
            ("🌱Xアカウント販売 Twitterアカウント販売", 3, ["Xアカウント販売", "Twitterアカウント販売"]),
            ("必ずもうかるわけではない", 2, []),
            ("FXアカウント販売", 2, []),
            ("必ず儲かりますという手口", 2, []),
            ("注意喚起 ホワイト案件", 2, []),
            ("BUY followers   📷", 3, ["BUY followers"]),
            ("원금 보장 保证收益 保證收益", 6, ["원금보장", "保证收益", "保證收益"]),
            ("💰配布中 高収入案件", 8, ["💰配布中", "高収入案件"]),
            ("詐欺に注意 現金プレゼント 副業", 4, ["副業"]),
            ("看護師 FX 🔞 rebuy followers https://example.org/セフレ募集", 2, []),
        ]:
            page.locator("#bio").evaluate("(el, s) => el.textContent = s", bio)
            page.wait_for_function("""expected => {
              const marks = [...document.querySelectorAll('[data-rfx-signals] mark')];
              return JSON.stringify(marks.map(m => m.textContent).sort()) === JSON.stringify(expected.sort());
            }""", arg=["投資", *terms], timeout=3000)
            assert f"{score}点" in bar.inner_text()
            if "Xアカウント販売" in terms:
                assert page.evaluate("""() => [...CSS.highlights.get('rfx-profile-terms')]
                  .some(range => range.toString() === 'Xアカウント販売' && range.startOffset === 2)""")
            if "セフレ募集" in terms:
                assert page.evaluate("""() => [...CSS.highlights.get('rfx-profile-terms')]
                  .some(range => range.toString() === 'セフレ募集')""")
        toggle.click()
        page.evaluate("document.querySelector('#bio').textContent = '現金配布'")
        page.get_by_text("要確認 6点", exact=False).wait_for(timeout=3000)
        page.evaluate("document.querySelector('button[data-slot]').setAttribute('aria-label', '@other')")
        bar.wait_for(state="detached", timeout=3000)
        page.evaluate("""() => {
          document.querySelector('button[data-slot]').setAttribute('aria-label', '@sample');
          const list = document.querySelector('ul');
          for (let i = 0; i < 30; i++) list.append(list.firstChild.cloneNode(true));
        }""")
        page.wait_for_function("document.querySelectorAll('[data-rfx-signals]').length === 31", timeout=3000)
        assert page.locator('[data-rfx-signals] + [role=link][data-href]').count() == 31
        page.evaluate("history.pushState({}, '', '/demo')")
        bar.first.wait_for(state="detached", timeout=3000)
        page.go_back()
        page.wait_for_function("document.querySelectorAll('[data-rfx-signals]').length === 31", timeout=3000)
        assert page.locator('[data-rfx-signals] + [role=link][data-href]').count() == 31
        # 登録月初から100日後に固定して、他の人のプロフィールへの遷移を検証する。
        page.evaluate("""() => {
          Date.now = () => Date.UTC(2026, 0, 1) + 100 * 86400000;
          history.pushState({}, '', '/Other');
          document.querySelector('main').innerHTML = `
            <div id="total"><span>1.2万</span><span> 件のポスト</span></div>
            <a href="/other/photo"></a><div>900件のポスト</div>
            <div style="display:flex;flex-wrap:nowrap">
              <a id="joined" href="/other/about?ref=profile">2026年1月からXを利用しています</a>
            </div>
            <article><div>123件のポスト</div></article>`;
        }""")
        average = bar.locator("strong")
        average.wait_for(timeout=3000)
        assert average.text_content() == "1日平均 約120.00件/日"
        assert "シャドウバン：0%（判定不能）" in bar.inner_text()
        assert bar.locator('[role="meter"]').get_attribute('aria-valuetext') == '0%（判定不能）'
        page.evaluate("""() => {
          const node = document.querySelector('#joined');
          node.__reactFiber$fixture = {memoizedProps: {user: {
            screen_name: 'other', possibly_sensitive: true,
            profile_interstitial_type: '', has_graduated_access: false,
            withheld_in_countries: ['JP']
          }}};
          node.setAttribute('aria-label', 'updated');
        }""")
        page.get_by_text("シャドウバン：100%（参考スコア）／リーチ制限の可能性／地域制限あり", exact=True).wait_for(timeout=3000)
        meter = bar.locator('[role="meter"]')
        assert meter.get_attribute("aria-valuenow") == "100"
        assert meter.locator("div").evaluate("(el) => el.style.width") == "100%"
        for sensitive, access, score in [(True, True, 80), (False, False, 20), (False, True, 0)]:
            page.evaluate("""([sensitive, access]) => {
              const node = document.querySelector('#joined');
              Object.assign(node.__reactFiber$fixture.memoizedProps.user, {
                possibly_sensitive: sensitive, has_graduated_access: access
              });
              node.setAttribute('aria-label', String(sensitive) + String(access));
            }""", [sensitive, access])
            page.get_by_text(f"シャドウバン：{score}%（参考スコア）", exact=False).wait_for(timeout=3000)
            assert meter.get_attribute("aria-valuenow") == str(score)
            assert meter.locator("div").evaluate("(el) => el.style.width") == f"{score}%"
        page.evaluate("""() => {
          const node = document.querySelector('#joined');
          node.__reactFiber$fixture.memoizedProps.user.screen_name = 'different';
          node.setAttribute('aria-label', 'changed');
        }""")
        page.get_by_text("シャドウバン：0%（判定不能）", exact=True).wait_for(timeout=3000)
        assert meter.get_attribute('aria-valuenow') == '0'
        assert meter.get_attribute('aria-valuetext') == '0%（判定不能）'
        assert meter.locator('div').evaluate('(el) => el.style.width') == '0%'
        for width in (360, 1280):
            page.set_viewport_size({"width": width, "height": 720})
            joined_box = page.locator("#joined").bounding_box()
            assert bar.bounding_box()["y"] >= joined_box["y"] + joined_box["height"]
            assert bar.locator("span").first.bounding_box()["y"] < average.bounding_box()["y"]
        page.set_viewport_size({"width": 360, "height": 720})
        for tab in ("with_replies", "retweets", "reposts", "media"):
            page.evaluate("""tab => {
              history.pushState({}, '', '/Other/' + tab);
              if (tab === 'media') {
                document.querySelector('#total').textContent = '30件のメディア';
                document.querySelector('#joined').replaceWith(document.querySelector('#joined').cloneNode(true));
              }
            }""", tab)
            page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())))")
            assert bar.count() == 1, tab
            assert "総ポスト数（X表示）：約12,000件" in bar.inner_text()
            assert bar.locator('a').count() == 0
            assert average.text_content() == "1日平均 約120.00件/日"
        page.evaluate("history.pushState({}, '', '/visitor/media')")
        bar.wait_for(state="detached", timeout=3000)
        page.evaluate("""() => {
          document.querySelector('a[href="/other/photo"]').href = '/visitor/photo';
          document.querySelector('#joined').href = '/visitor/about';
        }""")
        bar.wait_for(timeout=3000)
        assert average.count() == 0
        page.evaluate("document.querySelector('#joined').href = '/other/about'")
        page.evaluate("history.pushState({}, '', '/visitor')")
        bar.wait_for(state="detached", timeout=3000)
        page.evaluate("""() => {
          document.querySelector('main').innerHTML = `
            <div id="total">1,250 posts</div><a href="/visitor/photo"></a>
            <span data-testid="UserJoinDate">Joined January 2026</span>
            <a href="/visitor/following"></a>`;
        }""")
        average.wait_for(timeout=3000)
        assert average.text_content() == "1日平均 約12.50件/日"
        page.evaluate("document.querySelector('#total').textContent = '6,082件のポスト'")
        page.get_by_text("総ポスト数（X表示）：6,082件", exact=True).wait_for(timeout=3000)
        for count, expected in [('12K posts', '120.00'), ('0 posts', '0.00'), ('1 post', '0.01')]:
            page.evaluate("s => document.querySelector('#total').textContent = s", count)
            page.wait_for_function("n => document.querySelector('[data-rfx-signals] strong')?.textContent.includes(n)",
                                   arg=expected, timeout=3000)
        page.evaluate("document.querySelector('#total').textContent = '1,2 posts'")
        average.wait_for(state="detached", timeout=3000)
        assert bar.locator('a').count() == 0
        assert "取得できません" in bar.inner_text()
        assert bar.locator("details").count() == 0
        page.evaluate("""() => {
          document.querySelector('main').insertAdjacentHTML('beforeend',
            '<article><div data-testid="tweetText">高額案件 詳細はDM</div></article>');
        }""")
        page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())))")
        assert "取得できません" in bar.inner_text()
        assert bar.locator("details, mark, a").count() == 0
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    run()
