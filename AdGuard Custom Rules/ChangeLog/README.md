# AdGuardの変更履歴

## 概要

このディレクトリには、AdGuardの更新内容を確認するための変更履歴ミラーを保存しています。

変更履歴では、バージョンごとの新機能、変更点、修正内容、フィルタリングエンジンや関連コンポーネントの更新などを確認できます。ここに保存されているファイルは、AdGuard公式の一次情報を参照しやすくするために自動取得・生成されています。

## 変更履歴一覧

| 変更履歴 | 対象 | 説明 |
| --- | --- | --- |
| [`adguard-browser-extension-CHANGELOG.source.md`](adguard-browser-extension-CHANGELOG.source.md) | AdGuard Browser Extension | AdGuard Browser Extension公式Repositoryの`CHANGELOG.md`をミラーしたファイルです。バージョンごとの変更点・修正内容・関連コンポーネント更新などを確認できます。 |
| [`adguard-for-android-CHANGELOG.source.md`](adguard-for-android-CHANGELOG.source.md) | AdGuard for Android | AdGuard for Android公式GitHub Releasesから生成した変更履歴ミラーです。リリースごとの公開日時、公式リリースへのリンク、新機能・改善・修正内容などを確認できます。 |

## 更新について

変更履歴は [`scripts/update_adguard_changelogs.py`](../../scripts/update_adguard_changelogs.py) で取得・生成し、GitHub Actionsの [`AdGuard変更履歴の更新`](../../.github/workflows/update-adguard-changelogs.yml) で更新しています。

現在のWorkflowでは、主に次の場合に更新処理を実行します。

- **定期実行**：毎日 04:07 JST（GitHub Actionsのcronでは `7 19 * * *`）
- **変更時の実行**：関連する更新Script、テスト、依存関係、Workflow自体が `main` にpushされた場合
- **手動実行**：GitHub Actionsから手動実行した場合

更新処理では、公式情報を取得したあとにテストを実行し、対象ファイルに実際の変更がある場合だけCommit・pushします。

[更新Script](../../scripts/update_adguard_changelogs.py) は、Gitに保存する前の各製品の変更履歴のバイト列、区切りのNUL 1バイト、GitHub Releases APIの `/releases/latest` のレスポンス本文をこの順に連結し、 [Metadata](../../upstream/adguard/metadata.json) の `sha256` を計算します。配布ファイルのダウンロード数だけが変わっても値が変わるため、変更履歴の更新有無は本文の差分で確認してください。

Androidのリリース本文に含まれるCRLFは、Gitへの登録時に [改行設定](../../.gitattributes) に従ってLFに正規化されます。この場合、同じAPI応答を使っても、Repositoryに保存された変更履歴から計算した値は生成時の `sha256` と一致しません。`sha256` が前回と同じ場合は `checked_at` も前回の値を引き継ぐため、直近の実行日時はGitHub Actionsの履歴で確認してください。

取得・生成対象は次のとおりです。

- **AdGuard Browser Extension**：公式Repositoryの`CHANGELOG.md`
- **AdGuard for Android**：公式GitHub Releasesの一覧の先頭1ページ（最大100件）。プレリリースも含むため、最新安定版の情報は一覧の先頭で判断せず、別途 `/releases/latest` から取得します。
- **付随するMetadataと互換性レビュー候補**：`upstream/adguard/`

> [!NOTE]
> ここに保存する変更履歴は、人が更新内容を確認するための資料です。フィルタ構文や機能対応を保証する実行可能な仕様そのものではありません。新しい構文や挙動を判断する場合は、AdGuard公式ドキュメント、公開ソースコード、関連する課題なども確認してください。

更新後にルールが効かなくなったときは、インストール中の製品とVersionを控え、対応する変更履歴で更新前後の版を探します。変更履歴で処理の変更が見つかったら、対象ルールと期待した結果を記録し、同じ条件で再現するか確かめます。

## 関連情報

- **フィルタの説明**： [AdGuard Custom Rulesの案内](../README.md)
- **Repositoryの概要**： [RepositoryのルートREADME](../../README.md)
- **取得・生成処理**： [更新Script](../../scripts/update_adguard_changelogs.py)
- **自動更新**： [AdGuard変更履歴の更新Workflow](../../.github/workflows/update-adguard-changelogs.yml)

## 公式情報

- **変更履歴**： [AdGuardブラウザー拡張機能の変更履歴](https://github.com/AdguardTeam/AdguardBrowserExtension/blob/master/CHANGELOG.md)
- **拡張機能のリリース情報**： [AdGuardブラウザー拡張機能のリリース](https://github.com/AdguardTeam/AdguardBrowserExtension/releases)
- **Androidのリリース情報**： [AdGuard for Androidのリリース](https://github.com/AdguardTeam/AdguardForAndroid/releases)
- **ルールの記法**： [AdGuardフィルタリングルール構文](https://adguard.com/kb/ja/general/ad-filtering/create-own-filters/)
- **拡張機能の概要**： [AdGuard ブラウザ拡張機能](https://adguard.com/kb/ja/adguard-browser-extension/)
- **Android版の概要**： [AdGuard for Android](https://adguard.com/kb/ja/adguard-for-android/)
