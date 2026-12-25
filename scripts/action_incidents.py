"""main上の監視コードだけを使い、公開用データを読み取りJobで限定する。"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github/workflows"

REPO = "Red-Frame-X/Prototype"
WEB = f"https://github.com/{REPO}"
BOT = "github-actions[bot]"
BAD = {"failure", "timed_out", "startup_failure", "action_required", "stale"}
PATTERNS = {
    "利用制限": r"rate limit exceeded|too many requests|HTTP 429",
    "認証・権限": r"resource not accessible|bad credentials|permission denied",
    "通信・外部応答": r"ECONNRESET|HTTP (502|503|504)|connection timed out",
    "依存関係": r"no matching distribution|ERESOLVE|ModuleNotFoundError",
    "構文": r"SyntaxError|Invalid workflow file|could not parse as YAML",
    "内容消失防止検査": r"意図しない内容消失の可能性を検出しました",
    "Lint・Test": r"(?:FAIL|ERROR): test_|AssertionError|FAILED \(failures|markdownlint|AGLint",
    "Git競合": r"non-fast-forward|CONFLICT \(",
}


def proposal(r):
    # 公開する提案は固定文から選び、ログ原文やPR由来の文字列を埋め込まない。
    if r["result"] == "timed_out":
        return "処理時間をStep別に比較し、外部応答待ちなら該当通信にTimeoutを設定して再検証してください。"
    if r.get("syntax_log_missing"):
        return "対象Commitの scripts/check_workflow_syntax.sh とWorkflowを確認し、隔離環境で同じVersionのactionlintを実行して、取得失敗と構文エラーを切り分けてください。"
    return {
        "内容消失防止検査": "比較元と対象Commitの差分を確認し、意図しない削除は復元してください。承認済みの削除は対象パスと承認範囲を照合してください。",
        "利用制限": "制限の解除時刻を確認し、重複したAPI照会をまとめてから未完了の操作を再開してください。",
        "認証・権限": "失敗したAPIとTokenの権限を照合し、認証先の誤りや期限切れを修正してください。PRに書き込み権限を追加しないでください。",
        "通信・外部応答": "接続先と障害情報を確認し、復旧後に失敗した読み取りを再試行してください。書き込みは反映済みか先に確認してください。",
        "依存関係": "RunnerのVersionと固定した依存関係を照合し、不足したパッケージの導入手順を修正して新規環境で検証してください。",
        "構文": "同じ処理系で構文検査を実行し、最初に報告された構文エラーを修正して再検査してください。",
        "Lint・Test": "同じ検査を対象Commitで再現し、期待値と実際の出力を照合して仕様に反する箇所を修正してください。",
        "Git競合": "最新のmainと変更対象を照合し、未反映の変更を保持して生成処理をやり直してください。",
    }.get(r["category"], "該当Stepのログと直前の成功時の入力を比較し、再現できた差分に絞って修正してください。")


def prevention(r):
    if r["result"] == "timed_out":
        return "最も時間がかかった処理を計測し、外部通信の待ち時間と再試行回数に上限を設けます。"
    return {
        "内容消失防止検査": "未承認の削除を拒否し、承認済みの変更だけが通ることを回帰テストで確認します。",
        "利用制限": "重複するAPI呼び出しをまとめ、利用上限の回復時刻まで再送を控えます。",
        "認証・権限": "失敗した操作の必要権限と実行イベントを照合し、開始時に権限不足を検出します。",
        "通信・外部応答": "外部サービスの稼働状況を確認し、一時障害時の読み取りだけを回数限定で再試行します。",
        "依存関係": "失敗時の依存関係を再現し、固定したバージョンで新規環境からの導入を検証します。",
        "構文": "失敗したファイルの構文検査を変更時に実行し、同じ誤りを事前に検出します。",
        "Lint・Test": "失敗した入力と期待結果を回帰テストに残し、修正前後で同じ検査を実行します。",
        "Git競合": "書き込み直前に対象Branchの先端を照合し、更新があれば最新状態から再計算します。",
    }.get(r["category"], "失敗Stepの再現条件を記録し、原因の特定後に同じ条件で再発を検出する検査を追加します。")


def api(path, data=None, method="POST", raw=False):
    cmd = ["gh", "api", f"repos/{REPO}/{path}" if path else f"repos/{REPO}"]
    if data is not None:
        cmd += ["--method", method, "--input", "-"]
    result = subprocess.run(cmd, input=json.dumps(data).encode() if data else None,
                            capture_output=True, timeout=60)
    # 一時的な応答の読み取りだけを1回再試行する。投稿の自動再送はしない。
    if data is None and result.returncode and re.search(rb"\(HTTP 50[234]\)", result.stderr):
        time.sleep(2)
        result = subprocess.run(cmd, capture_output=True, timeout=60)
        if not result.returncode:
            print("GitHub APIの一時障害から読み取りが復旧しました。")
    if result.returncode:
        # エラー応答には署名付きURLが含まれる場合がある。
        status = re.search(rb"HTTP (\d{3})", result.stderr)
        raise RuntimeError("GitHub API失敗 " + (status[1].decode() if status else "応答不明"))
    if raw == "archive":
        return result.stdout
    if raw:
        return result.stdout.decode(errors="replace")
    response = json.loads(result.stdout)
    if data and any(response.get(k) != data[k] for k in ("body", "state") if k in data):
        raise RuntimeError("GitHubの応答と送信内容が一致しません。再送前にIssueを確認してください。")
    return response


def pages(path, key=None):
    sep = "&" if "?" in path else "?"
    for page in range(1, 501):
        response = api(f"{path}{sep}per_page=100&page={page}")
        items = response[key] if key else response
        yield from items
        if len(items) < 100:
            return
    raise RuntimeError("ページ上限のため確認未完了")


def attempt_log(rid, attempt, name, cache=None):
    # ファイルは展開せず、同じ実行回にある単一のJobログだけを読む。
    if not name or "/" in name or "\\" in name:
        return ""
    path = f"actions/runs/{rid}/attempts/{attempt}/logs"
    data = cache.get(path) if cache is not None else None
    if data is None:
        data = api(path, raw="archive")
    limit = 16 * 1024 * 1024
    if len(data) > limit:
        return ""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if cache is not None:
            cache[path] = data
        matches = [entry for entry in archive.infolist()
                   if re.fullmatch(r"[0-9]+_" + re.escape(name) + r"\.txt", entry.filename)]
        if len(matches) != 1 or matches[0].file_size > limit:
            return ""
        return archive.read(matches[0]).decode(errors="replace")


def classify(log):
    errors = [line.split("##[error]", 1)[1] for line in log.splitlines()
              if "##[error]" in line and "Process completed with exit code" not in line]
    if not errors:
        errors = [line for line in log.splitlines()
                  if re.search(r"^\S+Z (?:ModuleNotFoundError: |FAIL: test_|AssertionError: |"
                               r"意図しない内容消失の可能性を検出しました|"
                               r".*?could not parse as YAML)", line)]
    if not errors:
        errors = [line for line in log.splitlines() if re.search(r"^\S+Z ERROR: test_", line)]
    message = errors[0] if errors else log[-1000:]
    message = re.sub(r"^\S+Z |/tmp/\S+|/actions/runs/\d+|\b[0-9a-f]{12,}\b",
                     "*", message, flags=re.M)
    category = next((key for key, pattern in PATTERNS.items()
                     if re.search(pattern, message, re.I)), "調査中")
    return category, message


def workflow_name(path):
    # PR由来の名前を直接公開せず、監視側のファイルと照合する。
    for file in WORKFLOWS.glob("*.y*ml"):
        if path == ".github/workflows/" + file.name:
            return file.name
    return "Workflow"


def inspect_run(run):
    rid, attempt = run["id"], run["run_attempt"]
    jobs = list(pages(f"actions/runs/{rid}/attempts/{attempt}/jobs", "jobs"))
    failed = [job for job in jobs if job["conclusion"] in BAD]
    if run["conclusion"] not in BAD and not failed:
        return
    translation = run["path"] == ".github/workflows/japanese-commits.yml"
    delegated = translation and any(j["name"] == "失敗を保守用Issueへ引き継ぐ"
                                    and j["conclusion"] == "success" for j in jobs)
    archive_cache = {}
    for job in failed or [{}]:
        if delegated and job.get("name") == "translate-review-merge":
            print(rid, "専用の保守Jobが処理済み")
            continue
        steps = [s for s in job.get("steps", []) if s["conclusion"] in BAD]
        step = steps[0] if steps else {}
        status = "対象Jobなし"
        log = ""
        if job:
            try:
                log = api(f"actions/jobs/{job['id']}/logs", raw=True)
                status = "取得済み" if log else "空"
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                status = str(error) if isinstance(error, RuntimeError) else "時間切れ"
            # Jobログが取得不能でも、同じattemptのアーカイブは独立して確認する。
            if not log and status in {"空", "GitHub API失敗 応答不明", "GitHub API失敗 410"}:
                try:
                    log = attempt_log(rid, attempt, job["name"], archive_cache)
                    status += " / " + ("実行ログで補完" if log else "補完対象なし")
                except (RuntimeError, subprocess.TimeoutExpired, zipfile.BadZipFile, OSError):
                    status += " / 実行ログ取得失敗"
        category, message = classify(log)
        result = job.get("conclusion", run["conclusion"])
        parts = [run["workflow_id"], job.get("name"), step.get("name"), result,
                 category, message, "取得済み" if log else rid]
        key = hashlib.sha256(json.dumps(parts).encode()).hexdigest()
        yield dict(key=key, workflow=run["workflow_id"], run=rid, attempt=attempt,
                   job=job.get("id", 0), step=step.get("number", 0), result=result,
                   sha=run["head_sha"], date=run["updated_at"], category=category,
                   syntax_log_missing=not log and run["path"] == ".github/workflows/quality.yml"
                   and step.get("name") in {"Validate GitHub Actions workflow syntax",
                                            "GitHub Actions Workflowの構文検査"},
                   log=status, translation=translation, name=workflow_name(run["path"]))


READ_ONLY = {".github/workflows/" + name for name in (
    "quality.yml", "check-adguard-version.yml", "argos-translation-test.yml",
)}


def recent():
    # 日次Jobが失敗した場合は、それ以前の成功時点から再確認する。
    previous = pages("actions/workflows/update-adguard-changelogs.yml/runs?event=schedule&status=success",
                     "workflow_runs")
    last = next(iter(previous), None)
    since = datetime.fromisoformat(last["created_at"]) - timedelta(minutes=10) if last else None
    # 古いRunの再実行も更新日時で拾う。PR側の出力やArtifactは使用しない。
    for run in pages("actions/runs", "workflow_runs"):
        if (run["path"] in READ_ONLY and run["status"] == "completed"
                and (since is None or datetime.fromisoformat(run["updated_at"]) >= since)):
            # Run全体の更新日時は実行回の終了後にも変わる場合がある。
            # 古い開始日時のRunは実行回自身の更新日時で再確認する。
            if since is not None and datetime.fromisoformat(run.get("run_started_at") or run.get("created_at") or run["updated_at"]) < since:
                latest = api(f"actions/runs/{run['id']}/attempts/{run['run_attempt']}")
                if datetime.fromisoformat(latest["updated_at"]) < since:
                    continue
                run = latest
            yield run


def attempts(target):
    runs = [api(f"actions/runs/{int(target)}")] if target else recent()
    seen = set()
    for run in runs:
        if run["id"] in seen:
            continue
        seen.add(run["id"])
        for n in range(1, run["run_attempt"] + 1):
            item = run if n == run["run_attempt"] else api(f"actions/runs/{run['id']}/attempts/{n}")
            # 呼び出し元のRunは解析Job自身が動作中のため、結論がまだない。
            if target or item["conclusion"] in BAD or item["status"] == "completed":
                yield item


def daily_failures():
    # 日次の判定ではログを読まず、成功扱いのRun内の失敗Jobも拾う。
    for item in attempts(None):
        rid, attempt = item["id"], item["run_attempt"]
        if item["conclusion"] in BAD or any(
                job["conclusion"] in BAD
                for job in pages(f"actions/runs/{rid}/attempts/{attempt}/jobs", "jobs")):
            yield rid, attempt


def scan(target):
    for item in attempts(target):
        yield from inspect_run(item)


def owned(path):
    for item in pages(path):
        if item["user"]["login"] == BOT and "pull_request" not in item:
            yield item


OCCURRENCE = re.compile(r"<!-- occurrence [0-9]+[.][0-9]+[.][0-9]+ -->")


def reconcile(r, apply=False, reported=None):
    rid, attempt, job = r["run"], r["attempt"], r["job"]
    url = f"{WEB}/actions/runs/{rid}"
    marker = f"<!-- incident-v1 {r['key']} -->"
    event = f"<!-- occurrence {rid}.{attempt}.{job} -->"
    # 同じ報告JobでBotの投稿を確認済みの発生記録だけ再利用する。
    # 未確認の障害は投稿直前に必ず最新のIssueとコメントを照合する。
    if reported is None:
        reported = set()
    if event in reported:
        return "報告済み"
    issues = "issues?state=all&creator=github-actions%5Bbot%5D"
    match = None
    for issue in owned(issues):
        body = issue["body"] or ""
        if r["translation"] and body.startswith("<!-- commit-ja-maintenance:") and url in body:
            return "専用Issueあり"
        if not body.startswith("<!-- incident-v1 "):
            continue
        reported.update(OCCURRENCE.findall(body))
        if event in reported:
            return "報告済み"
        number = issue["number"]
        path = f"issues/{number}"
        history = [c["body"] or "" for c in owned(path + "/comments")
                   if (c["body"] or "").startswith("<!-- occurrence ")] if issue.get("comments", 1) else []
        for text in history:
            reported.update(OCCURRENCE.findall(text))
        if event in reported:
            return "報告済み"
        if body.startswith(marker) and match is None:
            match = issue, history
    # ログ取得の成否でキーが変わっても、別Issueの発生記録を優先する。
    if match:
        issue, history = match
        number = issue["number"]
        path = f"issues/{number}"
        body = issue["body"]
        if apply:
            if issue["state"] == "closed":
                api(path, {"state": "open"}, "PATCH")
            change = "同じCommit" if r["sha"] in (history or [body])[-1] else "別のCommit"
            note = f"再発（{len(history) + 2}回目、前回と{change}）を調査中です。"
            api(path + "/comments", {"body": f"{event}\n{note}\n{summary(r)}\n### 修正案（要検証）\n{proposal(r)}\n### 再発防止案\n{prevention(r)}"})
        return f"再発 #{number}"
    title = f"{r['name']} ({r['workflow']}) の障害（{r['result']}・{r['category']}）"
    body = (f"{marker}\n{event}\n### 発生概要\n{summary(r)}\n"
            "### 原因調査\n分類は調査の手掛かりです。根本原因は未確認です。\n"
            "### 修正方針\n失敗Stepと直前の正常なCommitとの差分、外部障害を調査し、確認できた原因と修正結果をこのIssueに追記してください。\n"
            f"### 修正案（要検証）\n{proposal(r)}\n"
            f"### 再発防止策\n原因の確認後に検討する案です。{prevention(r)}\n"
            "### 対応状況\n調査中です。自動修復は未実施です。")
    if apply:
        api("issues", {"title": title, "body": body, "labels": ["help wanted"]})
        return "投稿確認済み"
    return "新規候補"


def summary(r):
    base = f"{WEB}/actions/runs/{r['run']}"
    return (f"{r['date']} の [Run {r['run']} / attempt {r['attempt']}]({base}/attempts/{r['attempt']}) "
            f"（Commit `{r['sha']}`）\n\n### エラーの詳細\n"
            f"Job {r['job']} / Step {r['step']} （0は不明）\n\n"
            f"結果 {r['result']} / 分類 {r['category']} / ログ {r['log']}\n")


if __name__ == "__main__":
    if sys.argv[1] == "detect":
        failures = list(daily_failures())
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print("failures=" + json.dumps(failures), file=output)
    elif sys.argv[1] == "inspect":
        reports = list(scan(os.environ["TARGET"])) if os.getenv("TARGET") else []
        for rid, attempt in json.loads(os.getenv("FAILURES") or "[]"):
            item = api(f"actions/runs/{int(rid)}/attempts/{int(attempt)}")
            reports.extend(inspect_run(item))
        for report in reports:
            print(report["run"], report["job"], report["category"], report["log"])
        if len(reports) > 50:
            raise RuntimeError("報告上限を超過。Run単位で確認してください")
        print("検出件数", len(reports))
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print("reports=" + json.dumps(reports), file=output)
    elif sys.argv[1] == "report":
        reports = json.loads(os.environ["REPORTS"])
        if os.getenv("APPLY") == "true" and api("")["private"] is not False:
            raise RuntimeError("公開状態を確認できないため停止")
        reported = set()
        for report in reports:
            print(report["run"], reconcile(report, os.getenv("APPLY") == "true", reported))
