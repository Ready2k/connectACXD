# Amazon Connect showcase vision

**We want to show what excellent service looks like when the customer changes the plan.**

A patient needs a different appointment but cannot lose the one they have. A hotel guest lands after midnight and discovers the room they need is unavailable. A homebuyer interrupts a mortgage conversation to report a missing card. In each case, the customer has a reasonable question. *What has actually happened, and who is going to help me now?*

We will build a portfolio of live, repeatable demonstrations in Amazon Connect and Agentic CX Designer (ACXD) that answer that question. The audience will be able to change the story mid-conversation and follow the consequences from the customer's screen to the frontline team and the underlying service.

[Delivery roadmap](README.md) · [First build](FIRST-DEMO.md) · [Existing assets and AWS examples](SOURCES.md)

## What we want to achieve

| Audience | What they should leave able to explain | What we will put in front of them |
|---|---|---|
| Service leaders | Where automation saves effort and when a person adds value | A three-minute journey with a visible outcome, a change of mind and a recovery |
| Frontline teams | What the customer was promised, what is verified and who acts next | The actual Connect agent workspace alongside the customer conversation |
| Architects and builders | How ACXD, Connect flows and backend services divide responsibility | A trace from one customer utterance through a data request, service response, exit branch and queue |
| Operations and governance teams | How to detect a regression, contain an incident and decide whether to release a change | Repeatable synthetic contacts, a failed release check and a supervisor intervention |

The portfolio succeeds when we can demonstrate all four perspectives on the same incident. A presenter should be able to start with a short customer story and open up the technical detail without switching to an unrelated example.

## Three flagship stories

### Healthcare · Keep my appointment

> “Could I move Tuesday’s appointment to Friday? Please keep Tuesday until I know I can get there.”

The patient sees two Friday slots while speaking to the assistant. They choose one, then ask for help arranging transport. The assistant explains which slot is still booked and passes the transport request to a coordinator. While they talk, the audience gives the Friday slot to another synthetic patient.

**The reveal.** The coordinator sees that Tuesday is still confirmed and Friday is no longer available. They offer an alternative. Only once the patient agrees and the scheduling service confirms the change does the screen replace Tuesday. The appointment history proves the patient never lost their place.

The distinctive challenge is **preserving a commitment while exploring alternatives**. Start with fictional scheduling and transport services. Keep clinical details out of the handoff. Requests for clinical advice go to a designated human team. Diagnosis, clinical prioritisation and treatment recommendations are outside this portfolio.

### Hotels · The midnight arrival

> “Our flight was delayed. We’ll arrive at 1 a.m. Is the step-free room we booked still available?”

The hotel has taken the assigned room out of service. The guest sees alternatives on their phone while staying in the conversation. The first option is an upgraded room that fails the step-free requirement. The assistant rules it out. A sister property has a suitable room, but only the duty manager can approve the transfer and transport.

**The reveal.** The audience withdraws the last suitable room just before approval. The manager sees the failed availability check, the guest’s requirement and the outstanding transport request. The original reservation stays open. The guest receives a named next step and no false confirmation. On a second run, the room is secured and transport is dispatched once.

The distinctive challenge is **coordinating several teams around one promise**. A property, a room and a taxi each have independent status. The guest should never have to reconcile them.

### Banking · The interrupted mortgage

> “Hang on. I’ve lost my card and there’s a payment I don’t recognise.”

Pause the mortgage comparison, route the card concern to a fraud specialist and restore the comparison when the customer returns. Let the audience interrupt before confirmation or drop a response after a sandbox block succeeds.

**The reveal.** The specialist can distinguish an unsubmitted action from a completed action with a missing response. They see no mortgage income or property details. The customer returns to the same comparison and term.

The distinctive challenge is **continuity across journeys with different permissions**. Existing mortgage and card prototypes give us a starting point. The [first build](FIRST-DEMO.md) isolates the card action and human handoff so we can prove those boundaries first.

### Junior accounts · [One phone, two people](ONBOARDING.md)

“Do we both have to come into the branch?” A parent and child apply from home, together in one shot or taking turns on the same phone. The child gets a private, age-appropriate view. The parent returns to authorise submission. Show a routine opening with no scheduled call, then a case where the bank reviews one document while the family gets on with their day.

## Eight additional demonstrations beyond banking

