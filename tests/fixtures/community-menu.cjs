const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(process.argv[2], 'utf8');
for (const scenario of ['existing', 'late', 'portal', 'late-portal', 'unrelated']) {
    const lateLayers = scenario === 'late' || scenario === 'late-portal';
    const portal = scenario === 'portal' || scenario === 'late-portal' || scenario === 'unrelated';
    for (const selected of [false, true]) {
        const frames = [];
        const observers = [];
        let clicks = 0;
        let checked = selected;
        class Element {}
        const item = new Element();
        Object.assign(item, {
            textContent: portal ? '新しい順' : 'Latest', isConnected: true,
            getAttribute: () => String(checked),
            querySelector: () => portal ? {} : null,
            click: () => { clicks++; checked = true; },
            matches: () => false,
            closest: () => menu,
            querySelectorAll: () => [],
        });
        const menu = new Element();
        Object.assign(menu, {
            querySelectorAll: selector => selector === '[role="menu"]' ? [] : [item],
            matches: selector => selector === '[role="menu"]',
            isConnected: true,
            closest: selector => selector === '#layers' ? (portal ? null : layers) : menu,
        });
        const layers = new Element();
        layers.querySelectorAll = () => [menu];
        layers.matches = () => false;
        layers.closest = () => null;
        let mounted = lateLayers ? null : layers;
        const body = new Element();
        body.querySelectorAll = () => lateLayers && !mounted ? [] : [menu];
        const document = { body, documentElement: {}, getElementById: () => portal ? null : mounted };
        class MutationObserver {
            constructor(callback) { this.callback = callback; observers.push(this); }
            observe(target) { this.target = target; }
            disconnect() { this.target = null; }
        }
        vm.runInNewContext(source, {
            document, Element, MutationObserver,
            location: { pathname: scenario === 'unrelated' ? '/home' : '/Red_Frame_X/communities' },
            requestAnimationFrame: callback => { frames.push(callback); return frames.length; },
        });
        if (lateLayers) {
            mounted = layers;
            observers.find(observer => observer.target === body)
                .callback([{ addedNodes: [portal ? menu : layers] }]);
        }
        while (frames.length) frames.shift()();
        assert.equal(clicks, selected || scenario === 'unrelated' ? 0 : 1, '初期メニューの未選択時だけ自動選択する');
        checked = false;
        observers.find(observer => observer.target === body).callback([{ addedNodes: [item] }]);
        while (frames.length) frames.shift()();
        assert.equal(clicks, selected || scenario === 'unrelated' ? 0 : 1, '同じメニュー内の手動変更を維持する');
    }
}
