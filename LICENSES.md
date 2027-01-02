# License

このRepositoryでは、ファイルの由来に応じて異なるライセンスが適用されます。

| 対象 | License |
| --- | --- |
| Red Frame Xが作成した文書、フィルタ、スクリプトおよびコード | [CC0 1.0 Universal](LICENSE) |
| 第三者の作品を基にしたファイル | 各ファイルのライセンス表示と原作品の条件 |

ファイルまたはディレクトリに個別のライセンス表示がある場合は、その表示が上表より優先されます。引用、第三者による文章・画像、製品名、公式説明およびリンク先のコンテンツは、CC0の対象ではありません。

## CC0-1.0の適用範囲

AdGuard Custom RulesとそのArchive、NG Word Regex for ChMate、CC0-1.0と表示されたUserScriptやMarkdown Notesでは、Red Frame Xの独自作成部分にCC0-1.0を適用します。ファイル内に第三者のルールやコード例を転載している場合は、その部分の出典と利用条件も確認してください。

## GPL-3.0の派生物

次のファイルには、GPL-3.0で公開されている第三者の作品を基にした内容が含まれます。原作品の著作権表示とライセンス条件を維持し、GNU General Public License v3.0に従います。

- [`AdGuard DNS Custom Rules - Red Frame X.txt`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/AdGuard%20Custom%20Rules/AdGuard%20DNS%20Custom%20Rules%20-%20Red%20Frame%20X.txt)
- [`dist/uB-filter-by-kdroidwin (AdGuard Optimized).txt`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/dist/uB-filter-by-kdroidwin%20%28AdGuard%20Optimized%29.txt)
- [`scripts/convert.py`](scripts/convert.py)
- [`Markdown Notes/Content Blocking FAQ 2026.md`](Markdown%20Notes/Content%20Blocking%20FAQ%202026.md)

### 原典と再配布時の注意事項

