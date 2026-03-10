import pathlib
import tomllib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class RuntimeSubstrateBaselineTests(unittest.TestCase):
    def test_workspace_root_declares_monorepo_packages(self):
        workspace = (ROOT / "pnpm-workspace.yaml").read_text(encoding="utf-8")

        self.assertIn('  - "apps/*"', workspace)
        self.assertIn('  - "services/*"', workspace)
        self.assertIn('  - "packages/*"', workspace)

    def test_runtime_package_sources_exist(self):
        expected_paths = [
            ROOT / "apps" / "api" / "src" / "main.ts",
            ROOT / "apps" / "web" / "app" / "layout.tsx",
            ROOT / "packages" / "contracts" / "src" / "index.ts",
            ROOT / "packages" / "config" / "src" / "index.ts",
            ROOT / "packages" / "ui" / "src" / "index.tsx",
            ROOT / "services" / "worker-parse" / "src" / "textbridge_worker_parse" / "main.py",
            ROOT / "services" / "worker-render" / "src" / "textbridge_worker_render" / "main.py",
            ROOT / "infra" / "docker" / "compose.local-8gb.yml",
        ]

        missing = [str(path.relative_to(ROOT)) for path in expected_paths if not path.exists()]
        self.assertEqual(missing, [])

    def test_workers_expose_console_entrypoints(self):
        parse_project = tomllib.loads((ROOT / "services" / "worker-parse" / "pyproject.toml").read_text(encoding="utf-8"))
        render_project = tomllib.loads((ROOT / "services" / "worker-render" / "pyproject.toml").read_text(encoding="utf-8"))

        self.assertEqual(
            parse_project["project"]["scripts"]["textbridge-worker-parse"],
            "textbridge_worker_parse.main:main",
        )
        self.assertEqual(
            render_project["project"]["scripts"]["textbridge-worker-render"],
            "textbridge_worker_render.main:main",
        )


if __name__ == "__main__":
    unittest.main()
