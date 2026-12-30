# AdGuard Custom Rules

## 概要

AdGuard向けの個人用フィルタと保守メモです。コンテンツブロック用フィルタとDNSフィルタは処理する層・構文・適用場所が異なります。

> [!IMPORTANT]
> - **目的**：このディレクトリは、個人のAdGuard設定をバックアップし、検証結果を記録するためのものです。
> - **配布範囲**：一般向けのフィルタ配布や導入手順の提供を目的としていません。
> - **文章の作成**：記述の下書きはChatGPTで推敲・整理しています。
> - **正確性**：記述には誤りや古い情報、使用環境によって異なる挙動についての説明が含まれる可能性があります。
> - **仕様の確認**：重要な仕様はAdGuardの公式資料と公開ソースを参照し、実際の使用環境でも再確認します。

## ファイル

| 項目 | 主な内容 | 参照先 |
| --- | --- | --- |
| AdGuard Custom Rules | 広告・不要要素の非表示、ネットワーク通信制御、互換性のための例外などを含む個人用AdGuardフィルタ | [`AdGuard Custom Rules - Red Frame X.txt`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/AdGuard%20Custom%20Rules/AdGuard%20Custom%20Rules%20-%20Red%20Frame%20X.txt) |
| AdGuard DNS Custom Rules | DNSレベルのブロックに使用している個人用AdGuard DNSフィルタ | [`AdGuard DNS Custom Rules - Red Frame X.txt`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/AdGuard%20Custom%20Rules/AdGuard%20DNS%20Custom%20Rules%20-%20Red%20Frame%20X.txt) |
| 変更履歴 | AdGuard Browser Extension / AdGuard for Androidの公式更新情報を追跡するミラー | [`ChangeLog/README.md`](ChangeLog/README.md) / [`ChangeLog/`](ChangeLog/) |

## 自分の環境での登録先メモ

### コンテンツブロックフィルタ

- **登録先**：AdGuardのカスタムフィルタ。

```text
https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/AdGuard%20Custom%20Rules/AdGuard%20Custom%20Rules%20-%20Red%20Frame%20X.txt
```

AdGuard for Androidでの登録先：

**ボトムバーの ⚙ → 「フィルタリング」→「フィルタ」→「カスタムフィルタ」→「＋ カスタムフィルタを追加する」**

AdGuard ブラウザ拡張機能ではカスタムフィルタとして扱います。MV3対応版ではUser Scripts APIなどブラウザ側の制約が関係するため、必要な権限や挙動は使用中バージョンの公式資料と実際のUIで確認します。

#### AdGuard Browser Extension MV3での登録手順

Chrome安定版でAdGuard Browser Extension MV3のカスタムフィルタを登録する手順です。AdGuard Browser Extension 5.2以降ではUser Scripts APIを利用するため、最初にChrome側で権限を有効にします。

1. **拡張機能の管理**：Chromeのアドレスバーに `chrome://extensions/` を入力して開きます。
2. **権限の設定**：「AdGuard 広告ブロッカー」の「詳細」を開き、「ユーザースクリプトを許可する」を有効にします。
3. **フィルタ設定**：AdGuard Browser Extension MV3の「設定」→「フィルタ」→「カスタム」を開きます。
4. **追加操作**：「カスタム」の右上のスイッチを有効にし、「カスタムフィルタを追加する」を選択します。
5. **URLの登録**：上記のコンテンツブロックフィルタのURLを入力して「次へ」を選択し、画面の案内に沿って追加します。
6. **有効化の確認**：「カスタム」の一覧に追加したフィルタが表示され、有効になっていることを確認します。

