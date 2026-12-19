// ==UserScript==
// @name         X Post Engagement Metrics
// @name:ja      𝕏 ポストエンゲージメント表示
// @namespace    https://github.com/Red-Frame-X/Prototype
// @license      CC0-1.0
// @version      202612200005
// @description  𝕏のポスト下に表示回数、公開反応数と独自の公開反応率を表示します。
// @author       Red-Frame-X
// @icon         https://www.google.com/s2/favicons?sz=64&domain=x.com
// @match        https://x.com/*
// @updateURL    https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-post-engagement-metrics.user.js
// @downloadURL  https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-post-engagement-metrics.user.js
// @grant        none
// @noframes
// @run-at       document-idle
// ==/UserScript==

(() => {
  'use strict';

  const post = 'article[data-testid="tweet"]';
  const panel = '[data-rfx-metrics]';
  const group = '[role="group"]';
  const boundary = 'article, div[role="link"], [data-testid="tweetText"]';
  const actions = {
    like: '[data-testid="like"], [data-testid="unlike"]',
    repost: '[data-testid="retweet"], [data-testid="unretweet"]',
    reply: '[data-testid="reply"]',
    save: '[data-testid="bookmark"], [data-testid="removeBookmark"]',
    views: 'a[href*="/analytics"]',
  };
  const units = {
    like: 'いいね|likes?',
    repost: 'リポスト|reposts?|retweets?',
    reply: '返信|repl(?:y|ies)',
    save: 'ブックマーク|bookmarks?',
    views: '表示回数|表示|回表示|views?|impressions?',
  };
  const digits = String.raw`(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?[KM万億]?`;
  const labels = {};
  for (const [key, unit] of Object.entries(units)) {
    labels[key] = new RegExp(
      String.raw`(?:^|、|,\s+|。)\s*(${digits})\s*(?:件の)?(?:${unit})(?=$|[件。、.,\s])`, 'i');
  }
  const plain = new RegExp('^' + digits + '$', 'i');
  const factors = { K: 1e3, M: 1e6, 万: 1e4, 億: 1e8 };
  const format = new Intl.NumberFormat('ja-JP');
  const detailViews = new Map();
  const cacheLimit = 256;
  const cacheTTL = 5 * 60 * 1000;

  function parse(raw) {
    if (!raw || !plain.test(raw)) return null;
    const factor = factors[raw.slice(-1).toUpperCase()];
    if (!factor && raw.includes('.')) return null;
    const number = Number((factor ? raw.slice(0, -1) : raw).replaceAll(',', ''));
    const value = Math.round(number * (factor || 1));
    return Number.isSafeInteger(value) ? { value, approx: Boolean(factor) } : null;
  }

  function read(bar, key, id) {
    const nodes = [...bar.querySelectorAll(actions[key])].filter(node =>
      node.closest(group) === bar && node.closest(boundary) === bar.closest('article'));
    if (nodes.length > 1) return null;
    const node = nodes[0];
    if (key === 'views' && node && (!id || !node.pathname.endsWith('/status/' + id + '/analytics'))) {
      return null;
    }
    // 省略表示よりも、ボタンやグループに明記された実数を優先する。
    const candidates = [
      node?.getAttribute('aria-label')?.match(labels[key])?.[1],
      bar.getAttribute('aria-label')?.match(labels[key])?.[1],
      node?.textContent.trim(),
    ].map(parse);
    return candidates.find(n => n && !n.approx) || candidates.find(Boolean);
  }

  function show(n) {
    return n ? (n.approx ? '約' : '') + format.format(n.value) : '—';
  }

  function render(article) {
    if (!article.isConnected) return;
    const own = selector => [...article.querySelectorAll(selector)]
      .filter(node => node.closest(boundary) === article);
    const old = own(panel);
    const bars = own(group).filter(bar => Object.values(actions).some(selector =>
      [...bar.querySelectorAll(selector)].some(node =>
        node.closest(boundary) === article && node.closest(group) === bar)));
    const ids = new Set(own('a[href*="/status/"] time').map(time =>
      time.closest('a').pathname.match(/\/status\/(\d+)\/?$/)?.[1]).filter(Boolean));
    const bar = bars[0];
    if (article.parentElement.closest(post) || !article.matches(post) || bars.length !== 1 || ids.size > 1) {
      old.forEach(node => node.remove());
      return;
    }
    const [id] = ids;
    const get = key => read(bar, key, id);
    const counts = ['like', 'repost', 'reply'].map(get);
    let views = get('views');
    const detailId = location.pathname.match(/\/status\/(\d+)\/?$/)?.[1];
    const analytics = id && own(actions.views).filter(node =>
      node.pathname.endsWith('/status/' + id + '/analytics'));
    if (id && detailId === id && analytics.length === 1) {
      const link = analytics[0];
      const detail = parse(link.getAttribute('aria-label')?.match(labels.views)?.[1])
        || parse(link.textContent.trim().match(labels.views)?.[1])
        || parse(link.textContent.trim());
      views = views && !views.approx ? views : detail || views;
      if (views) {
        detailViews.delete(id);
        detailViews.set(id, { views, time: Date.now() });
        if (detailViews.size > cacheLimit) detailViews.delete(detailViews.keys().next().value);
      }
    } else if (!views && id && own(actions.views).length === 0) {
      const cached = detailViews.get(id);
      if (cached && Date.now() - cached.time < cacheTTL) views = { ...cached.views, approx: true };
      else detailViews.delete(id);
    }
    const saved = get('save');
    if (![...counts, views, saved].some(Boolean)) {
      old.forEach(node => node.remove());
      return;
    }
    const sum = counts.every(Boolean) ? counts.reduce((s, n) => s + n.value, 0) : null;
    const total = Number.isSafeInteger(sum) && sum >= 0
      ? { value: sum, approx: counts.some(n => n.approx) } : null;
    const rate = total && views?.value
      ? (total.approx || views.approx ? '約' : '') + (sum / views.value * 100).toFixed(2) + '%'
      : '—';
    const summary = `表示 ${show(views)} ｜ 公開反応 ${show(total)} ｜ 公開反応率 ${rate}`;
    const detail = `いいね ${show(counts[0])} ｜ RP ${show(counts[1])} ｜ 返信 ${show(counts[2])}`
      + (saved ? ' ｜ 保存 ' + show(saved) : '');
    let box = old.find(node => node === bar.nextElementSibling);
    old.forEach(node => { if (node !== box) node.remove(); });
    if (!box) {
      box = document.createElement('div');
      box.dataset.rfxMetrics = '';
      box.style.cssText = 'font:12px/1.5 system-ui;white-space:normal;overflow-wrap:anywhere;'
        + 'margin-block:4px;max-width:100%;min-width:0;pointer-events:none;text-align:right';
      box.append(document.createElement('strong'), document.createElement('div'));
      bar.after(box);
    }
    if (box.firstChild.textContent !== summary) box.firstChild.textContent = summary;
    if (box.lastChild.textContent !== detail) box.lastChild.textContent = detail;
  }

  const pending = new Set();
  let frame = 0;
  function queue(article) {
    pending.add(article);
    if (!frame) frame = requestAnimationFrame(() => {
      frame = 0;
      for (const item of pending) render(item);
      pending.clear();
    });
  }

  const root = document.getElementById('react-root') || document.body;
  new MutationObserver(records => {
    for (const record of records) {
      const target = record.target.nodeType === 1 ? record.target : record.target.parentElement;
      if (!target || target.closest(panel)) continue;
      const article = target.closest('article');
      if (article) queue(article);
      for (const node of record.addedNodes) {
        if (node.nodeType !== 1 || node.matches(panel)) continue;
        if (node.matches(post)) queue(node);
        node.querySelectorAll(post).forEach(queue);
      }
    }
  }).observe(root, {
    subtree: true, childList: true, characterData: true,
    attributeFilter: ['aria-label', 'data-testid', 'href', 'role'],
  });
  root.querySelectorAll(post).forEach(queue);
})();
