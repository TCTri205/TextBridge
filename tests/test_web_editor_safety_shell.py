import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class WebEditorSafetyShellTests(unittest.TestCase):
    def test_web_homepage_mounts_editor_safety_shell(self):
        page_text = (ROOT / "apps" / "web" / "app" / "page.tsx").read_text(encoding="utf-8")

        self.assertIn("AccessibilityTelemetryShell", page_text)
        self.assertIn("<AccessibilityTelemetryShell />", page_text)
        self.assertIn("EditorSafetyShell", page_text)
        self.assertIn("<EditorSafetyShell />", page_text)
        self.assertIn("LargeDocumentVirtualizationShell", page_text)
        self.assertIn("<LargeDocumentVirtualizationShell />", page_text)

    def test_ui_shell_exposes_unsaved_changes_and_beforeunload_guard(self):
        ui_text = (ROOT / "packages" / "ui" / "src" / "index.tsx").read_text(encoding="utf-8")

        self.assertIn('window.addEventListener("beforeunload"', ui_text)
        self.assertIn("hasUnsavedChanges", ui_text)
        self.assertIn("Retry-After", ui_text)
        self.assertIn("Simulate Snapshot Conflict", ui_text)
        self.assertIn("loadedPageRange", ui_text)
        self.assertIn("Toggle Degraded Mode", ui_text)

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
