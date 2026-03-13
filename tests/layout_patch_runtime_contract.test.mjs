import test from "node:test";
import assert from "node:assert/strict";

import {
  createInMemoryLayoutDocumentRepository,
  createLayoutPatchGateway,
} from "../apps/api/src/layout.ts";

function createGateway() {
  const repository = createInMemoryLayoutDocumentRepository([
    {
      document_id: "doc-001",
      workspace_id: "ws-001",
      actor_id: "actor-001",
      snapshot_id: "snap-current",
      status: "DRAFT",
      is_read_only: false,
      markdown: "[Server draft]{#block_001}",
      base_snapshot_id: null,
    },
  ]);

  return {
    repository,
    gateway: createLayoutPatchGateway({ repository }),
  };
}

test("runtime layout patch rejects stale base snapshot without overwriting the server draft", () => {
  const { repository, gateway } = createGateway();

  const decision = gateway.patch({
    request_id: "req-stale",
    document_id: "doc-001",
    workspace_id: "ws-001",
    actor_id: "actor-001",
    authenticated: true,
    base_snapshot_id: "snap-old",
    markdown: "[Local draft]{#block_001}",
    persist_as_snapshot: true,
  });

  assert.equal(decision.action, "reject");
  assert.equal(decision.status_code, 409);
  assert.deepEqual(decision.response, {
    error: {
      code: "ERROR_SNAPSHOT_CONFLICT",
      message: "Layout patch base snapshot is stale relative to the current server draft",
      details: {
        requestId: "req-stale",
        expectedSnapshotId: "snap-current",
        providedBaseSnapshotId: "snap-old",
        latestSnapshotId: "snap-current",
      },
    },
  });

  assert.deepEqual(repository.getCurrentByDocumentId("doc-001"), {
    document_id: "doc-001",
    workspace_id: "ws-001",
    actor_id: "actor-001",
    snapshot_id: "snap-current",
    status: "DRAFT",
    is_read_only: false,
    markdown: "[Server draft]{#block_001}",
  });
});

test("runtime layout patch creates a new draft snapshot when base snapshot matches", () => {
  const { gateway } = createGateway();

  const decision = gateway.patch({
    request_id: "req-ok",
    document_id: "doc-001",
    workspace_id: "ws-001",
    actor_id: "actor-001",
    authenticated: true,
    base_snapshot_id: "snap-current",
    markdown: "[Updated draft]{#block_001}",
    persist_as_snapshot: true,
  });

  assert.equal(decision.action, "accept");
  assert.equal(decision.status_code, 200);
  assert.deepEqual(decision.response, {
    data: {
      documentId: "doc-001",
      snapshotId: "snap-1",
      baseSnapshotId: "snap-current",
      status: "DRAFT",
      isReadOnly: false,
      markdown: "[Updated draft]{#block_001}",
      persistAsSnapshot: true,
    },
    meta: {
      requestId: "req-ok",
      timestamp: decision.response.meta.timestamp,
    },
  });
});



test("runtime layout patch rejects unauthenticated and forbidden scope requests", () => {
  const { gateway } = createGateway();

  const unauthenticated = gateway.patch({
    request_id: "req-auth",
    document_id: "doc-001",
    workspace_id: "ws-001",
    actor_id: "actor-001",
    authenticated: false,
    base_snapshot_id: "snap-current",
    markdown: "[Updated draft]{#block_001}",
    persist_as_snapshot: true,
  });

  assert.equal(unauthenticated.action, "reject");
  assert.equal(unauthenticated.status_code, 401);
  assert.deepEqual(unauthenticated.response, {
    error: {
      code: "ERROR_AUTH_REQUIRED",
      message: "Authentication is required for PATCH /layout",
      details: {
        requestId: "req-auth",
        documentId: "doc-001",
      },
    },
  });

  const forbidden = gateway.patch({
    request_id: "req-forbidden",
    document_id: "doc-001",
    workspace_id: "ws-999",
    actor_id: "actor-001",
    authenticated: true,
    base_snapshot_id: "snap-current",
    markdown: "[Updated draft]{#block_001}",
    persist_as_snapshot: true,
  });

  assert.equal(forbidden.action, "reject");
  assert.equal(forbidden.status_code, 403);
  assert.deepEqual(forbidden.response, {
    error: {
      code: "ERROR_FORBIDDEN_SCOPE",
      message: "Document access is outside caller scope",
      details: {
        requestId: "req-forbidden",
        documentId: "doc-001",
      },
    },
  });
});
