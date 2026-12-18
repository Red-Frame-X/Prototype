// ==UserScript==
// @name         X Auto Select Engagement Latest Sort
// @name:ja      Xのエンゲージメントを最新順に自動選択
// @namespace    https://github.com/Red-Frame-X/Prototype
// @license      CC0-1.0
// @version      202612181855
// @description  Xのエンゲージメントのタブを開くたびに初回のみ「最新」を自動選択し、その後は手動で変更できます。
// @author       Red-Frame-X
// @match        https://x.com/*
// @match        https://twitter.com/*
// @updateURL    https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-engagement-latest-sort.user.js
// @downloadURL  https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-engagement-latest-sort.user.js
// @icon         https://www.google.com/s2/favicons?sz=64&domain=x.com
// @grant        none
// @run-at       document-idle
// ==/UserScript==

(function () {
    'use strict';

    const headings = new Set(['エンゲージメントを並べ替え', 'Sort engagements', 'Sort engagement']);
    const labels = new Set(['最新', 'Latest']);
    const check = 'M9.64 18.952l-5.55-4.861 1.317-1.504 3.951 3.459 8.459-10.948L19.4 6.32 9.64 18.952z';
    let path;
    let initialized = false;
    let opener = null;
    let frame = 0;

    const update = () => {
        frame = 0;
        if (initialized || path !== location.pathname) return;

        for (const menu of document.querySelectorAll('[role="menu"]')) {
            if (![...menu.querySelectorAll('span')].some(el => headings.has(el.textContent.trim()))) continue;
            const latest = [...menu.querySelectorAll('[role^="menuitem"]')]
                .find(item => labels.has(item.textContent.trim()));
            if (!latest || latest.matches('[aria-disabled="true"], :disabled')) return;

            initialized = true;
            const checked = latest.getAttribute('aria-checked');
            const selected = checked !== null ? checked === 'true'
                : [...latest.querySelectorAll('svg path')].some(el => el.getAttribute('d') === check);
            if (!selected) latest.click();
            // 自分で開いたメニューだけを閉じ、選択済みの項目は再クリックしない。
            else if (opener?.isConnected && opener.getAttribute('aria-expanded') === 'true') opener.click();
            return;
        }

        if (opener || document.querySelector('[role="menu"]')) return;
        const active = [...document.querySelectorAll('a[role="tab"][aria-selected="true"]')]
            .some(tab => tab.origin === location.origin && tab.pathname === path);
        if (!active) return;

        // 保存HTMLの並べ替えボタンには名前がないため、スライダーのアイコンで識別する。
        const icon = document.querySelector('button[aria-haspopup="menu"][aria-expanded="false"]:enabled path[d^="M15 13c1.864 0 3.43 1.275 3.874 3H21"]');
        if (icon) {
            opener = icon.closest('button');
            opener.click();
        }
    };

    const schedule = () => {
        if (path !== location.pathname) {
            path = location.pathname;
            initialized = false;
            opener = null;
        }
        if (!initialized && !frame && /\/status\/\d+\/(likes|retweets|quotes)\/?$/.test(path)) {
            frame = requestAnimationFrame(update);
        }
    };

    new MutationObserver(schedule).observe(document.body, {
        childList: true, subtree: true, attributes: true,
        attributeFilter: ['aria-selected', 'aria-expanded', 'aria-disabled', 'disabled'],
    });
    window.addEventListener('popstate', schedule);
    schedule();
})();
