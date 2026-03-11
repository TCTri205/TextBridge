import importlib.util
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]

REFRESH_HEAD_MODULES = {
    "agents": ROOT / ".agents" / "skills" / "textbridge-beads-executor" / "scripts" / "refresh_head.py",
    "opencode": ROOT / ".opencode" / "skill" / "textbridge-beads-executor" / "scripts" / "refresh_head.py",
}


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class TextBridgeBeadsRefreshHeadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules = {
            name: load_module(f"textbridge_refresh_head_{name}", path)
            for name, path in REFRESH_HEAD_MODULES.items()
        }

    def test_extract_task_id_accepts_runtime_replacement_ids_for_both_skill_copies(self):
        for name, module in self.modules.items():
            with self.subTest(skill_copy=name):
                self.assertEqual(module._extract_task_id("TextBridge-le1"), "TextBridge-le1")
                self.assertEqual(module._extract_task_id("TextBridge-urf.9.3.2"), "TextBridge-urf.9.3.2")
                self.assertEqual(module._extract_task_id("not-an-issue"), "")


if __name__ == "__main__":
    unittest.main()
