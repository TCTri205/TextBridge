# E3-S8-T1 Scope Note - Callback Retry Policy and Dead-Letter Boundary

## Context

- Issue: `TextBridge-urf.4.8.1` (`E3-S8-T1`)
- Story: `E3-S8` - Callback retry policy + dead-letter semantics
- Sprint: `S3`
- Gate/Risk: `API resilience`

## Scope Lock

### In Scope

1. Define the task boundary for callback retry policy and dead-letter semantics before implementation starts.
2. Produce an implementation plan for downstream subtask `E3-S8-T2`.
3. Map acceptance criteria, verification intent, and done evidence to authoritative documents.
4. Record the current contract gap: internal callback-delivery fields already imply retries and DLQ state, but the retry policy and dead-letter transition rules are not yet locked as an explicit implementation contract.

### Out of Scope (Non-goals)

1. No callback signing-header or payload-shape contract changes in this subtask; that boundary belongs to `E3-S7`.
2. No anti-replay window, timestamp-skew rejection, or runtime signature-verification work in this subtask; that belongs to `E3-S9` and `E7-S3`.
3. No product-requirement narrative edits or roadmap reshaping.
4. No frontend polling UX changes unless a callback retry decision becomes part of an existing public contract, which is not required by the current story AC.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S8-T1`.

## Required Output 2: Implementation Plan (for E3-S8-T2)

1. Lock the operational retry policy for callback delivery using exponential backoff, explicit retry ceilings, and a deterministic terminal transition to `DEAD_LETTER`.
2. Clarify which callback failures are retryable versus terminal so the implementation does not loop indefinitely or mask regressions with uncontrolled retries.
3. Align the implementation with the existing internal schema vocabulary around `WebhookDeliveryV2` and `WebhookDeliveryAttemptV2`, especially `attemptCount`, `maxAttempts`, `nextRetryAt`, `deadLetteredAt`, `attemptNo`, and retry `decision`.
4. Preserve the current public request boundary (`RenderRequestV2.webhookUrl`) unless a public-facing contract change is strictly required; callback retry orchestration should remain an internal operational concern by default.
5. Add focused verification for backoff progression, retry-cap enforcement, and stable dead-letter transition behavior.
6. Prepare issue evidence for closure: touched implementation/spec paths, callback retry test output, and a short note that separates retry/DLQ semantics from signing and anti-replay work.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E3-S8` outcome, acceptance criteria (`Exponential backoff + max attempts + DLQ path stable`), and required evidence direction (`Callback retry tests`). |
| Story/task execution contract (`required_outputs`, `verification`, `done_evidence`, `no_touch`) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E3-S8`, including required output `Callback retry policy + DLQ semantics implementation`, verification `Callback retry tests`, and `No Touch` boundary for product narratives. |
| Public API request boundary that triggers callback delivery | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Canonical public contract defines the render request surface and helps keep this story from drifting into unrelated endpoint or payload redesign. |
| Internal callback-delivery field semantics already present in the contract corpus | `docs/04_API_Contracts/Schemas.md` | Documents `WebhookDeliveryV2` and `WebhookDeliveryAttemptV2`, which already encode retry/DLQ-related fields that the implementation must honor consistently. |
| Gate posture against hiding regressions with retries | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | States that retries must not be used to hide system regressions and provides the resilience/security gate framing for this story boundary. |
| Frontend impact boundary | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Confirms FE currently consumes request-side `webhookUrl` and generic polling hints, not callback-delivery internals, which keeps this task focused on backend semantics. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and verification intent are mapped to authoritative sources.
- [x] Implementation plan is constrained to downstream `E3-S8-T2` scope.
- [x] Scope boundaries against signing and anti-replay work are explicit.
- [x] `No Touch` boundary for product narratives is preserved.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S8-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.
