# How one question becomes an answer

[Overview](../README.en.md) · [日本語](ARCHITECTURE.md) · [Presenter notes](SCENARIOS.en.md)

<a href="https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/en/" target="_blank" rel="noopener noreferrer"><img src="diagrams/en/map.png" alt="Play six paths through AI Gateway and Context Mesh"></a>

[Play a path](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/en/) · [Zoom and switch views in Archify](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/en/map.html) · [Editable diagram JSON](diagrams/en/map.json)

## Counting policies and measuring conversion

For a ranking, count policies by `product_id` across every page. For a conversion rate, count applications by the same key. Auto insurance has 40 policies and 54 applications. A product lookup supplies the display name. Neither calculation needs customer names or addresses.

Insurance Guide discovers operations with `list_tools` and `search`, then checks arguments with `get_schema`. It passes Python to `execute`. Inside the Code Mode sandbox, that program uses `await call_tool(...)` to page through the APIs and calculate the totals. A product entry returned to the model looks like this.

```json
{"product_id":"PRD-002","applications":54,"policies":40,"conversion_rate_percent":74.07}
```

Weather Guide uses the same MCP entry point to reach a remote weather MCP server. The inner Code Mode program selects March in Tokyo and checks for exactly one reading per year from 2016 through 2025 before taking the average. Missing or duplicate years would invalidate the ten-year result.

## Why two gateways?

| Path | Responsibility | Where to look |
| --- | --- | --- |
| AI Gateway 2.3.3 | Model calls from the chat and guides, A2A delegation from chat to guides | Agents, Models and Policies in Konnect |
| Kong Gateway 3.15 and Context Mesh | API operations and remote weather tools available through MCP | Sources and exposed operations |
| OpenTelemetry → Alloy → Tempo / Loki | Parent and child spans, elapsed time, model excerpts and configured costs | Trace ID for one question and Span ID for one call in Grafana |

Konnect distributes configuration. The gateways in the cluster process requests. The chat and guides use one model alias, `e2e-chat`. The internal `e2e-guard` relay forwards to `e2e-provider`, which calls the external model. When switching targets, review the provider, supported format, authentication and rates together. Count costs only at the provider hop.

In the sample, `e2e-guard` is a relay. Lakera Guard and PII Sanitizer require separate configuration. The dashboard applies limited masking and can still display sensitive text.

<a id="source"></a>
## Source and configuration map

| Edit here | Responsibility |
| --- | --- |
| [chat-ui](../chat-ui/app/api/chat/route.ts) | Next.js bundles the screen, conversation and delegation logic together |
| [services/guide-agent](../services/guide-agent/src/model-guide.mjs) | One image runs twice with separate weather and insurance roles |
| [shared](../shared) | Per-process grants, telemetry and body projection |
| [mock-api](../mock-api) · [insurance APIs](../deploy/insurance/services.yaml) | Fixed temperatures and six versioned insurance images |
| [config](../config) · [deploy](../deploy) | Konnect examples, allowed tool list, telemetry settings and Kubernetes templates |
| [demo](../demo) | macOS shortcuts and the bilingual presenter page. Local overrides live in `.local/demo.json`. |
| [scripts](../scripts) | Manifest generation and three-hour session control. Generated files and session state stay under `.local/` |

[Setup and shutdown](INSTRUCTIONS.en.md) · [Prompts and expected results](SCENARIOS.en.md)
