"""Safety and compatibility rules for a YUDX build specification.

Each rule returns Findings. An error blocks the build plan; a warning asks the
builder to check something before wiring or printing.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Literal

from .catalog import PROBES, resolve_probe
from .spec import BuildSpec

Severity = Literal["error", "warning"]


@dataclass(frozen=True)
class Finding:
    severity: Severity
    code: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


FILAMENT_AREA_MM2 = math.pi * (1.75 / 2.0) ** 2
BBOX_YUDX_MAX_RETRACT_MM = 12.0
DOCK_SIDES = {"min_y", "max_y"}
Y_HOMING_SIDES = {"min", "max"}
HOMING_MODES = {"y_first"}
RUNTIMES = {"next", "yudx_klipper", "bbox"}


def filament_area(filament_diameter: float) -> float:
    return math.pi * (filament_diameter / 2.0) ** 2


def klipper_default_max_cross_section(nozzle_diameter: float) -> float:
    """Klipper's default max_extrude_cross_section (Klipper 9ef7a5b01)."""
    return 4.0 * nozzle_diameter ** 2


def effective_max_cross_section(spec: BuildSpec) -> float:
    value = spec.tools.max_extrude_cross_section
    if value is not None:
        return value
    return klipper_default_max_cross_section(spec.tools.nozzle_diameter)


def yudx_retract_cross_sections(spec: BuildSpec) -> tuple[float, float]:
    """Required max_extrude_cross_section for the two BBox YUDX E-moves.

    BBox moves E during XY travel on the short approach move (safe_y to dodge_y)
    and again on the exit move (dock_y to safe_y). The short move is usually the
    tighter limit. Values are mm^2 of filament per mm of travel.
    """
    t = spec.tools
    area = filament_area(t.filament_diameter)
    short_move = abs(t.dock_dodge_y - t.dock_safe_y)
    long_move = abs(t.dock_safe_y)
    required = 0.0
    if short_move > 0:
        required = max(required, t.retract_during_dock * area / short_move)
    if long_move > 0:
        required = max(required, t.retract_during_dock * area / long_move)
    return required, short_move


def validate(spec: BuildSpec) -> list[Finding]:
    findings: list[Finding] = []
    p = spec.printer
    t = spec.tools
    d = spec.docks

    def error(code: str, message: str) -> None:
        findings.append(Finding("error", code, message))

    def warning(code: str, message: str) -> None:
        findings.append(Finding("warning", code, message))

    if spec.runtime not in RUNTIMES:
        error("runtime.unknown", f"runtime '{spec.runtime}' is not one of {sorted(RUNTIMES)}")
    if p.dock_side not in DOCK_SIDES:
        error("docks.side", f"dock_side must be one of {sorted(DOCK_SIDES)}")
    if p.y_homing not in Y_HOMING_SIDES:
        error("homing.y_direction", f"y_homing must be one of {sorted(Y_HOMING_SIDES)}")
    if p.homing not in HOMING_MODES:
        error("homing.order", "YUDX needs Y to home before X; set printer.homing to 'y_first'")
    probe = resolve_probe(spec.probe.type)
    if probe is None:
        error("probe.type", f"probe '{spec.probe.type}' is not one of {sorted(PROBES)}")
    elif not probe.supported:
        error("probe.type", f"probe '{spec.probe.type}' is not supported: {probe.reason}")

    # G28 homes X first unless an override changes it; any tool in a dock row can be hit.
    if p.dock_side == "max_y" and p.y_homing == "max":
        error("homing.toward_docks", "Y homes toward the max_y docks; home Y at min instead")
    if p.dock_side == "min_y" and p.y_homing == "min":
        error("homing.toward_docks", "Y homes toward the min_y docks; home Y at max instead")

    if t.filament_diameter < t.nozzle_diameter:
        error("tools.filament", "filament_diameter must be at least nozzle_diameter")

    count = t.count
    if len(d.x_locs) != count:
        error("docks.count", f"{len(d.x_locs)} dock positions for {count} tools; give one per tool")

    # Docks and the entrance in front of them must sit inside the Y travel.
    for index, x in enumerate(d.x_locs):
        if not (0 < x < p.bed.x):
            error("docks.x_outside", f"dock T{index} X={x:g} is outside the bed 0..{p.bed.x:g}")
        if not (0 < d.y < p.bed.y):
            error("docks.y_outside", f"dock row Y={d.y:g} is outside the bed 0..{p.bed.y:g}")
    entrance_y = d.y + t.dock_safe_y
    if not (0 <= entrance_y <= p.bed.y):
        error(
            "docks.entrance_outside",
            f"dock entrance Y={entrance_y:g} (dock_y + dock_safe_y) is outside 0..{p.bed.y:g}",
        )

    if p.dock_side == "max_y":
        if t.dock_safe_y >= 0:
            error("docks.safe_y", "for max_y docks dock_safe_y must be negative")
        if not (t.dock_safe_y < t.dock_dodge_y < 0):
            error("docks.dodge_y", "for max_y docks dock_dodge_y must sit between dock_safe_y and 0")
    elif p.dock_side == "min_y":
        if t.dock_safe_y <= 0:
            error("docks.safe_y", "for min_y docks dock_safe_y must be positive")
        if not (0 < t.dock_dodge_y < t.dock_safe_y):
            error("docks.dodge_y", "for min_y docks dock_dodge_y must sit between 0 and dock_safe_y")

    if t.retract_during_dock < 0:
        error("tools.retract", "retract_during_dock must be 0 or higher")
    elif t.retract_during_dock > BBOX_YUDX_MAX_RETRACT_MM:
        error(
            "tools.retract_max",
            f"retract_during_dock {t.retract_during_dock:g} exceeds BBox YUDX maximum "
            f"{BBOX_YUDX_MAX_RETRACT_MM:g} mm",
        )
    if t.min_extrude_temp != 0:
        error(
            "tools.min_extrude_temp",
            "min_extrude_temp must be 0 so the YUDX latch E-moves work with cold hotends",
        )

    required, short_move = yudx_retract_cross_sections(spec)
    actual = effective_max_cross_section(spec)
    if required > 0 and actual + 1e-9 < required:
        source = (
            "configured" if t.max_extrude_cross_section is not None else "Klipper default"
        )
        error(
            "tools.max_extrude_cross_section",
            f"max_extrude_cross_section is {actual:.3f} mm^2 ({source}) but the YUDX retract "
            f"of {t.retract_during_dock:g} mm over {short_move:g} mm needs {required:.3f} mm^2; "
            f"raise max_extrude_cross_section to at least {required:.3f} and inherit it to every tool",
        )

    if spec.runtime == "bbox" and t.count != 8:
        warning(
            "bbox.tool_count",
            "BBox-Launchpad has no fixed tool count, but this project documents eight YUDX tools",
        )

    return findings


def has_errors(findings: list[Finding]) -> bool:
    return any(item.severity == "error" for item in findings)
