# GitHub Actionsの障害監視

ChatGPTのスケジュールタスク「Prototype 統合監視・レビュー・修復」が毎日21時（JST）に監視します。
定期確認のため、障害の即時検知や即時修復は保証しません。
既存のCommit日本語化の保守Jobが引き継いだ障害はそちらで管理します。

## 動作と確認方法

1. 前回確認以降の [Workflow Run](https://github.com/Red-Frame-X/Prototype/actions) と未確認の期間を調べます。
   再実行で成功した場合も、以前の失敗を確認します。
2. 失敗したJobとStepを特定し、原因調査に必要なログを確認します。
   正常なJobやスキップされたJobの詳細ログは原則として取得しません。
3. [GitHub Status](https://www.githubstatus.com/) と上流の公式情報を確認し、
   Runner、外部Action、依存関係、セキュリティ上の問題も調べます。
4. 未確認の期間、保留理由、次に必要な作業を記録し、次回に引き継ぎます。
   対応が必要な問題や重要な修復結果だけを通知します。

緊急時は次回の定期確認を待たず、Actionsで該当するRunと実行回を確認してください。

## Issueと復旧判断

同じ原因の [Issue](https://github.com/Red-Frame-X/Prototype/issues) やPR、修正履歴を照合します。
必要に応じて既存Issueを更新し、重複がなければ新規作成します。
Runの失敗箇所、直前の正常なCommitとの差分、外部サービスの状態を確認してください。

修復は原因と影響、承認範囲を確定してから回帰テストとともに別Branchで行います。
最新SHAのCI、Review、承認、保護条件、差分を確認し、競合と未解決の指摘がない場合のみマージします。
mainの該当SHAで修復と再発防止策を検証し、残存リスクを含む最終報告後にIssueをCloseしてください。

## 権限と障害時の対応

タスクの実行時に利用できる権限の範囲で調査・修復します。
ログ原文や認証情報は公開しません。
403や429では権限、利用上限、復旧時刻を確認し、書き込み結果を照合してから再開します。
タスクが停止した場合は、再開後に未確認期間を調べてください。

## 公式資料

- [起動条件とworkflow_runの権限](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- [同時実行の制御](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
- [GITHUB_TOKEN](https://docs.github.com/en/actions/concepts/security/github_token)
- [Run](https://docs.github.com/en/rest/actions/workflow-runs) と [Job](https://docs.github.com/en/rest/actions/workflow-jobs) の取得
- [Issue](https://docs.github.com/en/rest/issues/issues) と [コメント](https://docs.github.com/en/rest/issues/comments) の管理
- [APIの利用制限](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)
