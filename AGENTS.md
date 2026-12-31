# Repository編集時の保護方針

- **正確性**：不正確な説明は削除せず、検証できた正確な内容に修正する。
  文脈と有用な情報を保持する。修正内容を検証できない場合は、
  その箇所を削除せず、不確かな点を報告する。
- **対象範囲**：ユーザーが依頼した範囲外の内容をすべて保持する。
  削除について明示的な承認がない限り、Markdownやカスタムフィルターを
  大幅に削除・短縮・統合・置換しない。
- **削除手順**：範囲を限定した削除依頼では、現在のファイル全文を基に作業し、
  指定された行やブロックだけを削除して、書き込む前に変更前後を比較する。
  無関係な削除や変更が差分に含まれる場合は、編集を中止する。
- **全文取得**：途中で切れた取得結果をファイルの置換内容として使用しない。
  ファイル全文を取得できない場合は、ファイル全体を置換しない。
- **最小修正**：現在のファイルに対して必要な箇所だけを修正する。既存の文書を
  記憶・要約・途中で切れたツール出力から再構成しない。
- **根拠**：事実・出典・設定・検証結果を捏造しない。技術的な記述は
  信頼できる一次情報と照合する。ユーザーが確認を依頼していない
  未検証の記述は変更せず、不確かな点を明示する。
- **差分検証**：Commit・マージ前に削除行を含む差分全体を確認し、
  無関係な内容が失われたり変更されたりしていないことを検証する。
  関連テストと内容消失防止検査を実行し、CIを通すためだけに保護を弱めない。
- **検査の限界**：行数の検査だけでは事実の正確さを証明できず、有害な書き換えもすべては検出できない。
  行数の純減だけでなく、置換内容の意味も確認する。検査に合格しても、
  削除や根拠のない事実変更が許可されたことにはならない。
- **文体**：日本語の文書を作成・修正する際は、日常の意思疎通で使う明確で自然な日本語を優先する。技術的な正確さと元の意味を保ち、不必要に硬い表現や機械的・定型的な言い回しを避ける。

## 学習者向けの説明

