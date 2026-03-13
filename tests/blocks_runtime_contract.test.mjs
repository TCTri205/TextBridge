import test from "node:test";
import assert from "node:assert/strict";

import {
  BlocksEndpointContractError,
  buildBlocksEnvelope,
  createBlocksGateway,
  createInMemoryBlocksDocumentRepository,
} from "../apps/api/src/blocks.ts";

function createDocument() {
  return {
    document_id: "doc-001",
    workspace_id: "ws-001",
    actor_id: "actor-001",
    blocks: [
      {
        block_id: "block-figure",
        page: 1,
        block_type: "FIGURE",
        polygon: [[0, 0], [10, 0], [10, 10], [0, 10]],
        bounding_box: { x: 0, y: 0, w: 10, h: 10 },
        original_text: "Figure caption",
        reading_order: 2,
      },
      {
        block_id: "block-text-1",
        page: 0,
        block_type: "TEXT",
        polygon: [[10, 10], [100, 10], [100, 50], [10, 50]],
        bounding_box: { x: 10, y: 10, w: 90, h: 40 },
        original_text: "Hello",
        reading_order: 2,
      },
      {
        block_id: "block-text-0",
        page: 0,
        block_type: "TEXT",
        polygon: [[0, 0], [8, 0], [8, 8], [0, 8]],
        bounding_box: { x: 0, y: 0, w: 8, h: 8 },
        original_text: "Intro",
        reading_order: 1,
      },
      {
        block_id: "block-table",
        page: 2,
        block_type: "TABLE",
        polygon: [[0, 0], [10, 0], [10, 10], [0, 10]],
        bounding_box: { x: 0, y: 0, w: 10, h: 10 },
        original_text: "Row 1",
      },
    ],
    anchors: [
      { anchor_id: "block-text-0", block_id: "block-text-0" },
      { anchor_id: "block-text-1", block_id: "block-text-1" },
    ],
  };
}

function createGateway() {
  const repository = createInMemoryBlocksDocumentRepository([createDocument()]);
  return {
    repository,
    gateway: createBlocksGateway({ repository }),
  };
}

test("runtime GET /blocks returns canonical payload and window metadata", () => {
  const { gateway } = createGateway();

  const decision = gateway.getBlocks({
    request_id: "req-1",
    document_id: "doc-001",
    workspace_id: "ws-001",
    actor_id: "actor-001",
    authenticated: true,
    page_start: 0,
    page_end: 2,
    page_size: 2,
  });

  assert.equal(decision.action, "accept");
  assert.equal(decision.status_code, 200);
  assert.deepEqual(decision.response, {
    data: {
      documentId: "doc-001",
      totalPages: 3,
      loadedPageRange: { from: 0, to: 1 },
      blocks: [
        {
          id: "block-text-0",
          page: 0,
          blockType: "TEXT",
          polygon: [[0, 0], [8, 0], [8, 8], [0, 8]],
          boundingBox: { x: 0, y: 0, w: 8, h: 8 },
          originalText: "Intro",
          readingOrder: 1,
        },
        {
          id: "block-text-1",
          page: 0,
          blockType: "TEXT",
          polygon: [[10, 10], [100, 10], [100, 50], [10, 50]],
          boundingBox: { x: 10, y: 10, w: 90, h: 40 },
          originalText: "Hello",
          readingOrder: 2,
        },
        {
          id: "block-figure",
          page: 1,
          blockType: "FIGURE",
          polygon: [[0, 0], [10, 0], [10, 10], [0, 10]],
          boundingBox: { x: 0, y: 0, w: 10, h: 10 },
          originalText: "Figure caption",
          readingOrder: 2,
        },
      ],
    },
    meta: {
      requestId: "req-1",
      timestamp: decision.response.meta.timestamp,
    },
  });

  for (const block of decision.response.data.blocks) {
    assert.equal("editable" in block, false);
    assert.equal("readOnly" in block, false);
  }
});

test("runtime GET /blocks defaults to the first page when only page_size is set", () => {
  const { gateway } = createGateway();

  const decision = gateway.getBlocks({
    request_id: "req-page-size",
    document_id: "doc-001",
    workspace_id: "ws-001",
    actor_id: "actor-001",
    authenticated: true,
    page_size: 1,
  });

  assert.equal(decision.action, "accept");
  assert.deepEqual(decision.response.data.loadedPageRange, { from: 0, to: 0 });
  assert.deepEqual(
    decision.response.data.blocks.map((block) => block.id),
    ["block-text-0", "block-text-1"],
  );
});

test("runtime GET /blocks rejects out-of-scope access", () => {
  const { gateway } = createGateway();

  const decision = gateway.getBlocks({
    request_id: "req-forbidden",
    document_id: "doc-001",
    workspace_id: "ws-999",
    actor_id: "actor-001",
    authenticated: true,
  });

  assert.equal(decision.action, "reject");
  assert.equal(decision.status_code, 403);
  assert.deepEqual(decision.response, {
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

test("runtime GET /blocks rejects unauthenticated access before document lookup", () => {
  const { gateway } = createGateway();

  const decision = gateway.getBlocks({
    request_id: "req-auth",
    document_id: "doc-001",
    workspace_id: "ws-001",
    actor_id: "actor-001",
    authenticated: false,
  });

  assert.equal(decision.action, "reject");
  assert.equal(decision.status_code, 401);
  assert.deepEqual(decision.response, {
    error: {
      code: "ERROR_AUTH_REQUIRED",
      message: "Authentication is required for GET /blocks",
      details: {
        requestId: "req-auth",
        documentId: "doc-001",
      },
    },
  });
});

test("runtime GET /blocks rejects non-text anchors as editable targets", () => {
  const document = createDocument();
  document.anchors = [{ anchor_id: "block-figure", block_id: "block-figure" }];

  assert.throws(
    () =>
      buildBlocksEnvelope({
        document,
        request_id: "req-anchor",
      }),
    BlocksEndpointContractError,
  );
});

test("runtime GET /blocks rejects invalid page ranges and contract cap overflow", () => {
  const document = createDocument();

  assert.throws(
    () =>
      buildBlocksEnvelope({
        document,
        request_id: "req-range",
        page_start: 2,
        page_end: 1,
      }),
    BlocksEndpointContractError,
  );

  assert.throws(
    () =>
      buildBlocksEnvelope({
        document,
        request_id: "req-cap",
        page_size: 501,
      }),
    BlocksEndpointContractError,
  );
});
