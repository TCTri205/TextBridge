"use client";

import { useEffect, useMemo, useState } from "react";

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

type SaveStatus = "idle" | "debouncing" | "saving" | "saved" | "conflict" | "error";
type JobStatus = "PENDING" | "RUNNING" | "COMPLETED" | "FAILED";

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
      <p>{pollDelayLabel}</p>
      <p>{`saveStatus=${saveStatus}; hasUnsavedChanges=${String(hasUnsavedChanges)}; network=${isNetworkDegraded ? "degraded" : "healthy"}`}</p>
      <textarea
        aria-label="Local draft"
        value={localDraft}
        onChange={(event) => {
          setLocalDraft(event.target.value);
          setHasUnsavedChanges(event.target.value !== serverDraft);
          setSaveStatus("debouncing");
        }}
      />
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
