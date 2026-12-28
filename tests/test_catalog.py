import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from yudx_next.catalog import (  # noqa: E402
    ADAPTERS,
    CARRIAGES,
    HEATER_BOARDS,
    MAINBOARDS,
    PROBES,
    resolve_probe,
)
from yudx_next.cli import main  # noqa: E402


class CatalogTests(unittest.TestCase):
    def test_all_config_gen_mainboards_present(self):
        data = json.loads(
            (ROOT / "src" / "yudx_next" / "data" / "boards.json").read_text(encoding="utf-8")
        )
        source_ids = {item["id"] for item in data["boards"]}
        self.assertEqual(set(MAINBOARDS), source_ids)
        self.assertEqual(len(MAINBOARDS), 19)
        for board_id in (
            "octopus_v1_1",
            "manta_m8p_v2_0",
            "spider_v2_2",
            "mellow_super8_pro",
            "kraken",
            "leviathan_v1_2",
        ):
            self.assertIn(board_id, MAINBOARDS)

    def test_every_mainboard_has_firmware_and_flash(self):
        for board in MAINBOARDS.values():
            self.assertTrue(board.firmware, board.id)
            self.assertTrue(board.can_note, board.id)
            for item in board.firmware:
                self.assertTrue(item.mcu, board.id)
                self.assertTrue(item.bootloader, board.id)
                self.assertTrue(item.flash, board.id)
                self.assertIn("0483:df11", item.flash, board.id)
                self.assertIn("CAN", item.flash, board.id)

    def test_spider_2_2_uses_variant_pins(self):
        board = MAINBOARDS["spider_v2_2"]
        self.assertEqual(board.bed_sensor_pin, "PB0")
        self.assertEqual(board.probe_pin, "^PA3")
        octopus = MAINBOARDS["octopus_v1_1"]
        self.assertEqual(octopus.x.step_pin, "PF13")
        self.assertEqual(octopus.z[0].driver_pin, "PC6")

    def test_heater_boards_and_micro4_pins(self):
        self.assertEqual(set(HEATER_BOARDS), {"pulsar3d_hydra", "mellow_micro4_x4"})
        micro4 = HEATER_BOARDS["mellow_micro4_x4"]
        self.assertEqual(len(micro4.mcus), 4)
        self.assertEqual(len(micro4.tools), 8)
        self.assertEqual(micro4.tools[0].mcu, "HOTEND_1_2")
        self.assertEqual(micro4.tools[7].mcu, "HOTEND_7_8")
        self.assertEqual(micro4.tools[0].heater, "gpio20")
        self.assertEqual(micro4.tools[1].heater, "gpio21")
        self.assertEqual(micro4.led_layout, "two_in_series")
        self.assertEqual(len(micro4.leds), 4)
        self.assertEqual(micro4.leds[0].chain_count, 2)
        self.assertIsNone(micro4.controller_fan_pin)
        self.assertEqual(len(micro4.firmware), 2)
        hydra = HEATER_BOARDS["pulsar3d_hydra"]
        self.assertEqual(len(hydra.mcus), 1)
        self.assertEqual(hydra.led_layout, "per_dock")

    def test_carriage_interfaces(self):
        lite = CARRIAGES["fly_tool_lite_can"]
        self.assertEqual(lite.interfaces, ("CAN",))
        self.assertTrue(lite.needs_can_uuid)
        self.assertEqual(lite.firmware[0].interface, "CAN bus")

    def test_probe_versions_cover_usb_and_can(self):
        for expected in (
            "omron_d2f01",
            "cartographer_v1",
            "cartographer_v2_usb",
            "cartographer_v2_can",
            "cartographer_v3_usb",
            "cartographer_v3_can",
            "cartographer_v4_usb",
            "cartographer_v4_can",
            "beacon_revd",
            "beacon_revh",
        ):
            self.assertIn(expected, PROBES)
        self.assertFalse(PROBES["cartographer_v1"].supported)
        self.assertTrue(resolve_probe("cartographer_v4").supported)
        self.assertEqual(resolve_probe("cartographer_v4").id, "cartographer_v4_usb")
        self.assertEqual(resolve_probe("beacon").id, "beacon_revh")
        for probe_id, probe in PROBES.items():
            if probe_id.startswith("beacon"):
                self.assertEqual(probe.connection, "USB")
                self.assertEqual(probe.plugin, "beacon_klipper")
            if probe_id.startswith("cartographer"):
                self.assertIn(probe.connection, ("USB", "CAN"))
                self.assertTrue(probe.plugin)

    def test_can_adapters(self):
        self.assertGreaterEqual(len(ADAPTERS), 6)
        for adapter in ADAPTERS.values():
            self.assertTrue(adapter.name)
            self.assertTrue(adapter.mcu)

    def test_cli_catalog_text_and_json(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["catalog"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("Mainboards (19):", text)
        self.assertIn("mellow_micro4_x4", text)
        self.assertIn("beacon_revh", text)
        self.assertIn("cartographer_v4_can", text)
        self.assertIn("CAN adapters (6):", text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["catalog", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(len(payload["mainboards"]), 19)
        self.assertEqual(len(payload["probes"]), 10)
        self.assertTrue(all(item["firmware"] for item in payload["mainboards"]))


if __name__ == "__main__":
    unittest.main()
