# デモ環境を準備する

[概要](../README.md) · [English](INSTRUCTIONS.en.md) · [実演台本](SCENARIOS.md) · [構成](ARCHITECTURE.md)

[図](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/ja/)と[スライド](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/slides/ja/)はそのまま開けます。手元で見るには `docs/` で `python3 -m http.server 8090 --bind 127.0.0.1` を実行し、http://127.0.0.1:8090/ を開きます。

構築済みなら [起動](#start) に進んでください。以下の例は専用環境にアプリを追加する手順です。データ、アプリ、実行許可はローカルで確認済みです。別の組織での Konnect 同期と実モデル疎通は構築先で確認してください。

## 1. 用意するもの

- macOS または Linux、Node.js 22.18以上、Python 3.10以上、Git、kubectl、Minikube、kongctl。以降はリポジトリのルートから実行します。
- 専用の Minikube プロファイルと Kubernetes コンテキスト、ログイン済みの専用 kongctl プロファイルを用意します。以下では3つとも `agent-mcp-lab` とします。
- Konnect で Context Mesh と接続した Kong Gateway 3.15、AI Gateway の作成権限、ツール呼び出しと usage を返す OpenAI 互換の接続先。設定例は Gemini 3.8 Flash と `X-API-Key` を使います。
- `observability` 名前空間に Loki（`loki:3100`）と Grafana（`loki-grafana:80`、サブパス `/grafana/`）が必要です。別の配置では [Alloy とデータソース](../config/observability) の URL とポート転送を合わせます。

```sh
git clone https://github.com/picketfence-labs/konnect-agent-mcp-e2e.git
cd konnect-agent-mcp-e2e
mkdir -p .local
export LAB=agent-mcp-lab
kubectl --context "$LAB" create namespace agent-mcp-lab
minikube -p "$LAB" image build -t agent-lab-ui:local -f chat-ui/Dockerfile .
minikube -p "$LAB" image build -t agent-lab-guide:local -f services/guide-agent/Dockerfile .
minikube -p "$LAB" image build -t mock-api:0.1.0 mock-api
kubectl --context "$LAB" apply -f deploy/insurance/services.yaml -f deploy/mock-api/mock-api.yaml
```

保険APIは [固定イメージ](../deploy/insurance/services.yaml) を取得します。外部レジストリが認証を求める場合は、対象クラスタに読み取り権限を用意します。

## 2. Context Mesh で業務ツールを公開する

1. [気温APIの OpenAPI](../mock-api/openapi.json) から Code Mode 有効の気象用 MCP サーバーを作ります。上流は `http://mock-api.agent-mcp-lab.svc.cluster.local` です。
2. [公開プロファイル](../config/context-mesh/e2e-readonly-profile.json) の `interface_name` で、もう一つの Code Mode 対応 MCP を作ります。先ほどのサーバーを `remote_mcp_source` の名前で接続し、保険の6つの API Source を加えます。各サービスの `/openapi.json` と `http://<service>.agent-mcp-lab.svc.cluster.local:8000` を使います。`premium-simulation` は `simulation`、ほかは `product`、`customer`、`application`、`policy`、`claim` です。
3. `allowed_operations` の取得系と永続化しない試算だけを公開します。外側のカタログで保険17操作と気象4ツールの計21件を照合します。プロファイルは設定時の照合表です。

## 3. AI Gateway と観測基盤

[設定例](../config/konnect)を確認し、次の URL は利用できるプロバイダーの完全なエンドポイントに置き換えます。生成した plan はローカルに保管します。

```sh
export LAB_CHAT_COMPLETIONS_URL='https://provider.example.invalid/chat/completions'
kongctl plan --profile "$LAB" --mode apply --require-namespace agent-mcp-lab -f config/konnect --output-file .local/konnect-plan.json
```

対象が専用ゲートウェイとその子リソースであることを確認してから適用します。

```sh
kongctl apply --profile "$LAB" --plan .local/konnect-plan.json
cp deploy/ai-gateway/e2e-ai-gateway.yaml.template .local/gateway.yaml
```

- Konnect で4つの Consumer に個別のキーを発行します。`e2e-runtime-hop` 用キーを Config Store `e2e-kongai` の `hop-key`、モデル用キーを `gemini-api-key` に設定します。UI、insurance、weather のキーは次節で使います。
- 新しいデータプレーンの接続情報で `.local/gateway.yaml` の `__CONFIGURATION_HOST__` と `__TELEMETRY_HOST__` をホスト名だけに置換します。登録した証明書と秘密鍵は専用名前空間の TLS Secret `e2e-ai-gateway-mtls` に設定します。

```sh
kubectl --context "$LAB" apply -f .local/gateway.yaml
python3 scripts/observability.py --output .local/observability.json
kubectl --context "$LAB" apply -f .local/observability.json
```

Konnect でデータプレーンの同期を確認します。Grafana で [データソース定義](../config/observability/grafana-datasources.json) の2件を個別に登録し、UID を合わせます。**Dashboards → New → Import** から [LLM ダッシュボード](../config/observability/llm-dashboard.json) を読み込みます。時間範囲は過去2時間です。アプリと AI Gateway は Alloy に送信します。下流の区間も見るには、Context Mesh 側の Gateway で W3C Trace Context を引き継ぎ、OTLP HTTP の `/v1/traces` へ転送します。リソース属性を `project=agent-mcp-e2e-demo`、`service.name=context-mesh` にそろえます。

## 4. Chat UI と担当エージェント

権限を所有者だけにした `.local/ui.json`、`.local/insurance.json`、`.local/weather.json` を作り、それぞれに `{"E2E-Runtime-Key":"対応するキー"}` 形式で該当 Consumer のキーを保存します。

```sh
kubectl --context "$LAB" -n agent-mcp-lab create secret generic e2e-runtime-ui \
  --from-file=OPENAI_COMPATIBLE_HEADERS_JSON=.local/ui.json --from-file=A2A_HEADERS_JSON=.local/ui.json
for role in insurance weather
do
  kubectl --context "$LAB" -n agent-mcp-lab create secret generic "e2e-runtime-$role" \
    --from-file=GUIDE_LLM_HEADERS_JSON=".local/$role.json"
done
```

MCP 認証が必要な場合は、両方の Guide の Secret 作成時に `--from-file=GUIDE_MCP_HEADERS_JSON=.local/mcp.json` も指定します。`MCP_URL` のホストは Context Mesh の実際のクラスタ内サービス名に置き換えます。

```sh
export MCP_URL='http://context-mesh.default.svc.cluster.local/mcp/agent-mcp-e2e-p1-mixed'
python3 scripts/runtime.py --mcp-url "$MCP_URL" > .local/runtime.json
kubectl --context "$LAB" apply -f .local/runtime.json
kubectl --context "$LAB" -n agent-mcp-lab get pods
```

各 Pod が Ready になるまで待ちます。アプリを更新するときはセッションを終了し、イメージを再ビルドして `runtime.py` から再生成します。生成時に新しい実行IDが入ります。

<a id="start"></a>
## 5. 起動して見せる

### macOSでダブルクリックして起動する

1. クローンしたリポジトリの [demo](../demo) を Finder で開き、**StartDemo.command** をダブルクリックします。既定の Kubernetes コンテキストは `agent-mcp-lab` です。変更する場合は、起動前に [config.example.json](../demo/config.example.json) を `.local/demo.json` にコピーします。表示言語（`ja` または `en`）、ローカルポート、Grafana の名前空間とサービス名も指定できます。
2. `READY` が表示されると、既定のブラウザで[実演ページ](../demo/index.html)が開きます。起動時に3プロセスへ実行許可を発行し、Chat UI と Grafana のポートをローカルに転送します。LLM ダッシュボードが未登録なら自動登録を試みます。ログインが必要な場合は手順3で手動登録してください。
3. 実演ページから質問をコピーし、Chat UI、スライド、Archify、Konnect、Grafana を開きます。ターミナルは開いたままにします。終了時にターミナルで **Enter** を押し、`STOPPED` を確認します。3時間の期限でも自動で転送を終了し、実行許可を撤去します。
4. `STOPPED` が出る前に中断した場合は、同じフォルダの **Restore.command** をダブルクリックします。保存済みの接続先でセッションの実行許可を撤去します。Konnect のポリシーは管理者が別途管理します。

ポートが使用中の場合は `.local/demo.json` で空きポートを指定して再度起動します。実演ページは指定したポートを使います。以下のリンクは既定値です。

### ターミナルから手動で起動する場合（Linux・macOS）

```sh
python3 scripts/demo.py start --context agent-mcp-lab
python3 scripts/demo.py status --context agent-mcp-lab
```

`READY` と有効期限を確認します。次の2つを別々のターミナルで実行します。

```sh
kubectl --context agent-mcp-lab -n agent-mcp-lab port-forward svc/chat-ui 18080:80
```

```sh
kubectl --context agent-mcp-lab -n observability port-forward svc/loki-grafana 18081:80
```

[Chat UI](http://127.0.0.1:18080/chat-ui) と [Grafana](http://127.0.0.1:18081/grafana/) を開き、[台本](SCENARIOS.md)の東京の例で10件・11.09℃と Weather Guide の表示を確認します。送受信の抜粋が記録されるため合成質問だけを使います。3時間の間は何度でも質問できます。会話ごとの処理ステップには上限があり、各モデル呼び出しには費用が発生します。

## 6. 終了、再開、切り分け

手動で起動した場合は、転送中の2つのターミナルで Ctrl+C を押し、起動したリポジトリから実行します。

```sh
python3 scripts/demo.py stop --context agent-mcp-lab
python3 scripts/demo.py status --context agent-mcp-lab
```

`STOPPED` と3件の `grant_present False` を確認します。有効期限が過ぎても同じ終了手順を実行します。次回は手順5からです。

- **担当が応答しない** 場合は `status` の `stopped` と期限、Consumer のキー、対象モデルの usage、Sources の操作名を確認します。途中で停止したら原因解消後に `stop` → `start` で新しいプロセスを用意します。
- **履歴が空** の場合は時刻、データソース UID、Alloy の転送先を確認します。`[REDACTED]` は本文保護による表示です。抜粋は最大2,048バイトです。
- **完全に撤去する場合** は、専用名前空間のリソース、Konnect の専用設定とキー、追加した Grafana 項目を確認して個別に撤去します。通常の停止後もこれらとログ、ローカルの設定は残ります。

<a id="local"></a>
## クラスタを使わない開発確認

```sh
npm --prefix chat-ui ci
npm --prefix services/guide-agent ci
npm --prefix chat-ui test
npm --prefix services/guide-agent test
node --test tests/*.test.mjs
npm --prefix chat-ui run build
```

合成データ、一時ソケット、ループバック通信で会話、委譲、集計と実行許可を検査します。
