# Amazon Connect showcase plan

[Portfolio vision and industry stories](VISION.md) · [Connect Customer assessment](CONNECT-CAPABILITIES.md) · Planning baseline · 17 December 2026 · [First demo and test script](FIRST-DEMO.md) · [Code inventory and AWS references](SOURCES.md)

## How we build and release

[Build principles](BUILD-PRINCIPLES.md) · [Release checklist](RELEASE-CHECKLIST.md) · [Cost examples and tagging](finops/README.md) · [CloudFormation budget](infra/finops/monthly-budget.yaml)

Use the existing Connect Customer instance as a protected input. Build all other dependencies from source through portable CI, with CloudFormation by default. Each demo includes least-privilege access, CloudWatch Omni, budget controls and a tested removal path.

**Start with the [junior account foundations and release runbook](pipeline/README.md).** Run `make check` for offline tests, CloudFormation linting, ACXD draft validation and cost examples. Run `make package` from a clean commit for the release archive. The portable pipeline supports reviewed infrastructure changes and sandbox cleanup. The ACXD draft remains unpublished. Live validation is outstanding.

## The first banking showcase

Halfway through comparing mortgages, the customer says **“Hang on. My card’s gone and there’s a payment I don’t recognise.”** The mortgage screen pauses. A fraud specialist receives the reason for transfer and the verified action history, without the mortgage details. Later, the customer can pick up the comparison where they left it.

Run it twice. On the second run, the card service times out after accepting a request. Ask the audience whether the card is blocked. Show how the specialist finds the answer without issuing a second command. The audience sees the difference between a fluent answer and a trustworthy service.

**Start with #2 and #3.** They tell a complete story in three minutes before the mortgage integration exists. Use #1 for the baseline. Add #6 for the signature moment, then #7 to show what happens on the next contact. Banking is the first setting because the existing projects already overlap there.

## Ranked catalogue

