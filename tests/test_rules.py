import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from yudx_next.rules import (  # noqa: E402
    has_errors,
    validate,
    yudx_retract_cross_sections,
)
from yudx_next.spec import spec_from_dict  # noqa: E402

REFERENCE = ROOT / "examples" / "reference_corexy_350.json"


def reference_data():
    return json.loads(REFERENCE.read_text(encoding="utf-8"))


def codes(findings):
    return {item.code for item in findings}


class RuleTests(unittest.TestCase):
    def test_reference_retract_cross_section(self):
        spec = spec_from_dict(reference_data())
        required, short_move = yudx_retract_cross_sections(spec)
        self.assertAlmostEqual(short_move, 15.0)
        self.assertAlmostEqual(required, 1.282817, places=5)

    def test_bbox_max_retract_needs_1_92(self):
        data = reference_data()
        data["tools"]["retract_during_dock"] = 12
        required, _ = yudx_retract_cross_sections(spec_from_dict(data))
        self.assertAlmostEqual(required, 1.924226, places=5)

    def test_missing_cross_section_uses_klipper_default_and_fails(self):
        data = reference_data()
        del data["tools"]["max_extrude_cross_section"]
        findings = validate(spec_from_dict(data))
        self.assertTrue(has_errors(findings))
        item = next(f for f in findings if f.code == "tools.max_extrude_cross_section")
        self.assertIn("0.640", item.message)
        self.assertIn("1.283", item.message)

    def test_low_cross_section_fails(self):
        data = reference_data()
        data["tools"]["max_extrude_cross_section"] = 1.0
        findings = validate(spec_from_dict(data))
        self.assertIn("tools.max_extrude_cross_section", codes(findings))

    def test_cross_section_2_5_passes_for_8mm_retract(self):
        data = reference_data()
        data["tools"]["max_extrude_cross_section"] = 2.5
        self.assertEqual([f for f in validate(spec_from_dict(data)) if f.severity == "error"], [])

    def test_homing_toward_docks_fails(self):
        data = reference_data()
        data["printer"]["y_homing"] = "max"
        self.assertIn("homing.toward_docks", codes(validate(spec_from_dict(data))))

    def test_homing_not_y_first_fails(self):
        data = reference_data()
        data["printer"]["homing"] = "x_first"
        self.assertIn("homing.order", codes(validate(spec_from_dict(data))))

    def test_dock_outside_bed_fails(self):
        data = reference_data()
        data["docks"]["x_locs"][-1] = 400
        self.assertIn("docks.x_outside", codes(validate(spec_from_dict(data))))

    def test_dock_y_outside_bed_fails(self):
        data = reference_data()
        data["docks"]["y"] = 400
        self.assertIn("docks.y_outside", codes(validate(spec_from_dict(data))))

    def test_entrance_outside_bed_fails(self):
        data = reference_data()
        data["tools"]["dock_safe_y"] = -400
        self.assertIn("docks.entrance_outside", codes(validate(spec_from_dict(data))))

    def test_safe_y_sign_fails_for_max_y(self):
        data = reference_data()
        data["tools"]["dock_safe_y"] = 28
        self.assertIn("docks.safe_y", codes(validate(spec_from_dict(data))))

    def test_dodge_must_be_between_safe_and_zero(self):
        data = reference_data()
        data["tools"]["dock_dodge_y"] = -30
        self.assertIn("docks.dodge_y", codes(validate(spec_from_dict(data))))

    def test_min_y_mirror_geometry_passes(self):
        data = reference_data()
        data["printer"]["dock_side"] = "min_y"
        data["printer"]["y_homing"] = "max"
        data["tools"]["dock_safe_y"] = 28
        data["tools"]["dock_dodge_y"] = 13
        data["docks"]["y"] = 10
        self.assertEqual(validate(spec_from_dict(data)), [])

    def test_cold_latch_needs_zero_min_extrude_temp(self):
        data = reference_data()
        data["tools"]["min_extrude_temp"] = 5
        self.assertIn("tools.min_extrude_temp", codes(validate(spec_from_dict(data))))

    def test_dock_count_must_match_tools(self):
        data = reference_data()
        data["docks"]["x_locs"] = data["docks"]["x_locs"][:-1]
        self.assertIn("docks.count", codes(validate(spec_from_dict(data))))

    def test_retract_above_bbox_max_fails(self):
        data = reference_data()
        data["tools"]["retract_during_dock"] = 13
        self.assertIn("tools.retract_max", codes(validate(spec_from_dict(data))))

    def test_unknown_probe_fails(self):
        data = reference_data()
        data["probe"]["type"] = "bltouch"
        self.assertIn("probe.type", codes(validate(spec_from_dict(data))))

    def test_archived_cartographer_v1_fails(self):
        data = reference_data()
        data["probe"]["type"] = "cartographer_v1"
        findings = validate(spec_from_dict(data))
        item = next(f for f in findings if f.code == "probe.type")
        self.assertIn("archived", item.message)

    def test_catalog_probe_versions_validate(self):
        for probe_id in (
            "omron_d2f01", "cartographer_v2_usb", "cartographer_v2_can",
            "cartographer_v3_usb", "cartographer_v3_can", "cartographer_v4_usb",
            "cartographer_v4_can", "beacon_revd", "beacon_revh",
        ):
            data = reference_data()
            data["probe"]["type"] = probe_id
            self.assertEqual(
                [f for f in validate(spec_from_dict(data)) if f.severity == "error"], [], probe_id
            )

    def test_unknown_runtime_fails(self):
        data = reference_data()
        data["runtime"] = "marlin"
        self.assertIn("runtime.unknown", codes(validate(spec_from_dict(data))))

    def test_filament_must_be_at_least_nozzle(self):
        data = reference_data()
        data["tools"]["filament_diameter"] = 1.0
        data["tools"]["nozzle_diameter"] = 1.2
        data["tools"]["max_extrude_cross_section"] = None
        self.assertIn("tools.filament", codes(validate(spec_from_dict(data))))


if __name__ == "__main__":
    unittest.main()
