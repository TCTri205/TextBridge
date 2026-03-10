import test from "node:test";
import assert from "node:assert/strict";

import {
  SnapshotLifecycleError,
  applyStatusTransition,
  assertArchivedImmutable,
  assertLayoutPatchAllowed,
  assertTransitionAllowed,
  deriveIsReadOnly,
  evaluateLayoutPatch,
  integrateRenderStart,
  integrateRenderSuccess,
  parseSnapshotStatus,
  validateReadOnlySync,
} from "../packages/contracts/src/index.ts";

test("read-only mapping matches lifecycle contract", () => {
  assert.equal(deriveIsReadOnly("DRAFT"), false);
  assert.equal(deriveIsReadOnly("LOCKED"), true);
  assert.equal(deriveIsReadOnly("ARCHIVED"), true);
});

test("forward-only transitions accept the valid path", () => {
  assert.doesNotThrow(() => assertTransitionAllowed("DRAFT", "LOCKED"));
  assert.doesNotThrow(() => assertTransitionAllowed("LOCKED", "ARCHIVED"));
});

test("same-state transitions are allowed", () => {
  assert.doesNotThrow(() => assertTransitionAllowed("DRAFT", "DRAFT"));
  assert.doesNotThrow(() => assertTransitionAllowed("ARCHIVED", "ARCHIVED"));
});

test("invalid transitions are rejected", () => {
  assert.throws(
    () => assertTransitionAllowed("DRAFT", "ARCHIVED"),
    SnapshotLifecycleError,
  );
  assert.throws(
    () => assertTransitionAllowed("LOCKED", "DRAFT"),
    SnapshotLifecycleError,
  );
  assert.throws(
    () => assertTransitionAllowed("ARCHIVED", "LOCKED"),
    SnapshotLifecycleError,
  );
});

test("archived mutations are rejected while writable states pass", () => {
  assert.throws(
    () => assertArchivedImmutable("ARCHIVED", "delete"),
    SnapshotLifecycleError,
  );
  assert.doesNotThrow(() => assertArchivedImmutable("DRAFT", "update"));
  assert.doesNotThrow(() => assertArchivedImmutable("LOCKED", "update"));
});

test("read-only synchronization rejects mismatches", () => {
  assert.throws(() => validateReadOnlySync("DRAFT", true), SnapshotLifecycleError);
  assert.throws(
    () => validateReadOnlySync("ARCHIVED", false),
    SnapshotLifecycleError,
  );
  assert.doesNotThrow(() => validateReadOnlySync("LOCKED", true));
});

test("applyStatusTransition returns synced lifecycle pair", () => {
  assert.deepEqual(applyStatusTransition("DRAFT", "LOCKED"), {
    status: "LOCKED",
    isReadOnly: true,
  });
});

test("layout patch requires draft state and matching base snapshot", () => {
  assert.doesNotThrow(() =>
    assertLayoutPatchAllowed("DRAFT", { baseSnapshotMatchesCurrent: true }),
  );
  assert.throws(
    () => assertLayoutPatchAllowed("LOCKED", { baseSnapshotMatchesCurrent: true }),
    SnapshotLifecycleError,
  );
  assert.throws(
    () => assertLayoutPatchAllowed("DRAFT", { baseSnapshotMatchesCurrent: false }),
    SnapshotLifecycleError,
  );
});

test("evaluateLayoutPatch creates a new draft when base matches", () => {
  assert.deepEqual(
    evaluateLayoutPatch({
      currentStatus: "DRAFT",
      currentSnapshotId: "snap-001",
      providedBaseSnapshotId: "snap-001",
    }),
    {
      action: "create",
      baseSnapshotIdForNewDraft: "snap-001",
      conflict: null,
    },
  );
});

test("evaluateLayoutPatch returns conflict metadata on stale writes", () => {
  assert.deepEqual(
    evaluateLayoutPatch({
      currentStatus: "DRAFT",
      currentSnapshotId: "snap-latest",
      providedBaseSnapshotId: "snap-old",
    }),
    {
      action: "reject",
      baseSnapshotIdForNewDraft: null,
      conflict: {
        expectedSnapshotId: "snap-latest",
        providedBaseSnapshotId: "snap-old",
        latestSnapshotId: "snap-latest",
      },
    },
  );
});

test("evaluateLayoutPatch treats missing base as conflict and non-draft as invalid", () => {
  assert.equal(
    evaluateLayoutPatch({
      currentStatus: "DRAFT",
      currentSnapshotId: "snap-002",
      providedBaseSnapshotId: null,
    }).action,
    "reject",
  );
  assert.throws(
    () =>
      evaluateLayoutPatch({
        currentStatus: "LOCKED",
        currentSnapshotId: "snap-003",
        providedBaseSnapshotId: "snap-003",
      }),
    SnapshotLifecycleError,
  );
});

test("render integration helpers follow DRAFT -> LOCKED -> ARCHIVED", () => {
  assert.deepEqual(integrateRenderStart("DRAFT"), {
    status: "LOCKED",
    isReadOnly: true,
  });
  assert.deepEqual(integrateRenderSuccess("LOCKED"), {
    status: "ARCHIVED",
    isReadOnly: true,
  });
  assert.throws(() => integrateRenderSuccess("DRAFT"), SnapshotLifecycleError);
});

test("parseSnapshotStatus rejects unknown states", () => {
  assert.equal(parseSnapshotStatus("DRAFT"), "DRAFT");
  assert.throws(() => parseSnapshotStatus("UNKNOWN"), SnapshotLifecycleError);
});
