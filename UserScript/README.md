# UserScript

## 概要

Amazon.co.jp・𝕏・YouTube・GIGAZINEの表示や操作を調整する個人用UserScriptと、検証・再設定のためのメモです。

> [!IMPORTANT]
> - **目的**：このディレクトリは個人の学習・検証のためのものであり、一般向けのUserScriptの配布や導入方法の案内を目的としていません。
> - **独自保守版**：ここに掲載しているUserScriptのうち、他の開発者の方達が作成したものはすべて、Red-Frame-X が原作者の定めたライセンスに従って独自に保守しています。
> - **併用条件**：𝕏関連のUserScriptを使用する際は、 [Control Panel for Twitter](https://github.com/insin/control-panel-for-twitter) との併用が必要です。
> - **使用前の確認**：説明が古い場合や、対象サイトのDOM・仕様、使用環境によって動作が異なる場合があるため、使用前にScriptと実際のページを確認します。
> - **文章の作成**：READMEの文章やUserScriptのコメントの下書きは、ChatGPTで推敲・整理しています。

## UserScript一覧

| UserScript | 対象 | 主な内容 |
| --- | --- | --- |
| [`SetTopAndBottomButtons.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/SetTopAndBottomButtons.user.js) | Webページ | 最上部・最下部へ移動するボタンを追加（Red-Frame-X 独自保守版） |
| [`amazon-review-trust-badge.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/amazon-review-trust-badge.user.js) | Amazon.co.jp | レビュアーの信頼度判定・絞り込みとレビュー一覧の無限スクロール（Red-Frame-X 独自保守版） |
| [`amazon-sakura-checker-enhancer.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/amazon-sakura-checker-enhancer.user.js) | Amazon.co.jp | 商品ページにサクラチェッカーの分析結果を表示（Red-Frame-X 独自保守版） |
| [`gigazine-fill-article-grid.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/gigazine-fill-article-grid.user.js) | GIGAZINE | [AdGuard Custom Rules - Red Frame X](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/AdGuard%20Custom%20Rules/AdGuard%20Custom%20Rules%20-%20Red%20Frame%20X.txt) で記事を非表示にした後、一覧の最終行の空きを次ページの記事で埋める |
| [`x-auto-select-community-latest-sort.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-community-latest-sort.user.js) | 𝕏 | コミュニティの投稿一覧で、並べ替えメニューの「新しい順」（旧表記「直近」）を初回のみ自動選択 |
| [`x-auto-select-engagement-latest-sort.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-engagement-latest-sort.user.js) | 𝕏 | 引用・リポスト・いいねの各タブで、「エンゲージメントを並べ替え」の「最新」を初回のみ自動選択 |
| [`x-auto-select-following-latest-sort.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-following-latest-sort.user.js) | 𝕏 | ホームで「フォロー中」を自動選択し、各タブで並べ替えメニューの「最新」（または「直近」）を初回のみ自動選択 |
| [`x-post-engagement-metrics.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-post-engagement-metrics.user.js) | 𝕏 | ポスト下に表示回数、公開反応数・公開反応率と反応の内訳を表示する |
| [`x-profile-signals.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-profile-signals.user.js) | 𝕏 | 勧誘に関連する語句と点数、総ポスト数、1日平均のポスト数を表示する |
| [`youtube-description-auto-expander.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/youtube-description-auto-expander.user.js) | YouTube | 動画概要欄を自動展開 |
| [`youtube-shelf-force-expand.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/youtube-shelf-force-expand.user.js) | YouTube | 対象シェルフを展開し、「もっと見る」操作を省略 |

一覧のリンクは、UserScriptファイル本体を取得するRaw URLです。

## 自分の環境での利用メモ

### 使用するUserScriptマネージャー

- **マネージャー**：ViolentmonkeyやTampermonkeyなど、Metadataに対応するものを使用します。Chromeで [userScripts API](https://developer.chrome.com/docs/extensions/reference/api/userScripts) を使用する場合、Chrome 138以降は拡張機能ごとの「Allow User Scripts」、それ以前の対応版では「Developer mode」を有効にする必要があります。
- **権限**：対象ページ上でJavaScriptが実行されるため、保存済みのScriptも内容と権限を確認し、必要なものだけを有効にします。

### Metadataと処理を照合する

再設定時は、対象の `.user.js` を有効化する前に次のMetadataを確認します。

- **実行対象**：`@match` / `@include` でURLを指定します。
- **実行タイミング**：`@run-at` で指定します。
- **要求権限**：`@grant` でUserScriptマネージャーのAPIを指定します。
- **更新先**：`@updateURL` / `@downloadURL` を確認します。

- **動作例**：YouTubeのシェルフ展開Scriptでは `@run-at document-start` を指定し、`GM_addStyle` でCSSを追加します。`@grant none` でもページ要素の読み取り・変更は可能です。 [ViolentmonkeyのMetadata仕様](https://violentmonkey.github.io/api/metadata-block/)

- **表示名と識別**：日本語表示名は `@name:ja` に定義し、更新時の識別に使う `@name` と `@namespace` は保持します。表示名はマネージャーの言語設定と対応状況で異なります。

### 更新と互換性

- **更新**：更新先を指定していても、更新周期・確認方法はマネージャーの実装と設定によって異なります。
- **互換性**：𝕏・YouTube・GIGAZINEのDOM・属性・表示文言が変わると、Scriptが動作しなくなる場合があります。

### 動作確認と問題の切り分け

- **動作比較**：Scriptの有効時と一時停止時で表示・操作を比較します。画面移動時だけ問題が起きる場合は、ページを直接開いた結果も記録します。
- **導入直後の確認**：対象ページを初めて開いたときに表示されない場合は、未保存の入力がないことを確認し、同じURLで再読み込みしたときと、新しいタブで開いたときの結果を比較します。マネージャーの名前・Version、サイトへのアクセス権、対象Scriptの有効状態も記録します。再読み込みで表示されても、それだけでは原因を特定できません。
- **Tampermonkeyの警告**：Scriptが有効でも動作しない場合は、ダッシュボードで有効スイッチの警告も確認します。Tampermonkey 5.5.1 で「このスクリプトの出所を特定できません」と表示された場合は、入手元とコードを確認し、安全性を判断できないScriptは保存し直したり有効にしたりしないでください。
- **問題の切り分け**：該当Scriptを一時停止し、ほかのUserScriptや拡張機能との競合を確認します。

## UserScript別の利用メモ

### SetTopAndBottomButtons の利用メモ

- **Upstream**：PermanentWave氏の [SetTopAndBottomButtons](https://github.com/PermanentWave/SetTopAndBottomButtons) v2.1.0を基に、Red-Frame-X が独自に保守している派生版です。
- **ライセンス**： [MIT License](./SetTopAndBottomButtons.LICENSE) 。原作者の著作権表示とライセンス原文を保持します。本RepositoryのCC0-1.0とは区別します。
- **機能**：スクロール可能なWebページの最上部・最下部へ移動するボタンを追加します。初期状態では右側に表示し、スクロール後2秒で自動非表示にします。
- **表示条件**：`@include *` でサイトを限定していませんが、フレーム内では処理を終了します。`document-end` での実行時にページの高さが表示領域を超えていない場合は、後からコンテンツが増えてもボタンを追加しません。
- **使用環境**：AdGuard for Android（要HTTPSフィルタリング）で使用します。 [設定](https://adguard.com/kb/adguard-for-android/features/settings/) のFiltering → ExtensionsでScriptを追加し、対象サイトがHTTPSフィルタリングから除外されていないか確認します。
- **設定**：`LAYER_INDEX`（1001）、`Y_POSITION_OFFSET`（0）、`IDLE_TIMEOUT`（2000ミリ秒）、`AUTO_HIDE_MODE`（true）、`LEFTY_MODE`（false）をScript内で変更できます。
- **更新先**：本Repositoryの `main` Branchです。Upstream版との重複登録は避けます。

### Amazonレビュー信頼度判定 & 無限スクロール (サクラ識別/品質チェック) の利用メモ

- **原作品と保守**：koyasi777氏の [Greasy Fork 配布版](https://greasyfork.org/ja/scripts/561755) v1.7.2 を基に、Red-Frame-X が独自に保守します。
- **導入と更新**： [保守版をインストール](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/amazon-review-trust-badge.user.js) するか、`amazon-review-trust-badge.user.js` の「Raw」を開きます。`@updateURL` と `@downloadURL` は本Repositoryの `main` Branchを参照します。
- **移行**：上流版からは自動で切り替わりません。`@name` と `@namespace` が共通のため、Violentmonkeyの確認画面で更新対象を確認してください。
- **機能**：レビュアーの投稿履歴から信頼度をS〜Dで推定し、評価に応じてレビューを絞り込みます。判定は目安です。レビュー一覧の無限スクロールは初期設定で有効です。
- **通信と保存**：`GM.xmlHttpRequest` でAmazon.co.jpからレビュアーのプロフィールやレビュー履歴を取得します。判定用のキャッシュと設定はUserScriptマネージャーに保存します。キャッシュの有効期間は `SUCCESS` が7日、`FAIL` が1日です。期限切れのデータは読み出し時に削除します。
- **ライセンス**： [MIT License](./amazon-review-trust-badge.LICENSE) が適用されます。本RepositoryのCC0-1.0の対象外です。

### サクラチェッカーをAmazon内に直接表示 🔍️ の利用メモ

- **原作品**：koyasi777氏の [Greasy Fork 配布版](https://greasyfork.org/ja/scripts/533121) v7.7 を基にしています。本Repositoryでは Red-Frame-X の独自保守版のみを配布します。
- **ライセンス**： [MIT License](./amazon-sakura-checker-enhancer.LICENSE) が適用されます。本RepositoryのCC0-1.0とは区別し、コピー時も著作権表示と許諾文を残します。
- **機能**：商品ページに全体のサクラ度、カテゴリ別のスコアと判定、詳細ページへのリンクを表示します。分析日を取得できた場合は日付も表示します。
- **外部通信**：`@match` は `https://www.amazon.co.jp/*` です。商品識別子（ASIN）と表示先が見つかると、`GM_xmlhttpRequest` でASINを含むURLにアクセスするため、閲覧した商品の情報が `sakura-checker.jp` に伝わります。
- **送信するASINの取得元**：URLのパスにある `/dp/` 直後の英大文字・数字10文字を優先し、見つからなければ最初の `[data-asin]`、次に `input[name="ASIN"]` の値を確認します。商品ページ以外でも、表示先と条件に合うASINがあれば通信が発生し得ます。
- **保守と更新**：独自保守版の `@updateURL` と `@downloadURL` は本Repositoryの `main` Branchを参照します。
- **Violentmonkeyでの移行**： [保守版をインストール](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/amazon-sakura-checker-enhancer.user.js) するか、`amazon-sakura-checker-enhancer.user.js` の「Raw」を開きます。旧版と同じ `@name` と `@namespace` を使うため、更新確認画面で対象を確認してください。
- **旧版の更新先**：Greasy Fork 配布版（v7.7）の `@updateURL` と `@downloadURL` はGreasy Forkを参照します。自動更新で手元のVersionが v7.7 と異なる場合があります。旧版から保守版には自動で切り替わりません。

### Gigazine Fill Article Grid の利用メモ

- **Metadata**：`@name` / `@name:ja` は `GIGAZINE 記事の空き枠補充`、`@namespace` は `local.gigazine` です。
- **重複登録の防止**：同じ `@name` と `@namespace` のScriptがある場合は新規登録せず、`gigazine-fill-article-grid.user.js` の内容で置き換えます。
- **更新先**：`@updateURL` / `@downloadURL` は本Repositoryの `main` Branchにある同じファイルを参照します。

#### 記事の除外と空き枠の補充

- **対象要素**：カテゴリー表示の `.catab` と、記事一覧の `#section .content > section > .card` を基準に処理します。
- **除外カテゴリー**：「試食」「広告」「有料メンバー」。
- **空き枠の補充**：最後の行に空きがある場合、同じサイトの次ページを取得し、必要な記事だけ追加します。残りはページ内に保持します。
- **追加表示**：「さらに前の記事を見る」を押すと、保持している記事、または次の1ページ分を追加してから空きを補充します。画面幅が変わった場合も補充します。

#### AdGuardとの併用と取得の制約

- **AdGuardとの併用**：同じカテゴリーをAdGuardで非表示にしている場合も併用を想定しています。
- **取得上限**：1回の処理で最大10ページ、タイムアウトはページの取得ごとに20秒です。処理全体では20秒を超える場合があります。失敗時はボタンから再試行できます。
- **補充できない場合**：次ページがない、取得上限に達した、AdGuardなどが追加記事を隠した場合は空きが残ることがあります。

### X Auto Select Community Latest Sort の利用メモ

- **並べ替え**：コミュニティの投稿一覧で「新しい順」「直近」「Latest」のいずれかを見つけ、未選択なら自動で選びます。
- **ホームタブ**：`/<ユーザー名>/communities` では、選択中の「ホーム」または「Home」に並べ替え用のアイコンがある場合、タブを開いてラジオボタンを確認します。
- **手動変更**：初回の選択後は手動で並べ替えられ、ページのパスやコミュニティホームの選択タブが変わると再び自動選択の対象になります。
- **適用範囲**：通常のホーム（`/home`）は対象外ですが、ほかのページでも `#layers` 内に同じ選択肢があるメニューには反応する場合があります。

### X Auto Select Engagement Latest Sort の利用メモ

- **対象**：ポストの引用、リポスト、いいねの各タブで「エンゲージメントを並べ替え」が使える場合に動作します。
- **自動選択**：タブを開いたときに並べ替えメニューを開き、「最新」が未選択なら選択します。選択済みの場合は、自動で開いたメニューを閉じます。
- **手動変更**：同じタブで並べ替えを変更しても「最新」に戻しません。別のタブに移動して戻ると、再び自動選択します。

### X Auto Select Following Latest Sort の利用メモ

- **ホームの初期表示**：`/home` で「フォロー中」または「Following」が未選択なら一度だけ選び、その後は手動で別のタブに切り替えられます。
- **並べ替え**：選択中のタブを1件に特定できるとき、表示されたメニューで「直近」「最新」「Latest」のいずれかが未選択なら選びます。
- **手動変更**：同じタブでは手動で変更した並び順を維持し、別のタブに切り替えると初回の並べ替えを再び行います。

### X Post Engagement Metrics の利用メモ

- **表示例**：ポストの操作ボタンの下に `表示 12,500 ｜ 公開反応 425 ｜ 公開反応率 3.40%` と表示します。その下に `いいね 350 ｜ RP 50 ｜ 返信 25 ｜ 保存 12` と内訳を示します。RPはリポスト、保存はブックマークです。
- **計算方法**：公開反応数はいいね・リポスト・返信の合計です。公開反応率は合計を表示回数で割り、100を掛けた値です。保存は件数が分かるときだけ別に表示します。
- **公式指標との違い**：[𝕏のMetrics資料](https://docs.x.com/x-api/fundamentals/metrics) では、エンゲージメント数やリンクのクリック数などは非公開指標です。このScriptの公開反応数・公開反応率は上記の式で算出する独自の目安です。クリックなどは含みません。
- **読み方**：省略値（例として `1.2万` ）を使った数値には「約」が付きます。取得できない値は「—」です。3種類の反応がそろわないと合計と率を、表示回数が0または不明だと率を計算しません。
- **取得範囲**：画面のDOMにある操作ボタンやグループのラベル・数値を優先します。追加通信や永続保存は行いません。通常のGraphQL通信のレスポンスを参照し、TweetのポストIDに表示回数と取得時刻を紐づけてメモリに最大256件保持します。DOMの実数を優先し、欠落値や概数をGraphQLの実数で補完します。fetchとXMLHttpRequestのHookを使用するため、実行環境や𝕏の内部仕様によって取得できない場合があります。ポスト詳細ページを手動で開くと、ポストIDごとの表示回数と記録時刻を別のキャッシュに最大256件保持し、タイムラインに戻った際の再描画で取得できない表示回数を概数として補完します。どちらのキャッシュも記録から5分未満の値を再利用します。期限切れは参照時に判定するため、5分後に自動消去される保証はありません。未訪問のポストでもGraphQLから補完できます。表示回数が不明または概数で、解析リンクがないかすべて対象ポストのものなら、GraphQLの有効な値を探し、なければReactの内部データ（Fiber）から同じポストIDの表示回数を取得できるか試みます。詳細ページ経由の補完は訪問済みのポストに限ります。ページの再読み込みで保持値は消えます。Control Panel for Twitterなどが要素を取り除くと、取得できる項目が減ります。操作バーを特定できない場合は表示しません。
- **検証範囲**：日本語の保存HTMLでは6件の反応を確認しました。表示回数と保存数は含まれず、これらの取得は合成DOMで検証しました。PlaywrightとChromiumがある環境ではRepository直下で `python tests/browser_x_post_engagement_metrics.py` を実行できます。

### X Profile Signals の利用メモ

- **ライセンス**： [CC0-1.0](../LICENSE) です。詳細は [LICENSES.md](../LICENSES.md) を参照してください。
- **参考プロジェクト**：Shapoco氏の [X Spam Highlighter](https://github.com/shapoco/x-spam-highlighter) を機能面で参考にしていますが、コード・判定ルール・保存領域は異なり、公式版・公認版ではありません。

#### 利用方法

1. **インストール**：一覧のRaw URLを開き、Violentmonkeyで内容と権限を確認してインストールします。
   - **更新先**：このRepositoryの `main` です。
   - **重複の防止**：表示が重複しないよう、同様のScriptは停止します。
2. **対象一覧の表示**：フォロワー、フォロー中、認証済みフォロワー、自分がフォローしているフォロワー（`followers_you_follow`）のいずれかの一覧を開きます。

#### フォロー・フォロワー一覧の表示

- **対応DOM**：従来の一覧構造と `data-testid="UserCell"` の一覧構造に対応します。
- **表示内容**：表示名と自己紹介の一致語・点数・非公開アイコンを確認できます。自己紹介を取得できない場合も明記します。
- **検出表現**：高額求人、外部連絡への誘導、利益保証の言い換え、電子マネーカードのコード番号要求、海外の高収入求人、Xアカウント販売を確認します。
- **強調表示**：求人と外部連絡の誘導を別々に強調します。全角文字や空白を正規化した一致語は欄外にも表示し、原文と異なる場合は欄外だけに出ることがあります。
- **一時除外**：「この行を除外」はその場で解除でき、行の差し替えやページ移動で失効します。

#### 勧誘表現の判定基準

- **配点**：現金配布や利益保証などは各4点、投資や連絡の誘いなどは各2点、期間限定などは1点です。
- **重複加点の防止**：表示名と自己紹介の両方に同じ分類の語句があっても、加点は一度だけです。
- **注意喚起の除外**：注意喚起や被害報告を示す語句がある欄では、一部の勧誘表現を採点から外します。

- **初期しきい値**：4点以上で「要確認」です。

#### プロフィールの表示

- **表示内容**：自分や他の人のプロフィールで、登録年月の下に総ポスト数・1日平均ポスト数を表示します。

##### 総ポスト数

- **総ポスト数**：Xの見出しの値を使い、取得できない場合は取得不能と表示します。リポストを除いた全期間の総数は画面だけでは検証できません。

##### 1日平均のポスト数

- **計算方法**：総ポスト数（「1.2万」「12K」などの概数を含む）を登録月初日（UTC）からの経過日数で割ります。リポストは差し引きません。
- **非表示条件**：登録月初日から31日未満の場合、または登録年月・総ポスト数が不明な場合は表示しません。

#### 設定

- **勧誘のしきい値**：Violentmonkeyの「要確認のしきい値」で1～10点に変更できます。設定した整数は `GM_setValue` で `profileSignals.threshold` に保存し、次回の実行時に `GM_getValue` で読み込みます。未設定の場合や値が範囲外または整数以外の場合は4点を使います。

#### データの取得・処理とプライバシー

- **結果の保持**：同じプロフィールのポスト・返信・リポスト・メディアの各タブ間で引き継ぎ、別ページに移ると破棄します。
- **データ処理**：表示中のプロフィールと一覧の情報を処理し、追加通信や自動スクロールはしません。
- **実行しない操作**：ほかの人のプロフィールの自動取得、自動ブロック・通報、アカウント情報の外部送信は行いません。

#### 判定の限界と注意事項

- **誤判定・見逃し**：否定・皮肉・伏字などの影響を受けます。スパムや違法性を確定するものではありません。
- **識別の制約**：数値User IDを確認できないため、アカウント単位の永続的な除外やIDからの登録日推定は行いません。他のScriptの安全マークや設定も移行しません。

#### 判定基準の参考資料

- **求人の判定**：求人の参考資料は警察庁の [犯罪実行者募集情報の特徴](https://www.npa.go.jp/bureau/safetylife/yamibaito/tokutyou.pdf) （2024年10月25日）です。

- **確認日・適用範囲**：2026年12月12日（UTC）確認。配点はこのUserScript独自の目安です。

### YouTube Description Auto Expander の利用メモ

- **概要欄の展開**：ページ内で最初の `ytd-text-inline-expander` が未展開で、展開ボタン（`#expand`）が表示されている場合にクリックします。
- **再確認**：要素の追加・削除や `hidden`・`is-expanded` 属性の変化を監視し、ページ内遷移の完了イベント（`yt-navigate-finish`）から500ミリ秒後にも展開を試みます。
- **手動で閉じた場合**：折りたたむ操作で監視対象の属性が変わると、概要欄が再び開く場合があります。

### YouTube Shelf Force Expand の利用メモ

- **展開対象**：シェルフ（`ytd-rich-shelf-renderer`）内にある項目（`ytd-rich-item-renderer`）から `hidden` 属性を外して表示します。
- **ボタンの非表示**：シェルフに `is-show-more-hidden` 属性を設定し、CSSで「もっと見る」のボタン領域を隠します。
- **再適用**：ページ内の要素が追加・削除されたときや `hidden` 属性が変わったときに、対象のシェルフを再確認します。

## 関連情報

- **Repositoryの概要**： [RepositoryのルートREADME](../README.md)
- **収録ファイル**： [UserScriptディレクトリ](./)

## 参考資料

- **Tampermonkey**： [Tampermonkeyのドキュメント](https://www.tampermonkey.net/documentation.php)
- **Violentmonkey**： [Violentmonkeyのドキュメント](https://violentmonkey.github.io/)
