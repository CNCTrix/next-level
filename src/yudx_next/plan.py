"""Build plan artifacts generated from a validated build specification."""

from __future__ import annotations

import json
from typing import Any

from .catalog import HEATER_BOARDS, MAINBOARDS, PROBES, resolve_probe
from .rules import (
    Finding,
    effective_max_cross_section,
    filament_area,
    has_errors,
    klipper_default_max_cross_section,
    validate,
    yudx_retract_cross_sections,
)
from .spec import BuildSpec


def build_plan(spec: BuildSpec) -> dict[str, Any]:
    findings = validate(spec)
    required, short_move = yudx_retract_cross_sections(spec)
    return {
        "schema": 1,
        "name": spec.name,
        "status": "blocked" if has_errors(findings) else "ready",
        "spec": spec.to_dict(),
        "computed": {
            "filament_area_mm2": round(filament_area(spec.tools.filament_diameter), 6),
            "yudx_short_move_mm": round(short_move, 6),
            "required_max_extrude_cross_section_mm2": round(required, 6),
            "klipper_default_max_extrude_cross_section_mm2": round(
                klipper_default_max_cross_section(spec.tools.nozzle_diameter), 6
            ),
            "effective_max_extrude_cross_section_mm2": round(
                effective_max_cross_section(spec), 6
            ),
        },
        "findings": [item.to_dict() for item in findings],
    }


def _finding_lines(findings: list[Finding]) -> list[str]:
    if not findings:
        return ["- No errors or warnings."]
    lines: list[str] = []
    for item in findings:
        lines.append(f"- **{item.severity.upper()}** `{item.code}`: {item.message}")
    return lines


def _hardware_lines(spec: BuildSpec) -> list[str]:
    lines = ["## Hardware and firmware (flashing)", ""]
    board = MAINBOARDS.get(spec.boards.mainboard)
    if board is None:
        lines.append(f"- Mainboard: `{spec.boards.mainboard}` (not in the catalog)")
    else:
        can = "yes" if board.can is True else "no" if board.can is False else "unknown (verify)"
        lines.append(f"- Mainboard: {board.label} (`{board.id}`), native CAN: {can}")
        if board.can_note:
            lines.append(f"  - CAN note: {board.can_note}")
        for item in board.firmware:
            lines.append(
                f"  - Firmware: {item.label}; interface {item.interface}; flash: {item.flash}"
            )
    heater = HEATER_BOARDS.get(spec.boards.heater_board)
    if heater is None:
        lines.append(f"- Heater board: `{spec.boards.heater_board}` (not in the catalog)")
    else:
        lines.append(f"- Heater board: {heater.label} (`{heater.id}`)")
        for item in heater.firmware:
            lines.append(
                f"  - Firmware: {item.label}; interface {item.interface}; flash: {item.flash}"
            )
    from .catalog import CARRIAGES

    carriage = CARRIAGES.get(spec.boards.carriage)
    if carriage is None:
        lines.append(f"- Carriage: `{spec.boards.carriage}` (not in the catalog)")
    else:
        lines.append(
            f"- Carriage: {carriage.label} (`{carriage.id}`), interfaces: "
            f"{', '.join(carriage.interfaces)}"
        )
        for item in carriage.firmware:
            lines.append(
                f"  - Firmware: {item.label}; interface {item.interface}; flash: {item.flash}"
            )
    probe = resolve_probe(spec.probe.type)
    if probe is None:
        lines.append(
            f"- Probe: `{spec.probe.type}` (not in the catalog: {sorted(PROBES)})"
        )
    else:
        lines.append(
            f"- Probe: {probe.label} (`{probe.id}`), connection: {probe.connection}"
        )
        if probe.plugin:
            lines.append(f"  - Host plugin: {probe.plugin}")
        if probe.firmware_update:
            lines.append(f"  - Probe firmware: {probe.firmware_update}")
        if not probe.supported:
            lines.append(f"  - Not supported: {probe.reason}")
    lines.append("")
    return lines


def render_build_sheet(spec: BuildSpec) -> str:
    findings = validate(spec)
    plan = build_plan(spec)
    computed = plan["computed"]
    tools = ", ".join(f"T{index}" for index in range(spec.tools.count))
    lines = [
        f"# Build sheet — {spec.name}",
        "",
        f"Status: **{plan['status']}**",
        "",
        "## Machine",
        "",
        f"- Printer family: `{spec.printer.family}` ({spec.printer.kinematics})",
        f"- Bed: {spec.printer.bed.x:g} x {spec.printer.bed.y:g} x {spec.printer.bed.z:g} mm",
        f"- Mainboard: `{spec.boards.mainboard}`",
        f"- Heater board: `{spec.boards.heater_board}`",
        f"- Carriage: `{spec.boards.carriage}`",
        f"- Probe: `{spec.probe.type}`",
        f"- Runtime: `{spec.runtime}`",
        "",
        *_hardware_lines(spec),
        "## Toolchanger",
        "",
        f"- Tools: {spec.tools.count} ({tools})",
        f"- Nozzle: {spec.tools.nozzle_diameter:g} mm, filament: {spec.tools.filament_diameter:g} mm",
        f"- Docks: Y={spec.docks.y:g}, X={', '.join(f'{x:g}' for x in spec.docks.x_locs)}",
        f"- Dock side: {spec.printer.dock_side}; Y homes at {spec.printer.y_homing}",
        f"- Homing: {spec.printer.homing}",
        f"- Gear retract during dock: {spec.tools.retract_during_dock:g} mm",
        "",
        "## Extrusion limit check",
        "",
        f"- Filament area: {computed['filament_area_mm2']:.3f} mm^2",
        f"- Short YUDX approach move: {computed['yudx_short_move_mm']:.3f} mm",
        f"- Required max_extrude_cross_section: "
        f"{computed['required_max_extrude_cross_section_mm2']:.3f} mm^2",
        f"- Klipper default: {computed['klipper_default_max_extrude_cross_section_mm2']:.3f} mm^2",
        f"- Effective setting: {computed['effective_max_extrude_cross_section_mm2']:.3f} mm^2",
        "",
        "## Checks",
        "",
        *_finding_lines(findings),
        "",
    ]
    return "\n".join(lines)


def write_plan(spec: BuildSpec, output_dir: str) -> tuple[str, str]:
    from pathlib import Path

    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    plan_path = target / "build-plan.json"
    sheet_path = target / "BUILD_SHEET.md"
    plan_path.write_text(json.dumps(build_plan(spec), indent=2) + "\n", encoding="utf-8")
    sheet_path.write_text(render_build_sheet(spec), encoding="utf-8")
    return str(plan_path), str(sheet_path)
