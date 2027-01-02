# PRのCommit日本語化と自動マージ

同じRepository内のPRで英語のCommit messageやPR説明を検出した場合に、Argos Translateで日本語へ翻訳し、翻訳内容の確認・Codex Review・品質検査の成功後に日本語のCommit messageでSquash mergeするWorkflowです。

mainに記録済みのCommitは書き換えません。PR作成後からマージまでを自動化します。Branchへのpushだけで新しいPRを作成する機能はありません。既存の自動更新Workflowによるmainへの直接pushも変更しません。

翻訳内容の承認に加え、GitHub側のWorkflow実行承認やCodex Reviewの再依頼が必要になる場合があります。完全無人でのマージを保証するものではありません。

## 初回設定

1. Workflowの `translate-review-merge` Jobは、翻訳要否の判定用に先に `markdown-it-py` を導入し、翻訳エンジンが必要になった時点でCPU版`torch==2.16.0+cpu`と`requirements-translation.txt`のArgos TranslateをRunnerへ導入します。外部の有料翻訳APIは不要です。既存のSecret `OPENAI_API_KEY`は削除しません。
2. Settings → Actions → Generalで、ActionsによるPRへの書き込みを許可します。`translate-review-merge` Jobは`contents: write`、`pull-requests: write`、`actions: write`、`checks: read`、`statuses: read`を使用します。Issueを扱う `maintenance-handoff` と `report-incident` の両Jobには、それぞれ `contents: read` と `issues: write` が設定されています。RepositoryやOrganizationの上位ポリシーで禁止されている場合は、その設定も確認してください。
3. CodexのGitHub連携で、このRepositoryのCode Reviewを有効にします。`@codex review`への応答と利用枠が必要です。このWorkflow自体はCodexの接続・契約・利用枠を設定できません。
4. GitHubでSquash mergeを許可します。GitHubのAuto-merge機能の有効化は不要です。Workflowが条件を確認して、期待するSHAを指定したMerge APIを呼び出します。Branch保護・Rulesetは変更も回避もしません。

翻訳ライブラリは`argostranslate==1.11.0`、モデルは公式Indexの英語（`en`）→日本語（`ja`）Version `1.1`です。モデルの要求Argos Versionは`1.1`です。`COMMIT_TRANSLATION_MODEL`は使用しません。公式配布URLから取得し、固定SHA256と言語・Versionを照合してからインストールします。中間言語への自動切替は行いません。

公式配布URLの取得にはUser-Agentを明示します。GitHub-hosted runner上で配布物のMetadata・README・SHA256を確認し、`.github/argos-model.json`に固定しました。SHA256は`16300cc4eaa85320520cabcf433b63d01be40ef6966251de72043a083408f716`です。取得失敗や不一致を別モデルへの切替やOpenAI APIで補わず、停止します。

