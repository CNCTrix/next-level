# Next Level — YUDX toolchanger platform

Next Level is the unified engineering repository for the YUDX 8-tool changer
system. It brings the machine configuration, toolchanger runtime, calibration,
build documentation and web UI into one place. The existing repositories stay
the reference for proven behaviour until this repository reaches parity.

**Status:** M0 foundation plus the M1 generator and hardware catalog.
`yudx-next validate`, `plan`, `generate` and `catalog` work. The catalog covers
all 19 mainboards from `CNCTrix/yudx-klipper-config-gen`, the Pulsar3D Hydra
and 4 x Mellow Fly Micro 4 V1.0 heater boards, the Mellow Fly Tool-Lite CAN
carriage, the Omron D2F-01 switch, and all Cartographer (V1-V4, USB/CAN) and
Beacon (RevD/RevH, USB) probes, with firmware and flashing notes. The generated
reference and Micro 4 bundles load and run in the Klipper batch test harness,
locally in WSL and in CI. The generated
bundle includes a wiring plan and parts list. The web UI and runtime
extensions come next (see [docs/roadmap.md](docs/roadmap.md)).

## What works today

- **Build spec** (`examples/reference_corexy_350.json`): one JSON file defines
  the printer, boards, tools, docks, probe and runtime.
- **Validation rules** (`src/yudx_next/rules.py`): catches missing or low
  `max_extrude_cross_section` for BBox YUDX retract moves, docks outside the
  bed, Y homing toward the docks, missing Y-first homing, cold latch
  `min_extrude_temp` mistakes, wrong tool/dock counts and unknown probes.
- **Planner**: writes `build-plan.json` and `BUILD_SHEET.md` with the computed
  extrusion limit and findings.
- **Hardware catalog** (`src/yudx_next/catalog.py`, `data/*.json`):
  - 19 mainboards copied from `CNCTrix/yudx-klipper-config-gen`, each with pin
    map, firmware options (MCU, bootloader, clock) and flashing notes.
  - Heater boards: Pulsar3D Hydra (one USB board, 8 tool rows) and 4 x Mellow
    Fly Micro 4 V1.0 (four USB boards, two tool rows each, 4 chained RGBW LEDs).
  - Carriage: Mellow Fly Tool-Lite CAN (CAN only; Type-C port is for flashing).
  - Probes: Omron D2F-01 switch; Cartographer V1 (USB, archived), V2/V3/V4
    (USB and CAN variants), Beacon RevD/RevH (USB only).
  - CAN adapters from `yudx-klipper-config-gen` and probe firmware update notes.
  - `yudx-next catalog [--json]` lists every board, probe and flashing note.
- **Generator** (`src/yudx_next/generate.py`): turns a valid spec into a
  complete Klipper config bundle for any catalog mainboard, the Hydra or four
  Micro 4 heater boards, the Tool-Lite CAN carriage and an Omron, Cartographer
  or Beacon probe:
  - `printer.cfg` — mainboard motion and bed pins, QGL, Y-first homing override,
    G32/PARK and the includes.
  - `essential_macros.cfg` — `[bed_mesh]` and input-shaper starter notes.
  - `toolchanger/00_config.cfg` — mainboard, heater-board and carriage MCUs,
    fans, probe section, dock LEDs and the toolchanger settings from the spec.
  - `toolchanger/tool_0.cfg`..`tool_7.cfg` — shared extruder, 8 heaters,
    `max_extrude_cross_section`, `min_extrude_temp: 0`, dock fans and `Tn`.
  - `toolchanger/01_core.cfg`..`08_compat.cfg` — the proven YUDX macros ported
    from CNCTrix/yudx-klipper; the Micro 4 copy sets the two-board scheduler
    (`max_ramping 4`, 200 W soft, 220 W hard, for the 360 W / 15 A supply).
  - `manifest.json` — file hashes, findings, computed limits, hardware labels,
    firmware/flash data and the board ID placeholders the builder must replace.
  - `WIRING_AND_BOM.md` — wiring plan and parts list for the selected hardware:
    mainboard and carriage pinout, heater-board wiring for one Pulsar3D Hydra
    or four Micro 4 boards, every USB-to-CAN adapter option from the catalog,
    fuses, 24 V supply sizing and grounding rules.
- **Virtual Klippy tests** for BBox-Launchpad (`tests/bbox_klippy/`) and for
  generated bundles (`tests/bundle_klippy/`): the Hydra reference build and the
  four-Micro-4 build. CI runs both in the `klippy` job.

## Quick start

```bash
python -m pip install -e .
yudx-next validate examples/reference_corexy_350.json
yudx-next catalog
yudx-next plan examples/reference_corexy_350.json --out out/reference
yudx-next generate examples/reference_corexy_350.json --out out/reference-bundle
python -m unittest discover -s tests -v
```

Without installing, run `PYTHONPATH=src python -m yudx_next validate ...`.

To load a generated bundle in the WSL Klippy batch harness:

