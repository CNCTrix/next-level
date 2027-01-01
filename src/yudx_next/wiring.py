"""Wiring and bill of materials for a YUDX build.

Rendered from the build spec and the hardware catalog: mainboard and carriage
pinout, heater-board wiring (one Hydra or four Micro 4 boards), every
USB-to-CAN adapter option, the parts list, fuses, 24 V supply sizing and
grounding rules. Nothing here replaces a meter check on the real printer.
"""

from __future__ import annotations

from . import __version__
from .catalog import (
    ADAPTERS,
    CARRIAGES,
    HEATER_BOARDS,
    MAINBOARDS,
    CanAdapter,
    Carriage,
    HeaterBoard,
    Mainboard,
    Probe,
    resolve_probe,
)
from .spec import BuildSpec

WIRING_BOM_NAME = "WIRING_AND_BOM.md"
YUDX_REPO_URL = "https://github.com/CNCTrix/yudx-klipper"
YUDX_WIRING_URL = YUDX_REPO_URL + "/blob/main/wiring/README.md"
GENERATOR_REPO_URL = "https://github.com/CNCTrix/yudx-klipper-config-gen"

HEATER_PAGES = {
    "pulsar3d_hydra": YUDX_REPO_URL + "/blob/main/board-sets/pulsar3d-hydra/README.md",
    "mellow_micro4_x4": YUDX_REPO_URL + "/blob/main/board-sets/mellow-micro4-x4/README.md",
}

# Power figures from CNCTrix/yudx-klipper R264. Size the added 24 V supply from
# the fuse and scheduler ceiling, not the 445 W nameplate of all eight heaters.
_HEATER_POWER = {
    "pulsar3d_hydra": {
        "short": "one Hydra",
        "psu": "240 W / 10 A",
        "main_fuse": "10 A",
        "branch": "one 5 A time-delay fuse (factory fuse on the Hydra), 14-16 AWG wire",
        "scheduler": (
            "max_ramping 2, max_watts 100, hard_watts 115 (one shared 5 A fuse caps "
            "all eight heaters at about 120 W)"
        ),
    },
    "mellow_micro4_x4": {
        "short": "four Micro 4 boards",
        "psu": "360 W / 15 A",
        "main_fuse": "15 A",
        "branch": "one 7.5 A or 10 A fuse per board, 16 AWG wire",
        "scheduler": (
            "max_ramping 4, max_watts 200, hard_watts 220 (two boards, four heaters, "
            "ramp together; about 192 W of heaters)"
        ),
    },
}

# (power to the Tool-Lite, terminator, notes) for the backed adapters. Adapters
# without verified wiring use _ADAPTER_GENERIC, which says so.
_ADAPTER_WIRING = {
    "btt_u2c_v2_1": (
        "no power distribution: power the Tool-Lite from its own fused 3 A 24 V "
        "branch (18-20 AWG) and bond its ground to the U2C ground",
        "selectable 120 ohm terminator: enable it at the host end and keep the "
        "Tool-Lite's on",
        "USB-C to the host, CAN_H / CAN_L to the Tool-Lite (26 AWG or thicker "
        "twisted pair).",
    ),
    "fly_utoc_1": (
        "feeds the Tool-Lite over the KF128 screw terminals: KF128 #1 gets +24 V "
        "and GND from a fused 3 A branch; KF128 #2 carries VCC, GND, CAN_H and "
        "CAN_L to the Tool-Lite",
        "120 ohm terminator at the adapter end; keep the Tool-Lite's on",
        "Use the KF128 terminals for power: the XH2.54-4P sockets output 5 V only "
        "and cannot power the Tool-Lite. 20 AWG suits the power pair, 26 AWG or "
        "thicker twisted pair the CAN pair.",
    ),
    "fly_utoc_3": (
        "12-24 V and GND power input on the adapter; the CANBUS connector serves "
        "the Tool-Lite",
        "fixed 120 ohm terminator on the main CAN bus, always on; keep the "
        "Tool-Lite's on",
        "The CANBUS* USB-A ports are for STM32 boards without a CAN transceiver "
        "and do not serve the Tool-Lite; they are not a USB hub. Cable: two signal "
        "wires 26 AWG or thicker and two power wires 18 AWG or thicker.",
    ),
}

