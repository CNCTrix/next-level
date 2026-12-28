"""Verified hardware data used by the Next Level config generator.

M1 covers the reference build hardware: BigTreeTech Octopus V1.1 mainboard,
Pulsar3D Hydra heater board and Mellow Fly Tool-Lite CAN carriage. Pin maps
come from the CNCTrix/yudx-klipper machine data and the
CNCTrix/yudx-klipper-config-gen board catalog. Add a board here before the
generator accepts it.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Stepper:
    step_pin: str
    dir_pin: str
    enable_pin: str
    driver_pin: str | None = None
    endstop_pin: str | None = None


@dataclass(frozen=True)
class Mainboard:
    label: str
    x: Stepper
    y: Stepper
    z: tuple[Stepper, ...]
    bed_heater_pin: str
    bed_sensor_pin: str
    probe_pin: str | None = None


@dataclass(frozen=True)
class ToolPins:
    heater: str
    sensor: str
    fan: str


@dataclass(frozen=True)
class HeaterBoard:
    label: str
    mcu_name: str
    tools: tuple[ToolPins, ...]
    led_pins: tuple[str, ...]
    led_layout: str
    led_white: bool
    controller_fan_pin: str | None
    heater_budget: str


@dataclass(frozen=True)
class Carriage:
    label: str
    mcu_name: str
    e_step: str
    e_dir: str
    e_enable: str
    e_uart: str
    part_fan: str
    hotend_fan: str
    probe: str
    needs_can_uuid: bool = True


@dataclass(frozen=True)
class Probe:
    label: str
    pin_prefix: str
    x_offset: float
    y_offset: float
    z_offset: float
    speed: float
    samples: int
    sample_retract_dist: float
    samples_tolerance: float
    samples_tolerance_retries: int
    supported: bool = True
    reason: str = ""
    note: str = ""


MAINBOARDS: dict[str, Mainboard] = {
    "octopus_v1_1": Mainboard(
        label="BigTreeTech Octopus V1.1",
        x=Stepper("PF13", "!PF12", "!PF14", "PC4", "PG6"),
        y=Stepper("PG0", "!PG1", "!PF15", "PD11", "PG9"),
        z=(
            Stepper("PF11", "!PG3", "!PG5", "PC6"),
            Stepper("PG4", "PC1", "!PA0", "PC7"),
            Stepper("PF9", "!PF10", "!PG2", "PF2"),
            Stepper("PC13", "PF0", "!PF1", "PE4"),
        ),
        bed_heater_pin="PA3",
        bed_sensor_pin="PF3",
        probe_pin="PB7",
    ),
}

HEATER_BOARDS: dict[str, HeaterBoard] = {
    "pulsar3d_hydra": HeaterBoard(
        label="Pulsar3D Hydra",
        mcu_name="Hydra",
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
        led_pins=("PE0", "PE1", "PE2", "PE3", "PE4", "PE5", "PE6", "PE7"),
        led_layout="per_dock",
        led_white=False,
        controller_fan_pin="PB10",
        heater_budget="120 W (5 A fuse on the Hydra; at most two heaters ramp at once)",
    ),
}

CARRIAGES: dict[str, Carriage] = {
    "fly_tool_lite_can": Carriage(
        label="Mellow Fly Tool-Lite CAN",
        mcu_name="toolhead",
        e_step="gpio24",
        e_dir="gpio23",
        e_enable="gpio29",
        e_uart="gpio25",
        part_fan="gpio13",
        hotend_fan="gpio14",
        probe="gpio22",
    ),
}

PROBES: dict[str, Probe] = {
    "omron_d2f01": Probe(
        label="Stock YUDX Omron D2F-01 microswitch",
        pin_prefix="^",
        x_offset=3.0,
        y_offset=12.0,
        z_offset=0.0,
        speed=5.0,
        samples=3,
        sample_retract_dist=2.0,
        samples_tolerance=0.05,
        samples_tolerance_retries=5,
        note=(
            "Wired normally closed with a pull-up. The switch button sits above "
            "the nozzle: never home Z, level the bed or run a mesh with a tool mounted."
        ),
    ),
    "cartographer_v4": Probe(
        label="Cartographer V4 eddy probe",
        pin_prefix="",
        x_offset=0.0,
        y_offset=0.0,
        z_offset=0.0,
        speed=5.0,
        samples=3,
        sample_retract_dist=2.0,
        samples_tolerance=0.05,
        samples_tolerance_retries=5,
        supported=False,
        reason="Cartographer V4 lives on the carriage CAN bus; generator support is planned for M2",
    ),
}