The [industry examples](VISION.md#eight-additional-demonstrations-beyond-banking) extend these capabilities into hotels and healthcare. Start with hotel housekeeping after the first banking handoff to test reuse early.

Rank reflects estimated incremental integration difficulty assuming the shared parts below exist. 1 means configuration, 2 one service boundary, 3 multiple surfaces, 4 cross-session or experimental work, 5 system-wide coordination. These are planning estimates. Letters in the last column link to [reviewed sources](SOURCES.md). A dash marks an original experiment without a verified direct sample.

| Rank | Level | What the audience does or sees | What proves it worked | Shared parts | AWS fit |
|---|---|---|---|---|---|
| 1 | 1 | **Same caller, two routes.** Say “the ATM kept it” and then “I found it” to the existing Q router and the new ACXD journey. | Compare intended destinations, turns and wrong actions on identical scripts. | CASE TEST | A |
| 2 | 2 | **The last safe moment.** Withdraw permission just before a permanent block, then confirm on a fresh run. | Zero writes on withdrawal, one confirmed sandbox write on success. Show the receipt. | CASE API TRACE | B |
| 3 | 2 | **The informed specialist.** Mention a suspicious payment halfway through the journey. | Connect takes the fraud exit. An agent accepts the contact and sees the unresolved issue and last verified action. | CASE DESK TRACE | B C |
| 4 | 3 | **Break it live.** The audience chooses an outage before or after a write. | Both look like timeouts. Reconciliation recovers the true state or reports uncertainty without duplicate writes. | API DESK TRACE TEST | B partial |
| 5 | 3 | **Synthetic customer challenge.** Change a prompt so it mishandles a correction. Run the same customers against both versions. | A failed test identifies the first bad turn and stops promotion. | TEST TRACE GATE | F |
| 6 | 3 | **Mortgage interrupted.** Start in the voice and visual app, switch to Connect chat for cards, then return. | Original slider value survives. No income or property fields reach the card desk. | CASE UI DESK TRACE | C D |
| 7 | 4 | **Remember, then forget.** Return by voice after chat. Revoke recall and try again. | Recall only the permitted case reference after identity checks. No recall after opt-out or for another identity. | CASE MEMORY API TEST | E |
| 8 | 4 | **Two-speed agent.** Interrupt a long lookup with “stop” or “that wasn’t me.” Race a fast classifier against a deliberative agent. | Show latency, missed stops and false interruptions. A late answer cannot revive a cancelled action. | CASE API TRACE TEST | G |
| 9 | 4 | **An AI change faces review.** A developer adds a new tool permission. AIGU requests evidence and a reviewer rejects it. | Old version stays live. Corrected version passes tests and receives explicit approval. | GATE TEST TRACE | A F partial |
| 10 | 4 | **Service calls first.** A failed replacement dispatch starts an opted-in callback to a test endpoint. Customer has already resolved it via chat. | Suppress stale outreach, deduplicate events and show why no call was made. | API CASE MEMORY TRACE | H |
| 11 | 5 | **Incident control room.** Simulate 500 failed payments during an outage. Let a supervisor switch from individual investigation to incident handling. | Compare queue depth, repeat contacts and escalations with the same arrival trace. Preserve a priority path for fraud. | CASE API DESK TEST TRACE GATE | F H partial |
| 12 | 5 | **Bring your own crisis.** Swap the bank for an EV charging network. A stranded driver needs assistance during a regional outage. | Replace the tools, vocabulary and policy. Replay #4 and #11 unchanged at the event level and count changes to shared code. | All except UI and MEMORY required | B H partial |

### #13 [Junior onboarding · One phone, two people](ONBOARDING.md)

Start with guided document checks and Live Sync at level 2. Add private phone handover and adult re-authentication at level 3, then simulated shared-camera participation and asynchronous exception review at level 4. Measure how many families finish without a branch visit or a scheduled video call. Reuses CASE, API, DESK, UI, TRACE and TEST.

## Build once

| Tag | First owner | Boundary to keep stable |
|---|---|---|
| CASE | #1 | Versioned journey reference, intent, verification status, risk flags, confirmed action and next step. Channel identity stays separate from verified customer identity. |
| TEST | #1 | Synthetic scenarios with expected exits, allowed writes and forbidden disclosures. Run by script first, automate in #5. |
| API | #2 | Sandbox service with lookup, explicit confirmation, idempotent command, status by request ID and reset. Use ACXD data requests first. Add an MCP adapter only for a second consumer. |
| TRACE | #2 | Time-ordered, redacted events keyed by journey and contact. Show input category, branch, service receipt, handoff and timings. |
| DESK | #3 | Connect queue routing and a workspace guide driven by allowlisted contact attributes. Handle missing information explicitly. |
| GATE | #5 | Versioned test results and a release decision. Start with a manual checklist, integrate AIGU in #9. |
| UI | #6 | A2UI checkpoint and restore, plus a Connect chat launch. One owner of the conversation at a time. |
| MEMORY | #7 | Identity-scoped, expiring continuity with opt-out. Read current transaction status from API on every return. |

## What to build in each wave

1. **Prove native Connect.** Baseline #1, deliver #2–3 and record the clean and interrupted paths. Stop here for a short executive demo.
2. **Prove reliability.** Test the same command and receipt pattern with hotel housekeeping. Add #4–5 across both industries. Make the failure selectable and the run resettable. Reuse the same evidence for every later release.
3. **Show continuity.** Build the midnight arrival and healthcare appointment stories alongside #6–7. Demo the same session first, then a fresh contact. Keep mortgage state outside ACXD.
4. **Run experiments.** #8 and #9 can proceed independently once #5 works. #10 needs a reliable case lookup and contact preferences. Bring them together in #11, then use #12 to test portability.

### System 1 experiment

Treat System 1 as a latency-sensitive decision pattern. Start with rules, compare a small classifier and a single deliberative model on the same held-out utterances. Include “stop”, “don’t stop”, corrections, background speech, ambiguous fraud and benign interruptions. First run in shadow mode against the existing A2UI stream. Validate which events a live channel exposes before claiming mid-speech intervention in Connect.

The fast path may pause, flag or defer. The slower path investigates and proposes. The service checks the current action version, verification and confirmation at commit time. If the write already happened, show the receipt and escalate. Measure end-of-utterance to pause separately from transcription-to-decision, with p50/p95, false stops, missed stops, cost per resolved case and stale commits. Adopt the classifier only if it improves latency without degrading safety on the shared suite.

### How to present it

- **Three minutes for a sponsor** — #2 → #3. Show customer and specialist side by side.
- **Ten minutes for an architect** — #6 → #3 → #4 → #5. Open the Connect flow, ACXD exit, request receipt and failed regression.
- **Twenty minutes for an innovation team** — #8 → #11 → #9. Let the audience choose the interruption and the incident policy. Label simulated load separately from measured live contacts.

Every showcase ships with synthetic fixtures, a reset, a failure path, an architecture view, measured results and a clearly labelled recorded fallback. Track actual service usage per run before scaling. No live customer data or real financial actions.
