"""通常PRの差分確認後に python scripts/complete_pr.py PR番号 査読済みSHA を実行する。

利用制限時のみ、独立査読者がAGENTS.mdの記録をPRコメントに残し、末尾に
「代替査読完了 SHA 指摘なし」を記載する。実行者は理由と記録を確認して
--fallback-comment にそのコメントIDを指定する。待機終了後も同じ引数で再開できる。
"""
import argparse
import fcntl
import json
from pathlib import Path
import re
import subprocess
import time

from automate_japanese_commits import (
    codex_passed, codex_quota_interrupted,
    CODEX_LOGIN, JAPANESE, SHA_PATTERN, fingerprint, read_state, reviews_clear, valid_title,
)
from verify_squash_merge import git, verify

REPO = 'Red-Frame-X/Prototype'
QUERY = """query($number:Int!) {
 repository(owner:"Red-Frame-X",name:"Prototype"){pullRequest(number:$number){
 title body headRefOid baseRefOid reviewDecision mergeStateStatus isDraft state
 reviewRequests(first:1){totalCount}
 reviewThreads(first:100){nodes{isResolved} pageInfo{hasNextPage}}
 commits(last:1){nodes{commit{oid statusCheckRollup{state}}}}
 }}}"""


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def api(path, *args, write=False):
    url = 'graphql' if path == 'graphql' else f'repos/{REPO}/{path}'
    for attempt in range(2):
        try:
            result = subprocess.run(['gh', 'api', url, *args], capture_output=True,
                                    text=True, timeout=30, check=True)
            return json.loads(result.stdout)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            transient = isinstance(error, subprocess.TimeoutExpired) or re.search(
                r'HTTP (429|5\d\d)|timeout|connection reset|unexpected EOF', error.stderr or '')
            if write or attempt or not transient:
                raise RuntimeError(error.stderr or str(error)) from error
            time.sleep(3)


def reviewed(comments, sha, fallback, author):
    require(read_state(comments).get('managed') is False, '日本語化Workflowの判定待ちまたは専用処理の対象です')
    for index in range(len(comments) - 1, -1, -1):
        item = comments[index]
        if item['user']['login'] != CODEX_LOGIN or item['user']['type'] != 'Bot':
            continue
        match = re.search(r'<!-- codex-review-state:v1 (\{[^\n]*\}) -->', item['body'])
        if not match:
            continue
        state = json.loads(match[1])
        security = state.get('security_review', {})
        if security.get('status') is not None or security.get('commit_sha') is not None:
            require(clean(security, sha), 'Security Reviewを確認してください')
        code = state['code_review']
        if codex_passed(comments, sha):
            return True
        # 既存の通知判定はSecurity Review未依頼の場合に限定される。
        # 完了済みの場合も上記で同じSHAと指摘なしを確認してから通知を照合する。
        if not fallback or code['commit_sha'] != sha:
            return False
        if code.get('has_any_findings') is not False or code.get('has_unresolved_findings') is not False:
            return False
        cutoff = item['updated_at']
        notice = next((c for c in reversed(comments[index + 1:])
                       if c['user']['login'] == CODEX_LOGIN and c['user']['type'] == 'Bot'
                       and c['body'].startswith('You have reached your Codex usage limits for code reviews.')), None)
        quota = (codex_quota_interrupted(comments, sha)
                 or code['status'] == 'canceled'
                 or (security.get('status') == 'completed' and code['status'] in ('failed', 'cancelled')))
        inline = (code['status'] in ('canceled', 'cancelled')
                  and re.search(r'usage limit|token limit|利用上限|トークン不足', item['body'], re.I))
        if quota and notice:
            require(notice['created_at'] >= cutoff, '利用上限通知が古いため確認が必要です')
            cutoff = notice['created_at']
        if (quota and notice) or inline:
            return any(c['id'] == fallback and c['user']['login'] != author
                       and c['author_association'] in ('OWNER', 'MEMBER', 'COLLABORATOR')
                       and c['created_at'] > cutoff
                       and c['body'].rstrip().endswith(f'代替査読完了 {sha} 指摘なし')
                       for c in comments)
        return False
    return False


def clean(review, sha):
    return (review['commit_sha'] == sha and review['status'] == 'completed'
            and review['has_any_findings'] is False and review['has_unresolved_findings'] is False)


def ready(pr, sha, base):
    threads = pr['reviewThreads']
    commit = pr['commits']['nodes'][0]['commit']
    return (pr['state'] == 'OPEN' and pr['isDraft'] is False
            and pr['headRefOid'] == commit['oid'] == sha and pr['baseRefOid'] == base
            and pr['mergeStateStatus'] == 'CLEAN' and pr['reviewDecision'] in (None, 'APPROVED')
            and pr['reviewRequests']['totalCount'] == 0 and not threads['pageInfo']['hasNextPage']
            and all(t['isResolved'] for t in threads['nodes'])
            and (commit['statusCheckRollup'] or {}).get('state') == 'SUCCESS')