_ADAPTER_GENERIC = (
    "no power distribution listed: power the Tool-Lite from its own fused 3 A "
    "24 V branch (18-20 AWG) unless the vendor documents a power output",
    "check the board's terminator jumper or resistor: the link needs exactly two "
    "120 ohm terminators (source end and Tool-Lite)",
    "USB to the host, CAN_H / CAN_L to the Tool-Lite. Pin labels and terminator "
    "details for this board are not verified here: check the vendor's "
    "documentation before powering on.",
)


def _adapter_wiring(adapter_id: str) -> tuple[str, str, str]:
    return _ADAPTER_WIRING.get(adapter_id, _ADAPTER_GENERIC)


def _row(*cells: object) -> str:
    return "| " + " | ".join(str(cell) for cell in cells) + " |"


def _mainboard_steppers(mainboard: Mainboard):
    yield "X", mainboard.x, "stepper_x"
    yield "Y", mainboard.y, "stepper_y"
    for index, stepper in enumerate(mainboard.z):
        label = "Z" if index == 0 else f"Z{index}"
        section = "stepper_z" if index == 0 else f"stepper_z{index}"
        yield label, stepper, section


def _can_lines(mainboard: Mainboard, adapter: CanAdapter | None = None) -> list[str]:
    if adapter is not None:
        return [f"{adapter.manufacturer} {adapter.name} (`{adapter.id}`, {adapter.mcu})"]
    if mainboard.can is True:
        return [
            "This mainboard has a native CAN port. Use it for the Tool-Lite link: "
            "no USB-to-CAN adapter is needed."
        ]
    if mainboard.can is False:
        return [
            "This mainboard has no native CAN port. Fit one USB-to-CAN adapter for "
            "the Tool-Lite link (options below)."
        ]
    return [
        "CAN support is not confirmed for this mainboard (unknown). Check the "
        "board notes below; if it has no native CAN port, fit one USB-to-CAN "
        "adapter."
    ]


def _probe_lines(probe: Probe, carriage: Carriage) -> list[str]:
    if probe.family == "omron":
        return [
            f"- {probe.label}: wired normally closed with a pull-up to the "
            f"{carriage.label} probe header `{carriage.mcu_name}:{carriage.probe}` "
            "(`[probe]`). The button sits above the nozzle: never home Z, level the "
            "bed or run a mesh with a tool mounted.",
        ]
    lines = [
        f"- {probe.label}: connects by {probe.connection}, not to a mainboard or "
        "carriage pin. Set the real path or UUID where the config has the "
        "placeholder.",
    ]
    if probe.plugin:
        lines.append(f"- Host plugin: `{probe.plugin}`.")
    return lines


