// ==UserScript==
// @name         X Auto Select Following Latest Sort
// @name:ja      Xのフォロー中・最新順を自動選択
// @namespace    https://github.com/Red-Frame-X/Prototype
// @license      CC0-1.0
// @version      202612170259
// @description  Xのホームで「フォロー中」を既定選択し、並べ替えメニューではタブを開くたびに初回のみ「直近」「最新」「Latest」を自動選択し、その後は手動で変更できます。
// @author       Red-Frame-X
// @match        https://x.com/*
// @match        https://twitter.com/*
// @updateURL    https://github.com/Red-Frame-X/Prototype/raw/refs/heads/main/UserScript/x-auto-select-following-latest-sort.user.js
// @downloadURL  https://github.com/Red-Frame-X/Prototype/raw/refs/heads/main/UserScript/x-auto-select-following-latest-sort.user.js
// @icon         https://www.google.com/s2/favicons?sz=64&domain=x.com
// @grant        none
// @run-at       document-idle
// ==/UserScript==

(function () {
    'use strict';

    const TARGET_TEXTS = new Set(['直近', '最新', 'Latest']);
    let processedMenus = new WeakSet();
    const pendingMenus = new Set();
    let frameId = 0;

    let followingFrameId = 0;
    let lastPathname = location.pathname;
    let followingSelectionRequested = false;
    let currentTabKey = null;
    let sortInitialized = false;
    const activeTabKey = () => {
        const tabs = [...document.querySelectorAll('[role="tablist"] [role="tab"][aria-selected="true"]')];
        if (tabs.length !== 1) return null;
        const tab = tabs[0];
        const label = tab.textContent.trim();
        return label ? JSON.stringify([tab.getAttribute('href') || '', label]) : null;
    };

    const syncPath = () => {
        if (location.pathname !== lastPathname) {
            lastPathname = location.pathname;
            followingSelectionRequested = false;
            currentTabKey = null;
            sortInitialized = false;
            processedMenus = new WeakSet();
        }
    };

    const syncTab = () => {
        if (location.pathname !== '/home') return null;
        const key = activeTabKey();
        if (key && key !== currentTabKey) {
            currentTabKey = key;
            sortInitialized = false;
            processedMenus = new WeakSet();
        }
        return key;
    };

    // ホームの「フォロー中」を自動選択
    const selectFollowingTab = () => {
        followingFrameId = 0;

        syncPath();
        if (location.pathname !== '/home') return;

        for (const tab of document.querySelectorAll('[role="tab"]')) {
            const label = (tab.textContent || '').trim();
            if (label !== 'フォロー中' && label !== 'Following') continue;

            if (tab.getAttribute('aria-selected') === 'true') {
                followingSelectionRequested = true;
                return;
            }
            if (!followingSelectionRequested && tab.isConnected) {
                followingSelectionRequested = true;
                tab.click();
            }
            return;
        }
    };

    const queueFollowingTabSelection = () => {
        if (!followingFrameId) {
            followingFrameId = requestAnimationFrame(selectFollowingTab);
        }
    };

    // 並べ替えメニューの「最新」を自動選択
    const handleMenu = (menu) => {
        syncPath();
        if (location.pathname !== '/home' || !menu.isConnected || processedMenus.has(menu)) return;

        const tabKey = syncTab();
        if (!tabKey || sortInitialized) return;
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
        sortInitialized = true;
        const checked = latestItem.getAttribute('aria-checked');
        const isLatestSelected = checked !== null ? checked === 'true'
            : [...latestItem.querySelectorAll('svg path')].some(path => path.getAttribute('d') === 'M9.64 18.952l-5.55-4.861 1.317-1.504 3.951 3.459 8.459-10.948L19.4 6.32 9.64 18.952z');

        if (!isLatestSelected && latestItem.isConnected) {
            latestItem.click();
        }
    };

    const flushMenus = () => {
        frameId = 0;
        for (const menu of pendingMenus) {
            handleMenu(menu);
        }
        pendingMenus.clear();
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

    // DOM更新時に選択状態を再確認
    const observer = new MutationObserver((mutations) => {
        syncPath();
        syncTab();
        for (const mutation of mutations) {
            for (const node of mutation.addedNodes) {
                inspectAddedNode(node);
            }
        }
        queueFollowingTabSelection();
    });

    observer.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['aria-selected'] });
    syncTab();
    queueFollowingTabSelection();
    for (const menu of document.querySelectorAll('[role="menu"]')) {
        queueMenu(menu);
    }
})();
