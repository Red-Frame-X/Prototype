# NG Word Regex for ChMate

## 概要

Android用の5ちゃんねるブラウザ「ChMate」のNG設定で、特定の語句や投稿パターンをまとめて判定するために使用・検証している個人用の正規表現集です。主な目的は、設定のバックアップと検証記録の保存です。

> [!IMPORTANT]
> - **位置付け**：5ちゃんねるやChMateの公式フィルタではありません。
> - **用途**：このREADMEは、一般向けの導入手順書としての利用を想定していません。
> - **作成方法**：正規表現の原案は自身で作成・選定し、最適化にはChatGPTを使用しています。
> - **正確性**：説明に誤りや古い情報が含まれている場合があります。
> - **環境差**：使用環境によっては、正規表現が説明どおりに動作しないことがあります。

## ファイル

| 項目 | 主な内容 | 参照先 |
| --- | --- | --- |
| NG Word Regex for ChMate | ChMateのNG設定で使用・検証しているJava正規表現集 | [`NG Word Regex for ChMate.txt`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/NG%20Word%20Regex%20for%20ChMate/NG%20Word%20Regex%20for%20ChMate.txt) |

TXTファイルのリンクは、色分けのないRaw表示を開きます。

## 正規表現の読み方

たとえば `[A-Za-z]{50,}+` は、半角英字が50文字以上連続する箇所を探します。

| 記法 | 意味 |
| --- | --- |
| `[A-Za-z]` | 半角英字の大文字または小文字1文字に一致します。 |
| `{50,}` | 直前の条件を50回以上繰り返します。 |
| `{50,}+` | 末尾の `+` により、後続の条件に合わせて繰り返しを戻さないJavaの所有的量指定子になります。 |

## 自分の環境での設定メモ

1. **選択**： [`NG Word Regex for ChMate.txt`](https://raw.githubusercontent.com/Red-Frame-X/Prototype/main/NG%20Word%20Regex%20for%20ChMate/NG%20Word%20Regex%20for%20ChMate.txt) から、必要な式だけを選びます。
2. **登録**：ChMateのNG設定に正規表現として登録し、一度に大量の式を追加しないようにします。
3. **動作確認**：使用中のChMateで実際の投稿例を使い、意図した投稿だけが一致することを確認してから常用します。

上の例では、半角英字が50文字連続する投稿をNGにしたい例として、49文字だけの投稿を残したい例として用意し、両方を試します。

## 検証時の注意

- **変更の切り分け**：複数の式を一度に変更すると、誤検出した式を特定しにくくなります。
- **誤検出**：文字範囲、任意文字、繰り返し、選択肢などを広く指定する正規表現は、想定外の通常投稿にも一致する可能性があります。
- **条件の調整**：NG対象を増やす場合は、式を単純に広げるより、実際の投稿例で一致範囲を確認しながら条件を調整します。
- **Versionによる違い**：ChMateのUIやNG機能の挙動はVersionによって変わる可能性があるため、READMEの記述より使用中のアプリ表示と実際の挙動を優先します。

## 参考資料

- **正規表現の仕様**：式の意味は [JavaのPattern仕様](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/regex/Pattern.html) で調べます。
- **アプリの挙動**： [ChMate公式FAQ](https://chmate.airfront.co.jp/docs/faq/) を参考に、NGを適用する欄や警告の表示は使用中のChMateで確認します。

## 関連情報

- **Repositoryの概要**： [RepositoryのルートREADME](../README.md)
- **収録ファイル**： [NG Word Regex for ChMateディレクトリ](./)
