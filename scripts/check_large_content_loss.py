#!/usr/bin/env python3
"""保護対象の利用者向けコンテンツが意図せず大幅に減少した場合にCIを失敗させる。"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import re
import subprocess
import sys

DEFAULT_MAX_DELETIONS = 200
DEFAULT_MAX_NET_LOSS = 120
DEFAULT_MIN_RETAINED_RATIO = 0.25
DEFAULT_MAX_RELATIVE_LOSS = 0.25
DEFAULT_MIN_RELATIVE_LOSS_LINES = 20
PROTECTED_SUFFIXES = (".md", ".txt", ".js", ".json")
EXCLUDED_PREFIXES = (".github/", "scripts/", "tests/")
ADGUARD_APPROVALS_PATH = "config/adguard-rule-removal-approvals.json"
OUTPUT_TRUNCATION_RE = re.compile(
    r"(?:Warning: truncated output.*|(?:…|\.{3})\s*\d+\s+"
    r"(?:tokens|characters)\s+truncated\s*(?:…|\.{3}))"
)
INLINE_CODE_RE = re.compile(r"(`+).*?\1")


def added_truncation_markers(base_ref: str, path: str) -> list[str]:
    """取得結果の省略表示が本文として追加された場合を検出する。"""
    diff = run_git("diff", "--no-ext-diff", "--unified=0", f"{base_ref}..HEAD", "--", path)
    return [
        line[1:] for line in diff.splitlines()
        if line.startswith("+") and not line.startswith("+++")
        # Code span内の引用例は保持し、文章中・引用行の混入は拒否する。
        and OUTPUT_TRUNCATION_RE.search(INLINE_CODE_RE.sub("", line[1:]))
    ]


def run_git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True, encoding="utf-8")


def parse_numstat(text: str):
    records = iter(text.split("\0"))
    for record in records:
        if not record:
            continue
        added, deleted, path = record.split("\t", 2)
        before_path = path
        # 改名・コピーでは空のパスに続き、NUL区切りのパスが2つ現れる。
        # バイナリー項目でも両方を読み取り、次のレコードとの対応を保つ。
        if not path:
            before_path = next(records)
            path = next(records)
        if added == "-" or deleted == "-":
            continue
        yield int(added), int(deleted), path, before_path


def path_exists(ref: str, path: str) -> bool:
    # 追加・削除されたファイルは片方のツリーに存在しない。Git の読み取り失敗とは区別する。
    return bool(run_git("--literal-pathspecs", "ls-tree", "-z", ref, "--", path))


def line_count(ref: str, path: str) -> int | None:
    if not path_exists(ref, path):
        return None
    content = run_git("show", f"{ref}:{path}")
    return len(content.splitlines())


def changed_text_files(base_ref: str) -> list[tuple[int, int, str, str]]:
    diff = run_git(
        "diff",
        "--numstat",
        "-z",
        f"{base_ref}..HEAD",
        "--",
        "*.md",
        "*.txt",
        "*.js",
        "*.json",
    )
    return list(parse_numstat(diff))


def is_protected_path(path: str) -> bool:
    return path.endswith(PROTECTED_SUFFIXES) and not path.startswith(EXCLUDED_PREFIXES)


def verified_readme_guidelines_move(base_ref: str) -> bool:
    """READMEの指定末尾が欠落なく独立文書へ移行した場合のみ承認する。"""
    source = "README.md"
    destination = ".github/REPOSITORY_GUIDELINES.md"
    if not (path_exists(base_ref, source) and path_exists("HEAD", source)
            and path_exists("HEAD", destination)):
        return False
    try:
        old = run_git("show", f"{base_ref}:{source}")
        new = run_git("show", f"HEAD:{source}")
        guide = run_git("show", f"HEAD:{destination}")
        # 移行前に同名の文書がある場合は今回の新規移行とみなさない。
        if line_count(base_ref, destination) is not None:
            return False
    except subprocess.CalledProcessError:
        return False

    heading = "## 編集・更新の原則\n"
    if old.count(heading) != 1:
        return False
    prefix, moved = old.split(heading, 1)
    moved = heading + moved
    replacement = (
        "## 編集・更新・品質管理方針\n\n"
        "詳細は [Repositoryの編集・更新・品質管理方針]"
        "(./.github/REPOSITORY_GUIDELINES.md) を参照してください。\n"
    )
    # READMEの移行対象外は一文字も変更しない。
    if new != prefix + replacement:
        return False
    # 移動後に必要な相対リンクの補正だけを許す。
    moved = moved.replace("[AGENTS.md](AGENTS.md)", "[AGENTS.md](../AGENTS.md)")
    moved = moved.replace(
        "[CONTRIBUTING.md](CONTRIBUTING.md)",
        "[CONTRIBUTING.md](../CONTRIBUTING.md)",
    )
    moved = moved.replace(
        "(./.github/COMMIT_JA_AUTOMATION.md)",
        "(./COMMIT_JA_AUTOMATION.md)",
    )
    # 元の全セクションを順序・改行を含めて連続して保持する。
    return guide.count(moved) == 1


def verified_adguard_approval_consumption(base_ref: str) -> bool:
    """比較元の承認が対象ルールとともに正確に消費された場合を確認する。"""
    from check_adguard_user_rule_edit import FILTER, ROOT, active_rules, parse_approvals, rules_sha256

    filter_path = FILTER.relative_to(ROOT).as_posix()
    try:
        before_rules = run_git("show", f"{base_ref}:{filter_path}")
        after_rules = run_git("show", f"HEAD:{filter_path}")
        before_raw = run_git("show", f"{base_ref}:{ADGUARD_APPROVALS_PATH}")
        after_raw = run_git("show", f"HEAD:{ADGUARD_APPROVALS_PATH}")
    except subprocess.CalledProcessError:
        return False

    approved = parse_approvals(before_raw)
    parse_approvals(after_raw)
    stamp = rules_sha256(before_rules)
    if stamp not in approved:
        return False

    before = Counter(active_rules(before_rules))
    removed = before - Counter(active_rules(after_rules))
    if removed != Counter(approved[stamp]) or removed.total() > max(10, before.total() // 4):
        return False

    expected = json.loads(before_raw)
    expected["approvals"] = [
        entry for entry in expected["approvals"] if entry["rules_sha256"] != stamp
    ]
    return json.loads(after_raw) == expected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", required=True)
    parser.add_argument(
        "--direct-comparison", action="store_true",
        help="push前後など、共通祖先ではなく指定した比較元そのものと比較します。",
    )
    parser.add_argument("--max-deletions", type=int, default=DEFAULT_MAX_DELETIONS)
    parser.add_argument("--max-net-loss", type=int, default=DEFAULT_MAX_NET_LOSS)
    parser.add_argument("--min-retained-ratio", type=float, default=DEFAULT_MIN_RETAINED_RATIO)
    parser.add_argument("--max-relative-loss", type=float, default=DEFAULT_MAX_RELATIVE_LOSS)
    parser.add_argument("--min-relative-loss-lines", type=int, default=DEFAULT_MIN_RELATIVE_LOSS_LINES)
    parser.add_argument(
        "--allow-deletion-in",
        action="append",
        default=[],
        metavar="PATH",
        help="レビュー済みの大量削除を、保護対象の正確なパスを指定して明示的に許可します。必要に応じて繰り返し指定します。",
    )
    args = parser.parse_args()

    allowed_paths = set(args.allow_deletion_in)
    comparison_ref = args.base_ref if args.direct_comparison else run_git(
        "merge-base", args.base_ref, "HEAD"
    ).strip()
    changes = changed_text_files(comparison_ref)
    protected_changes = [
        change for change in changes
        if is_protected_path(change[2]) or is_protected_path(change[3])
    ]
    failures: list[str] = []
    verified_move = verified_readme_guidelines_move(comparison_ref)

    for added, deleted, path, before_path in protected_changes:
        if path == "README.md" and verified_move:
            continue
        # 行数の閾値未満でも、出力の省略表示は本文の代わりにならない。
        # 削除承認は省略表示の混入を許可するものではない。
        for marker in added_truncation_markers(comparison_ref, path):
            failures.append(f"{path}: 出力の省略表示が混入しています: {marker}")
        if (path == before_path == ADGUARD_APPROVALS_PATH
                and verified_adguard_approval_consumption(comparison_ref)):
            continue
        net_loss = deleted - added
        before_lines = line_count(comparison_ref, before_path)
        after_lines = line_count("HEAD", path)

        # 通常の編集や書き換えでも既存行は置き換わる。この検査では、
        # 大規模な置換そのものではなく、内容の大幅な純減を防止する。
        # 意図した大量削除には厳密なパス指定による承認を使えるが、
        # その場合も内容の保持率に関する保護は省略しない。
        if after_lines is None:
            if path not in allowed_paths:
                failures.append(
                    f"{path}: ファイルが削除されました（+{added}/-{deleted}）。保護対象ファイルの削除は明示的に承認されていません。"
                    "ユーザーが依頼した削除に限り、--allow-deletion-inにこの正確なパスを指定してください。"
                )
            continue

        if before_lines and after_lines / before_lines < args.min_retained_ratio:
            failures.append(
                f"{path}: +{added}/-{deleted}（純減 {net_loss}）、"
                f"保持行数 {after_lines}/{before_lines}行 "
                f"（{after_lines / before_lines:.1%}）。"
                "大量の内容削除には、自動マージの前に明示的なレビューが必要です。"
            )
            continue

        if path in allowed_paths:
            continue

        if (before_lines and net_loss >= args.min_relative_loss_lines
                and net_loss / before_lines >= args.max_relative_loss):
            failures.append(
                f"{path}: +{added}/-{deleted}（純減 {net_loss}）、"
                f"元の行数に対する純減率 {net_loss / before_lines:.1%}がレビュー基準"
                f" {args.max_relative_loss:.1%}に達しています。"
                "依頼された削除か内容を確認し、承認済みの場合だけ正確なパスを指定してください。"
            )
            continue

        if net_loss >= args.max_net_loss:
            failures.append(
                f"{path}: +{added}/-{deleted}（純減 {net_loss}）、"
                f"純減がレビュー基準に達しています: {args.max_net_loss}。"
                "大量の内容削除には、自動マージの前に明示的なレビューが必要です。"
            )

    stale_authorizations = sorted(
        path
        for path in allowed_paths
        if not any(changed_path == path and deleted > 0 for _, deleted, changed_path, _ in protected_changes)
    )
    if stale_authorizations:
        failures.append(
            "削除承認が実際の保護対象コンテンツの削除と一致しません: "
            + ", ".join(stale_authorizations)
        )

    if failures:
        print("意図しない内容消失の可能性を検出しました:", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1

    print("内容消失防止検査に合格: 保護対象に未承認の大幅な内容減少はありません。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