def _bom_lines(
    spec: BuildSpec,
    mainboard: Mainboard,
    heater: HeaterBoard,
    carriage: Carriage,
    probe: Probe,
) -> list[str]:
    tools = spec.tools.count
    power = _HEATER_POWER[heater.id]
    micro4 = heater.id == "mellow_micro4_x4"
    can = mainboard.can
    lines = [
        "## Parts list (BOM)",
        "",
        "| Qty | Part | Specification | Notes |",
        "| --- | --- | --- | --- |",
    ]

    mcu = mainboard.firmware[0].mcu if mainboard.firmware else "MCU in the catalog"
    can_word = "yes" if can is True else "no" if can is False else "unknown (verify)"
    lines.append(
        _row(
            "1",
            mainboard.label,
            f"MCU {mcu}",
            f"Mainboard; native CAN: {can_word}",
        )
    )

    if micro4:
        lines.append(
            _row(
                "4",
                "Mellow Fly Micro 4 V1.0 heater board (RP2040)",
                "USB; 2 heater outputs, 2 thermistors, 2 dock fan outputs and one "
                "RGBW dock LED pair each",
                "One per pair of hotends; one USB path per board",
            )
        )
        lines.append(
            _row(
                "1",
                "USB 2.0 hub",
                "Powered recommended, one host port",
                "One USB cable per heater board to the hub; no passive splitters",
            )
        )
        lines.append(
            _row(
                "5",
                "USB cable, data",
                "USB-A to USB-C, 0.5-1.5 m, not charge-only",
                "One per heater board plus one from the hub to the host",
            )
        )
        lines.append(
            _row(
                "4",
                "Fuse, 7.5 A or 10 A",
                "One 24 V branch per Micro 4 board",
                "16 AWG wire; DC-rated fuse close to the 24 V busbar",
            )
        )
        lines.append(
            _row(
                "4 pairs",
                "SK6812 RGBW dock LED, 2 per board",
                "Two pixels in series per board on gpio11",
                "8 pixels total; 5 V logic side of the heater boards",
            )
        )
    else:
        lines.append(
            _row(
                "1",
                "Pulsar3D Hydra heater board (STM32F446)",
                "USB; 8 heater outputs, 8 thermistors, 8 dock fan outputs and 8 dock "
                "LED outputs",
                "One USB path to the host; factory 5 A fuse on the board",
            )
        )
        lines.append(
            _row(
                "1",
                "USB cable, data",
                "USB-A to USB-C, 0.5-1.5 m, not charge-only",
                "Hydra to the host",
            )
        )
        lines.append(
            _row(
                "1",
                "Fuse, 5 A time-delay",
                "Heater board 24 V branch",
                "Factory fuse on the Hydra; 14-16 AWG wire",
            )
        )
        lines.append(
            _row(
                "8",
                "SK6812 dock LED",
                "One per dock on a Hydra LED output",
                "5 V logic side of the Hydra; the Micro 4 copy uses two per board",
            )
        )

    slots = ["heater board" if not micro4 else "4 heater boards"]
    if carriage.needs_can_uuid:
        slots.append("Tool-Lite")
        slots.append("CAN adapter")
    if micro4:
        slots.append("USB hub")
    lines.append(
        _row(
            "1 set",
            "24 V distribution block or busbar (+24 V and -24 V)",
            "At least 40 A, 8-12 positions",
            f"At least {len(slots)} slots for this build ({', '.join(slots)}); "
            "star topology, one fused branch per board",
        )
    )
    lines.append(
        _row(
            "1",
            "24 V PSU for the heater boards, or a larger shared 24 V PSU",
            f"{power['psu']} with a {power['main_fuse']} main fuse; 14 AWG feed",
            "Sized from the fuse and scheduler ceiling, not the 445 W nameplate of "
            "all eight heaters; bond negatives at one star point; never parallel "
            "the positive outputs of two supplies",
        )
    )
    lines.append(
        _row(
            str(tools),
            "Dock axial fan, 24 V",
            "About 0.08 A each",
            "Heater-board FAN outputs (Hydra: 5 V or 24 V, set by the board "
            "selector; Micro 4: 24 V on FAN0/FAN1 only)",
        )
    )
    if carriage.needs_can_uuid:
        lines.append(
            _row(
                "1",
                carriage.label + " (RP2040)",
                "CAN carriage board, 12-24 V input",
                "24 V from its own fused 3 A branch (18-20 AWG) or from a UTOC-1; "
                "two 120 ohm terminators on the link",
            )
        )
        if can is True:
            adapter_note = (
                "Not needed: the mainboard has a native CAN port. Options below "
                "stay valid if you fit one instead"
            )
        elif can is False:
            adapter_note = "Needed: the mainboard has no native CAN port"
        else:
            adapter_note = (
                "Check the mainboard CAN port; fit one adapter if it has none"
            )
        lines.append(
            _row(
                "1 if needed",
                "USB-to-CAN adapter for the Tool-Lite link",
                'One of the options in "USB-to-CAN adapter options" below',
                adapter_note,
            )
        )
    if probe.family == "omron":
        probe_spec = "Wired switch, normally closed with a pull-up"
        probe_note = f"On the {carriage.label} probe header; the button sits above the nozzle"
    else:
        probe_spec = f"{probe.connection}; {probe.mcu}"
        probe_note = (
            f"Host plugin: {probe.plugin}" if probe.plugin else "Follow the probe setup notes"
        )
    lines.append(_row("1", probe.label, probe_spec, probe_note))
    lines.append(
        _row(
            "1",
            "Bed thermistor and heater",
            "Hangs off the mainboard bed output",
            "Set the real bed thermistor type in [heater_bed] before heating",
        )
    )
    return lines