- **AdGuard DNS Custom RulesとFAQの参照元**： [Yuki2718/adblock2 のライセンス](https://github.com/Yuki2718/adblock2/blob/main/LICENSE.md) 。DNSルールは `dns-unbreak` を、FAQは同プロジェクトのWikiを参照しています。
- **変換元と生成物**： [Kdroidwin/uB-filter-by-kdroidwin](https://github.com/Kdroidwin/uB-filter-by-kdroidwin/blob/main/LICENSE) を基に、`scripts/convert.py` で `dist/` のフィルタを生成します。生成物を単独で再配布する場合もGPL-3.0が適用されます。

再配布時は [GPL-3.0全文](GPL-3.0.LICENSE) を添付してください。同梱した文面は [GNU公式の原文](https://www.gnu.org/licenses/gpl-3.0.txt) と同一です。ソースを変更して配布する場合は、変更したこととその日付を明示するなど、第4条・第5条の条件を確認してください。

原典や変更内容は、各ファイルのヘッダーおよび同じディレクトリのREADMEを参照してください。

## MIT Licenseの派生物

次のUserScriptは、MIT Licenseで公開されている第三者の作品を基にした派生版です。CC0の対象ではなく、MIT Licenseに従います。

- [`UserScript/SetTopAndBottomButtons.user.js`](UserScript/SetTopAndBottomButtons.user.js) / [Raw](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/SetTopAndBottomButtons.user.js)
- **原作品**： [SetTopAndBottomButtons](https://github.com/PermanentWave/SetTopAndBottomButtons) v2.1.0
- **著作権表示**：Copyright (c) 2020 PermanentWave
- **ライセンス原文**： [MIT License](UserScript/SetTopAndBottomButtons.LICENSE) / [Upstream LICENSE](https://github.com/PermanentWave/SetTopAndBottomButtons/blob/master/LICENSE)
- **ライセンス条件**：複製物またはソフトウェアの実質的な部分に、原作品の著作権表示と許諾表示を含める必要があります。

著作権表示とライセンス原文はUserScript内にも保持しています。変更内容は、 [UserScriptのREADME](UserScript/README.md) を参照してください。

## Amazonレビュー信頼度判定 & 無限スクロール（MIT License）

- **原作品**：koyasi777氏の [Amazonレビュー信頼度判定 & 無限スクロール (サクラ識別/品質チェック)](https://greasyfork.org/ja/scripts/561755) v1.7.2
- **独自保守版**：Red-Frame-X が [`UserScript/amazon-review-trust-badge.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/amazon-review-trust-badge.user.js) を保守します。導入時に処理本体と権限を維持し、Version、保守者情報、案内先、問い合わせ先、更新先を変更しました。
- **著作権表示**：`Copyright (c) 2026 koyasi777`
- **ライセンス**： [Upstream LICENSE](https://github.com/koyasi777/amazon-review-trust-badge/blob/main/LICENSE) の原文を [MIT License全文](UserScript/amazon-review-trust-badge.LICENSE) とUserScript末尾に収録しています。CC0の対象外です。複製物またはソフトウェアの実質的な部分には、著作権表示と許諾表示を含めてください。

## サクラチェッカーの独自保守版（MIT License）

- **独自保守版**：Red-Frame-X が [`UserScript/amazon-sakura-checker-enhancer.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/amazon-sakura-checker-enhancer.user.js) を保守します。v7.7の処理を引き継ぎ、ファイル名、Version、表示名の日本語指定、保守者情報、案内先、問い合わせ先、更新先を変更しています。
- **原作品**：koyasi777氏の [サクラチェッカーをAmazon内に直接表示 🔍️](https://greasyfork.org/ja/scripts/533121) v7.7
- **著作権表示**：`Copyright (c) 2025 koyasi777` は、Greasy Forkの公開年と作者名を基に本Repositoryで補記したものです。
- **ライセンス**：配布版の `@license MIT` に従い、 [MIT License全文](UserScript/amazon-sakura-checker-enhancer.LICENSE) を別ファイルとUserScript末尾に収録しています。

独自保守版はCC0の対象外です。複製物またはソフトウェアの実質的な部分には、著作権表示と許諾表示を含めてください。

## AdGuardの変更履歴とリリースノート

[変更履歴ミラー](AdGuard%20Custom%20Rules/ChangeLog/README.md) と [変換処理の確認資料](upstream/adguard/converter-review.md) には、次の第三者コンテンツが含まれます。自動取得・整形した原文や抜粋も本RepositoryのCC0の対象外です。

- **AdGuard Browser Extension**：`adguard-browser-extension-CHANGELOG.source.md` は公式の `CHANGELOG.md` のミラーです。 [公式RepositoryのLICENSE](https://github.com/AdguardTeam/AdguardBrowserExtension/blob/master/LICENSE) はGPL-3.0です。
- **AdGuard for Android**：`adguard-for-android-CHANGELOG.source.md` は公式GitHub Releasesから生成しています。再利用時は各リリースの利用条件を確認してください。
- **リリースノートの抜粋**：両製品の [取得元と対象Version](upstream/adguard/metadata.json) を参照してください。製品ごとに原文の利用条件を確認してください。

## 単独配布と再配布条件の確認

- GPL-3.0のフィルタを単独で再配布する場合は、ライセンス全文を受領者に提供し、原作品の著作権表示、改変の表示および関連する変更日を保持してください。ライセンスへのリンクだけで全文の提供義務を満たすとは限りません。
- AdGuard for Androidのリリースノートについては、GitHub API上でRepositoryのライセンスが認識されておらず、再配布許諾は未確認です。CC0の適用除外や出典表示は再配布許諾を意味しません。権利者の利用条件を確認する必要があります。
- 第三者由来のルール・文章・コード例は、出典と適用条件を個別に確認してください。

## 無保証

各コンテンツは、適用されるライセンスと法令で認められる範囲において、現状有姿（AS IS）で提供されます。動作、正確性、特定目的への適合性は保証されません。

## 関連情報

- [RepositoryのルートREADME](README.md)
