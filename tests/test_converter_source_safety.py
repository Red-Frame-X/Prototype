"""無効な上流コンテンツで使用可能な生成フィルターを置換しないことを検証する。"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts.convert import AdGuardOptimizer, CANDIDATE_URLS, MAX_RULE_NET_LOSS


def response(body):
    result = MagicMock()
    result.__enter__.return_value.read.return_value = body
    return result


class ConverterSourceSafetyTests(unittest.TestCase):
    def setUp(self):
        self.optimizer = AdGuardOptimizer()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name) / "filter.txt"
        self.original = ("! Previous output\n" + "".join(
            f"||host{i}.example^\n" for i in range(200)
        )).encode()
        self.output.write_bytes(self.original)
        patcher = patch("scripts.convert.OUTPUT_FILE", str(self.output))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_invalid_primary_uses_fallback(self):
        for invalid in (b"", b" \n\t", b"! Title: empty\n", b"[Adblock Plus 2.0]\n! comment\n", b"\xef\xbb\xbf! comment\n"):
            with self.subTest(body=invalid), patch(
                "scripts.convert.urllib.request.urlopen",
                side_effect=[response(invalid), response(b"||valid.example^\n")],
            ) as fetch:
                self.assertEqual(self.optimizer.fetch_source(), ["||valid.example^"])
                self.assertEqual([c.args[0].full_url for c in fetch.call_args_list], CANDIDATE_URLS)

    def test_all_invalid_sources_fail_without_changing_output(self):
        with patch("scripts.convert.urllib.request.urlopen", return_value=response(b"! empty\n")) as fetch:
            with self.assertRaises(SystemExit) as error:
                self.optimizer.run()
        self.assertEqual(error.exception.code, 1)
        self.assertEqual(fetch.call_count, len(CANDIDATE_URLS))
        self.assertEqual(self.output.read_bytes(), self.original)

    def test_empty_converted_output_is_rejected_before_writing(self):
        for lines in ([], ["! comment"], ["[Adblock Plus 2.0]"], ["example.com##^script"]):
            with self.subTest(lines=lines), patch.object(self.optimizer, "fetch_source", return_value=lines):
                with self.assertRaisesRegex(ValueError, "有効ルールがない"):
                    self.optimizer.run()
                self.assertEqual(self.output.read_bytes(), self.original)

    def test_substantial_loss_boundary_preserves_existing_bytes(self):
        for loss in (MAX_RULE_NET_LOSS, MAX_RULE_NET_LOSS + 1, 199):
            lines = [f"||host{i}.example^" for i in range(200 - loss)]
            with self.subTest(loss=loss), patch.object(self.optimizer, "fetch_source", return_value=lines):
                with self.assertRaisesRegex(ValueError, "有効ルールの大幅な減少"):
                    self.optimizer.run()
                self.assertEqual(self.output.read_bytes(), self.original)

    def test_below_loss_threshold_is_allowed(self):
        lines = [f"||host{i}.example^" for i in range(200 - MAX_RULE_NET_LOSS + 1)]
        with patch.object(self.optimizer, "fetch_source", return_value=lines):
            self.optimizer.run()
        self.assertEqual(self.optimizer.get_rule_signature(self.output.read_text().splitlines()), lines)

    def test_valid_fallback_can_generate_and_repeat_without_changes(self):
        with patch("scripts.convert.urllib.request.urlopen", side_effect=[response(b""), response(self.original)]):
            self.optimizer.run()
        generated = self.output.read_bytes()
        with patch("scripts.convert.urllib.request.urlopen", return_value=response(self.original)):
            self.optimizer.run()
        self.assertEqual(self.output.read_bytes(), generated)
        self.assertEqual(len(self.optimizer.get_rule_signature(generated.decode().splitlines())), 200)

    def test_invalid_first_generation_does_not_create_output(self):
        missing = Path(self.temp.name) / "new.txt"
        with patch("scripts.convert.OUTPUT_FILE", str(missing)), patch.object(self.optimizer, "fetch_source", return_value=[]):
            with self.assertRaises(ValueError):
                self.optimizer.run()
        self.assertFalse(missing.exists())

    def test_non_basic_url_scoped_rule_is_active(self):
        rule = "[$url=||example.com/path*]##.ad"
        self.assertEqual(self.optimizer.get_rule_signature([rule]), [rule])

    def test_unresolved_directives_never_publish_both_branches(self):
        for directive in ("!#if false", "!#if env_firefox", "!#else", "!#endif",
                          "!#include extra.txt", "!#unknown"):
            lines = ["! title", "  " + directive, "||x.example^", "!#else",
                     "@@||x.example^", "!#endif"]
            with self.subTest(directive=directive), patch.object(self.optimizer, "fetch_source", return_value=lines):
                with self.assertRaisesRegex(ValueError, "2行目.*!#"):
                    self.optimizer.run()
                self.assertEqual(self.output.read_bytes(), self.original)

    def test_disabled_rule_change_is_recorded_without_active_changes(self):
        lines = self.original.decode().splitlines() + ["example.org##+js(unknown, old)"]
        with patch.object(self.optimizer, "fetch_source", return_value=lines):
            self.optimizer.run()
            lines[-1] = "example.org##+js(unknown, new)"
            self.optimizer.run()
        generated = self.output.read_text()
        self.assertIn("! [未検証のスクリプトレット] " + lines[-1], generated)
        self.assertNotIn("unknown, old", generated)

    def test_moved_annotation_keeps_its_position_among_active_rules(self):
        lines = self.original.decode().splitlines() + ["example.org##+js(unknown)"]
        with patch.object(self.optimizer, "fetch_source", return_value=lines):
            self.optimizer.run()
            lines.insert(1, lines.pop())
            self.optimizer.run()
        self.assertIn("! [未検証のスクリプトレット] " + lines[1] + "\n" + lines[2], self.output.read_text())

    def test_escaped_commas_in_modifier_values_are_literal(self):
        for prefix in ("", "@@"):
            for value in (r"foo\,3p", r"foo\,cname", r"foo\,redirect-rule=x", r"foo\,"):
                rule = prefix + "||example.org^$header=set-cookie:" + value
                with self.subTest(rule=rule):
                    self.assertEqual(self.optimizer.optimize_line(rule + ",1p"), rule + ",~third-party")
            rule = prefix + r"||example.org^$header=x:foo\\"
            self.assertEqual(self.optimizer.optimize_line(rule + ",3p"), rule + ",third-party")

    def test_escaped_dollar_does_not_hide_real_modifier(self):
        rule = r"@@||example.org^$3p,header=set-cookie:/foo\, bar\$/"
        self.assertEqual(self.optimizer.optimize_line(rule), rule.replace("$3p,", "$third-party,"))
        literal = r"||example.org/path\$3p"
        self.assertEqual(self.optimizer.optimize_line(literal), literal)

    def test_generated_dnr_patterns_preserve_url_and_resource_scope(self):
        import re

        pay = r"/^https?:\/\/[^\/]*pay(?=[^\/]*\d[^\/]*\d[^\/]*\d)[^\/]*\.com(?:[/?#]|$)/"
        pages = (r"/^https?:\/\/[^./]+\.pages\.dev\/\?PubID=\d{1,10}"
                 r"&SubID=[^&]+&Camp=\d{1,10}&Browser=edge&clid=/$document")
        self.output = Path(self.temp.name) / "split.txt"
        with patch("scripts.convert.OUTPUT_FILE", str(self.output)), patch.object(
            self.optimizer, "fetch_source", return_value=[pay, pages]
        ):
            self.optimizer.run()
        output = self.output.read_text()
        self.assertNotIn("aglint-disable", output)
        rules = self.optimizer.get_rule_signature(output.splitlines())
        self.assertEqual(len(rules), 7)
        self.assertTrue(all(rule.endswith("/") and "$)" not in rule for rule in rules[:5]))
        self.assertTrue(all(rule.endswith("/$document") for rule in rules[5:]))
        for rule in rules:
            self.assertEqual(self.optimizer.optimize_line(rule), rule)
        for source, group, urls in (
            (pay, rules[:5], [
                f"https://pay{digits}.com{separator}{suffix}"
                for digits in ("", "1", "12", "123", "1234")
                for separator in ("", "/", "?", "#", ".")
                for suffix in ("", "1", "12", "123", "1/23")
            ]),
            (pages, rules[5:], [
                f"https://x.pages.dev/?PubID={'1' * n}&SubID=x&Camp={'2' * m}&Browser=edge&clid="
                for n in range(12) for m in range(12)
            ]),
        ):
            original = re.compile(source[1:source.rindex("/")])
            patterns = [re.compile(rule[1:rule.rindex("/")]) for rule in group]
            for url in urls:
                with self.subTest(url=url):
                    self.assertEqual(bool(original.search(url)), any(p.search(url) for p in patterns))

    def test_document_exceptions_keep_upstream_scope_without_reinsertion(self):
        # Issue #584 で確認した入力。上流から消えた例外を固定で追加しない。
        exceptions = [
            "@@://pyrofork.*.top^$doc",
            "@@||esta.cbp.dhs.gov$document",
            "@@||smbc-card.com^$document",
            "@@||www.mcafee.com/blogs^$document",
        ]
        controls = ["||third.example^$script", "@@||other.example^$image"]
        output = Path(self.temp.name) / "exceptions.txt"
        for lines in (controls + exceptions, controls):
            with self.subTest(lines=lines), patch("scripts.convert.OUTPUT_FILE", str(output)), patch.object(
                self.optimizer, "fetch_source", return_value=lines
            ):
                self.optimizer.run()
                self.assertEqual(self.optimizer.get_rule_signature(output.read_text().splitlines()), lines)

    def test_paths_and_regex_anchors_keep_modifier_scope(self):
        for prefix in ("", "@@"):
            for source, expected in (
                ("/ads/banner.js$3p,~image", "/ads/banner.js$third-party,~image"),
                ("/ads/banner.js$1p", "/ads/banner.js$~third-party"),
                (r"/^ads/banner$/", r"/^ads\/banner$/"),
                (r"||example.org^$3p,removeparam=/^id$/", r"||example.org^$third-party,removeparam=/^id$/"),
                (r"/foo$/$3p,removeparam=/^id$/", r"/foo$/$third-party,removeparam=/^id$/"),
            ):
                with self.subTest(prefix=prefix, source=source):
                    converted = self.optimizer.optimize_line(prefix + source)
                    self.assertEqual(converted, prefix + expected)
                    self.assertEqual(self.optimizer.optimize_line(converted), converted)

    def test_error_pages_and_binary_data_use_fallback(self):
        for body in (b"<!DOCTYPE html>\n<html>", b"\xef\xbb\xbf <HTML lang='en'>", b"bad\x00data"):
            with self.subTest(body=body), patch(
                "scripts.convert.urllib.request.urlopen",
                side_effect=[response(body), response(b"\xef\xbb\xbf||valid.example^\r\n")],
            ):
                self.assertEqual(self.optimizer.fetch_source(), ["||valid.example^"])

    def test_failed_publication_preserves_existing_bytes(self):
        with patch.object(self.optimizer, "fetch_source", return_value=self.original.decode().splitlines()), patch(
            "scripts.convert.os.replace", side_effect=OSError("publication failed")
        ):
            with self.assertRaisesRegex(OSError, "publication failed"):
                self.optimizer.run()
        self.assertEqual(self.output.read_bytes(), self.original)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_commented_html_cannot_replace_filter_even_above_loss_threshold(self):
        page = b"<!-- proxy -->\r\n<HTML>\n" + b"<p>error</p>\n" * 200 + b"</HTML>"
        with (
            patch("scripts.convert.urllib.request.urlopen", return_value=response(page)),
            self.assertRaises(SystemExit) as error,
        ):
            self.optimizer.run()
        self.assertEqual(error.exception.code, 1)
        self.assertEqual(self.output.read_bytes(), self.original)

    def test_incomplete_response_uses_next_source(self):
        from http.client import IncompleteRead

        interrupted = response(b"")
        interrupted.__enter__.return_value.read.side_effect = IncompleteRead(b"||partial")
        with patch("scripts.convert.urllib.request.urlopen", side_effect=[
            interrupted, response(b"||valid.example^\r\n"),
        ]):
            self.assertEqual(self.optimizer.fetch_source(), ["||valid.example^"])
