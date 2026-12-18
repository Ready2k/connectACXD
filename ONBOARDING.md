# Junior account onboarding · One phone, two people

[Watch the 1m 55s concept film](promo/junior/Junior-Accounts.mp4) · [24-second fraud sequence](promo/junior/Fraud-Simulation.mp4) · [Storyboard](promo/junior/story.jpg) · [Vision](VISION.md) · [Catalogue #13](README.md#ranked-catalogue)

[Connect Customer capability assessment](CONNECT-CAPABILITIES.md) · [Business and technical architecture](output/pdf/Junior-Architecture.pdf) · [Browse both options](architecture/junior-accounts.html)

[Build principles](BUILD-PRINCIPLES.md) · [Junior account cost examples](finops/README.md) · [Release evidence](RELEASE-CHECKLIST.md)

**“Do we both have to come into the branch?”** The parent and child are together at home. They complete one guided application on one phone. The design target is zero branch visits and zero scheduled video calls for routine cases. If a check needs review, the family can put the phone down while the bank works on that specific issue.

This is a fictional bank journey. Use synthetic documents, illustrated participants and simulated identity results throughout the junior demo. Do not collect a child's face or voice. Actual remote eligibility and evidence requirements would need bank approval.

## Three-minute walkthrough

| Time | Family moment | What to show |
|---|---|---|
| 0:00 | “We’re both here. Can we do this now?” | Parent signs into the demo app. Show a checklist for the parent, the child and the final review. Offer “Together on camera” or “Pass the phone”. |
| 0:25 | “Will this document do for my child?” | ACXD retrieves the fictional junior policy. Live Sync offers a sample image card in Touchpoint. The parent opens the private scanner in the bank app. A cropped sample document prompts a retake. Show separate results for the adult’s identity, the child’s evidence and the adult’s authority to apply. |
| 1:00 | “Ready for your turn?” | Demonstrate one of the two participation paths below. The child can ask for help or stop. The app hides the parent’s balances, documents and contact details. |
| 1:40 | “What can I do with my account?” | Switch to a plain-language explanation of the fictional account. The child chooses a card colour and confirms they want to continue. Keep participation separate from adult authorisation. |
| 2:05 | “Please pass the phone back.” | Parent unlocks the review with fresh authentication, checks the details and confirms submission. A child’s tap cannot submit the application. |
| 2:30 | “Are we finished?” | Show a simulated opening receipt on the clean run. Replay with authority evidence unresolved. Show “Saved for review”, an application reference and an in-app update when reviewed. Offer Connect help on demand. |

## Two ways to take part

- **Together on camera.** Show a simulated shared preview with both people in the frame. Guide them through separate turns. Switch to a private adult video for the spoken challenge. Keep the child outside the capture. [Amplify Face Liveness](https://ui.docs.amplify.aws/react/connected-components/liveness) lists multiple faces as an error. A shared shot alone cannot establish identity or parental authority.
- **Pass the phone.** The parent starts the handover. Close the private view and disable back navigation to adult data. Give the child a restricted session tied to the same application. Return to an adult authentication screen on completion, timeout or interruption. A handover records participation but cannot independently prove physical proximity.

If either participant is absent, save progress and invite them to resume together. If the fictional policy requires independently verified co-presence, route uncertain cases to review. Never infer a family relationship from facial similarity.

## Check presence while the parent speaks

Start one private audio and video capture before revealing a fresh random phrase. Keep the parent’s face in view throughout the response. Assess liveness on the video frames covering the spoken words. Check that visible speech aligns with the audio. The bank must bind the audio, video, challenge and response interval to the same single-use attempt. Scoring may finish afterwards. An earlier selfie cannot satisfy this requirement.

Simulate these signals until the integration is proven. [Rekognition Face Liveness](https://docs.aws.amazon.com/rekognition/latest/dg/face-liveness.html) scores a prompted video selfie. Its result alone cannot establish that the person on screen spoke the phrase. Neither a transcript nor matching timestamps prove speaker identity. Require trusted capture and independently validated audiovisual checks before relying on this path. Keep uncertain attempts pending and offer assisted verification.

## The moment to demonstrate twice

Keep both participants and all identity results identical. Change only the simulated authority evidence. On run one, the family finishes at home. On run two, a Connect task gives the specialist the outstanding question and a secure case reference. The family can leave and return after an update. Only offer a live call if requested or needed to resolve the exception.

Measure completion without a branch visit or live call, family time in the app, elapsed review time, colleague minutes and repeat uploads. Count pending applications separately from completed ones. Fail the demo if a child can see adult data, submit an application or bypass an unresolved check.

## Fraud simulation · 01:21.6–01:45.6

Use a separate synthetic applicant, JR–2087. The phrase “Four green kites” matches, but the extracted date (21 May 2015) differs from the simulated issuer record (12 May 2015). Adult liveness is inconclusive. The bank blocks automatic opening, saves one pending application and routes a single Connect review task. These are scripted results, with no live issuer lookup, voice cloning or biometric evaluation.

[Page 8 · ACXD contact and Live Sync](architecture/Junior-ACXD.png) · [Page 9 · Custom AWS app and Bedrock](architecture/Junior-Native-AWS.png)

## Service quality · 01:45.6–01:50.4

The supervisor scene is a composite mockup. The app reports a safe retry code. ACXD follows the corresponding tagged branch. A supervisor uses Connect conversational analytics (Contact Lens) to review eligible transcripts. Verify that the selected voice contact produces the expected records before demonstrating it live. Count actual uploads and account openings from the bank system.

## Reusable onboarding components

The “Will this do?” scanner and optional adult challenge below can also run as a standalone adult onboarding demo. The junior journey uses simulated outcomes for both participants.

## Build in three increments

1. **Guided document check · complexity 2.** Start with a mobile web app, Touchpoint, ACXD knowledge search, Live Sync and four synthetic fixtures. Use predefined extraction results first. The knowledge base explains policy. A versioned rules service determines the next step. Never add customer uploads to the shared knowledge base.
2. **Capture and specialist assistance · complexity 3.** Add camera capture, quality checks, extraction and a Connect queue. Pass the reference and safe status codes to the workspace. Keep image processing outside the conversational context. Pause any screen share before sensitive capture. Live Sync guides the app. Human support is a separate transfer.
3. **Identity challenge lab · complexity 4.** Simulate outcomes by default. Test the same-video requirement above independently of any portrait comparison. Generate a fresh, short-lived, single-use phrase per attempt. For A, Connect agentic voice recognises speech and ACXD passes the latest utterance via a scoped data request. For B, use Transcribe on the app’s own audio. In both, the bank checks the single-use phrase. A correct response cannot establish human origin or rule out generated audio. Offer an equivalent assisted path for speech, hearing, camera or language barriers. Keep any real media out of logs, recordings and the demo dataset.

## Document and adult challenge tests

Use a fictional policy accepting a utility bill in the applicant’s name at the stated address issued within 90 days. Pin the fixture clock. These rules are illustrative.

| Audience choice | Expected behaviour |
|---|---|
| Date cropped | “I can’t see the issue date. Please include the top of the page.” No eligibility decision. |
| Bill issued 91 days ago | Explain the 90-day rule and offer alternatives. No pointless retake. |
| Readable recent bill for another person | Offer a different document or review. Do not read the other name aloud. |
| Matching bill issued 90 days ago | Mark the address evidence step complete under the demo rule. Keep identity checks separate. |
| Correct phrase and inconclusive video liveness | Show both results. No automatic approval. |
| Earlier successful selfie followed by correct speech, or replayed audio over a silent face | Reject the attempt even if the words match. Keep the application pending. |
| Expired phrase, interrupted capture or declined camera | Invalidate the previous attempt and offer retry or assistance. Preserve progress. |
| Transfer then double submission | Same application reference, one submission receipt, no raw document or biometric data in the guide. |

Measure time to recover from the first failed upload, unnecessary retakes, repeated answers after transfer and incorrect advances. A false claim of verification blocks the demo.

## Reuse and AWS references

Reuse CASE, API, DESK, UI, TRACE and TEST. Add a document capture component for hotel pre-arrival registration and healthcare referral paperwork. Change the evidence policy and permitted fields for each setting. Keep biometric checks optional and independent of capture.

- [Live Sync agent node](https://docs.aws.amazon.com/connect/latest/adminguide/acxd-live-sync.html) and [ACXD knowledge bases](https://docs.aws.amazon.com/connect/latest/adminguide/acxd-knowledge-bases.html) cover guided actions and policy retrieval. Validate target instance support before implementation.
- [Amazon Textract AnalyzeID](https://docs.aws.amazon.com/textract/latest/dg/how-it-works-identity.html) documents US ID extraction. Validate a separate extraction route for UK documents and bills. A readable document still needs an authenticity check.
- [AWS online identity verification sample](https://github.com/aws-samples/online-identity-verification) illustrates [Face Liveness](https://docs.aws.amazon.com/rekognition/latest/dg/face-liveness.html) and face comparison. The [Agentic CX block](https://docs.aws.amazon.com/connect/latest/adminguide/agentic-cx-block.html) provides speech engine selection. The custom build uses [Amazon Transcribe](https://docs.aws.amazon.com/transcribe/latest/dg/what-is.html). No production identity assurance or real account opening is claimed.
