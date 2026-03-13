export const blockTypes = ["TEXT", "FIGURE", "TABLE", "DECORATIVE"] as const;

export type BlockType = (typeof blockTypes)[number];

export interface LoadedPageRange {
  from: number;
  to: number;
}

export interface CanonicalBlockRecord {
  block_id: string;
  page: number;
  block_type: BlockType;
  polygon: number[][];
  bounding_box: {
    x: number;
    y: number;
    w: number;
    h: number;
  };
  original_text: string;
  normalized_box?: {
    x: number;
    y: number;
    w: number;
    h: number;
  } | null;
  confidence?: number | null;
  reading_order?: number | null;
  angle?: number | null;
  style_hints?: Record<string, unknown> | null;
  warnings?: Record<string, unknown>[] | null;
  source?: Record<string, unknown> | null;
}

export interface LayoutAnchorRecord {
  anchor_id: string;
  block_id: string;
}

export interface BlocksDocumentRecord {
  document_id: string;
  workspace_id: string;
  actor_id: string;
  blocks: CanonicalBlockRecord[];
  anchors: LayoutAnchorRecord[];
}

export interface BlockV2Payload {
  id: string;
  page: number;
  blockType: BlockType;
  polygon: number[][];
  boundingBox: {
    x: number;
    y: number;
    w: number;
    h: number;
  };
  originalText: string;
  normalizedBox?: {
    x: number;
    y: number;
    w: number;
    h: number;
  };
  confidence?: number;
  readingOrder?: number;
  angle?: number;
  styleHints?: Record<string, unknown>;
  warnings?: Record<string, unknown>[];
  source?: Record<string, unknown>;
}

export interface BlocksResponseEnvelope {
  data: {
    documentId: string;
    blocks: BlockV2Payload[];
    totalPages?: number;
    loadedPageRange?: LoadedPageRange;
  };
  meta: {
    requestId: string;
    timestamp: string;
  };
}

export interface BlocksErrorEnvelope {
  error: {
    code: "ERROR_AUTH_REQUIRED" | "ERROR_DOCUMENT_NOT_FOUND" | "ERROR_FORBIDDEN_SCOPE";
    message: string;
    details: {
      requestId: string;
      documentId: string;
    };
  };
}

export interface GetBlocksRequest {
  request_id: string;
  document_id: string;
  workspace_id: string;
  actor_id: string;
  authenticated: boolean;
  page_start?: number | null;
  page_end?: number | null;
  page_size?: number | null;
}

export interface GetBlocksDecision {
  action: "accept" | "reject";
  status_code: 200 | 401 | 403 | 404;
  reason: "blocks_retrieved" | "unauthenticated" | "document_not_found" | "forbidden_scope";
  document?: BlocksDocumentRecord;
  response: BlocksResponseEnvelope | BlocksErrorEnvelope;
}

export interface BlocksDocumentRepository {
  getByDocumentId(documentId: string): BlocksDocumentRecord | undefined;
  save(document: BlocksDocumentRecord): BlocksDocumentRecord;
}

const EDITABLE_BLOCK_TYPE: BlockType = "TEXT";
const MAX_PAGE_SIZE = 500;

export class BlocksEndpointContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "BlocksEndpointContractError";
  }
}

