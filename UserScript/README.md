# UserScript

𝕏・YouTube・GIGAZINEの表示や操作を自分の環境に合わせるための個人用UserScriptと設定メモです。学習・検証の記録や、再設定時のバックアップとして残しています。

> [!IMPORTANT]
> - このディレクトリは、一般向けのUserScriptの配布や導入方法の案内を目的としていません。
> - READMEの文章やUserScriptのコメントの下書きは、ChatGPTで推敲・整理しています。
> - 説明に誤りや古い情報が含まれている場合があります。
> - 使用環境によっては、UserScriptが説明どおりに動作しないことがあります。
> - 対象サイトのページ構造（DOM）や仕様は変わりやすいため、使用前に実際のページとUserScriptの内容を照らし合わせて確認します。

## UserScript一覧

| UserScript | 対象 | 主な内容 |
| --- | --- | --- |
| [`gigazine-fill-article-grid.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/gigazine-fill-article-grid.user.js) | GIGAZINE | AdGuardユーザールールなどで記事を非表示にした後、一覧の最終行の空きを次ページの記事で埋める |
| [`x-auto-select-community-latest-sort.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-community-latest-sort.user.js) | 𝕏 | コミュニティの投稿一覧で新しい投稿を優先する並べ替えを自動選択 |
| [`x-auto-select-following-latest-sort.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-auto-select-following-latest-sort.user.js) | 𝕏 | ホームで「フォロー中」を、並べ替えメニューで「最新」を自動選択 |
| [`x-profile-signals.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/x-profile-signals.user.js) | 𝕏 | 勧誘に関連する語句と点数、1日平均のポスト数、本人の投稿件数と攻撃表現・勧誘の傾向を表示する |
| [`youtube-description-auto-expander.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/youtube-description-auto-expander.user.js) | YouTube | 動画概要欄を自動展開 |
| [`youtube-shelf-force-expand.user.js`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/UserScript/youtube-shelf-force-expand.user.js) | YouTube | 対象シェルフを展開し、「もっと見る」操作を省略 |

一覧のリンクは、UserScriptファイル本体を取得するRaw URLです。

## 自分の環境での利用メモ

### 使用するUserScriptマネージャー

ViolentmonkeyやTampermonkeyなど、UserScriptのMetadataを扱えるマネージャーを使っています。

UserScriptは対象ページ上でJavaScriptを実行するため、保存したUserScriptであっても内容と権限を確認し、必要なものだけを有効にします。

### Metadataと処理を照合する

再設定時は、有効にする前に `.user.js` の実行条件、要求権限、更新先（`@updateURL` と `@downloadURL`）を確認します。

- `@match` / `@include` で実行対象のURLを指定します。
- `@run-at` で実行開始のタイミングを指定します。
- `@grant` で使用するUserScriptマネージャーのAPIを指定します。

たとえばYouTubeのシェルフを展開するScriptでは、 `@run-at document-start` を指定し、 `GM_addStyle` でCSSを追加します。 `@grant none` のScriptも、ページ上の要素を読み取ったり変更したりできます。 [ViolentmonkeyのMetadata仕様](https://violentmonkey.github.io/api/metadata-block/)

UserScriptの日本語表示名は`@name:ja`に定義しています。更新時の識別に使われる`@name`と`@namespace`は保持します。実際の表示名は、使用するUserScriptマネージャーの言語設定と対応状況によって異なります。

### 更新と互換性

更新の確認方法や自動更新の周期・方法は、更新先を指定していてもUserScriptマネージャーの実装や設定によって異なります。

𝕏・YouTube・GIGAZINEのDOM、属性、表示文言が予告なく変わると、UserScriptが動作しなくなることがあります。

### 動作確認と問題の切り分け

対象ページを開いたら、Scriptを有効にした場合と一時停止した場合で、表示や操作結果を比べます。サイト内の画面移動でだけ症状が出る場合は、ページを直接開いた場合の結果も記録します。

問題が発生した場合は該当UserScriptを一時停止し、他のUserScriptや拡張機能との競合も含めて切り分けます。

## UserScript別の利用メモ

### Gigazine Fill Article Grid の利用メモ

Gigazine Fill Article Gridの `@name` と `@name:ja` はどちらも `GIGAZINE 記事の空き枠補充`、`@namespace` は `local.gigazine` です。

同じ `@name` と `@namespace` のUserScriptを登録済みの場合は、重複実行を避けるため、新規に追加せず、登録済みの内容を `gigazine-fill-article-grid.user.js` の内容で置き換えてください。

`@updateURL` と `@downloadURL` は、どちらも本Repositoryの `main` Branchにある同じファイルを参照します。

#### 記事の除外と空き枠の補充

カテゴリー表示の`.catab`と、記事一覧の`#section .content > section > .card`を基準に処理します。

- 除外するカテゴリーは「試食」「広告」「有料メンバー」です。
- 最後の行に空きがある場合、同じサイトの次ページを取得し、必要な記事だけ追加します。残りはページ内に保持します。
- 「さらに前の記事を見る」を押すと、保持している記事、または次の1ページ分を追加してから空きを補充します。画面幅が変わった場合も補充します。

#### AdGuardとの併用と取得の制約

AdGuardで同じカテゴリーを非表示にしている場合も併用を想定しています。

- 取得は1回の処理につき最大10ページ、通信のタイムアウトは20秒です。失敗した場合はボタンで再試行できます。
- 次ページがない場合や上限に達した場合、またはAdGuardなどが別の条件で追加記事を隠した場合には、空きが残ることがあります。

#### 検証状況

添付された保存HTMLの構造を基に、Violentmonkey向けに作成しました。実サイトでの取得・表示とViolentmonkey上の動作は未確認です。

### X Profile Signals の利用メモ

Red-Frame-Xによる独立したUserScriptです。ライセンスは [CC0-1.0](../LICENSE) です。

機能の参考にした Shapoco 氏の [X Spam Highlighter](https://github.com/shapoco/x-spam-highlighter) とはコード、判定ルール、保存領域が異なります。公式版・公認版ではありません。

#### 利用方法

1. 一覧のRaw URLを開き、Violentmonkeyで内容と権限を確認してインストールします。更新先はこのRepositoryの `main` です。表示が重複しないよう、同様のScriptは停止します。
2. フォロワー、フォロー中、認証済みフォロワー、自分がフォローしているフォロワー（`followers_you_follow`）のいずれかの一覧を開きます。

#### フォロー・フォロワー一覧の表示

表示名と自己紹介の一致語、点数、非公開アイコンの有無を確認できます。自己紹介を取得できない場合も明記します。

一覧では高額案件などの求人表現と外部連絡の誘導を別々に強調します。全角文字や空白を正規化した一致語は欄外にも表示します。

一覧では利益保証の言い換えや電子マネーカードのコード番号の要求、海外での高収入をうたう求人、Xアカウントの販売も確認します。原文と正規化後の表記が違う場合、欄外にだけ一致語が表示されることがあります。

「この行を除外」はその場で解除でき、行の差し替えやページ移動で失効します。

#### 勧誘表現の判定基準

- 現金配布や利益保証などは各4点、投資や連絡の誘いなどは各2点、期間限定などは1点です。
- 表示名と自己紹介の両方に同じ分類の語句があっても、加点は一度だけです。
- 注意喚起や被害報告を示す語句がある欄では、一部の勧誘表現を採点から外します。

初期値は4点以上で「要確認」です。

#### プロフィールの表示

自分や他の人のプロフィールを開くと、登録年月の下に総ポスト数、確認済みの投稿件数、危険度、1日平均のポスト数を表示します。

##### 総ポスト数と確認済み件数

総ポスト数には X の見出しの値を使い、読み取れない場合は確認済み件数を下限として表示します。画面からはリポストを除く全期間の総数を検証できないため、確認済み件数も別に表示します。

確認済み件数は、閲覧中に投稿行のURLまたは日時リンクが本人と一致した投稿IDの数です。返信や引用の本人部分、メディア投稿を含みます。固定の重複、識別できたリポスト、広告、おすすめ、引用元は除外します。

非公開・削除・未読込の投稿や画面構造の変更で取得できない場合があります。

##### 1日平均のポスト数

総ポスト数（「1.2万」「12K」などの概数を含む）を登録月の初日（UTC）からの経過日数で割った目安です。リポストは差し引きません。登録月の初日から31日未満の場合や、登録年月または総ポスト数が不明な場合は表示しません。

#### 危険度の読み方

危険度は画面で確認できた本人の投稿に含まれる攻撃表現・勧誘の傾向を示す参考値です。一覧の勧誘の点数は使いません。

危険度は人物の信用性、犯罪歴、犯罪を起こす確率を示さず、安全性も保証しません。

「危険度：25%（注意）」のように表示されます。危険度は0～19%が青、20～39%が黄、40～59%がオレンジ、60～79%が赤、80～100%が濃い赤です。

判定できる本文が0件なら「検出0点」と理由を表示します。安全を確認した意味ではありません。

危険度をクリックするか、フォーカスして Enter を押すと、検出語、重み、投稿リンク、期間、件数を確認できます。検出割合と各加点の内訳は展開して確認できます。

#### 危険度の判定基準と算出方法

##### 判定対象と除外条件

本文不明・省略表示・5,000文字超と、報道や被害報告、引用、冗談などの可能性を検出した候補は分母から外します。URL・メンションを除いて英字・かな・漢字を含まない投稿も対象外です。

例えば、確認済みの10件のうち本文未確認が2件、文脈保留が1件なら、危険度の判定対象は7件です。

##### 暫定表示と信頼度

1～4件は暫定表示です。文脈による除外数と本文未確認件数の合計が判定対象件数以上なら、判定できる本文がある場合も暫定表示です。本人の投稿や判定できる本文がない場合は理由を表示します。

信頼度は判定対象の件数に基づく目安です。暫定表示でなく、判定対象が20件以上なら「中」、それ以外は「低」です。

##### 攻撃表現と勧誘の重み

重みは侮辱0.3、威圧・侮蔑0.6、集団攻撃など0.8、暴露の脅し0.9、脅迫・自傷の強要・暴力の扇動1です。0.9以上は重大表現候補も表示します。

投稿では求人表現に連絡誘導が続く場合（重み0.7）、配布・当選に手数料の送金要求が続く場合（0.8）を検出します。正規化後の間隔は32文字以内で、句点・感嘆符・疑問符・改行をまたぎません。高額バイトやホワイトバイトと連絡誘導の組み合わせも対象です。

利益保証にDMやLINEへの誘導が続く場合（0.7）と、出金の条件として保証金・税金・手数料の振込や送金を求める場合（0.8）にも、同じ32文字の条件を使います。「必ずもうかる、詳細はDM」は候補になります。「必ずもうかる、詳細はDMという手口」は注意を促す説明とみて保留します。

表現の参考にしたのは警察庁の [闇バイトの注意喚起](https://www.npa.go.jp/bureau/safetylife/yamibaito/hanzaishaboshu.html) と [SNS型投資詐欺の事例](https://www.npa.go.jp/bureau/safetylife/sos47/case/sns-romance/investment/) 、金融庁の [投資勧誘に関する注意喚起](https://www.fsa.go.jp/ordinary/chuui/sns.html) 、Xの [信頼性に関するポリシー](https://help.x.com/ja/rules-and-policies/platform-manipulation) です。重みと距離はこのUserScript独自の設定です。

勧誘だけの投稿では、宛先の加点には先頭の他者へのメンションが必要です。注意喚起などは保留し、別の攻撃表現も検出した場合は採用した最大の重みだけを使います。

##### 計算式と加点条件

各投稿の最大の重み（検出なしは0）の平均×40と、全体の最大の重み×30を足します。

- 同じカテゴリが2件で5点、3件以上で10点。
- 検出期間7日以上、宛先や二人称あり、同じ先頭メンションへの検出2件以上、直近14日以内の検出で各5点を加えます。

四捨五入し、20%、40%、60%、80%で区分します。

#### 設定と再集計

Violentmonkeyのメニュー「要確認のしきい値」でしきい値を1～10点に変更できます。勧誘のしきい値と、危険度の確認件数を別々に保存します。

初期設定では、本人の投稿を画面で確認した順に100件まで集計します。

メニュー「危険度の表示設定・再集計」で確認件数を変更できます。

- 50、100、200件のいずれかを選ぶと、画面の内容から再集計します。
- 0を指定すると、危険度の集計を停止して結果を消去します。総ポスト数と1日平均は、取得できれば引き続き表示します。

#### データの取得・処理とプライバシー

同じプロフィール内のポスト、返信、リポスト、メディアの各タブ間で結果を引き継ぎ、別のページに移ると破棄します。投稿本文はメモリ内でのみ処理し、追加通信や自動スクロールはしません。

一覧から他の人のプロフィールを自動取得する通信や、自動ブロック、通報、アカウント情報の外部送信は行いません。

#### 判定の限界と注意事項

判定は目安で、スパムであることを確定できません。誤判定や見逃しがあります。

危険度は勧誘の点数とは独立した表現の目安です。少数の投稿や偏った表示順の影響を受け、否定、皮肉、伏字などで誤検出や見逃しがあります。確率、人格、違法性、将来の行動や安全性を示すものではありません。

数値User IDを確認できないため、アカウント単位の永続的な除外やIDからの登録日推定は行いません。他のScriptの安全マークや設定は移行されません。

#### 検証環境と検証状況

2026年12月12日の日本語・Darkテーマの保存HTML 5種から抽出したDOMと、架空のデータを使ったChromiumでの検証です。

ログイン中の𝕏、ChromeOS、Violentmonkey本体、AdGuard Browser Extension MV3との併用は未確認です。利用中のブラウザがViolentmonkeyに対応しているか確認してください。

#### 判定基準の参考資料

- 求人の参考資料は警察庁の [犯罪実行者募集情報の特徴](https://www.npa.go.jp/bureau/safetylife/yamibaito/tokutyou.pdf) （2024年10月25日）です。
- 攻撃の分類には X の [暴力的な言論](https://help.x.com/ja/rules-and-policies/violent-speech) と [攻撃的な行為](https://help.x.com/ja/rules-and-policies/abusive-behavior) を参照しました。

いずれも2026年12月12日（UTC）確認。重みや距離はこのUserScript独自の目安です。

## 関連情報

- [RepositoryのルートREADME](../README.md)
- [UserScriptディレクトリ](./)

## 参考資料

- [Tampermonkeyのドキュメント](https://www.tampermonkey.net/documentation.php)
- [Violentmonkeyのドキュメント](https://violentmonkey.github.io/)
