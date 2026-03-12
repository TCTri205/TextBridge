import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class WebEditorSafetyShellTests(unittest.TestCase):
    def test_web_homepage_mounts_editor_safety_shell(self):
        page_text = (ROOT / "apps" / "web" / "app" / "page.tsx").read_text(encoding="utf-8")

        self.assertIn("MainEditorSplitShell", page_text)
        self.assertIn("<MainEditorSplitShell />", page_text)
        self.assertIn("AccessibilityTelemetryShell", page_text)
        self.assertIn("<AccessibilityTelemetryShell />", page_text)
        self.assertIn("EditorSafetyShell", page_text)
        self.assertIn("<EditorSafetyShell />", page_text)
        self.assertIn("OperatorModeShell", page_text)
        self.assertIn("<OperatorModeShell />", page_text)
        self.assertIn("LargeDocumentVirtualizationShell", page_text)
        self.assertIn("<LargeDocumentVirtualizationShell />", page_text)

    def test_ui_shell_exposes_unsaved_changes_and_beforeunload_guard(self):
        ui_text = (ROOT / "packages" / "ui" / "src" / "index.tsx").read_text(encoding="utf-8")

        self.assertIn("Main Editor Split Shell", ui_text)
        self.assertIn("Canonical Markdown Editor", ui_text)
        self.assertIn("Layout Canvas", ui_text)
        self.assertIn("editable-anchor", ui_text)
        self.assertIn("CLIENT_MARKDOWN_SYNTAX_INVALID", ui_text)
        self.assertIn("ERROR_MAPPING_FAILED", ui_text)
        self.assertIn("Save Layout Patch", ui_text)
        self.assertIn('window.addEventListener("beforeunload"', ui_text)
        self.assertIn("hasUnsavedChanges", ui_text)
        self.assertIn("Retry-After", ui_text)
        self.assertIn("renderActionState", ui_text)
        self.assertIn("deriveRenderActionState", ui_text)
        self.assertIn("deriveNextJobPollDelayMs", ui_text)
        self.assertIn("blocked_by_active_job", ui_text)
        self.assertIn("Simulate Snapshot Conflict", ui_text)
        self.assertIn("Simulate Active Job Conflict", ui_text)
        self.assertIn("Submit Render", ui_text)
        self.assertIn("Follow Active Job", ui_text)
        self.assertIn("Toggle Background Polling", ui_text)
        self.assertIn('document.addEventListener("visibilitychange"', ui_text)
        self.assertIn("loadedPageRange", ui_text)
        self.assertIn("Toggle Degraded Mode", ui_text)

    def test_operator_mode_shell_exposes_permission_matrix_smoke(self):
        ui_text = (ROOT / "packages" / "ui" / "src" / "index.tsx").read_text(encoding="utf-8")

        self.assertIn("Operator Mode Shell", ui_text)
        self.assertIn("Permission matrix smoke", ui_text)
        self.assertIn("Switch to EDITOR", ui_text)
        self.assertIn("Switch to OPERATOR", ui_text)
        self.assertIn("Validator report summary", ui_text)
        self.assertIn("Deterministic manifest summary", ui_text)
        self.assertIn("Telemetry-safe diagnostics", ui_text)
        self.assertIn("Raw provider payload", ui_text)
        self.assertIn("rawProviderPayload=hidden", ui_text)
        self.assertIn("validatorGate=preserved", ui_text)

    def test_accessibility_shell_exposes_keyboard_and_telemetry_smoke_surfaces(self):
        ui_text = (ROOT / "packages" / "ui" / "src" / "index.tsx").read_text(encoding="utf-8")

        self.assertIn('aria-label="Accessibility smoke path"', ui_text)
        self.assertIn('role="status"', ui_text)
        self.assertIn('aria-live="polite"', ui_text)
        self.assertIn("FE telemetry dashboard", ui_text)
        self.assertIn("Save latency", ui_text)
        self.assertIn("Conflict frequency", ui_text)
        self.assertIn("Record snapshot conflict", ui_text)
        self.assertIn("Visible focus", ui_text)


if __name__ == "__main__":
    unittest.main()

