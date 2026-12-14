import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from scripts.convert import (
    AdGuardOptimizer,
    CANDIDATE_URLS,
    CAPABILITY_FILE,
    CAPABILITY_TARGET,
    FILTER_NAME,
    FILTER_TITLE,
    OUTPUT_FILE,
)


class GeneratedFilterNamingTests(unittest.TestCase):
    def test_filter_name_is_canonical(self):
        self.assertEqual(FILTER_NAME, "uB-filter-by-kdroidwin (AdGuard Optimized)")
        self.assertEqual(FILTER_TITLE, "uB-filter-by-kdroidwin (AdGuard Optimized)")

    def test_output_filename_matches_filter_name(self):
        self.assertTrue(OUTPUT_FILE.endswith(f"dist/{FILTER_NAME}.txt"))

    def test_generated_header_uses_canonical_title(self):
        optimizer = AdGuardOptimizer()
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, f"{FILTER_NAME}.txt")
            with patch.object(optimizer, "fetch_source", return_value=["||example.com^"]), patch(
                "scripts.convert.OUTPUT_FILE", output
            ):
                optimizer.run()
            with open(output, encoding="utf-8") as generated:
                first_line = generated.readline().rstrip("\n")
        self.assertEqual(first_line, "! Title: uB-filter-by-kdroidwin (AdGuard Optimized)")