function requireNonEmpty(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new BlocksEndpointContractError(`${fieldName} must be a string`);
  }
  const normalized = value.trim();
  if (!normalized) {
    throw new BlocksEndpointContractError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function requireNonNegativeInt(value: number, fieldName: string): number {
  if (!Number.isInteger(value) || value < 0) {
    throw new BlocksEndpointContractError(`${fieldName} must be a non-negative integer`);
  }
  return value;
}

function normalizeOptionalNonNegativeInt(
  value: number | null | undefined,
  fieldName: string,
): number | null {
  if (value == null) {
    return null;
  }
  return requireNonNegativeInt(value, fieldName);
}

function normalizeBlockType(value: string): BlockType {
  const normalized = requireNonEmpty(value, "block_type").toUpperCase();
  if (!blockTypes.includes(normalized as BlockType)) {
    throw new BlocksEndpointContractError(
      `block_type must be one of ${blockTypes.join(", ")}`,
    );
  }
  return normalized as BlockType;
}

function normalizePolygon(polygon: number[][], fieldName: string): number[][] {
  if (!Array.isArray(polygon) || polygon.length === 0) {
    throw new BlocksEndpointContractError(`${fieldName} must contain points`);
  }
  return polygon.map((point, index) => {
    if (!Array.isArray(point) || point.length !== 2) {
      throw new BlocksEndpointContractError(`${fieldName}[${index}] must be a [x, y] tuple`);
    }
    return point.map((coordinate, coordinateIndex) => {
      if (!Number.isFinite(coordinate)) {
        throw new BlocksEndpointContractError(
          `${fieldName}[${index}][${coordinateIndex}] must be a finite number`,
        );
      }
      return coordinate;
    });
  });
}

function normalizeBox(
  box: { x: number; y: number; w: number; h: number } | null | undefined,
  fieldName: string,
): { x: number; y: number; w: number; h: number } | undefined {
  if (box == null) {
    return undefined;
  }
  for (const [key, value] of Object.entries(box)) {
    if (!Number.isFinite(value)) {
      throw new BlocksEndpointContractError(`${fieldName}.${key} must be a finite number`);
    }
  }
  return { ...box };
}

function normalizeBlock(block: CanonicalBlockRecord): CanonicalBlockRecord {
  const boundingBox = normalizeBox(block.bounding_box, "bounding_box");
  if (!boundingBox) {
    throw new BlocksEndpointContractError("bounding_box is required");
  }

  return {
    block_id: requireNonEmpty(block.block_id, "block_id"),
    page: requireNonNegativeInt(block.page, "page"),
    block_type: normalizeBlockType(block.block_type),
    polygon: normalizePolygon(block.polygon, "polygon"),
    bounding_box: boundingBox,
    original_text: requireNonEmpty(block.original_text, "original_text"),
    normalized_box: normalizeBox(block.normalized_box ?? undefined, "normalized_box"),
    confidence: block.confidence ?? undefined,
    reading_order: block.reading_order ?? undefined,
    angle: block.angle ?? undefined,
    style_hints: block.style_hints ?? undefined,
    warnings: block.warnings ?? undefined,
    source: block.source ?? undefined,
  };
}

function normalizeAnchor(anchor: LayoutAnchorRecord): LayoutAnchorRecord {
  return {
    anchor_id: requireNonEmpty(anchor.anchor_id, "anchor_id"),
    block_id: requireNonEmpty(anchor.block_id, "block_id"),
  };
}

function normalizeDocument(document: BlocksDocumentRecord): BlocksDocumentRecord {
  const normalizedBlocks = document.blocks.map(normalizeBlock);
  const seenBlockIds = new Set<string>();

  for (const block of normalizedBlocks) {
    if (seenBlockIds.has(block.block_id)) {
      throw new BlocksEndpointContractError(`duplicate block_id '${block.block_id}'`);
    }
    seenBlockIds.add(block.block_id);
  }

  return {
    document_id: requireNonEmpty(document.document_id, "document_id"),
    workspace_id: requireNonEmpty(document.workspace_id, "workspace_id"),
    actor_id: requireNonEmpty(document.actor_id, "actor_id"),
    blocks: normalizedBlocks,
    anchors: document.anchors.map(normalizeAnchor),
  };
}

function sortBlocks(blocks: CanonicalBlockRecord[]): CanonicalBlockRecord[] {
  return [...blocks].sort((left, right) => {
    if (left.page !== right.page) {
      return left.page - right.page;
    }
    const leftReadingOrder = left.reading_order ?? Number.MAX_SAFE_INTEGER;
    const rightReadingOrder = right.reading_order ?? Number.MAX_SAFE_INTEGER;
    if (leftReadingOrder !== rightReadingOrder) {
      return leftReadingOrder - rightReadingOrder;
    }
    return left.block_id.localeCompare(right.block_id);
  });
}

function assertTextOnlyAnchorEditability(
  blocks: CanonicalBlockRecord[],
  anchors: LayoutAnchorRecord[],
): void {
  const indexedBlocks = new Map(blocks.map((block) => [block.block_id, block]));

  for (const anchor of anchors) {
    if (anchor.anchor_id !== anchor.block_id) {
      throw new BlocksEndpointContractError(
        "anchor_id must equal block_id to preserve canonical editable anchors",
      );
    }
    const targetBlock = indexedBlocks.get(anchor.block_id);
    if (!targetBlock) {
      throw new BlocksEndpointContractError(
        `anchor '${anchor.anchor_id}' targets unknown block '${anchor.block_id}'`,
      );
    }
    if (targetBlock.block_type !== EDITABLE_BLOCK_TYPE) {
      throw new BlocksEndpointContractError(
        `anchor '${anchor.anchor_id}' targets non-editable block type '${targetBlock.block_type}'`,
      );
    }
  }
}

function filterBlocksWindow(options: {
  blocks: CanonicalBlockRecord[];
  page_start?: number | null;
  page_end?: number | null;
  page_size?: number | null;
}): {
  blocks: CanonicalBlockRecord[];
  total_pages?: number;
  loaded_page_range?: LoadedPageRange;
} {
  const pageStart = normalizeOptionalNonNegativeInt(options.page_start, "page_start");
  const pageEnd = normalizeOptionalNonNegativeInt(options.page_end, "page_end");
  const pageSize = normalizeOptionalNonNegativeInt(options.page_size, "page_size");

  if (pageSize === 0) {
    throw new BlocksEndpointContractError("page_size must be >= 1 when provided");
  }
  if (pageSize != null && pageSize > MAX_PAGE_SIZE) {
    throw new BlocksEndpointContractError(`page_size must be <= ${MAX_PAGE_SIZE}`);
  }
  if (pageStart != null && pageEnd != null && pageEnd < pageStart) {
    throw new BlocksEndpointContractError("page_end must be >= page_start");
  }

  const orderedBlocks = sortBlocks(options.blocks);
  if (orderedBlocks.length === 0) {
    return { blocks: [] };
  }

  const pages = [...new Set(orderedBlocks.map((block) => block.page))].sort((a, b) => a - b);
  const totalPages = pages[pages.length - 1] + 1;
  const effectiveStart = pageStart ?? pages[0];
  let effectiveEnd = pageEnd ?? pages[pages.length - 1];

  if (pageSize != null) {
    effectiveEnd = Math.min(effectiveEnd, effectiveStart + pageSize - 1);
  }

  const filteredBlocks = orderedBlocks.filter(
    (block) => block.page >= effectiveStart && block.page <= effectiveEnd,
  );
  if (filteredBlocks.length === 0) {
    return {
      blocks: [],
      total_pages: totalPages,
    };
  }

  return {
    blocks: filteredBlocks,
    total_pages: totalPages,
    loaded_page_range: {
      from: filteredBlocks[0].page,
      to: filteredBlocks[filteredBlocks.length - 1].page,
    },
  };
}

function toBlockPayload(block: CanonicalBlockRecord): BlockV2Payload {
  const payload: BlockV2Payload = {
    id: block.block_id,
    page: block.page,
    blockType: block.block_type,
    polygon: block.polygon.map((point) => [...point]),
    boundingBox: { ...block.bounding_box },
    originalText: block.original_text,
  };

  if (block.normalized_box) {
    payload.normalizedBox = { ...block.normalized_box };
  }
  if (block.confidence != null) {
    payload.confidence = block.confidence;
  }
  if (block.reading_order != null) {
    payload.readingOrder = block.reading_order;
  }
  if (block.angle != null) {
    payload.angle = block.angle;
  }
  if (block.style_hints) {
    payload.styleHints = { ...block.style_hints };
  }
  if (block.warnings) {
    payload.warnings = block.warnings.map((warning) => ({ ...warning }));
  }
  if (block.source) {
    payload.source = { ...block.source };
  }

  return payload;
}

function buildErrorEnvelope(input: {
  code: BlocksErrorEnvelope["error"]["code"];
  request_id: string;
  document_id: string;
  message: string;
}): BlocksErrorEnvelope {
  return {
    error: {
      code: input.code,
      message: input.message,
      details: {
        requestId: requireNonEmpty(input.request_id, "request_id"),
        documentId: requireNonEmpty(input.document_id, "document_id"),
      },
    },
  };
}

export function buildBlocksEnvelope(input: {
  document: BlocksDocumentRecord;
  request_id: string;
  page_start?: number | null;
  page_end?: number | null;
  page_size?: number | null;
  timestamp?: string;
}): BlocksResponseEnvelope {
  const document = normalizeDocument(input.document);
  const requestId = requireNonEmpty(input.request_id, "request_id");
  const timestamp = input.timestamp
    ? requireNonEmpty(input.timestamp, "timestamp")
    : new Date().toISOString();

  assertTextOnlyAnchorEditability(document.blocks, document.anchors);
  const windowed = filterBlocksWindow({
    blocks: document.blocks,
    page_start: input.page_start,
    page_end: input.page_end,
    page_size: input.page_size,
  });

  return {
    data: {
      documentId: document.document_id,
      blocks: windowed.blocks.map(toBlockPayload),
      ...(windowed.total_pages == null ? {} : { totalPages: windowed.total_pages }),
      ...(windowed.loaded_page_range == null
        ? {}
        : { loadedPageRange: windowed.loaded_page_range }),
    },
    meta: {
      requestId,
      timestamp,
    },
  };
}

export function createInMemoryBlocksDocumentRepository(
  seed: BlocksDocumentRecord[] = [],
): BlocksDocumentRepository {
  const documents = new Map<string, BlocksDocumentRecord>();
  for (const document of seed) {
    const normalized = normalizeDocument(document);
    documents.set(normalized.document_id, normalized);
  }

  return {
    getByDocumentId(documentId) {
      const document = documents.get(requireNonEmpty(documentId, "document_id"));
      return document ? normalizeDocument(document) : undefined;
    },
    save(document) {
      const normalized = normalizeDocument(document);
      documents.set(normalized.document_id, normalized);
      return normalizeDocument(normalized);
    },
  };
}

export function createBlocksGateway(deps: { repository: BlocksDocumentRepository }) {
  return {
    getBlocks(input: GetBlocksRequest): GetBlocksDecision {
      const requestId = requireNonEmpty(input.request_id, "request_id");
      const documentId = requireNonEmpty(input.document_id, "document_id");
      const workspaceId = requireNonEmpty(input.workspace_id, "workspace_id");
      const actorId = requireNonEmpty(input.actor_id, "actor_id");
      if (!input.authenticated) {
        return {
          action: "reject",
          status_code: 401,
          reason: "unauthenticated",
          response: buildErrorEnvelope({
            code: "ERROR_AUTH_REQUIRED",
            request_id: requestId,
            document_id: documentId,
            message: "Authentication is required for GET /blocks",
          }),
        };
      }
      const document = deps.repository.getByDocumentId(documentId);

      if (!document) {
        return {
          action: "reject",
          status_code: 404,
          reason: "document_not_found",
          response: buildErrorEnvelope({
            code: "ERROR_DOCUMENT_NOT_FOUND",
            request_id: requestId,
            document_id: documentId,
            message: "Document was not found for GET /blocks",
          }),
        };
      }

      if (document.workspace_id !== workspaceId || document.actor_id !== actorId) {
        return {
          action: "reject",
          status_code: 403,
          reason: "forbidden_scope",
          document,
          response: buildErrorEnvelope({
            code: "ERROR_FORBIDDEN_SCOPE",
            request_id: requestId,
            document_id: documentId,
            message: "Document access is outside caller scope",
          }),
        };
      }

      return {
        action: "accept",
        status_code: 200,
        reason: "blocks_retrieved",
        document,
        response: buildBlocksEnvelope({
          document,
          request_id: requestId,
          page_start: input.page_start,
          page_end: input.page_end,
          page_size: input.page_size,
        }),
      };
    },
  };
}
