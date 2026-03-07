# Gap Closure Matrix V2.1

---

## Purpose

**Muc dich**: Theo doi viec dong cac khoang trong tai lieu V2.1 da duoc xac nhan trong review cross-layer (FE/BE/DB/API).

## Scope

**Pham vi**: Bao gom 5 nhom gap uu tien MVP: large-document FE strategy, anchor deletion UX guardrails, webhook delivery schema, queue/DLQ contract, va FK + ON DELETE policy.

---

## 1. Traceability Matrix

| Gap ID | Gap | Updated docs | Acceptance criteria | Owner | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| G-01 | FE large document pagination/memory strategy | `../06_Frontend_Design/Component_Architecture.md`, `../04_API_Contracts/openapi.md`, `../04_API_Contracts/Schemas.md` | Co page-windowing + virtualization rules; co block fetch theo page range; co degraded-mode guardrails | FE Lead | Closed |
| G-02 | Anchor deletion UX guardrails truoc backend reject | `../06_Frontend_Design/Component_Architecture.md` | Co preflight validator local; co atomic anchor token rules; co mapping fix actions | FE Lead | Closed |
| G-03 | Webhook delivery persistence + retry trail | `../03_Database_Design/Database_Schema.md`, `../04_API_Contracts/openapi.md`, `../04_API_Contracts/Schemas.md` | Co schema deliveries/attempts; co max attempts + dead-letter semantics; co redaction note | API Lead + DBA Lead | Closed |
| G-04 | Queue message contract + DLQ ownership | `../02_Architecture/System_Overview.md`, `../02_Architecture/Data_Flow_and_States.md` | Co event_type/event_version payload toi thieu; co retry/DLQ/re-drive ownership rules | Backend Lead + SRE Lead | Closed |
| G-05 | Foreign keys + ON DELETE policy matrix | `../03_Database_Design/Database_Schema.md` | Co FK mapping cho relations chinh; co RESTRICT/CASCADE rationale theo audit vs ephemeral | DBA Lead | Closed |

---

## 2. Review Notes

1. Cac thay doi tren la bo sung contract/semantics, khong mo public lifecycle enums moi.
2. Callback retry va DLQ semantics tach khoi render terminal outcome de tranh nhiem ban state.
3. FK/ON DELETE policy uu tien bao toan audit chain; CASCADE chi dung cho cache/artifact hoac child-log co retention policy ro rang.

---

## 3. Next Verification Steps

1. QA docs-consistency run: bao dam khong drift state/error/warning registry.
2. Kiem tra cross-link openapi <-> schema <-> architecture cho cac section moi them.
3. Khi implementation bat dau, map matrix nay vao release gates `G-02`, `G-05`, `G-11`, `G-12`.

## 4. Consistency Pass Addendum (Dot bo sung naming consistency)

1. Da chot quy uoc naming: public payload `camelCase`, internal DB/queue `snake_case`.
2. Da bo sung taxonomy internal statuses/events vao registry de tranh drift (`DEAD_LETTER`, `DELIVERING`, `DELIVERED`, `RETRY`, `RENDER_JOB_CREATED`, `WEBHOOK_DELIVERY_SCHEDULED`).
3. Da loai bo mo ta co nguy co hieu nham thanh public lifecycle enum moi o Data Flow doc.