def quality(sha, event):
    runs = api(f'actions/workflows/quality.yml/runs?head_sha={sha}&event={event}&per_page=100')
    require(runs['total_count'] <= 100, 'Run数を確認してください')
    matches = [r for r in runs['workflow_runs'] if r['head_sha'] == sha
               and (event != 'push' or r['head_branch'] == 'main')]
    if not matches:
        return False
    run = max(matches, key=lambda r: r['id'])
    print(run['html_url'], run['status'], run['conclusion'], flush=True)
    if run['status'] != 'completed':
        return False
    require(run['conclusion'] == 'success', '品質検査が成功していません')
    return True


def complete(number, sha, fallback=None):
    path = f'pulls/{number}'
    pr = api(path)
    require(pr['head']['sha'] == sha and pr['base']['ref'] == 'main'
            and pr['head']['repo']['full_name'] == REPO, '対象が一致しません')
    git('fetch', 'origin', 'main', f'pull/{number}/head')
    base = git('merge-base', 'origin/main', sha).decode().strip()
    expected = None
    if not pr['merged']:
        require(pr['state'] == 'open' and pr['draft'] is False, 'ClosedまたはDraftです')
        title = pr['title']
        require(JAPANESE.search(title) and valid_title(title), '日本語のtitleを確認してください')
        for delay in (0, 20, 40, 80, 120, 180):
            time.sleep(delay)
            comments = api(f'issues/{number}/comments?per_page=100')
            require(len(comments) < 100, 'コメント全件の確認が必要です')
            state = read_state(comments)
            require(not state.get('managed'), '日本語化Workflowの専用処理の対象です')
            if (state.get('fingerprint') == fingerprint(sha, title, pr['body'] or '')
                    and reviewed(comments, sha, fallback, pr['user']['login'])
                    and quality(sha, 'pull_request')):
                break
            print('最新の日本語化判定・査読・品質検査を待っています', flush=True)
        else:
            raise RuntimeError('最新の判定・査読・品質検査を確認できません')
        reviews = api(f'{path}/reviews?per_page=100')
        require(len(reviews) < 100 and reviews_clear(reviews), '査読を確認してください')
        branch = api('branches/main')
        require(branch['protected'] is False and not api('rulesets'), '保護条件の個別確認が必要です')
        snapshot = api('graphql', '-f', 'query=' + QUERY, '-F', f'number={number}')
        current = snapshot['data']['repository']['pullRequest']
        require(current['title'] == title and current['body'] == (pr['body'] or '')
                and ready(current, sha, branch['commit']['sha']),
                '最新のCI・承認・競合状態を確認してください')
        expected = f'{title} (#{number})'
        try:
            response = api(path + '/merge', '-X', 'PUT', '-f', 'merge_method=squash',
                           '-f', 'sha=' + sha, '-f', 'commit_title=' + expected,
                           '-f', 'commit_message=', write=True)
        except RuntimeError:
            # 応答喪失時もPUTを繰り返さず、実際の反映状態を照合する。
            pr = api(path)
            if not pr['merged']:
                raise
        else:
            require(response['merged'] is True, 'Mergeに失敗しました')
            pr = api(path)
            require(pr['merge_commit_sha'] == response['sha'], 'Merge SHAが一致しません')
    require(pr['merged'] is True and pr['state'] == 'closed' and pr['head']['sha'] == sha,
            'MergedとClosedを確認できません')
    merged = pr['merge_commit_sha']
    git('fetch', 'origin', 'main')
    verify(base, sha, merged, 'origin/main')
    message = git('show', '-s', '--format=%B', merged).decode().rstrip()
    print(merged, message, flush=True)
    require(expected is None or message == expected, 'Commit messageが一致しません')
    for delay in (0, 10, 20, 30, 45, 60, 90, 120, 150, 180):
        time.sleep(delay)
        if quality(merged, 'push'):
            return
    raise RuntimeError('mainの品質検査が未完了です')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('number', type=int)
    parser.add_argument('sha')
    parser.add_argument('--fallback-comment', type=int)
    args = parser.parse_args()
    require(args.number > 0 and SHA_PATTERN.fullmatch(args.sha), '番号とSHAを確認してください')
    directory = Path(git('rev-parse', '--git-common-dir').decode().strip())
    with (directory / f'complete-{args.number}.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        complete(args.number, args.sha, args.fallback_comment)
