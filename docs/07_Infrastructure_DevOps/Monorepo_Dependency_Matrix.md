# Monorepo Dependency Matrix V2.1 (Hardened MVP)

---

## Purpose

Define a production-oriented dependency baseline for TextBridge fullstack MVP that is:

1. Aligned to canonical V2.1 contracts and state rules.
2. Usable on local CPU-only 8GB profile.
3. Scalable to multi-user production workloads without breaking `/v2/` contracts.

---

## Scope

This document covers:

- Monorepo structure.
- Package selections for `web`, `api`, `contracts`, and Python workers.
- Runtime profiles (`local-8gb`, `staging`, `prod`).
- Versioning policy to reduce semantic drift.

Canonical references:

- `../01_Product_Requirements/PRD.md`
- `../02_Architecture/System_Overview.md`
- `../02_Architecture/Data_Flow_and_States.md`
- `../04_API_Contracts/openapi.md`
- `../05_AI_Engines/Four_Stage_Pipeline_V2.md`
- `../08_Testing_QA/Quality_Assurance.md`

---

## 1. Monorepo layout

```text
textbridge/
  apps/
    web/                         # Next.js web app (dashboard + editor)
    api/                         # NestJS + Fastify public /v2 and orchestration
  services/
    worker-parse/                # Python stage 1-2 jobs
    worker-render/               # Python stage 3-4 jobs
  packages/
    contracts/                   # OpenAPI source + generated clients/types
    ui/                          # Shared UI primitives/tokens
    config/                      # Shared lint/tsconfig/env schemas
  infra/
    docker/                      # Local compose profiles
    k8s/                         # Staging/prod manifests or Helm values
  docs/
```

Design rules:

1. Public boundary remains `/v2/` only.
2. Provider payload formats stay internal only.
3. AI processing never blocks web request/response path.

---

## 2. Root workspace packages

### MVP required

```json
{
  "name": "textbridge",
  "private": true,
  "packageManager": "pnpm@10.8.1",
  "scripts": {
    "dev": "turbo run dev --parallel",
    "build": "turbo run build",
    "test": "turbo run test",
    "lint": "turbo run lint",
    "typecheck": "turbo run typecheck",
    "format": "prettier --write .",
    "contract:gen": "pnpm --filter @textbridge/contracts run gen",
    "contract:check": "pnpm --filter @textbridge/contracts run check"
  },
  "devDependencies": {
    "turbo": "2.2.3",
    "typescript": "5.8.2",
    "eslint": "9.22.0",
    "prettier": "3.5.3",
    "@types/node": "22.13.10",
    "husky": "9.1.7",
    "lint-staged": "15.5.0"
  }
}
```

### Post-MVP optional

- `changesets` for release/version automation.
- `syncpack` for dependency policy enforcement.

---

## 3. `apps/web` (Next.js)

### MVP required

```json
{
  "dependencies": {
    "next": "16.1.6",
    "react": "19.1.0",
    "react-dom": "19.1.0",
    "@tanstack/react-query": "5.68.0",
    "zustand": "5.0.3",
    "react-hook-form": "7.54.2",
    "zod": "3.24.2",
    "@hookform/resolvers": "5.0.1",
    "@uiw/react-codemirror": "4.23.8",
    "@codemirror/lang-markdown": "6.3.2",
    "react-konva": "19.0.4",
    "konva": "9.3.18",
    "openapi-fetch": "0.13.8",
    "tailwindcss": "4.0.12",
    "class-variance-authority": "0.7.1",
    "clsx": "2.1.1",
    "tailwind-merge": "3.0.2",
    "@radix-ui/react-dialog": "1.1.6",
    "@radix-ui/react-tabs": "1.1.3",
    "@radix-ui/react-tooltip": "1.1.8",
    "date-fns": "4.1.0"
  },
  "devDependencies": {
    "typescript": "5.8.2",
    "eslint": "9.22.0",
    "eslint-config-next": "16.1.6",
    "@playwright/test": "1.51.0"
  }
}
```

### Post-MVP optional

- `@sentry/nextjs`
- `framer-motion`

### Compatibility notes

1. Canvas/editor pages must be client components and lazy-loaded.
2. Keep dashboard/list pages server-friendly and cacheable.
3. Do not SSR heavy editor surface.

---

## 4. `apps/api` (NestJS + Fastify)

### MVP required

```json
{
  "dependencies": {
    "@nestjs/common": "11.0.11",
    "@nestjs/core": "11.0.11",
    "@nestjs/platform-fastify": "11.0.11",
    "@nestjs/swagger": "11.0.6",
    "@nestjs/jwt": "11.0.0",
    "passport": "0.7.0",
    "passport-jwt": "4.0.1",
    "fastify": "5.2.1",
    "@fastify/cors": "10.0.2",
    "@fastify/rate-limit": "10.3.0",
    "@fastify/multipart": "9.0.3",
    "helmet": "8.1.0",
    "zod": "3.24.2",
    "nestjs-zod": "4.3.1",
    "prisma": "6.4.1",
    "@prisma/client": "6.4.1",
    "ioredis": "5.4.2",
    "amqplib": "0.10.7",
    "@aws-sdk/client-s3": "3.750.0",
    "@aws-sdk/s3-request-presigner": "3.750.0",
    "pino": "9.6.0",
    "pino-http": "10.4.0",
    "prom-client": "15.1.3",
    "@opentelemetry/api": "1.9.0",
    "@opentelemetry/sdk-node": "0.57.2",
    "@opentelemetry/exporter-trace-otlp-http": "0.57.2",
    "uuid": "11.1.0"
  },
  "devDependencies": {
    "@nestjs/cli": "11.0.5",
    "typescript": "5.8.2",
    "vitest": "3.0.8",
    "supertest": "7.0.0"
  }
}
```

