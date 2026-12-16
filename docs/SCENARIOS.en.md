# Trace a chat answer back to the data

[日本語](SCENARIOS.md) · [Overview](../README.en.md) · [Start and stop the demo](INSTRUCTIONS.en.md) · [Interactive diagram](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/diagrams/en/) · [Slides](https://picketfence-labs.github.io/konnect-agent-mcp-e2e/slides/en/) · [PDF](slides/en/Kong-Agent-MCP-EN.pdf)

In seven minutes, show how one chat delegates questions to two specialist AI agents. Then trace an insurance answer back to its data and model calls.

## Before presenting

[Start the demo](INSTRUCTIONS.en.md). Open [Chat UI](http://127.0.0.1:18080/chat-ui), your demo organization in Konnect, and [Grafana](http://127.0.0.1:18081/grafana/) in separate tabs. Presentation mode logs parts of the questions and answers. Use the synthetic examples below.

Open `docs/slides/en/index.html` in your local checkout. Use the arrow keys to change slides, `F` for full screen, and `Esc` to exit. Open the interactive Archify diagram from slide 3. Its buttons illustrate each step in a request.

## 0:00　Open with a business question

Use slides 1–3 to ask the audience a question.

> Does the insurance product with the most applications also have the highest share of applications that turn into policies? Let's see which records the chat uses to answer that.

On the diagram, point out the chat, the specialist agent, and the data source. Start with a simpler calculation using weather data.

## 1:00　Find Tokyo's average March temperature

Paste the prompt into Chat UI, click **送信** (Send), and note the time. The examples use the Japanese prompts and replies from the demo. The English text above each prompt gives you the question to read aloud.

> What was the average March temperature in Tokyo from 2016 through 2025? How many records did you use?

```text
保存されている2016〜2025年のTokyoの3月の平均気温と件数は何ですか。city、count、meanを集計し、日本語で平均気温と対象件数を簡潔に教えてください。個別の気温レコードは不要です。
```

Point to **Weather Guide** and **A2A**. Agent-to-Agent (A2A) is how one agent asks another to do a job. Choose **Check weather** on the diagram while the agent works. Return to the chat and look for **委譲完了** (delegation complete).

> We have **10 records**, one March for each year. Code Mode calculates the average across those records. The result is **11.09°C**.

Compare the answer with slide 4. The temperature comes from the demo dataset.

## 2:10　Compare conversion rates and policy counts

Once the answer finishes, reload Chat UI to start a new conversation. Send the next prompt and note the time.

> Across all pages of the insurance data, how many applications turned into policies for each product? Show the totals and conversion rates to two decimal places.

```text
架空データの全商品について申込から契約への成立率は何％ですか。全ページの集計で、total_applications、total_policies、products配列（product_id、applications、policies、conversion_rate_percentを小数2桁）を求め、総数と商品別の表を日本語で示してください。個人の行は不要です。
```

Point to **Insurance Guide**. On the diagram, choose **Compare products**, then **Return the answer**. The guide writes code that runs in Code Mode, calls the tools, and groups applications and policies by product ID. Check the answer against slide 5.

| Product | Applications | Policies | Conversion |
| --- | ---: | ---: | ---: |
| PRD-001 Fire | 71 | 45 | 63.38% |
| PRD-002 Auto | 54 | 40 | 74.07% |
| PRD-003 Accident | 59 | 41 | 69.49% |
| PRD-004 Medical | 48 | 28 | 58.33% |
| PRD-005 Pet | 68 | 46 | 67.65% |
| **Total** | **300** | **200** | **66.67%** |

> Fire insurance had the most applications at 71. Auto insurance had the highest conversion rate. Forty of its 54 applications became policies. That's **74.07%**.

If time allows, open a fresh conversation for one more question.

> Rank the products by number of policies issued, highest first.

```text
商品ごとの成立件数を多い順に表示して下さい
```

Expect pet (46), fire (45), accident (41), auto (40), and medical (28). The leader changes when you rank products by count instead of rate.

## 3:40　Check the model and agents in Konnect

Open the demo gateway under **AI Gateway**.

1. Under **Agents**, match the weather and insurance agents to the names in Chat UI.
2. Under **Models**, open **Targets** for the provider model. Point to the configured destination and use slide 6 to explain how an administrator chooses a model.
3. Under **Policies**, show the active rules. Open **Context Mesh → MCP Servers → Sources** to show the weather tools and insurance API. Model Context Protocol (MCP) lets AI agents discover and call tools.

## 4:50　Follow one question through Grafana

1. Open **Explore**, select Tempo, and choose **Last 2 hours**. Paste this TraceQL expression and click **Run query**.

   ```traceql
   { resource.service.name = "chat-ui" && name = "a2a.request" }
   ```

2. Open the **Trace ID** that matches the time of your insurance question. Follow `chat-ui` → `ai-gateway` → `insurance-guide` → `context-mesh` → `insurance-api`. Each bar shows how long one step took. If the trace hasn't arrived, run the query again after ten seconds.
3. Find the same Trace ID on the [model calls dashboard](http://127.0.0.1:18081/grafana/d/agent-mcp-llm/agent-mcp-7c-llm). Each row represents one call to a large language model (LLM). Click the **Span ID** for **担当選択** (guide selection). On the left, find the question in `messages[].content`. On the right, find the delegated request in `tool_calls[].function.arguments`.
4. Click **全件に戻る** (show all), then select **回答生成** (answer generation) for the same trace. Compare `choices[].message.content` on the right with the chat answer. Long bodies can be truncated. Protected values appear as `[REDACTED]`.
5. If cost logging is enabled, open Loki in Explore and find the AI Gateway logs for that Trace ID. Check the model and token counts. Sum the estimated costs of provider calls only. Exclude relay traffic to avoid counting the same work twice.

## 6:20　Close the demo

> One question can trigger several model calls. Konnect shows which agents and tools are available. Grafana shows which steps ran and where the time went.

Close with slides 7–8. If the response takes too long, show the sample calculations on slides 4–5 and follow the request on the diagram. End screen sharing and [stop the demo](INSTRUCTIONS.en.md).
