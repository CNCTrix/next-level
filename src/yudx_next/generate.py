"""Generate a complete Klipper config bundle from a validated build spec.

The bundle has a machine ``printer.cfg``, ``essential_macros.cfg``, the
``toolchanger/`` runtime files (the proven macros ported from
CNCTrix/yudx-klipper plus per-tool files generated from the spec), and a
``manifest.json`` with file hashes, findings and the board IDs the builder must
fill in before the first start.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from . import __version__
from .catalog import (
    CARRIAGES,
    HEATER_BOARDS,
    MAINBOARDS,
    PROBES,
    Carriage,
    HeaterBoard,
    Mainboard,
    Probe,
    firmware_to_dict,
    resolve_probe,
)
from .plan import build_plan
from .rules import has_errors, validate
from .spec import BuildSpec
from .wiring import render_wiring_bom

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates" / "toolchanger"

# Shared runtime files ported unchanged from CNCTrix/yudx-klipper toolchanger/.
SHARED_MACROS = (
    "01_core.cfg",
    "02_setup.cfg",
    "03_print.cfg",
    "04_nozzle.cfg",
    "05_test.cfg",
    "06_maintenance.cfg",
    "07_recovery.cfg",
    "08_compat.cfg",
)

PLACEHOLDERS: dict[str, str] = {
    "__MAINBOARD_USB_ID__": "Mainboard USB path from ls /dev/serial/by-id/",
    "__HYDRA_USB_ID__": "Hydra USB path from ls /dev/serial/by-id/",
    "__TOOLHEAD_CAN_UUID__": "Tool-Lite CAN UUID from scripts/canbus_query.py",
}

SUPPORTED_TOOL_COUNT = 8


class GenerateError(ValueError):
    """The build spec cannot be turned into a config bundle."""


def _num(value: float | int) -> str:
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:.6f}".rstrip("0").rstrip(".")


def _require_supported(spec: BuildSpec) -> tuple[Mainboard, HeaterBoard, Carriage, Probe]:
    findings = validate(spec)
    if has_errors(findings):
        messages = [f"[{item.code}] {item.message}" for item in findings if item.severity == "error"]
        raise GenerateError("build spec is blocked: " + "; ".join(messages))

    if spec.runtime != "next":
        raise GenerateError(
            f"runtime '{spec.runtime}' is not generated yet; yudx-next generate writes the 'next' runtime bundle"
        )
    if spec.printer.kinematics != "corexy":
        raise GenerateError(
            f"kinematics '{spec.printer.kinematics}' is not supported yet; only corexy is generated"
        )
    if spec.tools.count != SUPPORTED_TOOL_COUNT:
        raise GenerateError(
            f"generator writes the 8-tool YUDX build; tools.count is {spec.tools.count}"
        )

    mainboard = MAINBOARDS.get(spec.boards.mainboard)
    if mainboard is None:
        raise GenerateError(
            f"mainboard '{spec.boards.mainboard}' is not in the catalog: {sorted(MAINBOARDS)}"
        )
    heater = HEATER_BOARDS.get(spec.boards.heater_board)
    if heater is None:
        raise GenerateError(
            f"heater_board '{spec.boards.heater_board}' is not in the catalog: {sorted(HEATER_BOARDS)}"
        )
    if len(heater.tools) != SUPPORTED_TOOL_COUNT:
        raise GenerateError(
            f"heater_board '{spec.boards.heater_board}' has {len(heater.tools)} tool pin rows"
        )
    carriage = CARRIAGES.get(spec.boards.carriage)
    if carriage is None:
        raise GenerateError(
            f"carriage '{spec.boards.carriage}' is not in the catalog: {sorted(CARRIAGES)}"
        )
    probe = resolve_probe(spec.probe.type)
    if probe is None:
        raise GenerateError(f"probe '{spec.probe.type}' is not in the catalog: {sorted(PROBES)}")
    if not probe.supported:
        raise GenerateError(f"probe '{spec.probe.type}' is not generated: {probe.reason}")
    if probe.family == "omron" and carriage.probe is None:
        raise GenerateError(f"carriage '{spec.boards.carriage}' has no probe pin")
    return mainboard, heater, carriage, probe


def _placeholders(heater: HeaterBoard, carriage: Carriage, probe: Probe) -> list[dict[str, str]]:
    items = [
        {
            "token": "__MAINBOARD_USB_ID__",
            "where": "printer.cfg and toolchanger/00_config.cfg",
            "what": "Mainboard USB path from ls /dev/serial/by-id/",
        }
    ]
    for mcu in heater.mcus:
        items.append(
            {
                "token": mcu.placeholder,
                "where": "toolchanger/00_config.cfg",
                "what": mcu.description,
            }
        )
    if carriage.needs_can_uuid:
        items.append(
            {
                "token": "__TOOLHEAD_CAN_UUID__",
                "where": "toolchanger/00_config.cfg",
                "what": "Tool-Lite CAN UUID from scripts/canbus_query.py",
            }
        )
    if probe.family == "cartographer":
        if probe.connection == "CAN":
            items.append(
                {
                    "token": "__CARTOGRAPHER_CAN_UUID__",
                    "where": "toolchanger/00_config.cfg",
                    "what": "Cartographer CAN UUID from scripts/canbus_query.py can0",
                }
            )
        else:
            items.append(
                {
                    "token": "__CARTOGRAPHER_USB_ID__",
                    "where": "toolchanger/00_config.cfg",
                    "what": "Cartographer USB path from ls /dev/serial/by-id/",
                }
            )
    elif probe.family == "beacon":
        items.append(
            {
                "token": "__BEACON_USB_ID__",
                "where": "toolchanger/00_config.cfg",
                "what": "Beacon USB path from ls /dev/serial/by-id/ (usb-Beacon_...)",
            }
        )
    return items


def _qgl_points(spec: BuildSpec) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    bed = spec.printer.bed
    margin_x = min(50.0, bed.x * 0.2)
    margin_y = min(75.0, bed.y * 0.3)
    left, right = margin_x, bed.x - margin_x
    front, back = min(25.0, bed.y * 0.1), bed.y - margin_y
    corners = [(-60.0, -10.0), (bed.x + 60.0, bed.y + 70.0)]
    points = [(left, front), (left, back), (right, back), (right, front)]
    return corners, points


def _render_printer(
    spec: BuildSpec,
    mainboard: Mainboard,
    heater: HeaterBoard,
    carriage: Carriage,
    probe: Probe,
) -> str:
    p = spec.printer
    bed = p.bed
    park_x = bed.x / 2.0
    park_y = bed.y - 5.0
    y_at_max = p.y_homing == "max"
    y_endstop = bed.y if y_at_max else 0.0
    y_positive = "true" if y_at_max else "false"
    corners, points = _qgl_points(spec)
    tokens = ", ".join(item["token"] for item in _placeholders(heater, carriage, probe))

    lines: list[str] = [
        "# ===========================================================================",
        f"# Next Level Klipper config bundle — {spec.name}",
        f"# Generated by yudx-next {__version__} from the build spec.",
        "#",
        "# BEFORE FIRST START:",
        f"#   1. Replace the board IDs: {tokens}.",
        "#      Use ls /dev/serial/by-id/ and scripts/canbus_query.py.",
        "#   2. Set the bed thermistor type in [heater_bed] and tune the PID values.",
        "#   3. Park the tool (T-1) before Z homing, QGL or bed mesh. The Omron switch",
        "#      sits above the nozzle; a mounted hotend would hit the bed.",
        "#   4. Calibrate the dock row, probe z_offset and tool offsets before the",
        "#      first tool change (SET_DOCK_ROW, SET_DOCK, SAVE_TOOL_OFFSET).",
        "#",
        f"# Hardware: {mainboard.label}; {heater.label}; {carriage.label}; {probe.label}",
        "# ===========================================================================",
        "",
        "[mcu]",
        "serial: /dev/serial/by-id/__MAINBOARD_USB_ID__",
        "",
        "[printer]",
        f"kinematics: {p.kinematics}",
        f"max_velocity: {_num(p.max_velocity)}",
        f"max_accel: {_num(p.max_accel)}",
        "max_z_velocity: 20",
        "max_z_accel: 500",
        "square_corner_velocity: 5.0",
        "",
        "[stepper_x]",
        f"step_pin: {mainboard.x.step_pin}",
        f"dir_pin: {mainboard.x.dir_pin}",
        f"enable_pin: {mainboard.x.enable_pin}",
        "microsteps: 32",
        "rotation_distance: 40",
        f"endstop_pin: {mainboard.x.endstop_pin}",
        "position_min: 0",
        f"position_endstop: {_num(bed.x)}",
        f"position_max: {_num(bed.x)}",
        "homing_speed: 25",
        "homing_retract_dist: 5",
        "homing_positive_dir: true",
        "",
        "[stepper_y]",
        f"step_pin: {mainboard.y.step_pin}",
        f"dir_pin: {mainboard.y.dir_pin}",
        f"enable_pin: {mainboard.y.enable_pin}",
        "microsteps: 32",
        "rotation_distance: 40",
        f"endstop_pin: {mainboard.y.endstop_pin}",
        "position_min: 0",
        f"position_endstop: {_num(y_endstop)}",
        f"position_max: {_num(bed.y)}",
        "homing_speed: 25",
        "homing_retract_dist: 5",
        f"homing_positive_dir: {y_positive}",
        "",
        "[stepper_z]",
        f"step_pin: {mainboard.z[0].step_pin}",
        f"dir_pin: {mainboard.z[0].dir_pin}",
        f"enable_pin: {mainboard.z[0].enable_pin}",
        "microsteps: 32",
        "rotation_distance: 40",
        "gear_ratio: 80:16",
        "endstop_pin: probe:z_virtual_endstop",
        f"position_max: {_num(bed.z)}",
        "position_min: -5",
        "homing_speed: 8",
        "second_homing_speed: 3",
        f"homing_retract_dist: {0 if probe.homing_retract_zero else 3}",
    ]
    for index, stepper in enumerate(mainboard.z[1:], start=1):
        lines += [
            "",
            f"[stepper_z{index}]",
            f"step_pin: {stepper.step_pin}",
            f"dir_pin: {stepper.dir_pin}",
            f"enable_pin: {stepper.enable_pin}",
            "microsteps: 32",
            "rotation_distance: 40",
            "gear_ratio: 80:16",
        ]
    for name, stepper in [("stepper_x", mainboard.x), ("stepper_y", mainboard.y)] + [
        ("stepper_z" if i == 0 else f"stepper_z{i}", z) for i, z in enumerate(mainboard.z)
    ]:
        if not stepper.driver_pin:
            continue
        lines += [
            "",
            f"[tmc2209 {name}]",
            f"uart_pin: {stepper.driver_pin}",
            "interpolate: false",
            "stealthchop_threshold: 0",
            "run_current: 0.8",
            "sense_resistor: 0.110",
        ]
    lines += [
        "",
        "[heater_bed]",
        f"heater_pin: {mainboard.bed_heater_pin}",
        "sensor_type: Generic 3950    # EDIT: set the bed thermistor type",
        f"sensor_pin: {mainboard.bed_sensor_pin}",
        "max_power: 0.6",
        "min_temp: 0",
        "max_temp: 120",
        "control: pid",
        "pid_kp: 60.0",
        "pid_ki: 1.5",
        "pid_kd: 600.0",
        "",
        "[idle_timeout]",
        "timeout: 1800",
        "",
        "[respond]",
        "[pause_resume]",
        "[display_status]",
        "[exclude_object]",
        "[force_move]",
        "enable_force_move: True",
        "[virtual_sdcard]",
        "path: ~/printer_data/gcodes",
        "",
        "[quad_gantry_level]",
        "gantry_corners:",
    ]
    for x, y in corners:
        lines.append(f"   {_num(x)},{_num(y)}")
    lines.append("points:")
    for x, y in points:
        lines.append(f"   {_num(x)},{_num(y)}")
    lines += [
        "speed: 100",
        "horizontal_move_z: 10",
        "retries: 5",
        "retry_tolerance: 0.0075",
        "max_adjust: 10",
        "",
        "[homing_override]",
        "axes: xyz",
        "gcode:",
        "  # YUDX Y-first homing: home Y away from the dock row before X moves.",
        "  {% set raw = rawparams|upper %}",
        "  {% set all_axes = 'X' not in raw and 'Y' not in raw and 'Z' not in raw %}",
        "  {% if all_axes or 'Y' in raw %}",
        "    G28 Y",
        "  {% endif %}",
        "  {% if all_axes or 'X' in raw %}",
        "    G28 X",
        "  {% endif %}",
        "  {% if all_axes or 'Z' in raw %}",
        f"    G0 X{_num(bed.x / 2.0)} Y{_num(bed.y / 2.0)} F6000",
        "    G28 Z",
        "  {% endif %}",
        "",
        "[gcode_macro G32]",
        "# Home Y first, level the gantry, home Z again, then park.",
        "gcode:",
        "    G28",
        "    QUAD_GANTRY_LEVEL",
        "    G28 Z",
        f"    G0 X{_num(park_x)} Y{_num(park_y)} Z20 F6000",
        "",
        "[gcode_macro PARK]",
        "gcode:",
        "    G90",
        f"    G0 X{_num(park_x)} Y{_num(park_y)} Z20 F6000",
        "",
        "[include essential_macros.cfg]",
        "[include toolchanger/*.cfg]",
        "",
    ]
    return "\n".join(lines)


def _tool_mcu(heater: HeaterBoard, index: int) -> str:
    return heater.tools[index].mcu or heater.mcu_name


def _render_probe(probe: Probe, carriage: Carriage) -> list[str]:
    note = "# " + probe.note
    if probe.family == "omron":
        return [
            "",
            "[probe]",
            note,
            f"pin: {probe.pin_prefix}{carriage.mcu_name}:{carriage.probe}",
            f"x_offset: {_num(probe.x_offset)}",
            f"y_offset: {_num(probe.y_offset)}",
            f"z_offset: {_num(probe.z_offset)}",
            f"speed: {_num(probe.speed)}",
            f"samples: {probe.samples}",
            "samples_result: median",
            f"sample_retract_dist: {_num(probe.sample_retract_dist)}",
            f"samples_tolerance: {_num(probe.samples_tolerance)}",
            f"samples_tolerance_retries: {probe.samples_tolerance_retries}",
        ]
    if probe.family == "cartographer":
        lines = [
            "",
            f"# {probe.label}. Requires the {probe.plugin} on the Klipper host.",
            note,
            "# " + probe.setup,
            "",
            "[mcu cartographer]",
        ]
        if probe.connection == "CAN":
            lines.append("canbus_uuid: __CARTOGRAPHER_CAN_UUID__")
        else:
            lines += [
                "serial: /dev/serial/by-id/__CARTOGRAPHER_USB_ID__",
                "restart_method: command",
            ]
        lines += [
            "",
            "[cartographer]",
            "mcu: cartographer",
            f"x_offset: {_num(probe.x_offset)}",
            f"y_offset: {_num(probe.y_offset)}",
            "verbose: no",
            "# Calibrate with CARTOGRAPHER_SCAN_CALIBRATE / CARTOGRAPHER_TOUCH_CALIBRATE.",
        ]
        return lines
    if probe.family == "beacon":
        return [
            "",
            f"# {probe.label}. Requires the {probe.plugin} on the Klipper host.",
            note,
            "# " + probe.setup,
            "",
            "[beacon]",
            "serial: /dev/serial/by-id/__BEACON_USB_ID__",
            f"x_offset: {_num(probe.x_offset)}",
            f"y_offset: {_num(probe.y_offset)}",
            "trigger_distance: 2",
            "# Calibrate with BEACON_CALIBRATE; then SAVE_CONFIG.",
        ]
    raise GenerateError(f"probe family '{probe.family}' is not rendered")


def _render_config_cfg(
    spec: BuildSpec,
    mainboard: Mainboard,
    heater: HeaterBoard,
    carriage: Carriage,
    probe: Probe,
) -> str:
    p = spec.printer
    t = spec.tools
    direction = "Y+" if p.dock_side == "max_y" else "Y-"
    clearance = _num(abs(t.dock_safe_y))
    origin_x = spec.docks.x_locs[0]
    origin_y = spec.docks.y
    pitch_x = spec.docks.pitch_x
    count = t.count
    park_x = p.bed.x / 2.0
    park_y = p.bed.y - 5.0
    extruders = ", ".join("extruder" if i == 0 else f"extruder{i}" for i in range(count))
    lines: list[str] = [
        "# ===========================================================================",
        f"# YUDX 8-tool changer — shared configuration ({spec.name})",
        "# Generated by yudx-next. Replace the board ID placeholders after flashing.",
        "#",
        f"# Heater board: {heater.label}.",
        f"# Carriage: {carriage.label} on [mcu {carriage.mcu_name}].",
        f"# Heater budget: {heater.heater_budget}.",
        "# ===========================================================================",
        "",
        "[mcu]",
        "serial: /dev/serial/by-id/__MAINBOARD_USB_ID__",
    ]
    for mcu in heater.mcus:
        lines += [
            "",
            f"[mcu {mcu.name}]",
            f"serial: /dev/serial/by-id/{mcu.placeholder}",
        ]
    lines += [
        "",
        f"[mcu {carriage.mcu_name}]",
    ]
    if carriage.needs_can_uuid:
        lines.append("canbus_uuid: __TOOLHEAD_CAN_UUID__")
    else:
        lines.append("serial: /dev/serial/by-id/__TOOLHEAD_USB_ID__")
    lines += [
        "",
        "[save_variables]",
        "filename: ~/printer_data/config/variables.cfg",
        "",
        "# ---------------------------------------------------------------------",
        "#  Shared toolchanger settings",
        "# ---------------------------------------------------------------------",
        "[gcode_macro _TOOLHEAD_CFG]",
        f"variable_tool_count:              {count}",
        "variable_cmd_before_docking:      ''",
        "variable_cmd_after_docking:       '_APPLY_TOOL_SETTINGS'",
        "variable_dock_mount:              'frame_front_top'",
        "variable_dock_position_z:         None",
        f"variable_dock_origin:             {{'x': {_num(origin_x)}, 'y': {_num(origin_y)}}}",
        f"variable_dock_pitch:              {{'x': {_num(pitch_x)}, 'y': 0.0}}",
        f"variable_dock_direction:          '{direction}'",
        f"variable_dock_clearance:          {clearance}",
        "variable_push_distance:           1",
        "variable_extruder_open_dist:      5",
        "variable_extruder_close_dist:     6",
        "variable_docking_speed:           60",
        "variable_travel_speed:            120",
        "variable_extruder_speed:          30",
        "variable_z_hop_before_travel:     True",
        "variable_z_hop_dist:              5",
        "variable_retract_before_travel:   True",
        "variable_retract_dist:            1",
        "variable_wipe_on_pickup:          True",
        "variable_idle_temp:               170",
        "variable_has_hall_sensor:         False",
        f"variable_led_layout:              '{heater.led_layout}'",
        f"variable_led_white:               {'True' if heater.led_white else 'False'}",
        "variable_hotend_fan_on_temp:      50",
        "variable_hotend_fan_off_temp:     45",
        "variable_hotend_fan_poll:         2",
        f"variable_park_x:                  {_num(park_x)}",
        f"variable_park_y:                  {_num(park_y)}",
        "variable_park_z:                  20",
        "gcode:",
        "",
        "# ---------------------------------------------------------------------",
        f"#  Moving-toolhead loads ({carriage.label})",
        "# ---------------------------------------------------------------------",
        "[fan]",
        f"pin: {carriage.mcu_name}:{carriage.part_fan}",
        "",
        "[fan_generic hotend_fan]",
        f"pin: {carriage.mcu_name}:{carriage.hotend_fan}",
        "max_power: 1.0",
        "shutdown_speed: 0.0",
        "kick_start_time: 0.10",
        "off_below: 0.1",
        "",
        "# Watcher: spin hotend_fan while the mounted tool's heater is hot.",
        "[delayed_gcode _TCH_HOTEND_FAN_TICK]",
        "initial_duration: 1",
        "gcode:",
        "  {% set cfg = printer['gcode_macro _TOOLHEAD_CFG'] %}",
        "  {% set t = printer.save_variables.variables.current_tool_id|default(-1)|int %}",
        '  {% set name = "extruder" if t == 0 else "extruder" ~ t %}',
        "  {% set temp = printer[name].temperature if t >= 0 else 0.0 %}",
        "  {% if temp > cfg.hotend_fan_on_temp|float %}",
        "    SET_FAN_SPEED FAN=hotend_fan SPEED=1.0",
        "  {% elif temp < cfg.hotend_fan_off_temp|float %}",
        "    SET_FAN_SPEED FAN=hotend_fan SPEED=0.0",
        "  {% endif %}",
        "  UPDATE_DELAYED_GCODE ID=_TCH_HOTEND_FAN_TICK DURATION={ cfg.hotend_fan_poll|float }",
    ]
    if heater.controller_fan_pin:
        fan_mcu = heater.controller_fan_mcu or heater.mcu_name
        lines += [
            "",
            f"[controller_fan {heater.mcu_name.lower()}_fan]",
            f"pin: {fan_mcu}:{heater.controller_fan_pin}",
            f"heater: {extruders}",
            "max_power: 1.0",
            "shutdown_speed: 0.0",
            "kick_start_time: 0.10",
            "off_below: 0.1",
        ]
    lines += _render_probe(probe, carriage)
    for led in heater.leds:
        lines += [
            "",
            f"[neopixel {led.name}]",
            f"pin: {led.mcu}:{led.pin}",
            f"chain_count: {led.chain_count}",
            f"color_order: {led.color_order}",
            "initial_RED: 0",
            "initial_GREEN: 0",
            "initial_BLUE: 0",
        ]
        if heater.led_white:
            lines.append("initial_WHITE: 0")
    for index in range(count):
        name = "extruder" if index == 0 else f"extruder{index}"
        lines += [
            "",
            f"[verify_heater {name}]",
            "check_gain_time: 20",
            "hysteresis: 10",
            "heating_gain: 1",
        ]
    lines.append("")
    return "\n".join(lines)


def _render_tool(
    spec: BuildSpec,
    index: int,
    heater: HeaterBoard,
    carriage: Carriage,
    max_cross: float | None,
) -> str:
    pins = heater.tools[index]
    mcu = _tool_mcu(heater, index)
    t = spec.tools
    name = "extruder" if index == 0 else f"extruder{index}"
    dock_x = spec.docks.x_locs[index]
    dock_y = spec.docks.y
    cross_line = (
        f"max_extrude_cross_section: {_num(max_cross)}\n" if max_cross is not None else ""
    )
    header = (
        f"# T{index} — {heater.label}: heater {pins.heater} / thermistor {pins.sensor} / dock fan {pins.fan}\n"
        f"# Mounted on the {carriage.label} carriage. Calibrate the dock, nozzle\n"
        f"# offsets and PID values before use.\n"
    )
    lines: list[str] = [
        header.rstrip("\n"),
        "",
        f"[gcode_macro _VARS_T{index}]",
        f"variable_dock_position:       {{'x': {_num(dock_x)}, 'y': {_num(dock_y)}}}",
        "variable_dock_set:            False",
        "variable_nozzle_offset_x:     0.0",
        "variable_nozzle_offset_y:     0.0",
        "variable_nozzle_offset_z:     0.0",
        "variable_has_hall_sensor:     False",
        "variable_wipe_x:              0.0",
        "variable_wipe_y:              0.0",
        "variable_wipe_dir:            'Y-'",
        "variable_wipe_set:            False",
        "variable_standby_temp:        0.0",
        "variable_led_r:               0.2",
        "variable_led_g:               0.8",
        "variable_led_b:               0.2",
        "variable_led_w:               0.0",
        "gcode:",
        "",
        f"[{name}]",
    ]
    if index == 0:
        lines += [
            "# The ONE shared YUDX extruder stepper. T1..T7 have no step pins and",
            "# borrow it via SYNC_EXTRUDER_MOTION in 01_core.cfg.",
            f"step_pin: {carriage.mcu_name}:{carriage.e_step}",
            f"dir_pin: !{carriage.mcu_name}:{carriage.e_dir}",
            f"enable_pin: !{carriage.mcu_name}:{carriage.e_enable}",
            "rotation_distance: 10.0",
            "gear_ratio: 46:10, 21:24",
            "microsteps: 32",
        ]
    else:
        lines.append("# No step pins — this extruder borrows the shared toolhead stepper.")
    lines += [
        f"nozzle_diameter: {_num(t.nozzle_diameter)}",
        f"filament_diameter: {_num(t.filament_diameter)}",
    ]
    if cross_line:
        lines.append(cross_line.rstrip("\n"))
    lines += [
        "max_extrude_only_distance: 101.0",
        f"heater_pin: {mcu}:{pins.heater}",
        f"sensor_pin: {mcu}:{pins.sensor}",
        "sensor_type: Generic 3950",
        "min_temp: 0.0",
        f"max_temp: {_num(t.max_temp)}",
        "max_power: 1.0",
        f"min_extrude_temp: {_num(t.min_extrude_temp)}",
        "control: pid",
        "pid_kp: 25.0",
        "pid_ki: 7.0",
        "pid_kd: 25.0",
    ]
    if index == 0:
        lines += [
            "",
            "# TMC2209 (UART) on the Tool-Lite: enable after you verify the pin and current.",
            "# [tmc2209 extruder]",
            f"# uart_pin: {carriage.mcu_name}:{carriage.e_uart}",
            "# run_current: 0.5",
            "# hold_current: 0.25",
            "# stealthchop_threshold: 0",
        ]
    lines += [
        "",
        f"[heater_fan dock_fan_t{index}]",
        f"pin: {mcu}:{pins.fan}",
        f"heater: {name}",
        "heater_temp: 50.0",
        "max_power: 1.0",
        "shutdown_speed: 0.0",
        "kick_start_time: 0.10",
        "off_below: 0.1",
        "",
        f"[gcode_macro T{index}]",
        "variable_spool_id: None",
        "variable_color: ''",
        "gcode:",
        f"  CHANGE_TOOL TOOL={index}",
        f"  {{% if printer['gcode_macro T{index}'].spool_id is not none %}}",
        f"    SET_ACTIVE_SPOOL ID={{printer['gcode_macro T{index}'].spool_id}}",
        "  {% endif %}",
        "",
    ]
    return "\n".join(lines)


def _render_essential_macros(spec: BuildSpec, probe: Probe) -> str:
    bed = spec.printer.bed
    mesh_min_x = 10.0 + max(0.0, probe.x_offset)
    mesh_min_y = 10.0 + max(0.0, probe.y_offset)
    mesh_max_x = bed.x - 10.0 - max(0.0, probe.x_offset)
    mesh_max_y = bed.y - 10.0 - max(0.0, probe.y_offset)
    lines = [
        "# ===== Essential machine settings and calibration starters =====",
        f"# Generated by yudx-next {__version__} for {spec.name}.",
        "# printer.cfg includes this file. START_PRINT and END_PRINT live in",
        "# toolchanger/03_print.cfg; toolchanger/08_compat.cfg aliases them to",
        "# PRINT_START and PRINT_END.",
        "",
        "[bed_mesh]",
        f"mesh_min: {_num(mesh_min_x)},{_num(mesh_min_y)}",
        f"mesh_max: {_num(mesh_max_x)},{_num(mesh_max_y)}",
        "probe_count: 6,6",
        "algorithm: bicubic",
        "speed: 200",
        "horizontal_move_z: 5",
        "",
        "# Add [input_shaper] settings after measuring resonances:",
        "# [input_shaper]",
        "# shaper_type: mzi",
        "# shaper_freq: 43.0",
        "# shaper_damping_ratio: 0.1",
        "",
    ]
    return "\n".join(lines)


def _manifest(
    spec: BuildSpec,
    files: dict[str, str],
    mainboard: Mainboard,
    heater: HeaterBoard,
    carriage: Carriage,
    probe: Probe,
) -> dict[str, Any]:
    findings = validate(spec)
    hashes = {
        name: hashlib.sha256(content.encode("utf-8")).hexdigest()
        for name, content in sorted(files.items())
    }
    return {
        "schema": 1,
        "name": spec.name,
        "generator": f"yudx-next {__version__}",
        "status": "ready-with-warnings" if findings else "ready",
        "hardware": {
            "mainboard": {
                "id": spec.boards.mainboard,
                "label": mainboard.label,
                "can": mainboard.can,
                "can_note": mainboard.can_note,
                "firmware": [firmware_to_dict(item) for item in mainboard.firmware],
            },
            "heater_board": {
                "id": spec.boards.heater_board,
                "label": heater.label,
                "mcus": [
                    {"name": mcu.name, "placeholder": mcu.placeholder, "bus": mcu.bus}
                    for mcu in heater.mcus
                ],
                "firmware": [firmware_to_dict(item) for item in heater.firmware],
            },
            "carriage": {
                "id": spec.boards.carriage,
                "label": carriage.label,
                "interfaces": list(carriage.interfaces),
                "firmware": [firmware_to_dict(item) for item in carriage.firmware],
            },
            "probe": {
                "id": probe.id,
                "label": probe.label,
                "connection": probe.connection,
                "mcu": probe.mcu,
                "plugin": probe.plugin,
                "setup": probe.setup,
                "firmware_update": probe.firmware_update,
            },
        },
        "spec": spec.to_dict(),
        "files": hashes,
        "placeholders": _placeholders(heater, carriage, probe),
        "findings": [item.to_dict() for item in findings],
        "computed": build_plan(spec)["computed"],
        "provenance": {
            "wiring_bom": (
                "WIRING_AND_BOM.md rendered from the spec and the hardware catalog; "
                "wiring and power figures follow CNCTrix/yudx-klipper R264"
            ),
            "runtime_macros": "toolchanger/01..08 ported from CNCTrix/yudx-klipper (GPL-3.0-or-later)",
            "hardware_data": (
                "CNCTrix/yudx-klipper machines data, CNCTrix/yudx-klipper-config-gen "
                "board catalog, and vendor documentation for probe versions"
            ),
        },
    }


# Text for the four-board Micro 4 copy, matching CNCTrix/yudx-klipper R264:
# two boards (four heaters) ramp together under a 360 W / 15 A supply, not the
# Hydra's 120 W shared fuse.
MICRO4_COPY: dict[str, tuple[tuple[str, str], ...]] = {
    "02_setup.cfg": (
        (
            r"(?s)# The eight heater outputs share 120 W \(5 A at 24 V\); max_power is per heater.*?"
            r"# the first ramp may still start under hard_watts \(115 W, below the fuse\)\.",
            "# Each Micro 4 board has its own fuse and two heaters; max_power is per heater\n"
            "# and cannot enforce a shared budget. The generated copy lets two boards\n"
            "# (four heaters) ramp together: max_ramping 4, max_watts 200 W, hard_watts\n"
            "# 220 W. This estimates live draw from each heater's PWM, counts heaters\n"
            "# ramping (target > 0, temperature below target - 5), and starts a queued\n"
            "# tool only while both the ramp cap (max_ramping) and the watt budget allow\n"
            "# it. A ramp is charged only for what it adds; standby draw is already counted.",
        ),
        (
            r"(?m)^variable_max_ramping:.*$",
            "variable_max_ramping: 4         # two boards (four heaters) ramp together",
        ),
        (
            r"(?m)^variable_max_watts:.*$",
            "variable_max_watts: 200         # 200 W heater budget (4 x 48 W = 192 W)",
        ),
        (
            r"(?m)^variable_hard_watts:.*$",
            "variable_hard_watts: 220        # ceiling for the first ramp when holds leave no room under max_watts",
        ),
        (
            r"W budget \(~120 W fuse limit\)",
            "W budget (two boards at a time, 7.5 A or 10 A fuse per board)",
        ),
    ),
    "03_print.cfg": (
        (
            r"Hydra's 120 W heater budget",
            "Micro 4 copy's 200 W heater budget (two boards at a time)",
        ),
        (
            r"(?s)  # Heat the initial tool through the scheduler\. A direct\n"
            r"  # SET_HEATER_TEMPERATURE here would ramp a third heater alongside the two\n"
            r"  # the scheduler allows \(3 x 48 W = 144 W against a ~120 W budget\)\. Queue\n"
            r"  # the next tool first, then the initial one with PRIORITY so it lands at\n"
            r"  # the front and starts on the first tick; TEMPERATURE_WAIT below blocks\n"
            r"  # until it is actually hot\.",
            "  # Heat the initial tool through the scheduler so it follows the copy's\n"
            "  # budget and preheat order. Queue the next tool first, then the initial one\n"
            "  # with PRIORITY so it lands at the front and starts on the first tick;\n"
            "  # TEMPERATURE_WAIT below blocks until it is actually hot.",
        ),
        (
            r"check the 120 W budget",
            "check the 200 W heater budget and PSU capacity",
        ),
    ),
    "07_recovery.cfg": (
        (
            r"Restore the other targets through the scheduler, inside the 120 W limit\.",
            "Restore the other targets through the scheduler, within the Micro 4 copy's heater budget.",
        ),
    ),
}


def _apply_scheduler(content: str, heater: HeaterBoard) -> str:
    for variable, value in heater.scheduler:
        content = re.sub(
            rf"(?m)^variable_{re.escape(variable)}:.*$",
            f"variable_{variable}: {value}",
            content,
        )
    return content


def _apply_heater_copy(content: str, name: str, heater: HeaterBoard) -> str:
    """Rewrite the macro text for the selected heater board layout."""
    if heater.id != "mellow_micro4_x4":
        return content
    for pattern, replacement in MICRO4_COPY.get(name, ()):
        content = re.sub(pattern, replacement, content)
    return content


def generate_bundle(spec: BuildSpec) -> dict[str, str]:
    """Return every bundle file as ``{relative path: content}``."""
    mainboard, heater, carriage, probe = _require_supported(spec)
    max_cross = (
        spec.tools.max_extrude_cross_section
        if spec.tools.max_extrude_cross_section is not None
        else None
    )
    if max_cross is None:
        # Validation only passes a None value when Klipper's default is enough.
        max_cross = None
    files: dict[str, str] = {
        "printer.cfg": _render_printer(spec, mainboard, heater, carriage, probe),
        "essential_macros.cfg": _render_essential_macros(spec, probe),
        "toolchanger/00_config.cfg": _render_config_cfg(
            spec, mainboard, heater, carriage, probe
        ),
        "WIRING_AND_BOM.md": render_wiring_bom(spec),
    }
    for index in range(spec.tools.count):
        files[f"toolchanger/tool_{index}.cfg"] = _render_tool(
            spec, index, heater, carriage, max_cross
        )
    for name in SHARED_MACROS:
        path = TEMPLATE_DIR / name
        if not path.is_file():
            raise GenerateError(f"missing macro template: {path}")
        content = path.read_text(encoding="utf-8")
        if name == "02_setup.cfg" and heater.scheduler:
            content = _apply_scheduler(content, heater)
        content = _apply_heater_copy(content, name, heater)
        files[f"toolchanger/{name}"] = content

    manifest = _manifest(spec, files, mainboard, heater, carriage, probe)
    files["manifest.json"] = json.dumps(manifest, indent=2) + "\n"
    return files


def write_bundle(spec: BuildSpec, output_dir: str) -> tuple[list[str], dict[str, Any]]:
    """Write the bundle to ``output_dir`` and return file paths and manifest."""
    files = generate_bundle(spec)
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    paths: list[str] = []
    for name in sorted(files):
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(files[name], encoding="utf-8", newline="\n")
        paths.append(str(path))
    manifest = json.loads(files["manifest.json"])
    return paths, manifest