### Post-MVP optional

- `@sentry/node`
- `@nestjs/throttler`

### Compatibility notes

1. With Fastify adapter, avoid Express-only middleware recipes.
2. Use Prisma for typed CRUD, but keep raw SQL migrations for:
   - partial unique indexes,
   - immutable snapshot triggers,
   - lease/reaper indexes.
3. Queue handling must use internal `QueuePort` abstraction.

---

## 5. `packages/contracts`

### MVP required

```json
{
  "name": "@textbridge/contracts",
  "private": true,
  "scripts": {
    "gen": "openapi-typescript openapi.yaml -o src/generated/types.ts && orval --config orval.config.ts",
    "check": "node ./scripts/check-contract-drift.mjs"
  },
  "devDependencies": {
    "openapi-typescript": "7.6.1",
    "orval": "7.6.0",
    "typescript": "5.8.2",
    "zod": "3.24.2"
  }
}
```

### Post-MVP optional

- `@redocly/cli`
- `openapi-diff`

Rules:

1. OpenAPI is single source of truth.
2. Generated clients are read-only artifacts.
3. Contract drift blocks release.

---

## 6. Python workers (`worker-parse`, `worker-render`)

### MVP required (`pyproject.toml` template)

```toml
[project]
name = "textbridge-worker"
version = "0.1.0"
requires-python = ">=3.11,<3.12"
dependencies = [
  "pydantic==2.10.6",
  "pydantic-settings==2.8.1",
  "opencv-python-headless==4.11.0.86",
  "numpy==2.2.3",
  "shapely==2.0.7",
  "aio-pika==9.5.5",
  "redis[hiredis]==5.2.1",
  "psycopg[binary]==3.2.6",
  "boto3==1.37.11",
  "httpx==0.28.1",
  "structlog==25.2.0",
  "opentelemetry-api==1.31.1",
  "opentelemetry-sdk==1.31.1",
  "orjson==3.10.15"
]

[project.optional-dependencies]
dev = [
  "pytest==8.3.5",
  "pytest-asyncio==0.25.3",
  "hypothesis==6.128.0",
  "ruff==0.11.0",
  "mypy==1.15.0"
]
```

### Post-MVP optional

- `sqlalchemy[asyncio]`
- `asyncpg`

Runtime hardening requirements:

1. `OMP_NUM_THREADS=1`
2. `OPENBLAS_NUM_THREADS=1`
3. worker concurrency defaults to `1` for 8GB profile

---

## 7. Testing and quality gates dependencies

### MVP required

- JS/TS: `vitest`, `@playwright/test`, `supertest`
- Python: `pytest`, `pytest-asyncio`, `hypothesis`
- API contracts: `schemathesis`

### Post-MVP optional

- `testcontainers` for infra integration tests

Gate mapping:

1. Anchor/mapping and warning-error semantics: mandatory.
2. Deterministic suite and manifest completeness: mandatory.
3. Stage p95 budget and E2E p95 on CPU 8GB: mandatory.

---

## 8. Runtime profiles

### `local-8gb` profile

Enabled:

- `web`, `api`, `worker-parse(1)`, `worker-render(1)`, `postgres`, `redis`, `rabbitmq`

Disabled:

- full `otel-collector/prometheus/grafana/loki` stack

Operational settings:

1. Queue prefetch `1`.
2. One-running-job constraint enforced at DB level.
3. Signed URL upload preferred to avoid API bottleneck.

### `staging` and `prod` profile

Enabled:

- all local services plus `otel-collector`, `prometheus`, `grafana`, `loki`, `sentry`

Scaling:

1. Scale `web/api` horizontally.
2. Scale workers by queue depth and stage budget pressure.

---

## 9. Version policy (drift control)

1. Exact pin for semantic-sensitive CV stack (`opencv`, `numpy`, `shapely`).
2. Minor-line pin for web/api runtime packages; lockfile is mandatory.
3. Any change to policy versions (`layoutPolicyVersion`, `inpaintPolicyVersion`, `renderPolicyVersion`) requires regression run.
4. Runtime fingerprint must be persisted in `deterministic_manifest`.

---

## 10. Minimal implementation checklist

1. Initialize workspace with `pnpm-workspace.yaml` and `turbo.json`.
2. Implement `QueuePort`, `StoragePort`, and deterministic manifest writer before full feature work.
3. Add SQL migrations for immutable snapshots and single-active-render-job (`PENDING|RUNNING`) constraints.
4. Wire contract generation in CI and block drift.
5. Run smoke E2E: parse -> patch layout -> render -> job status.
6. Run benchmark gate on 8GB profile before release candidate.
