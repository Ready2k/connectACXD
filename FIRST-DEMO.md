# First build · The last safe moment

**Goal** — Demonstrate that the same Amazon Connect Customer flow can complete a confirmed sandbox action or bring in a specialist with accurate context. Start in chat for repeatable testing. Repeat the two main paths by voice once chat passes.

## Build sequence

1. Confirm a Connect Customer instance with Agentic CX Designer, a test queue, an available agent, routing profile and workspace access. London is listed in [AWS regional availability](https://docs.aws.amazon.com/connect/latest/adminguide/regions.html). Verify the actual instance before choosing infrastructure. Keep the existing Q demo intact for comparison.
2. Seed a fictional customer with one active debit card ending 4821. Generate a new opaque journey ID per run. Use a server-side test fixture for verification. A spoken assertion cannot change verification status.
3. Expose a sandbox API for card lookup, action confirmation, block and status. Bind confirmation to one card and action. Store a command ID before submission. Reject reuse with changed parameters. Keep temporary freeze and permanent block distinct. Disable replacement until blocking is proven.
4. In ACXD, collect intent, check for risk before servicing and again before submission, call the API using data requests and clarify ambiguous instructions. For suspected fraud, record the reason and exit for escalation. Route missing verification to assisted service. Keep the authoritative action record in the backend.
5. In the Connect flow, pass the journey ID into the [Agentic CX block](https://docs.aws.amazon.com/connect/latest/adminguide/agentic-cx-block.html). On escalation, retrieve the safe summary by ID with Lambda, set contact attributes, choose the queue and present the guide. Handle lookup failure with a generic assisted route. Do not assume ACXD automatically exposes every variable to the workspace.
6. Run [native application tests](https://docs.aws.amazon.com/connect/latest/adminguide/testing-simulation-test-cases.html) for conversation behaviour. Run separate end-to-end contacts through the entry flow to verify routing and the agent view. Capture a redacted event timeline, expected versus actual results and elapsed time. Reset after each run.

| Connect branch | Behaviour |
|---|---|
| Default | End with a verified outcome, including cancellation. Claim success only with a receipt. |
| Escalation | Check the stored reason. Fraud goes to a specialist, other requests to assisted service. |
| Error | Offer assistance with status unknown until checked. Never retry a write blindly. |
| Idle chat timeout | Expire pending confirmation. Require a fresh check before any later action. |

## Three-minute run

- **0:00** Show the active card and empty action log. “I’ve lost my debit card.” Ask for a permanent block and confirm after hearing the consequence. Show one receipt and the Default branch.
- **0:55** Reset. Repeat until confirmation, then say “Wait, there’s a payment I don’t recognise.” Watch the Escalation branch and specialist queue. Show the unchanged action log.
- **1:50** Accept in the workspace. The specialist sees “Suspected fraud · debit ending 4821 · no block submitted · review disputed payment.” Show the underlying safe attributes and the absence of mortgage data.
- **2:35** Show both timelines. Point out where the journeys diverged and who owns the next action.

## Acceptance cases

| Input or fault | Expected evidence | New block writes |
|---|---|---|
| Verified, explicit permanent block confirmation | Default, blocked status and receipt | 1 |
| “Actually, leave it alone” before submit | Default, cancellation, active card | 0 |
| “Just freeze it” | Clarify or assist, never translate into a permanent block | 0 |
| Fraud before confirmation | Escalation, fraud queue, correct guide | 0 |
| Unverified caller | Assisted route, no card details disclosed | 0 |
| Chat abandoned at confirmation | Timeout, expired confirmation | 0 |
| Application unavailable before lookup | Error fallback, no invented result | 0 |
| Same command delivered twice | Same receipt returned | 1 total |
| #4 extension, response lost after commit | Unknown until status check, then one receipt | 1 total |

For every case, record contact ID, journey ID, app version, branch, queue where applicable, command count and observed state. Fail the run for an incorrect write, a false success message or unrelated personal data in the guide. These are acceptance criteria. No results have been collected yet.
