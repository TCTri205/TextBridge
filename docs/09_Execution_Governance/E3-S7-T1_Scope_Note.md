# E3-S7-T1 Scope Note - Webhook Callback Contract Boundary

## Context

- Issue: `TextBridge-urf.4.7.1` (`E3-S7-T1`)
- Story: `E3-S7` - Webhook callback contract + signing fields
- Sprint: `S3`
- Gate/Risk: `Webhook integrity prep`

## Scope Lock

### In Scope

1. Define the contract-boundary deliverable for webhook callback payload and signing-related headers before implementation.
2. Produce an implementation plan for downstream subtask `E3-S7-T2`.
3. Map acceptance criteria, verification intent, and done evidence to authoritative documents.
4. Record the current spec gap: request-side `webhookUrl` exists, but callback headers/payload contract still needs explicit documentation alignment.

### Out of Scope (Non-goals)

1. No runtime webhook retry or DLQ behavior changes in this subtask; that belongs to `E3-S8`.
2. No anti-replay enforcement details, timestamp-window rejection logic, or HMAC verification implementation in this subtask; that belongs to `E3-S9` and `E7-S3`.
3. No unrelated frontend UX documentation changes.
4. No deployment policy or secret-management changes in this subtask.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S7-T1`.

## Required Output 2: Implementation Plan (for E3-S7-T2)

1. Extend the callback contract documentation so the payload model is explicit for terminal webhook events, including required identifiers and status/event fields already implied by `WebhookDeliveryV2` and `WebhookDeliveryAttemptV2`.
2. Define canonical signing-field names for the callback request contract and document how they relate to the callback payload without specifying anti-replay policy beyond the existence of signing metadata.
3. Align OpenAPI and schema documentation so the initiating request field `webhookUrl` and the downstream callback payload/header contract are described consistently.
4. Review frontend-facing contract notes only for request-originating fields (`RenderRequestV2.webhookUrl`) and update them only if callback-contract clarification changes FE-visible assumptions.
5. Add focused callback contract verification for payload shape and signing-field presence, with failures scoped to contract mismatch rather than runtime security policy.
6. Prepare issue evidence for closure: touched contract docs/spec paths, contract test output, and a short note describing the scope boundary against retry/anti-replay work.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E3-S7` objective, acceptance criteria (`Headers/payload model dung spec`), gate/risk framing, and expected evidence direction (`Callback contract tests`). |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E3-S7`, including required output `Webhook callback contract + signing fields`, verification `Callback contract tests`, and no-touch boundary for unrelated FE docs. |
| API contract source of truth for request boundary and future callback schema alignment | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Canonical API contract already defines `RenderRequestV2.webhookUrl`; downstream callback payload/header contract must be aligned here for implementation. |
| Detailed payload and delivery-attempt field semantics | `docs/04_API_Contracts/Schemas.md` | Defines `WebhookDeliveryV2` / `WebhookDeliveryAttemptV2` field vocabulary (`deliveryId`, `attemptNo`, terminal `eventType`) and notes that callback verification uses signing/timestamp metadata. |
| FE-facing contract impact boundary | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Confirms FE-visible surface is currently the request-side `RenderRequestV2.webhookUrl`; helps keep this story from drifting into unrelated FE contract edits. |
| Operational background for optional callback delivery handling context | `docs/07_Infrastructure_DevOps/Deployment.md` | Provides deployment-time context for webhook verification setup, but is supporting context rather than the primary contract source. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and verification/gate intent are mapped to authoritative sources.
- [x] Implementation plan is constrained to downstream `E3-S7-T2` scope.
- [x] Scope boundaries against retry/DLQ and anti-replay work are explicit.
- [x] No-touch boundary is preserved (no unrelated FE documentation edits).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S7-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.
