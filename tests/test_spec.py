import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from yudx_next.rules import validate  # noqa: E402
from yudx_next.spec import SpecError, load_spec, spec_from_dict  # noqa: E402

REFERENCE = ROOT / "examples" / "reference_corexy_350.json"


def reference_data():
    return json.loads(REFERENCE.read_text(encoding="utf-8"))


class SpecTests(unittest.TestCase):
    def test_reference_spec_loads(self):
        spec = load_spec(REFERENCE)
        self.assertEqual(spec.name, "reference-corexy-350")
        self.assertEqual(spec.tools.count, 8)
        self.assertEqual(spec.docks.x_locs[0], 20.0)
        self.assertEqual(spec.to_dict()["tools"]["max_extrude_cross_section"], 5.0)

    def test_reference_spec_is_clean(self):
        self.assertEqual(validate(load_spec(REFERENCE)), [])

    def test_schema_must_be_one(self):
        data = reference_data()
        data["schema"] = 2
        with self.assertRaises(SpecError):
            spec_from_dict(data)

    def test_missing_tools_is_error(self):
        data = reference_data()
        del data["tools"]
        with self.assertRaises(SpecError):
            spec_from_dict(data)

    def test_x_locs_must_be_non_empty(self):
        data = reference_data()
        data["docks"]["x_locs"] = []
        with self.assertRaises(SpecError):
            spec_from_dict(data)

    def test_filament_must_be_number(self):
        data = reference_data()
        data["tools"]["filament_diameter"] = "1.75"
        with self.assertRaises(SpecError):
            spec_from_dict(data)

    def test_load_missing_file(self):
        with self.assertRaises(SpecError):
            load_spec(ROOT / "examples" / "missing.json")

    def test_load_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(SpecError):
                load_spec(path)


if __name__ == "__main__":
    unittest.main()