- **説明基準**：新規・更新の説明には、 [運用方針の文書作成基準](.github/REPOSITORY_GUIDELINES.md#学習者向けの文書作成) を適用する。説明を集約する場合も、適用条件、例外、出典、検証記録を保つ。

## AdGuard Custom Rulesへの新規ルール収録

- 対象ページのURL、対象要素のHTML、AdGuard Custom RulesのURLが提示されたら、対象のルールを作成し、指定されたAdGuard Custom Rulesの適切なセクションに収録する依頼として扱う。
- AdGuard公式ドキュメントと公式フィルタの実例を優先し、対象ページのHTMLと既存ルールを確認する。対象要素を必要な範囲に絞り、他の要素や機能への影響を確認する。
- `$path` によるURLパス指定は原則として使わない。

### 新規ルール収録時の例外

- ユーザーがAdGuard Custom Rulesへの新規ルール収録を依頼した場合は、ルール作成、Branch作成、Commit、PR作成、Squash merge、mainへの反映確認までを許可された作業範囲とし、工程ごとの再承認は不要とする。
- 対象サイトを限定した新規ルールの追加と関連コメント、同一CommitでのJSTのVersion更新に限り、既存ルールの削除・置換を伴わないことを全文比較で確認する。
- GitHub連携で専用ScriptやローカルLint・Testを実行できない場合は、上記の条件を満たす新規収録に限り、Contents APIでの書き込みとPR作成を許可する。実行可能な検査は実施し、省略した検査と理由をPRに記録する。
- GitHubの必須Check・必須Review・承認・Branch保護は維持し、通常のMerge APIを使用する。必須ではない検査の省略は、ユーザーが明示的に許可した範囲に限る。検査失敗を成功として扱わず、既知の不具合は修正する。
- マージ後はmainの全文と差分、Merge Commit、取得可能なCI結果を確認し、未実施・未確認の検証を報告する。この例外は既存ルールの削除・置換、DNSルール、Workflowや保護設定の変更には適用しない。

## AdGuardルール削除前の確認

- 標準AdGuard Custom Rulesの削除は、ユーザーが依頼済みでも、先に
  `AdGuard Custom Rules/README.md` の2段階の承認登録手順を実施する。
  比較元のmainに承認があることを確認し、削除と同じ変更で承認を消費する。
- Git CLIではHookを有効にし、Commit前に
  `python scripts/check_adguard_user_rule_edit.py --staged` を実行する。
  GitHub API / Web UIではHookが動かないため、最新mainから作業し、書き込み前に
  `python scripts/check_adguard_user_rule_edit.py --base-ref origin/main` を実行する。
  `--allow-rule-removal` の指定だけではCIの承認にならない。
- 反映後は該当Commitの品質検査結果を確認する。失敗Runの再実行は当時の
  Commitと比較元を使うため、後からの承認登録だけで過去の違反は解消しない。

## AdGuardルール編集時のVersion更新

- `AdGuard Custom Rules` と `AdGuard DNS Custom Rules` の内容を変更する場合は、同じCommitに `! Version: YYYYMMDDHHMM` の更新を含める。日時は日本標準時を使う。
- Git CLIでは `git add` 後、Commit前に `python scripts/check_adguard_version_timestamp.py --staged` を実行する。Hookは `npm run hooks:install` で有効にする。
- GitHub APIなどHookが動かない編集では、最新Branchのファイル全文を取得し、ルールとVersionを同じ書き込みに含める。PR作成前にCommitの差分で両方の変更を確認する。
- PR作成後は `AdGuardのVersion日時検査` の成功を確認する。後続CommitでVersionだけ更新しても、先行Commitの更新漏れは解消しない。検査を無効化して通さない。

- 過去のCommitからの復元、コメント・Source・並び順の変更でも同じVersion更新要件を適用する。復元元のVersionや編集前のVersionを保持したまま自動更新に委ねない。書き込み前に候補内容のVersion更新を確認し、更新漏れがあればCommitを作成しない。

## GitHub APIでのAdGuard編集前検査

- Git Data APIでCommitを作成する場合は、親Commitと候補Treeを固定し、Commit作成・Branch更新前に `python scripts/check_adguard_version_timestamp.py --base PARENT --tree TREE` と `python scripts/check_adguard_user_rule_edit.py --base-ref PARENT --tree TREE` を実行する。
- 両方の検査に成功した同一TreeだけをCommitに使用する。候補Treeの検査を実行できない連携では、対象フィルターの書き込みを保留し、検査可能な環境で再開する。Contents APIの直接書き込みで検査を省略しない。 ただし、上記の「新規ルール収録時の例外」の条件を満たす場合は、その手順に従う。

## NG Word Regex for ChMateのVersion更新

- ChatGPT Chat / Work / Codexを含むすべての編集で、対象TXTの正規表現やコメントを変更するときは、同じCommitに現在のJST（Asia/Tokyo）の `! Version: YYYYMMDDHHMM` を含める。既存の1行だけを更新し、本文の順序・条件・Metadata・リンクは維持する。
- 内容変更がなければVersionだけを更新しない。同じ分の編集では同じVersion値を許容する。
- Git CLIでは `git add` 後に `python scripts/check_chmate_version.py --staged` を実行する。API / Web UIではHookが動かないため、内容とVersionを同じ書き込みに含める。PRの品質検査の成功を確認する。
- 詳しい同期方法と保証範囲は [CONTRIBUTING.md](CONTRIBUTING.md) のChMateの説明に従う。

## Branch保護の確認

- 現在の連携では、Branch protection詳細APIの403解消を通常作業の完了条件にしない。
  `CONTRIBUTING.md` の「現在の連携で行うマージ前の確認」に従い、通常のBranch APIとPRの検査結果を確認する。
- 保護の有無を取得できない場合や、保護ありで必要な条件が不明な場合はマージを保留する。
  既存のCI・Review・承認を省略せず、管理者による回避・強制マージや保護設定の緩和は行わない。

## Codex Review中断時の代替検証と作業継続

- Codex Reviewが利用上限・トークン不足でキャンセルされたことを、対象SHAのBotの報告または実行記録で確認する。原因不明、実行中、指摘あり、Security Review未完了は同じ扱いにしない。
- 中断を承認や指摘なしとして扱わない。Reviewの再依頼を繰り返さず、ChatGPT Chat / Workなど利用可能な別の実行主体が最新SHAの差分を独立して査読し、既存のCI・Lint・Test、削除承認、未解決指摘、必要な承認、競合、保護設定を確認する。
- 代替査読の実施主体、対象SHA、確認範囲、根拠、指摘、検証結果、未確認事項をPRに記録する。必須ReviewやSecurity Review、GitHubの必須Checkを回避しない。条件を満たす場合は既に許可された範囲でSquash mergeを継続し、条件不足の場合は独立した作業を続けて次回に引き継ぐ。
- マージ後の差分・Commit・mainのCI・関連Workflowを確認し、修復対象のIssueは解決を検証してからCloseする。未マージのPRや未解決のIssueを利用上限だけを理由にCloseしない。
- 専用のCommit日本語化Workflowの自動マージ条件は維持する。代替査読による通常のマージ経路でも翻訳承認を省略しない。

## Codex Code Reviewの言語

- GitHub上のCodex Code Reviewの指摘・要約・説明・重大度の評価・修正案は、自然な日本語で記述する。
- 正確さのために必要なコード識別子・ファイルパス・コマンド・ログ・引用したエラーメッセージは原表記を保持する。
- この言語方針を、自動Pull Request Reviewと`@codex review`で依頼されたReviewの両方に適用する。

## エラー報告の言語

- エラー報告のtitleは、対象と発生した問題が分かる自然な日本語で記述する。
- 本文の説明も日本語にし、コード識別子・ファイルパス・コマンド・原文のエラーメッセージは保持する。

## Commit・Pull Requestの言語と確認

- **適用範囲**：この方針は、このRepositoryでChatGPT Chat / Work / Codex / GitHub連携 / その他の自動編集機能を通じて作業する場合の共通の必須方針とする。運用とツールの制約は[CONTRIBUTING.md](CONTRIBUTING.md)も参照する。

### titleとbodyの表記

- 新しく作成するCommit messageとPull Requestのtitleおよびbodyは、必ず日本語で記述する。変更内容・目的・理由などの一般説明は、自然で簡潔な日本語にする。英語のみの定型メッセージをそのまま採用しない。
- 作業環境、使用ツール、通常のCommit、追加修正、競合解消、Revertなどの違いを理由に、この方針を省略しない。文章やコードの提案だけの場合も、提示するCommit message案に適用する。
- IT業界で英語が一般的な技術用語・製品名・機能名・プロジェクト名・コード識別子は、正式または一般的な英語表記を優先する。
- `AdGuard Browser Extension MV3`、`AdGuard Custom Rules`、`AdGuard DNS Custom Rules`、`uB-filter-by-kdroidwin (AdGuard Optimized)`、`UserScript`、`NG Word Regex for ChMate`、`Markdown Notes`は固定の正式表記として維持する。`GitHub Actions`、`Workflow`、`Commit`、`Pull Request`、`PR`、`Issue`、`Branch`、`Repository`、`README`、`CI`、`Lint`、`Test`、`Script`、`API`、`Version`、`AGLint`、`Markdownlint`、`GitHub`、`AdGuard`、`uBlock Origin`なども英語表記を優先する。
- ファイル名、ディレクトリ名、コマンド、設定キー、Metadata key、URL、Branch名、Commit hashなどは原表記を維持する。
- 「修正」「追加」「更新」「自動更新」「変更履歴」「生成処理」「構文検査」「回帰テスト」「設定」「説明」など、自然な日本語で表せる一般説明は日本語にする。技術用語が英語であることを、説明全体を英語で書く理由にしない。「日本語による変更内容の説明 + 正式な英語の技術用語」を必須とし、英語のみのCommit titleは許可しない。Chat / Work / Codexのいずれを経由した編集でも厳格に適用し、ツールの自動生成文も作成前に日本語へ修正する。
- 表現を整えるために、変更内容や確認していない理由を作り足さない。

適切な例：

- `Markdown Notes のVersion自動更新処理を修正`
- `AdGuard Custom Rules にGoogleニュースの非表示ルールを追加`
- `GitHub Actions のWorkflowで発生するエラーを修正`
- `UserScript の設定画面を更新`
- `mainとの競合を解消`
- `誤ブロックを引き起こした変更をRevert`

避ける例：`Update README.md`、`Fix workflow`、`Add filters`のように、変更内容を具体的な日本語で説明できるのに英語の定型文をそのまま使うこと。

技術用語を維持する例：`Markdown Notes のVersionを更新`、`uB-filter-by-kdroidwin (AdGuard Optimized) を更新`、`AGLint の設定を修正`。

### 作成・マージ前後の確認

- Commitを作成する前に、実際に使用するtitleとbodyがこの方針に従っているか確認する。ツールが英語の文面を提案・自動生成した場合も、採用前に確認し、編集可能な一般説明を日本語にする。
- Commit直前に、titleの変更内容の説明が日本語であること、技術用語を不自然に翻訳していないこと、正式表記を維持していること、変更内容が具体的かつ簡潔であること、`Fix` / `Update` / `Changes`だけの曖昧なtitleでないことを確認する。不適合なら作成前に修正する。
- Pull Requestのtitleとbodyも同様に確認する。
- マージする場合は、選択したマージ方式で最終的に残るCommit messageを確認し、編集可能なtitleとbodyを日本語にする。Squash mergeでは、Pull Requestのtitleだけでなく、最終的なCommit messageのbodyも確認する。
- 自分が作成したBranch内のCommitがmainに残る方式では、それらのCommit messageも確認する。ただし、既存履歴の書き換えに関する制限は守る。
- mainへの反映まで依頼された場合は、反映後に取得できる実際のCommit messageを確認する。画面上の説明や作業報告が日本語であるだけで、Commit履歴も日本語になったと判断しない。

### 既存履歴・自動生成処理・報告

- この方針だけを根拠に、既存Commitの履歴書き換え、amend、rebase、force pushを行わない。既存履歴の日本語化は、別途明示的に許可された範囲で行う。
- 既存のコード、設定、Workflow、コメント、参考リンクなどを無断で削除しない。
- GitHub ActionsやBotなどの自動Commitも修正対象として依頼された場合は、生成元を確認し、技術用語や識別子を保持して、日本語のCommit messageを生成するよう最小限修正する。
- この指示が適用されない手動操作や外部ツールの出力まで、自動的に日本語へ統一できるとは説明しない。
- ツールの制約などでCommit messageを指定・確認できない場合は、その制約と未確認の範囲を明記する。実行していないCommit、push、マージを完了済みとして報告しない。
- 最終報告は日本語とし、作成したCommitのhashとtitle、mainへの反映状況、実際のCommit messageの確認結果を簡潔に示す。Commitを作成していない場合は、その旨を示す。
- `npm run hooks:install`でCommit Hookを有効にできる。既存のHookとCIによるCommit title検査だけでは、この方針全体への準拠を保証できないため、titleとbodyの内容も確認する。

## GitHub連携での変更確認と完了報告

- GitHubへの書き込み前に最新の対象ファイル全文とBlob SHAを取得し、変更前後のdiffを確認する。既存行の削除・置換がある場合は、明示された許可範囲と照合し、許可外の変更があれば書き込まない。
- 書き込みAPIの成功応答だけで完了とせず、作成したCommit・Pull Request・変更ファイルをGitHubから再取得し、実際のSHAと差分を照合する。番号やSHAを推測して報告しない。
- CIは対象のCommit SHAに紐づくCheck Run・Workflow Runの結論を確認する。Status APIの空配列、Run未検出、実行待ち、失敗は「CI成功」と扱わない。取得手段に制約がある場合は未確認として残す。
- マージ前に承認・Review・必須CI・差分を確認し、マージ後はMerge Commit、mainへの反映、対象SHAのCIをそれぞれ独立して確認する。GitHubの応答で確認できた工程だけを完了済みと報告する。
- この手順は既存の品質検査・内容消失防止Test・Squash merge検証を置き換えない。新しいWorkflowを追加する前に既存の検査と重複しないか確認する。

## ソフトウェアで使用するファイルへのリンク

- フィルタ、UserScript、NG Word Regex for ChMateなど、ソフトウェアへの購読・登録・コピーに使うファイルへのリンクはRaw URLに統一する。GitHubのファイル表示画面へのリンクを購読・登録用に案内しない。
- 本Repositoryの配布ファイルには、原則として `https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/` 配下のURLを使う。既存のRaw形式の更新URLは、参照先と互換性を確認せずに変更しない。
- README、手順書、ディレクトリ、原典のソースコードや行番号を参照するリンクは、用途に適した通常の表示URLを維持する。

## Repository内の表記

- 以下の表記方針をRepository全体の本文・見出し・コメント・表示文言・生成元・生成物に適用する。公式原文・公式UI名・検証用の原文引用・互換性に関わる識別子は保持する。

- 本文の説明は読みやすさを優先して原則として日本語で記述する。
- 本文の記述内にハイパーリンクがある場合は、可読性を確保するため、ハイパーリンクの前後に半角スペースを挿入する。
- 日本語の本文では、全角コロン「：」の直後に半角スペースを入れない。直後にハイパーリンクが続く場合も同様とする。
- 今後の記述では、区切りのスラッシュに全角の「／」を使わず、半角スラッシュの前後に半角スペースを入れた「 / 」を使う。URL・ファイルパス・コード識別子など、構文や互換性に関わるスラッシュは原表記を維持する。
- IT・ソフトウェア開発・GitHub・コンテンツブロック等で英語表記が一般的な用語、製品名、機能名、プロジェクト名、ディレクトリ名、ファイル名、コード識別子は、無理に日本語化せず英語表記を優先する。
- 特に`AdGuard Browser Extension MV3`、`AdGuard Custom Rules`、`uB-filter-by-kdroidwin (AdGuard Optimized)`、`UserScript`、`NG Word Regex for ChMate`、`Markdown Notes`は正式な英語表記を維持する。
- 製品名・コード識別子・コマンド・設定キー・Metadata key・URL・ファイル名・ディレクトリ名・購読先Pathは、仕様と互換性を保つため原表記を維持する。公式文書・公式UI・Upstreamに正式表記がある場合は、その表記を優先する。
- `品質検査`、`自動更新`、`変更履歴`、`生成処理`、`構文検査`、`回帰テスト`、`設定`、`説明`、`注意事項`など、自然な日本語として読みやすい一般説明まで機械的に英語化しない。
- UserScriptの日本語表示名には`@name:ja`を使い、更新時の識別に使われる既存の`@name`と`@namespace`は維持する。
- ライセンス原文、公式Changelogの原文ミラー、検証用の原文引用は保持する。
- MV3対応のAdGuardブラウザ拡張機能の名称は`AdGuard Browser Extension MV3`に統一する。本文・見出し・リンクの表示名・コメント・生成元にも適用し、公式原文の引用、URL、互換性に関わる識別子は保持する。
- 固定名称は`python scripts/check_repository_terminology.py`でも検査する。公式UI名と旧表記を拒否するTestの入力値は保持し、一般説明の自然な日本語は一括置換しない。
- 自動生成する表示・Commit message等は、生成済みファイルだけでなく生成元も同じ表記方針へ修正し、次回のUpdateでも表記を維持する。

## Codexによる作業の継続と再開

- 開始時に対象Branch、変更範囲、依頼された最終工程を記録する。マージ後検証まで依頼された場合は、調査、最小修正、検証、差分確認、Commit・Push、PR作成・更新、指摘やCI失敗への対応、Squash merge、反映確認を続けて行う。同じ範囲の作業を工程ごとに再承認の対象にしない。
- 個別に許可されていない既存内容の削除、範囲外の大規模変更、重大な仕様変更、保護の緩和、履歴改変、権限・公開設定の変更、指示の矛盾や権限が不明な操作は停止する。対象・理由・影響をまとめて確認し、独立した検証は続ける。実行環境の承認とRepository固有の削除承認も尊重する。
- PR作成前は作業記録に、作成後はPR本文の作業記録欄に、許可された範囲と最終工程、Branch、比較元と先端SHA、検査コマンド・結果・Run URL、残る条件、次の操作を残す。認証情報は記載しない。再開時は実際のPR・Branch・Runと照合し、成功済みの書き込みや検査を重ねない。
- 独立した検査は並列に実行する。検査結果を再利用するには対象SHA、比較元、設定、依存関係、検査範囲が一致することを確認する。変更の影響が不明なら再検査する。必須CIは毎回GitHub上で結果を確認する。
- CI失敗時は対象Runとstepのログを確認する。一時的な通信障害なら同じ条件での再試行は1回までとし、再発時は記録して止める。書き込みがタイムアウトした場合は先に反映状態を照合する。承認待ち、権限不足、検査失敗、未起動は完了として扱わない。
- マージ前は [CONTRIBUTING.md](CONTRIBUTING.md) の「現在の連携で行うマージ前の確認」に従う。既存の翻訳対象PRでは専用Workflowに処理を任せる。他のPRでは、GitHubが必要な全条件を強制できる場合に限り、許可済みのSquash方式でAuto-mergeまたは指定のMerge queueを使う。利用できない場合は、最新の条件・差分・レビューを確認して検証済み先端SHAを指定し、通常のSquash mergeを行う。
- マージ後はGitHubからマージSHAと最新mainを取得する。確認済みPR先端と比較元の差分が実際のマージ差分と一致するか、下記のScriptで確認する。差分が一致しない場合は内容を個別に調べる。Commit message、対象SHAのmain向けCIと関連Workflowの結果を別途確認し、未完了のRunがあればそのURLと状態を記録する。
- 効果測定には開始・完了時刻、ユーザーへの追加確認、プラットフォーム承認、再試行、重複検査、中断回数、マージ後検証結果を作業記録に残す。履歴を取得できない項目は「測定不可」とする。

```bash
git fetch origin main
python scripts/verify_squash_merge.py "$PR_MERGE_BASE" "$PR_HEAD" "$MERGE_SHA" origin/main
```
