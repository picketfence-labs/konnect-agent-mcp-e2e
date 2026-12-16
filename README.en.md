# From a chat question to business data with Kong Konnect

[日本語](README.md) · **English**　｜　[Open the visual guide](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/en/)

“Which product has the most policies?” Pet insurance leads with 46. Change the question to “Which product converts the largest share of applications?” and auto insurance takes the lead with 40 policies from 54 applications, **74.07%**.

Follow a single question from the chat to the specialist agent, through the calculation, and back to the answer. Both the insurance and weather records are synthetic.

<a href="https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/en/" target="_blank" rel="noopener noreferrer"><img src="docs/diagrams/en/map.png" alt="Open an interactive map of the chat, AI Gateway, insurance and weather agents, Context Mesh, APIs and Grafana"></a>

Click the image, then select **Compare products** and **Return the answer**. The [visual guide](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/en/) opens the diagram in a new tab. On GitHub, use ⌘/Ctrl-click for a new tab.

## How it works

1. **Chat UI** sends the question to a conversational model. The model selects the specialist. The chat delegates work using the Agent2Agent (A2A) protocol.
2. **Kong AI Gateway** routes both model calls and agent requests. Administrators use Konnect to configure destinations and decide which callers can use each route.
3. **Insurance Guide** discovers the tools exposed by Context Mesh over the Model Context Protocol (MCP). **Code Mode** runs the calculation across pages of policies and returns totals by product to the model. Weather Guide handles temperature questions.
4. **Grafana** connects the timings, model inputs and response excerpts for one question through its trace ID.

## Explore the demo

| Goal | Start here |
| --- | --- |
| See the flow | [Interactive diagram](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/en/) · [Eight slides](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/slides/en/) · [PDF](docs/slides/en/Kong-Agent-MCP-EN.pdf) |
| Present it | [Seven-minute walkthrough and prompts](docs/SCENARIOS.en.md) |
| Understand the implementation | [The two gateways, Code Mode and observability](docs/ARCHITECTURE.en.md) |
| Run the environment | [Prerequisites, setup, verification and shutdown](docs/INSTRUCTIONS.en.md) |

The diagram and slides run in a browser. A live demonstration requires a dedicated Kubernetes environment, Konnect, a compatible model endpoint and Grafana. Each three-hour session allows repeated questions without a cumulative request limit. Model usage incurs costs. Use synthetic inputs only, as the dashboard records excerpts.

On macOS, after setup, double-click [StartDemo.command](demo/StartDemo.command) and press Enter in Terminal to finish. Use [Restore.command](demo/Restore.command) after an interruption. [Launcher instructions](docs/INSTRUCTIONS.en.md#start)

[Local checks](docs/INSTRUCTIONS.en.md#local) · [Source and configuration map](docs/ARCHITECTURE.en.md#source)