```bash
wsl.exe -d Ubuntu-24.04 -- bash -lc \
  'bash /mnt/g/Projects/next-level/tools/run_bundle_klippy_test.sh'
wsl.exe -d Ubuntu-24.04 -- bash -lc \
  'bash /mnt/g/Projects/next-level/tools/run_bundle_klippy_test.sh \
  "$HOME/klipper" "/mnt/g/Projects/yudx-klipper/Virtual Testing/dict" \
  /mnt/g/Projects/next-level/examples/micro4_corexy_350.json \
  /mnt/g/Projects/next-level/tests/bundle_klippy/micro4.test'
```

The runner takes optional arguments for the Klipper folder, dictionary folder,
build spec and test file. It writes a scratch copy under `/tmp/next_bundle_test`
(reference) or `/tmp/next_bundle_test_<spec>` (other specs), replaces the board
IDs with `/dev/null` and data dictionaries, then runs the config check, dock
calibration, dry dock move and T1/T0/T7 tool changes. The CI `klippy` job runs
the same script for both the Hydra reference spec and the Micro 4 spec.

## Generated bundle limits

- The generator supports `corexy` and 8 tools. It accepts every catalog
  mainboard, the Hydra or 4 x Micro 4 heater board, the Fly Tool-Lite CAN
  carriage, and the Omron D2F-01, supported Cartographer (V2-V4) and Beacon
  (RevD/RevH) probes. Cartographer V1 is listed as not supported. Other
  kinematics, runtimes or tool counts stop with a clear error.
- The bundle keeps one placeholder per board ID the build needs: the mainboard,
  each heater board (Hydra or four Micro 4), the Tool-Lite CAN UUID, and the
  Cartographer or Beacon ID when fitted. Fill them with
  `ls /dev/serial/by-id/` and `scripts/canbus_query.py`.
- Cartographer and Beacon need their host plugins (`cartographer3d-plugin`,
  `beacon_klipper`). Mainline Klipper cannot load those probe sections, so the
  virtual Klippy batch test covers the Omron reference build only.
- Set the bed thermistor type and tune PID values before heating.
- `WIRING_AND_BOM.md` is a wiring plan and parts list only: no heat, current,
  CAN or fuse measurement has run on a printer. Verify every pin and meter the
  24 V branches before power-on.
- Park the tool (`T-1`) before Z homing, QGL or bed mesh: the Omron switch sits
  above the nozzle.
- Calibrate the dock row, probe `z_offset` and tool offsets before the first
  tool change.

## Repository layout

| Path | Contents |
|---|---|
| `src/yudx_next/` | Core package: `spec.py`, `rules.py`, `plan.py`, `catalog.py`, `generate.py`, `wiring.py`, `cli.py` |
| `src/yudx_next/templates/` | Shared toolchanger macros ported from CNCTrix/yudx-klipper |
| `examples/` | Reference build spec (Hydra) and Micro 4 build spec |
| `tests/` | Unit tests plus the `bbox_klippy` and `bundle_klippy` fixtures |
| `tools/` | BBox template checker and Klippy batch runners |
| `docs/architecture.md` | Target layers, data flow and resource roles |
| `docs/roadmap.md` | Milestones M0–M4 and open decisions |
| `docs/` (research) | Motion values, calibration comparison, BBox WSL tests, ideas |

## How the resources fit

| Resource | Role |
|---|---|
| [CNCTrix/yudx-klipper](https://github.com/CNCTrix/yudx-klipper) | Proven YUDX macros, board sets, converter and virtual tests; source for the runtime layer |
| [CNCTrix/yudx-klipper-config-gen](https://github.com/CNCTrix/yudx-klipper-config-gen) | Machine config model and browser wizard; source for the generator and web UI |
| [sakitume/BBox-Launchpad](https://github.com/sakitume/BBox-Launchpad) | Reference for the Klipper extension, setup checklist, calibration wizards and ooze controls; no code copied |
| [DraftShift/StealthChanger](https://github.com/DraftShift/StealthChanger) | Hardware and calibration references (Axiscope, Sexball, Nudge) |
| [Klipper3d/klipper](https://github.com/Klipper3d/klipper) | Target runtime; generated bundles are tested against it |
| [KIAUH](https://github.com/dw-0/kiauh) / [Katapult](https://github.com/Arksine/katapult) | Install and firmware flashing references |

## Research documents

- [Motion values comparison](docs/motion-values.md)
- [Calibration comparison](docs/calibration-comparison.md)
- [BBox-Launchpad WSL test](docs/bbox-launchpad-wsl-test.md)
- [Directions and open questions](docs/ideas.md)

## Status

Research started 2026-12-28. The reference bundle loads in the virtual Klippy
batch test. Nothing has run on a physical printer.

## Related CNCTrix repositories

- [CNCTrix/yudx-klipper](https://github.com/CNCTrix/yudx-klipper)
- [CNCTrix/yudx-klipper-config-gen](https://github.com/CNCTrix/yudx-klipper-config-gen)
- [CNCTrix/yudx-config-gen](https://github.com/CNCTrix/yudx-config-gen) (archived)
- [CNCTrix/CNCTrix](https://github.com/CNCTrix/CNCTrix)

The mechanical YUDX design lives upstream in
[dumplinglab/YUDX-tool-changer](https://github.com/dumplinglab/YUDX-tool-changer).
