import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from yudx_next.cli import main  # noqa: E402
from yudx_next.plan import build_plan, render_build_sheet  # noqa: E402
from yudx_next.spec import load_spec, spec_from_dict  # noqa: E402

REFERENCE = ROOT / "examples" / "reference_corexy_350.json"


def reference_data():
    return json.loads(REFERENCE.read_text(encoding="utf-8"))


def run_cli(*args):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


class PlanTests(unittest.TestCase):
    def test_plan_for_reference_is_ready(self):
        plan = build_plan(load_spec(REFERENCE))
        self.assertEqual(plan["status"], "ready")
        self.assertEqual(plan["findings"], [])
        self.assertAlmostEqual(
            plan["computed"]["required_max_extrude_cross_section_mm2"], 1.282817, places=5
        )
        self.assertAlmostEqual(
            plan["computed"]["klipper_default_max_extrude_cross_section_mm2"], 0.64
        )

    def test_plan_blocked_for_bad_spec(self):
        data = reference_data()
        data["tools"]["max_extrude_cross_section"] = 0.64
        plan = build_plan(spec_from_dict(data))
        self.assertEqual(plan["status"], "blocked")
        self.assertTrue(any(item["severity"] == "error" for item in plan["findings"]))

    def test_build_sheet_has_limits_and_findings(self):
        sheet = render_build_sheet(load_spec(REFERENCE))
        self.assertIn("# Build sheet — reference-corexy-350", sheet)
        self.assertIn("Required max_extrude_cross_section: 1.283 mm^2", sheet)
        self.assertIn("No errors or warnings.", sheet)

    def test_validate_cli_ok(self):
        code, out, err = run_cli("validate", str(REFERENCE))
        self.assertEqual(code, 0)
        self.assertIn("OK:", out)
        self.assertEqual(err, "")

    def test_validate_cli_json(self):
        code, out, _ = run_cli("validate", str(REFERENCE), "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), [])

    def test_validate_cli_fails_bad_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            data = reference_data()
            data["tools"]["max_extrude_cross_section"] = 0.64
            path.write_text(json.dumps(data), encoding="utf-8")
            code, out, _ = run_cli("validate", str(path))
            self.assertEqual(code, 1)
            self.assertIn("ERROR [tools.max_extrude_cross_section]", out)

    def test_validate_cli_missing_file(self):
        code, _, err = run_cli("validate", "does-not-exist.json")
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_plan_cli_writes_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "bundle"
            code, out, _ = run_cli("plan", str(REFERENCE), "--out", str(out_dir))
            self.assertEqual(code, 0)
            self.assertTrue((out_dir / "build-plan.json").is_file())
            self.assertTrue((out_dir / "BUILD_SHEET.md").is_file())
            plan = json.loads((out_dir / "build-plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["status"], "ready")
            self.assertIn("Wrote", out)

    def test_plan_cli_json_prints_plan(self):
        code, out, _ = run_cli("plan", str(REFERENCE), "--json")
        self.assertEqual(code, 0)
        plan = json.loads(out)
        self.assertEqual(plan["name"], "reference-corexy-350")


if __name__ == "__main__":
    unittest.main()