Complexity is relative to the [shared components](README.md#build-once). Each row can stand alone or extend a flagship. The last column gives the presenter a concrete test.

| Level | Scenario | Reuse | Audience intervention and proof |
|---|---|---|---|
| 1 | **Clinic directions** · find the right entrance | CASE TEST | Change the appointment site mid-chat. The directions update without revealing the appointment reason. |
| 1 | **Hotel concierge** · answer a late arrival question | CASE TEST | Switch properties. Breakfast times and reception hours follow the selected property. |
| 2 | **Appointment proxy** · a relative calls on someone’s behalf | CASE API DESK | Remove delegated permission. Offer general help without confirming a booking exists. |
| 2 | **Housekeeping by voice** · request towels, then correct the quantity | CASE API TRACE | Repeat the request through chat. One work order shows the final quantity. |
| 3 | **Clinic waiting list** · offer a cancelled slot to opted-in patients | API MEMORY TEST | Two people accept the same offer. One gets the slot, the other keeps their existing booking. |
| 3 | **Conference check-in** · switch from voice to a visual room selector | UI CASE API | Interrupt with “keep my original room”. The late selection response cannot override the cancellation. |
| 4 | **Clinic closure** · recover a day’s appointments | DESK TRACE TEST GATE | Close a fictional site. Compare individual handling with coordinated rebooking. Count unresolved bookings and duplicate messages. |
| 5 | **Stranded flight** · absorb a sudden wave of arrivals across hotels | API DESK TRACE TEST GATE | Remove one property during a simulated surge. Show unmet room requirements, double bookings, queue depth and recovery time. |

## What we build once and what changes

Amazon Connect owns the contact, channel, queue and human transfer. ACXD manages the conversation, requests data and signals an outcome to the flow. A sandbox service owns the facts and verifies any action before committing it. A shared timeline lets the audience inspect those boundaries.

| Shared capability | Healthcare | Hotels | Banking |
|---|---|---|---|
| Confirmed state | Booked appointment | Secured room and transport status | Verified card status |
| Proposed change | Alternative slot | Alternative property | Permanent block |
| Reason to pause | Transport unresolved | Required room unavailable | Suspicious payment |
| Human owner | Booking coordinator | Duty manager | Fraud specialist |
| Evidence of completion | Updated booking reference | Reservation and dispatch receipts | Block receipt |

Keep scenario language, permissions, tools and synthetic records specific to each industry. Share the contact reference, confirmation checks, event format, test runner, workspace layout and reset controls. The first portability test is to run the same “response lost after success” test against a card action and a hotel work order. Record every change needed outside the two service adapters.

## Where we push further

- **Two-speed agents.** During a slow room search, say “stop”. Test whether a fast System 1 classifier can pause work sooner than a single deliberative agent. Compare against simple rules, include “don’t stop”, and measure false interruptions and missed stops. Keep the ability to commit a change in the service.
- **A conversation with a screen.** Let the caller point to a slot or a room while talking. Introduce a conflict between a tap and a spoken correction. Make the resulting choice visible and ask for confirmation when intent is unclear.
- **A contact centre under pressure.** Replay the same synthetic arrival pattern before and after a supervisor changes policy. Show who is still waiting, which promises are outstanding and where handling time actually moved.
- **AI that can fail its own release review.** Introduce a prompt that accepts an unsuitable room. A synthetic guest exposes the regression. The existing governance prototype can supply a review workflow once the test evidence is available.

## Build order and measures of success

1. **Establish the baseline in banking.** Use the existing prototypes to prove one confirmed action, one cancellation and one live Connect handoff. Capture each result in the same timeline.
2. **Test reuse immediately in hotels.** Deliver housekeeping first, then the midnight arrival. This tests duplicate requests and coordination across teams before we invest in a general framework.
3. **Prove the harder booking constraint in healthcare.** Deliver appointment changes and proxy access. Demonstrate a contested slot and a permission change with the same test controls.
4. **Scale the strongest stories.** Choose the two-speed experiment or the disruption simulation based on measured friction in the earlier runs. Compare with the baseline before adopting additional complexity.

For every flagship, run the normal journey, a correction, a service failure and a human transfer. Capture the following measures against the same fixtures and publish the run count alongside the results.

| Question | Evidence we will collect |
|---|---|
| Did the person get the promised outcome? | Service receipts matched to spoken and displayed confirmations, plus unresolved cases with an owner |
| Did the handoff reduce effort? | Facts the customer had to repeat, excluding required identity checks, and time until the specialist could act |
| Did the system respect the boundaries? | Duplicate or unauthorised actions, false confirmations and unrelated fields exposed. Any occurrence blocks a showcase release. |
| Was the experience responsive and economical? | Median and p95 response time, cost per completed journey and time to reset |
| Did reuse pay off? | Shared tests passed unchanged and changes required in shared code for each new industry |

**Ready to present** means a second presenter can reset the scenario, run it live, explain a failure from the evidence and identify every simulated dependency. Use synthetic identities, sandbox actions and test destinations throughout. Label recordings and simulated demand explicitly.

This document describes the intended portfolio. The [inventory](SOURCES.md) records what exists today. The measures above are proposed acceptance criteria, with results to be collected during delivery.
