# 一つの質問が答えになるまで

[概要](../README.md) · [English](ARCHITECTURE.en.md) · [実演台本](SCENARIOS.md)

<a href="https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/ja/" target="_blank" rel="noopener noreferrer"><img src="diagrams/ja/map.png" alt="AI GatewayとContext Meshを通る6つの経路を再生"></a>

[経路を再生](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/ja/) · [Archifyで拡大・切替](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/ja/map.html) · [図の編集用JSON](diagrams/ja/map.json)

## 「成立件数」と「成立率」を分ける

成立件数なら契約データを最後のページまで読み、`product_id` ごとに数えます。成立率なら申込データも同じ単位で数えます。自動車保険は契約40件と申込54件です。商品名は商品APIから取得します。顧客の氏名も住所も計算に必要ありません。

Insurance Guide は Context Mesh の `list_tools` と `search` でツールを探し、`get_schema` で引数を確認します。`execute` に渡した Python が隔離環境で `await call_tool(...)` を繰り返し、必要な列を集計します。モデルが受け取る値の一例です。

```json
{"product_id":"PRD-002","applications":54,"policies":40,"conversion_rate_percent":74.07}
```

天気では、同じ入口から気象用のリモートMCPを呼びます。内側の Code Mode が東京の3月の記録を絞り、2016〜2025年の各年がちょうど1件あることを確認して平均を返します。欠損や重複があれば、その10年分の平均としては扱えません。

## ゲートウェイが2つある理由

| 経路 | 管理するもの | 実演での確認 |
| --- | --- | --- |
| AI Gateway 2.3.3 | 会話・担当からモデルへの要求、Chat UI から担当への A2A 依頼 | Konnect の Agents、Models、Policies |
| Kong Gateway 3.15 と Context Mesh | 担当が MCP から使える API と気象用リモートMCP | MCP の Sources と公開操作 |
| OpenTelemetry → Alloy → Tempo / Loki | 処理の親子関係、時間、モデル送受信の抜粋と設定単価による費用 | Grafana の Trace ID と呼び出しごとの Span ID |

Konnect が設定を配信し、クラスタ内のゲートウェイが要求を処理します。Chat UI と担当は同じモデル名 `e2e-chat` を使い、内部の `e2e-guard` を経由して `e2e-provider` が外部モデルを呼びます。接続先を変更する場合はプロバイダー、対応形式、認証、単価を一緒に確認します。費用集計はプロバイダー段だけを対象にします。

公開例では `e2e-guard` は中継用です。Lakera Guard と PII Sanitizer は別途設定が必要です。観測用の一部マスクは全ての個人情報を検出できるものではありません。

<a id="source"></a>
## 実装と設定の配置

| 編集先 | 役割 |
| --- | --- |
| [chat-ui](../chat-ui/app/api/chat/route.ts) | Next.js の画面と会話・委譲処理を同じアプリでビルド |
| [services/guide-agent](../services/guide-agent/src/model-guide.mjs) | 同一イメージを天気・保険の2つの役割で起動 |
| [shared](../shared) | プロセスごとの実行許可、テレメトリー、送受信の投影 |
| [mock-api](../mock-api) · [保険API](../deploy/insurance/services.yaml) | 気温の固定データと保険サービス6個のイメージ |
| [config](../config) · [deploy](../deploy) | Konnect の設定例、公開ツールの許可リスト、観測設定、Kubernetes のひな形 |
| [demo](../demo) | macOS の起動・復旧コマンドと日英の実演ページ。環境固有の設定は `.local/demo.json` に保存 |
| [scripts](../scripts) | マニフェスト生成と3時間の実演許可。生成物とセッションはローカル専用の `.local/` に保存 |

[構築と終了](INSTRUCTIONS.md) · [台本と期待値](SCENARIOS.md)
