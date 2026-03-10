import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class SecurityChecksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module("security_checks", ROOT / "scripts" / "security_checks.py")

    def test_secret_scan_passes_without_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            temp_root = pathlib.Path(tmp)
            (temp_root / "README.md").write_text("hello world\n", encoding="utf-8")

            outcome, findings = self.module.run_secret_scan(temp_root)
            self.assertEqual(outcome.status, "pass")
            self.assertEqual(outcome.critical_count, 0)
            self.assertEqual(findings, [])

    def test_secret_scan_fails_closed_on_critical_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            temp_root = pathlib.Path(tmp)
            leaked_value = "AKIA" + "1234567890ABCDEF"
            (temp_root / "leak.txt").write_text(f"token={leaked_value}\n", encoding="utf-8")

            outcome, findings = self.module.run_secret_scan(temp_root)
            self.assertEqual(outcome.status, "fail")
            self.assertEqual(outcome.critical_count, 1)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].rule, "aws_access_key_id")

    def test_sca_readiness_pass_with_note_when_no_manifests(self):
        with tempfile.TemporaryDirectory() as tmp:
            temp_root = pathlib.Path(tmp)
            outcome = self.module.run_sca_readiness(temp_root)
            self.assertEqual(outcome.status, "pass_with_note")

    def test_security_report_payload_points_to_log_redaction_artifact(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            output_dir = pathlib.Path(tmp) / "security"
            original_output_dir = self.module.DEFAULT_OUTPUT_DIR
            try:
                self.module.DEFAULT_OUTPUT_DIR = output_dir
                exit_code = self.module.main()
            finally:
                self.module.DEFAULT_OUTPUT_DIR = original_output_dir

            self.assertEqual(exit_code, 0)
            payload = json.loads((output_dir / "security_checks.json").read_text(encoding="utf-8"))
            self.assertEqual(
                payload["artifact_pointers"]["log_redaction_report"],
                "artifacts/rc/_release_tag_/security/log_redaction_report.md",
            )


if __name__ == "__main__":
    unittest.main()
