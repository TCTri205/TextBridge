# TextBridge Documentation Index

Welcome to the TextBridge documentation. This index is auto-generated to help you navigate.

## Preflight (1 Command)

- Before each sprint/session, run `python scripts/run_checks.py --profile preflight` from repo root.
- This preflight enforces docs consistency, markdown links, plan/governance coverage, and JSON schema validation.
- For full docs gate (includes markdown format check), run `python scripts/run_checks.py`.

## Recent Contract Updates (2026-03-06)

- Polling backpressure is now server-driven via `Retry-After` on `GET /v2/jobs/{jobId}`. See [OpenAPI Contracts V2.1 (MVP)](04_API_Contracts/openapi.md), [Frontend Interface Contracts V2.1](06_Frontend_Design/Frontend_Interface_Contracts_V21.md), and [Frontend Component Architecture V2.1](06_Frontend_Design/Component_Architecture.md).
- `RenderJobV2` now supports role-based `operatorMetadata` projection for `OPERATOR` accounts (telemetry-safe diagnostics only). See [API Schemas V2.1 (MVP)](04_API_Contracts/Schemas.md) and [Frontend Interface Contracts V2.1](06_Frontend_Design/Frontend_Interface_Contracts_V21.md).
- Near-OOM operational behavior now includes a soft circuit breaker flow (pause consume + graceful recycle) and explicit orphan/failed upload cleanup policy (`24h` TTL). See [Environment and Deployment V2.1](07_Infrastructure_DevOps/Deployment.md).
- QA and governance were aligned with new contracts: polling backpressure checks, role-based projection safety, and G-10 soft-circuit-breaker evidence requirements. See [Quality Assurance and Testing Strategy V2.1](08_Testing_QA/Quality_Assurance.md) and [Gate Definitions and Pass/Fail Policy V2.1](09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md).

## 00 Documentation Standards

- [Bilingual Style Guide and Documentation Standards](00_Documentation_Standards/Bilingual_Style_Guide.md)
- [Consistency Checklist Report (Automated)](00_Documentation_Standards/Consistency_Checklist_Report.md)

## 00 Getting Started

- [Developer Onboarding and System Quickstart V2.1](00_Getting_Started/Developer_Onboarding.md)

## 01 Product Requirements

- [Future Expansion Verticals Backlog](01_Product_Requirements/Future_Expansion_Verticals.md)
- [MVP Scope and Roadmap V2.1](01_Product_Requirements/MVP_Scope_and_Roadmap.md)
- [Product Requirements Document (PRD) V2.1](01_Product_Requirements/PRD.md)
- [Use Cases and Guardrails V2.1](01_Product_Requirements/Use_Cases_and_Guardrails.md)

## 02 Architecture

- [Data Flow and States V2.1](02_Architecture/Data_Flow_and_States.md)
- [MVP Hardening Decisions V2.1](02_Architecture/MVP_Hardening_Decisions.md)
- [System Overview and Architecture V2.1](02_Architecture/System_Overview.md)

## 03 Database Design

- [Database Physical Schema V2.1 (MVP)](03_Database_Design/Database_Physical_Schema_V21.md)
- [Database Schema Design V2.1 (MVP)](03_Database_Design/Database_Schema.md)

## 04 API Contracts

- [Enums and Error Registry V2](04_API_Contracts/Enums_and_Error_Registry.md)
- [OpenAPI Contracts V2.1 (MVP)](04_API_Contracts/openapi.md)
- [API Schemas V2.1 (MVP)](04_API_Contracts/Schemas.md)
- [V2.1 Migration Guide (MVP)](04_API_Contracts/V2_Migration_Notes.md)

## 05 AI Engines

- [Four-Stage Pipeline V2.1 (MVP)](05_AI_Engines/Four_Stage_Pipeline_V2.md)
- [AI Engines Overview V2.1](05_AI_Engines/Pipelines.md)

## 06 Frontend Design

- [Frontend Component Architecture V2.1](06_Frontend_Design/Component_Architecture.md)
- [Frontend Interface Contracts V2.1](06_Frontend_Design/Frontend_Interface_Contracts_V21.md)

## 07 Infrastructure DevOps

- [Environment and Deployment V2.1](07_Infrastructure_DevOps/Deployment.md)
- [Monorepo Dependency Matrix V2.1 (Hardened MVP)](07_Infrastructure_DevOps/Monorepo_Dependency_Matrix.md)
- [Stack Risk Register V2.1 (MVP)](07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md)

## 08 Testing QA

- [Evaluation Datasets V2.1](08_Testing_QA/Evaluation_Datasets.md)
- [JSON Schema Test Recipe V2.1](08_Testing_QA/JSON_Schema_Test_Recipe_V21.md)
- [Quality Assurance and Testing Strategy V2.1](08_Testing_QA/Quality_Assurance.md)

## 09 Execution Governance

- [Execution Governance Quick Index V2.1](09_Execution_Governance/README.md)
- [Contract Consistency Checklist V2.1](09_Execution_Governance/Contract_Consistency_Checklist_V21.md)
- [Documentation Templates and Owner Checklists V1.0](09_Execution_Governance/Documentation_Templates_and_Owner_Checklists_V10.md)
- [Gap Closure Matrix V2.1](09_Execution_Governance/Gap_Closure_Matrix_V21.md)
- [Gate Definitions and Pass/Fail Policy V2.1](09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md)
- [Implementation Documentation DoR V1.0](09_Execution_Governance/Implementation_Documentation_DoR_V10.md)
- [Launch Rollback and Abort Criteria V2.1](09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md)
- [MVP Readiness Assessment V2.1](09_Execution_Governance/MVP_Readiness_Assessment.md)
- [Open Questions and Decision Log V2.1](09_Execution_Governance/Open_Questions_and_Decision_Log.md)
- [Scope Baseline Sign-off V2.1](09_Execution_Governance/Scope_Baseline_Signoff_V21.md)
- [Performance and Capacity Baseline 8GB V2.1](09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md)
- [RC Evidence Pack Template V2.1](09_Execution_Governance/RC_Evidence_Pack_Template.md)
