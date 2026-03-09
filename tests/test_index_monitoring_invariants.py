import importlib.util
import pathlib
import sys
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


class IndexMonitoringInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "index_monitoring_invariants",
            ROOT / "scripts" / "index_monitoring_invariants.py",
        )

    def test_validate_pack_passes_for_repo_artifacts(self):
        self.assertEqual(self.module.validate_pack(), [])

    def test_extract_query_ids_matches_expected_pack(self):
        sql_text = self.module.SQL_PATH.read_text(encoding="utf-8")
        query_ids = set(self.module.extract_query_ids(sql_text))

        self.assertEqual(query_ids, self.module.REQUIRED_QUERY_IDS)

    def test_alert_config_rejects_forbidden_label_keys(self):
        config = self.module.load_alert_config(self.module.ALERT_CONFIG_PATH)
        config["rules"][0]["labels"]["document_id"] = "doc-1"

        errors = self.module.validate_alert_config(config, self.module.REQUIRED_QUERY_IDS)

        self.assertTrue(any("forbidden labels" in error for error in errors))

    def test_schema_alignment_uses_required_indexes(self):
        schema_text = self.module.SCHEMA_DOC_PATH.read_text(encoding="utf-8")
        sql_text = self.module.SQL_PATH.read_text(encoding="utf-8")

        errors = self.module.validate_schema_alignment(schema_text, sql_text)

        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
