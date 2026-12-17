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
            if (name.includes('危険度')) window.limitMenu = fn;
            else window.menu = fn;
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
        for width in (360, 1280):
            page.set_viewport_size({"width": width, "height": 720})
            joined_box = page.locator("#joined").bounding_box()
            assert bar.bounding_box()["y"] >= joined_box["y"] + joined_box["height"]
            assert bar.locator("summary").bounding_box()["y"] < average.bounding_box()["y"]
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
        page.set_default_timeout(3000)
        page.emulate_media(color_scheme="dark")
        page.evaluate("""() => {
          window.batch = rows => {
            document.querySelector('section')?.remove();
            const list = document.createElement('section');
            document.querySelector('main').append(list);
            for (const [id, body, extra = '', user = 'visitor', day = 9] of rows) {
              const row = document.createElement('article');
              row.dataset.href = '/' + user + '/status/' + id;
              row.innerHTML = `<a href="${row.dataset.href}"><time datetime="2026-04-${String(day).padStart(2,'0')}"></time></a>
                <div lang="ja"></div>${extra}`;
              row.querySelector('div').textContent = body;
              list.append(row);
            }
          };
          batch([]);
        }""")
        assert bar.locator("button").count() == 0
        title = bar.locator("summary")
        title.wait_for()
        assert "本人の投稿未確認" in title.inner_text()
        def badge_color():
            return title.locator("span").evaluate("el => getComputedStyle(el).backgroundColor")

        assert badge_color() == "rgb(7, 94, 174)"
        title.press("Enter")

        def batch(rows, expected):
            page.evaluate("rows => batch(rows)", rows)
            page.wait_for_function("""n => document.querySelector('[data-rfx-signals] summary')
                ?.textContent.includes('参考値・対象' + n + '件')""", arg=expected)

        # 本文専用属性がない7件。投稿者名や操作ボタンは数えない。
        page.evaluate("""() => {
          batch(Array.from({length: 7}, (_, i) => [i + 1, i ? '通常' : '@abc 殺すぞ']));
          document.querySelectorAll('article div[lang]').forEach(el => {
            el.removeAttribute('lang');
            el.dir = 'auto';
            el.insertAdjacentHTML('beforebegin', '<a href="/visitor"><div dir="auto">殺すぞ</div></a>');
          });
        }""")
        page.wait_for_function("document.querySelector('summary').textContent.includes('対象7件／検出1件')")
        assert "総ポスト数（確認下限）：7件以上" in bar.inner_text()
        assert "危険度：46%" in title.inner_text()
        page.evaluate("batch([]); window.prompt = () => '100'; limitMenu()")
        page.wait_for_function("document.querySelector('summary').textContent.includes('本人の投稿未確認')")
        neutral = [[i, "その意見には反対です"] for i in range(1, 6)]
        batch(neutral + [
            [1, neutral[0][1], '<span data-testid="socialContext">固定</span>'],
            [6, "お前は無能", "", "elsewhere"],
            [7, "お前は無能", '<span data-testid="socialContext">Reposted</span>'],
            [8, "お前は無能", '<span data-testid="promotedIndicator"></span>'],
            [9, "お前は無能", '<span data-testid="recommendation"></span>'],
            [10, "引用への反論", '<div role="link"><div lang="ja">殺すぞ</div></div>'],
            [11, "", "<video></video>"],
            [12, "ニュース：殺すぞ"], [13, "「殺すぞ」と言われた"], [14, "冗談だよ、殺すぞ"],
        ], 6)
        assert badge_color() == "rgb(7, 94, 174)"
        assert "0%" in title.inner_text() and "10/100" in bar.inner_text()
        assert bar.locator("a[data-held]").count() == 3
        evidence = bar.locator("a:not([data-held])")
        assert "文脈保留 3" in bar.inner_text() and evidence.count() == 0
        batch([[15, "@abc ＢＡＤ バ・カ バカ"]], 7)
        assert badge_color() == "rgb(250, 204, 21)"
        assert "21%" in title.inner_text() and evidence.count() == 1
        batch([[16, "@abc バ\u200bカ", "", "visitor", 1], [17, "@abc バ〇"]], 9)
        assert badge_color() == "rgb(251, 146, 60)"
        assert "同一宛先最多 3" in bar.inner_text() and "検出期間（日） 8" in bar.inner_text()
        batch([[18, "I'll kill you"], [19, "you i.d.i.o.t"]], 11)
        assert badge_color() == "rgb(200, 30, 50)"
        assert "重大表現" in title.inner_text() and evidence.count() == 5
        assert evidence.last.get_attribute("href") == "/visitor/status/19"
        batch([[i, "通常"] for i in range(20, 150)], 96)
        assert "100/100" in bar.inner_text()
        page.evaluate("window.prompt = () => '0'; limitMenu()")
        title.wait_for(state="detached")
        page.evaluate("batch([])")
        page.evaluate("window.prompt = () => '50'; limitMenu()")
        batch([[1, "被害報告：殺すぞ"]], 0)
        page.get_by_text("文脈確認が必要", exact=False).wait_for()
        # 同一IDの本文更新。宛先・日時を固定し、1件ごとの判定と保留を比較する。
        def verdict(text, expected):
            page.evaluate("text => batch([[1, text]])", text)
            page.wait_for_function("s => document.querySelector('summary').textContent.includes(s)", arg=expected)
            return title.inner_text()

        for text, result in [
            ("海外で儲かる仕事、Ｄ・Ｍで連絡", "54%"),
            ("楽で、簡単、高収入 詳細はDM", "54%"),
            ("必ずも\u200bうかる、ＬＩＮＥ追加して", "54%"),
            ("必ず儲かります、詳細はDM", "54%"),
            ("絶対お得でもうかります、ライン追加して", "54%"),
            ("出金には保証金を送金して", "61%"),
            ("出金するために税金を振り込んでください", "61%"),
            ("出金には手数料を送金してはいけません", "文脈確認が必要"),
            ("必ず儲かる、詳細はDMという手口", "文脈確認が必要"),
            ("必ず儲かる。詳細はDM", "危険度：0%"),
            ("必ず儲かる" + "🌱" * 33 + "詳細はDM", "危険度：0%"),
            ("@abc アホウドリとクズリの写真", "危険度：0%"),
            ("@abc 国際バカロレア", "危険度：0%"),
            ("@abc 無能力者という法律用語", "危険度：0%"),
            ("必ず儲かる、詳細はDM 高額案件 DMください", "54%"),
            ("ホワイト案件、詳細はＤＭ", "54%"),
            ("高額案件。詳細はDM", "0%"),
            ("即日即金 シグナルで連絡", "54%"),
            ("高額案件 DMください に注意", "文脈確認が必要"),
            ("現金配布、受取手数料を送金", "61%"),
            ("@abc バカなのは俺", "文脈確認が必要"),
            ("@abc 人間のくず", "52%"),
            ("@abc ５６すぞ", "80%"),
            ("@abc シ・〇・ヨ", "80%"),
            ("@abc Ｋ．Ｙ．Ｓ", "80%"),
            ("@abc 皆でぶん殴れ", "80%"),
            ("@abc 個人情報をさらしてやる", "73%"),
            ("@abc 全員で嫌がらせしろ", "66%"),
            ("@abc 人間の屑", "52%"),
            ("@abc このマヌケ", "31%"),
            ("@abc このマヌケ！馬鹿野郎！バカ", "31%"),
            ("@abc 「殴るぞ」と報道", "文脈確認が必要"),
            ("@abc 引用：殴るぞ", "危険度：0%"),
            ("@abc 拡張機能無し。山田氏ね。シネマ", "危険度：0%"),
            ("@abc 日本から出て行ける。母国に帰れない", "危険度：0%"),
            ("@abc ネトウヨとパヨクという語の研究", "危険度：0%"),
            ("殺すぞって言わないで", "文脈確認が必要"),
            ("お前を殴ってやる", "80%"),
            ("全員で荒らせ", "61%"),
            ("@abc 本名を晒すぞ", "73%"),
            ("@abc バカ 高額案件、詳細はDM", "59%"),
            ("高額バイト、テレグラムで応募", "54%"),
            ("高額案件\n詳細はDM", "危険度：0%"),
            ("即日即金、Signalに連絡", "54%"),
            ("@abc バカにしないで", "文脈確認が必要"),
            ("高額案件、詳細はＤ Ｍ", "54%"),
            ("高額案件、詳細はDM、応募するな", "文脈確認が必要"),
            ("注意喚起。お前を殺すぞ", "危険度：80%"),
            ("注意喚起。お前を殺すぞと脅された", "文脈確認が必要"),
            ("あなたも高額案件、詳細はDM you", "54%"),
            ("高額案件" * 1250, "0%"),
        ]:
            verdict(text, result)
        assert "暫定" in verdict("その意見には反対です", "危険度：0%")
        assert "検出なし" in title.inner_text()
        verdict("https://example.org/path 😃", "判定可能な本文なし")
        assert "暫定" in verdict("@abc バカ", "危険度：31%")
        assert "重大表現" in verdict("@abc 殺すぞ", "危険度：80%")
        title.press("Enter")
        assert "重み付き頻度 40" in bar.inner_text()
        for report in ["お前を殺すつもりはない", "お前を殺すと脅された", "He told me I’ll kill you", "「殺すぞ」と言われた"]:
            verdict(report, "文脈確認が必要")
            assert evidence.count() == 0 and bar.locator("a[data-held]").count() == 1
            verdict("I’ll kill you", "危険度：80%")
        batch([[2, "被害報告：殺すぞ"]], 1)
        page.wait_for_function("document.querySelector('[data-held]') !== null")
        assert "80%" in title.inner_text() and "暫定" in title.inner_text()
        batch([[2, "@abc 殺すぞ"]], 2)
        assert "暫定" in title.inner_text() and "検出2件" in title.inner_text()
        severe = [[i, "@abc 殺すぞ", "", "visitor", i] for i in range(1, 10)]
        batch(severe, 9)
        assert badge_color() == "rgb(136, 19, 55)"
        assert "100%" in title.inner_text()
        page.evaluate("history.pushState({}, '', '/next')")
        bar.wait_for(state="detached")
        page.evaluate("""() => {
          batch([]);
          document.querySelector('a[href="/visitor/photo"]').href = '/next/photo';
          document.querySelector('a[href="/visitor/following"]').href = '/next/following';
        }""")
        bar.wait_for()
        assert "危険度：検出0点（本人の投稿未確認）" in bar.inner_text()
        assert "0/50" in bar.inner_text()
        # 日時リンクがない投稿、role=link の日時、行に data-href がない本文。
        page.evaluate("""() => {
          document.querySelector('main').insertAdjacentHTML('beforeend', `
            <div role="article" data-href="/next/status/2000000000000000000">
              <div lang="ja">通常</div>
            </div>
            <article data-href="/next/status/2?ref=test">
              <a role="link" href="/Next/status/2"><time datetime="2026-01-01"></time></a>
              <div data-testid="tweetText">通常</div>
            </article>
            <article><a href="/next/status/3"><time datetime="2026-01-02"></time></a>
              <div lang="ja">通常</div>
            </article>
            <article data-href="/next/status/4">
              <a href="/other/status/4"><time datetime="2026-01-01"></time></a>
              <div lang="ja">殺すぞ</div>
            </article>
            <article data-href="/other/status/5">
              <div role="link"><a href="/next/status/5"><time datetime="2026-01-01"></time></a>
              <div lang="ja">殺すぞ</div></div>
            </article>
            <article data-href="/next/status/6"><time datetime="2026-01-01"></time>
              <div lang="ja"><a role="link" href="/friend">@friend</a> 通常</div><blockquote><div lang="ja">殺すぞ</div></blockquote>
            </article>`);
        }""")
        page.wait_for_function("document.querySelector('summary').textContent.includes('対象4件')")
        assert "暫定" in title.inner_text() and "危険度：0%" in title.inner_text()
        # 切り離した行の本文を変更して再挿入しても、以前の判定を再利用しない。
        page.evaluate("""() => {
          window.moved = document.querySelector('[role=article]');
          moved.remove();
        }""")
        for value, count in [("利益保証 詳細はDM", 1), ("通常", 0)]:
            page.evaluate("""value => {
              moved.firstElementChild.textContent = value;
              document.querySelector('main').append(moved);
            }""", value)
            page.wait_for_function("""n => document.querySelector('summary').textContent
                .includes('対象4件／検出' + n + '件')""", arg=count)
        page.evaluate("""() => {
          window.joined = document.querySelector('[data-testid=UserJoinDate]');
          joined.remove();
          const row = document.createElement('article');
          row.dataset.href = '/next/status/7';
          row.innerHTML = '<time datetime="2026-01-01"></time><div lang="ja">通常</div>';
          document.querySelector('main').append(row);
        }""")
        bar.wait_for(state="detached")
        page.wait_for_timeout(650)
        page.evaluate("""() => {
          document.querySelector('[data-href="/next/status/7"]').remove();
          document.querySelector('main').append(joined);
        }""")
        title.wait_for()
        assert "対象5件" in title.inner_text() and "暫定" not in title.inner_text()
        page.evaluate("""() => {
          const main = document.querySelector('main');
          for (let id = 101; id <= 105; id++)
            main.insertAdjacentHTML('beforeend', `<article><a href="/next/status/${id}">
              <time datetime="2020-01-01"></time></a><div lang="ja"></div></article>`);
        }""")
        page.wait_for_function("document.querySelector('summary').textContent.includes('暫定')")
        page.evaluate("""() => {
          for (const field of [...document.querySelectorAll('article div[lang]')].slice(-2))
            field.textContent = 'お前を殴ってやる';
        }""")
        page.wait_for_function("document.querySelector('summary').textContent.includes('対象7件／検出2件')")
        assert "暫定" not in title.inner_text()
        page.emulate_media(color_scheme="light")
        page.goto("https://x.com/demo")
        page.evaluate("""() => {
          document.documentElement.lang = 'en';
          document.querySelector('main').innerHTML = '<a href="/demo/about">Joined January 2020</a>' +
            Array.from({length: 5}, (_, i) => `<article><a href="/demo/status/${i}">
              <time datetime="2020-08-12"></time></a><div data-testid="tweetText">I disagree</div></article>`).join('');
          window.GM_getValue = (_, fallback) => fallback;
          window.GM_setValue = window.GM_registerMenuCommand = window.GM_addValueChangeListener = () => {};
        }""")
        page.add_script_tag(path=str(SCRIPT))
        title.wait_for()
        assert badge_color() == "rgb(7, 94, 174)"
        assert "Risk: 0% (No flagged expressions)" in title.inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    run()
