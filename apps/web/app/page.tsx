import { defaultRuntimeProfile } from "@textbridge/config";
import { runtimeServices } from "@textbridge/contracts";
import { AppShell, EditorSafetyShell, LargeDocumentVirtualizationShell } from "@textbridge/ui";

export default function HomePage() {
  return (
    <>
      <AppShell
        title="TextBridge web runtime skeleton"
        subtitle={`Profile: ${defaultRuntimeProfile.name}`}
        items={runtimeServices}
      />
      <EditorSafetyShell />
      <LargeDocumentVirtualizationShell />
    </>
  );
}