ライセンスは、Argosの開発者による [公式Issue #76の回答](https://github.com/argosopentech/argos-translate/issues/76) に基づき、Argosプロジェクトのモデル学習成果についてMIT / CC0として確認しました。配布物のREADMEにはOPUS、Wiktionary / Wiktextract、Stanzaと学習データの出典が記載されています。英日モデル個別のライセンス表記不足を扱う [未解決Issue #507](https://github.com/argosopentech/argos-translate/issues/507) は残っており、READMEにライセンスが明記されたとは説明しません。学習データや同梱物の権利まで一律にMIT / CC0とする判断ではありません。配布物の再配布は行わず、Runnerが公式配布先から取得します。

Version 1.1に同梱されたStanzaの重みは、現在のStanzaとの互換性に問題があります。重みを書き換えたり、最新版の別モデルを暗黙に取得したりせず、文分割にはspaCyの`blank('en')`とルールによる`sentencizer`を使います。翻訳の学習済みモデルは固定したArgosの英日モデルだけです。翻訳開始後に外部通信を行わないことを専用CIでも検査します。推論・文分割に使うCTranslate2、SentencePiece、spaCyのVersionも`requirements-translation.txt`で固定しています。

モデル実物の確認記録は [公式配布物の検証Run](https://github.com/Red-Frame-X/Prototype/actions/runs/42447418170)、文脈・表記保護・通信禁止・PR title/bodyとCommitの実翻訳確認は [実モデル検証Run](https://github.com/Red-Frame-X/Prototype/actions/runs/42448065454) で参照できます。`Update README.md`→`README.mdの更新`、`Fix GitHub Actions configuration`→`GitHub Actionsの設定を修正`、`Do not remove existing tests.`→`既存のテストを削除しないでください。`を確認しました。これらの代表例の成功で、任意の文章の意味の正確性まで証明されたとは扱いません。マージ前の翻訳内容の確認は引き続き必須です。

## マージを行わない実モデル検証

`Argos英日モデルの実物検証`は、翻訳関連ファイルを変更したPRでGitHub-hosted runner / Python 3.12上に起動します。権限は`contents: read`だけで、checkoutの認証情報も保持しません。公式モデルの取得・SHA256・Metadata・README、実翻訳の代表例、表記保護、既存日本語、日英混在、PR title/bodyとCommitの翻訳結果の検査を行います。PR・Commitの更新、Review依頼、マージは行いません。

ローカルで同じ検証を行う場合は、CPU版torchと`requirements-translation.txt`を導入し、空の専用ディレクトリを`ARGOS_PACKAGES_DIR`へ設定して`python scripts/test_argos_model.py`を実行します。公式配布先へのHTTPS通信が必要です。`ARGOS_MODEL_PROVIDER=OPENNMT`、`ARGOS_CHUNK_TYPE=STANZA`、`ARGOS_DEVICE_TYPE=cpu`はWorkflowと同じ値を使います。`STANZA`はArgosの初期化経路を固定する指定で、実際の文分割は上記のルールへ置き換えます。

## 処理の流れ

1. 5分間隔に設定した定期実行、品質検査完了、または手動実行で開いているPRを確認します。定期実行の開始時刻はGitHubの混雑で遅れることがあります。
2. 同じRepository内にあり、作成者が書き込み権限を持ち、mainを対象とする通常のPRを選びます。Fork、Draft、Bot作成のPR、main自体は対象外です。
3. PRの全Commit messageとPR title/bodyの英語の一般説明をRunner内のArgos Translateで日本語へ翻訳します。日本語、登録済みの正式な製品名・技術用語、固有名詞とみられる表記、識別子、Version、URL、Issue参照、コードを一時識別子に置き換え、文全体の文脈を保ったまま翻訳してから原表記を復元します。識別子の欠落・重複・変更、未翻訳の一般説明、未完結のコードブロックは停止条件です。Markdownの行構造・引用とConventional Commitsのprefixも保持します。未知の名前の判別や全文章の意味の正確性を機械検査だけでは保証できないため、適用後の翻訳前後の記録を確認します。判別しづらい製品名・識別子はCode spanにしてください。本文・差分・Secretを外部の翻訳APIへ送りません。
4. Markdownのコード範囲はVersionを固定した`markdown-it-py`のCommonMarkパーサーで判定します。リスト内のフェンスと、リスト外の字下げ付きコードを区別し、Task listの`[x]` / `[X]` / `[ ]`も原表記のまま保持します。翻訳対象のSHAと件数、titleの表記、URL・Issue参照・Code spanを照合します。Git objectだけを処理し、PR側のコード・Hook・Artifactを特権Jobで実行しません。
5. 全Commitのtree・著者・日時・親の順序を保持してBranchを更新します。`--force-with-lease`で同時更新を保護します。書き換えたCommitとその後続CommitのSHAは変わり、既存の署名は取り除かれます。翻訳前後とSHA対応はPRのBot Commentへ記録します。
6. 次の実行で最新SHAへの`@codex review`を依頼し、品質検査Workflowを`workflow_dispatch`で起動します。`GITHUB_TOKEN`によるBranch更新でも再検証を省略しません。通常のPR検証と同じ比較範囲で検査します。
7. 最新SHAのCodexの機械可読状態が完了・指摘なしであり、対象PR番号とSHAをrun-nameに含む専用の品質検査が成功し、他のCheck・Statusが成功していることを確認します。同じSHAでも通常の手動実行や別PRの検証結果では代用しません。未解決のReview thread、変更要求、競合、Draftへの変更、SHAやPR説明の変更がある場合はマージしません。
8. 書き込み権限を持つ人が翻訳前後の全文章・情報・意味・正式表記を確認し、Botが提示する`/approve-commit-translation <fingerprint>`だけを単独のCommentに記述します。fingerprintは最新SHA・PR title/bodyに結び付き、更新後の古い承認やBotの承認は認めません。この確認がなければ自動マージしません。既存のCodex Review・CI条件もすべて必要です。
9. 日本語のPR title/bodyを最終Commit messageに指定してSquash mergeします。マージ後の実際のCommit messageを照合し、Version自動同期とmainの品質検査を明示的に起動します。mainの検証にはマージ直前のSHAを渡し、通常のpushと同じ比較範囲とVersion検証条件を適用します。

日本語化が不要なPRを新たに自動マージの対象には加えません。日本語化済みのPRに追加Commitが入った場合は、最新状態から翻訳と検証をやり直します。

## 停止する場合

Repository Variable `COMMIT_JA_AUTOMATION_ENABLED`を`false`にすると、翻訳・レビュー依頼・マージを停止します。再開するには`false`以外に変更します。

特定のPRだけを確認する場合は、Actionsの「PRのCommit日本語化とレビュー後の自動マージ」を手動実行し、`pr_number`にPR番号を指定します。空欄なら開いているPRを確認します。`dry_run`は手動実行では既定で`true`です。このモードでは翻訳前後をJSONでログに表示し、push・PR更新・Comment投稿・Review依頼・CI起動・マージを行いません。取得・整合性・翻訳検査が失敗した場合はテストモードも停止します。定期実行にはこの入力は適用されず、既存の実行経路を維持します。

## 待機・失敗時の扱い

`GITHUB_TOKEN`でCommitを書き換えた後、`pull_request`の`opened`・`synchronize`・`reopened`によるWorkflowは、GitHub側の実行承認待ちになる場合があります。Runの`action_required`と、PR画面の「Approve workflows to run」を確認してください。書き込み権限者が差分を確認して実行を承認し、必要な検査を完了させます。これは翻訳内容を承認するCommentとは別の操作で、専用の`workflow_dispatch`品質検査が成功しても、その承認を代行したことにはなりません。マージ状態が`clean`でなければ、既存のWorkflowは保留します。

Botが`@codex review`を投稿しても、最新SHAのReviewが開始されず、要約に以前のSHAだけが残る場合があります。通常のユーザー権限で`@codex review`を再依頼し、最新SHAの完了・指摘なしを確認してください。古いSHAのReviewや通常の手動検査を、専用の最新SHA検証の代わりに使いません。

これらの外部連携による待機を、CI・Reviewの省略、マージ条件の緩和、無条件の成功扱いで回避しません。画面操作やReviewの再依頼ができない場合は、確認できた段階までを部分検証として報告します。

- モデル未確認、モデルの取得・hash・Metadata検証失敗、翻訳処理失敗、翻訳結果の欠落・不正、取得失敗、同時pushの検出はエラーにします。他のPRの確認は継続します。
- 翻訳の対象は1～100 Commit、入力JSONは120,000 bytesまでです。翻訳前後のレビュー記録がCommentの上限に収まらない場合も、省略せず停止します。
- 品質検査やCodex Reviewが未完了の場合は、次回実行で再確認します。CI失敗やCodexの指摘を無視してマージしません。
- Codexの指摘に対して、ファイル内容を自動修正する機能はありません。修正Commitが入ると、新しいSHAで翻訳・レビュー・品質検査をやり直します。
- Codexへの依頼はSHAごとに1回です。利用枠不足や連携の問題を直してもレビューが再開しない場合は、PRで`@codex review`を再依頼してください。Commentの形式が将来変わった場合は、成功扱いにせず待機します。
- 品質検査Workflow自体を変更するPRは、自動マージしません。通常のレビューとマージで確認します。このWorkflowの導入前から開いていたPRも、最新mainの品質検査Workflowを取り込む必要があります。
- 初回設定後の実際のArgos翻訳・Codex Review・CI・マージが完了するまでは、全自動経路の稼働確認は完了していません。Secretの登録や外部サービスの有効化を、Workflowを追加しただけで完了したと判断しないでください。

## PR #261の翻訳誤停止と回帰検証

Run [42530138140](https://github.com/Red-Frame-X/Prototype/actions/runs/42530138140) は、
PR #261が開いていた時点で既定Branchの`ddd87c10`を取得し、翻訳直後の検証で停止しました。
PRのtitle・body・Commit messageは日本語でしたが、日本語に隣接する`README.md`を
Unicodeの単語境界では完全に保護できず、拡張子`.md`がArgosへ渡っていました。
固定英日モデルによる再現では日本語を含まない結果が返り、空・不正・未翻訳の検証条件に該当しました。
元Runには入力・訳文の記録がないため、当時の訳文そのものを確認できたという意味ではありません。

PathをASCIIの境界・文字集合で先に保護し、未登録の固有名詞の境界もASCIIで判定します。
本文中のRunner・Secret・cache・bodyと
検証用コマンドの表記も保護対象へ追加しました。日本語が含まれるという理由だけで行全体を
翻訳対象外にはせず、残った英語の一般説明は従来どおり翻訳・検証します。
失敗時は本文や訳文を出さず、title・body・Commit messageのどの項目で停止したかを記録します。

実入力は`tests/fixtures/pr261-japanese-translation.json`で保持し、Unit Testと
固定実モデルの検証で原文の完全保持を確認します。英語説明、部分翻訳、参照破損、
モデル失敗の既存Testを維持し、終了済みPR・処理中の終了・重複実行のTestも追加しています。

## Git trailerの保護漏れと継続検証

2026年11月9日の調査では、`Co-authored-by: Alice Example <alice@example.com>`と
`Signed-off-by`のキー・メールアドレスが部分的に分割され、翻訳器へ渡ることを再現しました。
分類は保護対象の取りこぼしと翻訳処理の停止です。実際の過去Runでこの問題が
発生したことや、当時の日本語訳は確認していません。再現Testの入力を実障害の訳文として扱いません。

Git公式の基本構文に従い、空行に続く末尾の`key: value`と継続行をブロック全体で
保護します。ただし、`Note: ...`等の一般説明を未翻訳のまま残さないよう、
`Co-authored-by`のようにハイフン付きのkeyを含むブロックに限定します。
コードブロックの判定を優先し、本文の説明まで一括で保護しません。
翻訳後の検証でも元のtrailer末尾との完全一致を要求し、キー・著者・メールアドレス・
重複・改行を保持します。ハイフンのないkeyだけのブロック、独自の区切り文字や
Git設定によるtrailer構文の拡張は対象外です。

回帰Testは日本語本文の無変更、英語説明の翻訳、複数・重複trailer、日本語の名前、
継続行、CRLF、trailerの改変・欠落・追加の拒否を検証します。
一般説明の末尾を保護しないTestと、空白行が100行続く不一致入力を5秒以内に
判定するTestも追加しています。空白だけの行を継続行に取り込む正規表現の
曖昧さを除き、Codex Reviewで指摘された指数的なバックトラックを防ぎます。
`scripts/test_argos_model.py`にも英語Commitとtrailerの組み合わせを追加し、
既存の固定モデルCIで実翻訳と原文保持を確認します。モデル・辞書・依存Versionは変更しません。

調査した経路は次のとおりです。

- `japanese-commits.yml`は既定BranchのScriptと固定Argos依存を導入します。
  `automate_japanese_commits.py`がPR title・body・各Commit messageを取得し、
  `argos_commit_translation.py`でMarkdown・技術表記・日本語を保護して行単位に翻訳し、
  保護識別子の一致と未翻訳を検証して復元します。最終検証後、変更のあるPRにだけ適用します。
- 翻訳の承認、最新SHAのCodex Review、品質検査、他のCheck、競合・未解決指摘の確認後に
  PR title・bodyをSquash messageとして明示指定し、マージ後の実messageを照合します。
  手動マージにはこのScriptの検証が自動適用されないため、確定前の確認が必要です。
- Workflowのname・run-name・Step表示と、自動更新のCommitは各Workflowに日本語を
  直接指定しています。Job ID・Step ID・式を翻訳する別の処理はありません。
  Chat / Work / Codexの作成方針は`AGENTS.md`、HookとCIのtitle検査は
  `scripts/check_commit_titles.py`です。これらはArgos翻訳器とは役割が異なります。

今後の不具合は、原文・実際の結果・RunとSHA・分類・原因・公式根拠・対応Testを
この文書と回帰Testへ追記します。一般説明の意味保持は識別子の一致だけでは保証できないため、
翻訳前後の比較と人による承認を維持します。

## GitHub Actionsの式の保護と翻訳品質の継続確認

2026年11月9日の追加調査では、Code spanの外にある式
`${{ github.event_name == 'pull_request' }}`が単語単位に分割され、演算子や
文字列が翻訳器へ渡ることを確認しました。これは前処理の保護漏れです。
過去Runでの破損や当時の訳文は未確認です。
単一行の式全体を翻訳前に保護し、復元後も出現数を含めて完全一致を要求します。
式内の文字列にある`}}`と`''`は区切りと混同しません。未完結・複数行の式は
推測で補わず停止します。Code span・コードブロック内は従来どおり原文を保持します。
固定Argosモデル、依存Version、承認、Codex Review、CI、マージ条件は維持します。

回帰Testでは式の完全保持、周囲の英語説明の翻訳、日本語文面の無変更、式の変更・
欠落・重複の拒否、未完結時の停止を確認します。固定実モデルの検証にも同じ入力を
追加します。Mockによる前処理検証と実モデルによる翻訳品質の検証は区別します。
引用文字列の照合を確定し、大量の引用符を含む不一致入力でも指数的な
バックトラックを起こさないことを、別プロセスの5秒制限付きTestで確認します。
追加した実モデル入力`Fix`と式の組み合わせでは、保護後の応答に日本語がなく、
既存の`Fix`の固定表現を適用する前に検証が停止しました。既存の固定表現を
日本語検証より先に適用し、式だけを伴う変更説明にも使えるようにします。
空の目的語・残った英語説明・保護識別子の破損は引き続き拒否します。

訳語はGitHub Docsの英語版・日本語版、Git公式文書、対象製品の公式資料の順に
意味を照合します。未確認の訳語を確定せず、自然な日本語と原文の意味を人が確認します。
次の表は文脈判断の指針であり、一括置換用の辞書ではありません。

| 原語 | 判断の指針 |
| --- | --- |
| Workflow / Job / Step / Runner | Workflowは自動化全体、JobはRunner上の処理単位、StepはJob内の手順、Runnerは実行環境として区別する |
| Check / Review / Run | 一般説明は確認・検査、レビュー、実行とする。GitHub Checks、Codex Review、実行履歴との違いを確認する |
| Action / Dispatch / Trigger | GitHub Actionと一般の操作を区別する。`workflow_dispatch`は識別子を保持し、説明では手動実行など実際の起動条件を述べる |
| Merge / Squash / Rebase | マージ・リベースの意味を維持し、Squash mergeを一般的な圧縮と混同しない |
| Artifact / Cache | 成果物・キャッシュとする。Workflow成果物かビルド成果物かを原文から判断する |
| Failed / Skipped / Cancelled / Pending / Required | 失敗・スキップ・キャンセル・保留中または待機中・必須を文脈に応じて使う。API値は原表記を保持する |
| Fix / Improve / Add / Remove / Restore / Update | 修正・改善・追加・削除・復元・更新を区別する。実施していない変更や検証を補わない |
| Validation / Verification / Regression test / Syntax check | 検証・確認、回帰テスト、構文検査を使う。Testの追加と修正を混同しない |

GitHub・Git・Commit・Commit message・Pull Request・Issue・Branch・Repository・
GitHub Actions・Workflow・GitHub CLI・GitHub API・Codex Review、CI・CI/CD・Lint・
Test・Script・Python・JavaScript・YAML・JSON・API・SDK・CLIとプロジェクト固有名詞は
英語表記を優先します。一般説明まで英語化しません。これは作成・レビューの方針であり、
既存の保護辞書が任意の大小文字・未知の固有名詞を完全に扱う保証ではありません。

翻訳の変更時は原文・結果・Run・SHAを確認し、共通原因を特定してから最小限修正します。
回帰Testでは重要な意味と保護対象を検証し、自然な訳文の違いだけで不合格にしません。
URL・ファイル名・SHA・Issue参照・CLIと引数・環境変数は原表記と照合します。
複雑なコマンド・Shell展開・未知の名前はCode spanで明示的に保護してください。
全Python Test、Lint、内容消失防止検査、diff、品質CIと固定実モデルCIを確認し、
新しい入力に限らず既存PRのスナップショットへの影響も確認します。

自動翻訳対象はPR title・body・Commit messageです。Issue本文・コメント・Reviewコメント・
CI診断・README本文を自動翻訳する機能は確認していません。これらの編集は同じ用語方針で
人が確認し、公式原文の引用やログを保持します。継続改善は既存CIとこの記録で行い、
アカウント全体の常時監視が設定済みとは扱いません。

- [GitHub Actionsの概念（英語）](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows)
- [GitHub Actionsの概念（日本語）](https://docs.github.com/ja/actions/concepts/workflows-and-actions/workflows)
- [式と引用符の仕様（英語）](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions)
- [式と引用符の仕様（日本語）](https://docs.github.com/ja/actions/reference/workflows-and-actions/expressions)

日本語版の説明に区切り表記の揺れがあるため、式の構文は英語版と両版のコード例を
照合しました。日本語の一般説明と、構文・コード識別子の原表記は別に確認します。

## 日本語本文中の識別子による誤翻訳の再発防止

[Run 43834239765](https://github.com/Red-Frame-X/Prototype/actions/runs/43834239765) と
[Run 43833204046](https://github.com/Red-Frame-X/Prototype/actions/runs/43833204046) では、
PR #312の本文に対して「一般説明に未翻訳の英語が残っています」と判定して停止しました。
[Run 43830187140](https://github.com/Red-Frame-X/Prototype/actions/runs/43830187140) では、
PR #311の本文の翻訳時に保護表記の照合で停止しました。モデルの準備段階ではなく、
日本語に混在した技術表記を翻訳へ渡した段階で失敗していました。

`check:local`のような区切りを持つ識別子と、日本語に隣接する単独のASCII識別子を
文字の境界で判定します。PRごとに未知の名前を辞書へ追加するだけの対応を減らします。
英語の単語列や更新などの一般的な動詞は引き続き翻訳し、日本語がある行を一律に
翻訳対象から外しません。曖昧な単語や複雑なコマンドはCode spanで明示してください。
識別子と自然言語を文脈だけで完全に区別できるものではありません。

翻訳が必要な文章を見つけたときだけモデルを初期化し、同じ処理内では再利用します。
日本語化済みのPRはモデルの取得や推論に依存せず、原文を保持して検証します。
PR #311・#312の公開スナップショットを回帰Testと固定実モデルCIで確認します。
このスナップショットは調査時点の本文であり、失敗Run当時の本文と完全に同一とは限りません。

保護表記の欠落・重複・変更や未翻訳の一般説明は引き続きエラーにします。
翻訳変更への人による承認、対象SHAのCodex Review、品質検査、Branch保護、
競合と未解決Reviewの確認は維持します。再試行で検証を省略することはありません。

## 一次資料

- [Argos Translateの導入とPython API](https://github.com/argosopentech/argos-translate)
- [公式Indexの固定Revision](https://github.com/argosopentech/argospm-index/blob/ff90de60728f7c1338ff6b75974e4c89b2442d22/index.json)
- [spaCyのルールによる文分割](https://spacy.io/api/sentencizer)
- [Argos Translate 1.11.0](https://pypi.org/project/argostranslate/1.11.0/)
- [Codex Code Review](https://learn.chatgpt.com/docs/third-party/github)
- [GitHub Actionsによるイベント起動の制限](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow)
- [GitHub Pull Request Merge API](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request)
- [Git trailerの構文](https://git-scm.com/docs/git-interpret-trailers)

## OPENAI_API_KEYの依存関係

移行前の最新mainでは、実行時参照は`japanese-commits.yml`と`automate_japanese_commits.py`だけでした。Repository内の他のWorkflowに参照はありません。説明文はこの文書と`CONTRIBUTING.md`にありました。今回、翻訳処理への注入と参照を取り除きましたが、GitHub Secretsの値・登録状態は変更していません。Repository外のWorkflow、Organizationの共有Secret、動的な参照の依存関係はこの調査では確認できません。

## 2026年11月16日の失敗調査と復旧の境界

- [Run #225](https://github.com/Red-Frame-X/Prototype/actions/runs/43830187140) はPR #311のbodyで「翻訳結果で保護表記が欠落・重複・変更されました。」と報告して停止しました。
- [Run #227](https://github.com/Red-Frame-X/Prototype/actions/runs/43833204046) と [Run #228](https://github.com/Red-Frame-X/Prototype/actions/runs/43834239765) はPR #312のbodyで「一般説明に未翻訳の英語が残っています。」と報告して停止しました。
- 3件ともArgosの依存導入後の日本語化Stepでの検証エラーです。この3件のログにはPython TracebackやGitHub APIのHTTPエラーはありません。API障害や権限不足をこの失敗の原因とは判断しません。
- PR #313（`3b11cec7`）には、日本語に含まれる技術表記の保護と不要なモデル起動の修正、およびPR #311・#312のfixtureが既にあります。今回もその回帰Testを維持します。後続Runの成功だけで、実翻訳・レビュー・マージまで回復したとは判断しません。

APIのGETはTimeout・通信失敗・429・500 / 502 / 503 / 504に限り、指数BackoffとJitterで最大3回再試行します。`Retry-After`の秒数とHTTP日時を優先し、Rate Limit残数が0なら`X-RateLimit-Reset`を確認します。429で待機指示がなければ、GitHubの公式方針に従い少なくとも60秒待ちます。60秒を超える待機指示は短縮せず、その実行を失敗として終了します。403・409・422は無条件に再試行しません。409は状態変化（B）、認可・入力の拒否は安全停止（D）、再試行対象は一時障害（A）としてログへ記録します。422の詳細原因は個別調査が必要です。

書き込みAPIは応答喪失時に重複Commentや二重の起動要求を防ぐため、その場で再送しません。次の実行でGitHubの最新状態を確認します。Review依頼と品質検査・Version同期の起動では、PRのBot Commentへ意図を保存してから要求します。次回は最新SHAのRun、Reviewの機械可読状態、SHA付き依頼Commentを照合します。記録済みの要求を確認できなければ5分は反映を待ち、その後は重複を防ぐため再送せず手動確認を要求します。GitHub APIに共通のTransactionや冪等キーがないため、意図の保存と送信の間で停止した場合の無条件な自動再送は行いません。

翻訳の検証失敗はPRのBot Commentに`MANUAL_ACTION_REQUIRED`として記録します。PRのHead SHA・title・bodyのfingerprintと、Script・翻訳実装・依存定義・モデル定義のhashを保存し、同じ入力と実装では再翻訳しません。失敗はWorkflowの失敗として引き続き報告し、翻訳済みとは扱いません。入力や実装を修正すると再評価します。Dry Runは停止記録があっても書き込みなしで検証できます。モデルの取得・初期化失敗は入力検証の失敗と区別し、この停止記録には加えません。自動で任意のコードを修正する保守Workflowは追加していません。

マージ直前にはComment・翻訳承認・Review・未解決thread・Checkを再取得します。Merge APIには引き続き期待するHead SHAを指定します。ただし、複数APIの読み取りを一つのTransactionにはできません。GitHub側の保護ルールは引き続き最終的な制約です。

マージ後はBot Commentに`MERGED`とマージSHAを保存します。定期実行では直近に更新されたClosed PRを最大30件確認し、記録したマージSHAとPRの`merge_commit_sha`が一致する場合だけ、同じSHA・mainへの独立した`workflow_dispatch`品質検査を追跡します。待機中は次回再確認し、失敗・未確認はエラーとして報告します。成功時だけ`VERIFIED`とRun IDを保存します。PR段階のCIや異なるSHAは流用しません。30件より古いPRは`pr_number`を指定して確認してください。マージ直前には`MERGE_READY`と期待するCommit messageのhashを保存し、マージ応答を失ってもClosed PRのHead SHA・マージSHA・実際のCommit messageを照合して`MERGED`へ復帰します。CI起動前に停止した場合は、mainがそのマージSHAと一致し、起動意図が未記録なら、記録した比較元で独立CIを起動します。mainが先に進んだ場合や記録が一致しない場合は自動で別SHAへ読み替えず停止します。CI未成功や未解決Reviewを回避してマージする機能は追加しません。

APIの参照仕様は [Workflow dispatch](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event)、[Merge API](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request)、[Rate limit対応](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api#handle-rate-limit-errors-appropriately) を確認対象とします。GitHub公式docs Repositoryの`data/reusables/actions/actions-do-not-trigger-workflows.md`と`content/rest/using-the-rest-api/best-practices-for-using-the-rest-api.md`でも、GITHUB_TOKENのイベント制約とRate Limit待機方針を照合しました。資料確認を実環境の動作確認とは扱いません。


## 途中停止からの再開と保守診断

固定モデルのarchiveは`ARGOS_MODEL_CACHE_DIR`へSHA256をファイル名として保存します。取得途中のファイルは別の一時ディレクトリに置き、hash一致後に原子的に保存します。再利用時もhash・Metadata・言語・Versionを検証し、破損cacheを暗黙に上書きしません。GitHub Actionsではモデル定義のhashをcache keyに使い、別Versionへのrestore keyは設けません。pipのwheel cacheも再利用します。インストール済みモデルやPRの実行コードはcacheに含めません。

PyTorchとArgos Translateの依存関係は、実際に翻訳が必要な文が最初に見つかった時点で導入します。翻訳する文がない実行でも、定期実行の観測、対象PRの確認、マージ済みPRの追跡は行います。

モデル取得ではTimeout・通信失敗・429・500 / 502 / 503 / 504に最大3回のBackoffとJitterを適用します。429の待機指示を優先し、待機が60秒を超える場合は短縮せず失敗にします。403、hash不一致、Metadata不一致は再試行で回避しません。原文を保持し、取得の失敗を翻訳済みとは扱いません。

自動化Jobが失敗すると、最初のRun attemptだけ読み取り専用の保守診断Jobを起動します。既定Branchの構文と関連する回帰Testを検査し、`commit-ja-diagnostics-<Run ID>`のArtifactに7日間保存します。PRのコードやArtifactは実行せず、失敗したJobを成功へ変更せず、自分自身や他のWorkflowを再起動しません。診断Testが成功しても、一時障害や翻訳内容の問題が解決済みとは扱いません。任意のコード不具合を自動生成で修正・マージする機能は追加していません。恒久的不具合はログ・Artifactを基に修正し、通常のPR・Review・最新SHAのCIを通します。

調査時はPRの最新Bot Commentの状態、Actionsのエラーと`RETRY_WAIT`、診断Artifactを確認してください。権限不足、保護ルール、未解決Review、競合、不明な履歴不整合、起動結果が不明な書き込みは手動対応の対象です。古い意図の記録を消して再試行させる前に、GitHub上で元の要求が受け付けられていないことを確認してください。通常運用で状態Commentを削除する必要はありません。

`test_argos_automation_lifecycle.py`は、一時的なローカルGit Repositoryで実際の履歴書き換え・著者保持・Squashを行い、MockのGitHub API・Review・CIで`VERIFIED`まで検証します。品質検査では固定の訳文、Argos専用CIでは実モデルを使います。PR段階とマージ後で異なるSHAのCIを使い、繰り返し呼び出しても再マージ・再起動しないことを確認します。外部RepositoryのPRは作成・変更しません。この検証を本番GitHubでの自動マージ実績とは扱いません。

## 固定モデルcacheの保存条件と別Runでの検証

[Run #252](https://github.com/Red-Frame-X/Prototype/actions/runs/44016493135) は成功しましたが、翻訳不要でモデル未取得だったため、cacheの自動保存時に保存対象Pathがないという警告が出ていました。復元と保存を公式Actionの別Stepに分け、`check_argos_model_cache.py`で固定hash・Metadata・言語・Versionを検証できたarchiveだけを保存します。モデル未取得は正常な保存省略、存在するが不正なarchiveは失敗として区別します。空のディレクトリを作って保存成功とみなすことはしません。

`Argos英日モデルの実物検証`は関連ファイルのmainへのpushでも実行し、実モデル検証後のarchiveを同じcache keyとPathで保存します。その成功後に別Workflowの`別RunでのArgosモデルcache復元検証`を起動します。後続Runは同じRepositoryのmainへのpushに由来する成功Runだけを採用し、そのCommitのコードを読み取り専用で取得します。cacheの未復元は失敗にし、モデル配布先への通信やインストールを行わずに実物のhash・Metadataを再確認します。後続Workflowは元の実モデル検証Workflowを起動しないため、再帰的な起動経路はありません。PR由来の完了イベントでは後続Jobを実行しません。

この確認は、同一Process内での再利用と、GitHub Actionsのcacheから別Runへ復元できることを区別するためのものです。別Runが成功するまでは復元確認済みとは扱いません。公式仕様は、使用する固定Commitの [restore Action](https://github.com/actions/cache/blob/caa296126883cff596d87d8935842f9db880ef25/restore/action.yml)、[save Action](https://github.com/actions/cache/blob/caa296126883cff596d87d8935842f9db880ef25/save/action.yml)、[README](https://github.com/actions/cache/blob/caa296126883cff596d87d8935842f9db880ef25/README.md) の本文で照合しました。

## 本番での実動作確認記録

本番の日本語化経路を確認する専用PRでは、この節の追記だけを差分とし、既存の実装・設定・本文を変更しません。検証用の英語はPR title/bodyとCommit messageに限定します。日本語化前後の文章・著者・日時・SHA対応はPRのBot Commentを原本とし、翻訳内容の承認・Review・CI・マージ後検証は同じPRと対応するRunで確認します。この節の存在だけを、実動作確認が成功した根拠にはしません。

## PR #319のhash表記による誤停止

[Run #253](https://github.com/Red-Frame-X/Prototype/actions/runs/44043142537) はPR #319のbodyで「翻訳結果が空・不正・未翻訳のため停止しました。」と報告しました。実際の日本語本文では、句読点に挟まれた`hash`だけが保護表記に未登録で翻訳器へ渡っていました。一般説明全体が英語だったとは判断しません。固定の技術表記に`hash`を追加し、PR #319の公開スナップショットを翻訳器の呼出しなしで保持することと、周囲に英語の一般説明があれば引き続き翻訳することを回帰Testで確認します。誤停止の元のRunや本文は検証記録として保持します。

## 追加料金を避ける簡略版の監視と保守引き継ぎ

既存の上限付きRetry・最新SHAの再評価・Review・CI・翻訳承認・マージ条件は維持します。公開Repositoryの標準`ubuntu-latest` Runnerだけに、新しい観測Jobと保守引き継ぎJobを追加します。新しいJobは非公開Repositoryでは起動しません。有料AI API・追加Runner・外部の定期実行サービスは使わず、新しいモデルCacheやArtifactも作りません。既存の翻訳Cacheと7日間の診断Artifactは維持します。既存機能の利用分やアカウント全体の請求額がゼロになることを保証するものではありません。

公開Repositoryの `observe-schedule` Jobは毎回、最新100件以内の自然な`schedule` Runを取得し、直近24時間の実測をJob Summaryへ記録します。手動起動、再実行、別Workflow、別Branchは対象外です。Run ID・SHA・実行結果・Runの作成間隔・最新Runの作成からの経過時間・履歴の取得範囲を残します。最新Runの作成から10分を超えていれば、1件でも `DELAYED` と警告します。それ以外では、3件未満なら `INSUFFICIENT_SAMPLES`、3件以上で作成間隔が一度でも10分を超えたら `DELAYED` と警告します。判定にはRunの作成日時（`created_at`）を使い、Jobの開始待ち時間は測定しません。`OBSERVED`はこの観測条件を満たす意味であり、厳密な5分間隔や復旧・翻訳・マージの成功を意味しません。API失敗は観測不足へ置き換えずJobを失敗させます。Workflow自体が起動しなければ観測Jobも動かないため、外部監視の代替にはなりません。

公開Repositoryで最初のRun attemptの `translate-review-merge` Jobが失敗し、Runがキャンセルされず、既存の保守診断で `source_sha` が得られた場合に、`maintenance-handoff` Jobが修復用Issueの作成処理を実行します。Issueには元のRunへのリンク、実際に診断する既定BranchのSHA、診断結果、再現手順、安全な修復手順を記録します。診断失敗をコード不具合と断定しません。実装・Workflow・依存定義・モデル定義のhashに対応するBotのIssueをClosedも含めて確認し、同じ実装では再投稿しません。API一覧の取得失敗時は投稿せず、POSTの応答喪失後も自動再送しません。Workflow全体の既存の`concurrency`で並行投稿を防ぎます。Issue権限がない場合はJobの失敗として報告します。

診断対象のcheckoutやSHAの記録に失敗した場合は、対象コードを特定できないためIssueを作らず、失敗Runから手動で調査します。引き継ぎJobは診断時に記録したSHAをcheckoutし、途中でmainが更新されても別の実装のhashを使いません。

この簡略版は障害の検知・記録と保守作業への引き継ぎです。未知のコードを生成・実行して任意の不具合を自動修正する機能は含みません。恒久的不具合はIssueから通常の修正PR・回帰Test・Review・最新SHAのCIへ進め、Squash Merge後も独立したCIを確認します。Issueを閉じても障害解決とは自動判定せず、同じ実装で障害が続く場合は元のIssueと新しい失敗Runを確認してください。

手元での観測は`GH_TOKEN`と`GITHUB_REPOSITORY`を設定し、`python scripts/report_commit_automation_health.py cadence`で行えます。これは読み取り専用です。`maintenance`はIssueを書き込むためDry Runには使用しません。

公式資料: [GitHub Actionsの料金](https://docs.github.com/en/billing/concepts/product-billing/github-actions) 、 [scheduleの遅延・実行条件](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) 。公開Repositoryの標準Runnerは無料ですが、GitHubの定期実行には遅延・実行欠落があり、5分ごとの起動は保証されません。

## Argosの翻訳用語辞書を更新する

既存の固定表記に加えて、 `config/argos-glossary.tsv` で分野ごとの用語を管理します。
`A` の行には原表記を保持する語を、 `B` の行には原語と推奨する日本語表記を、タブで区切って記載します。
`A` は大文字小文字を区別し、 `B` は英字の大文字小文字を区別せずに照合します。
複合語を先に照合します。複数形や活用形は、その形でも同じ意味になることを確認してから個別に登録します。
Issue、Branch、Filterなど文脈で意味が変わる語は、意味を特定できる複合語で登録するか、文脈を含めて翻訳器に渡します。

1. `git log --format=%B -n 200 | python scripts/find_argos_glossary_candidates.py` で最近のCommitから候補を抽出します。取得済みのPR、Issue、Workflowログ、上流のRelease Notesのテキストも標準入力に渡せます。
2. 当該製品や対象Versionの公式資料で候補の綴り、意味、適用範囲を確認します。
   曖昧な語や提案例は自動登録せず、実際の利用文と誤訳時の影響を確認します。
3. 辞書と回帰Testを更新し、 `python -m unittest discover -s tests -p 'test_argos*.py'` を実行します。
   辞書変更時は、既存の「Argos英日モデルの実物検証」でも固定モデルの翻訳を確認します。

用語の参照先は [Git Glossary](https://git-scm.com/docs/gitglossary) 、
[GitHub Glossary](https://docs.github.com/en/get-started/learning-about-github/github-glossary) 、
[GitHub Actions](https://docs.github.com/en/actions/get-started/understand-github-actions) 、
[Python Glossary](https://docs.python.org/3/glossary.html) 、
[MDN Glossary](https://developer.mozilla.org/en-US/docs/Glossary) 、
[Chrome Extensions API](https://developer.chrome.com/docs/extensions/reference/api) 、
[AdGuardのフィルタ構文](https://adguard.com/kb/general/ad-filtering/create-own-filters/) 、
[uBlock Originの静的フィルタ構文](https://github.com/gorhill/uBlock/wiki/Static-filter-syntax) 、
[DNS Terminology](https://www.rfc-editor.org/rfc/rfc9499.html) 、
[OWASP Top 10](https://owasp.org/www-project-top-ten/) 、
[Android Developers](https://developer.android.com/) 、
[Argos Translate 1.11.0のソースコード](https://github.com/argosopentech/argos-translate/blob/v1.11.0/argostranslate/translate.py) 、
[SPDX License List](https://spdx.org/licenses/) です。

保護表記の欠落・重複やMarkdown構造の変化を検出すると、PR・Commitの書き込み前に停止します。
`CACHE_INVALID` が記録された場合は、同じ固定SHA256を満たすarchiveを公式配布元から再取得してRunner内で置き換えます。
別RunのCache検証は、実際に復元したarchiveを再取得なしで検査します。
