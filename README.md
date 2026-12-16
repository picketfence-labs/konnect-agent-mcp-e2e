# Kong Konnect でたどる AI エージェントと業務データ

**日本語** · [English](README.en.md)　｜　[図解とスライドを開く](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/)

「商品ごとの成立件数を多い順に表示して下さい」とチャットで聞くと、ペット保険が46件で首位です。では、申し込んだ人が契約に進む割合で比べるとどうでしょうか。自動車保険が54件中40件、**74.07%** で首位に変わります。

このデモでは、一つの質問を起点に、AIがどの担当に依頼し、どのデータをどう計算し、答えを返したかを追えます。保険と気温はどちらもデモ用データです。

<a href="https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/ja/" target="_blank" rel="noopener noreferrer"><img src="docs/diagrams/ja/map.png" alt="Chat UI、AI Gateway、保険と気象の担当、Context Mesh、業務API、Grafanaを結ぶ対話型の構成図を開く"></a>

図をクリックして「保険を比べる」→「回答を返す」を選んでください。[紹介ページ](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/)の画像は別タブで開きます。GitHubでは ⌘ / Ctrl ＋クリックで別タブにできます。

## 何が動くのか

1. **Chat UI** が質問を受け、会話用モデルが天気と保険のどちらに依頼するか決めます。担当への依頼にはエージェント間の通信規格 A2A を使います。
2. **Kong AI Gateway** がモデルへの呼び出しと担当への依頼を中継します。管理者は Konnect で接続先や、各クライアントが使える経路を設定します。
3. **Insurance Guide** は Context Mesh が MCP で公開するツールを探し、**Code Mode** で複数ページの契約を商品別に集計します。モデルには集計結果が戻ります。天気の質問では Weather Guide が気温を集計します。
4. **Grafana** では同じ質問の Trace ID を使い、各処理の時間と、モデルに渡った質問・返答の抜粋を照合できます。

## 目的から選ぶ

| やりたいこと | 入口 |
| --- | --- |
| まず動きを見たい | [操作できる図](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/ja/) · [説明スライド 全8枚](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/slides/ja/) · [PDF](docs/slides/ja/Kong-Agent-MCP-JA.pdf) |
| 自分で説明したい | [7分の実演台本と質問例](docs/SCENARIOS.md) |
| 仕組みを知りたい | [2つのゲートウェイ、Code Mode、観測の仕組み](docs/ARCHITECTURE.md) |
| 環境を用意したい | [前提、構築、起動、確認、終了](docs/INSTRUCTIONS.md) |

図とスライドはブラウザだけで閲覧できます。実演には専用の Kubernetes 環境、Konnect、対応モデル、Grafana が必要です。実演セッションは3時間で、累積要求数の上限はありません。モデル利用に応じて費用が発生します。本文の一部を記録するため、合成データだけを使います。

macOSでは環境構築後に [StartDemo.command](demo/StartDemo.command) をダブルクリックし、終了時はターミナルで Enter を押します。中断後の復旧には [Restore.command](demo/Restore.command) を使います。[実演の起動手順](docs/INSTRUCTIONS.md#start)

[開発時の確認方法](docs/INSTRUCTIONS.md#local) · [実装と設定の配置](docs/ARCHITECTURE.md#source)
