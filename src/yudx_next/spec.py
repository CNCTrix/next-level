"""Typed build specification for a YUDX toolchanger machine.

A build spec is the single source of truth for one machine: its geometry,
boards, eight tools, docks and probe. JSON is used so the file works in the
CLI, the web wizard and tests without extra dependencies.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class SpecError(ValueError):
    """The build specification is missing data or has a wrong type."""


def _number(data: dict[str, Any], key: str, where: str, default: float | None = None) -> float:
    value = data.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SpecError(f"{where}.{key} must be a number")
    return float(value)


def _positive(value: float, label: str) -> float:
    if value <= 0:
        raise SpecError(f"{label} must be greater than 0")
    return value


def _string(data: dict[str, Any], key: str, where: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise SpecError(f"{where}.{key} must be a non-empty string")
    return value.strip()


def _mapping(data: dict[str, Any], key: str, where: str) -> dict[str, Any]:
    value = data.get(key)
    if not isinstance(value, dict):
        raise SpecError(f"{where}.{key} must be an object")
    return value


@dataclass(frozen=True)
class Bed:
    x: float
    y: float
    z: float


@dataclass(frozen=True)
class Printer:
    family: str
    kinematics: str
    bed: Bed
    max_velocity: float
    max_accel: float
    dock_side: str
    y_homing: str
    homing: str


@dataclass(frozen=True)
class Boards:
    mainboard: str
    heater_board: str
    carriage: str


@dataclass(frozen=True)
class Tools:
    count: int
    nozzle_diameter: float
    filament_diameter: float
    max_extrude_cross_section: float | None
    max_temp: float
    min_extrude_temp: float
    retract_during_dock: float
    dock_safe_y: float
    dock_dodge_y: float


@dataclass(frozen=True)
class Docks:
    x_locs: tuple[float, ...]
    y: float
    pitch_x: float


@dataclass(frozen=True)
class Probe:
    type: str


@dataclass(frozen=True)
class BuildSpec:
    schema: int
    name: str
    printer: Printer
    boards: Boards
    tools: Tools
    docks: Docks
    probe: Probe
    runtime: str
    notes: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "name": self.name,
            "printer": {
                "family": self.printer.family,
                "kinematics": self.printer.kinematics,
                "bed": {
                    "x": self.printer.bed.x,
                    "y": self.printer.bed.y,
                    "z": self.printer.bed.z,
                },
                "max_velocity": self.printer.max_velocity,
                "max_accel": self.printer.max_accel,
                "dock_side": self.printer.dock_side,
                "y_homing": self.printer.y_homing,
                "homing": self.printer.homing,
            },
            "boards": {
                "mainboard": self.boards.mainboard,
                "heater_board": self.boards.heater_board,
                "carriage": self.boards.carriage,
            },
            "tools": {
                "count": self.tools.count,
                "nozzle_diameter": self.tools.nozzle_diameter,
                "filament_diameter": self.tools.filament_diameter,
                "max_extrude_cross_section": self.tools.max_extrude_cross_section,
                "max_temp": self.tools.max_temp,
                "min_extrude_temp": self.tools.min_extrude_temp,
                "retract_during_dock": self.tools.retract_during_dock,
                "dock_safe_y": self.tools.dock_safe_y,
                "dock_dodge_y": self.tools.dock_dodge_y,
            },
            "docks": {
                "x_locs": list(self.docks.x_locs),
                "y": self.docks.y,
                "pitch_x": self.docks.pitch_x,
            },
            "probe": {"type": self.probe.type},
            "runtime": self.runtime,
            "notes": self.notes,
        }


def spec_from_dict(data: dict[str, Any]) -> BuildSpec:
    if not isinstance(data, dict):
        raise SpecError("build spec must be a JSON object")
    schema = data.get("schema")
    if schema != 1:
        raise SpecError("schema must be 1")
    name = _string(data, "name", "spec")

    p = _mapping(data, "printer", "spec")
    bed_raw = _mapping(p, "bed", "printer")
    bed = Bed(
        x=_positive(_number(bed_raw, "x", "printer.bed"), "printer.bed.x"),
        y=_positive(_number(bed_raw, "y", "printer.bed"), "printer.bed.y"),
        z=_positive(_number(bed_raw, "z", "printer.bed"), "printer.bed.z"),
    )
    printer = Printer(
        family=_string(p, "family", "printer"),
        kinematics=_string(p, "kinematics", "printer"),
        bed=bed,
        max_velocity=_positive(_number(p, "max_velocity", "printer"), "printer.max_velocity"),
        max_accel=_positive(_number(p, "max_accel", "printer"), "printer.max_accel"),
        dock_side=_string(p, "dock_side", "printer"),
        y_homing=_string(p, "y_homing", "printer"),
        homing=_string(p, "homing", "printer"),
    )

    b = _mapping(data, "boards", "spec")
    boards = Boards(
        mainboard=_string(b, "mainboard", "boards"),
        heater_board=_string(b, "heater_board", "boards"),
        carriage=_string(b, "carriage", "boards"),
    )

    t = _mapping(data, "tools", "spec")
    count = t.get("count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise SpecError("tools.count must be a positive integer")
    raw_cross = t.get("max_extrude_cross_section")
    if raw_cross is None:
        max_cross = None
    elif isinstance(raw_cross, bool) or not isinstance(raw_cross, (int, float)):
        raise SpecError("tools.max_extrude_cross_section must be a number")
    else:
        max_cross = float(raw_cross)
    nozzle = _positive(_number(t, "nozzle_diameter", "tools"), "tools.nozzle_diameter")
    filament = _positive(_number(t, "filament_diameter", "tools"), "tools.filament_diameter")
    tools = Tools(
        count=count,
        nozzle_diameter=nozzle,
        filament_diameter=filament,
        max_extrude_cross_section=max_cross,
        max_temp=_positive(_number(t, "max_temp", "tools"), "tools.max_temp"),
        min_extrude_temp=_number(t, "min_extrude_temp", "tools"),
        retract_during_dock=_number(t, "retract_during_dock", "tools"),
        dock_safe_y=_number(t, "dock_safe_y", "tools"),
        dock_dodge_y=_number(t, "dock_dodge_y", "tools"),
    )

    d = _mapping(data, "docks", "spec")
    raw_locs = d.get("x_locs")
    if not isinstance(raw_locs, list) or not raw_locs:
        raise SpecError("docks.x_locs must be a non-empty list of numbers")
    locs: list[float] = []
    for index, value in enumerate(raw_locs):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise SpecError(f"docks.x_locs[{index}] must be a number")
        locs.append(float(value))
    docks = Docks(
        x_locs=tuple(locs),
        y=_number(d, "y", "docks"),
        pitch_x=_number(d, "pitch_x", "docks"),
    )

    pr = _mapping(data, "probe", "spec")
    probe = Probe(type=_string(pr, "type", "probe"))
    runtime = _string(data, "runtime", "spec")
    notes = data.get("notes", "")
    if not isinstance(notes, str):
        raise SpecError("notes must be a string")
    known = {
        "schema", "name", "printer", "boards", "tools", "docks",
        "probe", "runtime", "notes",
    }
    extra = {key: value for key, value in data.items() if key not in known}
    return BuildSpec(
        schema=schema,
        name=name,
        printer=printer,
        boards=boards,
        tools=tools,
        docks=docks,
        probe=probe,
        runtime=runtime,
        notes=notes,
        extra=extra,
    )


def load_spec(path: str | Path) -> BuildSpec:
    source = Path(path)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SpecError(f"spec file not found: {source}") from exc
    except json.JSONDecodeError as exc:
        raise SpecError(f"{source}: invalid JSON: {exc}") from exc
    return spec_from_dict(data)
