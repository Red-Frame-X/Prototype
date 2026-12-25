import hashlib
import io
import json
import subprocess
import unittest
import zipfile
from unittest.mock import patch

import yaml

from scripts import action_incidents as monitor


RUN = dict(id=12, run_attempt=1, conclusion="failure", workflow_id=45,
           path=".github/workflows/quality.yml", updated_at="2026-12-12T00:00:00Z",
           head_sha="a" * 40, status="completed")
JOB = dict(name="test", id=56, conclusion="failure",
           steps=[dict(name="check", number=4, conclusion="failure")])


class Incidents(unittest.TestCase):
    def test_repository_and_child_endpoints(self):
        with patch.object(subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = b'{"private": false}'
            for path, suffix in [("", ""), ("issues", "/issues")]:
                self.assertIs(monitor.api(path)["private"], False)
                self.assertEqual(run.call_args.args[0],
                                 ["gh", "api", f"repos/{monitor.REPO}{suffix}"])

    def report(self, log="##[error]AssertionError: /tmp/random"):
        with patch.object(monitor, "pages", return_value=[JOB]), patch.object(
                monitor, "api", return_value=log):
            return next(monitor.inspect_run(RUN))

    def test_events_and_lock(self):
        readers = set()
        writers = set()
        for path in monitor.WORKFLOWS.glob("*.yml"):
            config = yaml.safe_load(path.read_text())
            jobs = config["jobs"]
            inspect = jobs["inspect-incident"]
            self.assertEqual(set(inspect["needs"]), set(jobs) - {"inspect-incident", "report-incident"})
            self.assertIn("failure()", inspect["if"])
            self.assertEqual(inspect["permissions"], {"actions": "read", "contents": "read"})
            self.assertEqual(inspect["steps"][0]["with"]["ref"], "refs/heads/main")
            if path.name != "update-adguard-changelogs.yml":
                self.assertEqual(inspect["steps"][1]["env"]["TARGET"], "${{ github.run_id }}")
            if "pull_request" in config[True]:
                readers.add(".github/workflows/" + path.name)
                self.assertNotIn("report-incident", jobs)
                continue
            writers.add(path.name)
            report = jobs["report-incident"]
            self.assertIn("!cancelled()", report["if"])
            self.assertEqual(report["needs"], "inspect-incident")
            self.assertEqual(report["permissions"], {"contents": "read", "issues": "write"})
            self.assertEqual(report["steps"][0]["with"]["ref"], "refs/heads/main")
            self.assertEqual(report["concurrency"]["cancel-in-progress"], False)
            self.assertEqual(report["concurrency"]["group"], "prototype-incident-writer")
            if path.name == "update-adguard-changelogs.yml":
                detect = jobs["detect-daily-failures"]
                self.assertIn("github.event_name == 'schedule'", detect["if"])
                self.assertNotIn("schedule", inspect["if"])
                self.assertIn("needs.detect-daily-failures.outputs.failures != '[]'", inspect["if"])
                self.assertIn("FAILURES", inspect["steps"][1]["env"])
                self.assertIn("needs.update.result == 'failure'", inspect["steps"][1]["env"]["TARGET"])
                self.assertEqual(detect["permissions"], inspect["permissions"])
        self.assertEqual(readers, monitor.READ_ONLY)
        self.assertEqual(len(writers), 6)

    def test_failed_job_in_active_run(self):
        active = dict(RUN, status="in_progress", conclusion=None)
        with patch.object(monitor, "api", side_effect=[active, "AssertionError"]), patch.object(
                monitor, "pages", return_value=[JOB]):
            self.assertEqual([r["job"] for r in monitor.scan("12")], [56])

    def test_success_skip_cancel(self):
        for state in ("success", "cancelled", "neutral", "skipped"):
            with patch.object(monitor, "pages", return_value=[dict(JOB, conclusion=state)]):
                self.assertEqual(list(monitor.inspect_run(dict(RUN, conclusion=state))), [])

    def test_timeout_and_monitor_failure(self):
        with patch.object(monitor, "pages", return_value=[]):
            for state in ("timed_out", "startup_failure", "failure"):
                run = dict(RUN, conclusion=state, path=".github/workflows/update-adguard-changelogs.yml")
                self.assertEqual(next(monitor.inspect_run(run))["name"], "update-adguard-changelogs.yml")

    def test_hidden_failure(self):
        with patch.object(monitor, "pages", return_value=[JOB]), patch.object(
                monitor, "api", side_effect=RuntimeError("GitHub API失敗 403")):
            self.assertIn("403", next(monitor.inspect_run(dict(RUN, conclusion="success")))["log"])

    @staticmethod
    def archive(*names, content=b"2026-12-10T14:09:56Z FAIL: test_example"):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in names:
                archive.writestr(name, content)
        return data.getvalue()

    def test_attempt_log_fallback(self):
        replies = [RuntimeError("GitHub API失敗 応答不明"), self.archive("0_test.txt")]
        with patch.object(monitor, "pages", return_value=[JOB]), patch.object(
                monitor, "api", side_effect=replies) as api:
            report = next(monitor.inspect_run(dict(RUN, run_attempt=2)))
            self.assertEqual(api.call_args.args[0], "actions/runs/12/attempts/2/logs")
            self.assertEqual(report["category"], "Lint・Test")
            self.assertNotIn("test_example", json.dumps(report))
        direct = self.report("2026-12-10T14:09:56Z FAIL: test_example")
        self.assertEqual(report["key"], direct["key"])

    def test_gone_job_log_fallback(self):
        for archive, expected in [(self.archive("0_test.txt"), "Lint・Test"),
                                  (RuntimeError("GitHub API失敗 410"), "調査中")]:
            with patch.object(monitor, "pages", return_value=[JOB]), patch.object(
                    monitor, "api", side_effect=[RuntimeError("GitHub API失敗 410"), archive]) as api:
                report = next(monitor.inspect_run(RUN))
                self.assertEqual(report["category"], expected)
                self.assertIn("410", report["log"])
                self.assertEqual(api.call_args.args[0], "actions/runs/12/attempts/1/logs")
                self.assertIn("実行ログで補完" if expected == "Lint・Test" else "実行ログ取得失敗",
                              report["log"])

    def test_archive_reused_only_within_attempt(self):
        jobs = [JOB, dict(JOB, id=57, name="build")]
        archive = self.archive("0_test.txt", "1_build.txt")
        with patch.object(monitor, "pages", return_value=jobs), patch.object(
                monitor, "api", side_effect=["", archive, ""] * 2) as api:
            for attempt in (1, 2):
                reports = list(monitor.inspect_run(dict(RUN, run_attempt=attempt)))
                self.assertEqual([r["category"] for r in reports], ["Lint・Test"] * 2)
            self.assertEqual([c.args[0] for c in api.call_args_list if c.kwargs["raw"] == "archive"],
                             ["actions/runs/12/attempts/1/logs", "actions/runs/12/attempts/2/logs"])

    def test_daily_recovers_concurrent_failures(self):
        previous = {"created_at": "2026-12-12T00:05:00Z"}
        runs = [dict(RUN, id=i) for i in (12, 13, 14, 12)]
        runs.extend([dict(RUN, id=15, path=".github/workflows/sync.yml"),
                     dict(RUN, id=16, status="in_progress"),
                     dict(RUN, id=17, updated_at="2026-12-11T23:54:00Z")])
        with patch.object(monitor, "pages", side_effect=[
                iter([previous]), runs, [], [], []]) as pages:
            self.assertEqual([r["run"] for r in monitor.scan(None)], [12, 13, 14])
            self.assertIn("event=schedule&status=success", pages.call_args_list[0].args[0])

    def test_daily_ignores_metadata_only_updates(self):
        previous = {"created_at": "2026-12-12T00:05:00Z"}
        old = dict(RUN, created_at="2026-09-09T05:24:38Z",
                   run_started_at="2026-09-09T05:24:38Z")
        rerun = dict(old, id=13, run_attempt=2)
        with patch.object(monitor, "pages", side_effect=[iter([previous]), [old, rerun]]), patch.object(
                monitor, "api", side_effect=[dict(old, updated_at="2026-09-09T05:24:51Z"), rerun]) as api:
            self.assertEqual(list(monitor.recent()), [rerun])
            self.assertEqual([c.args[0] for c in api.call_args_list],
                             ["actions/runs/12/attempts/1", "actions/runs/13/attempts/2"])

    def test_daily_checkpoint_accepts_iterables_and_empty_results(self):
        previous = {"created_at": "2026-12-12T00:05:00Z"}
        for checkpoints in ([previous], iter([previous]), [], iter([])):
            with self.subTest(checkpoints=checkpoints):
                with patch.object(monitor, "pages", side_effect=[checkpoints, [RUN]]):
                    self.assertEqual(list(monitor.recent()), [RUN])

    def test_daily_detection_without_logs(self):
        ok = dict(RUN, conclusion="success")
        with patch.object(monitor, "recent", return_value=[ok, dict(ok, id=13), dict(RUN, id=14)]), patch.object(
                monitor, "pages", side_effect=[[dict(JOB, conclusion="success")], [JOB]]), patch.object(
                monitor, "api") as api:
            self.assertEqual(list(monitor.daily_failures()), [(13, 1), (14, 1)])
            api.assert_not_called()

    def test_quality_errors_before_cleanup(self):
        for detail, category in [
            ("ERROR: test_complete_move (test_readme_guidelines_move.VerifiedMoveTest)", "Lint・Test"),
            ("意図しない内容消失の可能性を検出しました:", "内容消失防止検査"),
            (".github/workflows/example.yml:29:2: could not parse as YAML: invalid", "構文"),
        ]:
            with self.subTest(detail=detail):
                log = f"2026-12-21T22:49:23Z {detail}\n##[error]Process completed with exit code 1.\n"
                report = self.report(log + "cleanup\n" * 200)
                self.assertEqual(report["category"], category)
                self.assertNotIn(detail, json.dumps(report, ensure_ascii=False))

    def test_missing_syntax_log_does_not_assume_syntax_error(self):
        job = dict(JOB, steps=[dict(name="Validate GitHub Actions workflow syntax",
                                    number=8, conclusion="failure")])
        with patch.object(monitor, "pages", return_value=[job]), patch.object(
                monitor, "api", side_effect=RuntimeError("GitHub API失敗 410")):
            report = next(monitor.inspect_run(RUN))
        self.assertEqual(report["category"], "調査中")
        self.assertIn("check_workflow_syntax.sh", monitor.proposal(report))

    def test_proposals(self):
        report = self.report()
        proposals = {monitor.proposal(dict(report, category=c)) for c in monitor.PATTERNS}
        self.assertEqual(len(proposals), len(monitor.PATTERNS))
        self.assertIn("Timeout", monitor.proposal(dict(report, result="timed_out")))
        self.assertIn("ログ", monitor.proposal(dict(report, category="調査中")))

    def test_existing_issue_key(self):
        fields = [45, "test", "check", "failure", "調査中", "example", "取得済み"]
        legacy = hashlib.sha256(json.dumps(fields).encode()).hexdigest()
        self.assertEqual(self.report("##[error]example")["key"], legacy)

    def test_unittest_import_error(self):
        log = ("2026-12-10T14:09:56Z ERROR: test_action_incidents (unittest.loader)\n"
               "2026-12-10T14:09:56Z ModuleNotFoundError: No module named 'yaml'")
        self.assertEqual(self.report(log)["category"], "依存関係")

    def test_reject_ambiguous_or_oversized_log(self):
        for data in [self.archive("0_test.txt", "1_test.txt"), self.archive("../0_test.txt"),
                     self.archive("0_test.txt", content=b"x" * (16 * 1024 * 1024 + 1))]:
            with patch.object(monitor, "api", return_value=data):
                self.assertEqual(monitor.attempt_log(12, 1, "test"), "")

    def test_broken_archive(self):
        with patch.object(monitor, "pages", return_value=[JOB]), patch.object(
                monitor, "api", side_effect=["", b"broken"]):
            self.assertIn("実行ログ取得失敗", next(monitor.inspect_run(RUN))["log"])

    def test_translation_owner(self):
        jobs = [dict(JOB, name="translate-review-merge"),
                dict(name="失敗を保守用Issueへ引き継ぐ", conclusion="success")]
        with patch.object(monitor, "pages", return_value=jobs):
            run = dict(RUN, path=".github/workflows/japanese-commits.yml")
            self.assertEqual(list(monitor.inspect_run(run)), [])

    def test_rerun(self):
        later = dict(RUN, run_attempt=2, conclusion="success")
        with patch.object(monitor, "recent", return_value=[later, later]), patch.object(
                monitor, "api", side_effect=[RUN, "log"]), patch.object(
                monitor, "pages", side_effect=[[JOB], []]):
            self.assertEqual([r["attempt"] for r in monitor.scan(None)], [1])

    def test_daily_skipped_rerun_keeps_previous_failure(self):
        run = dict(RUN, event="pull_request")
        skipped = dict(run, run_attempt=2, conclusion="skipped")
        other = dict(RUN, id=13, conclusion="skipped", event="workflow_run")
        with patch.object(monitor, "recent", return_value=[skipped, other]), patch.object(
                monitor, "api", return_value=run), patch.object(
                monitor, "pages", return_value=[]) as jobs:
            self.assertEqual([r["run"] for r in monitor.scan(None)], [12])
            self.assertEqual([c.args[0] for c in jobs.call_args_list],
                             ["actions/runs/12/attempts/1/jobs", "actions/runs/12/attempts/2/jobs",
                              "actions/runs/13/attempts/1/jobs"])

    def test_target_skipped_job(self):
        run = dict(RUN, event="pull_request",
                   conclusion="skipped")
        with patch.object(monitor, "api", return_value=run), patch.object(
                monitor, "pages", return_value=[]) as jobs:
            self.assertEqual(list(monitor.scan("12")), [])
            jobs.assert_called_once()

    def test_cancel_after_failure(self):
        cancelled = dict(RUN, conclusion="cancelled")
        with patch.object(monitor, "recent", return_value=[cancelled]), patch.object(
                monitor, "pages", return_value=[JOB, dict(JOB, conclusion="cancelled")]), patch.object(
                monitor, "api", return_value="log"):
            self.assertEqual([r["job"] for r in monitor.scan(None)], [56])

    def test_recovered_log_with_newer_matching_issue(self):
        report = self.report()
        newer = dict(report, run=13, job=57)
        older = dict(report, key="f" * 64)
        issues = []
        with patch.object(monitor, "owned", return_value=[]), patch.object(monitor, "api") as api:
            for number, item in enumerate([newer, older], 1):
                monitor.reconcile(item, True)
                issues.append(dict(api.call_args.args[1], state="closed", number=number, comments=0))
        with patch.object(monitor, "owned", return_value=issues), patch.object(monitor, "api") as api:
            self.assertEqual(monitor.reconcile(report, True), "報告済み")
            api.assert_not_called()

    def test_reuse_only_confirmed_occurrences(self):
        report = self.report()
        issue = {"body": "<!-- incident-v1 other -->\n<!-- occurrence 13.1.56 -->", "number": 1}
        comment = {"body": "<!-- occurrence 12.1.56 -->"}
        reported = set()
        with patch.object(monitor, "owned", side_effect=[[issue], [comment], []]) as owned, patch.object(
                monitor, "api") as api:
            self.assertEqual(monitor.reconcile(report, True, reported), "報告済み")
            self.assertEqual(monitor.reconcile(dict(report, run=13), True, reported), "報告済み")
            self.assertEqual(owned.call_count, 2)
            api.assert_not_called()
            monitor.reconcile(dict(report, attempt=2), True, reported)
            self.assertEqual(owned.call_count, 3)
            api.assert_called_once()

    def test_fingerprint(self):
        self.assertEqual(self.report()["key"], self.report("##[error]AssertionError: /tmp/b")["key"])
        self.assertNotEqual(self.report()["key"], self.report("##[error]AssertionError: b")["key"])

    def test_restricted_output(self):
        for message, category in [("HTTP 503", "通信・外部応答"), ("HTTP 429", "利用制限"),
                                  ("permission denied", "認証・権限")]:
            report = self.report(f"##[error]{message} SECRET $(exit 1) @user")
            self.assertEqual(report["category"], category)
            self.assertNotIn("SECRET", json.dumps(report))
            self.assertNotIn("@user", monitor.summary(report))

    @patch.object(monitor.time, "sleep")
    def test_transient_read_only(self, sleep):
        unavailable = subprocess.CompletedProcess([], 1, stderr=b"gh: Unavailable (HTTP 503)")
        ok = subprocess.CompletedProcess([], 0, stdout=b"[]")
        with patch.object(subprocess, "run", side_effect=[unavailable, ok]) as call:
            self.assertEqual(monitor.api("issues"), [])
            self.assertEqual(call.call_count, 2)
        for data, expected in [(None, 2), ({"body": "test"}, 1)]:
            with patch.object(subprocess, "run", return_value=unavailable) as call:
                with self.assertRaisesRegex(RuntimeError, "503"):
                    monitor.api("issues", data)
                self.assertEqual(call.call_count, expected)

    def test_prevention_and_delivery(self):
        report = self.report()
        self.assertIn("回帰テスト", monitor.prevention(report))
        self.assertIn("待ち時間", monitor.prevention(dict(report, result="timed_out")))
        response = subprocess.CompletedProcess([], 0, stdout=b'{"body":"ok"}')
        with patch.object(subprocess, "run", return_value=response) as call:
            monitor.api("issues", {"body": "ok"})
            with self.assertRaises(RuntimeError):
                monitor.api("issues/1/comments", {"body": "missing"})
            with self.assertRaises(RuntimeError):
                monitor.api("issues/1", {"state": "open"}, "PATCH")
            self.assertEqual(call.call_count, 3)

    def test_no_write_retry_or_url_disclosure(self):
        result = subprocess.CompletedProcess([], 1, stderr=b"HTTP 403 ?sig=SECRET")
        with patch.object(subprocess, "run", return_value=result) as call:
            with self.assertRaisesRegex(RuntimeError, "403$"):
                monitor.api("issues", {"title": "test"})
            call.assert_called_once()

    def test_dry_create_replay_reopen_resume(self):
        report = self.report()
        issues, comments = [], []

        def owned(path):
            return comments if path.endswith("/comments") else issues

        with patch.object(monitor, "owned", side_effect=owned), patch.object(monitor, "api") as api:
            monitor.reconcile(report)
            api.assert_not_called()
            monitor.reconcile(report, True)
            self.assertIn(monitor.proposal(report), api.call_args.args[1]["body"])
            self.assertIn(monitor.prevention(report), api.call_args.args[1]["body"])
            issues.append(dict(api.call_args.args[1], state="closed", number=1))
            api.reset_mock()
            monitor.reconcile(report, True)
            api.assert_not_called()
            new = dict(report, run=13, job=57)
            api.side_effect = [None, RuntimeError("429")]
            with self.assertRaises(RuntimeError):
                monitor.reconcile(new, True)
            self.assertEqual(api.call_args_list[0].args[1], {"state": "open"})
            issues[0]["state"] = "open"
            api.side_effect = None
            monitor.reconcile(new, True)
            comments.append(api.call_args.args[1])
            self.assertIn(monitor.proposal(new), comments[0]["body"])
            self.assertIn(monitor.prevention(new), comments[0]["body"])
            api.reset_mock()
            monitor.reconcile(new, True)
            api.assert_not_called()
