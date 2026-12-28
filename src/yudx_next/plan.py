"""Build plan artifacts generated from a validated build specification."""

from __future__ import annotations

import json
from typing import Any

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
