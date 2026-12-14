# GitHub Actionsの障害監視

Run（Workflowの実行）ごとに失敗したJobとStepを調べ、対応を追跡するIssueを作ります。
第1段階の監視と報告が対象です。既存のCommit日本語化の保守Jobが引き継いだ障害はそちらで管理します。

## 動作と確認方法

[監視Workflow](workflows/incidents.yml) は既存9件の完了時に異常終了を確認します。
workflow_run は終了結果で起動を絞れないため、即時検知を維持すると正常終了時も監視Runが作られます。
日次とRun ID未指定の照合では、workflow_run による監視自身の skipped の回だけJob一覧の取得を省きます。
毎日06時23分（JST）には新しいWorkflowと監視自身を含むRun一覧を読み、前回の日次成功開始時刻の10分前からの更新を再確認します。
初回は最初の監視Runの作成時刻から確認します。定期実行は遅延や欠落があり得ます。
新しいWorkflowを即時監視するには、その名前を `workflows` に追加します。

1. Actionsで「GitHub Actionsの障害監視」のRun workflowを開き、mainを選びます。
2. 過去の障害ならRun URL末尾の数値を `run_id` に指定します。空欄なら日次と同じ範囲です。
3. 最初は `dry_run` を有効にし、inspectの件数とreportの照合結果を確認します。候補が0件ならreportはスキップします。
4. 手動で報告するときは既存Issueと修正履歴を確認してからチェックを外します。自動実行は書き込みを伴います。
5. 停止と再開にはこのWorkflowのDisable workflowとEnable workflowを使います。停止中の取りこぼしは再開後に確認してください。

[監視Script](../scripts/action_incidents.py) は再実行前の失敗も確認します。
成功Runは日次にJobの結果を調べ、正常なJobのログは取得しません。
キャンセルやスキップだけでは報告しません。成果物の破損など、Jobの結果に現れない異常は別途検査が必要です。

## Issueと復旧判断

Workflow、Job、Step、終了結果、分類、正規化したエラーをハッシュ化して照合します。
ログ取得不能時は異なる原因をまとめないようRun単位で扱います。
同時書き込みを直列化し、Bot作成のIssueとコメントで同じ発生の再投稿を防ぎます。
新規には既存の `help wanted` を付け、再発時は追記し、Closedなら再開します。
分類は原因の確定を意味しません。Runの失敗箇所、直前の正常なCommitとの差分、外部サービスの状態を確認してください。

自動修復、修正PR作成、自動マージ、自動Closeは未実装です。
修復は原因と影響、承認範囲を確定してから回帰テストとともに別Branchで行います。
最新SHAのCI、Review、承認、保護条件、差分を確認し、競合と未解決の指摘がない場合のみマージします。
mainの該当SHAで修復と再発防止策を検証し、残存リスクを含む最終報告後にIssueをCloseしてください。

## 権限と障害時の対応

公開中のRed-Frame-X/Prototypeで標準Runnerと `GITHUB_TOKEN` を使います。追加Secretsや有料AIは使いません。
両Jobはcontentsの読み取り、inspectはactionsの読み取り、reportはissuesの書き込みを必要とします。
PRのコードやArtifactは実行しません。ログ原文は公開せず、JobとStepは番号で示します。
Dry runでもreportのTokenには書き込み権限があります。

APIとRunner時間を消費します。403や429では権限、利用上限、復旧時刻を確認し、書き込み結果を照合してから再開します。
一覧は各500ページ、報告は1回50件までで、超過時は失敗します。大量の障害はRunごとに調査してください。
同じ実行回で複数のJobの個別ログが空の場合、取得できた16 MiB以下の補完用ZIPをその実行回だけ再利用します。
保留Jobが置換された場合は日次で補完します。監視自体の停止やGitHub全体の障害は外部からも確認してください。

## 公式資料

- [起動条件とworkflow_runの権限](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- [同時実行の制御](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
- [GITHUB_TOKEN](https://docs.github.com/en/actions/concepts/security/github_token)
- [Run](https://docs.github.com/en/rest/actions/workflow-runs) と [Job](https://docs.github.com/en/rest/actions/workflow-jobs) の取得
- [Issue](https://docs.github.com/en/rest/issues/issues) と [コメント](https://docs.github.com/en/rest/issues/comments) の管理
- [APIの利用制限](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)
