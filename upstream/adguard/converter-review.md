# AdGuard変換処理の互換性確認

このファイルは自動生成されます。以下は最新安定版のリリースノートから抽出した確認候補の原文であり、ルール構文の対応を証明するものではありません。

## AdGuard Browser Extension 5.6.3

- ### DNR Converter (Converts adblock filtering rules into Declarative Net Request rules)
- * Updated [@adguard/dnr-converter](https://github.com/AdguardTeam/tsurlfilter/tree/master/packages/dnr-converter) to v3.0.1
- ### DNR Rulesets (Utility to create AdGuard DNR rulesets for MV3 extensions)
- * Updated [@adguard/dnr-rulesets](https://github.com/AdguardTeam/tsurlfilter/tree/master/packages/dnr-rulesets) to v7.0.0
- ### Scriptlets (JavaScript enhancement for filtering rules)
- * Updated [@adguard/scriptlets](https://github.com/AdguardTeam/Scriptlets) to v3.0.1
- ### TSUrlFilter (AdGuard Browser Extension filtering engine)
- ### How to install MV3 stable:
- ### How to install MV3 beta:
- * [Chrome](https://chromewebstore.google.com/detail/adguard-adblocker-mv3-bet/apjcbfpjihpedihablmalmbbhjpklbdf)

## AdGuard for Android 4.16.2

- 最新安定版のリリースノートに、変換処理に関係するキーワードはありませんでした。

## 変換処理を変更する前に必要な確認

1. AdGuardフィルタリングの公式文書、CoreLibs・Scriptletsのソース、または関連するUpstreamのIssueで動作を確認します。
2. 正常系・異常系・誤検出の回帰テストを追加します。
3. Review済みのPull Requestで`config/adguard-converter-capabilities.json`を更新します。
4. 生成Filterを再Buildし、AGLintと単体テストを実行します。
