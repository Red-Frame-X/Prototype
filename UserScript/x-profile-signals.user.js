// ==UserScript==
// @name         X Profile Signals
// @name:ja      Xのプロフィール確認支援
// @namespace    https://github.com/Red-Frame-X/Prototype
// @version      202612200833
// @description  Xのフォロワー一覧などで勧誘に関連する語句と点数を表示します。プロフィールで総ポスト数と1日平均のポスト数を表示します。シャドウバンの可能性も推定します。
// @author       Red-Frame-X
// @license      CC0-1.0
// @icon         https://www.google.com/s2/favicons?sz=64&domain=x.com
// @match        https://x.com/*
// @noframes
// @run-at       document-end
// @inject-into  content
// @grant        unsafeWindow
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_addValueChangeListener
// @grant        GM_registerMenuCommand
// @updateURL    https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-profile-signals.user.js
// @downloadURL  https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-profile-signals.user.js
// @homepageURL  https://github.com/Red-Frame-X/Prototype/tree/main/UserScript
// ==/UserScript==

(() => {
  'use strict';

  const ja = document.documentElement.lang.startsWith('ja');
  const label = (jp, en) => ja ? jp : en;
  const key = 'profileSignals.threshold';
  const valid = n => Number.isInteger(n) && n >= 1 && n <= 10;
  let threshold = GM_getValue(key, 4);
  if (!valid(threshold)) threshold = 4;

  // 同じ種類の誘いを繰り返しても加点は一度だけ。
  // 比較資料 https://github.com/shapoco/x-spam-highlighter （1.4.500）
  // 検出分野を比較し、以下の誘い文句と照合条件は独自に選定。
  // 英語は単語境界を残し、その他は空白を除いて照合する。
  const signals = [
    // 配布・当選と受取要求
    [4, /現金配布|お金配り|当選確定|cashgiveaway|freeairdrop/giu,
      /現金プレゼント|お金配布|現金ばらまき|全員に現金|当選金受取|当選金の受け取り|当選者はDM|受取手数料を送金|💰配布中/giu,
      /现金派送|現金派送|领取奖金|領取獎金/giu,
      /현금지급|당첨금수령/giu,
      /\b(?:claim your winnings|claim your cash prize|send a processing fee|cash prize giveaway)\b/giu],
    // 保証・送金や秘密情報の要求
    [4, /元本保証|利益保証|必ず稼げ|guaranteedreturns|riskfreeprofit/giu,
      /元金保証|利益確約|絶対儲かる|絶対に儲かる|損失ゼロ保証|必ず儲かる|勝率100%|元本割れなし|出金手数料を振込|認証コードを送って|確認コードを教えて|パスワードを送って|解除手数料を送金|必ずもうかる|必ず儲かります|必ず儲けが出ます|絶対お得でもうかります|電子マネーカードのコード番号を送って/giu,
      /稳赚不赔|穩賺不賠|保证收益|保證收益|发送验证码|發送驗證碼/giu,
      /원금보장|수익보장|인증번호보내주세요/giu,
      /\b(?:guaranteed profits|guaranteed profit|double your money|send your verification code|send me your code|share your seed phrase|pay to unlock funds)\b/giu],
    // 高額報酬・求人
    [2, /副業|日給|即金|不労所得|月収|passiveincome|dailyprofit/giu,
      /スマホで稼ぐ|スマホだけで稼ぐ|在宅で高収入|高収入案件|高額報酬案件|ホワイト案件|ホワイトな高額案件|高額案件|即日入金|即日払い高収入|簡単に稼げる|誰でも稼げる|登録だけで稼ぐ|口座買取|口座買い取り|口座売買|高額バイト募集|コピペで稼ぐ|ネットワークビジネス勧誘|情報商材販売|海外で儲かる仕事|ホワイトバイト|楽で、簡単、高収入/giu,
      /日结工资|日結工資|在家赚钱|在家賺錢|高薪兼职|高薪兼職/giu,
      /고수익알바|당일고수익/giu,
      /\b(?:earn cash daily|earn money from home|get paid instantly|easy money online|no experience high pay)\b/giu],
    // 金融商品・売買の勧誘
    [2, /投資|暗号資産|仮想通貨|バイナリーオプション|crypto|forex/giu,
      /FX自動売買|FXスクール生募集|自動売買ツール販売|無料銘柄配信|爆益銘柄|必勝銘柄|銘柄情報配信|無料トレード配信|資産形成セミナー勧誘|コピートレード勧誘/giu,
      /免费荐股|免費薦股|股票带单|股票帶單/giu,
      /무료종목추천|주식리딩방/giu,
      /\b(?:trading signals group|join my trading group|free trading signals|bitcoin giveaway|pump signals)\b/giu],
    // 成人向けの募集・販売
    [2, /裏垢|大人の関係|即会い|出会い募集|hookups?|adultchat/giu,
      /セフレ募集|せふれ募集|セフ募|せふ募|セフレ探し|オフパコ募集|おふぱこ募集|オフパコ希望|オフ○コ募集|パパ活募集|ママ活募集|パパ募集中|ママ募集中|援交募集|即ホ募集|即会希望|裏アカ女子|うらあか女子|裏あか女子|エロ垢女子|えろあか女子|エロ動画販売|えっち動画販売|無修正動画販売|ハメ撮り販売|個撮販売|有料アダルト動画|🔞動画販売|🔞会える人募集/giu,
      /同城约炮|同城約炮|裸聊加我|成人影片出售/giu,
      /조건만남모집|성인영상판매/giu,
      /\b(?:sexting available|paid sexting|selling nudes|buy my nudes|private adult videos|subscribe to my onlyfans|onlyfans free trial|meet for sex|looking for fwb)\b/giu],
    // 外部連絡・登録の誘導
    [2, /公式line|line追加|dmください|個別相談|友達追加|telegram|dmme/giu,
      /テレグラムで連絡|シグナルで連絡|LINE交換希望|ライン追加して|らいん追加して|ライン交換希望|L\.I\.N\.E追加|L・I・N・E追加|LINE登録特典|LINE登録で無料|詳細はDM|詳しくはDM|DMで稼ぎ方|DMで参加|DMで応募|プロフのリンクから登録|プロフのURLから登録|固定ポストから登録|Discord参加で無料|カカオ交換希望|招待リンクから参加|WhatsAppで連絡|友だち追加で特典/giu,
      /加我微信|加我好友|私信领取|私訊領取|点击链接注册|點擊連結註冊/giu,
      /카톡추가|오픈채팅참여/giu,
      /\b(?:message me on whatsapp|contact me on whatsapp|add me on snapchat|join my discord server|dm for prices|dm for private content|sign up via my bio|register through my link)\b/giu],
    // 限定宣伝・反応の売買
    [1, /期間限定|先着\d+名|今だけ|limitedoffer/giu,
      /フォロワー販売|フォロワー購入|いいね販売|リポスト販売|インプレッション販売|相互フォロー100%|フォロバ100%|自動フォローツール|自動投稿ツール販売|アフィリエイター募集中|拡散でプレゼント|フォローで現金|本日限定募集|残り枠わずか|\bXアカウント販売|\bTwitterアカウント販売/giu,
      /粉丝出售|粉絲出售|互关必回|互關必回/giu,
      /팔로워판매|좋아요판매/giu,
      /\b(?:buy followers|followers for sale|buy likes|buy retweets|follow for follow|instant followers|limited slots left)\b/giu],
  ];
  // 注意喚起や被害報告では追加分だけを抑制し、従来の点数は維持する。
  const caution = /注意喚起|要注意|に注意|詐欺|被害|通報|お断り|勧誘禁止|禁止事項|対策|募集していません|募集停止|募集終了|にご用心|に気をつけ|を信じない|という手口|と誘われ|とは限ら|と断言できない|わけでは|わけがない|送ってはいけ|送ってはダメ|送ってしま|\b(?:scams?|warning|beware|avoid|fraud|never|don't)\b|诈骗|詐騙|警惕|사기|주의/iu;
  const url = /(?:https?:\/\/|www\.)\S+/giu;
  const compact = text => text.replace(/[\s\u200b-\u200d\ufeff]/gu, '');

  function assess(fields) {
    const words = new Set();
    let points = 0;
    const input = fields.map(text => text.normalize('NFKC'));
    const original = input.map(compact);
    const additions = input.map((text, i) => {
      if (!text) return;
      const spaced = text.replace(/[\u200b-\u200d\ufeff]/gu, '').replace(url, ' | ').replace(/\s+/gu, ' ');
      const joined = spaced === text ? original[i] : spaced.replaceAll(' ', '');
      if (caution.test(spaced) || (joined !== spaced && caution.test(joined))) return;
      // 言語名の推定はせず、候補に必須の文字がない場合だけ照合を省く。
      return {
        jp: /[ぁ-ヿ一-鿿]/u.test(joined) ? joined : '',
        zh: /[一-鿿]/u.test(joined) ? joined : '',
        ko: /[가-힣]/u.test(joined) ? joined : '',
        en: /[a-z] [a-z]/iu.test(spaced) ? spaced : '',
        patterns: new Set(),
      };
    });
    for (const [weight, pattern, jp, zh, ko, en] of signals) {
      let found = false;
      function collect(text, rule, field) {
        if (!text) return;
        const hits = text.match(rule);
        if (!hits) return;
        found = true;
        field?.patterns.add(rule);
        for (const hit of hits) words.add(hit);
      }
      for (const text of original) collect(text, pattern);
      for (const field of additions) {
        if (!field) continue;
        collect(field.jp, jp, field);
        collect(field.zh, zh, field);
        collect(field.ko, ko, field);
        collect(field.en, en, field);
      }
      if (found) points += weight;
    }
    return { points, words, additions };
  }

  const owner = 'data-rfx-signals';
  const own = '[' + owner + ']';
  const style = document.createElement('style');
  style.textContent = `
    [data-rfx-signals] { display:flex; flex-wrap:wrap; align-items:center; gap:.4em;
      padding:.25em .6em; font:normal .8rem/1.5 system-ui; overflow-wrap:anywhere;
      color:CanvasText; background:Canvas; color-scheme:light dark; }
    :has(> [data-rfx-signals="profile"]) { flex-wrap:wrap !important; }
    [data-rfx-signals="profile"] { flex:none; width:100%; min-width:0; box-sizing:border-box;
      display:grid; grid-template-columns:minmax(0, 1fr); grid-column:1 / -1; justify-items:start; }
    [data-rfx-signals="profile"] .rfx-shadowban-meter { width:100%; max-width:24rem; height:.55rem;
      box-sizing:border-box; border:1px solid GrayText; border-radius:1rem; overflow:hidden;
      background:color-mix(in srgb, CanvasText 15%, Canvas); }
    [data-rfx-signals="profile"] .rfx-shadowban-meter > div { height:100%; border-radius:inherit; }
    [data-rfx-signals="alert"] { border-inline-start:4px solid #d97706; }
    [data-rfx-signals] mark { background:#ffe197; color:#382400; padding:0 .22em; }
    [data-rfx-signals] button { font:inherit; color:inherit; background:transparent;
      border:1px solid currentColor; border-radius:1em; padding:0 .6em; cursor:pointer; }
    ::highlight(rfx-profile-terms) { color:#382400; background-color:#ffe197; }
  `;
  document.head.append(style);
  const highlights = typeof Highlight === 'function' && CSS.highlights ? new Highlight() : null;
  if (highlights) CSS.highlights.set('rfx-profile-terms', highlights);

  const active = new Map();
  function clear(node) {
    const state = active.get(node);
    if (!state) return;
    for (const range of state.ranges) highlights.delete(range);
    state.bar.remove();
    active.delete(node);
  }

  function display(node, signature, render, { refs = [], before = false } = {}) {
    const current = active.get(node);
    const adjacent = before ? node.previousElementSibling : node.nextElementSibling;
    if (current && current.signature === signature && current.bar === adjacent &&
        refs.every((ref, i) => ref === current.refs[i])) return;
    clear(node);
    const bar = document.createElement('div');
    bar.setAttribute(owner, 'info');
    const state = { bar, signature, refs, ranges: [] };
    active.set(node, state);
    render(state);
    if (before) node.before(bar);
    else node.after(bar);
  }

  const originalPatterns = signals.map(([, pattern]) => pattern);

  function emphasize(field, state, additions) {
    if (!highlights || !field) return;
    const walker = document.createTreeWalker(field, NodeFilter.SHOW_TEXT);
    const nodes = [];
    let raw = '';
    for (let node; (node = walker.nextNode());) {
      nodes.push({ node, start: raw.length, end: raw.length + node.length });
      raw += node.data;
    }
    // 書記素単位で正規化し、元のDOM上のUTF-16位置を保持する。
    const offsets = [];
    let normalized = '';
    for (const { segment, index } of new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(raw)) {
      const value = segment.normalize('NFKC');
      normalized += value;
      for (let i = 0; i < value.length; i++) offsets.push([index, index + segment.length]);
    }
    if (normalized !== raw.normalize('NFKC')) return;
    function scan(source, pattern, spaced = false) {
      let input = '';
      const map = [];
      for (let i = 0; i < source.length; i++) {
        const char = source[i];
        if (/[\u200b-\u200d\ufeff]/u.test(char)) continue;
        if (/\s/u.test(char)) {
          if (!spaced || input.endsWith(' ')) continue;
          input += ' ';
        } else input += char;
        map.push(offsets[i]);
      }
      for (const match of input.matchAll(pattern)) {
        const from = map[match.index][0];
        const to = map[match.index + match[0].length - 1][1];
        const first = nodes.find(item => item.end > from);
        const last = nodes.find(item => item.end >= to);
        if (!first || !last) continue;
        const range = new Range();
        range.setStart(first.node, from - first.start);
        range.setEnd(last.node, to - last.start);
        state.ranges.push(range);
        highlights.add(range);
      }
    }
    for (const pattern of originalPatterns) scan(normalized, pattern);
    for (const pattern of additions?.patterns || []) {
      const english = signals.some(group => group[5] === pattern);
      // URLは検出処理と同様に区切りとして扱う。
      const source = normalized.replace(url, value => '|'.repeat(value.length));
      scan(source, pattern, english);
    }
  }

  // React Native Web版の一覧。フォローボタンとプロフィールリンクを照合する。
  function readUserCell(row) {
    if (row.closest('aside,article,[role=article],[hidden],[aria-hidden=true]')) return;
    const select = selector => [...row.querySelectorAll(selector)].filter(el =>
      el.closest('[data-testid=UserCell]') === row && !el.closest(own));
    const buttons = select('button[data-testid]').filter(b => /^\d+-(?:un)?follow$/.test(b.dataset.testid));
    if (buttons.length !== 1) return;
    const handle = buttons[0].getAttribute('aria-label')?.match(/@(\w{1,15})(?!\w)/)?.[1];
    if (!handle) return;
    const path = '/' + handle;
    const links = select('a[href]').filter(a => a.origin === location.origin &&
      a.pathname.toLowerCase() === path.toLowerCase());
    const handles = links.filter(a => a.textContent.trim().toLowerCase() === '@' + handle.toLowerCase());
    const names = links.filter(a => a.textContent.trim() && !handles.includes(a));
    // UserCell自身は操作可能な行。行内の操作部だけを除外する。
    if (handles.length !== 1) return;
    let header = buttons[0].parentElement;
    while (header && header !== row && !header.contains(handles[0])) header = header.parentElement;
    if (!header || header === row) return;
    const bios = select('div[dir=auto]').filter(el => {
      const control = el.closest('a,button,[role=button]');
      return !header.contains(el) && (!control || control === row || !row.contains(control));
    });
    if (names.length !== 1 || handles.length !== 1 || bios.length > 1) return;
    const refs = [names[0], bios[0], buttons[0], handles[0]];
    const fields = refs.slice(0, 2).map(el => el?.textContent.trim() || '');
    const locked = !!row.querySelector('[data-testid=icon-lock],[data-icon=icon-lock-locked]');
    return { fields, locked, refs, signature: JSON.stringify([path, fields, locked]) };
  }

  function readRow(row) {
    if (row.matches('[data-testid=UserCell]')) return readUserCell(row);
    const path = row.dataset.href;
    if (!/^\/\w{1,15}$/.test(path) || row.closest('aside,article,[role=article]')) return;
    const select = s => [...row.querySelectorAll(s)].filter(el => el.closest('[role=link][data-href]') === row);
    const links = select('a[href]').filter(a => a.origin === location.origin && a.pathname === path);
    const names = links.filter(a => a.querySelector('div[dir=auto]'));
    const handles = links.filter(a => a.textContent.trim() === '@' + path.slice(1));
    const bios = select('div[dir=auto]').filter(div => !div.closest('a,button'));
    const buttons = select('button[data-slot=xds-button]').filter(b =>
      b.getAttribute('aria-label')?.match(/@(\w+)/)?.[1] === path.slice(1));
    if (names.length !== 1 || handles.length !== 1 || bios.length > 1 || buttons.length !== 1) return;
    const refs = [names[0], bios[0], buttons[0], handles[0]];
    const fields = refs.slice(0, 2).map(el => el?.textContent.trim() || '');
    const locked = !!row.querySelector('[data-icon=icon-lock-locked]');
    return { fields, locked, refs, signature: JSON.stringify([path, fields, locked]) };
  }

  function inspect(row, info) {
    display(row, info.signature, state => {
      const { points, words, additions } = assess(info.fields);
      const toggle = document.createElement('button');
      toggle.type = 'button';
      let ignored = false;
      function paint() {
        for (const range of state.ranges) highlights.delete(range);
        state.ranges.length = 0;
        const alert = !ignored && points >= threshold;
        state.bar.setAttribute(owner, alert ? 'alert' : 'info');
        toggle.textContent = ignored ? label('除外解除', 'Undo') : label('この行を除外', 'Ignore row');
        toggle.setAttribute('aria-pressed', String(ignored));
        state.bar.replaceChildren(toggle);
        if (info.locked) state.bar.append(label('🔒 非公開', '🔒 Protected'));
        if (ignored) return;
        if (!info.fields[1]) state.bar.append(label('自己紹介を確認できません', 'No visible bio'));
        state.bar.append((alert ? label('要確認 ', 'Review ') : '') + points + label('点', ' pts'));
        for (const word of words) {
          const mark = document.createElement('mark');
          mark.textContent = word;
          state.bar.append(mark);
        }
        if (words.size) info.refs.slice(0, 2).forEach((el, i) => emphasize(el, state, additions[i]));
      }
      toggle.addEventListener('click', event => {
        event.stopPropagation();
        if (readRow(row)?.signature !== info.signature) return schedule();
        ignored = !ignored;
        paint();
        toggle.focus({ preventScroll: true });
      });
      state.paint = paint;
      paint();
    }, { refs: info.refs, before: true });
  }

  // ヘッダー内の総数だけを使い、自己紹介、投稿、関連アカウントの数値を除く。
  function postTotal(main, anchor) {
    const values = new Map();
    const units = { '': 1, '万': 1e4, '億': 1e8, K: 1e3, M: 1e6, B: 1e9 };
    const format = /^(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s*([万億KMB]?)\s*(?:件のポスト|ポスト|posts?)$/i;
    const walker = document.createTreeWalker(main, NodeFilter.SHOW_ELEMENT, {
      acceptNode(el) {
        if (el.matches('article,aside,li,nav,button,[role=article],[role=link],[role=tablist],[hidden],[aria-hidden=true],' + own)) {
          return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      },
    });
    for (let el; (el = walker.nextNode());) {
      if (el === anchor || !(el.compareDocumentPosition(anchor) & Node.DOCUMENT_POSITION_FOLLOWING)) break;
      if (!el.matches('div,span,p') || el.closest('a') || el.querySelector('div,p,a,button')) continue;
      const match = el.textContent.normalize('NFKC').trim().match(format);
      if (!match || (match[2] && !match[3])) continue;
      const n = Number(match[1].replaceAll(',', '') + (match[2] || '')) * units[match[3].toUpperCase()];
      if (Number.isSafeInteger(Math.round(n))) values.set(Math.round(n), match[3]);
    }
    if (values.size !== 1) return null;
    const [[count, unit]] = values;
    return { count, approximate: !!unit };
  }

  // 判定項目の参考: https://github.com/Robot-Inventor/shadowban-scanner/blob/main/doc/ja/technical-information.md
  // React / Relay の読み取りはプロフィールの祖先に限定し、通信や投稿本文の取得は行わない。
  function accountFlags(handle) {
    const unknown = [null, null, null, null];
    try {
      const page = typeof unsafeWindow === 'undefined' ? window : unsafeWindow;
      const main = page.document.querySelector('main');
      if (!main) return unknown;
      const landmarks = main.querySelectorAll('[data-testid="UserName"],[data-testid="UserJoinDate"],h1,a[href*="/about" i]');
      const candidates = [];
      const props = [];
      const seen = new Set();
      for (const node of [...landmarks].slice(0, 24)) {
        if (node.closest('article,aside,li,[role=article],[role=link]')) continue;
        const key = Object.getOwnPropertyNames(node).find(name => name.startsWith('__reactFiber
  let lastTotal;
  function profile(main, handle, tab, keep) {
    const path = '/' + handle.toLowerCase();
    const links = [...main.querySelectorAll('a[href*="/about" i],a[href*="/photo" i],a[href*="/following" i]')].filter(a =>
      a.origin === location.origin && !a.closest('li,article,aside,[role=article],[role=link],' + own));
    const target = a => a.pathname.toLowerCase().replace(/\/$/, '');
    const aboutLinks = links.filter(a => target(a) === path + '/about');
    const photo = links.find(a => target(a) === path + '/photo');
    // 登録日がリンクでない場合は、同じプロフィールの画像とフォロー一覧で照合する。
    if (!aboutLinks.length && photo && links.some(a => target(a) === path + '/following')) {
      const dates = [...main.querySelectorAll('[data-testid="UserJoinDate"]')].filter(el =>
        !el.matches('a') && !el.closest('li,article,aside,[role=article],[role=link],a'));
      aboutLinks.push(...dates);
    }
    if (aboutLinks.length !== 1) return;
    const about = aboutLinks[0];
    const month = about.textContent.match(/(\d{4})\s*年\s*(\d{1,2})\s*月/);
    const english = about.textContent.match(/Joined\s+([A-Za-z]+)\s+(\d{4})/);
    const months = 'January February March April May June July August September October November December'.split(' ');
    const year = Number(month?.[1] ?? english?.[2]);
    const index = month ? Number(month[2]) - 1 : months.indexOf(english?.[1]);
    const photoFirst = photo && (photo.compareDocumentPosition(about) & Node.DOCUMENT_POSITION_FOLLOWING);
    let total = postTotal(main, photoFirst ? photo : about);
    let summary;
    if (index >= 0 && index < 12 && year >= 2006) {
      const start = Date.UTC(year, index);
      const days = (Date.now() - start) / 86400000;
      // タブ側の見出しがメディア件数などに変わっても、同じ登録月の総ポスト数を使う。
      if (total) lastTotal = { handle, start, total };
      else if (tab && lastTotal?.start === start) total = lastTotal.total;
      else lastTotal = undefined;
      if (total && days >= 31) {
        summary = label('1日平均 約', 'Daily average ≈ ') + (total.count / days).toFixed(2) + label('件/日', ' posts/day');
      }
    }
    // 登録日だけを囲む inline-flex の外に、プロフィール欄の左端から表示する。
    const anchor = about.closest('[data-testid="UserProfileHeader_Items"]') ?? about;
    keep.add(anchor);
    const shadowban = shadowbanResult(accountFlags(handle));
    display(anchor, JSON.stringify([handle, total, summary, shadowban]), ({ bar }) => {
      bar.setAttribute(owner, 'profile');
      const count = document.createElement('span');
      count.textContent = total ? label('総ポスト数（X表示）：', 'Total posts (X): ') +
        (total.approximate ? label('約', '≈ ') : '') + total.count.toLocaleString(ja ? 'ja-JP' : 'en-US') + label('件', '') :
        label('総ポスト数：取得できません', 'Total posts: unavailable');
      bar.append(count);
      if (summary) {
        const average = document.createElement('strong');
        average.textContent = summary;
        average.title = label('総ポスト数 ÷ 登録月初からの経過日数（概算）', 'Total posts divided by days since the start of the join month');
        const daily = document.createElement('span');
        daily.append(average, label('（プロフィール総数基準）', ' (profile total)'));
        bar.append(daily);
      }
      const status = document.createElement('span');
      status.textContent = shadowban.text;
      status.title = label('Xの内部フラグによる参考スコアであり、統計的な確率ではありません。検索結果やおすすめへの表示を直接検証していません。', 'Indicator score from X internal flags, not a statistical probability; search and recommendation visibility not tested.');
      bar.append(status);
      if (shadowban.score !== null) {
        const meter = document.createElement('div');
        meter.className = 'rfx-shadowban-meter';
        meter.setAttribute('role', 'meter');
        meter.setAttribute('aria-label', label('シャドウバン参考スコア', 'Shadowban indicator score'));
        meter.setAttribute('aria-valuemin', '0');
        meter.setAttribute('aria-valuemax', '100');
        meter.setAttribute('aria-valuenow', String(shadowban.score));
        const fill = document.createElement('div');
        fill.style.width = shadowban.score + '%';
        fill.style.backgroundColor = shadowban.score >= 80 ? '#dc4545' : shadowban.score > 0 ? '#d97706' : '#16803c';
        meter.append(fill);
        bar.append(meter);
      }
    });
  }

  let previous = '';
  function refresh() {
    const route = location.pathname;
    const match = route.match(/^\/(\w{1,15})(?:\/(with_replies|retweets|reposts|media))?\/?$/);
    if (route !== previous) {
      if (match?.[1] !== lastTotal?.handle) lastTotal = undefined;
      active.forEach((_, node) => clear(node));
      previous = route;
    }
    const keep = new Set();
    const main = document.querySelector('main');
    if (main && /^\/\w+\/(followers|following|verified_followers|followers_you_follow)$/.test(route)) {
      const tabs = main.querySelectorAll('a[role=tab][aria-selected=true]');
      if (tabs.length === 1 && tabs[0].pathname === route && tabs[0].origin === location.origin) {
        for (const row of main.querySelectorAll('section ul > li > [role=link][data-href], section [data-testid=cellInnerDiv] [data-testid=UserCell]')) {
          const info = readRow(row);
          if (!info) continue;
          keep.add(row);
          inspect(row, info);
        }
      }
    } else if (main) {
      if (match) profile(main, match[1], match[2], keep);
    }
    active.forEach((_, node) => { if (!keep.has(node)) clear(node); });
  }

  let pending = false;
  function schedule() {
    if (pending || document.hidden) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      refresh();
    });
  }

  function update(value) {
    if (!valid(value) || value === threshold) return;
    threshold = value;
    active.forEach(state => state.paint?.());
  }
  GM_addValueChangeListener(key, (_, old, value) => update(value));
  GM_registerMenuCommand(label('要確認のしきい値', 'Review threshold'), () => {
    const n = Number(prompt(label('点数を指定（1～10）', 'Score (1–10)'), String(threshold)));
    if (valid(n)) {
      GM_setValue(key, n);
      update(n);
    }
  });
  const observer = new MutationObserver(records => {
    let changed = false;
    for (const record of records) {
      const element = record.target.nodeType === Node.ELEMENT_NODE ? record.target : record.target.parentElement;
      if (element?.closest(own)) continue;
      if (record.type === 'childList' && !record.removedNodes.length &&
          [...record.addedNodes].every(node => node.matches?.(own))) continue;
      if (element?.closest('main') || record.target === document.body ||
          [...record.addedNodes, ...record.removedNodes].some(node => node.matches?.('main') || node.querySelector?.('main'))) {
        changed = true;
        break;
      }
    }
    if (changed) schedule();
  });
  observer.observe(document.body, {
    childList: true, subtree: true, characterData: true, attributes: true,
    attributeFilter: ['href', 'data-href', 'aria-selected', 'aria-label', 'data-icon', 'data-slot', 'role', 'dir', 'hidden', 'aria-hidden', 'data-testid', 'datetime', 'lang', 'aria-busy'],
  });
  document.addEventListener('visibilitychange', schedule);
  window.addEventListener('popstate', schedule);
  window.addEventListener('pageshow', schedule);
  window.navigation?.addEventListener('currententrychange', schedule);
  schedule();
})();
));
        let fiber = key && node[key];
        for (let depth = 0; fiber && depth < 80 && !seen.has(fiber); depth++, fiber = fiber.return) {
          seen.add(fiber);
          const value = fiber.memoizedProps;
          if (value && typeof value === 'object') props.push(value);
        }
      }
      const accept = user => {
        if (typeof user?.screen_name !== 'string' || user.screen_name.toLowerCase() !== handle.toLowerCase()) return;
        const sensitive = typeof user.possibly_sensitive === 'boolean' ? user.possibly_sensitive : null;
        const interstitial = typeof user.profile_interstitial_type === 'string' ? user.profile_interstitial_type : null;
        const access = typeof user.has_graduated_access === 'boolean' ? user.has_graduated_access : null;
        const countries = Array.isArray(user.withheld_in_countries) && user.withheld_in_countries.every(c => typeof c === 'string') ?
          user.withheld_in_countries.length : null;
        if ([sensitive, interstitial, access, countries].some(v => v !== null)) candidates.push([sensitive, interstitial, access, countries]);
      };
      for (const value of props) {
        accept(value.user);
        accept(value.children?.[0]?.props?.children?.[1]?.props?.user);
      }
      // 新UI: プロフィールのRelay fragmentと同じUser recordを照合する。
      for (const value of props) {
        const source = value.value?.environment?.getStore?.()?.getSource?.();
        if (typeof source?.get !== 'function') continue;
        const linked = link => typeof link?.__ref === 'string' ? source.get(link.__ref) : undefined;
        for (const candidate of props) {
          const fragment = candidate.user;
          if (typeof fragment?.__id !== 'string' || !Object.hasOwn(fragment.__fragments ?? {}, 'profileInterstitialGate_user')) continue;
          const record = source.get(fragment.__id);
          if (record?.__typename !== 'User') continue;
          accept({
            screen_name: linked(record.core)?.screen_name,
            possibly_sensitive: record.possibly_sensitive,
            profile_interstitial_type: linked(record.profile_metadata)?.profile_interstitial_type,
            has_graduated_access: record.has_graduated_access,
            withheld_in_countries: linked(record.legacy)?.withheld_in_countries,
          });
        }
        break;
      }
      return unknown.map((_, i) => {
        const values = new Set(candidates.map(candidate => candidate[i]).filter(v => v !== null));
        return values.size === 1 ? [...values][0] : null;
      });
    } catch {
      return unknown;
    }
  }

  function shadowbanResult([sensitive, interstitial, access, countries]) {
    const flagged = sensitive === true || ['sensitive_media', 'offensive_profile_content'].includes(interstitial);
    const clean = sensitive === false && interstitial === '';
    // 統計的な確率ではなく、センシティブ判定とリーチ制限の参考スコア。
    const score = flagged ? (access === false ? 100 : 80) : clean ? (access === false ? 20 : access === true ? 0 : null) : null;
    const status = score !== null ? score + label('%（参考スコア）', '% (indicator score)') :
        label('判定不能', 'Unknown');
    const text = label('シャドウバン：', 'Shadowban: ') + status +
      (access === false ? label('／リーチ制限の可能性', ' / possible reach restriction') : '') +
      (countries > 0 ? label('／地域制限あり', ' / regional restriction') : '');
    return { score, text };
  }

  // 勧誘点数とは独立した、閲覧範囲内の参考指標。
  let lastTotal;
  function profile(main, handle, tab, keep) {
    const path = '/' + handle.toLowerCase();
    const links = [...main.querySelectorAll('a[href*="/about" i],a[href*="/photo" i],a[href*="/following" i]')].filter(a =>
      a.origin === location.origin && !a.closest('li,article,aside,[role=article],[role=link],' + own));
    const target = a => a.pathname.toLowerCase().replace(/\/$/, '');
    const aboutLinks = links.filter(a => target(a) === path + '/about');
    const photo = links.find(a => target(a) === path + '/photo');
    // 登録日がリンクでない場合は、同じプロフィールの画像とフォロー一覧で照合する。
    if (!aboutLinks.length && photo && links.some(a => target(a) === path + '/following')) {
      const dates = [...main.querySelectorAll('[data-testid="UserJoinDate"]')].filter(el =>
        !el.matches('a') && !el.closest('li,article,aside,[role=article],[role=link],a'));
      aboutLinks.push(...dates);
    }
    if (aboutLinks.length !== 1) return;
    const about = aboutLinks[0];
    const month = about.textContent.match(/(\d{4})\s*年\s*(\d{1,2})\s*月/);
    const english = about.textContent.match(/Joined\s+([A-Za-z]+)\s+(\d{4})/);
    const months = 'January February March April May June July August September October November December'.split(' ');
    const year = Number(month?.[1] ?? english?.[2]);
    const index = month ? Number(month[2]) - 1 : months.indexOf(english?.[1]);
    const photoFirst = photo && (photo.compareDocumentPosition(about) & Node.DOCUMENT_POSITION_FOLLOWING);
    let total = postTotal(main, photoFirst ? photo : about);
    let summary;
    if (index >= 0 && index < 12 && year >= 2006) {
      const start = Date.UTC(year, index);
      const days = (Date.now() - start) / 86400000;
      // タブ側の見出しがメディア件数などに変わっても、同じ登録月の総ポスト数を使う。
      if (total) lastTotal = { handle, start, total };
      else if (tab && lastTotal?.start === start) total = lastTotal.total;
      else lastTotal = undefined;
      if (total && days >= 31) {
        summary = label('1日平均 約', 'Daily average ≈ ') + (total.count / days).toFixed(2) + label('件/日', ' posts/day');
      }
    }
    // 登録日だけを囲む inline-flex の外に、プロフィール欄の左端から表示する。
    const anchor = about.closest('[data-testid="UserProfileHeader_Items"]') ?? about;
    keep.add(anchor);
    display(anchor, JSON.stringify([handle, total, summary]), ({ bar }) => {
      bar.setAttribute(owner, 'profile');
      const count = document.createElement('span');
      count.textContent = total ? label('総ポスト数（X表示）：', 'Total posts (X): ') +
        (total.approximate ? label('約', '≈ ') : '') + total.count.toLocaleString(ja ? 'ja-JP' : 'en-US') + label('件', '') :
        label('総ポスト数：取得できません', 'Total posts: unavailable');
      bar.append(count);
      if (summary) {
        const average = document.createElement('strong');
        average.textContent = summary;
        average.title = label('総ポスト数 ÷ 登録月初からの経過日数（概算）', 'Total posts divided by days since the start of the join month');
        const daily = document.createElement('span');
        daily.append(average, label('（プロフィール総数基準）', ' (profile total)'));
        bar.append(daily);
      }
    });
  }

  let previous = '';
  function refresh() {
    const route = location.pathname;
    const match = route.match(/^\/(\w{1,15})(?:\/(with_replies|retweets|reposts|media))?\/?$/);
    if (route !== previous) {
      if (match?.[1] !== lastTotal?.handle) lastTotal = undefined;
      active.forEach((_, node) => clear(node));
      previous = route;
    }
    const keep = new Set();
    const main = document.querySelector('main');
    if (main && /^\/\w+\/(followers|following|verified_followers|followers_you_follow)$/.test(route)) {
      const tabs = main.querySelectorAll('a[role=tab][aria-selected=true]');
      if (tabs.length === 1 && tabs[0].pathname === route && tabs[0].origin === location.origin) {
        for (const row of main.querySelectorAll('section ul > li > [role=link][data-href], section [data-testid=cellInnerDiv] [data-testid=UserCell]')) {
          const info = readRow(row);
          if (!info) continue;
          keep.add(row);
          inspect(row, info);
        }
      }
    } else if (main) {
      if (match) profile(main, match[1], match[2], keep);
    }
    active.forEach((_, node) => { if (!keep.has(node)) clear(node); });
  }

  let pending = false;
  function schedule() {
    if (pending || document.hidden) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      refresh();
    });
  }

  function update(value) {
    if (!valid(value) || value === threshold) return;
    threshold = value;
    active.forEach(state => state.paint?.());
  }
  GM_addValueChangeListener(key, (_, old, value) => update(value));
  GM_registerMenuCommand(label('要確認のしきい値', 'Review threshold'), () => {
    const n = Number(prompt(label('点数を指定（1～10）', 'Score (1–10)'), String(threshold)));
    if (valid(n)) {
      GM_setValue(key, n);
      update(n);
    }
  });
  const observer = new MutationObserver(records => {
    let changed = false;
    for (const record of records) {
      const element = record.target.nodeType === Node.ELEMENT_NODE ? record.target : record.target.parentElement;
      if (element?.closest(own)) continue;
      if (record.type === 'childList' && !record.removedNodes.length &&
          [...record.addedNodes].every(node => node.matches?.(own))) continue;
      if (element?.closest('main') || record.target === document.body ||
          [...record.addedNodes, ...record.removedNodes].some(node => node.matches?.('main') || node.querySelector?.('main'))) {
        changed = true;
        break;
      }
    }
    if (changed) schedule();
  });
  observer.observe(document.body, {
    childList: true, subtree: true, characterData: true, attributes: true,
    attributeFilter: ['href', 'data-href', 'aria-selected', 'aria-label', 'data-icon', 'data-slot', 'role', 'dir', 'hidden', 'aria-hidden', 'data-testid', 'datetime', 'lang', 'aria-busy'],
  });
  document.addEventListener('visibilitychange', schedule);
  window.addEventListener('popstate', schedule);
  window.addEventListener('pageshow', schedule);
  window.navigation?.addEventListener('currententrychange', schedule);
  schedule();
})();
