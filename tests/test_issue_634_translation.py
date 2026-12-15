"""Issue #634: 既に日本語のPR本文を不要に再翻訳しない回帰検査。"""
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import argos_commit_translation as argos


class Issue634JapaneseBodyTests(unittest.TestCase):
    def test_pr633_body(self):
        body = "## 概要\n𝕏の新UIで表示される、追跡パラメータ付きの広告カードを含むポスト全体を非表示にするルールを追加します。既存ルールは変更・削除していません。\n\n## 変更内容\n- `x.com` の広告ポスト欄にCSS `:has()` ルールを1件追加。\n- 追跡パラメータ `twclid` に加え、画像リンクと詳細CTAのアイコンを条件に使用。\n- 同一Commitで `! Version:` を JST `202612151955` に更新。\n\n## 検証\n- 添付HTML断片：広告候補1件に一致。\n- SingleFile保存ページ：広告候補1件に一致、他の通常ポスト17件に一致なし。\n- Commit差分：対象ファイル1件、既存有効ルールの削除・変更なし。\n- AGLint・GitHub Actions・実ブラウザ・AdGuard for Androidでの動作確認：PR作成後に確認。未実施のものは成功扱いしません。\n\n## 制約\nDOMから広告ラベルを直接検出する方式ではなく、広告カード特有のリンク構造を使う暫定的な対策です。通常投稿に同一構造が存在すると誤ブロックの可能性があります。\n\n## 上流\n- AdGuard Filters [#246874](https://github.com/AdguardTeam/AdguardFilters/issues/246874)：𝕏の広告再出現を報告（調査時点でOpen）。\n- [AdGuard公式フィルタ構文](https://adguard.com/kb/general/ad-filtering/create-own-filters/)。\n\n## 追加更新（2026-12-15 20:29 JST）\nユーザーの明示指示により旧版2ルールを最新版3ルールに置換。上記の初回変更・検証は旧版の履歴です。最新版では li[data-index] を対象にし、配置transitionを試験的に無効化します。Version: 202612152029。対象外の内容が同一であることを確認済み。最新版のCI・実環境での空白解消は未確認です。transitionは通常ポストにも作用します。"
        engine = Mock(return_value='翻訳しました')
        try:
            result = argos.translate_text(body, engine)
        except argos.TranslationError:
            result = None
        self.assertEqual(engine.call_args_list, [], repr(engine.call_args_list[:5]))
        self.assertEqual(result, body)
