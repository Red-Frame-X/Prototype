// ==UserScript==
// @name         X Auto Select Community Latest Sort
// @name:ja      Xのコミュニティを直近順に自動選択
// @namespace    https://github.com/Red-Frame-X/Prototype
// @license      CC0-1.0
// @version      202612170259
// @description  Xの並べ替えメニューで「新しい順」「直近」「Latest」のいずれかが未選択なら自動で選びます。コミュニティのタブを開くたびに初回のみ自動選択し、その後は手動で変更できます。
// @author       Red-Frame-X
// @match        https://x.com/*
// @match        https://twitter.com/*
// @updateURL    https://github.com/Red-Frame-X/Prototype/raw/refs/heads/main/UserScript/x-auto-select-community-latest-sort.user.js
// @downloadURL  https://github.com/Red-Frame-X/Prototype/raw/refs/heads/main/UserScript/x-auto-select-community-latest-sort.user.js
// @icon         https://www.google.com/s2/favicons?sz=64&domain=x.com
// @grant        none
// @run-at       document-idle
// ==/UserScript==

(function () {
    'use strict';

    const TARGET_TEXTS = new Set(['新しい順', '直近', 'Latest']);
    let processedMenus = new WeakSet();
    const pendingMenus = new Set();
    let frameId = 0;
    let currentPath = location.pathname;
    let initialized = false;
    let opened = false;
    let currentTabKey = null;
    const RADIO = '[data-testid="sheetDialog"] [data-testid="radioGroupsort"] input[type="radio"][name="sort"]';
    const isCommunityHome = () => /^\/[\w]+\/communities\/?$/.test(location.pathname);
    const initializeRadio = () => {
        syncPath();
        syncTab();
        if (initialized || !isCommunityHome() || !currentTabKey) return;
        for (const radio of document.querySelectorAll(RADIO)) {
            const label = radio.closest('label');
            if (!label || !TARGET_TEXTS.has(label.textContent.trim()) || radio.disabled) continue;
            initialized = true;
            if (!radio.checked) radio.click();
            return;
        }
        if (opened) return;
        const tab = [...document.querySelectorAll('a[role="tab"][aria-selected="true"]')].find(el =>
            el.pathname === location.pathname && el.origin === location.origin &&
            /^(ホーム|Home)$/.test(el.textContent.trim()) && el.querySelector('svg'));
        if (tab) {
            opened = true;
            tab.click();
        }
    };
    const syncPath = () => {
        if (currentPath !== location.pathname) {
            currentPath = location.pathname;
            initialized = false;
            opened = false;
            currentTabKey = null;
            processedMenus = new WeakSet();
        }
    };

    const syncTab = () => {
        if (!isCommunityHome()) return;
        const tabs = [...document.querySelectorAll('[role="tablist"] [role="tab"][aria-selected="true"]')];
        if (tabs.length !== 1) return;
        const tab = tabs[0];
        const label = tab.textContent.trim();
        if (!label) return;
        const key = JSON.stringify([tab.getAttribute('href') || '', label]);
        if (key !== currentTabKey) {
            currentTabKey = key;
            initialized = false;
            opened = false;
            processedMenus = new WeakSet();
        }
    };

    // 並べ替えメニューの「新しい順」（旧表記「直近」）を自動選択
    const handleMenu = (menu) => {
        syncPath();
        syncTab();
        if (location.pathname === '/home') return;
        if (initialized || !menu.isConnected || processedMenus.has(menu)) return;
        // 新しいUIでは #layers の外にもメニューが配置される。
        if (!menu.closest('#layers') && !/^\/[\w]+\/communities\/?$|^\/i\/communities(?:\/|$)/.test(location.pathname)) return;

        let latestItem = null;
        for (const item of menu.querySelectorAll('[role^="menuitem"]')) {
            const text = item.textContent ? item.textContent.trim() : '';
            if (TARGET_TEXTS.has(text)) {
                latestItem = item;
                break;
            }
        }

        if (!latestItem) return;

        processedMenus.add(menu);
        initialized = true;
        const checked = latestItem.getAttribute('aria-checked');
        const isSelected = checked !== null
            ? checked === 'true'
            : latestItem.querySelector('svg') !== null;

        if (!isSelected && latestItem.isConnected) {
            latestItem.click();
        }
    };

    const flushMenus = () => {
        frameId = 0;
        for (const menu of pendingMenus) {
            handleMenu(menu);
        }
        pendingMenus.clear();
        initializeRadio();
    };

    const queueMenu = (menu) => {
        if (!menu || processedMenus.has(menu)) return;

        pendingMenus.add(menu);
        if (!frameId) {
            frameId = requestAnimationFrame(flushMenus);
        }
    };

    const inspectAddedNode = (node) => {
        if (!(node instanceof Element)) return;

        queueMenu(node.matches('[role="menu"]') ? node : node.closest('[role="menu"]'));
        for (const menu of node.querySelectorAll('[role="menu"]')) {
            queueMenu(menu);
        }
    };

    // #layers の有無にかかわらず、追加されたメニューを監視する。
    const attachObserver = (root) => {
        const observer = new MutationObserver((mutations) => {
            syncPath();
            syncTab();
            if (!initialized && isCommunityHome() && !frameId) frameId = requestAnimationFrame(flushMenus);
            for (const mutation of mutations) {
                for (const node of mutation.addedNodes) {
                    inspectAddedNode(node);
                }
            }
        });
        observer.observe(root, { childList: true, subtree: true, attributes: true, attributeFilter: ['aria-selected'] });
        // 監視開始時に既に表示されているメニューも処理する。
        for (const menu of root.querySelectorAll('[role="menu"]')) {
            queueMenu(menu);
        }
    };

    // 旧UIの #layers と新UIのポータルを同じ監視処理で扱う。
    attachObserver(document.body);
    if (!frameId) frameId = requestAnimationFrame(flushMenus);
})();
