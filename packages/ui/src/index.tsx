"use client";

import { useEffect, useMemo, useState } from "react";
import {
  LARGE_DOCUMENT_PREFETCH_RADIUS,
  LARGE_DOCUMENT_TEXT_BLOCK_THRESHOLD,
  type BlocksWindowRequest,
  type LoadedPageRange,
} from "@textbridge/contracts";

export function AppShell(props: { title: string; subtitle: string; items: readonly string[] }) {
  return (
    <main>
      <h1>{props.title}</h1>
      <p>{props.subtitle}</p>
      <ul>
        {props.items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </main>
  );
}

type SaveOutcome = "saved" | "conflict" | "error";

type UsabilityTelemetrySnapshot = {
  saveLatencyMs: number | null;
  saveOutcome: SaveOutcome;
  conflictCount: number;
  totalSaves: number;
};

const focusRingStyle = {
  outline: "3px solid #0f766e",
  outlineOffset: "3px",
};

const criticalBadgeStyle = {
  display: "inline-block",
  padding: "0.3rem 0.55rem",
  borderRadius: "999px",
  background: "#111827",
  color: "#f9fafb",
  fontWeight: 700,
};

function formatSaveLatencyLabel(saveLatencyMs: number | null): string {
  if (saveLatencyMs === null) {
    return "No save recorded yet";
  }
  return `${saveLatencyMs} ms`;
}

function deriveConflictFrequencyLabel(conflictCount: number, totalSaves: number): string {
  if (totalSaves <= 0) {
    return "0%";
  }
  return `${Math.round((conflictCount / totalSaves) * 100)}%`;
}

function createTelemetrySnapshot(
  saveOutcome: SaveOutcome,
  options: {
    previous: UsabilityTelemetrySnapshot;
    saveLatencyMs?: number | null;
  } = {
    previous: {
      saveLatencyMs: null,
      saveOutcome: "saved",
      conflictCount: 0,
      totalSaves: 0,
    },
  },
): UsabilityTelemetrySnapshot {
  const nextTotalSaves = options.previous.totalSaves + 1;
  const nextConflictCount =
    options.previous.conflictCount + (saveOutcome === "conflict" ? 1 : 0);

  return {
    saveLatencyMs: options.saveLatencyMs ?? options.previous.saveLatencyMs,
    saveOutcome,
    conflictCount: nextConflictCount,
    totalSaves: nextTotalSaves,
  };
}

type LargeDocumentMode = "standard" | "degraded";

function clampPage(page: number, totalPages: number): number {
  if (totalPages <= 0) {
    return 0;
  }
  return Math.min(Math.max(page, 0), totalPages - 1);
}

export function deriveBlocksWindowRequest(
  currentPage: number,
  totalPages: number,
  prefetchRadius = LARGE_DOCUMENT_PREFETCH_RADIUS,
): BlocksWindowRequest {
  const safePage = clampPage(currentPage, totalPages);
  const safeRadius = Math.max(prefetchRadius, 0);

  return {
    pageStart: Math.max(0, safePage - safeRadius),
    pageEnd: Math.min(Math.max(totalPages - 1, 0), safePage + safeRadius),
  };
}

export function deriveLoadedPageRange(
  currentPage: number,
  totalPages: number,
  prefetchRadius = LARGE_DOCUMENT_PREFETCH_RADIUS,
): LoadedPageRange {
  const windowRequest = deriveBlocksWindowRequest(currentPage, totalPages, prefetchRadius);
  return {
    from: windowRequest.pageStart,
    to: windowRequest.pageEnd,
  };
}

export function deriveLargeDocumentMode(textBlockCount: number): LargeDocumentMode {
  return textBlockCount >= LARGE_DOCUMENT_TEXT_BLOCK_THRESHOLD ? "degraded" : "standard";
}

export function derivePrefetchBehavior(
  mode: LargeDocumentMode,
  isBackground: boolean,
): "viewport_only" | "viewport_plus_neighbors" {
  if (isBackground || mode === "degraded") {
    return "viewport_only";
  }
  return "viewport_plus_neighbors";
}

type SaveStatus = "idle" | "debouncing" | "saving" | "saved" | "conflict" | "error";
type JobStatus = "PENDING" | "RUNNING" | "COMPLETED" | "FAILED";
type SnapshotStatus = "DRAFT" | "LOCKED" | "ARCHIVED";
type RenderActionState =
  | "enabled"
  | "blocked_by_validator"
  | "blocked_by_lock"
  | "blocked_by_active_job";
type UserMode = "EDITOR" | "OPERATOR";

type OperatorSurface = {
  label: string;
  visibleIn: readonly UserMode[];
  detail: string;
};
type EditorCanvasBlockType = "TEXT" | "FIGURE" | "TABLE" | "DECORATIVE";

type EditorCanvasBlock = {
  blockId: string;
  blockType: EditorCanvasBlockType;
  label: string;
};

type EditorCanvasAnchor = {
  anchorId: string;
  blockId: string;
};

type EditorCanvasMappingReport = {
  missingAnchors: string[];
  duplicateAnchors: string[];
  orphanAnchors: string[];
};

type EditorCanvasPreflightState = {
  ok: boolean;
  code: "CLIENT_MARKDOWN_SYNTAX_INVALID" | "ERROR_MAPPING_FAILED" | null;
  mappingReport: EditorCanvasMappingReport;
};

const editorCanvasBlocks: readonly EditorCanvasBlock[] = [
  { blockId: "block_text_001", blockType: "TEXT", label: "Intro paragraph" },
  { blockId: "block_text_002", blockType: "TEXT", label: "Key translation note" },
  { blockId: "block_figure_001", blockType: "FIGURE", label: "Figure preview" },
  { blockId: "block_table_001", blockType: "TABLE", label: "Terminology table" },
];

const editorCanvasAnchors: readonly EditorCanvasAnchor[] = [
  { anchorId: "block_text_001", blockId: "block_text_001" },
  { anchorId: "block_text_002", blockId: "block_text_002" },
];

const canonicalEditorCanvasMarkdown = [
  "[Opening copy]{#block_text_001}",
  "[Translator note]{#block_text_002}",
].join("\n");

const editorCanvasNonEditableTypes: readonly EditorCanvasBlockType[] = [
  "FIGURE",
  "TABLE",
  "DECORATIVE",
];

function deriveEditableAnchorIds(
  blocks: readonly EditorCanvasBlock[],
  anchors: readonly EditorCanvasAnchor[],
): string[] {
  const blockTypes = new Map(blocks.map((block) => [block.blockId, block.blockType]));

  return anchors
    .filter((anchor) => anchor.anchorId === anchor.blockId)
    .filter((anchor) => blockTypes.get(anchor.blockId) === "TEXT")
    .map((anchor) => anchor.blockId);
}

function hasMalformedAnchorSyntax(markdown: string): boolean {
  const openBrackets = markdown.match(/\[/g)?.length ?? 0;
  const anchorStarts = markdown.match(/\]\{#/g)?.length ?? 0;
  const closingBraces = markdown.match(/\}/g)?.length ?? 0;

  if (openBrackets !== anchorStarts || anchorStarts !== closingBraces) {
    return true;
  }

  return /\[[^\]]+\]\{#[A-Za-z0-9_-]+$/.test(markdown);
}

function extractAnchorIds(markdown: string): string[] {
  return Array.from(markdown.matchAll(/\[[^\]]+\]\{#([A-Za-z0-9_-]+)\}/g), (match) => match[1]);
}

function deriveEditorCanvasPreflightState(
  markdown: string,
  blocks: readonly EditorCanvasBlock[],
  anchors: readonly EditorCanvasAnchor[],
): EditorCanvasPreflightState {
  if (hasMalformedAnchorSyntax(markdown)) {
    return {
      ok: false,
      code: "CLIENT_MARKDOWN_SYNTAX_INVALID",
      mappingReport: {
        missingAnchors: [],
        duplicateAnchors: [],
        orphanAnchors: [],
      },
    };
  }

  const editableAnchorIds = deriveEditableAnchorIds(blocks, anchors);
  const tokenIds = extractAnchorIds(markdown);
  const tokenIdSet = new Set(tokenIds);
  const editableAnchorSet = new Set(editableAnchorIds);
  const blockTypeById = new Map(blocks.map((block) => [block.blockId, block.blockType]));

  const missingAnchors = editableAnchorIds.filter((anchorId) => !tokenIdSet.has(anchorId));
  const duplicateAnchors = tokenIds.filter((anchorId, index) => tokenIds.indexOf(anchorId) !== index);
  const orphanAnchors = tokenIds.filter((anchorId) => {
    const blockType = blockTypeById.get(anchorId);
    return blockType !== "TEXT" || !editableAnchorSet.has(anchorId);
  });

  const mappingReport = {
    missingAnchors,
    duplicateAnchors: Array.from(new Set(duplicateAnchors)),
    orphanAnchors: Array.from(new Set(orphanAnchors)),
  };

  return {
    ok:
      mappingReport.missingAnchors.length === 0
      && mappingReport.duplicateAnchors.length === 0
      && mappingReport.orphanAnchors.length === 0,
    code:
      mappingReport.missingAnchors.length > 0
      || mappingReport.duplicateAnchors.length > 0
      || mappingReport.orphanAnchors.length > 0
        ? "ERROR_MAPPING_FAILED"
        : null,
    mappingReport,
  };
}

function selectEditableCanvasBlock(
  blockId: string,
  editableAnchorIds: readonly string[],
): string | null {
  return editableAnchorIds.includes(blockId) ? blockId : null;
}

const PENDING_POLL_DELAY_MS = 2500;
const RUNNING_POLL_DELAY_MS = 1200;
const BACKGROUND_POLL_MULTIPLIER = 3;

function deriveRenderActionState(
  isMappingValid: boolean,
  snapshotStatus: SnapshotStatus,
  jobStatus: JobStatus | null,
): RenderActionState {
  if (!isMappingValid) {
    return "blocked_by_validator";
  }
  if (snapshotStatus === "LOCKED" || snapshotStatus === "ARCHIVED") {
    return "blocked_by_lock";
  }
  if (jobStatus === "PENDING" || jobStatus === "RUNNING") {
    return "blocked_by_active_job";
  }
  return "enabled";
}

function deriveNextJobPollDelayMs(options: {
  jobStatus: JobStatus;
  retryAfterSeconds: number | null;
  isBackgroundTab: boolean;
}): number | null {
  if (options.jobStatus === "COMPLETED" || options.jobStatus === "FAILED") {
    return null;
  }
  if (options.retryAfterSeconds !== null) {
    return options.retryAfterSeconds * 1000;
  }

  const baseDelay =
    options.jobStatus === "PENDING" ? PENDING_POLL_DELAY_MS : RUNNING_POLL_DELAY_MS;
  return options.isBackgroundTab ? baseDelay * BACKGROUND_POLL_MULTIPLIER : baseDelay;
}

function describeRenderActionState(
  renderActionState: RenderActionState,
  activeJobId: string | null,
): string {
  if (renderActionState === "blocked_by_validator") {
    return "Render blocked until mapping preflight passes.";
  }
  if (renderActionState === "blocked_by_lock") {
    return "Render blocked because the current snapshot is immutable.";
  }
  if (renderActionState === "blocked_by_active_job") {
    return activeJobId === null
      ? "Render blocked by an active job."
      : `Render blocked by active job ${activeJobId}.`;
  }
  return "Render CTA ready.";
}

function formatPollDelayLabel(options: {
  jobStatus: JobStatus | null;
  retryAfterSeconds: number | null;
  isBackgroundTab: boolean;
}): string {
  if (options.jobStatus === null) {
    return "Polling idle until a render job is active.";
  }

  const nextPollDelayMs = deriveNextJobPollDelayMs({
    jobStatus: options.jobStatus,
    retryAfterSeconds: options.retryAfterSeconds,
    isBackgroundTab: options.isBackgroundTab,
  });

  if (nextPollDelayMs === null) {
    return `Polling paused: ${options.jobStatus} is terminal.`;
  }

  if (options.retryAfterSeconds !== null) {
    return `Server backpressure: next poll in ${nextPollDelayMs} ms.`;
  }

  const cadenceLabel = options.jobStatus === "PENDING" ? "Pending cadence" : "Running cadence";
  const modeLabel = options.isBackgroundTab ? "background" : "foreground";
  return `${cadenceLabel}: ${nextPollDelayMs} ms (${modeLabel}).`;
}

function applyRenderSubmitResult(options: {
  currentJobId: string | null;
  currentJobStatus: JobStatus | null;
  responseCode: "ERROR_RENDER_ALREADY_IN_PROGRESS" | null;
  acceptedJobId?: string;
  errorDetails?: {
    activeJobId: string;
    activeJobStatus: "PENDING" | "RUNNING";
  };
}): {
  activeJobId: string;
  jobStatus: "PENDING" | "RUNNING";
  renderActionState: "blocked_by_active_job";
  followExistingJob: boolean;
} {
  if (options.responseCode === null) {
    return {
      activeJobId: options.acceptedJobId ?? "job-pending",
      jobStatus: "PENDING",
      renderActionState: "blocked_by_active_job",
      followExistingJob: false,
    };
  }

  const activeJobId = options.errorDetails?.activeJobId ?? "job-existing";
  const activeJobStatus = options.errorDetails?.activeJobStatus ?? "RUNNING";
  return {
    activeJobId,
    jobStatus: activeJobStatus,
    renderActionState: "blocked_by_active_job",
    followExistingJob:
      options.currentJobId !== activeJobId || options.currentJobStatus !== activeJobStatus,
  };
}

function deriveBannerMessage(
  saveStatus: SaveStatus,
  hasUnsavedChanges: boolean,
  isNetworkDegraded: boolean,
): string {
  if (saveStatus === "conflict") {
    return "Server snapshot changed. Refresh or merge before retrying save.";
  }
  if (saveStatus === "error" && isNetworkDegraded) {
    return "Network degraded. Local draft is preserved until save succeeds.";
  }
  if (hasUnsavedChanges) {
    return "Unsaved local edits are waiting to be persisted.";
  }
  return "Local draft is synced with the latest saved snapshot.";
}

const operatorSurfaces: readonly OperatorSurface[] = [
  {
    label: "Layout, canvas, warnings, and job status",
    visibleIn: ["EDITOR", "OPERATOR"],
    detail: "Canonical editor baseline available in both modes.",
  },
  {
    label: "Validator report summary",
    visibleIn: ["OPERATOR"],
    detail: "Missing/duplicate/orphan anchor counts only.",
  },
  {
    label: "Deterministic manifest summary",
    visibleIn: ["OPERATOR"],
    detail: "Policy versions and runtime fingerprint only.",
  },
  {
    label: "Telemetry-safe diagnostics",
    visibleIn: ["OPERATOR"],
    detail: "Budget pressure, memory pressure, and queue pressure class only.",
  },
  {
    label: "Raw provider payload",
    visibleIn: [],
    detail: "Hidden in all frontend modes.",
  },
];

export function isOperatorSurfaceVisible(
  mode: UserMode,
  surfaceLabel: string,
): boolean {
  return operatorSurfaces.some(
    (surface) => surface.label === surfaceLabel && surface.visibleIn.includes(mode),
  );
}

export function AccessibilityTelemetryShell() {
  const [telemetry, setTelemetry] = useState<UsabilityTelemetrySnapshot>({
    saveLatencyMs: 480,
    saveOutcome: "saved",
    conflictCount: 1,
    totalSaves: 4,
  });
  const [selectedControl, setSelectedControl] = useState<"editor" | "save" | "conflict" | "status">(
    "editor",
  );

  const conflictFrequencyLabel = useMemo(
    () => deriveConflictFrequencyLabel(telemetry.conflictCount, telemetry.totalSaves),
    [telemetry.conflictCount, telemetry.totalSaves],
  );

  return (
    <section aria-labelledby="a11y-telemetry-heading">
      <h2 id="a11y-telemetry-heading">Accessibility and Telemetry Shell</h2>
      <p id="a11y-telemetry-summary">
        Keyboard-safe editor actions, visible focus treatment, and telemetry-safe save metrics.
      </p>
      <nav aria-label="Accessibility smoke path">
        <button
          type="button"
          style={selectedControl === "editor" ? focusRingStyle : undefined}
          onClick={() => setSelectedControl("editor")}
        >
          Focus editor region
        </button>
        <button
          type="button"
          style={selectedControl === "save" ? focusRingStyle : undefined}
          onClick={() => setSelectedControl("save")}
        >
          Focus save action
        </button>
        <button
          type="button"
          style={selectedControl === "conflict" ? focusRingStyle : undefined}
          onClick={() => setSelectedControl("conflict")}
        >
          Focus conflict state
        </button>
      </nav>
      <div
        role="region"
        aria-label="Editor accessibility baseline"
        aria-describedby="a11y-telemetry-summary"
        tabIndex={0}
        style={selectedControl === "editor" ? focusRingStyle : undefined}
      >
        <p>
          <span style={criticalBadgeStyle}>Visible focus</span>{" "}
          <span style={criticalBadgeStyle}>Contrast-safe critical state</span>
        </p>
        <button
          type="button"
          aria-describedby="save-latency-metric"
          style={selectedControl === "save" ? focusRingStyle : undefined}
          onClick={() =>
            setTelemetry((previous) =>
              createTelemetrySnapshot("saved", {
                previous,
                saveLatencyMs: 420,
              }),
            )
          }
        >
          Record save success
        </button>
        <button
          type="button"
          aria-describedby="conflict-frequency-metric"
          style={selectedControl === "conflict" ? focusRingStyle : undefined}
          onClick={() =>
            setTelemetry((previous) =>
              createTelemetrySnapshot("conflict", {
                previous,
                saveLatencyMs: 910,
              }),
            )
          }
        >
          Record snapshot conflict
        </button>
        <button
          type="button"
          onClick={() =>
            setTelemetry((previous) =>
              createTelemetrySnapshot("error", {
                previous,
                saveLatencyMs: 1200,
              }),
            )
          }
        >
          Record save error
        </button>
      </div>
      <section aria-labelledby="fe-dashboard-heading">
        <h3 id="fe-dashboard-heading">FE telemetry dashboard</h3>
        <div role="status" aria-live="polite" style={selectedControl === "status" ? focusRingStyle : undefined}>
          Latest save outcome: <strong>{telemetry.saveOutcome}</strong>
        </div>
        <dl>
          <dt id="save-latency-metric">Save latency</dt>
          <dd>{formatSaveLatencyLabel(telemetry.saveLatencyMs)}</dd>
          <dt>Save outcome</dt>
          <dd>{telemetry.saveOutcome}</dd>
          <dt id="conflict-frequency-metric">Conflict frequency</dt>
          <dd>{conflictFrequencyLabel}</dd>
        </dl>
      </section>
    </section>
  );
}

export function MainEditorSplitShell() {
  const [layoutMarkdown, setLayoutMarkdown] = useState(canonicalEditorCanvasMarkdown);
  const [selectedAnchorId, setSelectedAnchorId] = useState<string>("block_text_001");
  const [snapshotStatus, setSnapshotStatus] = useState<"DRAFT" | "LOCKED">("DRAFT");

  const editableAnchorIds = useMemo(
    () => deriveEditableAnchorIds(editorCanvasBlocks, editorCanvasAnchors),
    [],
  );
  const preflight = useMemo(
    () => deriveEditorCanvasPreflightState(layoutMarkdown, editorCanvasBlocks, editorCanvasAnchors),
    [layoutMarkdown],
  );

  return (
    <section aria-labelledby="main-editor-split-heading">
      <h2 id="main-editor-split-heading">Main Editor Split Shell</h2>
      <p>
        Editor/canvas coordination keeps canonical `block_id` focus sync and excludes
        non-editable blocks from canvas-driven edit state.
      </p>
      <p>{`selectedAnchor=${selectedAnchorId}; snapshotStatus=${snapshotStatus}; preflight=${preflight.code ?? "PASS"}`}</p>
      <div
        aria-label="Editor canvas split"
        style={{ display: "grid", gap: "1rem", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))" }}
      >
        <section aria-labelledby="canonical-editor-heading">
          <h3 id="canonical-editor-heading">Canonical Markdown Editor</h3>
          <p>Editable anchors only: `[Text]{#block_id}` tokens stay canonical.</p>
          <textarea
            aria-label="Canonical markdown editor"
            value={layoutMarkdown}
            onChange={(event) => setLayoutMarkdown(event.target.value)}
          />
          <div role="status" aria-live="polite">
            {preflight.ok
              ? "Preflight ready for PATCH /layout."
              : `Preflight blocked: ${preflight.code}`}
          </div>
          <p>{`missingAnchors=${preflight.mappingReport.missingAnchors.join(",") || "none"}`}</p>
          <p>{`duplicateAnchors=${preflight.mappingReport.duplicateAnchors.join(",") || "none"}`}</p>
          <p>{`orphanAnchors=${preflight.mappingReport.orphanAnchors.join(",") || "none"}`}</p>
        </section>
        <section aria-labelledby="layout-canvas-heading">
          <h3 id="layout-canvas-heading">Layout Canvas</h3>
          <p>Canvas click may focus the editor only for editable `TEXT` anchors.</p>
          <div role="list" aria-label="Canvas block list">
            {editorCanvasBlocks.map((block) => {
              const isEditable = !editorCanvasNonEditableTypes.includes(block.blockType);
              return (
                <button
                  key={block.blockId}
                  type="button"
                  disabled={!isEditable}
                  style={selectedAnchorId === block.blockId ? focusRingStyle : undefined}
                  onClick={() => {
                    const nextSelection = selectEditableCanvasBlock(block.blockId, editableAnchorIds);
                    if (nextSelection !== null) {
                      setSelectedAnchorId(nextSelection);
                    }
                  }}
                >
                  {`${block.label} (${block.blockType}) ${isEditable ? "editable-anchor" : "read-only"}`}
                </button>
              );
            })}
          </div>
        </section>
      </div>
      <div>
        <button type="button" onClick={() => setSnapshotStatus("DRAFT")}>
          Mark Snapshot Draft
        </button>
        <button type="button" onClick={() => setSnapshotStatus("LOCKED")}>
          Mark Snapshot Locked
        </button>
        <button type="button" disabled={!preflight.ok || snapshotStatus !== "DRAFT"}>
          Save Layout Patch
        </button>
      </div>
    </section>
  );
}

export function EditorSafetyShell() {
  const [localDraft, setLocalDraft] = useState("Initial local draft");
  const [serverDraft, setServerDraft] = useState("Initial local draft");
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("saved");
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  const [isNetworkDegraded, setIsNetworkDegraded] = useState(false);
  const [retryAfterSeconds, setRetryAfterSeconds] = useState<number | null>(null);
  const [jobStatus, setJobStatus] = useState<JobStatus | null>(null);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [snapshotStatus, setSnapshotStatus] = useState<SnapshotStatus>("DRAFT");
  const [isMappingValid, setIsMappingValid] = useState(true);
  const [followExistingJob, setFollowExistingJob] = useState(false);
  const [documentHidden, setDocumentHidden] = useState(false);
  const [simulateBackgroundTab, setSimulateBackgroundTab] = useState(false);
  const [jobSequence, setJobSequence] = useState(1);

  useEffect(() => {
    const onBeforeUnload = (event: BeforeUnloadEvent) => {
      if (!hasUnsavedChanges) {
        return;
      }
      event.preventDefault();
      event.returnValue = "";
    };

    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, [hasUnsavedChanges]);

  useEffect(() => {
    const syncVisibility = () => setDocumentHidden(document.visibilityState === "hidden");

    syncVisibility();
    document.addEventListener("visibilitychange", syncVisibility);
    return () => document.removeEventListener("visibilitychange", syncVisibility);
  }, []);

  const isBackgroundTab = documentHidden || simulateBackgroundTab;
  const bannerMessage = useMemo(
    () => deriveBannerMessage(saveStatus, hasUnsavedChanges, isNetworkDegraded),
    [hasUnsavedChanges, isNetworkDegraded, saveStatus],
  );
  const renderActionState = useMemo(
    () => deriveRenderActionState(isMappingValid, snapshotStatus, jobStatus),
    [isMappingValid, jobStatus, snapshotStatus],
  );
  const renderActionSummary = useMemo(
    () => describeRenderActionState(renderActionState, activeJobId),
    [activeJobId, renderActionState],
  );
  const pollDelayLabel = useMemo(
    () =>
      formatPollDelayLabel({
        jobStatus,
        retryAfterSeconds,
        isBackgroundTab,
      }),
    [isBackgroundTab, jobStatus, retryAfterSeconds],
  );
  const nextPollDelayMs = useMemo(
    () =>
      jobStatus === null
        ? null
        : deriveNextJobPollDelayMs({
            jobStatus,
            retryAfterSeconds,
            isBackgroundTab,
          }),
    [isBackgroundTab, jobStatus, retryAfterSeconds],
  );

  const canSubmitRender = renderActionState === "enabled";
  const canFollowActiveJob =
    renderActionState === "blocked_by_active_job" && activeJobId !== null;

  const handleRenderAccepted = () => {
    const acceptedJobId = `job-render-${jobSequence}`;
    const result = applyRenderSubmitResult({
      currentJobId: activeJobId,
      currentJobStatus: jobStatus,
      responseCode: null,
      acceptedJobId,
    });

    setJobSequence((value) => value + 1);
    setActiveJobId(result.activeJobId);
    setJobStatus(result.jobStatus);
    setFollowExistingJob(result.followExistingJob);
  };

  const handleActiveJobConflict = () => {
    const result = applyRenderSubmitResult({
      currentJobId: activeJobId,
      currentJobStatus: jobStatus,
      responseCode: "ERROR_RENDER_ALREADY_IN_PROGRESS",
      errorDetails: {
        activeJobId: "job-existing",
        activeJobStatus: "RUNNING",
      },
    });

    setActiveJobId(result.activeJobId);
    setJobStatus(result.jobStatus);
    setFollowExistingJob(true);
  };

  const updateJobStatus = (nextJobStatus: JobStatus) => {
    setJobStatus(nextJobStatus);
    if (nextJobStatus === "COMPLETED" || nextJobStatus === "FAILED") {
      setFollowExistingJob(false);
      return;
    }
    setFollowExistingJob(activeJobId !== null);
  };

  return (
    <section>
      <h2>Editor Safety Shell</h2>
      <p>{bannerMessage}</p>
      <p aria-live="polite">{pollDelayLabel}</p>
      <p>{renderActionSummary}</p>
      <p>{`saveStatus=${saveStatus}; hasUnsavedChanges=${String(hasUnsavedChanges)}; network=${isNetworkDegraded ? "degraded" : "healthy"}; renderActionState=${renderActionState}; background=${String(isBackgroundTab)}`}</p>
      <p>{`activeJobId=${activeJobId ?? "none"}; jobStatus=${jobStatus ?? "idle"}; followExistingJob=${String(followExistingJob)}; nextPollDelayMs=${nextPollDelayMs ?? "paused"}`}</p>
      <textarea
        aria-label="Local draft"
        aria-describedby="editor-safety-status"
        value={localDraft}
        onChange={(event) => {
          setLocalDraft(event.target.value);
          setHasUnsavedChanges(event.target.value !== serverDraft);
          setSaveStatus("debouncing");
        }}
      />
      <div id="editor-safety-status" role="status" aria-live="polite">
        {bannerMessage}
      </div>
      <div>
        <button
          type="button"
          onClick={() => {
            setServerDraft(localDraft);
            setHasUnsavedChanges(false);
            setSaveStatus("saved");
            setIsNetworkDegraded(false);
          }}
        >
          Simulate Save Success
        </button>
        <button
          type="button"
          onClick={() => {
            setSaveStatus("conflict");
            setHasUnsavedChanges(true);
          }}
        >
          Simulate Snapshot Conflict
        </button>
        <button
          type="button"
          onClick={() => {
            setSaveStatus("error");
            setHasUnsavedChanges(true);
            setIsNetworkDegraded(true);
          }}
        >
          Simulate Network Error
        </button>
        <button
          type="button"
          onClick={() => setRetryAfterSeconds(retryAfterSeconds === null ? 7 : null)}
        >
          Toggle Retry-After Hint
        </button>
        <button type="button" onClick={() => setSimulateBackgroundTab((value) => !value)}>
          Toggle Background Polling
        </button>
      </div>
      <div>
        <button type="button" onClick={() => setIsMappingValid(true)}>
          Mapping Ready
        </button>
        <button type="button" onClick={() => setIsMappingValid(false)}>
          Mapping Invalid
        </button>
        <button type="button" onClick={() => setSnapshotStatus("DRAFT")}>
          Snapshot Draft
        </button>
        <button type="button" onClick={() => setSnapshotStatus("LOCKED")}>
          Snapshot Locked
        </button>
        <button type="button" onClick={() => setSnapshotStatus("ARCHIVED")}>
          Snapshot Archived
        </button>
      </div>
      <div>
        <button type="button" disabled={!canSubmitRender} onClick={handleRenderAccepted}>
          Submit Render
        </button>
        <button
          type="button"
          disabled={!canFollowActiveJob}
          onClick={() => setFollowExistingJob(true)}
        >
          Follow Active Job
        </button>
        <button type="button" onClick={handleActiveJobConflict}>
          Simulate Active Job Conflict
        </button>
      </div>
      <div>
        <button type="button" onClick={() => updateJobStatus("PENDING")}>
          Job Pending
        </button>
        <button type="button" onClick={() => updateJobStatus("RUNNING")}>
          Job Running
        </button>
        <button type="button" onClick={() => updateJobStatus("COMPLETED")}>
          Job Completed
        </button>
        <button type="button" onClick={() => updateJobStatus("FAILED")}>
          Job Failed
        </button>
      </div>
    </section>
  );
}

export function OperatorModeShell() {
  const [userMode, setUserMode] = useState<UserMode>("EDITOR");

  return (
    <section aria-labelledby="operator-mode-heading">
      <h2 id="operator-mode-heading">Operator Mode Shell</h2>
      <p>
        Permission matrix smoke for diagnostics-safe operator visibility without exposing
        raw provider payloads or bypassing validator controls.
      </p>
      <div role="group" aria-label="Mode selector">
        <button type="button" onClick={() => setUserMode("EDITOR")}>
          Switch to EDITOR
        </button>
        <button type="button" onClick={() => setUserMode("OPERATOR")}>
          Switch to OPERATOR
        </button>
      </div>
      <p>{`userMode=${userMode}; validatorGate=preserved; rawProviderPayload=hidden`}</p>
      <dl aria-label="Permission matrix smoke">
        {operatorSurfaces.map((surface) => {
          const visible = surface.visibleIn.includes(userMode);
          return (
            <div key={surface.label}>
              <dt>{surface.label}</dt>
              <dd>{visible ? `Visible: ${surface.detail}` : `Hidden: ${surface.detail}`}</dd>
            </div>
          );
        })}
      </dl>
      {userMode === "OPERATOR" ? (
        <section aria-label="Operator diagnostics-safe summary">
          <p>Validator report summary</p>
          <p>Deterministic manifest summary</p>
          <p>Telemetry-safe diagnostics</p>
        </section>
      ) : (
        <section aria-label="Editor baseline summary">
          <p>Operator-only summaries remain hidden in EDITOR mode.</p>
        </section>
      )}
    </section>
  );
}

export function LargeDocumentVirtualizationShell() {
  const [currentPage, setCurrentPage] = useState(8);
  const [totalPages] = useState(24);
  const [textBlockCount, setTextBlockCount] = useState(1800);
  const [isBackground, setIsBackground] = useState(false);

  const mode = useMemo(() => deriveLargeDocumentMode(textBlockCount), [textBlockCount]);
  const prefetchRadius = mode === "degraded" || isBackground ? 0 : LARGE_DOCUMENT_PREFETCH_RADIUS;
  const windowRequest = useMemo(
    () => deriveBlocksWindowRequest(currentPage, totalPages, prefetchRadius),
    [currentPage, prefetchRadius, totalPages],
  );
  const loadedPageRange = useMemo(
    () => deriveLoadedPageRange(currentPage, totalPages, prefetchRadius),
    [currentPage, prefetchRadius, totalPages],
  );
  const prefetchBehavior = useMemo(
    () => derivePrefetchBehavior(mode, isBackground),
    [isBackground, mode],
  );

  return (
    <section>
      <h2>Large Document Virtualization Shell</h2>
      <p>
        Viewport-aware block loading keeps the editor route aligned with the canonical
        page-window contract.
      </p>
      <p>{`mode=${mode}; currentPage=${currentPage}; textBlockCount=${textBlockCount}; background=${String(isBackground)}`}</p>
      <p>{`pageStart=${windowRequest.pageStart}; pageEnd=${windowRequest.pageEnd}; loadedPageRange=${loadedPageRange.from}-${loadedPageRange.to}`}</p>
      <p>{`prefetchBehavior=${prefetchBehavior}`}</p>
      <div>
        <button type="button" onClick={() => setCurrentPage((page) => clampPage(page - 1, totalPages))}>
          Previous Page
        </button>
        <button type="button" onClick={() => setCurrentPage((page) => clampPage(page + 1, totalPages))}>
          Next Page
        </button>
        <button
          type="button"
          onClick={() =>
            setTextBlockCount((count) =>
              count >= LARGE_DOCUMENT_TEXT_BLOCK_THRESHOLD ? 1800 : 3600,
            )
          }
        >
          Toggle Degraded Mode
        </button>
        <button type="button" onClick={() => setIsBackground((value) => !value)}>
          Toggle Background Tab
        </button>
      </div>
    </section>
  );
}

