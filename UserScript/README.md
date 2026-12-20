# UserScript

## 概要

𝕏・YouTube・GIGAZINEの表示や操作を調整する個人用UserScriptと、検証・再設定のためのメモです。

> [!IMPORTANT]
> - **目的**：このディレクトリは個人の学習・検証を目的としており、一般向けのUserScriptの配布や導入方法の案内を目的としていません。
> - **併用条件**：𝕏関連のUserScriptを使用する際は、 [Control Panel for Twitter](https://github.com/insin/control-panel-for-twitter) との併用が必要です。
> - **使用前の確認**：説明が古い場合や、対象サイトのDOM・仕様、使用環境によって動作が異なる場合があるため、使用前にScriptと実際のページを確認します。
> - **文章の作成**：READMEの文章やUserScriptのコメントの下書きは、ChatGPTで推敲・整理しています。

## UserScript一覧

| UserScript | 対象 | 主な内容 |
| --- | --- | --- |
| [`SetTopAndBottomButtons.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/SetTopAndBottomButtons.user.js) | Webページ | 最上部・最下部へ移動するボタンを追加 |
| [`gigazine-fill-article-grid.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/gigazine-fill-article-grid.user.js) | GIGAZINE | [AdGuard Custom Rules - Red Frame X](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/AdGuard%20Custom%20Rules/AdGuard%20Custom%20Rules%20-%20Red%20Frame%20X.txt) で記事を非表示にした後、一覧の最終行の空きを次ページの記事で埋める |
| [`x-auto-select-community-latest-sort.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-community-latest-sort.user.js) | 𝕏 | コミュニティの投稿一覧で、並べ替えメニューの「新しい順」（旧表記「直近」）を初回のみ自動選択 |
| [`x-auto-select-engagement-latest-sort.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-engagement-latest-sort.user.js) | 𝕏 | 引用・リポスト・いいねの各タブで、「エンゲージメントを並べ替え」の「最新」を初回のみ自動選択 |
| [`x-auto-select-following-latest-sort.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-following-latest-sort.user.js) | 𝕏 | ホームで「フォロー中」を自動選択し、各タブで並べ替えメニューの「最新」（または「直近」）を初回のみ自動選択 |
| [`x-post-engagement-metrics.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-post-engagement-metrics.user.js) | 𝕏 | ポスト下に表示回数、公開反応数・公開反応率と反応の内訳を表示する |
| [`x-profile-signals.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-profile-signals.user.js) | 𝕏 | 勧誘に関連する語句と点数、総ポスト数、1日平均のポスト数、シャドウバンの参考スコア（%・横棒グラフ）を表示する |
| [`youtube-description-auto-expander.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/youtube-description-auto-expander.user.js) | YouTube | 動画概要欄を自動展開 |
| [`youtube-shelf-force-expand.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/youtube-shelf-force-expand.user.js) | YouTube | 対象シェルフを展開し、「もっと見る」操作を省略 |

一覧のリンクは、UserScriptファイル本体を取得するRaw URLです。

## 自分の環境での利用メモ

### 使用するUserScriptマネージャー

- **マネージャー**：ViolentmonkeyやTampermonkeyなど、Metadataに対応するものを使用します。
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
- **問題の切り分け**：該当Scriptを一時停止し、ほかのUserScriptや拡張機能との競合を確認します。

## UserScript別の利用メモ

### SetTopAndBottomButtons の利用メモ

- **Upstream**：PermanentWave氏の [SetTopAndBottomButtons](https://github.com/PermanentWave/SetTopAndBottomButtons) v2.1.0を基にした派生版です。
- **ライセンス**： [MIT License](./SetTopAndBottomButtons.LICENSE) 。原作者の著作権表示とライセンス原文を保持します。本RepositoryのCC0-1.0とは区別します。
- **機能**：スクロール可能なWebページの最上部・最下部へ移動するボタンを追加します。初期状態では右側に表示し、スクロール後2秒で自動非表示にします。
- **使用環境**：AdGuard for Android（要HTTPSフィルタリング）で使用します。
- **設定**：`LAYER_INDEX`（1001）、`Y_POSITION_OFFSET`（0）、`IDLE_TIMEOUT`（2000ミリ秒）、`AUTO_HIDE_MODE`（true）、`LEFTY_MODE`（false）をScript内で変更できます。
- **更新先**：本Repositoryの `main` Branchです。Upstream版との重複登録は避けます。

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
- **取得上限**：1回の処理で最大10ページ、タイムアウトは20秒です。失敗時はボタンから再試行できます。
- **補充できない場合**：次ページがない、取得上限に達した、AdGuardなどが追加記事を隠した場合は空きが残ることがあります。

#### 検証状況

- **確認済み**：添付された保存HTMLの構造に基づいてViolentmonkey向けに作成しました。
- **未確認**：実サイトでの記事取得・表示とViolentmonkey上での動作。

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

- **表示例**　ポストの操作ボタンの下に `表示 12,500 ｜ 公開反応 425 ｜ 公開反応率 3.40%` と表示します。その下に `いいね 350 ｜ RP 50 ｜ 返信 25 ｜ 保存 12` と内訳を示します。RPはリポスト、保存はブックマークです。
- **計算方法**　公開反応数はいいね・リポスト・返信の合計です。公開反応率は合計を表示回数で割り、100を掛けた値です。保存は件数が分かるときだけ別に表示します。
- **公式指標との違い**　 [𝕏のMetrics資料](https://docs.x.com/x-api/fundamentals/metrics) では、エンゲージメント数やリンクのクリック数などは非公開指標です。このScriptの公開反応数・公開反応率は上記の式で算出する独自の目安です。クリックなどは含みません。
- **読み方**　省略値（例として `1.2万` ）を使った数値には「約」が付きます。取得できない値は「—」です。3種類の反応がそろわないと合計と率を、表示回数が0または不明だと率を計算しません。
- **取得範囲**　画面のDOMにある操作ボタンやグループのラベル・数値を優先します。追加通信や永続保存は行いません。通常のGraphQL通信のレスポンスを参照し、TweetのポストIDと表示回数のみをメモリに最大256件・5分間保持して補完します。DOMの実数を優先し、欠落値や概数をGraphQLの実数で補完します。fetchとXMLHttpRequestのHookを使用するため、実行環境や𝕏の内部仕様によって取得できない場合があります。ポスト詳細ページを手動で開くと、同じポストIDの表示回数をメモリに最大256件・5分間保持し、タイムラインに戻った際の再描画で取得できない表示回数を概数として補完します。未訪問のポストでもGraphQLレスポンスに対応する表示回数が含まれていれば自動補完します。詳細ページ経由の補完は訪問済みのポストに限ります。ページの再読み込みで保持値は消えます。Control Panel for Twitterなどが要素を取り除くと、取得できる項目が減ります。操作バーを特定できない場合は表示しません。
- **検証範囲**　日本語の保存HTMLでは6件の反応を確認しました。表示回数と保存数は含まれず、これらの取得は合成DOMで検証しました。PlaywrightとChromiumがある環境ではRepository直下で `python tests/browser_x_post_engagement_metrics.py` を実行できます。

### X Profile Signals の利用メモ

- **ライセンス**：Red-Frame-Xの独自実装は [CC0-1.0](../LICENSE) です。シャドウバン推定の参考元に由来する部分は [MIT License](./x-profile-signals.shadowban-scanner.LICENSE) の条件を維持します。詳細は [LICENSES.md](../LICENSES.md) を参照してください。
- **参考元の著作権表示**：Copyright (c) 2023 ろぼいん（Shadowban Scanner）。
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

- **表示内容**：自分や他の人のプロフィールで、登録年月の下に総ポスト数・1日平均ポスト数・シャドウバンの参考スコア（%・横棒グラフ）を表示します。

##### シャドウバンの可能性

- **判定方法**： [Shadowban Scanner](https://github.com/Robot-Inventor/shadowban-scanner/blob/main/doc/ja/technical-information.md) （MIT License）の判定項目を参考に、表示中のプロフィールのReact Props・Fiber・Relayデータを読み取ります。アカウント名が一致する情報のみ採用し、項目ごとの不一致は未取得として扱います。追加通信は行いません。
- **表示内容**：センシティブ判定とリーチ制限の可能性から参考スコアを算出し、リーチ制限の可能性と地域制限は該当時に併記します。情報不足や不一致の場合は判定不能とし、検索・おすすめへの表示制限を確定するものではありません。
- **表示形式**：参考スコアの数値（%）と横棒グラフを表示します。数値と棒の長さは0～100%の整数（1%単位）の表示に対応しますが、実際の算出値は下記の4段階です。20%は橙色、80%以上は赤色です。0%は空の棒とし、必要な情報が不足する場合は「データ未取得（数値なし）」と表示し、横棒グラフは表示しません。判定材料の取得数（3項目中）も表示します。
- **参考スコア（%）**：センシティブ判定ありは80%、リーチ制限の可能性もある場合は100%。センシティブ判定が確認できずリーチ制限の可能性がある場合は20%、両方のフラグが正常なら0%。必要な情報が不足する場合は数値を表示しません。0%はセンシティブフラグがfalse、プロフィール警告が空文字、リーチフラグがtrueの場合に限ります。地域制限は別表示とし、加点しません。現状の判定材料では0・20・80・100%の4段階となり、中間値を裏付けるデータがないため補間しません。この配点は独自の参考指標であり、統計的な発生確率ではありません。0%・100%も制限の不存在・存在を保証しません。
- **対応環境**：Xの内部構造やUserScriptマネージャーの実行環境によっては情報を取得できません。ログイン中の実環境での動作は未確認です。

##### 総ポスト数

- **総ポスト数**：Xの見出しの値を使い、取得できない場合は取得不能と表示します。リポストを除いた全期間の総数は画面だけでは検証できません。

##### 1日平均のポスト数

- **計算方法**：総ポスト数（「1.2万」「12K」などの概数を含む）を登録月初日（UTC）からの経過日数で割ります。リポストは差し引きません。
- **非表示条件**：登録月初日から31日未満の場合、または登録年月・総ポスト数が不明な場合は表示しません。

#### 設定

- **勧誘のしきい値**：Violentmonkeyの「要確認のしきい値」で1～10点に変更できます。

#### データの取得・処理とプライバシー

- **結果の保持**：同じプロフィールのポスト・返信・リポスト・メディアの各タブ間で引き継ぎ、別ページに移ると破棄します。
- **データ処理**：表示中のプロフィールと一覧の情報を処理し、追加通信や自動スクロールはしません。
- **実行しない操作**：ほかの人のプロフィールの自動取得、自動ブロック・通報、アカウント情報の外部送信は行いません。

#### 判定の限界と注意事項

- **誤判定・見逃し**：否定・皮肉・伏字などの影響を受けます。スパムや違法性を確定するものではありません。
- **識別の制約**：数値User IDを確認できないため、アカウント単位の永続的な除外やIDからの登録日推定は行いません。他のScriptの安全マークや設定も移行しません。

#### 検証環境と検証状況

- **確認済み**：2026年12月12日の日本語・Darkテーマの保存HTML 5種から抽出したDOMと架空データによるChromiumでの検証。
- **未確認**：ログイン中の𝕏、ChromeOS、Violentmonkey本体、AdGuard Browser Extension MV3との併用。利用中のブラウザがViolentmonkeyに対応しているか確認してください。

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
