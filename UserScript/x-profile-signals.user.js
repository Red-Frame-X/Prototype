// ==UserScript==
// @name         X Profile Signals
// @name:ja      Xのプロフィール確認支援
// @namespace    https://github.com/Red-Frame-X/Prototype
// @version      202612171712
// @description  Xのフォロワー一覧などで勧誘に関連する語句と点数を表示します。プロフィールで1日平均のポスト数と画面で確認できた本人の投稿件数や攻撃表現・勧誘の傾向を示します。
// @author       Red-Frame-X
// @license      CC0-1.0
// @icon         https://www.google.com/s2/favicons?sz=64&domain=x.com
// @match        https://x.com/*
// @noframes
// @run-at       document-end
// @inject-into  content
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
    [data-rfx-signals="profile"] details { width:100%; min-width:0; }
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

  // 勧誘点数とは独立した、閲覧範囲内の参考指標。
  const policy = {
    limits: [0, 50, 100, 200], regular: 5, moderate: 20, recentDays: 14, spanDays: 7,
    frequency: 40, severity: 30, repeat: 10, duration: 5, directed: 5, focus: 5, recent: 5,
    bands: [
      [80, '#881337', '#fff', label('特に注意が必要', 'Very high caution')],
      [60, '#c81e32', '#fff', label('高い注意が必要', 'High caution')],
      [40, '#fb923c', '#241301', label('要確認', 'Review')],
      [20, '#facc15', '#241e00', label('注意', 'Caution')],
      [0, '#075eae', '#fff', label('検出傾向が低い', 'Few signals')],
    ],
  };
  // 第4要素は追加表現。カテゴリ内では従来の一致を優先し、重複加点しない。
  const conduct = [
    [1, label('脅迫', 'Threat'), /殺してやる|(?:お前|てめえ|貴様)を殴ってやる|(?:お前|てめえ|貴様)(?:を|は)?殺す|殺すぞ|ぶっ殺す|こ[ろ〇○*]すぞ|\bi(?:['’]ll| will| am going to) kill you\b/iu,
      /(?:頃|56|[〇○]|コ[ロ〇○*])すぞ|コ[ロ〇○*]スゾ|ぶっころす|ブッコロス|ころしてやる|(?:お前|てめえ|貴様)ら?(?:を|は)?(?:頃す|56す|[○〇]す|殺しに行く|皆殺しにする)|(?:ぶん)?殴るぞ|\bi(?:['’]ll| will) beat you up\b/iu],
    [1, label('自傷の強要', 'Self-harm coercion'), /自殺しろ|死ね(?:よ|$|[！!])|し[ね〇○*]よ|\b(?:kill yourself|kys)\b/iu,
      /死んでしまえ|死ねー{1,4}(?=$|[!。?])|(?:^|[\s!。、]|さっさと|お前(?:は|が)?)(?:しね|シ[〇○*ネ]ヨ|シネ|氏ねよ?)(?=$|[!。?])|\bk[._ -]y[._ -]s\b/iu],
    [1, label('暴力の扇動', 'Incitement'), /皆で殴れ|みんなで殺せ|\bbeat (?:him|her|them) up\b/iu,
      /(?:全員|みんな)で殴れ|(?:全員|皆)で殺せ|(?:皆|みんな|全員)で(?:ぶん殴れ|ぶっ殺せ)|\bbeat (?:him|her|them) to death\b/iu],
    [.9, label('暴露の脅し', 'Doxing threat'), /住所(?:を)?晒すぞ|住所を晒してやる|本名を晒すぞ|本名(?:を)?晒してやる|\bi(?:'ll| will) dox you\b/iu,
      /(?:電話番号|個人情報|勤務先)を?(?:晒すぞ|晒してやる|さらすぞ|さらしてやる)|(?:住所|本名)を?(?:さらすぞ|さらしてやる)|本名晒すぞ|住所晒してやる|\bi(?:['’]ll| will) doxx you\b/iu],
    [.8, label('集団攻撃', 'Harassment'), /みんなで荒らせ|全員で荒らせ|みんなで凸れ|全員で凸れ|粘着してやる|\beveryone harass\b/iu,
      /皆で(?:荒らせ|凸れ)|(?:みんな|全員|皆)で(?:荒らしに行こう|嫌がらせしろ|粘着しろ|晒し上げろ)|\beveryone (?:bully|doxx?) (?:him|her|them)\b/iu],
    [.6, label('侮蔑・威圧', 'Degradation'), /人間のクズ|人間のくず|生きる価値(?:が)?ない|黙れよ|覚悟しろ|\byou are vermin\b/iu,
      /人間の(?:屑|ゴミ|ごみ)|(?:(?:この|お前(?:は|らは)?)(?:ガイジ|キチガイ|きちがい|基地外)|お前(?:は|らは)ゴキブリ)(?=$|[!。?、だめ])|(?:日本から(?:出て[い行]け|叩き出せ)|国に帰れ)(?=$|[!。?、])|くたばれ(?![ばるな])|消え失せろ|黙れブス|\byou(?: are|['’]re)? (?:scum of the earth|piece of shit)\b/iu],
    [.3, label('侮辱', 'Insult'), /バ[カ〇○*](?!ンス|ラ|リ|ロレア|ボン)|ばか(?!り|し|げた|すか)|アホ(?!ウドリ)|クズ(?!リ)|無能(?!力)|\b(?:idiot|moron|loser|stfu)\b/iu,
      /馬鹿(?:野郎|だな|かよ|め|なのか)|阿呆(?:かよ|だな|め)|(?:クソ|糞)(?:ガキ|アマ|ゴミ|野郎|くらえ|食らえ)|豚野郎|(?:この|お前(?:は|らは)?)(?:おたんこなす|オタンコナス|たわけ|下手糞|へたくそ|ドジ|チビ|間抜け|マヌケ|まぬけ|役立たず|能無し|負け犬|雑魚|ザコ|ブス|デブ|ハゲ|ジジイ|ババア|ネトウヨ|パヨク|非国民|カス|ボケ|阿呆|馬鹿)(?=$|[!。?、め])|ざまあみろ|\byou (?:stupid fool|asshole|dumbass|jerk|slut|whore)(?=$|[!?.])/iu],
  ];
  // 一致しない投稿はまとめて判定する。各パターンは iu、後方参照なし。
  const conductSignal = new RegExp(conduct.flatMap(([, , base, extra]) => [base.source, extra.source]).join('|'), 'iu');
  const extraContext = /引用|という|っていう|例文|用例|誹謗中傷|差別(?:語|用語|表現)|と(?:言う|書く|送る|発言|投稿|呼ぶ|呼ばれ|書いた|言わ|言っ|書か|送ら)|って(?:言|書|送)|なのは(?:私|僕|俺)|(?:俺|僕)は|自称|言ってはいけない|【|〈|‘|\b(?:quote|example|called|says?|wrote)\b/iu;
  // 同じ文で誘いと要求が近接した場合だけ採用。単独の求人や連絡先は加点しない。
  const offers = [
    [.7, label('求人と連絡誘導', 'Recruitment and contact'),
      /(?:海外で儲かる仕事|楽で、簡単、高収入|ホワイト案件|ホワイトな高額案件|高額案件|即日即金|高額バイト|ホワイトバイト)[^。!?\r\n]{0,32}?(?:DMください|詳細はDM|DMで応募|DMで連絡|(?:テレグラム|シグナル|Telegram|Signal)(?:で応募|[でに]連絡))/iu],
    [.8, label('配布と送金要求', 'Giveaway and payment request'),
      /(?:当選確定|現金配布|お金配りますよ)[^。!?\r\n]{0,32}?(?:受取手数料を送金|解除手数料を送金)/iu],
    [.7, label('利益保証と連絡誘導', 'Guaranteed profit and contact'),
      /(?:必ずもうかる|必ず儲かる|必ず儲かります|必ず儲けが出ます|絶対お得でもうかります|利益保証)[^。!?\r\n]{0,32}?(?:詳細はDM|DMください|LINE追加して|LINEグループに参加して|ライン追加して)/iu],
    [.8, label('出金と送金要求', 'Withdrawal and payment request'),
      /(?:出金するために|出金には|全額引出のために)[^。!?\r\n]{0,32}?(?:保証金|税金|手数料)を(?:振り込んで|振込んで|送金して)/iu],
  ];
  const uncertain = /報道|ニュース|事件|被害|言われ|言っていた|と脅さ|って脅さ|と書かれ|と送られ|と届い|と叫ばれ|と言うのは|つもりはない|わけがない|わけでは|と言った|と言われた|と書いて|なんて言うな|脅された|通報|注意喚起|やめて|やめろ|反対|許さ|禁止|批判|抗議|解説|教材|研究|ゲーム|小説|映画|冗談|皮肉|自分は|私は|と言われ|と言うな|ではない|じゃない|とは思わ|なんて言|ミーム|そんなこと|[「『“"]|\b(?:news|reported|threatened|told me|received|quoted|said|would never|he wrote|she wrote|called me|game|fiction|joke|sarcasm|meme|never|not|stop|don['’]t|i am(?! going to kill you)|i'm)\b/iu;
  function detect(text, handle) {
    let clean = text.normalize('NFKC');
    if (clean.includes('://') || /www\./iu.test(clean)) clean = clean.replace(url, ' ');
    if (/[\u200b-\u200d\ufeff]/u.test(clean)) clean = clean.replace(/[\u200b-\u200d\ufeff]/gu, '');
    const mention = clean.match(/^\s*@(\w{1,15})\b/u)?.[1].toLowerCase();
    const target = mention === handle ? null : mention;
    let body = /i/iu.test(clean) ? clean.replace(/\bi[._ -]?d[._ -]?i[._ -]?o[._ -]?t\b/giu, 'idiot') : clean;
    if (body.includes('@')) body = body.replace(/@\w+/gu, ' ');
    if (/[ \t・._-]/u.test(body)) body = body.replace(/([ぁ-ヿ一-龯])[ \t・._-]+(?=[ぁ-ヿ一-龯])/gu, '$1');
    const matches = [];
    if (conductSignal.test(body)) {
      const skipExtra = extraContext.test(body);
      for (const [weight, category, pattern, extra] of conduct) {
        const term = body.match(pattern)?.[0] ?? (!skipExtra && body.match(extra)?.[0]);
        if (term) matches.push({ weight, category, term });
      }
    }
    const attackCount = matches.length;
    // すべての勧誘条件に必要な連絡・送金表現がない投稿では近接検索を省く。
    if (/D|LINE|ライン|テレグラム|シグナル|Telegram|Signal|送金|振り?込/iu.test(body)) {
      const invitation = body.replace(/D[ \t・._-]{1,3}M/giu, 'DM');
      for (const [weight, category, pattern] of offers) {
        const term = invitation.match(pattern)?.[0];
        if (term) matches.push({ weight, category, term });
      }
    }
    if (!matches.length) return {};
    // 引用や被害報告は検出数に含めず、リンクから文脈を確認できるようにする。
    const directed = !!target || /お前|てめえ|あんた|貴様|\byou(?:'re)?\b/iu.test(body);
    const candidates = matches;
    // 冒頭の注意書きだけで、独立した直接の脅しまで保留しない。
    const context = directed && matches[0].weight >= .9 ?
      body.replace(/^\s*注意喚起[。!]\s*(?=お前|てめえ|貴様)/u, '') : body;
    if (uncertain.test(context) || /(?:バカ|ばか|アホ)にしないで|(?:殺すぞ|死ねよ)と(?:書く|言う)のは/u.test(body) || mention === handle ||
        /(?:殺すぞ|晒すぞ|殴ってやる|死ねよ)(?:と|って)(?:書くな|言わないで|送るな|言われ|言うな)|(?:バカ|アホ|クズ)なのは(?:私|僕|俺)/u.test(body)) {
      return { held: true, candidates };
    }
    const start = !directed && matches[0].weight < .8 ? attackCount : 0;
    const warned = matches.length > attackCount &&
      (caution.test(body) || /注意|応募しない|応募するな|連絡しない|送金しない|送金するな|振り込まない|振り込むな|はいけません|はいけない|必要はない|必要ありません|しないで|しません|送金しても出金できない|振り込んでしま|と届く|という投稿|に気をつけ/u.test(body));
    const end = warned ? attackCount : matches.length;
    if (start === end) return { held: true, candidates };
    // 勧誘のみの場合、本文の二人称だけでは特定の宛先を確認できない。
    return { matches: matches.slice(start, end), target, directed: start < attackCount ? directed : !!target };
  }

  const article = 'article,[role=article]';
  function postId(href, handle) {
    if (!href || !URL.canParse(href, location.origin)) return;
    const parsed = new URL(href, location.origin);
    const match = parsed.pathname.match(/^\/(\w+)\/status\/(\d{1,20})\/?$/);
    if (parsed.origin === location.origin && match?.[1].toLowerCase() === handle) return match[2];
  }

  function readPost(row, handle) {
    if (row.matches('[hidden],[aria-hidden=true],[data-testid=placementTracking]') ||
        row.parentElement.closest(article + ',aside,[hidden],[aria-hidden=true],[data-testid=placementTracking]') ||
        row.querySelector('[data-testid=promotedIndicator],[data-testid=recommendation],[data-slot=promoted]')) return;
    const inside = selector => [...row.querySelectorAll(selector)].filter(el => {
      if (el.closest(article) !== row ||
          el.closest('[data-testid=quoteTweet],[data-slot=quote],blockquote,[hidden],[aria-hidden=true]')) return false;
      // 日時自身のリンクは許可し、引用カード内のリンクは除外する。
      const stamp = el.matches('time') && el.closest('a[href],[role=link][data-href]');
      const timestampOnly = stamp && stamp !== row && !stamp.querySelector('div[lang],[data-testid=tweetText],[data-slot=post-text]');
      const card = (timestampOnly ? stamp.parentElement : el).closest('[role=link]');
      return !card || card.contains(row);
    });
    if (inside('[data-testid=socialContext],[data-slot=social-context]').some(el =>
      !/^(固定|固定済み|Pinned)$/i.test(el.textContent.trim()))) return;
    const times = inside('time[datetime]');
    if (times.length > 1) return;
    const time = times[0];
    const link = time?.closest('a[href],[role=link][data-href]');
    const href = link?.href || link?.dataset.href;
    const id = postId(row.dataset.href || href, handle);
    if (!id || (href && postId(href, handle) !== id)) return;
    // 日時リンクがない行は、本人の投稿URLと投稿IDの形式を確認する。
    const date = time ? Date.parse(time.dateTime) :
      /^\d{17,19}$/.test(id) ? Number((BigInt(id) >> 22n) + 1288834974657n) : NaN;
    if (!Number.isFinite(date) || date > Date.now()) return;
    const fields = inside('[data-testid=tweetText],[data-slot=post-text]');
    // 本文専用属性がない場合は、投稿者欄や操作部を除いた一意の本文候補に限る。
    for (const selector of ['div[lang],span[lang],p[lang]', 'div[dir=auto],p[dir=auto]']) {
      if (fields.length) break;
      const candidates = inside(selector).filter(el => el.textContent.trim() &&
        !el.closest('a,button,header,footer,[role=button],[data-testid=User-Name],[data-slot=author]') &&
        !el.querySelector('time,button,article,[role=article],[role=button]'));
      if (candidates.length) {
        const first = candidates[0];
        if (!candidates.every(el => first.contains(el))) return { id, date, text: '' };
        fields.push(first);
      }
    }
    const field = fields.length === 1 && !fields[0].querySelector('blockquote,article,[role=article],[role=link]:not(a[href]),[data-testid=quoteTweet],[data-slot=quote]') ? fields[0] : null;
    const text = field && !inside('[data-testid=tweet-text-show-more-link]').length ? field.textContent.trim() : '';
    const words = text.replace(url, ' ').replace(/@\w+/gu, ' ');
    return { id, date, text: text.length <= 5000 && /[a-zぁ-ヿ一-龯]/iu.test(words.normalize('NFKC')) ? text : '' };
  }

  function summarize(posts, now) {
    const hits = posts.filter(p => p.matches);
    const categories = new Map(), targets = new Map();
    const increment = (map, key) => map.set(key, (map.get(key) || 0) + 1);
    for (const hit of hits) {
      for (const m of hit.matches) increment(categories, m.category);
      if (hit.target) increment(targets, hit.target);
    }
    const days = 86400000;
    const dates = hits.map(p => p.date);
    const span = hits.length ? Math.floor((Math.max(...dates) - Math.min(...dates)) / days) : 0;
    const repeat = Math.max(0, ...categories.values());
    const focus = Math.max(0, ...targets.values());
    const fraction = hits.length / (posts.length || 1);
    // 各投稿の最大の重みを一度だけ使い、軽い表現1件で頻度が満点になるのを防ぐ。
    const weights = hits.map(p => Math.max(...p.matches.map(m => m.weight)));
    const peak = Math.max(0, ...weights);
    const parts = [
      [label('重み付き頻度', 'Weighted frequency'), policy.frequency * weights.reduce((a, b) => a + b, 0) / (posts.length || 1)],
      [label('最大深刻度', 'Peak severity'), policy.severity * peak],
      [label('反復', 'Repetition'), policy.repeat * Math.min(1, Math.max(0, repeat - 1) / 2)],
      [label('継続', 'Duration'), policy.duration * (span >= policy.spanDays)],
      [label('宛先', 'Directed'), policy.directed * hits.some(p => p.directed)],
      [label('集中', 'Focus'), policy.focus * (focus >= 2)],
      [label('直近', 'Recent'), policy.recent * dates.some(d => now - d <= policy.recentDays * days)],
    ];
    const score = Math.min(100, Math.round(parts.reduce((sum, [, value]) => sum + value, 0)));
    return { hits, fraction, repeat, focus, span, parts, score };
  }

  const limitKey = 'profileSignals.postLimit';
  const savedLimit = GM_getValue(limitKey, 100);
  let limit = policy.limits.includes(savedLimit) ? savedLimit : 100;
  let sample;
  function resetSample() {
    clearTimeout(sample?.timer);
    sample = undefined;
  }
  function collect(main, handle) {
    if (sample?.handle !== handle) sample = { handle, rows: new Map(), cache: new WeakMap(), revision: 0 };
    if (!limit || sample.error) return sample;
    // 同じ画面で連続する更新をまとめ、末尾の変更も拾う。
    if (performance.now() < sample.nextScan) {
      sample.timer ??= setTimeout(() => {
        if (sample?.handle === handle) {
          sample.timer = undefined;
          schedule();
        }
      }, 300);
      return sample;
    }
    sample.nextScan = performance.now() + 250;
    try {
      for (const row of main.querySelectorAll(article)) {
        const post = sample.cache.get(row) || readPost(row, handle);
        if (!post) continue;
        const old = sample.rows.get(post.id);
        if (!old && sample.rows.size >= limit) continue;
        sample.cache.set(row, post);
        if (old && old.text === post.text && old.date === post.date) continue;
        if (post.text) Object.assign(post, detect(post.text, handle));
        sample.rows.set(post.id, post);
        sample.revision++;
      }
    } catch {
      sample.error = true;
    }
    return sample;
  }

  function panel(bar, data, total) {
    const all = [...data.rows.values()];
    const posts = all.filter(p => p.text && !p.held);
    const held = all.filter(p => p.held).length;
    const now = Date.now();
    const { hits, fraction, repeat, focus, span, parts, score } = summarize(posts, now);
    const add = (parent, tag, text) => {
      const el = document.createElement(tag);
      el.textContent = text;
      parent.append(el);
      return el;
    };
    bar.setAttribute(owner, 'profile');
    if (total) {
      const count = total.count.toLocaleString(ja ? 'ja-JP' : 'en-US');
      add(bar, 'span', label('総ポスト数（X表示）：', 'Total posts (X): ') +
        (total.approximate ? label('約', '≈ ') : '') + count + label('件', ''));
    } else if (limit) {
      add(bar, 'span', label('総ポスト数（確認下限）：', 'Total posts (lower bound): ') + all.length + label('件以上', '+'));
    }
    if (!limit) return;
    add(bar, 'span', label('確認済み（リポスト除く）：', 'Observed excluding reposts: ') + all.length + '/' + limit);
    const details = add(bar, 'details', '');
    bar.prepend(details);
    const note = data.error ? label('取得失敗', 'Read failed') :
      !posts.length && mainBusy() ? label('取得中', 'Loading') :
      !posts.length && held ? label('文脈確認が必要', 'Check context') :
      posts.length ? '' : all.length ? label('判定可能な本文なし', 'No assessable text') :
      label('本人の投稿未確認', 'No verified posts');
    const [, background, foreground, level] = policy.bands.find(([min]) => score >= min);
    const title = add(details, 'summary', '');
    title.style.cursor = 'pointer';
    const badge = add(title, 'span', label('危険度：', 'Risk: ') + (posts.length ? score + '%' : label('検出' + score + '点', score + ' points detected')));
    Object.assign(badge.style, {
      display: 'inline-block', padding: '.1em .65em', borderRadius: '1em', fontWeight: 'bold',
      backgroundColor: background, color: foreground,
    });
    const reason = data.error ? note :
      posts.length < policy.regular ? label('対象が5件未満', 'Fewer than five assessed') :
      all.length - posts.length >= posts.length ? label('対象外が半数以上', 'At least half excluded') : '';
    const provisional = posts.length > 0 && !!reason;
    const verdict = note || (hits.length ? level : label('攻撃表現・勧誘の検出なし', 'No flagged expressions'));
    title.append((provisional ? label(' 暫定', ' Provisional') : '') + label('（', ' (') + verdict + label('）', ')') +
      label('　参考値・対象', ' · Sample: ') + posts.length + label('件', '') +
      label('／検出', ' · Flagged: ') + hits.length + label('件', '') + (hits.some(p => p.matches[0].weight >= .9) ?
        label('　重大表現候補あり', ' · Severe expression detected') : ''));
    const line = text => add(details, 'div', text);
    if (provisional) line(label('暫定の理由：', 'Provisional reason: ') + reason);
    line(label('閲覧した範囲の参考値。人格・将来の行動の予測や安全の保証ではありません。',
      'Local sample only. Not a prediction, character assessment or guarantee of safety.'));
    line(label('先着順・全履歴未取得。文脈保留 ', 'First seen, partial history. Ambiguous: ') + held +
      label('／本文未確認 ', ' · No full text: ') + (all.length - posts.length - held));
    line(label('検出 ', 'Flagged: ') + hits.length + (posts.length ? ' (' + Math.round(fraction * 100) + '%)' : '') +
      label('／同種最多 ', ' · Same category max: ') + repeat + label('／同一宛先最多 ', ' · Same recipient max: ') + focus +
      label('／検出期間（日） ', ' · Span in days: ') + span);
    if (posts.length) line(parts.map(([name, value]) => name + ' ' + Math.round(value * 10) / 10).join(' + '));
    const dates = posts.map(p => p.date);
    const date = ms => new Date(ms).toLocaleDateString();
    if (dates.length) line(date(Math.min(...dates)) + ' – ' + date(Math.max(...dates)));
    line(label('信頼度（件数目安）：', 'Confidence by sample size: ') +
      (!note && !provisional && posts.length >= policy.moderate ? label('中', 'moderate') : label('低', 'low')) +
      label('／最終分析 ', ' · Analyzed: ') + new Date(now).toLocaleString());
    for (const hit of [...hits, ...all.filter(p => p.held)]) {
      const prefix = hit.held ? label('保留・加点なし ', 'Excluded from score: ') : '';
      const link = add(details, 'a', prefix + date(hit.date) + ' · ' + (hit.matches || hit.candidates).map(m =>
        m.category + ' (' + m.weight + ') ' + m.term).join(' / '));
      if (hit.held) link.dataset.held = 'true';
      link.href = '/' + data.handle + '/status/' + hit.id;
      link.style.display = 'block';
    }
  }

  function mainBusy() {
    return !!document.querySelector('main[aria-busy=true],main section[aria-busy=true],main section > [role=progressbar]');
  }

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
    if (aboutLinks.length !== 1) {
      // 仮想スクロールで登録日が外れても、照合済みのプロフィールだけ集計を続ける。
      if (!aboutLinks.length && sample?.handle === handle.toLowerCase()) collect(main, sample.handle);
      return;
    }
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
    const data = collect(main, handle.toLowerCase());
    const previousPanel = active.get(anchor)?.bar;
    const expanded = previousPanel?.querySelector('details')?.open;
    const focused = previousPanel?.contains(document.activeElement) && document.activeElement;
    display(anchor, JSON.stringify([handle, total, summary, data.revision, limit, data.error, mainBusy()]), ({ bar }) => {
      panel(bar, data, total);
      if (expanded && bar.querySelector('details')) bar.querySelector('details').open = true;
      if (summary) {
        const average = document.createElement('strong');
        average.textContent = summary;
        average.title = label('総ポスト数 ÷ 登録月初からの経過日数（概算）', 'Total posts divided by days since the start of the join month');
        const daily = document.createElement('span');
        daily.append(average, label('（プロフィール総数基準）', ' (profile total)'));
        bar.append(daily);
      }
    }, { refs: [data] });
    const nextPanel = active.get(anchor).bar;
    if (focused && nextPanel !== previousPanel) {
      const selector = focused.matches('a') ? 'a[href="' + focused.pathname + '"]' : focused.localName;
      nextPanel.querySelector(selector)?.focus({ preventScroll: true });
    }
  }

  let previous = '';
  function refresh() {
    const route = location.pathname;
    const match = route.match(/^\/(\w{1,15})(?:\/(with_replies|retweets|reposts|media))?\/?$/);
    if (route !== previous) {
      if (!match || match[1].toLowerCase() !== sample?.handle) resetSample();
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
  GM_registerMenuCommand(label('危険度の表示設定・再集計', 'Change sample limit and clear'), () => {
    const input = prompt(label('確認件数（50 / 100 / 200、0で停止・消去）', 'Post limit (50 / 100 / 200, 0 to disable and clear)'), String(limit));
    if (!input?.trim()) return;
    const n = Number(input);
    if (!policy.limits.includes(n)) return;
    GM_setValue(limitKey, n);
    limit = n;
    resetSample();
    schedule();
  });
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
        // 同一バッチ内の全変更を反映。行の移動や祖先の変更時は再照合する。
        if (!sample) break;
        const row = element?.closest(article);
        if (row && !row.parentElement?.closest(article) &&
            ![...record.addedNodes].some(node => node.matches?.(article) || node.querySelector?.(article))) {
          sample.cache.delete(row);
        } else if (!row && record.type === 'childList') {
          // 投稿の外側で兄弟が増減しても既存行の本文は変わらない。再挿入した行は再取得する。
          for (const node of record.addedNodes) {
            if (node.matches?.(article)) sample.cache.delete(node);
            node.querySelectorAll?.(article).forEach(child => sample.cache.delete(child));
          }
        } else sample.cache = new WeakMap();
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
