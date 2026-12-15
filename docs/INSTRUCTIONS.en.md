# Prepare the demo environment

[Overview](../README.en.md) · [日本語](INSTRUCTIONS.md) · [Presenter notes](SCENARIOS.en.md) · [Architecture](ARCHITECTURE.en.md)

Open the [diagram](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/en/) and [slides](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/slides/en/) directly. For a local copy, run `python3 -m http.server 8090 --bind 127.0.0.1` in `docs/` and open http://127.0.0.1:8090/en/.

Already configured? [Start the session](#start). This guide adds the applications to a dedicated lab. Local checks cover fixtures, applications and grant handling. Verify Konnect synchronization and live model connectivity in your own organization.

## 1. Prerequisites

- macOS or Linux, Node.js 22.18 or newer, Python 3.10 or newer, Git, kubectl, Minikube and kongctl. Run the commands from the repository root after cloning.
- Prepare a dedicated Minikube profile, Kubernetes context and authenticated kongctl profile. The examples use `agent-mcp-lab` for all three.
- A Kong Gateway 3.15 data plane connected to Context Mesh in Konnect, permission to create an AI Gateway, and an OpenAI-compatible endpoint supporting tool calls and returning usage. The example uses Gemini 3.8 Flash and `X-API-Key`.
- Loki (`loki:3100`) and Grafana (`loki-grafana:80` with subpath `/grafana/`) in the `observability` namespace. For other layouts, adjust [Alloy and the data sources](../config/observability) and port forwarding.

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

The insurance services use [versioned images](../deploy/insurance/services.yaml). Configure registry read access for the cluster if the registry requires authentication.

## 2. Expose the business tools in Context Mesh

1. Create a Code Mode weather MCP server from the [weather OpenAPI document](../mock-api/openapi.json). Its upstream is `http://mock-api.agent-mcp-lab.svc.cluster.local`.
2. Create a second Code Mode MCP interface using `interface_name` in the [catalog checklist](../config/context-mesh/e2e-readonly-profile.json). Connect the first server under the specified `remote_mcp_source` name and add the six insurance API sources. Use each service’s `/openapi.json` and `http://<service>.agent-mcp-lab.svc.cluster.local:8000`. Map premium simulation to `simulation`. The other services are `product`, `customer`, `application`, `policy` and `claim`.
3. Expose only the reads and nonpersistent simulation in `allowed_operations`. Check the outer catalog for 17 insurance operations and four remote weather tools, 21 in total.

## 3. Configure AI Gateway and observability

Review the [declarations](../config/konnect). Replace the example URL with your provider’s complete chat completions endpoint. Keep the generated plan local.

```sh
export LAB_CHAT_COMPLETIONS_URL='https://provider.example.invalid/chat/completions'
kongctl plan --profile "$LAB" --mode apply --require-namespace agent-mcp-lab -f config/konnect --output-file .local/konnect-plan.json
```

Inspect the plan for changes to the dedicated gateway and its children before applying it.

```sh
kongctl apply --profile "$LAB" --plan .local/konnect-plan.json
cp deploy/ai-gateway/e2e-ai-gateway.yaml.template .local/gateway.yaml
```

- Issue a distinct credential for each of the four consumers in Konnect. Store the `e2e-runtime-hop` key as `hop-key` and the model provider key as `gemini-api-key` in the `e2e-kongai` config store. Keep the UI, insurance and weather keys for the next step.
- Use the new data plane’s connection details to replace `__CONFIGURATION_HOST__` and `__TELEMETRY_HOST__` in `.local/gateway.yaml` with hostnames only. Install the registered certificate and private key as the TLS Secret `e2e-ai-gateway-mtls` in the lab namespace.

```sh
kubectl --context "$LAB" apply -f .local/gateway.yaml
python3 scripts/observability.py --output .local/observability.json
kubectl --context "$LAB" apply -f .local/observability.json
```

Check data plane sync in Konnect. Register the two [Grafana data sources](../config/observability/grafana-datasources.json) individually with the specified UIDs. Import the [LLM dashboard](../config/observability/llm-dashboard.json) using **Dashboards → New → Import**. It defaults to the last two hours. The apps and AI Gateway send telemetry to Alloy. To include downstream spans, configure the Context Mesh Gateway to propagate W3C Trace Context and export to the same OTLP HTTP `/v1/traces` endpoint with `project=agent-mcp-e2e-demo` and `service.name=context-mesh`.

## 4. Install Chat UI and the two guides

Create owner-only files `.local/ui.json`, `.local/insurance.json` and `.local/weather.json`. Each contains its own consumer credential in the form `{"E2E-Runtime-Key":"replace-with-the-matching-key"}`.

```sh
kubectl --context "$LAB" -n agent-mcp-lab create secret generic e2e-runtime-ui \
  --from-file=OPENAI_COMPATIBLE_HEADERS_JSON=.local/ui.json --from-file=A2A_HEADERS_JSON=.local/ui.json
for role in insurance weather
do
  kubectl --context "$LAB" -n agent-mcp-lab create secret generic "e2e-runtime-$role" \
    --from-file=GUIDE_LLM_HEADERS_JSON=".local/$role.json"
done
```

For authenticated MCP access, also pass `--from-file=GUIDE_MCP_HEADERS_JSON=.local/mcp.json` when creating each guide Secret. Replace the host in `MCP_URL` with the in-cluster service name for your Context Mesh gateway.

```sh
export MCP_URL='http://context-mesh.default.svc.cluster.local/mcp/agent-mcp-e2e-p1-mixed'
python3 scripts/runtime.py --mcp-url "$MCP_URL" > .local/runtime.json
kubectl --context "$LAB" apply -f .local/runtime.json
kubectl --context "$LAB" -n agent-mcp-lab get pods
```

Wait for all pods to be Ready. For an application update, stop the session, rebuild the images and regenerate the manifest with `runtime.py` to assign a fresh run ID.

<a id="start"></a>
## 5. Present the demo

### macOS shortcuts

1. In Finder, open [demo](../demo) in the cloned repository and double-click **StartDemo.command**. The default Kubernetes context is `agent-mcp-lab`. To change it, copy [config.example.json](../demo/config.example.json) to `.local/demo.json` before launching. Set `language` to `en` for the English presenter page. You can also set the two local ports and the Grafana namespace and service.
2. Wait for `READY`. The launcher grants access to the three processes, forwards Chat UI and Grafana on loopback, and opens a [presenter page](../demo/index.html) in the default browser. It tries to import the LLM dashboard if missing. If Grafana requires a login, follow the manual import in step 3.
3. Use the page to copy the sample prompts and open Chat UI, slides, Archify, Konnect and Grafana. Keep the terminal open. Press **Enter** there to end the session and wait for `STOPPED`. The launcher also closes its forwards and revokes grants at the three-hour expiry.
4. If interrupted before `STOPPED`, double-click **Restore.command** from the same checkout. It uses the saved context to revoke the session grants. The shortcuts manage the local session and leave Konnect policies under administrator control.

If a port is busy, pick a free port in `.local/demo.json` and reopen the launcher. The presenter page uses your chosen ports. The links below assume the defaults.

### Manual alternative for Linux or macOS

```sh
python3 scripts/demo.py start --context agent-mcp-lab
python3 scripts/demo.py status --context agent-mcp-lab
```

Check for `READY` and the expiration time. Run each forward in a separate terminal.

```sh
kubectl --context agent-mcp-lab -n agent-mcp-lab port-forward svc/chat-ui 18080:80
```

```sh
kubectl --context agent-mcp-lab -n observability port-forward svc/loki-grafana 18081:80
```

Open [Chat UI](http://127.0.0.1:18080/chat-ui) and [Grafana](http://127.0.0.1:18081/grafana/). Use the Tokyo prompt in the [walkthrough](SCENARIOS.en.md) and check for Weather Guide, ten readings and 11.09 °C. Use synthetic prompts only. The demo records excerpts of requests and responses. You can ask repeated questions for three hours. Per-conversation step limits still apply, and each model call can incur costs.

## 6. Stop, resume and troubleshoot

For the manual workflow, press Ctrl+C in both forwarding terminals. From the checkout that started the session, run the following commands.

```sh
python3 scripts/demo.py stop --context agent-mcp-lab
python3 scripts/demo.py status --context agent-mcp-lab
```

Check for `STOPPED` and `grant_present False` on all three processes. Complete this step even after expiry. Resume at step 5.

- **Guide unavailable** — Check `stopped` and expiry in `status`, consumer keys, usage returned by the model and operation names in Sources. After fixing the cause, use `stop` followed by `start` for fresh processes.
- **Empty history** — Check time range, data source UIDs and Alloy destinations. The body filter can replace sensitive text with `[REDACTED]`. Excerpts are limited to 2,048 bytes.
- **Full teardown** — Review and separately remove your lab namespace resources, dedicated Konnect resources and credentials, and imported Grafana items. Normal shutdown retains these, local settings and existing logs.

<a id="local"></a>
## Local development checks

```sh
npm --prefix chat-ui ci
npm --prefix services/guide-agent ci
npm --prefix chat-ui test
npm --prefix services/guide-agent test
node --test tests/*.test.mjs
npm --prefix chat-ui run build
```

These checks use fixtures, temporary sockets and loopback HTTP to exercise the chat, delegation, aggregation and session controls.
