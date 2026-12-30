# GitHub GistでフィルターとUserScriptを配布する方法

GitHub Gistを利用して、コンテンツブロックフィルタやUserScriptを配布・更新する際の手順と、推奨Metadataをまとめたメモです。

| Metadata | 情報 |
| :--- | :--- |
| **ホームページ** | [Red-Frame-X/Prototype](https://github.com/Red-Frame-X/Prototype) |
| **ライセンス** | CC0-1.0 |
| **Version** | 202612310835 |

ライセンス、第三者コンテンツの扱いおよび無保証については [`LICENSES.md`](../LICENSES.md) を参照してください。

## GistとRepositoryの使い分け

Gistは少数のコード・テキストファイルを公開・共有する用途に向いており、各Gist自体がGit Repositoryとして履歴を持ちます。一方、通常のGitHub RepositoryはIssues、Pull Requests、GitHub Actionsなどを組み合わせた継続的な開発・保守に向いています。

フィルタやUserScriptを長期運用し、lint・テスト・Issues管理まで行う場合は通常のRepositoryの方が管理機能を利用しやすくなります。

GistのSecret設定は、一覧や検索から見つかりにくくするための設定です。URLを知っている人は閲覧できます。設定のバックアップを公開する前に、認証情報や個人用の設定値が含まれていないか確認します。 [GitHub DocsのGist公開範囲](https://docs.github.com/en/get-started/writing-on-github/editing-and-sharing-content-with-gists/creating-gists#about-gists)

## Raw URLを使う

1. Gistで対象ファイルの **Raw** を開きます。
2. 表示されたRaw URLを配布先で利用します。
3. 特定のrevisionを固定したい場合は、そのrevisionを指すURLを使用します。
4. 最新版を追従させる用途では、実際に利用するURLが更新後の内容を返すことを確認します。

以前の版では「URLからCommitハッシュを削除すれば常にHEADを参照する」「Raw URLは数分間キャッシュされる」と具体的に断定していました。GitHub公式ドキュメントでこれらの配信挙動を安定した契約仕様として確認できなかったため、その断定は削除しました。

## AdGuardで利用する場合

AdGuard Browser Extensionは、URLまたはローカルファイルからカスタムフィルタを追加できます。Gistで配布する場合は、AdGuardから取得できるRaw URLを指定します。手元のファイルを追加するときは、そのファイルを指定します。

フィルタの更新間隔やMetadataの解釈はGitHub GistではなくAdGuard側の仕様です。`! Version:` だけを更新検知の仕組みとみなさず、利用するAdGuard製品の公式仕様を確認してください。

### コンテンツブロックフィルタ用Metadataのテンプレート

AdGuardの公開フィルタとFilters Registryでは、フィルタ名、説明、ホームページ、更新間隔、バージョンなどのMetadataが管理されています。自作フィルタをURL配布する場合も、利用者が内容・配布元・更新頻度を判断できるよう、先頭にMetadataをまとめておくと管理しやすくなります。

以下のテンプレートには、フィルタ名、配布元、Version、更新間隔などを記入できます。

```adblock
! Title: Example Filter
! Description: Short description of this filter.
! Homepage: https://example.com/
! License: CC0-1.0
! Version: 1.0.0
! TimeUpdated: 2026-08-24T00:00:00+09:00
! Expires: 1 day

! Filtering rules start below.
```

各項目の位置付けは次のとおりです。

| 項目 | 位置付け | 用途 |
| :--- | :--- | :--- |
| `! Title:` | 推奨 | フィルタ名を明示する |
| `! Description:` | 推奨 | 対象・目的を簡潔に説明する |
| `! Homepage:` | 推奨 | 配布元、README、Repositoryなどを示す |
| `! License:` | 推奨 | 再配布・改変条件を明示する |
| `! Version:` | 推奨 | 配布物の版を識別する |
| `! TimeUpdated:` | 任意 | 最終更新日時を明示する |
| `! Expires:` | 推奨 | フィルタ側が希望する更新間隔を示す |

`! Expires:` は更新間隔のMetadataとしてAdGuardのフィルタ基盤でも使用されていますが、実際の再取得タイミングは利用するAdGuard製品や設定にも依存します。`! Version:` や `! TimeUpdated:` も、単独で「この値を変えれば必ず更新される」という意味ではありません。

第三者フィルタとの互換性も考える場合は、独自Metadataを増やしすぎず、名称、説明、配布元、ライセンス、版、更新間隔などの基本情報に絞る方が扱いやすくなります。

## UserScriptで利用する場合

TampermonkeyなどのUserScriptマネージャーでGistを利用する場合、インストール・自動更新の条件は各マネージャーの仕様に従います。`@version`、`@updateURL`、`@downloadURL`などの扱いも、利用するマネージャーの公式ドキュメントを確認してください。

### UserScript用Metadataのテンプレート

TampermonkeyとViolentmonkeyはいずれも、UserScriptの先頭に `// ==UserScript==` から `// ==/UserScript==` までのMetadataブロックを置く形式を採用しています。

汎用的な最小テンプレートは次のとおりです。

```javascript
// ==UserScript==
// @name         Example UserScript
// @namespace    https://example.com/userscripts
// @version      1.0.0
// @description  Short description of this userscript.
// @author       Your Name
// @homepageURL  https://example.com/
// @supportURL   https://example.com/issues
// @match        https://example.com/*
// @grant        none
// ==/UserScript==
```

Gistなどから自動更新させる場合は、必要に応じて次の項目を追加します。

```javascript
// @updateURL    https://example.com/script.meta.js
// @downloadURL  https://example.com/script.user.js
```

主な項目の考え方は次のとおりです。

| 項目 | 位置付け | 用途 |
| :--- | :--- | :--- |
| `@name` | 必須相当 | UserScript名。各UserScriptマネージャーで識別・表示に使われる |
| `@namespace` | 強く推奨 | `@name` と組み合わせてUserScriptを識別する。Violentmonkeyはこの組み合わせを一意識別子として説明している |
| `@version` | 自動更新する場合は必須 | 更新版の比較に使われる。更新のたびに増加させる |
| `@description` | 推奨 | UserScriptの目的を説明する |
| `@author` | 任意 | 作者を示す |
| `@homepageURL` | 推奨 | Repositoryや説明ページを示す |
| `@supportURL` | 任意 | GitHub Issuesなど問い合わせ先を示す |
| `@match` | 強く推奨 | 実行対象URLを必要な範囲に限定する |
| `@grant` | 明示推奨 | 使用するGM APIなどの権限を列挙する。不要なら `none` を明示する |
| `@updateURL` | 任意 | 更新確認に使うURLを指定する |
| `@downloadURL` | 任意 | 更新版UserScriptの取得URLを指定する |

[Violentmonkey v2.50.0のURL選択処理](https://github.com/violentmonkey/violentmonkey/blob/f3f4e7f50e92f84e83076046171e042ecce6c4ff/src/common/script.js#L94-L106) では、ダウンロード先の候補を利用者の設定、`@downloadURL`、最後のインストール元URLの順で選びます。 [通常の更新確認](https://github.com/violentmonkey/violentmonkey/blob/f3f4e7f50e92f84e83076046171e042ecce6c4ff/src/background/utils/update.js#L129-L155) では、利用者の更新確認先と `@updateURL` がどちらも未指定の場合、選択したダウンロード先を使います。Gistの特定のrevisionに固定したURLから導入した場合は、更新確認先もその版に固定されていないか確認してください。

実行範囲は必要以上に広げず、`@match https://*/*` や全サイト相当の指定は、その必要性が明確な場合だけ使用します。また、GM APIを使う場合は必要な権限だけを `@grant` に列挙します。

`@version` はTampermonkeyでは更新判定に利用され、Violentmonkeyでも未指定の場合は自動更新されないと明記されています。そのため、継続配布するUserScriptでは版番号を必ず管理するのが適切です。

## 参照

- [GitHub Docs - Gistの作成](https://docs.github.com/en/get-started/writing-on-github/editing-and-sharing-content-with-gists/creating-gists)
- [GitHub Docs - Gistのフォークとクローン](https://docs.github.com/en/get-started/writing-on-github/editing-and-sharing-content-with-gists/forking-and-cloning-gists)
- [AdGuardブラウザ拡張機能 - フィルタ](https://adguard.com/kb/adguard-browser-extension/features/filters/)
- [AdGuard - 独自の広告フィルタの作成方法](https://adguard.com/kb/general/ad-filtering/create-own-filters/)
- [AdGuardフィルタレジストリ](https://github.com/AdguardTeam/FiltersRegistry)
- [Tampermonkeyのドキュメント - UserScriptヘッダー](https://www.tampermonkey.net/documentation.php)
- [Violentmonkey - Metadataブロック](https://violentmonkey.github.io/api/metadata-block/)
