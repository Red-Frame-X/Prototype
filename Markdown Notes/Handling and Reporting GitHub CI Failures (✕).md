# GitHubのCI失敗（✕）への対応と報告

GitHubのステータスチェック失敗を確認・報告するためのメモです。自分のRepository運用で同種のエラーが再発したときに比較できるよう、確認順序と報告時に残す情報を整理しています。

| Metadata | 情報 |
| :--- | :--- |
| **ホームページ** | [Red-Frame-X/Prototype](https://github.com/Red-Frame-X/Prototype) |
| **ライセンス** | CC0-1.0 |
| **Version** | 202612310529 |

ライセンス、第三者コンテンツの扱いおよび無保証については [`LICENSES.md`](../LICENSES.md) を参照してください。

## ステータスチェックと署名検証

GitHubでは、Pull RequestやCommitにChecks APIまたはCommit Status APIから状態が報告されます。Checks APIには `failure`、`timed_out`、`cancelled`、`action_required` などの結論があり、Commit Status APIには `error` と `failure` があります。

`Verified` / `Unverified` はCommit署名の検証状態であり、CIのステータスチェックとは別の仕組みです。署名を必須とするRepositoryルールによってマージ可否に影響する場合はありますが、`Unverified` 自体をCI失敗とみなすのは不正確です。

## 失敗時の確認手順

1. 対象CommitまたはPull Requestで失敗したチェックを開きます。
2. GitHub Actionsの場合は該当Workflow RunとJobのログを確認します。
3. 最初に失敗したStep、終了コード、エラーメッセージを確認します。
4. コード・テスト・依存関係・Workflow設定・権限・Secretなど、ログが示す原因を切り分けます。
5. 修正後に新しいCommitまたは再実行で検証します。

CI失敗の原因を「コードの不具合」と「Workflowの構成不備」の2種類だけに限定することはできません。外部サービス障害、runner環境、依存関係、権限、Secretなども原因になり得るため、以前の版にあった二分類は統合しました。

同じPull Requestでも、失敗したRunの対象Commitと最新Commitが異なることがあります。調べるときは、Runに表示されるCommit SHAとPull RequestのChecksを照合します。過去の失敗ログは原因の記録に使い、修正が効いたかは修正後のCommitに対するチェックで確かめます。 [GitHub Docsのステータスチェック](https://docs.github.com/en/pull-requests/reference/status-checks)

## Issues / Pull Requestsで報告する場合

最低限、次の情報を添えると原因を追いやすくなります。

- 対象CommitSHAまたはPR番号
- 失敗したWorkflow / Job / Step名
- Workflow Runへのリンク
- エラーログの該当部分（貼り付ける前にトークンや認証情報などの機密情報が含まれていないか確認し、該当箇所を伏せます。 [GitHub Actionsの自動マスキング](https://docs.github.com/en/actions/reference/security/secure-use) ではすべての機密情報を隠せるとは限りません）
- 再現条件または再実行結果
- 原因を推測する場合は、確認済みの事実と分けて記載

自分のPull Requestで発生した失敗は、まずそのPull Requestの文脈で共有します。既存のmain Branchや共通Workflow自体の問題と確認できた場合は、RepositoryのCONTRIBUTINGやIssuesテンプレートに従って報告します。

## 公式ドキュメント

- [ステータスチェックについて](https://docs.github.com/en/pull-requests/reference/status-checks)
- [Commit状態を扱うREST API](https://docs.github.com/en/rest/commits/statuses)
- [チェック実行を扱うREST API](https://docs.github.com/en/rest/checks/runs)
- [Commit署名の検証について](https://docs.github.com/en/authentication/managing-commit-signature-verification/about-commit-signature-verification)
