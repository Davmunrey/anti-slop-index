<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> このページは、AIモデルのClaudeが[英語版README](../README.md)から翻訳したもので、まだ日本語の母語話者による確認を受けていません。英語版を正とします。日本語が読める方は、[翻訳を修正](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml)できます。

[プルリクエストをレビューする](../examples/pr-review/) · [インタラクティブなデモを試す](https://davmunrey.github.io/anti-slop-index/#playground) · [事例を再現する・新しい事例を提供する](../examples/maintenance/#replay-a-business-rule)

AIが生み出すありきたりな出力を避けるのに役立つリポジトリを集めた厳選インデックスと、そこから抽出した短いスキル集、そしてそれらに効果があるかどうかを教えてくれる採点ツールです。

対象は、文章、ドキュメント、コード、インターフェースデザイン、エージェントが画面づくりに使うUIキット、アプリのリリース、グラフ、スライド、画像、動画、エージェントの応答スタイル、そして粗製乱造のAI生成物を測ったり防いだりするツールです。

## インデックス

分野ごとに英語のページがあり、すべての項目について、何をするものかと私たちの評価を載せています。評価は批判的なこともあり、その場合でも有名なプロジェクトは掲載します。

- [文章](../index/writing.md)
- [ドキュメント](../index/docs.md)
- [コード](../index/code.md)
- [インターフェースデザイン](../index/design.md)
- [UIキットとデザインシステム](../index/ui-kits.md)
- [リリースと公開](../index/shipping.md)
- [グラフと図解](../index/dataviz.md)
- [スライド](../index/slides.md)
- [画像](../index/images.md)
- [動画とモーション](../index/video.md)
- [エージェントの応答スタイル](../index/chat-style.md)
- [測定](../index/measurement.md)
- [防御](../index/defences.md)

[インデックスの概要](../index/README.md)では、項目の読み方と、項目をどう選んでいるかを説明しています。

## スキルを使う

スキルは英語で書かれています。エージェントは、どの言語で書くときもスキルに従えます。

| スキル | 使う場面 |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | 人が読む文章を書く、または編集するとき |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | コードを書く、編集する、またはレビューするとき |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | 開発者向けドキュメントを執筆またはレビューするとき |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | Webページ、アプリの画面、コンポーネントを設計または構築するとき |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | 実際のユーザーが使うアプリを作るとき、またはリリースできる状態か判断するとき |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | グラフや図解を作る、またはレビューするとき |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | スライド資料を書く、または作るとき |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | チャットやエージェントのセッションで返答するとき |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | 画像生成モデルへのプロンプトを書く、コードで絵を描く、または生成された画像をレビューするとき |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | コードで構築するか動画生成モデルへのプロンプトで生成して、動画やアニメーション作品を作るとき |

各スキルは800語未満のMarkdownファイル1つで、出典はそのすぐ横に記載しています。スキルでは、禁止事項より先に手順を示します。禁止パターンの一覧だけを与えたときは、モデルが次のお決まりの書き方に移っただけでした。そのため各スキルは、何をすべきかから始まり、直しすぎを防ぐ注意点で終わります。

Claude Codeでは、プラグインとしてすべてまとめてインストールします。

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

ほかのエージェントでは、`SKILL.md`の本文を、そのエージェントが読み込むルールファイルに貼り付け、末尾のクレジット表記は残してください。

スキルはエージェントがそのまま従うテキストなので、インストールする前に読んでください。私たちのものも例外ではありません。私たちのスキルには、コマンドも、このリポジトリ外へのリンクも含まれていません。

## 成果物を採点する

```bash
python3 scorer/slop_score.py draft.md
```

採点ツールに必要なのはPython 3.9以降だけです。数えるのは表面的なパターンに限られます。スコアが低くても成果物が良いという意味にはならず、どのスコアも、誰が文章を書いたかを示すものではありません。英語、スペイン語、その他31の言語について、言葉の選び方と言い回しのルールがあります。それ以外の言語の文章には、見出し代わりの絵文字のように、どの言語でも成り立つチェックだけが適用されます。新しい言語のルールには、その言語で書かれた情報源が2つ必要です。[こちらのIssue](https://github.com/Davmunrey/anti-slop-index/issues/11)で協力していただけます。

## 効果はあるのか

すべてのスキルについて、Claude Sonnetでスキルあり・なしの両方を、プロンプトごとに3回ずつ実行し、すべての応答を公開しました。スコアが低いことは、モデルがスキルに従ったことを示します。読み手がその結果を好むことは示しません。人によるブラインド比較もまだ行っていません。スコアよりも、応答を読んだことから得たもののほうが多くありました。文章のスキルがないと、モデルはプロンプトに事実がないたびに事実をでっち上げ、スキルがあると、埋めるべき空欄を目に見える形で残しました。[検証実験のページ](../evals/README.md)（英語）に、結果とその限界をまとめています。

## なぜ一つに統合せず、インデックスにしたのか

長いルールセットほど守られにくく、コストも高くなります。情報源同士は矛盾し、その多くはコピーで、ライセンスもまちまちです。そこでこのプロジェクトでは、各情報源に評価を付けてリンクし、複数の独立した情報源が一致するルールから分野ごとに短いスキルを1つ抽出し、スキルが何を変えるかを測定しています。

読み込みはClaudeのエージェントがメンテナーの指示のもとで行い、何もクローンせず、何も実行していません。[調査メモ](../research/)は公開しています。評価の誤りはバグとして報告できます。

## 貢献する

英語での貢献を歓迎します。手順は[CONTRIBUTING.md](../CONTRIBUTING.md)で説明しています。この翻訳への修正は、日本語で受け付けています。

## ライセンスとクレジット

コンテンツは[CC BY 4.0](../LICENSE)、コードは[Apache 2.0](../LICENSE-CODE)のライセンスで提供しています。どちらもクレジット表記が必要です。ここにあるものをコピー、翻訳、改変する場合は、読者の目に入る場所に次のクレジット表記を、英語の原文どおりに記載してください。

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

インデックスに掲載したリポジトリはそれぞれの作者のものであり、各自のライセンスが適用されます。
