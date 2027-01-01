import contextlib
import hashlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from yudx_next.cli import main  # noqa: E402
from yudx_next.catalog import ADAPTERS, HEATER_BOARDS, MAINBOARDS  # noqa: E402
from yudx_next.generate import (  # noqa: E402
    GenerateError,
    PLACEHOLDERS,
    SHARED_MACROS,
    generate_bundle,
    write_bundle,
)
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


class GenerateTests(unittest.TestCase):
    def setUp(self):
        self.spec = load_spec(REFERENCE)
        self.files = generate_bundle(self.spec)

    def test_bundle_has_all_files(self):
        expected = {
            "printer.cfg",
            "essential_macros.cfg",
            "manifest.json",
            "WIRING_AND_BOM.md",
            "toolchanger/00_config.cfg",
        }
        expected.update(f"toolchanger/{name}" for name in SHARED_MACROS)
        expected.update(f"toolchanger/tool_{index}.cfg" for index in range(8))
        self.assertEqual(set(self.files), expected)
        self.assertIn("[gcode_macro CHANGE_TOOL]", self.files["toolchanger/01_core.cfg"])

    def test_printer_homes_y_first_and_y_at_min(self):
        printer = self.files["printer.cfg"]
        self.assertIn("[homing_override]", printer)
        homing = printer.split("[homing_override]", 1)[1].split("[gcode_macro G32]", 1)[0]
        self.assertLess(homing.index("G28 Y"), homing.index("G28 X"))
        self.assertLess(homing.index("G28 X"), homing.index("G28 Z"))
        y_block = printer.split("[stepper_y]", 1)[1].split("[stepper_z]", 1)[0]
        self.assertIn("position_endstop: 0", y_block)
        self.assertIn("position_max: 350", y_block)
        self.assertIn("homing_positive_dir: false", y_block)
        self.assertNotIn("[safe_z_home]", printer)
        self.assertIn("[include essential_macros.cfg]", printer)
        self.assertIn("[include toolchanger/*.cfg]", printer)

    def test_config_has_spec_values(self):
        config = self.files["toolchanger/00_config.cfg"]
        self.assertIn("variable_tool_count:              8", config)
        self.assertIn("variable_dock_origin:             {'x': 20, 'y': 340}", config)
        self.assertIn("variable_dock_pitch:              {'x': 40, 'y': 0.0}", config)
        self.assertIn("variable_dock_direction:          'Y+'", config)
        self.assertIn("variable_dock_clearance:          28", config)
        self.assertIn("variable_park_x:                  175", config)
        self.assertIn("variable_park_y:                  345", config)
        self.assertIn("[probe]", config)
        self.assertIn("pin: ^toolhead:gpio22", config)
        self.assertIn("samples_tolerance_retries: 5", config)

    def test_tool_files_carry_yudx_values_and_pins(self):
        heater = HEATER_BOARDS["pulsar3d_hydra"]
        for index in range(8):
            tool = self.files[f"toolchanger/tool_{index}.cfg"]
            self.assertIn(f"heater_pin: Hydra:{heater.tools[index].heater}", tool)
            self.assertIn(f"sensor_pin: Hydra:{heater.tools[index].sensor}", tool)
            self.assertIn(f"pin: Hydra:{heater.tools[index].fan}", tool)
            self.assertIn("max_extrude_cross_section: 5", tool)
            self.assertIn("max_extrude_only_distance: 101.0", tool)
            self.assertIn("min_extrude_temp: 0", tool)
            self.assertIn("max_temp: 270", tool)
            self.assertIn("nozzle_diameter: 0.4", tool)
            self.assertIn("filament_diameter: 1.75", tool)
            self.assertIn(f"variable_dock_position:       {{'x': {20 + 40 * index}, 'y': 340}}", tool)
        t0 = self.files["toolchanger/tool_0.cfg"]
        self.assertIn("step_pin: toolhead:gpio24", t0)
        self.assertIn("dir_pin: !toolhead:gpio23", t0)
        self.assertIn("enable_pin: !toolhead:gpio29", t0)
        self.assertIn("pin: toolhead:gpio13", self.files["toolchanger/00_config.cfg"])
        self.assertIn("pin: toolhead:gpio14", self.files["toolchanger/00_config.cfg"])

    def test_manifest_lists_files_hashes_and_placeholders(self):
        manifest = json.loads(self.files["manifest.json"])
        self.assertEqual(manifest["schema"], 1)
        self.assertEqual(manifest["status"], "ready")
        self.assertEqual(manifest["hardware"]["mainboard"]["id"], "octopus_v1_1")
        self.assertEqual(manifest["hardware"]["heater_board"]["id"], "pulsar3d_hydra")
        self.assertEqual(manifest["hardware"]["carriage"]["id"], "fly_tool_lite_can")
        self.assertEqual(manifest["hardware"]["probe"]["id"], "omron_d2f01")
        self.assertEqual(manifest["findings"], [])
        token_list = [item["token"] for item in manifest["placeholders"]]
        self.assertEqual(set(token_list), set(PLACEHOLDERS))
        for name, content in self.files.items():
            if name == "manifest.json":
                continue
            self.assertEqual(
                manifest["files"][name], hashlib.sha256(content.encode("utf-8")).hexdigest()
            )

    def test_only_known_placeholders_in_generated_files(self):
        generated = [
            "printer.cfg",
            "essential_macros.cfg",
            "toolchanger/00_config.cfg",
            *(f"toolchanger/tool_{index}.cfg" for index in range(8)),
        ]
        allowed = set(PLACEHOLDERS)
        pattern = re.compile(r"__[A-Z][A-Z0-9_]*__")
        for name in generated:
            found = set(pattern.findall(self.files[name]))
            self.assertTrue(found <= allowed, f"{name} has unexpected tokens: {found - allowed}")

    def test_write_bundle_matches_generated_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "bundle"
            paths, manifest = write_bundle(self.spec, str(target))
            self.assertEqual(len(paths), len(self.files))
            for name, content in self.files.items():
                self.assertEqual((target / name).read_text(encoding="utf-8"), content)
            self.assertEqual(manifest["name"], "reference-corexy-350")

    def test_blocked_spec_raises_before_writing(self):
        data = reference_data()
        data["tools"]["max_extrude_cross_section"] = 0.64
        bad = spec_from_dict(data)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "bundle"
            with self.assertRaises(GenerateError) as ctx:
                write_bundle(bad, str(target))
            self.assertIn("max_extrude_cross_section", str(ctx.exception))
            self.assertFalse(target.exists())

    def test_unsupported_probe_and_tool_count_raise(self):
        data = reference_data()
        data["probe"]["type"] = "cartographer_v1"
        with self.assertRaises(GenerateError) as ctx:
            generate_bundle(spec_from_dict(data))
        self.assertIn("archived", str(ctx.exception))

        data = reference_data()
        data["tools"]["count"] = 4
        data["docks"]["x_locs"] = [20, 60, 100, 140]
        with self.assertRaises(GenerateError) as ctx:
            generate_bundle(spec_from_dict(data))
        self.assertIn("8-tool", str(ctx.exception))

    def test_micro4_heater_board_bundle(self):
        data = reference_data()
        data["boards"]["heater_board"] = "mellow_micro4_x4"
        files = generate_bundle(spec_from_dict(data))
        config = files["toolchanger/00_config.cfg"]
        for name in ("HOTEND_1_2", "HOTEND_3_4", "HOTEND_5_6", "HOTEND_7_8"):
            self.assertIn(f"[mcu {name}]", config)
            self.assertIn(f"serial: /dev/serial/by-id/__{name}_USB_ID__", config)
        self.assertNotIn("[mcu Hydra]", config)
        self.assertNotIn("controller_fan hydra_fan", config)
        self.assertNotIn("neopixel dock_led_t0", config)
        self.assertIn("[neopixel dock_led_1_2]", config)
        self.assertIn("pin: HOTEND_1_2:gpio11", config)
        self.assertIn("color_order: GRBW", config)
        self.assertIn("chain_count: 2", config)
        self.assertIn("initial_WHITE: 0", config)
        self.assertIn("variable_led_layout:              'two_in_series'", config)
        self.assertIn("variable_led_white:               True", config)
        self.assertIn("variable_max_ramping: 4", files["toolchanger/02_setup.cfg"])
        self.assertIn("variable_max_watts: 200", files["toolchanger/02_setup.cfg"])
        self.assertIn("variable_hard_watts: 220", files["toolchanger/02_setup.cfg"])
        for name, text in files.items():
            for stale in ("120 W", "400 W", "420 W", "max_ramping 8"):
                self.assertNotIn(stale, text, f"Micro 4 copy still says {stale} in {name}")
        pins = [
            ("HOTEND_1_2", "gpio20", "gpio28", "gpio16"),
            ("HOTEND_1_2", "gpio21", "gpio29", "gpio17"),
            ("HOTEND_3_4", "gpio20", "gpio28", "gpio16"),
            ("HOTEND_3_4", "gpio21", "gpio29", "gpio17"),
            ("HOTEND_5_6", "gpio20", "gpio28", "gpio16"),
            ("HOTEND_5_6", "gpio21", "gpio29", "gpio17"),
            ("HOTEND_7_8", "gpio20", "gpio28", "gpio16"),
            ("HOTEND_7_8", "gpio21", "gpio29", "gpio17"),
        ]
        for index, (board, heater, sensor, fan) in enumerate(pins):
            tool = files[f"toolchanger/tool_{index}.cfg"]
            self.assertIn(f"heater_pin: {board}:{heater}", tool)
            self.assertIn(f"sensor_pin: {board}:{sensor}", tool)
            self.assertIn(f"pin: {board}:{fan}", tool)
        manifest = json.loads(files["manifest.json"])
        tokens = {item["token"] for item in manifest["placeholders"]}
        self.assertIn("__HOTEND_7_8_USB_ID__", tokens)
        self.assertNotIn("__HYDRA_USB_ID__", tokens)

    def test_wiring_bom_covers_hydra_and_micro4(self):
        hydra = generate_bundle(load_spec(REFERENCE))["WIRING_AND_BOM.md"]
        for text in (
            "Pulsar3D Hydra",
            "5 A time-delay",
            "240 W / 10 A",
            "max_ramping 2",
            "USB-to-CAN adapter options",
            "Fly Tool-Lite CAN",
        ):
            self.assertIn(text, hydra)
        self.assertNotIn("4 x Mellow Fly Micro 4", hydra)
        self.assertNotIn("USB 2.0 hub", hydra)

        data = reference_data()
        data["boards"]["heater_board"] = "mellow_micro4_x4"
        micro4 = generate_bundle(spec_from_dict(data))["WIRING_AND_BOM.md"]
        for text in (
            "4 x Mellow Fly Micro 4",
            "USB 2.0 hub",
            "7.5 A or 10 A",
            "360 W / 15 A",
            "max_ramping 4",
            "max_watts 200",
            "hard_watts 220",
        ):
            self.assertIn(text, micro4)
        self.assertNotIn("Pulsar3D Hydra heater board", micro4)
        self.assertNotIn("Hydra branch", micro4)

    def test_wiring_bom_lists_every_can_adapter(self):
        wiring = generate_bundle(self.spec)["WIRING_AND_BOM.md"]
        self.assertIn("## USB-to-CAN adapter options", wiring)
        for adapter in ADAPTERS.values():
            self.assertIn(adapter.name, wiring, adapter.id)
            self.assertIn(adapter.manufacturer, wiring, adapter.id)
            self.assertIn(adapter.mcu, wiring, adapter.id)
            self.assertIn(f"`{adapter.id}`", wiring, adapter.id)

    def test_wiring_bom_adapter_needed_only_without_native_can(self):
        native = generate_bundle(self.spec)["WIRING_AND_BOM.md"]
        self.assertIn("has a native CAN port", native)
        data = reference_data()
        data["boards"]["mainboard"] = "spider_v2_2"
        no_can = generate_bundle(spec_from_dict(data))["WIRING_AND_BOM.md"]
        self.assertIn("has no native CAN port", no_can)
        self.assertIn("Fit one USB-to-CAN adapter", no_can)
        self.assertIn("Spider v2.2", no_can)

    def test_every_catalog_mainboard_generates_pins(self):
        for board_id, board in MAINBOARDS.items():
            data = reference_data()
            data["boards"]["mainboard"] = board_id
            files = generate_bundle(spec_from_dict(data))
            printer = files["printer.cfg"]
            self.assertIn(f"step_pin: {board.x.step_pin}", printer, board_id)
            self.assertIn(f"endstop_pin: {board.x.endstop_pin}", printer, board_id)
            self.assertIn(f"heater_pin: {board.bed_heater_pin}", printer, board_id)
            self.assertIn(f"sensor_pin: {board.bed_sensor_pin}", printer, board_id)
            manifest = json.loads(files["manifest.json"])
            self.assertEqual(manifest["hardware"]["mainboard"]["id"], board_id)
            self.assertTrue(manifest["hardware"]["mainboard"]["firmware"])

    def test_cartographer_and_beacon_bundles(self):
        cases = {
            "cartographer_v4_can": ("canbus_uuid: __CARTOGRAPHER_CAN_UUID__", "[cartographer]"),
            "cartographer_v4_usb": ("serial: /dev/serial/by-id/__CARTOGRAPHER_USB_ID__", "[cartographer]"),
            "beacon_revh": ("serial: /dev/serial/by-id/__BEACON_USB_ID__", "[beacon]"),
            "beacon_revd": ("serial: /dev/serial/by-id/__BEACON_USB_ID__", "[beacon]"),
        }
        for probe_id, (line, section) in cases.items():
            data = reference_data()
            data["probe"]["type"] = probe_id
            files = generate_bundle(spec_from_dict(data))
            config = files["toolchanger/00_config.cfg"]
            self.assertIn(section, config, probe_id)
            self.assertIn(line, config, probe_id)
            self.assertNotIn("[probe]", config, probe_id)
            self.assertIn("homing_retract_dist: 0", files["printer.cfg"], probe_id)
            manifest = json.loads(files["manifest.json"])
            tokens = {item["token"] for item in manifest["placeholders"]}
            if probe_id.startswith("cartographer"):
                expected = (
                    "__CARTOGRAPHER_CAN_UUID__"
                    if probe_id.endswith("can")
                    else "__CARTOGRAPHER_USB_ID__"
                )
                self.assertIn(expected, tokens)
            else:
                self.assertIn("__BEACON_USB_ID__", tokens)
            self.assertTrue(manifest["hardware"]["probe"]["plugin"])

    def test_cli_generate_writes_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "bundle"
            code, out, err = run_cli("generate", str(REFERENCE), "--out", str(target))
            self.assertEqual(code, 0)
            self.assertEqual(err, "")
            self.assertIn("Wrote 21 files", out)
            self.assertIn("User input still required:", out)
            self.assertTrue((target / "printer.cfg").is_file())
            self.assertTrue((target / "toolchanger" / "tool_7.cfg").is_file())
            self.assertTrue((target / "manifest.json").is_file())

    def test_cli_generate_fails_for_blocked_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "bad.json"
            data = reference_data()
            data["tools"]["max_extrude_cross_section"] = 0.64
            spec_path.write_text(json.dumps(data), encoding="utf-8")
            target = Path(tmp) / "bundle"
            code, out, err = run_cli("generate", str(spec_path), "--out", str(target))
            self.assertEqual(code, 1)
            self.assertIn("error:", err)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
