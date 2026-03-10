import { defaultRuntimeProfile } from "@textbridge/config";
import { runtimeServices } from "@textbridge/contracts";
import {
  AccessibilityTelemetryShell,
  AppShell,
  EditorSafetyShell,
  LargeDocumentVirtualizationShell,
  OperatorModeShell,
} from "@textbridge/ui";

export default function HomePage() {
  return (
    <>
      <AppShell
        title="TextBridge web runtime skeleton"
        subtitle={`Profile: ${defaultRuntimeProfile.name}`}
        items={runtimeServices}
      />
      <AccessibilityTelemetryShell />
      <EditorSafetyShell />
      <OperatorModeShell />
      <LargeDocumentVirtualizationShell />
    </>
  );
}
