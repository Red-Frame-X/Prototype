import subprocess
import unittest
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "UserScript"
    / "x-auto-select-following-latest-sort.user.js"
)


class FollowingLatestUserScriptContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT.read_text(encoding="utf-8")

    def test_supports_japanese_and_english_latest_labels(self):
        for label in ('直近', '最新', 'Latest'):
            self.assertIn(f"'{label}'", self.source)

    def test_accepts_menuitem_role_variants(self):
        self.assertIn("querySelectorAll('[role^=\"menuitem\"]')", self.source)

    def test_honors_aria_checked_selected_state(self):
        self.assertIn("getAttribute('aria-checked')", self.source)
        self.assertIn("checked === 'true'", self.source)

    def test_keeps_svg_selected_state_fallback(self):
        self.assertIn("querySelectorAll('svg path')", self.source)

    def test_sort_behavior(self):
        subprocess.run(['node', '-e', r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(process.argv[1], 'utf8');
let selected = 'フォロー中', observer, frames = [], clicks = 0;
const tab = () => ({textContent: selected, getAttribute: () => null});
const location = {pathname: '/home'};
class Element {}
const document = {body: {}, querySelectorAll(selector) {
    if (selector.includes('aria-selected')) return [tab()];
    return [];
}};
vm.runInNewContext(source, {document, location, Element,
    MutationObserver: class {constructor(cb) {observer = cb;} observe() {}},
    requestAnimationFrame(cb) {frames.push(cb); return frames.length;}
});
function flush() {while (frames.length) {const batch = frames; frames = []; batch.forEach(cb => cb());}}
function activate(name) {selected = name; observer([{addedNodes: []}]); flush();}
function menu(label, checked = null, path = null) {
    const item = {textContent: label, isConnected: true, click() {clicks++;},
        getAttribute() {return checked;},
        querySelectorAll() {return path ? [{getAttribute: () => path}] : [];}};
    const node = new Element();
    Object.assign(node, {isConnected: true, matches: () => true,
        querySelectorAll(selector) {return selector.includes('menuitem') ? [item] : [];}});
    observer([{addedNodes: [node]}]); flush();
}
flush();
menu('直近'); assert.equal(clicks, 1);
menu('直近'); assert.equal(clicks, 1);
activate('別タブ'); menu('最新'); assert.equal(clicks, 2);
activate('フォロー中'); menu('Latest'); assert.equal(clicks, 3);
activate('A'); menu('直近', 'true'); assert.equal(clicks, 3);
activate('B'); menu('直近', null, 'M9.64 18.952l-5.55-4.861 1.317-1.504 3.951 3.459 8.459-10.948L19.4 6.32 9.64 18.952z'); assert.equal(clicks, 3);
activate('C'); menu('直近', null, 'other'); assert.equal(clicks, 4);
activate('D'); menu('直近', 'false', 'other'); assert.equal(clicks, 5);
activate('E'); menu('関連性'); assert.equal(clicks, 5);
location.pathname = '/explore'; menu('直近'); assert.equal(clicks, 5);
location.pathname = '/home'; menu('直近'); assert.equal(clicks, 6);
""", str(SCRIPT)], check=True)


if __name__ == "__main__":
    unittest.main()