class CapabilityProfileTests(unittest.TestCase):
    def test_repository_capability_profile_drives_optimizer_settings(self):
        with open(CAPABILITY_FILE, "r", encoding="utf-8") as f:
            profile = json.load(f)

        settings = profile["targets"][CAPABILITY_TARGET]["converter_settings"]
        optimizer = AdGuardOptimizer()

        self.assertEqual(optimizer.adg_supported_ext_css, settings["adguard_extended_css"])
        self.assertEqual(
            optimizer.ubo_unsupported_ext_css,
            settings["unsupported_ubo_extended_css"],
        )
        self.assertEqual(
            optimizer.compatible_scriptlets,
            settings["compatible_scriptlets"],
        )
        self.assertEqual(
            optimizer.incompatible_scriptlets,
            settings["incompatible_scriptlets"],
        )
        self.assertEqual(
            optimizer.modifier_replacements,
            settings["modifier_replacements"],
        )

    def test_adguard_compatible_scriptlets_are_not_marked_incompatible(self):
        with open(CAPABILITY_FILE, "r", encoding="utf-8") as f:
            profile = json.load(f)

        incompatible = profile["targets"][CAPABILITY_TARGET]["converter_settings"][
            "incompatible_scriptlets"
        ]
        for scriptlet in ("acis", "spoof-css", "m3u-prune", "json-prune"):
            with self.subTest(scriptlet=scriptlet):
                self.assertNotIn(scriptlet, incompatible)

    def test_trusted_scriptlets_are_not_assumed_cross_blocker_compatible(self):
        with open(CAPABILITY_FILE, "r", encoding="utf-8") as f:
            profile = json.load(f)

        target = profile["targets"][CAPABILITY_TARGET]
        policy = target["scriptlet_policy"]
        incompatible = target["converter_settings"]["incompatible_scriptlets"]

        self.assertEqual(policy["source_syntax"], "uBlock Origin")
        self.assertEqual(policy["target_syntax"], "AdGuard")
        self.assertIn("互換であるとは見なしません", policy["trusted_scriptlets"])
        for scriptlet in (
            "trusted-replace-argument",
            "trusted-set-cookie",
            "trusted-click-element",
        ):
            with self.subTest(scriptlet=scriptlet):
                self.assertIn(scriptlet, incompatible)

    def test_custom_capability_profile_changes_converter_behavior(self):
        profile = {
            "targets": {
                CAPABILITY_TARGET: {
                    "converter_settings": {
                        "adguard_extended_css": [":custom-ext("],
                        "unsupported_ubo_extended_css": [":unsupported-ext("],
                        "compatible_scriptlets": ["compatible-scriptlet"],
                        "incompatible_scriptlets": ["custom-scriptlet"],
                        "modifier_replacements": {"custommod": "translatedmod"},
                    }
                }
            }
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            capability_path = os.path.join(temp_dir, "capabilities.json")
            with open(capability_path, "w", encoding="utf-8") as f:
                json.dump(profile, f)

            optimizer = AdGuardOptimizer(capability_path)

        self.assertEqual(
            optimizer.optimize_line("example.com##div:custom-ext(value)"),
            "example.com#?#div:custom-ext(value)",
        )
        self.assertEqual(
            optimizer.optimize_line("example.com##div:unsupported-ext(value)"),
            "! [未対応の拡張CSS] example.com##div:unsupported-ext(value)",
        )
        self.assertEqual(
            optimizer.optimize_line("example.com##+js(custom-scriptlet)"),
            "! [互換性のないスクリプトレット] example.com##+js(custom-scriptlet)",
        )
        self.assertEqual(
            optimizer.optimize_line("||example.com^$custommod"),
            "||example.com^$translatedmod",
        )

    def test_invalid_capability_profile_fails_fast(self):
        profile = {
            "targets": {
                CAPABILITY_TARGET: {
                    "converter_settings": {
                        "adguard_extended_css": [],
                        "unsupported_ubo_extended_css": [":unsupported("],
                        "incompatible_scriptlets": ["custom-scriptlet"],
                        "modifier_replacements": {"custommod": "translatedmod"},
                    }
                }
            }
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            capability_path = os.path.join(temp_dir, "capabilities.json")
            with open(capability_path, "w", encoding="utf-8") as f:
                json.dump(profile, f)

            with self.assertRaises(ValueError):
                AdGuardOptimizer(capability_path)


class SourceFallbackTests(unittest.TestCase):
    def test_candidate_urls_are_unique(self):
        self.assertEqual(len(CANDIDATE_URLS), len(set(CANDIDATE_URLS)))

    def test_candidate_urls_target_current_source_repository(self):
        for url in CANDIDATE_URLS:
            self.assertIn("/Kdroidwin/uB-filter-by-kdroidwin", url)
            self.assertNotIn("uBlacklist-filter-by-kdroidwin", url)

    @patch("scripts.convert.urllib.request.urlopen")
    def test_fetch_source_falls_back_to_second_candidate(self, mock_urlopen):
        successful_response = MagicMock()
        successful_response.__enter__.return_value.read.return_value = b"rule-one\nrule-two\n"
        mock_urlopen.side_effect = [URLError("primary unavailable"), successful_response]

        source = AdGuardOptimizer().fetch_source()

        self.assertEqual(source, ["rule-one", "rule-two"])
        self.assertEqual(mock_urlopen.call_count, 2)
        requested_urls = [call.args[0].full_url for call in mock_urlopen.call_args_list]
        self.assertEqual(requested_urls, CANDIDATE_URLS)


class ModifierConversionTests(unittest.TestCase):
    def setUp(self):
        self.optimizer = AdGuardOptimizer()

    def test_redirect_rule_with_value_is_commented_out(self):
        rule = "||example.com/ad.js$script,redirect-rule=noopjs"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [MV3未対応の修飾子: redirect-rule] " + rule,
        )

    def test_redirect_rule_exception_is_commented_out(self):
        rule = "@@||example.com/ad.js$redirect-rule=noopjs"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [MV3未対応の修飾子: redirect-rule] " + rule,
        )

    def test_bare_redirect_rule_is_commented_out(self):
        rule = "||example.com/ad.js$script,redirect-rule"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [MV3未対応の修飾子: redirect-rule] " + rule,
        )

    def test_other_modifier_replacements_still_work(self):
        rule = "||example.com^$3p,queryprune=utm_source"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "||example.com^$third-party,removeparam=utm_source",
        )

    def test_to_modifier_is_preserved_for_chrome_mv3(self):
        rule = "||example.com^$document,to=target.example|~excluded.example"
        self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_negated_to_value_is_preserved_for_chrome_mv3(self):
        rule = "||example.com^$document,to=~excluded.example"
        self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_incompatible_scriptlet_name_matches_exactly(self):
        rule = "example.com##+js(trusted-replace-argument)"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [互換性のないスクリプトレット] " + rule,
        )

    def test_incompatible_scriptlet_with_arguments_matches_exactly(self):
        rule = "example.com##+js(trusted-set-cookie, consent, true)"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [互換性のないスクリプトレット] " + rule,
        )

    def test_adguard_compatible_scriptlets_are_preserved(self):
        rules = (
            "example.com##+js(acis)",
            "example.com##+js(spoof-css, display, block)",
            "example.com##+js(m3u-prune, /ad/)",
            "example.com##+js(json-prune, payload.ad)",
        )
        for rule in rules:
            with self.subTest(rule=rule):
                self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_unverified_scriptlet_is_commented_out(self):
        rule = "example.com##+js(json-prune-fetch-response)"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [未検証のスクリプトレット] " + rule,
        )

    def test_unescaped_slash_in_regex_character_class_is_escaped(self):
        rule = r"/^https?:\/\/[^/]*pay(?:[/?#]|$)/"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            r"/^https?:\/\/[^\/]*pay(?:[\/?#]|$)/",
        )

    def test_end_anchor_in_regex_is_preserved(self):
        rule = r"/tracker$/"
        self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_positive_lookahead_regex_is_commented_out(self):
        rule = r"/pay(?=ment)/"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [MV3未対応の正規表現] " + rule,
        )

    def test_negative_lookahead_regex_is_commented_out(self):
        rule = r"/tracker(?!safe)/"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [MV3未対応の正規表現] " + rule,
        )

    def test_bare_regex_with_embedded_end_anchor_keeps_scope(self):
        rule = r"/^https?:\/\/example\.com(?:[\/?#]|$)/"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            r"/^https?:\/\/example\.com(?:[\/?#]|$)/",
        )

    def test_bare_regex_exception_does_not_disable_page_filtering(self):
        rule = r"@@/example(?:/|$)/"
        self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_generated_bare_regex_keeps_scope_with_narrow_lint_directive(self):
        rules = [r"/tracker(?:foo|$)/", r"@@/safe(?:foo|$)/", r"/plain$/"]
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, "filter.txt")
            with patch.object(self.optimizer, "fetch_source", return_value=rules), patch(
                "scripts.convert.OUTPUT_FILE", output
            ):
                self.optimizer.run()
            with open(output, encoding="utf-8") as generated:
                text = generated.read()
        self.assertNotIn("$document", text)
        self.assertEqual(self.optimizer.get_rule_signature(text.splitlines()), rules)
        for rule in rules[:2]:
            self.assertIn("! aglint-disable-next-line invalid-modifiers\n" + rule, text)
        self.assertEqual(text.count("! aglint-disable-next-line"), 2)

    def test_existing_modifier_after_embedded_end_anchor_is_preserved(self):
        rule = r"/^https?:\/\/example\.com(?:[\/?#]|$)/$document"
        self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_regex_path_before_modifier_is_not_a_delimiter(self):
        for source, expected in (
            (r"/foo/$/$3p", r"/foo\/$/$third-party"),
            (r"@@/foo(/$|bar)/$1p", r"@@/foo(\/$|bar)/$~third-party"),
            (r"/foo/$/", r"/foo\/$/"),
            (r"/^a(/b)?$/$doc", r"/^a(\/b)?$/$doc"),
            (r"@@/a/b\/c/$3p", r"@@/a\/b\/c/$third-party"),
            (r"/a/b/$redirect-rule=noopjs", "! [MV3未対応の修飾子: redirect-rule] /a/b/$redirect-rule=noopjs"),
            (r"/a/$removeparam=/foo/", r"/a/$removeparam=/foo/"),
        ):
            with self.subTest(source=source):
                self.assertEqual(self.optimizer.optimize_line(source), expected)

    def test_unescaped_slash_outside_character_class_remains_delimiter(self):
        rule = r"/^https?:\/\/example\.com\//$document"
        self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_cosmetic_rule_with_url_path_uses_url_modifier(self):
        rule = "www.example.com/specific-path##.advertisement"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "[$url=||www.example.com/specific-path*]##.advertisement",
        )

    def test_cosmetic_rule_with_domain_scope_is_preserved(self):
        rule = "www.example.com##.advertisement"
        self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_cosmetic_selector_dollars_are_not_network_modifiers(self):
        for separator in ('##', '#@#', '#?#', '#@?#'):
            for value in ('$3p,foo', '$queryprune=foo', '$redirect-rule=foo', '$cname'):
                rule = f'example.com{separator}div[data-label="{value}"]'
                with self.subTest(rule=rule):
                    self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_extended_css_dollars_keep_selector_and_exception_scope(self):
        for source, target in (('##', '#?#'), ('#@#', '#@?#')):
            rule = f'example.com{source}div:contains("$3p,foo")'
            with self.subTest(rule=rule):
                self.assertEqual(
                    self.optimizer.optimize_line(rule),
                    f'example.com{target}div:contains("$3p,foo")',
                )

    def test_regex_hash_sequences_still_use_network_modifier_processing(self):
        for characters in ('##', '#@#', '?#?#', '?#@?#'):
            regex = f'/ads[{characters}]/'
            with self.subTest(regex=regex):
                self.assertEqual(self.optimizer.optimize_line(regex + '$3p'), regex + '$third-party')
                rule = regex + '$redirect-rule=noopjs'
                self.assertEqual(
                    self.optimizer.optimize_line(rule),
                    '! [MV3未対応の修飾子: redirect-rule] ' + rule,
                )

    def test_extended_css_exception_uses_adguard_separator(self):
        rule = "example.com#@#div:contains(sponsored)"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "example.com#@?#div:contains(sponsored)",
        )

    def test_selector_literals_do_not_change_rule_type(self):
        for literal in ("##", "##^script", "#@#+js(unknown)", "##+js(acis)"):
            selector = f'div[data-id="{literal}"]:has(.ad)'
            for source, target in (("##", "#?#"), ("#@#", "#@?#"), ("#?#", "#?#"), ("#@?#", "#@?#")):
                with self.subTest(literal=literal, source=source):
                    self.assertEqual(
                        self.optimizer.optimize_line("example.org" + source + selector),
                        "example.org" + target + selector,
                    )

    def test_regex_html_and_scriptlet_literals_keep_network_modifiers(self):
        for pattern in ("/##^/", "/#@#+js(foo)/"):
            self.assertEqual(self.optimizer.optimize_line(pattern + "$3p"), pattern + "$third-party")

    def test_single_modifier_fast_path_respects_profile_and_exceptions(self):
        for modifier, expected in (("document", "document"), ("3p", "third-party"), ("1p", "~third-party")):
            rule = "@@||example.org^$"
            self.assertEqual(self.optimizer.optimize_line(rule + modifier), rule + expected)

    def test_mixed_cosmetic_url_scope_is_commented_out(self):
        rule = "example.com/path,example.org##.advertisement"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [未対応の混在する要素非表示URL範囲] " + rule,
        )

    def test_cname_only_modifier_is_disabled(self):
        rule = "||example.com^$cname"
        self.assertEqual(self.optimizer.optimize_line(rule), "! [MV3未対応の修飾子: cname] " + rule)

    def test_cname_exception_never_becomes_general_allow_rule(self):
        for rule in ("@@*$cname", "@@||example.com^$cname,domain=example.org", "@@*$~cname"):
            with self.subTest(rule=rule):
                self.assertEqual(self.optimizer.optimize_line(rule), "! [MV3未対応の修飾子: cname] " + rule)

    def test_negated_third_party_alias_is_preserved(self):
        rule = "||example.com^$~3p"
        self.assertEqual(self.optimizer.optimize_line(rule), rule)

    def test_unsupported_scriptlet_exception_is_commented_out(self):
        rule = "example.com#@#+js(trusted-replace-argument)"
        self.assertEqual(
            self.optimizer.optimize_line(rule),
            "! [互換性のないスクリプトレット] " + rule,
        )


if __name__ == "__main__":
    unittest.main()
