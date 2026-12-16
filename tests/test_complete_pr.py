import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import complete_pr as cp


class CompletionTests(unittest.TestCase):
    def setUp(self):
        self.pr = dict(head=dict(sha='h', repo=dict(full_name=cp.REPO)), base=dict(ref='main'),
                       title='説明を修正', body='', user=dict(login='author'), draft=False,
                       merged=False, state='open')
        self.closed = dict(self.pr, merged=True, state='closed', merge_commit_sha='m')
        self.security = dict(status=None)
        self.code = dict(commit_sha='h', status='completed', has_any_findings=False,
                         has_unresolved_findings=False)
        self.snapshot = dict(title=self.pr['title'], body='', state='OPEN', isDraft=False, headRefOid='h', baseRefOid='b',
                             reviewDecision=None, mergeStateStatus='CLEAN',
                             reviewRequests=dict(totalCount=0),
                             reviewThreads=dict(nodes=[], pageInfo=dict(hasNextPage=False)),
                             commits=dict(nodes=[dict(commit=dict(oid='h', statusCheckRollup=dict(state='SUCCESS')))]))
        self.run = dict(id=1, head_branch='main', status='completed', conclusion='success', html_url='url')
        self.writes = 0

    def comments(self):
        state = dict(code_review=self.code, security_review=self.security)
        translation = dict(managed=False, fingerprint=cp.fingerprint('h', self.pr['title'], ''))
        return [dict(id=1, user=dict(type='Bot', login='github-actions[bot]'),
                     body=f'<!-- commit-ja-automation:v1 {json.dumps(translation)} -->'),
                dict(id=2, user=dict(type='Bot', login=cp.CODEX_LOGIN), updated_at='1',
                     body=f'<!-- codex-review-state:v1 {json.dumps(state)} --> usage limit')]

    def request(self, path, *args, **kwargs):
        if kwargs.get('write'):
            self.assertEqual(path, 'pulls/1/merge')
            self.assertIn('sha=h', args)
            self.writes += 1
            return dict(merged=True, sha='m')
        if path.startswith('actions/'):
            sha = 'm' if 'event=push' in path else 'h'
            return dict(total_count=1, workflow_runs=[dict(self.run, head_sha=sha)])
        return {'pulls/1': self.closed if self.writes else self.pr,
                'issues/1/comments': self.comments(), 'pulls/1/reviews': [],
                'branches/main': dict(protected=False, commit=dict(sha='b')), 'rulesets': [],
                'graphql': dict(data=dict(repository=dict(pullRequest=self.snapshot)))}[path.split('?')[0]]

    def execute(self):
        with patch('complete_pr.time.sleep'), patch.object(cp, 'api', self.request), patch.object(cp, 'verify') as verify, \
                patch.object(cp, 'git', return_value='説明を修正 (#1)'.encode()):
            cp.complete(1, 'h')
            verify.assert_called_once()

    def test_success_and_resume(self):
        self.execute()
        self.execute()
        self.assertEqual(self.writes, 1)

    def test_blocked(self):
        for key, value in [('reviewDecision', 'REVIEW_REQUIRED'), ('mergeStateStatus', 'DIRTY'),
                           ('headRefOid', 'new')]:
            with patch.dict(self.snapshot, {key: value}), self.assertRaises(RuntimeError):
                self.execute()
        with patch.dict(self.pr, state='closed'), self.assertRaises(RuntimeError):
            self.execute()
        with patch.dict(self.run, conclusion='failure'), self.assertRaises(RuntimeError):
            self.execute()
        self.assertEqual(self.writes, 0)

    def test_cancellation(self):
        self.code['status'] = 'cancelled'
        with self.assertRaises(RuntimeError):
            self.execute()
        record = dict(id=3, user=dict(login='other'), author_association='MEMBER',
                      created_at='2', body='代替査読完了 h 指摘なし')
        self.assertTrue(cp.reviewed(self.comments() + [record], 'h', 3, 'author'))
        self.code['status'] = 'pending'
        self.assertFalse(cp.reviewed(self.comments() + [record], 'h', 3, 'author'))

    def test_separate_quota_notice(self):
        self.code['status'] = 'failed'
        record = dict(id=4, user=dict(login='other'), author_association='MEMBER',
                      created_at='3', body='代替査読完了 h 指摘なし')
        notice = dict(id=3, user=dict(login=cp.CODEX_LOGIN, type='Bot'), created_at='2',
                      body='You have reached your Codex usage limits for code reviews.')
        self.assertFalse(cp.reviewed(self.comments() + [record], 'h', 4, 'author'))
        self.assertTrue(cp.reviewed(self.comments() + [notice, record], 'h', 4, 'author'))
        self.security = dict(self.code, status='completed')
        self.assertFalse(cp.reviewed(self.comments() + [record], 'h', 4, 'author'))
        self.assertTrue(cp.reviewed(self.comments() + [notice, record], 'h', 4, 'author'))
        for change in (dict(status='running'), dict(commit_sha='old'), dict(has_any_findings=True)):
            with patch.dict(self.security, change), self.assertRaises(RuntimeError):
                cp.reviewed(self.comments() + [notice, record], 'h', 4, 'author')
        self.code['has_unresolved_findings'] = True
        self.assertFalse(cp.reviewed(self.comments() + [notice, record], 'h', 4, 'author'))

    @patch('complete_pr.time.sleep')
    @patch('complete_pr.subprocess.run', side_effect=subprocess.TimeoutExpired('gh', 30))
    def test_retry(self, run, sleep):
        with self.assertRaises(RuntimeError):
            cp.api('read')
        self.assertEqual(run.call_count, 2)
        with self.assertRaises(RuntimeError):
            cp.api('merge', write=True)
        self.assertEqual(run.call_count, 3)