def _adapter_lines(mainboard: Mainboard, carriage: Carriage) -> list[str]:
    lines = [
        "## USB-to-CAN adapter options",
        "",
        "One USB-to-CAN adapter serves one CAN link: the Tool-Lite on the carriage. "
        "Adapters run at 1,000,000 baud. The Tool-Lite has an onboard 120 ohm "
        "terminator, so the source end (adapter, or the mainboard's own CAN port) "
        "must add exactly one more; measure about 60 ohm across CAN_H and CAN_L "
        "with the power off.",
        "",
        "- Mainboard CAN: " + _can_lines(mainboard)[0],
        "",
        "| Adapter | Manufacturer | Model | MCU | Power to the Tool-Lite | Terminator |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for adapter in ADAPTERS.values():
        power, terminator, _ = _adapter_wiring(adapter.id)
        lines.append(
            _row(
                f"`{adapter.id}`",
                adapter.manufacturer,
                adapter.name,
                adapter.mcu,
                power,
                terminator,
            )
        )
    lines += ["", "### Wiring for each adapter", ""]
    for adapter in ADAPTERS.values():
        power, terminator, notes = _adapter_wiring(adapter.id)
        lines += [
            f"#### {adapter.manufacturer} {adapter.name} (`{adapter.id}`, {adapter.mcu})",
            "",
            f"- Power: {power}.",
            f"- Terminator: {terminator}.",
            f"- Wiring: {notes}",
            "",
        ]
    return lines


def _pinout_lines(
    spec: BuildSpec,
    mainboard: Mainboard,
    carriage: Carriage,
    probe: Probe,
) -> list[str]:
    lines = [
        "## Mainboard pinout",
        "",
        "Verify every pin against the board silkscreen before powering on.",
        "",
        "| Function | Pin | Section |",
        "| --- | --- | --- |",
    ]
    for label, stepper, section in _mainboard_steppers(mainboard):
        lines.append(_row(f"{label} step", stepper.step_pin, f"[{section}]"))
        lines.append(_row(f"{label} dir", stepper.dir_pin, f"[{section}]"))
        lines.append(_row(f"{label} enable", stepper.enable_pin, f"[{section}]"))
        if section in ("stepper_x", "stepper_y") and stepper.endstop_pin:
            lines.append(_row(f"{label} endstop", stepper.endstop_pin, f"[{section}]"))
        if stepper.driver_pin:
            lines.append(
                _row(
                    f"{label} driver (TMC2209 UART)",
                    stepper.driver_pin,
                    f"[tmc2209 {section}]",
                )
            )
    lines.append(_row("Bed heater", mainboard.bed_heater_pin, "[heater_bed]"))
    lines.append(_row("Bed thermistor", mainboard.bed_sensor_pin, "[heater_bed]"))
    if mainboard.probe_pin:
        if probe.family == "omron":
            probe_note = f"spare: [probe] is on the {carriage.mcu_name} carriage board"
        else:
            probe_note = f"spare: probe is {probe.connection}"
        lines.append(_row("Mainboard probe input", mainboard.probe_pin, probe_note))
    if mainboard.can_note:
        lines += ["", f"CAN note: {mainboard.can_note}"]

    lines += [
        "",
        "## Carriage wiring",
        "",
        f"Carriage board: {carriage.label}. It carries the one shared extruder "
        "stepper, both toolhead fans and the probe. The board's own heater and "
        "thermistor outputs stay unused: heaters are on the rear heater boards.",
        "",
        "| Function | Pin | Section |",
        "| --- | --- | --- |",
        _row("Extruder step", f"{carriage.mcu_name}:{carriage.e_step}", "[extruder]"),
        _row("Extruder dir", f"{carriage.mcu_name}:{carriage.e_dir}", "[extruder]"),
        _row("Extruder enable", f"{carriage.mcu_name}:{carriage.e_enable}", "[extruder]"),
        _row("Extruder UART (TMC2209)", f"{carriage.mcu_name}:{carriage.e_uart}", "[tmc2209 extruder]"),
        _row("Part fan", f"{carriage.mcu_name}:{carriage.part_fan}", "[fan]"),
        _row("Hotend fan", f"{carriage.mcu_name}:{carriage.hotend_fan}", "[fan_generic hotend_fan]"),
    ]
    if carriage.needs_can_uuid:
        lines += [
            "",
            f"- CAN link: `[mcu {carriage.mcu_name}]` uses the Tool-Lite UUID from "
            "`scripts/canbus_query.py can0`.",
            "- Four-wire harness from the adapter or the mainboard CAN port: "
            "CAN_H -> OUT/H, CAN_L -> IN/L, GND -> GND/VIN-, VCC/VIN+ <- 12-24 V "
            "from a fused 3 A branch (18-20 AWG) or from a UTOC-1.",
            "- Exactly two 120 ohm terminators on the link (source end and "
            "Tool-Lite); the board has one onboard.",
        ]
    lines += ["", *_probe_lines(probe, carriage)]
    return lines


def _heater_lines(heater: HeaterBoard) -> list[str]:
    power = _HEATER_POWER[heater.id]
    micro4 = heater.id == "mellow_micro4_x4"
    lines = [
        "## Heater-board wiring",
        "",
        f"Heater board: {heater.label} (`{heater.id}`).",
        "",
    ]
    if micro4:
        lines += [
            "- USB: four data cables, one per board, to a USB 2.0 hub, then one "
            "cable from the hub to the host. Each board is a USB device; there is "
            "no CAN on the heater boards.",
            "- 24 V: each board gets its own fused branch from the 24 V busbar: "
            "7.5 A or 10 A fuse, 16 AWG wire. Do not daisy chain boards.",
        ]
    else:
        lines += [
            "- USB: one data cable from the Hydra to the host. It is a USB device; "
            "there is no CAN on the heater boards.",
            "- 24 V: one fused branch from the 24 V busbar: 5 A time-delay fuse "
            "(factory fuse on the Hydra), 14-16 AWG wire.",
        ]
    lines += [
        f"- Scheduler: {power['scheduler']}.",
        f"- Heater budget: {heater.heater_budget}.",
        "",
        "| Tool | MCU | Heater | Thermistor | Dock fan |",
        "| --- | --- | --- | --- | --- |",
    ]
    for index, pins in enumerate(heater.tools):
        lines.append(
            _row(
                f"T{index}",
                pins.mcu or heater.mcu_name,
                pins.heater,
                pins.sensor,
                pins.fan,
            )
        )
    lines += [
        "",
        "| Dock LED output | MCU | Pin | Pixels | Colour order |",
        "| --- | --- | --- | --- | --- |",
    ]
    for led in heater.leds:
        lines.append(_row(led.name, led.mcu, led.pin, led.chain_count, led.color_order))
    if heater.notes:
        lines += [""]
        lines += [f"- {note}" for note in heater.notes]
    return lines


def _power_lines(
    mainboard: Mainboard,
    heater: HeaterBoard,
    carriage: Carriage,
) -> list[str]:
    power = _HEATER_POWER[heater.id]
    other_id = "mellow_micro4_x4" if heater.id == "pulsar3d_hydra" else "pulsar3d_hydra"
    other = _HEATER_POWER[other_id]
    micro4 = heater.id == "mellow_micro4_x4"
    lines = [
        "## Fuses, 24 V supply and grounding",
        "",
        "| Branch | Fuse | Wire | Notes |",
        "| --- | --- | --- | --- |",
        _row(
            "Heater-board PSU main feed (before the busbar)",
            power["main_fuse"],
            "14 AWG",
            "Main fuse or breaker on the 24 V supply output",
        ),
    ]
    if micro4:
        for index in range(4):
            names = [(1, 2), (3, 4), (5, 6), (7, 8)][index]
            lines.append(
                _row(
                    f"Micro 4 #{index + 1} (hotends {names[0]}+{names[1]})",
                    "7.5 A or 10 A",
                    "16 AWG",
                    "After the busbar, one per board",
                )
            )
    else:
        lines.append(
            _row(
                "Hydra (all 8 heaters)",
                "5 A time-delay (factory)",
                "14-16 AWG",
                "On the Hydra board",
            )
        )
    if carriage.needs_can_uuid:
        lines.append(
            _row("Fly Tool-Lite CAN", "3 A", "18-20 AWG", "After the busbar, per board")
        )
        lines.append(
            _row(
                "USB-to-CAN adapter",
                "1 A",
                "22 AWG",
                "After the busbar, adapter only",
            )
        )
    if micro4:
        lines.append(
            _row("USB hub (if powered)", "5 A", "18 AWG", "After the busbar")
        )
    lines += [
        "",
        "Rules:",
        "",
        "- Use DC-rated blade fuses or breakers rated for at least 32 VDC. Never "
        "use AC-rated glass fuses on 24 V DC.",
        "- Put each fuse as close to the busbar as possible (within 150 mm). Never "
        "put a fuse in the ground path; keep ground common on the -24 V busbar.",
        "- Run +24 V and -24 V busbars rated for at least 40 A continuous from the "
        "PSU feed. Every board gets its own fused lead: star topology, no daisy "
        "chain from board to board.",
        "- Size a branch wire for its fuse, not the load: 16 AWG for 7.5-10 A, "
        "18 AWG for 3-5 A, 22 AWG for 1 A. For runs over about 2 m, go one gauge "
        "larger for voltage drop (5 % of 24 V = 1.2 V).",
        "- One ground reference: bond the negatives of two supplies at one star "
        f"point only; never parallel the positive outputs of two supplies. Earth "
        f"the frame and every PSU chassis at the mains inlet earth. Ground cable "
        f"shields at one end only; the Tool-Lite CAN shield at the adapter end.",
        f"- Heater-board supply: {power['psu']} at 24 V, with a "
        f"{power['main_fuse']} main fuse. The alternative layout ({other['short']}) "
        f"uses {other['psu']}.",
        f"- Scheduler: {power['scheduler']}. The scheduler is a helper, not a fuse; "
        "it does not replace physical fusing.",
        "- Printer side: the mainboard, motors, bed and frame fans sit on the "
        "printer PSU. If the heater boards use a separate 24 V supply, fuse their "
        "branches separately and bond the negatives at one point only.",
        "",
    ]
    return lines


def render_wiring_bom(spec: BuildSpec) -> str:
    """Render ``WIRING_AND_BOM.md`` for a validated build spec."""
    mainboard = MAINBOARDS[spec.boards.mainboard]
    heater = HEATER_BOARDS[spec.boards.heater_board]
    carriage = CARRIAGES[spec.boards.carriage]
    probe = resolve_probe(spec.probe.type)
    if probe is None:
        raise ValueError(f"probe '{spec.probe.type}' is not in the catalog")
    power = _HEATER_POWER[heater.id]
    micro4 = heater.id == "mellow_micro4_x4"

    lines: list[str] = [
        f"# Wiring and BOM — {spec.name}",
        "",
        f"Generated by yudx-next {__version__} from the build spec.",
        "",
        f"- Mainboard: {mainboard.label} (`{mainboard.id}`)",
        f"- Heater board: {heater.label} (`{heater.id}`)",
        f"- Carriage: {carriage.label} (`{carriage.id}`)",
        f"- Probe: {probe.label} (`{probe.id}`)",
        f"- Tools: {spec.tools.count}",
        "",
        "This file is a wiring plan and parts list. Nothing in it has run on a "
        "printer: meter the 24 V branches, the fuses and the CAN termination "
        "before first power-on.",
        "",
        "## What is wired where",
        "",
        "| Part | Connection | What it owns |",
        "| --- | --- | --- |",
        _row(
            "Host (Pi, CB1/CB2, CM4/CM5, Linux PC)",
            "USB"
            + (", plus one CAN link to the Tool-Lite" if carriage.needs_can_uuid else ""),
            "Klipper and Moonraker",
        ),
        _row("Printer mainboard", "USB to the host, own 24 V branch", "X/Y/Z, endstops, bed, frame fans"),
        _row(
            "Heater board" if not micro4 else "Heater boards",
            ("USB to the host" if not micro4 else "USB to the host through a hub"),
            "Eight hotend heaters, thermistors, dock fans, dock LEDs",
        ),
    ]
    if carriage.needs_can_uuid:
        lines.append(
            _row(
                f"Carriage board — {carriage.label}",
                "CAN, through an adapter or the mainboard's CAN port; 24 V from the printer supply",
                "Shared extruder stepper, toolhead fans, Z probe",
            )
        )
        can_text = "needed" if mainboard.can is not True else "optional"
        lines.append(
            _row(
                f"USB-to-CAN adapter ({can_text})",
                "USB to the host, CAN to the Tool-Lite",
                "The one CAN link",
            )
        )
    lines += [
        "",
        "- The heater board is always USB: one cable (Hydra) or four cables and a "
        "hub (Micro 4), each with its own fused 24 V branch.",
        "- CAN appears in one place only: the Tool-Lite carriage board. Nothing "
        "else in this build uses CAN.",
        "",
    ]

    if micro4:
        lines += [
            "## USB and 24 V scheme",
            "",
            "```",
            "host ──USB──> printer mainboard",
            "host ──USB──> USB 2.0 hub ──USB──> Micro 4 #1..#4 (one cable each)",
            "PSU +24 V ──[main fuse]──> +24 V busbar ──[fuse per board]──> each Micro 4 VIN+",
            "PSU -24 V ────────────────> -24 V busbar ───────────────────> each Micro 4 VIN-",
            "```",
            "",
            f"24 V supply for four Micro 4 boards: {power['psu']}, main fuse "
            f"{power['main_fuse']}. Each board branch: {power['branch']}.",
            "",
        ]
    else:
        lines += [
            "## USB and 24 V scheme",
            "",
            "```",
            "host ──USB──> printer mainboard",
            "host ──USB──> Pulsar3D Hydra (one path for all eight heaters)",
            "PSU +24 V ──[main fuse]──> +24 V busbar ──[5 A]──> Hydra VIN+",
            "PSU -24 V ────────────────> -24 V busbar ──────────> Hydra VIN-",
            "```",
            "",
            f"24 V supply for one Pulsar3D Hydra: {power['psu']}, main fuse "
            f"{power['main_fuse']}. Hydra branch: {power['branch']}.",
            "",
        ]

    if carriage.needs_can_uuid:
        lines += [
            "Tool-Lite link:",
            "",
            "```",
            "host ──USB──> USB-to-CAN adapter (or the mainboard CAN port)",
            "                 └──CAN_H / CAN_L / GND / 24 V──> Tool-Lite KF",
            "```",
            "",
            "The adapter exists for the Tool-Lite and nothing else. With a native "
            "CAN port on the mainboard, that port takes the adapter's place.",
            "",
        ]

    lines += _pinout_lines(spec, mainboard, carriage, probe)
    lines += [""] + _heater_lines(heater)
    lines += [""] + _bom_lines(spec, mainboard, heater, carriage, probe)
    if carriage.needs_can_uuid:
        lines += [""] + _adapter_lines(mainboard, carriage)
    lines += [""] + _power_lines(mainboard, heater, carriage)

    lines += [
        "## Power-on sequence",
        "",
        "1. Power the host first and let it boot.",
        "2. Power the motion supply and the heater supply.",
        "3. Check `ls /dev/serial/by-id/` for the USB boards"
        + (
            " and `~/klippy-env/bin/python ~/klipper/scripts/canbus_query.py can0` "
            "for the Tool-Lite UUID."
            if carriage.needs_can_uuid
            else "."
        ),
        "4. Confirm one path per USB board (and one UUID for the Tool-Lite) and "
        "write each one next to its board.",
        "5. Only then energize heaters, watching `HEAT_STATUS` and "
        "`_TCH_POWER_STATUS`.",
        "",
        "## Limits",
        "",
        "- No heat, motion, CAN, fuse or current test has run on a printer. The "
        "figures follow CNCTrix/yudx-klipper R264 and are unmeasured; run a clamp "
        "meter on the live 24 V feed after the first power-on.",
        "- Verify each pin against the board silkscreen and the adapter vendor's "
        "documentation before powering on.",
        "",
        "## References",
        "",
        f"- [yudx-klipper Wiring and power]({YUDX_WIRING_URL})",
        f"- [Heater board pin map and fuse]({HEATER_PAGES[heater.id]})",
        f"- [YUDX Klipper Config Gen]({GENERATOR_REPO_URL})",
        "",
    ]
    return "\n".join(lines)
