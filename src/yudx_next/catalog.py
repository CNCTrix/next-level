"""Verified hardware data used by the Next Level config generator.

Mainboard, CAN-adapter and probe data come from the
CNCTrix/yudx-klipper-config-gen catalog (copied into ``data/boards.json`` and
``data/can_adapters.json``). Heater-board, carriage-board and probe-version
data come from CNCTrix/yudx-klipper and the vendors' official documentation.
Add a board here before the generator accepts it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"

FLASH_USB_STM32 = (
    "Build with make menuconfig (enable extra low-level configuration options; "
    "select the MCU, bootloader and clock above; Communication interface: USB). "
    "Flash over USB in DFU mode (hold BOOT, press RESET, release BOOT; check "
    "lsusb for 0483:df11; run make flash FLASH_DEVICE=0483:df11) or with Katapult."
)
FLASH_CAN_NOTE = (
    "For a CAN toolhead on a board with native CAN, rebuild Klipper with "
    "Communication interface: CAN bus and the board's CAN RX/TX pins, flash it "
    "the same way, and use a USB-to-CAN adapter on boards without native CAN."
)


@dataclass(frozen=True)
class Stepper:
    step_pin: str
    dir_pin: str
    enable_pin: str
    driver_pin: str | None = None
    endstop_pin: str | None = None


@dataclass(frozen=True)
class FirmwareOption:
    id: str
    label: str
    mcu: str
    bootloader: str
    clock: str
    interface: str = "USB (serial)"
    note: str = ""
    flash: str = ""


@dataclass(frozen=True)
class Mainboard:
    id: str
    label: str
    x: Stepper
    y: Stepper
    z: tuple[Stepper, ...]
    bed_heater_pin: str
    bed_sensor_pin: str
    probe_pin: str | None = None
    firmware: tuple[FirmwareOption, ...] = ()
    can: bool | None = None
    can_note: str = ""
    confidence: str = ""
    notes: tuple[str, ...] = ()
    sources: tuple[str, ...] = ()
    has_x1_y1: bool = False
    variant_label: str = ""


@dataclass(frozen=True)
class ToolPins:
    heater: str
    sensor: str
    fan: str
    mcu: str | None = None


@dataclass(frozen=True)
class McuRef:
    name: str
    placeholder: str
    description: str
    bus: str = "USB"


@dataclass(frozen=True)
class LedOutput:
    name: str
    mcu: str
    pin: str
    chain_count: int = 1
    color_order: str = "GRB"


@dataclass(frozen=True)
class HeaterBoard:
    id: str
    label: str
    mcus: tuple[McuRef, ...]
    tools: tuple[ToolPins, ...]
    leds: tuple[LedOutput, ...]
    led_white: bool
    led_layout: str
    controller_fan_pin: str | None
    controller_fan_mcu: str | None
    heater_budget: str
    scheduler: tuple[tuple[str, int], ...]
    firmware: tuple[FirmwareOption, ...]
    notes: tuple[str, ...] = ()

    @property
    def mcu_name(self) -> str:
        return self.mcus[0].name

    @property
    def led_pins(self) -> tuple[str, ...]:
        return tuple(led.pin for led in self.leds)


@dataclass(frozen=True)
class Carriage:
    id: str
    label: str
    mcu_name: str
    e_step: str
    e_dir: str
    e_enable: str
    e_uart: str
    part_fan: str
    hotend_fan: str
    probe: str | None
    needs_can_uuid: bool = True
    interfaces: tuple[str, ...] = ("CAN",)
    firmware: tuple[FirmwareOption, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Probe:
    id: str
    label: str
    family: str
    version: str
    connection: str
    mcu: str
    pin_prefix: str
    x_offset: float
    y_offset: float
    z_offset: float
    speed: float
    samples: int
    sample_retract_dist: float
    samples_tolerance: float
    samples_tolerance_retries: int
    section: str = "probe"
    homing_retract_zero: bool = False
    supported: bool = True
    reason: str = ""
    note: str = ""
    plugin: str = ""
    setup: str = ""
    firmware_update: str = ""


@dataclass(frozen=True)
class CanAdapter:
    id: str
    manufacturer: str
    name: str
    mcu: str


def _deep_merge(base: dict, override: dict) -> dict:
    out = {}
    for key, value in base.items():
        if key in override:
            if isinstance(value, dict) and isinstance(override[key], dict):
                out[key] = _deep_merge(value, override[key])
            else:
                out[key] = override[key]
        else:
            out[key] = value
    for key, value in override.items():
        if key not in out:
            out[key] = value
    return out


def _stepper(data: dict) -> Stepper:
    return Stepper(
        step_pin=data["step_pin"],
        dir_pin=data["dir_pin"],
        enable_pin=data["enable_pin"],
        driver_pin=data.get("driver_pin"),
        endstop_pin=data.get("endstop_pin"),
    )


def _load_mainboards() -> dict[str, Mainboard]:
    data = json.loads((DATA_DIR / "boards.json").read_text(encoding="utf-8"))
    boards: dict[str, Mainboard] = {}
    for record in data["boards"]:
        variants = record.get("variants") or [{}]
        variant = variants[0]
        pins = _deep_merge(record["pins"], variant.get("override", {}).get("pins", {}))
        z = tuple(_stepper(pins[f"z{index}"]) for index in range(4) if f"z{index}" in pins)
        firmware = tuple(
            FirmwareOption(
                id=item["id"],
                label=item["label"],
                mcu=item["mcu"],
                bootloader=item["bootloader"],
                clock=item["clock"],
                interface="USB (serial)",
                note=item.get("note", ""),
                flash=FLASH_USB_STM32 + " " + FLASH_CAN_NOTE,
            )
            for item in record.get("firmware_options", [])
        )
        can = record.get("can") or {}
        native = can.get("native")
        can_value = True if native is True else False if native is False else None
        boards[record["id"]] = Mainboard(
            id=record["id"],
            label=record["name"],
            x=_stepper(pins["x"]),
            y=_stepper(pins["y"]),
            z=z,
            bed_heater_pin=pins["bed"]["heater_pin"],
            bed_sensor_pin=pins["bed"]["sensor_pin"],
            probe_pin=pins.get("probe_pin"),
            firmware=firmware,
            can=can_value,
            can_note=can.get("note", ""),
            confidence=record.get("confidence", ""),
            notes=tuple(record.get("notes", [])),
            sources=tuple(record.get("sources", [])),
            has_x1_y1="x1" in pins and "y1" in pins,
            variant_label=variant.get("label", ""),
        )
    return boards


def _load_can_adapters() -> dict[str, CanAdapter]:
    data = json.loads((DATA_DIR / "can_adapters.json").read_text(encoding="utf-8"))
    return {
        item["id"]: CanAdapter(
            id=item["id"],
            manufacturer=item["manufacturer"],
            name=item["name"],
            mcu=item["mcu"],
        )
        for item in data["adapters"]
    }


MAINBOARDS: dict[str, Mainboard] = _load_mainboards()
ADAPTERS: dict[str, CanAdapter] = _load_can_adapters()

_MICRO4_MCUS = (
    McuRef("HOTEND_1_2", "__HOTEND_1_2_USB_ID__", "HOTEND_1_2 USB path (hotends 1, 2; T0, T1)"),
    McuRef("HOTEND_3_4", "__HOTEND_3_4_USB_ID__", "HOTEND_3_4 USB path (hotends 3, 4; T2, T3)"),
    McuRef("HOTEND_5_6", "__HOTEND_5_6_USB_ID__", "HOTEND_5_6 USB path (hotends 5, 6; T4, T5)"),
    McuRef("HOTEND_7_8", "__HOTEND_7_8_USB_ID__", "HOTEND_7_8 USB path (hotends 7, 8; T6, T7)"),
)

_MICRO4_TOOLS = tuple(
    ToolPins(
        heater=heater,
        sensor=sensor,
        fan=fan,
        mcu=_MICRO4_MCUS[index // 2].name,
    )
    for index in range(8)
    for heater, sensor, fan in [("gpio20", "gpio28", "gpio16") if index % 2 == 0 else ("gpio21", "gpio29", "gpio17")]
)

HEATER_BOARDS: dict[str, HeaterBoard] = {
    "pulsar3d_hydra": HeaterBoard(
        id="pulsar3d_hydra",
        label="Pulsar3D Hydra",
        mcus=(
            McuRef("Hydra", "__HYDRA_USB_ID__", "Hydra USB path from ls /dev/serial/by-id/"),
        ),
        tools=(
            ToolPins("PE9", "PA0", "PC9"),
            ToolPins("PE11", "PA1", "PC8"),
            ToolPins("PE13", "PA2", "PC7"),
            ToolPins("PE14", "PA3", "PC6"),
            ToolPins("PD12", "PA4", "PA15"),
            ToolPins("PD13", "PA5", "PB3"),
            ToolPins("PD14", "PA6", "PB15"),
            ToolPins("PD15", "PA7", "PB14"),
        ),
        leds=tuple(LedOutput(f"dock_led_t{index}", "Hydra", f"PE{index}") for index in range(8)),
        led_white=False,
        led_layout="per_dock",
        controller_fan_pin="PB10",
        controller_fan_mcu="Hydra",
        heater_budget="120 W (5 A fuse on the Hydra; at most two heaters ramp at once)",
        scheduler=(),
        firmware=(
            FirmwareOption(
                id="usb",
                label="Hydra USB (STM32F446, no bootloader, 8 MHz crystal)",
                mcu="STM32F446",
                bootloader="No bootloader",
                clock="8 MHz crystal",
                interface="USB (on PA11/PA12)",
                flash=(
                    "Hold BOOT, press and release RESET, release BOOT; check lsusb for "
                    "0483:df11; run make flash FLASH_DEVICE=0483:df11 from ~/klipper, "
                    "or use Katapult's flashtool.py over USB."
                ),
            ),
        ),
        notes=(
            "One USB cable and one serial path. The CAN header stays empty.",
            "Each dock fan is 5 V or 24 V, set by the board's fan voltage selector.",
        ),
    ),
    "mellow_micro4_x4": HeaterBoard(
        id="mellow_micro4_x4",
        label="4 x Mellow Fly Micro 4 V1.0",
        mcus=_MICRO4_MCUS,
        tools=_MICRO4_TOOLS,
        leds=tuple(
            LedOutput(f"dock_led_{name}", mcu.name, "gpio11", chain_count=2, color_order="GRBW")
            for name, mcu in zip(("1_2", "3_4", "5_6", "7_8"), _MICRO4_MCUS)
        ),
        led_white=True,
        led_layout="two_in_series",
        controller_fan_pin=None,
        controller_fan_mcu=None,
        heater_budget=(
            "Per board: 7.5 A or 10 A fuse (~96 W per pair); two boards (four heaters) "
            "ramp together (max_ramping 4, 200 W soft, 220 W hard)"
        ),
        scheduler=(
            ("max_ramping", 4),
            ("max_watts", 200),
            ("hard_watts", 220),
        ),
        firmware=(
            FirmwareOption(
                id="usb",
                label="Micro 4 USB firmware (one image for all four boards)",
                mcu="RP2040",
                bootloader="16KiB bootloader",
                clock="Not applicable",
                interface="USB (serial)",
                note="The normal choice for the four USB heater boards.",
                flash=(
                    "Stop Klipper. Plug in one board at a time, read usb-katapult_rp2040_... "
                    "from ls /dev/serial/by-id/, then run Katapult's flashtool.py -f "
                    "<micro4-usb.bin> -d <path>. With no Katapult, build with No "
                    "bootloader and copy klipper.uf2 to RPI-RP2 after holding BOOT "
                    "while plugging in USB."
                ),
            ),
            FirmwareOption(
                id="usb_to_can_bridge",
                label="Micro 4 USB-to-CAN bridge firmware",
                mcu="RP2040",
                bootloader="16KiB bootloader",
                clock="Not applicable",
                interface="USB to CAN bridge",
                note=(
                    "Only for a CAN toolhead that uses the board as its bridge. "
                    "Not used when the four boards are USB heater boards on a hub."
                ),
                flash=(
                    "Flash the USB firmware image built with USB-to-CAN bridge mode "
                    "by the same USB procedure; do not flash both firmware types."
                ),
            ),
        ),
        notes=(
            "Four USB boards, two hotends each (T0/T1 on HOTEND_1_2, T2/T3 on HOTEND_3_4, "
            "T4/T5 on HOTEND_5_6, T6/T7 on HOTEND_7_8). One USB 2.0 hub carries four paths.",
            "Heaters HE0=gpio20, BED_HE=gpio21; thermistors TH0=gpio28, TH1=gpio29; "
            "dock fans FAN0=gpio16, FAN1=gpio17 (24 V fans only).",
            "Dock LEDs: two SK6812 RGBW pixels in series on gpio11 per board. "
            "Leave every DIAG jumper off; FAN2 is always on.",
        ),
    ),
}

CARRIAGES: dict[str, Carriage] = {
    "fly_tool_lite_can": Carriage(
        id="fly_tool_lite_can",
        label="Mellow Fly Tool-Lite CAN",
        mcu_name="toolhead",
        e_step="gpio24",
        e_dir="gpio23",
        e_enable="gpio29",
        e_uart="gpio25",
        part_fan="gpio13",
        hotend_fan="gpio14",
        probe="gpio22",
        needs_can_uuid=True,
        interfaces=("CAN",),
        firmware=(
            FirmwareOption(
                id="can",
                label="Tool-Lite CAN (RP2040, CAN RX gpio1 / TX gpio0, 1,000,000 baud)",
                mcu="RP2040",
                bootloader="16KiB bootloader",
                clock="Not applicable",
                interface="CAN bus",
                note="Enable extra low-level options, CAN RX gpio 1, CAN TX gpio 0, 1 Mbit/s.",
                flash=(
                    "With Klipper stopped, bring up can0, read the UUID with "
                    "scripts/canbus_query.py can0 (Application: CanBoot), then run "
                    "Katapult's flashtool.py -i can0 -u <uuid> -f <tool-lite-can.bin>. "
                    "Recovery: hold BOOT, plug in USB Type-C, copy the UF2 to RPI-RP2."
                ),
            ),
        ),
        notes=(
            "Tool-Lite is the only CAN device in the YUDX package. Mellow also sells "
            "TOOL-LITE and TOOL-LITE-232 (RS232) variants; the YUDX package uses the CAN "
            "board. The Type-C port is for BOOT/flashing (UF2), not Klipper USB.",
            "The board has its own heater gpio6 and thermistor gpio28; they stay unused",
            "because heaters and thermistors live on the dock-side heater boards.",
        ),
    ),
}

_CARTO_PLUGIN = (
    "Install the current Cartographer plugin on the Klipper host: curl -s -L "
    "https://raw.githubusercontent.com/Cartographer3D/cartographer3d-plugin/refs/heads/main/scripts/install.sh "
    "| bash -s -- --klipper ~/klipper --klippy-env ~/klippy-env. Then add "
    "[mcu cartographer] (serial: for USB, canbus_uuid: for CAN) and [cartographer] "
    "with mcu: cartographer."
)
_CARTO_UPDATE = (
    "cd ~ && git clone https://github.com/Cartographer3D/cartographer_firmware.git; "
    "cd ~/cartographer_firmware && ./fw_update.sh --update. Use --switch-to-can or "
    "--switch-to-usb on V3/V4 to change protocol at 1M, 500k or 250k baud."
)
_CARTO_COMMON_NOTE = (
    "Operates at 5 V only; 24 V will damage the probe. Mount the coil 2.6 to 3 mm "
    "above the nozzle tip. Measure x_offset and y_offset on the machine; the value "
    "shown is a starting point. Set homing_retract_dist: 0 on stepper_z."
)


def _carto(
    probe_id: str,
    version: str,
    connection: str,
    mcu: str,
    note: str,
    supported: bool = True,
    reason: str = "",
) -> Probe:
    if connection == "CAN":
        setup = _CARTO_PLUGIN.replace(
            "(serial: for USB, canbus_uuid: for CAN)",
            "(canbus_uuid: from scripts/canbus_query.py can0)",
        )
    else:
        setup = _CARTO_PLUGIN.replace(
            "(serial: for USB, canbus_uuid: for CAN)",
            "(serial: /dev/serial/by-id/usb-Cartographer_...-if00; restart_method: command)",
        )
    return Probe(
        id=probe_id,
        label=f"Cartographer {version} eddy probe ({connection})",
        family="cartographer",
        version=version,
        connection=connection,
        mcu=mcu,
        pin_prefix="",
        x_offset=0.0,
        y_offset=21.1,
        z_offset=0.0,
        speed=5.0,
        samples=3,
        sample_retract_dist=2.0,
        samples_tolerance=0.05,
        samples_tolerance_retries=5,
        section="cartographer",
        homing_retract_zero=True,
        supported=supported,
        reason=reason,
        note=(_CARTO_COMMON_NOTE + " " + note).strip(),
        plugin="cartographer3d-plugin" if supported else "cartographer-klipper (legacy)",
        setup=setup,
        firmware_update=_CARTO_UPDATE if supported else "Archived; current firmware does not support V1.",
    )


def _beacon(probe_id: str, version: str, note: str) -> Probe:
    setup = (
        "Install beacon_klipper on the Klipper host: git clone "
        "https://github.com/beacon3d/beacon_klipper.git && ./beacon_klipper/install.sh. "
        "Then add [beacon] with serial: /dev/serial/by-id/usb-Beacon_Beacon_<rev>_...-if00, "
        "x_offset, y_offset and trigger_distance: 2. Set homing_retract_dist: 0 on stepper_z."
    )
    return Probe(
        id=probe_id,
        label=f"Beacon {version} eddy probe (USB)",
        family="beacon",
        version=version,
        connection="USB",
        mcu="Beacon board (own firmware)",
        pin_prefix="",
        x_offset=0.0,
        y_offset=0.0,
        z_offset=0.0,
        speed=5.0,
        samples=3,
        sample_retract_dist=2.0,
        samples_tolerance=0.05,
        samples_tolerance_retries=5,
        section="beacon",
        homing_retract_zero=True,
        note=(
            "USB only; Beacon has no CAN version. Needs a conductive bed surface 400 um "
            "or thicker and must not be hot-plugged. Do not use a BTT Pi or BTT Manta "
            "without an inline USB hub. " + note
        ).strip(),
        plugin="beacon_klipper",
        setup=setup,
        firmware_update=(
            "cd ~/beacon_klipper && ./update_firmware.py update all (the installer "
            "also updates the probe firmware); restart Klipper after."
        ),
    )


PROBES: dict[str, Probe] = {
    "omron_d2f01": Probe(
        id="omron_d2f01",
        label="Stock YUDX Omron D2F-01 microswitch",
        family="omron",
        version="D2F-01",
        connection="wired switch",
        mcu="Tool-Lite or mainboard pin",
        pin_prefix="^",
        x_offset=3.0,
        y_offset=12.0,
        z_offset=0.0,
        speed=5.0,
        samples=3,
        sample_retract_dist=2.0,
        samples_tolerance=0.05,
        samples_tolerance_retries=5,
        section="probe",
        note=(
            "Wired normally closed with a pull-up. The switch button sits above "
            "the nozzle: never home Z, level the bed or run a mesh with a tool mounted."
        ),
    ),
    "cartographer_v1": _carto(
        "cartographer_v1",
        "V1",
        "USB",
        "RP2040",
        "V1 is USB only, uses the archived cartographer-klipper plugin and is not "
        "supported by the current Cartographer plugin or firmware.",
        supported=False,
        reason="Cartographer V1 (RP2040, USB only) is archived and not supported by the current plugin or firmware",
    ),
    "cartographer_v2_usb": _carto(
        "cartographer_v2_usb", "V2", "USB", "STM32F042",
        "V2 was sold as a separate USB version; it uses the v2-v3 firmware files.",
    ),
    "cartographer_v2_can": _carto(
        "cartographer_v2_can", "V2", "CAN", "STM32F042",
        "V2 CAN was sold pre-2024 with CAN termination disabled by default; it uses "
        "the v2-v3 firmware files.",
    ),
    "cartographer_v3_usb": _carto(
        "cartographer_v3_usb", "V3", "USB", "STM32F042",
        "V3 (Standard, Low Profile or Right Angle) is USB/CAN switchable by firmware.",
    ),
    "cartographer_v3_can": _carto(
        "cartographer_v3_can", "V3", "CAN", "STM32F042",
        "V3 CAN termination is enabled on the lis2dw version and disabled on the "
        "ADXL345 version; CAN speed default 1 Mbit/s.",
    ),
    "cartographer_v4_usb": _carto(
        "cartographer_v4_usb", "V4", "USB", "STM32G431",
        "V4/V4.2 is a single PCB and ships with USB firmware; V4.2 has the same "
        "STM32G431 MCU, USB/CAN switchable, termination disabled.",
    ),
    "cartographer_v4_can": _carto(
        "cartographer_v4_can", "V4", "CAN", "STM32G431",
        "V4/V4.2 is a single PCB and ships with USB firmware; switch to CAN with "
        "fw_update.sh --switch-to-can. Termination is disabled; CAN speed 1 Mbit/s.",
    ),
    "beacon_revd": _beacon(
        "beacon_revd", "RevD",
        "RevD uses the normal USB cable for Normal/Right Angle mounts and the "
        "low-profile cable for the Low Profile mount; the two cables are not interchangeable.",
    ),
    "beacon_revh": _beacon(
        "beacon_revh", "RevH",
        "RevH adds an onboard high-temperature accelerometer and uses the "
        "low-profile USB cable for every mount.",
    ),
}

PROBE_ALIASES: dict[str, str] = {
    "cartographer": "cartographer_v4_usb",
    "cartographer_v4": "cartographer_v4_usb",
    "beacon": "beacon_revh",
}


def resolve_probe(probe_id: str) -> Probe | None:
    """Return the catalog probe for an id or a known short alias."""
    return PROBES.get(PROBE_ALIASES.get(probe_id, probe_id))


def firmware_to_dict(item: FirmwareOption) -> dict[str, str]:
    return {
        "id": item.id,
        "label": item.label,
        "mcu": item.mcu,
        "bootloader": item.bootloader,
        "clock": item.clock,
        "interface": item.interface,
        "note": item.note,
        "flash": item.flash,
    }