「ユーザースクリプトを許可する」よう求める通知が出た場合は、手順2の設定を確認します。信頼できる配布元のフィルタのみを登録してください。権限設定の詳細は [User Scripts API](https://adguard.com/kb/ja/adguard-browser-extension/user-scripts-api/) と [AdGuard Browser Extensionの公式バージョン履歴（5.2.77）](https://adguard.com/ja/versions/browser-extension/release.html) を参照してください。

### DNSフィルタ

- **登録先**：AdGuardのカスタムDNSフィルタ。

```text
https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/AdGuard%20Custom%20Rules/AdGuard%20DNS%20Custom%20Rules%20-%20Red%20Frame%20X.txt
```

AdGuard for Androidでの登録先：

**ボトムバーの 🛡️ → 「DNS通信を保護」→「DNSフィルタ」→「＋ DNSフィルターを追加する」**

## ルールを読むときの目印

- **コンテンツブロック**：通信の遮断やページ内の要素非表示に使用します。
- **DNSフィルタ**：名前解決の段階でドメインを照合します。
- **構文の確認**：ページ内の要素やURLのPathを条件にする場合は、コンテンツブロック側の対応構文を確認します。 [AdGuardのフィルタ構文](https://adguard.com/kb/general/ad-filtering/create-own-filters/) / [DNSフィルタのガイド](../Markdown%20Notes/DNS%20Blocklist%20Guide.md)

- **コメント**：`!` から始まる説明やコメントアウトしたルールで設定の背景を確認します。
- **前処理指令**：`!#` から始まる行は通常のコメントと区別します。
- **過去のルール**： [Archive](AdGuard%20Custom%20Rules%20-%20Archive.txt) は過去のルールを確認するための参照資料です。

## 検証時の注意

- **アプリ限定の例外**：`$app=` にAndroidのパッケージ名を指定した許可ルールは、AdGuard for Androidでそのアプリの通信を対象にします。AdGuard Browser Extensionではこの修飾子を利用できません。取り除くと他のアプリやサイトの通信まで許可するおそれがあります。
- **Cookieの変更**：`web.nhk` 向けの `trusted-set-cookie` は、同意状態などを表すCookieを書き込みます。 [AdGuardの信頼済みフィルタの条件](https://adguard.com/kb/general/ad-filtering/create-own-filters/#trusted-filters) が適用されます。配布元と書き込む値を確認し、意図しない場合は信頼済みとして登録しないでください。
- **HTMLとCSSの違い**：`news.web.nhk` 向けの `$$` は、AdGuard for AndroidやFirefox版のAdGuard Browser ExtensionなどでHTML応答から要素を取り除きます。Chromium版の拡張機能では使えません。併記したCSSルールは表示を隠すためのもので、応答本文は変更しません。

- **互換性**：`$app`、高度な整形ルール、Scriptlet、許可ルールなどは製品・Platform・フィルタリングエンジンによって対応状況や副作用が異なります。
- **動作確認**：変更後は誤ブロック、表示崩れ、機能不全がないか使用環境で確認します。

## 編集時の品質確認

- **Version更新**：`AdGuard Custom Rules - Red Frame X.txt`または`AdGuard DNS Custom Rules - Red Frame X.txt`のルールを追加・削除・変更する場合は、変更した各ファイルと同じCommit内で、そのヘッダーの`! Version:`を日本標準時（JST）の現在時刻に合わせ、`YYYYMMDDHHMM`形式で必ず更新します。

- **Version検査**：この要件は [`check_adguard_version_timestamp.py`](../scripts/check_adguard_version_timestamp.py) とGitHub Actionsの [`AdGuardのVersion日時検査`](../.github/workflows/check-adguard-version.yml) で検証します。対象フィルタの内容が変更されたにもかかわらず`! Version:`が同じ場合、またはVersionヘッダーが`YYYYMMDDHHMM`形式の有効な日時でない場合はCIを失敗させ、更新漏れを検出します。

- **品質検査**：Repositoryの品質チェックでは、原本フィルタの破損防止に加えて、重複した有効ルール、末尾空白、改行形式、意図しない大量削除などを検査します。ローカルで確認する場合は次を実行します。

```bash
npm ci
python -m pip install -r requirements-ci.txt
python scripts/check_adguard_filter_integrity.py
python scripts/check_adguard_user_rule_edit.py
npm run lint:adguard
python -m unittest discover -s tests -v
```

### 承認されたルール削除

- **承認対象**：既存ルールの削除や別のセレクターへの置き換えには事前承認が必要です。
- **追加のみ**：従来のルールを保持する場合（例：diamond.jpの内部枠に加えて親コンテナーを隠すルールを追加）は削除承認は不要です。

有効ルールの削除は、ローカル検査だけでなくPRとmainへのpushでも比較元と照合します。比較元を取得できない場合は失敗します。ルールを削除する前に、次の2段階で承認を記録します。

1. **承認の登録**：mainの最新状態で `python scripts/check_adguard_user_rule_edit.py --print-rules-sha256` を実行します。`config/adguard-rule-removal-approvals.json` の `approvals` に、表示された値を `rules_sha256`、削除する有効ルールの完全な文字列を `rules` 配列、削除理由を `reason`、依頼・承認の参照先を `reference` とするオブジェクトを追加します。このPRではルールを削除せず、内容をReviewしてからmainへマージします。
2. **ルールの削除**：承認が収録されたmainから削除用PRを作成します。指定したルールだけを削除し、使用する承認オブジェクトも削除します。フィルターのVersionも更新し、Codex ReviewとCIが完了してからマージします。

CIが参照するのは比較元に収録された承認です。削除用PRで新しく書いた承認は使えません。承認対象のルール群はMetadataや行順を除いてSHA-256で識別するため、Versionの自動更新では失効しませんが、別の有効ルールが追加・変更された場合は承認を取り直します。削除の不足・追加、承認の再利用、従来の大量削除制限を超える変更は許可しません。

`npm run hooks:install` で有効にしたpre-commit Hookは、ステージ済みの内容をHEADと比較し、未承認の削除や承認の消費漏れをCommit前に検出します。未ステージの修正では検査を回避できません。手動でも `python scripts/check_adguard_user_rule_edit.py --staged` で確認できます。GitHub API / Web UIではHookが動かないため、書き込み前に最新mainとの比較検査を行い、反映後のCIも確認してください。

削除後に承認漏れへ気づいても、過去の失敗Runへ後付けの承認は適用されません。履歴は書き換えず、削除対象とユーザーの依頼を確認し、修正後の新しいRunで検証します。失敗を消すための比較範囲縮小や無条件の削除許可は行いません。

ローカルでの個別確認には既存の `--allow-rule-removal RULE` も使えますが、その指定はCIへの承認登録にはなりません。今回の仕組みは標準のAdGuard Custom Rulesが対象で、DNSフィルターの削除承認には使用しません。

## 変更履歴追跡とコンバータ更新

- **取得・生成**： [`update_adguard_changelogs.py`](../scripts/update_adguard_changelogs.py) は、AdGuard Browser Extensionの公式変更履歴とAdGuard for Androidの公式GitHub Releasesを毎日取得し、 [`ChangeLog/`](ChangeLog/) へ英語原文のミラーを生成します。Metadataと互換性レビュー候補は`upstream/adguard/`へ生成します。

- **認証情報の保護**：取得処理では、`GITHUB_TOKEN`が設定されている場合も、認証情報を付与するのは`https://api.github.com`への直接のリクエストだけです。Raw URLや外部サイトには付与せず、同一ホストを含むリダイレクト先にも転送しません。認証が必要な取得先を指定する場合は、リダイレクトを経由しないGitHub API URLを使用します。

- **仕様確認・更新**：変更履歴は人が更新内容を確認するための資料であり、フィルタ構文の実行可能な仕様そのものではありません。このため、変更履歴の文章だけからコンバータコードを自己変更する処理は行いません。新しい構文や挙動は、AdGuard公式のフィルタリングルール仕様、公開ソース、上流Issuesなどで確認し、回帰テストを追加してから [`adguard-converter-capabilities.json`](../config/adguard-converter-capabilities.json) を更新します。

## 関連情報

- **Repositoryの概要**： [RepositoryのルートREADME](../README.md)
- **更新内容**： [AdGuardの変更履歴](ChangeLog/README.md)
- **初期設定**： [AdGuard for Androidのインストール & 初期設定ガイド（GIGAZINE）](https://gigazine.net/news/20261102-adguard-adblocking/#android-install)
- **参考フィルタ**： [Yuki2718/adblock2](https://github.com/Yuki2718/adblock2) （Yuki2718氏による AdGuard・uBlock Origin 向けの個人用フィルタ・ルール集）

## 公式資料

- **ルールの記法**： [AdGuardフィルタリングルール構文](https://adguard.com/kb/ja/general/ad-filtering/create-own-filters/)
- **Androidの設定**： [AdGuard for Android：設定](https://adguard.com/kb/ja/adguard-for-android/features/settings/)
- **DNS保護**： [AdGuard for Android：DNS通信を保護](https://adguard.com/kb/ja/adguard-for-android/features/protection/dns-protection/)
- **拡張機能の概要**： [AdGuard ブラウザ拡張機能](https://adguard.com/kb/ja/adguard-browser-extension/)
- **MV3の仕様**： [AdGuard Browser Extension MV3](https://adguard.com/kb/ja/adguard-browser-extension/mv3-version/)
- **拡張機能のリリース情報**： [AdGuard ブラウザ拡張機能のリリース](https://adguard.com/ja/versions/browser-extension/release.html)
- **拡張機能の変更履歴**： [AdGuardブラウザー拡張機能の変更履歴](https://github.com/AdguardTeam/AdguardBrowserExtension/blob/master/CHANGELOG.md)
- **Androidのリリース情報**： [AdGuard for Androidのリリース](https://github.com/AdguardTeam/AdguardForAndroid/releases)
