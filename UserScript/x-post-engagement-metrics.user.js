// ==UserScript==
// @name         X Post Engagement Metrics
// @name:ja      𝕏 ポストエンゲージメント表示
// @namespace    https://github.com/Red-Frame-X/Prototype
// @license      CC0-1.0
// @version      202612221713
// @description  𝕏のポスト下に表示回数、公開反応数と独自の公開反応率を表示します。
// @author       Red-Frame-X
// @icon         https://www.google.com/s2/favicons?sz=64&domain=x.com
// @match        https://x.com/*
// @updateURL    https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-post-engagement-metrics.user.js
// @downloadURL  https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-post-engagement-metrics.user.js
// @grant        none
// @inject-into  page
// @noframes
// @run-at       document-start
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

  const graphqlViews = new Map();
  function isGraphQL(raw) {
    try {
      const url = new URL(raw, location.href);
      return url.origin === location.origin && url.pathname.startsWith('/i/api/graphql/');
    } catch {
      return false;
    }
  }

  function collectViews(data) {
    const stack = [data];
    let changed = false;
    let remaining = 50000;
    while (stack.length && remaining-- > 0) {
      const item = stack.pop();
      if (!item || typeof item !== 'object') continue;
      if (item.__typename === 'Tweet' && typeof item.rest_id === 'string'
          && /^\d+$/.test(item.rest_id) && typeof item.views?.count === 'string'
          && /^\d+$/.test(item.views.count)) {
        const value = Number(item.views.count);
        if (Number.isSafeInteger(value)) {
          graphqlViews.delete(item.rest_id);
          graphqlViews.set(item.rest_id, { views: { value, approx: false }, time: Date.now() });
          if (graphqlViews.size > cacheLimit) graphqlViews.delete(graphqlViews.keys().next().value);
          changed = true;
        }
      }
      for (const value of Object.values(item)) {
        if (value && typeof value === 'object') stack.push(value);
      }
    }
    if (changed) document.querySelectorAll(post).forEach(queue);
  }

  // 既存の通信を変更せず、対象レスポンスのコピーだけを解析する。
  const originalFetch = window.fetch;
  if (typeof originalFetch === 'function') {
    window.fetch = function (...args) {
      const result = Reflect.apply(originalFetch, this, args);
      result.then(response => {
        if (response.ok && isGraphQL(response.url)) {
          return response.clone().json().then(collectViews);
        }
      }).catch(() => {});
      return result;
    };
  }
  const originalSend = XMLHttpRequest.prototype.send;
  function collectXHRViews() {
    try {
      if (this.status >= 200 && this.status < 300 && isGraphQL(this.responseURL)) {
        if (this.responseType === 'json') collectViews(this.response);
        else if (!this.responseType || this.responseType === 'text') {
          collectViews(JSON.parse(this.responseText));
        }
      }
    } catch {
      // 解析失敗は元の通信に影響させない。
    }
  }
  XMLHttpRequest.prototype.send = function (...args) {
    // 中断時はloadが発火しないため、再送時も同じ関数を登録して重複を防ぐ。
    this.addEventListener('load', collectXHRViews, { once: true });
    return Reflect.apply(originalSend, this, args);
  };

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
    ];
    return preferExact(candidates);
  }

  function preferExact(values) {
    const candidates = values.map(parse);
    return candidates.find(n => n && !n.approx) || candidates.find(Boolean);
  }

  // 通信を捕捉できなかった場合は、描画済みの同じポストのデータだけを参照する。
  function readRenderedViews(article, id) {
    const key = Object.keys(article).find(name => name.startsWith('__reactFiber$'));
    if (!key) return null;
    let fiber = article[key];
    for (let depth = 0; fiber && depth < 32; depth++, fiber = fiber.return) {
      const tweet = fiber.memoizedProps?.tweet;
      if ((tweet?.rest_id ?? tweet?.id_str) !== id) continue;
      const count = tweet.views?.count;
      if (typeof count === 'string' && /^\d+$/.test(count)) return parse(count);
      if (Number.isSafeInteger(count) && count >= 0) return { value: count, approx: false };
    }
    return null;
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
    const links = id && own(actions.views);
    const analytics = id && links.filter(node =>
      node.pathname.endsWith('/status/' + id + '/analytics'));
    if (id && detailId === id && analytics.length === 1) {
      const link = analytics[0];
      const text = link.textContent.trim();
      const detail = preferExact([
        link.getAttribute('aria-label')?.match(labels.views)?.[1],
        text.match(labels.views)?.[1],
        text,
      ]);
      views = views && !views.approx ? views : detail || views;
      if (views) {
        detailViews.delete(id);
        detailViews.set(id, { views, time: Date.now() });
        if (detailViews.size > cacheLimit) detailViews.delete(detailViews.keys().next().value);
      }
    } else if (!views && id && links.length === 0) {
      const cached = detailViews.get(id);
      if (cached && Date.now() - cached.time < cacheTTL) views = { ...cached.views, approx: true };
      else detailViews.delete(id);
    }
    if (id && (!views || views.approx) && links.every(node =>
      node.pathname.endsWith('/status/' + id + '/analytics'))) {
      const cached = graphqlViews.get(id);
      if (cached && Date.now() - cached.time < cacheTTL) views = cached.views;
      else {
        graphqlViews.delete(id);
        try {
          views = readRenderedViews(article, id) || views;
        } catch {
          // React内部の参照に失敗しても、DOMの値と後続ポストの描画を維持する。
        }
      }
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

  function start() {
    const root = document.getElementById('react-root') || document.body;
    new MutationObserver(records => {
      for (const record of records) {
        const target = record.target.nodeType === 1 ? record.target : record.target.parentElement;
        if (!target || target.closest(panel)) continue;
        if (record.addedNodes.length === 1 && !record.removedNodes.length
            && record.addedNodes[0].matches?.(panel)) continue;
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
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
