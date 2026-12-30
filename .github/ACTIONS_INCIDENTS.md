# GitHub Actionsの障害監視

Run（Workflowの実行）ごとに失敗したJobとStepを調べ、対応を追跡するIssueを作ります。
第1段階の監視と報告が対象です。既存のCommit日本語化の保守Jobが引き継いだ障害はそちらで管理します。

## 動作と確認方法

`main` の `.github/workflows/` にある9件のWorkflowで、先行Jobが失敗したときに同じRun内の `inspect-incident` が解析します。
9件とも、解析は `Red-Frame-X/Prototype` が公開Repositoryの場合に限ります。下記の読み取り専用3件以外は、さらに `github.ref` が `refs/heads/main` の場合に限ります。
他のWorkflowの完了を契機に独立した監視Runを起動する処理はありません。

- PRを受ける [品質検査](workflows/quality.yml) 、 [AdGuardのVersion日時検査](workflows/check-adguard-version.yml) 、
  [Argos英日モデルの実物検証](workflows/argos-translation-test.yml) は読み取り専用で分類結果を記録します。
  これらのWorkflowはpushや手動実行でもIssueを書き込みません。
- [AdGuard変更履歴の更新](workflows/update-adguard-changelogs.yml) の日次実行（04時07分 JST予定）で、
  `detect-daily-failures` が上記3件の完了したRunとJobの結果をGitHub APIから再確認します。
  この判定ではログを読みません。失敗がある場合だけ、該当するRunと実行回を解析Jobに渡します。
  前回の日次成功開始時刻の10分前からの更新が対象です。
  古い開始日時のRunは実行回自身の更新日時も確認し、実行後のメタデータ更新だけでは再検出しません。
  定期実行は遅延や欠落があり得ます。前回の成功がなければ取得できる履歴を確認します。
- 日次実行を担うWorkflowを含む残り6件は、mainでの失敗時に同じRun内で起票します。
  報告候補がある場合だけ `report-incident` がIssueを照合し、必要に応じて作成・更新します。

[解析Script](../scripts/action_incidents.py) は再実行前の失敗も確認します。
読み取り専用の3件は日次に成功RunでもJobの結果を調べ、正常なJobのログは取得しません。
キャンセルやスキップだけでは報告しません。成果物の破損など、Jobの結果に現れない異常は別途検査が必要です。

## Issueと復旧判断

解析JobはRun、実行回、Job、Step、終了結果、分類、ログ取得状況をレポートにまとめます。
報告JobはIssueの新規作成時と再発コメントに、分類に応じた修正案と再発防止案を記載します。
修正案は検証前の候補です。原因が不明な場合は調査手順を示します。

Workflow、Job、Step、終了結果、分類、正規化したエラーをハッシュ化して照合します。
ログ取得不能時は異なる原因をまとめないようRun単位で扱います。
同時書き込みを直列化し、Bot作成のIssueとコメントで同じ発生の再投稿を防ぎます。
新規には既存の `help wanted` を付け、再発時は追記し、Closedなら再開します。
分類は原因の確定を意味しません。Runの失敗箇所、直前の正常なCommitとの差分、外部サービスの状態を確認してください。

ChatGPTのスケジュールタスク「Prototype 統合監視・レビュー・修復」が毎日21時（JST）に
前回以降のRunと既存Issueを照合し、原因調査・修復・再発防止と未完了作業の引き継ぎを行います。
解析Job自体が起動できない障害も確認対象です。即時検知や即時修復は保証しません。
修復は原因と影響、承認範囲を確定してから回帰テストとともに別Branchで行います。
最新SHAのCI、Review、承認、保護条件、差分を確認し、競合と未解決の指摘がない場合のみマージします。
mainの該当SHAで修復と再発防止策を検証し、残存リスクを含む最終報告後にIssueをCloseしてください。

## 権限と障害時の対応

公開中のRed-Frame-X/Prototypeで標準Runnerと `GITHUB_TOKEN` を使います。追加Secretsや有料AIは使いません。
両Jobはcontentsの読み取り、解析Jobはactionsの読み取り、報告Jobはissuesの書き込みを必要とします。
PRのコードやArtifactは実行しません。ログ原文は公開せず、JobとStepは番号で示します。
解析・報告JobはmainのScriptを使用し、日次の起票にPR側の解析出力を渡しません。

APIとRunner時間を消費します。403や429では権限、利用上限、復旧時刻を確認し、書き込み結果を照合してから再開します。
一覧は各500ページ、報告は1回50件までで、超過時は失敗します。大量の障害はRunごとに調査してください。
同じ実行回で複数のJobの個別ログが空の場合、取得できた16 MiB以下の補完用ZIPをその実行回だけ再利用します。
保留Jobが置換された場合はChatGPTの日次確認で未報告の障害を照合します。監視自体の停止やGitHub全体の障害は外部からも確認してください。

## 公式資料

- [起動条件とworkflow_runの権限](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- [同時実行の制御](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
- [GITHUB_TOKEN](https://docs.github.com/en/actions/concepts/security/github_token)
- [Run](https://docs.github.com/en/rest/actions/workflow-runs) と [Job](https://docs.github.com/en/rest/actions/workflow-jobs) の取得
- [Issue](https://docs.github.com/en/rest/issues/issues) と [コメント](https://docs.github.com/en/rest/issues/comments) の管理
- [APIの利用制限](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)
