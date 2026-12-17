# Evidence and reuse map

Reviewed 17 December 2026. Local inspection covered code and documentation. AWS review covered public documentation and GitHub sample descriptions and READMEs. No deployments, live account checks or runtime tests were performed.

## Existing work

Paths start at the shared Code_Projects directory.

| Project | Evidence | Reuse and gap |
|---|---|---|
| Connect_Demo/connect-ai-agent-demo-builder | src/lib/prompts/customerIntentRouter.ts and lostCard.ts, src/lib/demo/mockTools.ts and handoffAttributes.ts, src/app/api/aws/connect | Q in Connect router and specialist prompts, prompt deployment, flow discovery and generation, chat and WebRTC test surfaces. Reuse scenario language, failure flags and handoff schema. Tool names are mocks. No verified ACXD deployment path. |
| A2UI_S2S | server/app/agent/plugins/mortgage/graph.py, lost_card/graph.py and lost_card/tools.py, server/app/main.py | Voice and text mortgage comparison, map and slider, internal switch to lost-card plugin, simulated freeze, unfreeze, replacement and fraud escalation. The internal event carries an agent ID. Build explicit checkpoint, resume and Connect contact launch. Mortgage products are illustrative. |
| AIGU/AIGU | aigu/graph.py, delta_calculator.py, agents/risk_triage.py, gatekeeper.py and handover.py | LangGraph governance workflow with change assessment and review roles. Reuse evidence and approval patterns for prompt and tool releases. A release integration with Connect remains to build. |
| connectACXD | Empty at initial inspection | Portfolio planning home. Avoid copying the three projects wholesale. |

**Important mismatch** — The Connect prompt discusses permanent blocking. The visual card demo implements reversible freezing. Give these separate commands, confirmation language and tests before connecting the demos.

## AWS GitHub and documentation matches

| Ref | Source | What to borrow and where the example stops |
|---|---|---|
| A | [AWS Samples · AICC Builder](https://github.com/aws-samples/sample-aicc-builder-for-amazon-connect-ai-agent) | Compare Classic and ACXD generation, including ACXD-only output. Inspect generated assets before extending the local builder. It does not establish equivalent behaviour between the two versions. |
| B | [AWS Samples · Acme Dental](https://github.com/aws-samples/sample-blog-acme-dental-acxd) | Closest first build. Study multi-need ACXD conversations and the serverless API. Supply our own verification, confirmation, transaction and failure semantics. |
| C | [AWS Samples · Step-by-step guides, Cards](https://github.com/aws-samples/amazon-connect-step-by-step-guides-module-library/tree/main/examples/Cards) | Guide presentation and handler flow in the workspace. Cards here are UI components. Build the fraud summary and queue rules. |
| D | [Amazon Connect · Chat UI examples](https://github.com/amazon-connect/amazon-connect-chat-ui-examples) | Customer chat integration and interactive messages. Build the A2UI checkpoint and session link separately. |
| E | [AWS Samples · ACXD with AgentCore Memory](https://github.com/aws-samples/sample-amazon-connect-acxd-agentcore-memory-cdk) | Entry read and exit write using data requests. Add identity checks, consent, deletion tests and authoritative state lookup. |
| F | [AWS docs · Connect test cases](https://docs.aws.amazon.com/connect/latest/adminguide/testing-simulation-test-cases.html) | Native synthetic customer tests starting at the app or flow. Add backend assertions, version comparison and release gates. No matching end-to-end governance repo verified. |
| G | [AWS technical blog · System One on AgentCore Runtime, Chinese](https://aws.amazon.com/cn/blogs/china/agentcore-runtime-managed-elastic-system-one/) | Research lead for low-latency structured classification. No verified native Connect System 1 integration or assumed performance. |
| H | [AWS Samples · Agentic Connect Experience](https://github.com/aws-samples/sample-agentic-connect-experience) | CDK, AgentCore Gateway tools, EV charger support and inbound/outbound patterns. Treat as an adjacent Connect architecture. Validate ACXD integration separately. |

Start with B and C for the first live journey. Use A to evaluate tooling once the manual flow works. Review licensing, resource costs, permissions and teardown before deploying any sample. Check [instance and channel support](https://docs.aws.amazon.com/connect/latest/adminguide/agentic-cx-block.html) separately from [regional availability](https://docs.aws.amazon.com/connect/latest/adminguide/regions.html).
