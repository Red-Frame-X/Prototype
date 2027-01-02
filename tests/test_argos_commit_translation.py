"""翻訳対象と保護表記、失敗時の停止を検証する。"""
import hashlib
import io
import json
from pathlib import Path
import sys
import subprocess
import unittest
import types
import zipfile
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import argos_commit_translation as argos


class ArgosTranslationTests(unittest.TestCase):
    def test_pr887_preserves_script_labels_before_japanese_particles(self):
        source = ('- 再起動後に既存の対照Script A と新規の B がどちらもオン表示のまま、'
                  'A だけに警告が出て B だけが印を付けました。次の再起動後は両方とも警告が出て印なしでした。')
        engine = Mock(side_effect=AssertionError('対照Scriptの識別子を翻訳しています。'))
        self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_pr887_keeps_english_article_in_translation_input(self):
        for prefix in ('', '対照Script A と B を比較。 '):
            with self.subTest(prefix=prefix):
                engine = Mock(side_effect=lambda text: text.replace('A simple example.', '簡単な例です。'))
                self.assertEqual(argos.translate_text(prefix + 'A simple example.', engine),
                                 prefix + '簡単な例です。')
                engine.assert_called_once()

    def test_pr881_preserves_git_blob_sha_without_code_span(self):
        source = '- 変更前4ファイルの Git blob SHA を照合し、候補Tree全体で指定4ファイルのみ変わったことを確認済み。'
        engine = Mock(side_effect=AssertionError('日本語の検証記録を翻訳しています。'))
        self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_pr825_preserves_digit_leading_identifier(self):
        engine = Mock(side_effect=AssertionError('日本語の識別子を翻訳しています。'))
        for source in ('AdGuard Custom Rules に7mmtvの要素非表示ルールを追加',
                       '対象の3dmodelを確認', '新しい12abc34を保持'):
            with self.subTest(source=source):
                self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_digit_leading_identifier_does_not_hide_english_prose(self):
        for source in ('Update 7mmtv settings', '対象の7mmtvを確認。 Fix the parser'):
            with self.subTest(source=source):
                engine = Mock(return_value='')
                with self.assertRaises(argos.TranslationError):
                    argos.translate_text(source, engine)
                engine.assert_called_once()

    def test_pr697_preserves_enhancer_product_name(self):
        engine = Mock(side_effect=AssertionError('日本語のPR titleを再翻訳'))
        for name in ('Enhancer for YouTube™', 'Enhancer for YouTube'):
            title = f'AdGuard Custom Rules に {name} の参照URLを追加'
            self.assertEqual(argos.translate_text(title, engine), title)
        engine.assert_not_called()

    def test_pr700_preserves_enhancer_product_name(self):
        engine = Mock(side_effect=AssertionError('日本語のPR titleを再翻訳'))
        title = 'Enhancer for YouTube™ の日本語化時の保護表記を修正'
        self.assertEqual(argos.translate_text(title, engine), title)
        engine.assert_not_called()

    def test_pr706_preserves_parenthesized_option(self):
        engine = Mock()
        body = 'check_markdown_notes_version.py（--base-ref origin/main）は合格。'
        self.assertEqual(argos.translate_text(body, engine), body)
        engine.assert_not_called()

    def test_parenthesized_option_keeps_english_prose_translatable(self):
        engine = Mock(return_value='')
        with self.assertRaises(argos.TranslationError):
            argos.translate_text('検査（--base-ref origin/main）を実行。Fix the parser', engine)
        self.assertIn('Fix the parser', engine.call_args.args[0])

    def test_japanese_millisecond_measurements(self):
        engine = Mock(side_effect=AssertionError('日本語の測定結果を再翻訳'))
        for body in ('中央値は13.17 msから16.63 ms、GC後のヒープは約4.74 MBから5.08 MB。',
                     '所要時間は 10 ms。', '所要時間は 10 ms', '所要時間は16.63ミリ秒。'):
            self.assertEqual(argos.translate_text(body, engine), body)
        engine.assert_not_called()

    def test_milliseconds_do_not_hide_english_prose(self):
        engine = Mock(return_value='')
        with self.assertRaises(argos.TranslationError):
            argos.translate_text('測定結果。 Reduce latency 10 ms。', engine)
        engine.assert_called_once()

    def test_pr796_git_commands(self):
        engine = Mock(side_effect=AssertionError("Git コマンドを翻訳しようとしました。"))
        for line in ("README 移行検査の Test で git ls-tree の応答を再現",
                     "git show の前に対象パスの存在を確認します。"):
            with self.subTest(line=line):
                self.assertEqual(argos.translate_text(line, engine), line)
        engine.assert_not_called()

    def test_pr710_and_pr712_validation_commands(self):
        engine = Mock(side_effect=AssertionError("検査コマンドを翻訳しようとしました。"))
        for line in (
            "- git diff --cached --check、node --check、npm run lint:markdown、"
            "python -m unittest discover -s tests -p '*userscript*.py'（6件）に合格しました。",
            "- git diff --cached --check、markdownlint-cli2（28ファイル）、"
            "python -m unittest discover -s tests -p '*userscript*.py'（6件）に合格しました。"
            "Raw URL 3件の取得内容も照合しました。",
            'python -m unittest discover -s tests -p "test_*commit*.py" を実行しました。',
        ):
            with self.subTest(line=line):
                self.assertEqual(argos.translate_text(line, engine), line)
        engine.assert_not_called()

    def test_pr838_and_pr839_validation_command(self):
        engine = Mock(side_effect=AssertionError("検査コマンドを翻訳しようとしました。"))
        for line in (
            "python scripts/check_adguard_user_rule_edit.py --staged、Version検査、"
            "npm run lint:adguard、Markdownlint、関連Testが成功。",
            "python scripts/check_adguard_user_rule_edit.py --staged を実行しました。",
            "python scripts/check_adguard_version_timestamp.py --staged を実行しました。",
        ):
            with self.subTest(line=line):
                self.assertEqual(argos.translate_text(line, engine), line)
        engine.assert_not_called()

    def test_pr838_command_does_not_hide_english_prose(self):
        engine = Mock(return_value='')
        with self.assertRaises(argos.TranslationError):
            argos.translate_text("python scripts/check_adguard_user_rule_edit.py --staged を実行しました。 Update documentation", engine)
        engine.assert_called_once()

    def test_pr558_validation_commands(self):
        text = ("python -m unittest discover -s tests は468件成功。npm run lint:markdown、"
                "npm run lint:adguard、bash scripts/check_workflow_syntax.sh、"
                "Workflow安全性・固定名称・内容消失防止検査が成功しました。")
        engine = Mock(side_effect=AssertionError("検査コマンドを翻訳しようとしました。"))
        self.assertEqual(argos.translate_text(text, engine), text)
        engine.assert_not_called()

    def test_pr311_and_pr312_keep_japanese_text_and_technical_identifiers(self):
        from automate_japanese_commits import validate_translation
        for number in (311, 312):
            with self.subTest(number=number):
                source = json.loads((Path(__file__).parent / f'fixtures/pr{number}-japanese-translation.json').read_text())
                engine = Mock(side_effect=AssertionError('日本語PRに不要な翻訳を実行しました。'))
                self.assertEqual(argos.translate_payload(source, engine), source)
                validate_translation(source, source)
                engine.assert_not_called()

    def test_pr654_japanese_title_preserves_control_panel_for_twitter(self):
        title = 'Control Panel for Twitter の説明を一文に修正'
        engine = Mock(side_effect=AssertionError('日本語のPR titleを翻訳しています。'))
        self.assertEqual(argos.translate_text(title, engine), title)
        engine.assert_not_called()

    def test_pr425_japanese_title_preserves_qa_without_translation(self):
        title = 'AdGuard実践ガイドの付録HをQ&A形式に整える'
        engine = Mock(side_effect=lambda source: source)
        self.assertEqual(argos.translate_text(title, engine), title)
        engine.assert_not_called()

    def test_pr485_preserves_checks_tab_and_classification_labels(self):
        engine = Mock(side_effect=AssertionError('日本語本文を翻訳器に渡しました。'))
        body = (
            'Refs #484\n\n'
            '- `git diff --check`、UTF-8、内容消失防止検査、Markdownlint 27 ファイル、'
            'AGLint、既存 Test 448 件が成功。GitHub Actions の結果は Pull Request の Checks を参照。\n\n'
            '集計\n- B・修正 33 件\n- F・維持 9 件\n- E・原表記維持 5 件\n'
        )
        for paragraph in body.split('\n\n'):
            with self.subTest(paragraph=paragraph):
                self.assertEqual(argos.translate_text(paragraph, engine), paragraph)
        self.assertEqual(argos.translate_text(body, engine), body)
        engine.assert_not_called()

    def test_japanese_release_and_http_status_notes_do_not_require_translation(self):
        body = (
            '- NewXにPre-releaseが必要という案内を安定版の手順に更新。\n'
            '- HTTP 2xxで到達を確認。\n'
            '- APKMirror・VirusTotalへの到達は未確認。\n'
        )
        engine = Mock(side_effect=AssertionError('日本語本文を翻訳器に渡しました。'))
        self.assertEqual(argos.translate_text(body, engine), body)
        engine.assert_not_called()

    def test_checks_as_an_english_verb_is_translated(self):
        engine = Mock(return_value='設定を確認します')
        self.assertEqual(argos.translate_text('Checks the configuration', engine), '設定を確認します')
        engine.assert_called_once_with('Checks the configuration')

    def test_qa_is_preserved_while_english_prose_is_translated(self):
        engine = Mock(return_value='ZXQ0000QXZを更新')
        self.assertEqual(argos.translate_text('Update Q&A', engine), 'Q&Aを更新')
        engine.assert_called_once_with('Update ZXQ0000QXZ')

    def test_pr546_em_dash_is_translated_without_changing_other_terms(self):
        from automate_japanese_commits import validate_translation
        original = {
            'title': 'Gist配布ガイドの参照リンクの表記を統一',
            'body': ('参照リンクの表示名のみ、ブラウザー→ブラウザ、フィルター→フィルタ、'
                     'em dash→半角ハイフンに変更。リンク先と本文は維持。'),
            'commits': [],
        }
        engine = Mock(side_effect=AssertionError('日本語本文を翻訳器に渡しました。'))
        translated = argos.translate_payload(original, engine)
        self.assertEqual(
            translated['body'],
            original['body'].replace('em dash', '全角ダッシュ'),
        )
        self.assertEqual(translated['title'], original['title'])
        validate_translation(original, translated)
        engine.assert_not_called()

    def test_em_dash_in_english_prose_does_not_hide_other_english(self):
        engine = Mock(return_value='ZXQ0000QXZを置換')
        self.assertEqual(
            argos.translate_text('Replace em dash', engine),
            '全角ダッシュを置換',
        )
        engine.assert_called_once_with('Replace ZXQ0000QXZ')

    def test_pr451_japanese_body_keeps_speedtest_product_name(self):
        body = ('USEN GATE 02のリンクと提供停止注記をSpeedtest by Ooklaに差し替えます。'
                '指定の1行以外に変更がないことを全文比較で確認済みです。'
                'リンク先の本文確認は未実施です。')
        engine = Mock(side_effect=AssertionError('日本語のPR本文を翻訳器へ渡しています。'))
        self.assertEqual(argos.translate_text(body, engine), body)
        engine.assert_not_called()

    def test_speedtest_product_name_is_preserved_while_english_prose_is_translated(self):
        engine = Mock(return_value='ZXQ0000QXZへのリンクを更新')
        self.assertEqual(argos.translate_text('Update link to Speedtest by Ookla', engine),
                         'Speedtest by Ooklaへのリンクを更新')
        engine.assert_called_once_with('Update link to ZXQ0000QXZ')

    def test_pr875_japanese_body_preserves_chrome_for_testing(self):
        body = ('Chrome for Testing 159 と AdGuard Browser Extension MV3 5.6.4.15 で'
                ' DNR の登録と一致結果を確認しました。')
        engine = Mock(side_effect=AssertionError('日本語本文を翻訳器に渡しました。'))
        self.assertEqual(argos.translate_text(body, engine), body)
        engine.assert_not_called()

    def test_chrome_for_testing_keeps_surrounding_english_translatable(self):
        engine = Mock(return_value='ZXQ0000QXZのサポートを確認')
        self.assertEqual(argos.translate_text('Check support for Chrome for Testing', engine),
                         'Chrome for Testingのサポートを確認')
        engine.assert_called_once_with('Check support for ZXQ0000QXZ')

    def test_pr496_japanese_body_preserves_powered_by_asus(self):
        body = '- ark の Powered by ASUS バナーを画像リンクの段落ごと非表示にします。\n'
        engine = Mock(side_effect=AssertionError('日本語本文を翻訳器に渡しました。'))
        self.assertEqual(argos.translate_text(body, engine), body)
        engine.assert_not_called()

    def test_powered_by_asus_is_preserved_while_english_prose_is_translated(self):
        engine = Mock(return_value='ZXQ0000QXZのバナーを削除する')
        self.assertEqual(argos.translate_text('Remove the Powered by ASUS banner', engine),
                         'Powered by ASUSのバナーを削除する')
        engine.assert_called_once_with('Remove the ZXQ0000QXZ banner')

    def test_pr366_original_title_and_body_require_no_translation(self):
        from automate_japanese_commits import validate_translation
        original = {
            'title': 'VirusTotal Mobile の設定例とAndroidアプリ一覧を更新',
            'body': ('## 変更内容\n'
                     '- AdGuard for Android「最新のアクティビティ」設定表に VirusTotal Mobile：OFF を追加\n'
                     '- Morpheと併用すると便利なAndroidアプリにセキュリティ・アプリ検査の項目を追加\n'
                     '- VirusTotal Mobileの用途、リアルタイム保護ではないこと、プライバシー上の注意を記載\n'
                     '\n## 検証\n'
                     '- 変更箇所のアンカーを確認\n'
                     '- 既存内容の保持を文字列比較で確認\n'
                     '- Branch上の変更内容を再取得して確認\n'
                     '- CI・Lintは未実施（Pull Requestで確認予定）'),
            'commits': [],
        }
        engine = Mock(side_effect=AssertionError('日本語のPR本文を再翻訳しています。'))
        result = argos.translate_payload(original, engine)
        self.assertEqual(result, original)
        validate_translation(original, result)
        engine.assert_not_called()

    def test_pr366_adguard_for_android_is_preserved_in_japanese_body(self):
        source = ('## 変更内容\n'
                  '- AdGuard for Android「最新のアクティビティ」設定表に VirusTotal Mobile：OFF を追加\n'
                  '- VirusTotal Mobileの用途、リアルタイム保護ではないこと、プライバシー上の注意を記載\n')
        engine = Mock(side_effect=AssertionError('日本語の製品名を翻訳しています。'))
        self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_unregistered_identifiers_in_japanese_do_not_require_dictionary_entries(self):
        engine = Mock(side_effect=AssertionError('技術表記を翻訳しています。'))
        for source in ('新しいcheck:offlineを追加', '.custom-infoの不足を検出',
                       'Python import検査を追加', 'finallyで終了処理を保証',
                       '未登録のwidget_nameを保持', '新しいfrobnicatorを確認',
                       "Peter Lowe's Blocklistを確認", 'DNR allowルールを確認'):
            with self.subTest(source=source):
                self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_english_prose_in_japanese_still_requires_translation(self):
        for source in ('既存の説明 and update details', '既存の説明: Update body',
                       '既存の説明: improve validation', '既存の説明: Allow requests',
                       '既存の説明: cache expires', '既存の説明: existing cache',
                       '検証結果: CI failed', '既存の説明: GitHub configuration'):
            with self.subTest(source=source):
                engine = Mock(return_value=source)
                with self.assertRaises(argos.TranslationError):
                    argos.translate_text(source, engine)
                engine.assert_called_once()

    def test_structured_cli_identifier_is_preserved_in_english_prose(self):
        engine = Mock(side_effect=lambda value: value.replace('Update ', '') + 'を更新')
        self.assertEqual(argos.translate_text('Update check:offline', engine), 'check:offlineを更新')
        engine.assert_called_once_with('Update ZXQ0000QXZ')

    def test_pr292_dependency_names_and_platform_name_stay_unchanged(self):
        from automate_japanese_commits import validate_translation
        original = json.loads((Path(__file__).parent / 'fixtures/pr292-japanese-translation.json').read_text())
        engine = Mock(side_effect=AssertionError('監査PRの用語を翻訳器へ渡しています。'))
        translated = argos.translate_payload(original, engine)
        self.assertEqual(translated, original)
        validate_translation(original, translated)
        engine.assert_not_called()

    def test_pr291_audit_terms_do_not_retranslate_japanese_payload(self):
        from automate_japanese_commits import validate_translation
        original = json.loads((Path(__file__).parent / 'fixtures/pr291-japanese-translation.json').read_text())
        engine = Mock(side_effect=AssertionError('日本語PRの依存名・設定値を翻訳器へ渡しています。'))
        translated = argos.translate_payload(original, engine)
        self.assertEqual(translated, original)
        validate_translation(original, translated)
        engine.assert_not_called()

    def test_registered_package_names_do_not_hide_english_prose(self):
        source = 'Update source-map-js and js-yaml after npm audit'
        engine = Mock(side_effect=lambda value: value.replace('Update ', '')
                      .replace(' and ', 'と').replace(' after ', 'を使って') + 'を更新')
        self.assertEqual(argos.translate_text(source, engine),
                         'source-map-jsとjs-yamlを使ってnpm auditを更新')
        engine.assert_called_once()
        self.assertIn('Update ', engine.call_args[0][0])

    def test_property_literals_are_protected_without_hiding_prose(self):
        engine = Mock()
        for literal in ('main.protected=false', 'settings.enabled=true', 'value.next=null', 'state.value=None'):
            source = literal + 'の値を確認'
            with self.subTest(source=source):
                self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()
        prose = Mock(return_value='誤検知を修正')
        self.assertEqual(argos.translate_text('Fix false positives', prose), '誤検知を修正')
        self.assertIn('false positives', prose.call_args[0][0])

    def test_actions_expressions_are_opaque_while_prose_is_translated(self):
        for expression in ("${{ github.event_name == 'pull_request' }}",
                           "${{ contains(github.ref, 'release') }}",
                           "${{ format('It''s }} `text` {0}', github.ref) }}"):
            with self.subTest(expression=expression):
                engine = Mock(side_effect=lambda value: value.replace('Fix ', '') + 'を修正')
                self.assertEqual(argos.translate_text('Fix ' + expression, engine),
                                 expression + 'を修正')
                engine.assert_called_once_with('Fix ZXQ0000QXZ')
                unchanged = Mock()
                source = expression + 'の起動条件を確認'
                self.assertEqual(argos.translate_text(source, unchanged), source)
                unchanged.assert_not_called()

    def test_actions_expression_validation_rejects_changes_and_duplicates(self):
        from automate_japanese_commits import validate_translation, AutomationError
        expression = "${{ github.event_name == 'pull_request' }}"
        source = '起動条件を確認: ' + expression
        original = {'title': '起動条件を確認', 'body': source, 'commits': []}
        validate_translation(original, original)
        for target in (source.replace('==', '!='), source.replace('pull_request', 'push'),
                       '起動条件を確認', source + expression):
            with self.subTest(target=target), self.assertRaisesRegex(AutomationError, '式'):
                validate_translation(original, {**original, 'body': target})

    def test_incomplete_actions_expressions_stop_without_engine_call(self):
        for source in ("Fix ${{ github.ref", "Fix ${{ 'unclosed }}",
                       "Fix ${{ github.ref\n}}"):
            engine = Mock()
            with self.subTest(source=source), self.assertRaises(argos.TranslationError):
                argos.translate_text(source, engine)
            engine.assert_not_called()
        source = '`' + '${{ incomplete' + '`'
        self.assertEqual(argos.translate_text(source, Mock()), source)

    def test_unclosed_expression_with_many_quotes_finishes_promptly(self):
        script = ('import sys; sys.path.insert(0, sys.argv[1]); '
                  'from argos_commit_translation import ACTION_EXPRESSION; '
                  'assert ACTION_EXPRESSION.match(sys.stdin.read()) is None')
        result = subprocess.run([sys.executable, '-c', script, str(argos.ROOT / 'scripts')],
                                input='${{' + "'" * 1000 + 'x', text=True,
                                capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_trailer_block_is_opaque_and_prose_is_translated(self):
        from automate_japanese_commits import validate_translation
        for newline in ('\n', '\r\n'):
            trailers = newline.join((
                'Co-authored-by: Alice Example <alice@example.com>',
                'Signed-off-by: 日本語の名前 <author@example.com>',
                'Reviewed-by: Bob Example <bob@example.com>',
                'Reviewed-by: Bob Example <bob@example.com>',
                'Custom-Metadata: Keep original English',
                ' continuation with #12 and abcdef1', ''))
            source = 'Update documentation' + newline * 2 + trailers
            engine = Mock(side_effect=lambda value: value.replace('Update documentation', '説明を更新'))
            target = argos.translate_text(source, engine)
            self.assertEqual(target, '説明を更新' + newline * 2 + trailers)
            engine.assert_called_once_with('Update documentation')
            original = {'title': '説明を更新', 'body': '',
                        'commits': [{'sha': 'a' * 40, 'message': source}]}
            validate_translation(original, {**original, 'commits': [
                {'sha': 'a' * 40, 'message': target}]})

    def test_japanese_message_with_trailers_never_calls_engine(self):
        source = '説明を更新\n\nCo-authored-by: Alice Example <alice@example.com>\n'
        engine = Mock()
        self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_payload_validation_rejects_trailer_changes(self):
        from automate_japanese_commits import validate_translation, AutomationError
        source = '説明を更新\n\nCo-authored-by: Alice Example <alice@example.com>\n'
        original = {'title': '説明を更新', 'body': source, 'commits': []}
        for target in (source.replace('Co-authored-by', '共同著者'),
                       source.replace('Alice', 'Bob'), source.split('\n\n')[0],
                       source.replace('Co-authored-by:', 'Reviewed-by: Bob\nCo-authored-by:'),
                       source + 'Co-authored-by: Bob <bob@example.com>\n'):
            with self.subTest(target=target), self.assertRaisesRegex(AutomationError, 'trailer'):
                validate_translation(original, {**original, 'body': target})

    def test_trailer_examples_do_not_hide_prose_or_unclosed_fences(self):
        source = '説明を更新\n\nCo-authored-by: Alice <alice@example.com>\n\nUpdate documentation'
        self.assertIsNone(argos.TRAILER_BLOCK.search(source))
        self.assertEqual(list(argos.markdown_segments(source)), [(False, source)])
        with self.assertRaises(argos.TranslationError):
            argos.translate_text('```text\n\nCo-authored-by: Alice <alice@example.com>', Mock())

    def test_final_note_is_prose_rather_than_metadata(self):
        source = '説明を更新\n\nNote: Update documentation\n'
        engine = Mock(side_effect=lambda value: value.replace('Note:', '注意:')
                      .replace('Update documentation', '説明を更新'))
        self.assertEqual(argos.translate_text(source, engine),
                         '説明を更新\n\n注意: 説明を更新\n')
        engine.assert_called_once()
        self.assertIsNone(argos.find_trailer_block(source))

    def test_whitespace_lines_cannot_cause_exponential_trailer_matching(self):
        source = '説明\n\nCo-authored-by: Alice\n' + (' ' * 10 + '\n') * 100 + 'Update documentation'
        script = ('import sys; sys.path.insert(0, sys.argv[1]); '
                  'from argos_commit_translation import find_trailer_block; '
                  'assert find_trailer_block(sys.stdin.read()) is None')
        result = subprocess.run([sys.executable, '-c', script, str(argos.ROOT / 'scripts')],
                                input=source, text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_diagnostic_identifies_field_without_disclosing_input(self):
        for location in ('title', 'body', 'commits[0].message'):
            original = {'title': '説明を更新', 'body': '',
                        'commits': [{'sha': 'a' * 40, 'message': '説明を更新'}]}
            if location.startswith('commits'):
                original['commits'][0]['message'] = 'Update private description'
            else:
                original[location] = 'Update private description'
            with self.subTest(location=location), self.assertRaises(argos.TranslationError) as caught:
                argos.translate_payload(original, lambda text: '')
            self.assertIn(location + ':', str(caught.exception))
            self.assertNotIn('private', str(caught.exception))
            self.assertNotIn('a' * 40, str(caught.exception))

    def test_pr261_payload_is_unchanged_without_calling_translation_engine(self):
        from automate_japanese_commits import validate_translation
        original = json.loads((Path(__file__).parent / 'fixtures/pr261-japanese-translation.json').read_text())
        engine = Mock(side_effect=AssertionError('日本語本文の技術表記を翻訳器へ渡しています。'))
        translated = argos.translate_payload(original, engine)
        self.assertEqual(translated, original)
        validate_translation(original, translated)
        engine.assert_not_called()

    def test_filename_next_to_japanese_is_protected_as_a_whole(self):
        for source in ('編集対象はREADME.mdのみです。', '設定はconfig.jsonを使用します。',
                       'Argosへ渡した結果を確認します。元Runには記録がありません。'):
            with self.subTest(source=source):
                engine = Mock()
                self.assertEqual(argos.translate_text(source, engine), source)
                engine.assert_not_called()

    def test_english_prose_around_pr261_terms_still_requires_translation(self):
        source = 'Update body and Runner cache with npm ci'
        engine = Mock(side_effect=lambda value: value.replace('Update ', '').replace(' and ', 'と')
                      .replace(' with ', 'を使って') + 'を更新')
        self.assertEqual(argos.translate_text(source, engine), 'bodyとRunner cacheを使ってnpm ciを更新')
        self.assertIn('Update ', engine.call_args[0][0])
        with self.assertRaises(argos.TranslationError):
            argos.translate_text('既存の説明: Update body', lambda value: value + '更新')

    def test_squash_merge_command_keeps_merge_as_english_prose(self):
        from automate_japanese_commits import validate_translation
        source = 'Squash merge main'
        engine = Mock(side_effect=lambda value: value.replace(' merge ', 'で統合 '))
        target = argos.translate_text(source, engine)
        self.assertEqual(target, 'Squashで統合 main')
        self.assertIn(' merge ', engine.call_args[0][0])
        validate_translation({'title': source, 'body': '', 'commits': []},
                             {'title': target, 'body': '', 'commits': []})

    def test_term_suffix_does_not_mask_ordinary_english_word(self):
        engine = Mock(return_value='字幕の描画を更新')
        self.assertEqual(argos.translate_text('Update subtitle rendering', engine), '字幕の描画を更新')
        engine.assert_called_once_with('Update subtitle rendering')

    def test_japanese_commit_message_term_is_preserved(self):
        source = '日本語の本文と全Commit messageを原文のまま扱います。'
        engine = Mock()
        self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_english_merge_and_push_commands_are_translated(self):
        from automate_japanese_commits import validate_translation
        for verb in ('Merge', 'merge', 'push'):
            with self.subTest(verb=verb):
                source = verb + ' main'
                engine = Mock(side_effect=lambda value: value.replace(verb + ' ', '') + 'へ統合')
                target = argos.translate_text(source, engine)
                self.assertEqual(target, 'mainへ統合')
                engine.assert_called_once()
                original = {'title': source, 'body': '', 'commits': []}
                validate_translation(original, {'title': target, 'body': '', 'commits': []})

    def test_merge_sha_command_keeps_verb_translatable(self):
        from automate_japanese_commits import validate_translation
        for source in ('Merge SHA', 'Merge SHA abcdef1'):
            engine = Mock(side_effect=lambda value: value.replace('Merge ', 'マージ '))
            target = argos.translate_text(source, engine)
            self.assertEqual(target, source.replace('Merge ', 'マージ '))
            self.assertTrue(engine.call_args[0][0].startswith('Merge '))
            validate_translation({'title': source, 'body': '', 'commits': []},
                                 {'title': target, 'body': '', 'commits': []})

    def test_pr259_payload_is_unchanged_without_calling_translation_engine(self):
        from automate_japanese_commits import validate_translation
        original = json.loads((Path(__file__).parent / 'fixtures/pr259-japanese-translation.json').read_text())
        engine = Mock(side_effect=AssertionError('日本語本文の技術表記を翻訳器へ渡しています。'))
        translated = argos.translate_payload(original, engine)
        self.assertEqual(translated, original)
        validate_translation(original, translated)
        engine.assert_not_called()

    def test_english_prose_around_workflow_terms_still_requires_translation(self):
        source = 'Fix concurrency group configuration'
        engine = Mock(side_effect=lambda text: text.replace('Fix ', '').replace(' configuration', 'の設定を修正'))
        self.assertEqual(argos.translate_text(source, engine), 'concurrency groupの設定を修正')
        engine.assert_called_once()

    def test_pr251_payload_is_unchanged_without_calling_translation_engine(self):
        from automate_japanese_commits import validate_translation
        original = json.loads((Path(__file__).parent / 'fixtures/pr251-japanese-translation.json').read_text())
        engine = Mock(side_effect=AssertionError('日本語本文の技術表記を翻訳器へ渡しています。'))
        translated = argos.translate_payload(original, engine)
        self.assertEqual(translated, original)
        validate_translation(original, translated)
        engine.assert_not_called()

    def test_issue_references_next_to_japanese_are_preserved(self):
        for source in ('PR #248で復元します。', '前回#251の承認',
                       'Red-Frame-X/Prototype#251を確認します。',
                       'Yahoo!ニュースのExtendedCss非表示を確認します。'):
            with self.subTest(source=source):
                engine = Mock(side_effect=AssertionError('保護表記の翻訳'))
                self.assertEqual(argos.translate_text(source, engine), source)
                engine.assert_not_called()

    def test_english_prose_around_new_terms_still_requires_translation(self):
        source = 'Fix Yahoo! ExtendedCss configuration'
        engine = Mock(side_effect=lambda text: text.replace('Fix ', '').replace(' configuration', 'の設定を修正'))
        self.assertEqual(argos.translate_text(source, engine), 'Yahoo! ExtendedCssの設定を修正')
        engine.assert_called_once()

    def test_pr248_payload_is_unchanged_without_calling_translation_engine(self):
        from automate_japanese_commits import validate_translation
        original = json.loads((Path(__file__).parent / 'fixtures/pr248-japanese-translation.json').read_text())
        engine = Mock(side_effect=AssertionError('日本語化済みの本文を翻訳器へ渡しています。'))
        translated = argos.translate_payload(original, engine)
        self.assertEqual(translated, original)
        self.assertEqual(validate_translation(original, translated)['messages'][original['commits'][0]['sha']],
                         original['commits'][0]['message'])
        engine.assert_not_called()

    def test_japanese_prose_with_branch_hook_and_acronyms_needs_no_translation(self):
        for source in ('mainには既に回帰Testがあります。',
                       'pre-commit検査で拒否します。',
                       'VersionをJSTで更新します。',
                       '既存のHTTP設定とUTF8の表記を保持します。'):
            engine = Mock()
            with self.subTest(source=source):
                self.assertEqual(argos.translate_text(source, engine), source)
                engine.assert_not_called()

    def test_pr397_japanese_body_with_appendix_range_is_not_retranslated(self):
        from automate_japanese_commits import validate_translation
        body = ('全16章・付録A〜Jの統合Markdown原稿を英語タイトルで追加しました。'
                '日本語タイトルを副題に残し、Markdown Notesのドキュメント案内と'
                '資料の使い分けから参照できるようにしました。')
        original = {'title': 'Markdown Notes にAdGuardのフィルタリングルール実践ガイドを収録',
                    'body': body, 'commits': []}
        engine = Mock(side_effect=AssertionError('日本語のPR本文を翻訳器へ渡しています。'))
        self.assertEqual(argos.translate_payload(original, engine), original)
        validate_translation(original, original)
        engine.assert_not_called()

    def test_pr420_pixel_widths_do_not_trigger_translation(self):
        source = ('Chromiumで対象記事に非表示スタイルを適用し、画面幅1280pxと390pxで'
                  '案内の表示条件に達してもホイールスクロールが続くことを確認しました。')
        engine = Mock(side_effect=AssertionError('日本語のPR本文を翻訳しています。'))
        self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_pixel_value_is_preserved_while_english_prose_is_translated(self):
        engine = Mock(side_effect=lambda source: source.removeprefix('Use ') + 'を使用')
        self.assertEqual(argos.translate_text('Use 10.5px', engine), '10.5pxを使用')
        engine.assert_called_once_with('Use ZXQ0000QXZ')

    def test_uppercase_range_is_protected_while_english_prose_is_translated(self):
        engine = Mock(side_effect=lambda text: text.replace('Update ', '') + 'を更新')
        self.assertEqual(argos.translate_text('Update A〜J', engine), 'A〜Jを更新')
        engine.assert_called_once_with('Update ZXQ0000QXZ')
        for source in ('付録A〜Jを確認', '付録A～Jの一覧を確認'):
            with self.subTest(source=source):
                engine = Mock(side_effect=AssertionError('範囲表記を再翻訳しています。'))
                self.assertEqual(argos.translate_text(source, engine), source)
                engine.assert_not_called()

    def test_pr393_prerelease_term_does_not_trigger_translation(self):
        source = ('- 互換性エラーの操作名を対象Pre-releaseの表記に合わせました。'
                  '最新先端の[品質検査](https://github.com/Red-Frame-X/Prototype/actions/runs/45476004379)'
                  'は成功し、Codex Reviewも指摘なしで完了しました。\n')
        engine = Mock(side_effect=AssertionError('日本語のPR本文を翻訳しています。'))
        self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_prerelease_term_does_not_hide_english_prose(self):
        engine = Mock(side_effect=lambda source: source.removeprefix('Update ') + 'を更新')
        self.assertEqual(argos.translate_text('Update Pre-release', engine), 'Pre-releaseを更新')
        engine.assert_called_once_with('Update ZXQ0000QXZ')

    def test_pr438_trusted_filters_does_not_trigger_translation(self):
        source = ('- AdGuardの公式構文資料とv5.6.1のリリースノートを確認し、実践ガイドに '
                  '`$removeparam` の文書要求・Trusted filters・MV3での制約と、 '
                  '`$app` のCoreLibsのVersion条件を補足した。')
        engine = Mock(side_effect=AssertionError('日本語のPR本文を翻訳しています。'))
        self.assertEqual(argos.translate_text(source, engine), source)
        engine.assert_not_called()

    def test_trusted_filters_is_preserved_while_english_prose_is_translated(self):
        engine = Mock(side_effect=lambda source: source.removeprefix('Use ') + 'を使用')
        self.assertEqual(argos.translate_text('Use Trusted filters', engine), 'Trusted filtersを使用')
        engine.assert_called_once_with('Use ZXQ0000QXZ')

    def test_main_substring_does_not_hide_ordinary_english(self):
        for source in ('Update domain description', 'Fix mainly failing tests'):
            engine = Mock(return_value='一般説明を更新')
            self.assertEqual(argos.translate_text(source, engine), '一般説明を更新')
            engine.assert_called_once_with(source)

    def test_naked_short_and_full_commit_hashes_are_protected(self):
        hashes = ('c77ede4b', '1a2b3c4', 'a1' * 20)
        source = 'Update ' + ' and '.join(hashes)
        engine = Mock(side_effect=lambda value: value.replace('Update ', '').replace(' and ', 'と') + 'を更新')
        target = argos.translate_text(source, engine)
        for sha in hashes:
            self.assertEqual(target.count(sha), 1)
            self.assertNotIn(sha, engine.call_args[0][0])

    def test_inflected_commit_verbs_are_translated(self):
        for verb in ('Updated', 'Added', 'Fixed', 'Updating', 'Fixes', 'Removed', 'Built'):
            engine = Mock(side_effect=lambda value: value.replace(verb + ' ', '') + 'を更新')
            with self.subTest(verb=verb):
                self.assertEqual(argos.translate_text(verb + ' README.md', engine), 'README.mdを更新')
                self.assertTrue(engine.call_args[0][0].startswith(verb + ' '))

    def test_japanese_conventional_commit_does_not_call_engine(self):
        for text in ('fix: 説明を修正', 'feat(core): READMEの説明を更新', 'fix!: 説明を修正\n'):
            engine = Mock()
            with self.subTest(text=text):
                self.assertEqual(argos.translate_text(text, engine), text)
                engine.assert_not_called()

    def test_code_span_and_other_fence_contents_are_opaque(self):
        for text in ('`~~~`', '```python\nvalue = "~~~"\n```',
                     '~~~python\nvalue = "```"\n~~~', '``literal ` character``',
                     '````python\n```\n````'):
            engine = Mock()
            with self.subTest(text=text):
                self.assertEqual(argos.translate_text(text, engine), text)
                engine.assert_not_called()

    def test_indented_list_fences_and_code_lines_never_reach_engine(self):
        for text in ('- 検証例\n\n    ~~~sh\n    echo hello\n    ~~~\n',
                     '- 検証例\n\n    ```sh\n    echo hello\n    ```\n',
                     '        ~~~sh\n        echo hello\n        ~~~\n',
                     '\t~~~sh\n\techo hello\n\t~~~\n',
                     '    echo hello\n    echo world\n',
                     '- ~~~sh\n  echo hello\n  ~~~\n',
                     '1. ~~~sh\n   echo hello\n   ~~~\n',
                     '> ~~~sh\n> echo hello\n> ~~~\n',
                     '> - ~~~sh\n>   echo hello\n>   ~~~\n'):
            engine = Mock()
            with self.subTest(text=text):
                self.assertEqual(argos.translate_text(text, engine), text)
                engine.assert_not_called()

    def test_literal_fence_in_indented_code_does_not_need_closing_fence(self):
        text = '    ~~~sh\n    echo hello\n'
        engine = Mock()
        self.assertEqual(argos.translate_text(text, engine), text)
        engine.assert_not_called()

    def test_task_list_markers_are_not_translated(self):
        for box in ('[x]', '[X]', '[ ]'):
            for prefix in ('- ', '1. '):
                text = prefix + box + ' 説明を更新'
                engine = Mock()
                with self.subTest(text=text):
                    self.assertEqual(argos.translate_text(text, engine), text)
                    engine.assert_not_called()
                engine = lambda value: value.replace('Update ', '') + 'を更新'
                self.assertEqual(argos.translate_text(prefix + box + ' Update README.md', engine),
                                 prefix + box + ' README.mdを更新')

    def test_english_is_translated(self):
        engine = Mock(return_value='説明を更新')
        self.assertEqual(argos.translate_text('Update description\n', engine), '説明を更新\n')
        engine.assert_called_once_with('Update description')

    def test_japanese_is_unchanged(self):
        engine = Mock()
        text = '既存の日本語文章。READMEの説明を更新\n'
        self.assertEqual(argos.translate_text(text, engine), text)
        engine.assert_not_called()

    def test_mixed_preserves_japanese_and_protected_terms(self):
        engine = Mock(side_effect=lambda value: value.replace('Update ', '').replace('See ', '') + 'を更新')
        text = '既存の説明\nUpdate README.md https://example.com/a #12 `my_func` v1.2.3\n'
        result = argos.translate_text(text, engine)
        self.assertTrue(result.startswith('既存の説明\nREADME.md'))
        for value in ('README.md', 'https://example.com/a', '#12', '`my_func`', 'v1.2.3'):
            self.assertIn(value, result)

    def test_mixed_prose_keeps_japanese_with_sentence_context(self):
        engine = Mock(side_effect=lambda value: value.replace('and update details', 'と詳細を更新'))
        source = '既存の説明 and update details'
        self.assertEqual(argos.translate_text(source, engine), '既存の説明 と詳細を更新')
        self.assertIn('and update details', engine.call_args[0][0])
        self.assertNotIn('既存の説明', engine.call_args[0][0])

    def test_lost_duplicate_or_corrupt_placeholder_stops(self):
        for target in ('説明を更新', 'ZXQ0000QXZ ZXQ0000QXZの更新', 'ZXQ9999QXZの更新'):
            with self.subTest(target=target), self.assertRaises(argos.TranslationError):
                argos.translate_text('Update README.md', lambda value: target)

    def test_fix_action_is_japanese_and_general_english_cannot_remain(self):
        expression = "${{ github.event_name == 'pull_request' }}"
        self.assertEqual(argos.translate_text('Fix ' + expression, lambda value: value),
                         expression + 'を修正')
        with self.assertRaises(argos.TranslationError):
            argos.translate_text('Fix untranslated description', lambda value: value)
        with self.assertRaises(argos.TranslationError):
            argos.translate_text('Fix a bug', lambda value: 'Fix ')
        self.assertEqual(argos.translate_text('Fix README.md', lambda value: 'Fix ZXQ0000QXZの説明'),
                         'README.mdの説明を修正')
        with self.assertRaises(argos.TranslationError):
            argos.translate_text('Update README.md', lambda value: 'Update ZXQ0000QXZを更新')

    def test_hash_notation_is_preserved_while_surrounding_english_is_translated(self):
        engine = Mock(side_effect=lambda value: value.replace('Update ', '').replace(
            ' calculation', 'の計算を更新'))
        self.assertEqual(argos.translate_text('Update hash calculation', engine), 'hashの計算を更新')
        engine.assert_called_once()
        self.assertNotIn('hash', engine.call_args.args[0])
        self.assertIn('Update', engine.call_args.args[0])

    def test_names_code_and_identifiers_never_reach_engine(self):
        text = 'AdGuard Custom Rules GitHub Actions Prototype Python Acme myFunction my_func CONFIG_KEY\n```python\nx = 1\n```'
        engine = Mock()
        self.assertEqual(argos.translate_text(text, engine), text)
        engine.assert_not_called()

    def test_empty_english_truncated_and_failed_translation_stop(self):
        for value in ('', 'unchanged English', '日本語\n欠落', '日本語\r', None):
            with self.subTest(value=value), self.assertRaises(argos.TranslationError):
                argos.translate_text('Update description', lambda text: value)
        with self.assertRaises(argos.TranslationError):
            argos.translate_text('Update description', Mock(side_effect=RuntimeError()))

    def test_unverified_model_never_downloads(self):
        with patch.object(argos.urllib.request, 'urlopen') as download, \
                patch.object(Path, 'read_text', return_value=json.dumps({'sha256': None})):
            with self.assertRaises(argos.TranslationError):
                argos.load_engine()
            download.assert_not_called()

    def test_conventional_prefix_and_markdown_structure_are_preserved(self):
        engine = lambda value: value.replace('Update ', '') + 'の更新'
        self.assertEqual(argos.translate_text('feat(core): Update README.md\n', engine),
                         'feat(core): README.mdの更新\n')
        self.assertEqual(argos.translate_text('- Update README.md\n', engine),
                         '- README.mdの更新\n')
        self.assertEqual(argos.translate_text('> Official English quotation\n', Mock()),
                         '> Official English quotation\n')

    def test_unverified_license_never_downloads(self):
        with patch.object(argos.urllib.request, 'urlopen') as download, \
                patch.object(Path, 'read_text', return_value=json.dumps({
                    'sha256': 'a' * 64, 'license_verified': False})):
            with self.assertRaisesRegex(argos.TranslationError, 'ライセンス'):
                argos.load_engine()
            download.assert_not_called()

    def test_unterminated_code_or_reserved_marker_stops(self):
        for text in ('```python\nx = 1', '~~~code', 'Update `identifier', 'Update ZXQ0000QXZ'):
            with self.subTest(text=text), self.assertRaises(argos.TranslationError):
                argos.translate_text(text, Mock())

    def model_fixture(self, metadata=None):
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w') as archive:
            archive.writestr('translate-en_ja-1_1/metadata.json', json.dumps(metadata or {
                'from_code': 'en', 'to_code': 'ja', 'package_version': '1.1'}))
        return data.getvalue()

    def load_with_fixture(self, data, digest=None, download_error=None):
        root = types.ModuleType('argostranslate')
        root.package = Mock()
        root.translate = Mock()
        root.package.get_installed_packages.return_value = [types.SimpleNamespace(
            from_code='en', to_code='ja', package_version='1.1')]
        manifest = {'sha256': digest or hashlib.sha256(data).hexdigest(), 'license_verified': True}
        with patch.object(argos, 'configure_offline_engine'), \
                patch.object(Path, 'read_text', return_value=json.dumps(manifest)), \
                patch.dict(sys.modules, {'argostranslate': root,
                                        'argostranslate.package': root.package,
                                        'argostranslate.translate': root.translate}), \
                patch.object(argos.urllib.request, 'urlopen', side_effect=download_error,
                             return_value=io.BytesIO(data)) as download:
            try:
                result = argos.load_engine()
                root.package.install_from_path.assert_called_once()
                return result
            finally:
                download.assert_called_once()

    def test_model_download_failure_stops(self):
        with self.assertRaisesRegex(argos.TranslationError, '取得・検証・初期化'):
            self.load_with_fixture(b'', download_error=OSError())

    def test_model_hash_mismatch_stops(self):
        with self.assertRaisesRegex(argos.TranslationError, 'SHA256'):
            self.load_with_fixture(self.model_fixture(), digest='a' * 64)

    def test_wrong_language_or_version_stops(self):
        for changes in ({'to_code': 'fr'}, {'package_version': '2.0'}):
            metadata = {'from_code': 'en', 'to_code': 'ja', 'package_version': '1.1', **changes}
            with self.subTest(changes=changes), self.assertRaisesRegex(argos.TranslationError, '言語・Version'):
                self.load_with_fixture(self.model_fixture(metadata))

    def test_verified_model_fixture_initializes_engine(self):
        self.assertTrue(callable(self.load_with_fixture(self.model_fixture())))


if __name__ == '__main__':
    unittest.main()
