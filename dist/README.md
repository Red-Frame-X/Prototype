# uB-filter-by-kdroidwin (AdGuard Optimized)

## 概要

[uB-filter-by-kdroidwin](https://github.com/Kdroidwin/uB-filter-by-kdroidwin) は、詐欺サイト・偽サイト・悪質なアフィリエイトサイトへのアクセス防止を主な目的とし、上流でも uBlock Origin と AdGuard 向けに `uBlockorigin.txt` を配布しています。

この非公式版は、上流の目的を保ちながら個人のAdGuard環境で検証するための自動生成フィルタです。構文変換・コメントアウト・正規表現の分割は、このRepository独自の処理です。

> [!IMPORTANT]
> - **目的**：個人の学習・検証のためのものであり、一般向けの推奨構成や動作保証を提供するものではありません。
> - **対象環境**：主にAdGuard Browser Extension MV3を対象としており、AdGuard for Androidでの完全な互換性は保証していません。
> - **動作確認**：誤ブロックやサイトの表示・動作不良が発生する可能性があるため、利用環境での確認が必要です。
> - **配布元と保証範囲**：上流プロジェクトおよびAdGuardの公式配布物ではなく、内容の正確性・完全性・最新性も保証していません。

## ファイル

| 項目 | 主な内容 | 参照先 |
| --- | --- | --- |
| 生成フィルタ | 上流フィルタをAdGuard向けに変換した自動生成物 | [`uB-filter-by-kdroidwin (AdGuard Optimized).txt`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/dist/uB-filter-by-kdroidwin%20%28AdGuard%20Optimized%29.txt) |
| 変換Script | 上流ルールを解析・変換して生成物を作成する処理 | [`scripts/convert.py`](../scripts/convert.py) |
| 変換能力定義 | 変換処理で扱う機能・互換性情報 | [`config/adguard-converter-capabilities.json`](../config/adguard-converter-capabilities.json) |

## 自分の環境での登録先メモ

自分の検証環境では、必要な場合にAdGuardのカスタムフィルタとして次のRaw URLを登録しています。

```text
https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/dist/uB-filter-by-kdroidwin%20%28AdGuard%20Optimized%29.txt
```

### AdGuard Browser Extension MV3

- **登録先**：AdGuard アイコン → ⚙ → フィルタ → カスタムフィルタ → カスタムフィルタを追加する
- **権限**：v5.2以降ではカスタムフィルタにUser Scripts APIが使用されます。登録後は使用中VersionのUIと公式資料で権限・APIの状態を確認します。 [User Scripts API](https://adguard.com/kb/ja/adguard-browser-extension/user-scripts-api/) を参照します。
- **登録手順**：Chrome安定版での権限設定とカスタムフィルタの追加方法は、 [AdGuard Browser Extension MV3での登録手順](https://github.com/Red-Frame-X/Prototype/blob/main/AdGuard%20Custom%20Rules/README.md#adguard-browser-extension-mv3%E3%81%A7%E3%81%AE%E7%99%BB%E9%8C%B2%E6%89%8B%E9%A0%86) を参照してください。

### AdGuard for Android

- **登録先**：ボトムバーの ⚙ → フィルタリング → フィルタ → カスタムフィルタ → ＋ カスタムフィルタを追加する
- **HTTPSフィルタリング**：HTTPS通信のパスやクエリーまで判定するには、対象アプリでHTTPSフィルタリングを有効にする必要があります。アプリがユーザー証明書を信頼しない場合などは、通信内容を検査できません。仕組みはAdGuard公式の [HTTPSフィルタリングの解説](https://adguard.com/kb/general/https-filtering/what-is-https-filtering/) を参照してください。

- **互換性**：CoreLibs固有機能の保持やAndroid向けの完全な最適化は前提としていません。

### 変換結果の確認

変換を調べるときは、上流のルールを入力、 `config/adguard-converter-capabilities.json` を変換時の判断材料、生成フィルタを出力として読み比べます。定期実行と変更の反映は [同期Workflow](../.github/workflows/sync.yml) 、変換条件の回帰テストは [`tests/test_convert.py`](../tests/test_convert.py) で確認できます。

## 変換方針と検証メモ

- **変換対象**：AdGuard Browser Extension MV3で安全に対応付けられない一部の正規表現や未検証のScriptletは、有効ルールから除外し、理由と原文をコメントに残します。共通の生成物を使うため、AdGuard for Androidでもこれらは適用されません。
- **互換性**：uBlock OriginとAdGuardの構文・対応機能は同一ではないため、上流版とブロック結果が完全には一致しません。
- **変換の制約**：変換できることと、元ルールの意味を完全に維持できることは同義ではありません。意味を安全に維持できないと判定したものは保守的に除外します。MV3では、AdGuardによるネットワークルールの変換後も、Chromeの [Declarative Net Request API](https://developer.chrome.com/docs/extensions/reference/api/declarativeNetRequest) のルール数や正規表現の制限を受けます。AGLintの合格だけでは実際の適用を確認できません。
- **誤ブロック**：誤ブロックを疑う場合は、この生成フィルタを一時的に無効化して自分の環境で原因を切り分けます。
- **要素非表示**：要素非表示ルールでは最初の区切りで通常ルールと例外を判別します。セレクターの属性値に含まれる `##` や `##+js(` は文字列として保持します。拡張CSSの例外には [AdGuardの仕様](https://adguard.com/kb/general/ad-filtering/create-own-filters/) に従い `#@?#` を使います。
- **URL・正規表現**：`/ads/banner.js$3p` のようなURLパターンではパスを保ち、修飾子だけを変換します。正規表現の末尾に修飾子が続く場合、終端の `/$` より前にあるパス区切りの `/` は `\/` に変換します。パスの途中に余分な `$` が入るのを防ぎます。`$removeparam=/^id$/` の末尾アンカーは修飾子の区切りとして扱いません。
- **8進エスケープと後方参照**：文字クラス外の `\123` は、 [uBlock Originが使うJavaScriptの正規表現](https://github.com/gorhill/uBlock/blob/f123c705ad5d4434d61d70aaa77785b89063ddcc/src/js/static-net-filtering.js#L1235-L1243) では、キャプチャがなければ文字 `S`、123個あれば123番目の後方参照になります。 [RE2](https://github.com/google/re2/blob/f8d59480c652c6ced3de7de5a54f43769c6feb1a/doc/syntax.txt#L110) ではどちらも文字 `S` です。変換Scriptはキャプチャ数を区別せず、`/a\123/` のように両者で意味が一致するルールもコメントアウトします。
- **構文検査**：正規表現の構文検査対策として`$document`を自動追加しません。AGLint 3.0.2が正規表現内の終端アンカーを修飾子と誤認する場合だけ、該当行の`invalid-modifiers`診断をコメントで抑制します。その他の検査は維持します。

## ページ全体に影響する例外ルール

- **例外の保持**： [Issue #584](https://github.com/Red-Frame-X/Prototype/issues/584) で確認した次の4件は、ページの誤ブロックを避けるため、上流の指定をそのまま保持しています。

```text
@@://pyrofork.*.top^$doc
@@||esta.cbp.dhs.gov$document
@@||smbc-card.com^$document
@@||www.mcafee.com/blogs^$document
```

- **製品間の違い**： [uBlock Origin](https://github.com/gorhill/uBlock/wiki/Static-filter-syntax#not-supported) では、これらの例外はページへの移動を妨げる strict blocking を解除します。 [AdGuard](https://adguard.com/kb/general/ad-filtering/create-own-filters/#document-modifier) では、一致するページ全体のフィルタリングが解除され、第三者のScriptなども許可される場合があります。

- **確認方法**：上の4件はIssueで確認した例です。対象は上流の更新で変わるため、生成フィルタで `@@` から始まり `$doc` または `$document` を含む行を確認してください。例外を見直す際は、ページを開けるかどうかと、ページ内の第三者リクエストがブロックされるかどうかを分けて確認します。

## 更新記録

- **更新条件**：GitHub Actionsで上流フィルタを定期的に確認します。変換Scriptは、有効ルールの並び、固定Metadata、コメントアウトしたルール（`! [`）とAGLint指令（`! aglint-`）を、有効行と注釈の相対位置も含めて既存の生成物と比較します。これらが同じなら、その他のコメントだけが変わっても更新しません。生成物のMetadataでは、購読側に示す更新間隔を12時間としています。

- **取得失敗・保護処理**：取得結果がHTML文書で始まる場合やNULを含む場合、有効ルールがない場合は、次の取得先を試します。全取得先で失敗した場合、未評価の `!#` 指令を検出した場合、変換後の有効ルールが空になるか規定数以上減る場合は、既存の生成物を保持します。新しいファイルは一時ディレクトリへの書き込みが完了してから置き換えます。

- **CI・不具合確認**：Workflowは回帰Testを実行してから変換し、差分がある生成物はAGLintに合格した場合にCommitします。失敗した場合は、Runのログで、上流の取得、ルール数の比較、AGLintのどこで止まったかを調べます。

- **購読側の更新**：AdGuard Browser Extension MV3では、v5.4.1系でMV3のカスタムフィルタを拡張機能本体とは独立して更新する機能が追加されています。実際の取得時刻は通信状況、配布元の応答、AdGuard側の更新処理などにより前後するため、保存している説明だけで更新状態を判断しません。

## 原典・ライセンス

- **原典**： [Kdroidwin/uB-filter-by-kdroidwin](https://github.com/Kdroidwin/uB-filter-by-kdroidwin)
- **セキュリティポリシー**： [上流プロジェクトへの報告方法](https://github.com/Kdroidwin/uB-filter-by-kdroidwin?tab=security-ov-file)
- **ライセンス**： [GNU General Public License v3.0](https://www.gnu.org/licenses/gpl-3.0.html)

第三者由来ファイルのライセンスと、このRepository内の独自部分の扱いは [`LICENSES.md`](../LICENSES.md) に記録しています。

## 関連情報

- **Repositoryの概要**： [RepositoryのルートREADME](../README.md)

## 参照している公式資料

- **MV3の仕様**： [AdGuard Browser Extension MV3](https://adguard.com/kb/ja/adguard-browser-extension/mv3-version/)
- **ルールの記法**： [AdGuardフィルタリングルール構文](https://adguard.com/kb/ja/general/ad-filtering/create-own-filters/)
- **更新内容**： [AdGuardブラウザ拡張機能のリリース](https://github.com/AdguardTeam/AdguardBrowserExtension/releases)
