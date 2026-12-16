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
        const document = { body, documentElement: {}, getElementById: () => portal ? null : mounted, querySelectorAll: () => [] };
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

 // 新UIのradioとタブ再訪を検証する。
{
    let active = 'ホーム', checked = false, clicks = 0, observer;
    let frames = [];
    const location = {pathname: '/Red_Frame_X/communities'};
    const radio = {disabled: false, get checked() {return checked;},
        closest: () => ({textContent: '新しい順'}),
        click() {clicks++; checked = true;}};
    const document = {body: {querySelectorAll: () => []}, querySelectorAll(selector) {
        if (selector.includes('radioGroupsort')) return [radio];
        if (selector.includes('tablist')) return [{textContent: active, getAttribute: () => null}];
        return [];
    }};
    vm.runInNewContext(source, {document, location, Element: class {},
        MutationObserver: class {constructor(cb) {observer = cb;} observe() {}},
        requestAnimationFrame(cb) {frames.push(cb); return frames.length;}});
    function flush() {while (frames.length) {const batch = frames; frames = []; batch.forEach(cb => cb());}}
    function change() {observer([{addedNodes: []}]); flush();}
    flush(); assert.equal(clicks, 1);
    checked = false; change(); assert.equal(clicks, 1);
    active = '別タブ'; change(); assert.equal(clicks, 2);
    checked = false; active = 'ホーム'; change(); assert.equal(clicks, 3);
    active = '別タブ'; change(); assert.equal(clicks, 3);
    location.pathname = '/home'; checked = false; change(); assert.equal(clicks, 3);
    location.pathname = '/Red_Frame_X/communities'; change(); assert.equal(clicks, 4);
}
