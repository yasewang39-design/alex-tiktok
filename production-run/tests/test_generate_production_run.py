from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT_ROOT / "scripts" / "generate_production_run.py"
SAMPLE_INPUT = PROJECT_ROOT / "data" / "raw" / "product_inputs" / "sample-desk-organizer.json"


class GenerateProductionRunTests(unittest.TestCase):
    def test_sample_input_generates_expected_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_root = Path(temp_dir)
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--input",
                    str(SAMPLE_INPUT),
                    "--output-root",
                    str(output_root),
                    "--run-id",
                    "unit-test-run",
                ],
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            run_dir = output_root / "unit-test-run"
            expected_files = [
                "README.md",
                "production_run.json",
                "run_manifest.json",
                "brief.md",
                "input/product_input.json",
                "assets/source/.gitkeep",
                "work/.gitkeep",
                "review/.gitkeep",
                "exports/.gitkeep",
            ]
            for relative_path in expected_files:
                self.assertTrue((run_dir / relative_path).exists(), relative_path)

            run = json.loads((run_dir / "production_run.json").read_text(encoding="utf-8"))
            self.assertEqual(run["schema_version"], "production_run.v1")
            self.assertEqual(run["run_id"], "unit-test-run")
            self.assertEqual(run["status"], "draft")
            self.assertEqual(run["product"]["id"], "sample-desk-organizer")
            self.assertIn("No external API is called.", run["non_goals"])

    def test_invalid_input_returns_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "bad.json"
            input_path.write_text(json.dumps({"schema_version": "product_input.v1"}), encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--input",
                    str(input_path),
                    "--output-root",
                    str(Path(temp_dir) / "runs"),
                    "--run-id",
                    "bad-run",
                ],
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(result.returncode, 2)
            self.assertIn("Invalid product_input", result.stderr)
            self.assertFalse((Path(temp_dir) / "runs" / "bad-run").exists())


if __name__ == "__main__":
    unittest.main()
