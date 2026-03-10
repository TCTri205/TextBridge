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
type UserMode = "EDITOR" | "OPERATOR";

type OperatorSurface = {
  label: string;
  visibleIn: readonly UserMode[];
  detail: string;
};

function derivePollDelayLabel(jobStatus: JobStatus, retryAfterSeconds: number | null): string {
  if (jobStatus === "COMPLETED" || jobStatus === "FAILED") {
    return "Polling paused";
  }
  if (retryAfterSeconds !== null) {
    return `Server backpressure: poll again in ${retryAfterSeconds}s`;
  }
  return jobStatus === "PENDING" ? "Local poll cadence: 2.5s" : "Local poll cadence: 1.2s";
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

export function EditorSafetyShell() {
  const [localDraft, setLocalDraft] = useState("Initial local draft");
  const [serverDraft, setServerDraft] = useState("Initial local draft");
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("saved");
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  const [isNetworkDegraded, setIsNetworkDegraded] = useState(false);
  const [retryAfterSeconds, setRetryAfterSeconds] = useState<number | null>(null);
  const [jobStatus, setJobStatus] = useState<JobStatus>("RUNNING");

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

  const bannerMessage = useMemo(
    () => deriveBannerMessage(saveStatus, hasUnsavedChanges, isNetworkDegraded),
    [hasUnsavedChanges, isNetworkDegraded, saveStatus],
  );
  const pollDelayLabel = useMemo(
    () => derivePollDelayLabel(jobStatus, retryAfterSeconds),
    [jobStatus, retryAfterSeconds],
  );

  return (
    <section>
      <h2>Editor Safety Shell</h2>
      <p>{bannerMessage}</p>
      <p aria-live="polite">{pollDelayLabel}</p>
      <p>{`saveStatus=${saveStatus}; hasUnsavedChanges=${String(hasUnsavedChanges)}; network=${isNetworkDegraded ? "degraded" : "healthy"}`}</p>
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
      </div>
      <div>
        <button type="button" onClick={() => setJobStatus("PENDING")}>
          Job Pending
        </button>
        <button type="button" onClick={() => setJobStatus("RUNNING")}>
          Job Running
        </button>
        <button type="button" onClick={() => setJobStatus("COMPLETED")}>
          Job Completed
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
