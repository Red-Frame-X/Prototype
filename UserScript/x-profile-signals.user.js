// ==UserScript==
// @name         X Profile Signals
// @name:ja      Xのプロフィール確認支援
// @namespace    https://github.com/Red-Frame-X/Prototype
// @version      202612121651
// @description  Xの一覧で勧誘に関連する語句と点数を表示し、プロフィールと動画に日時の目安を補足します。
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
  const signals = [
    [4, /現金配布|お金配り|当選確定|cashgiveaway|freeairdrop/giu],
    [4, /元本保証|利益保証|必ず稼げ|guaranteedreturns|riskfreeprofit/giu],
    [2, /副業|日給|即金|不労所得|月収|passiveincome|dailyprofit/giu],
    [2, /投資|暗号資産|仮想通貨|バイナリーオプション|crypto|forex/giu],
    [2, /裏垢|大人の関係|即会い|出会い募集|hookups?|adultchat/giu],
    [2, /公式line|line追加|dmください|個別相談|友達追加|telegram|dmme/giu],
    [1, /期間限定|先着\d+名|今だけ|limitedoffer/giu],
  ];
  const normalize = text => text.normalize('NFKC').replace(/[\s\u200b-\u200d\ufeff]/gu, '');

  function assess(fields) {
    const words = new Set();
    let points = 0;
    const input = fields.map(normalize);
    for (const [weight, pattern] of signals) {
      const hits = input.flatMap(text => text.match(pattern) || []);
      if (hits.length) points += weight;
      for (const hit of hits) words.add(hit);
    }
    return { points, words };
  }

  const owner = 'data-rfx-signals';
  const own = '[' + owner + ']';
  const style = document.createElement('style');
  style.textContent = `
    [data-rfx-signals] { display:flex; flex-wrap:wrap; align-items:center; gap:.4em;
      padding:.25em .6em; font:normal .8rem/1.5 system-ui; overflow-wrap:anywhere;
      color:CanvasText; background:Canvas; color-scheme:light dark; }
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

  function display(node, signature, render, refs = []) {
    const current = active.get(node);
    if (current && current.signature === signature && current.bar.previousElementSibling === node &&
        refs.every((ref, i) => ref === current.refs[i])) return;
    clear(node);
    const bar = document.createElement('div');
    bar.setAttribute(owner, 'info');
    const state = { bar, signature, refs, ranges: [] };
    active.set(node, state);
    render(state);
    node.after(bar);
  }

  function emphasize(field, state) {
    if (!highlights || !field) return;
    const walker = document.createTreeWalker(field, NodeFilter.SHOW_TEXT);
    for (let text; (text = walker.nextNode());) {
      for (const [, pattern] of signals) {
        for (const match of text.data.matchAll(pattern)) {
          const range = new Range();
          range.setStart(text, match.index);
          range.setEnd(text, match.index + match[0].length);
          state.ranges.push(range);
          highlights.add(range);
        }
      }
    }
  }

  function readRow(row) {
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
      const { points, words } = assess(info.fields);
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
        if (words.size) info.refs.slice(0, 2).forEach(el => emphasize(el, state));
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
    }, info.refs);
  }

  // ヘッダー内の総数だけを使い、自己紹介、投稿、関連アカウントの数値を除く。
  function postTotal(main, anchor) {
    const values = new Set();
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
      if (Number.isSafeInteger(Math.round(n))) values.add(Math.round(n));
    }
    return values.size === 1 ? [...values][0] : null;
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
    if (aboutLinks.length !== 1) return;
    const about = aboutLinks[0];
    const month = about.textContent.match(/(\d{4})\s*年\s*(\d{1,2})\s*月/);
    const english = about.textContent.match(/Joined\s+([A-Za-z]+)\s+(\d{4})/);
    const months = 'January February March April May June July August September October November December'.split(' ');
    const year = Number(month?.[1] ?? english?.[2]);
    const index = month ? Number(month[2]) - 1 : months.indexOf(english?.[1]);
    let summary;
    if (index >= 0 && index < 12 && year >= 2006) {
      const start = Date.UTC(year, index);
      const days = (Date.now() - start) / 86400000;
      const photoFirst = photo && (photo.compareDocumentPosition(about) & Node.DOCUMENT_POSITION_FOLLOWING);
      let posts = days >= 31 ? postTotal(main, photoFirst ? photo : about) : null;
      // タブ側の見出しがメディア件数などに変わっても、同じ登録月の総ポスト数を使う。
      if (posts !== null) lastTotal = { handle, start, posts };
      else if (tab && days >= 31 && lastTotal?.start === start) posts = lastTotal.posts;
      else lastTotal = undefined;
      if (posts !== null) {
        summary = label('1日平均 約', 'Daily average ≈ ') + (posts / days).toFixed(2) + label('件/日', ' posts/day');
      }
    }
    keep.add(about);
    display(about, JSON.stringify([handle, summary]), ({ bar }) => {
      const search = document.createElement('a');
      search.href = '/search?q=' + encodeURIComponent('from:' + handle + ' -filter:retweets');
      search.textContent = label('リポストを除いて検索', 'Search original posts');
      bar.append(search);
      if (summary) {
        const average = document.createElement('strong');
        average.textContent = summary;
        average.title = label('総ポスト数 ÷ 登録月初からの経過日数（概算）', 'Total posts divided by days since the start of the join month');
        bar.append(average);
      }
    });
  }

  function videoDates(main, keep) {
    for (const post of main.querySelectorAll('[role=article][data-href]')) {
      const match = post.dataset.href.match(/^\/\w+\/status\/(\d{17,19})$/);
      if (!match || !post.querySelector('video') || ![...post.querySelectorAll('a[href]')].some(a =>
        a.origin === location.origin && a.pathname === post.dataset.href)) continue;
      // ポストのSnowflake ID上位ビットからUTCミリ秒を求める。
      const timestamp = Number((BigInt(match[1]) >> 22n) + 1288834974657n);
      if (timestamp > Date.now()) continue;
      keep.add(post);
      display(post, post.dataset.href, ({ bar }) => {
        bar.textContent = label('推定投稿日 ', 'Estimated post date ') + new Date(timestamp).toLocaleDateString();
      });
    }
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
        for (const row of main.querySelectorAll('section ul > li > [role=link][data-href]')) {
          const info = readRow(row);
          if (!info) continue;
          keep.add(row);
          inspect(row, info);
        }
      }
    } else if (main) {
      if (match) profile(main, match[1], match[2], keep);
      if (match?.[2] === 'media' && main.querySelector('a[href$="/' + match[1] + '/about"]')) videoDates(main, keep);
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
    for (const record of records) {
      const element = record.target.nodeType === Node.ELEMENT_NODE ? record.target : record.target.parentElement;
      if (element?.closest(own)) continue;
      if (record.type === 'childList' && !record.removedNodes.length &&
          [...record.addedNodes].every(node => node.matches?.(own))) continue;
      if (element?.closest('main') || record.target === document.body ||
          [...record.addedNodes, ...record.removedNodes].some(node => node.matches?.('main') || node.querySelector?.('main'))) {
        schedule();
        break;
      }
    }
  });
  observer.observe(document.body, {
    childList: true, subtree: true, characterData: true, attributes: true,
    attributeFilter: ['href', 'data-href', 'aria-selected', 'aria-label', 'data-icon', 'data-slot', 'role', 'dir', 'hidden', 'aria-hidden', 'data-testid'],
  });
  document.addEventListener('visibilitychange', schedule);
  window.addEventListener('popstate', schedule);
  window.addEventListener('pageshow', schedule);
  window.navigation?.addEventListener('currententrychange', schedule);
  schedule();
})();
