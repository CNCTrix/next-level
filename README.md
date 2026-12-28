# Next Level — YUDX toolchanger platform

Next Level is the unified engineering repository for the YUDX 8-tool changer
system. It brings the machine configuration, toolchanger runtime, calibration,
build documentation and web UI into one place. The existing repositories stay
the reference for proven behaviour until this repository reaches parity.

**Status:** M0 foundation plus the first M1 generator. `yudx-next validate`,
`plan` and `generate` work. The generated reference bundle loads and runs in the
Klipper batch test harness. Wiring/BOM output, the wider board catalog, the web
UI and runtime extensions come next (see [docs/roadmap.md](docs/roadmap.md)).

## What works today

- **Build spec** (`examples/reference_corexy_350.json`): one JSON file defines
  the printer, boards, tools, docks, probe and runtime.
- **Validation rules** (`src/yudx_next/rules.py`): catches missing or low
  `max_extrude_cross_section` for BBox YUDX retract moves, docks outside the
  bed, Y homing toward the docks, missing Y-first homing, cold latch
  `min_extrude_temp` mistakes, wrong tool/dock counts and unknown probes.
- **Planner**: writes `build-plan.json` and `BUILD_SHEET.md` with the computed
  extrusion limit and findings.
- **Generator** (`src/yudx_next/generate.py`): turns the reference spec into a
  complete Klipper config bundle:
  - `printer.cfg` — Octopus V1.1 motion, bed, QGL, Y-first homing override,
    G32/PARK and the includes.
  - `essential_macros.cfg` — `[bed_mesh]` and input-shaper starter notes.
  - `toolchanger/00_config.cfg` — MCUs, fans, Omron probe, dock LEDs and the
    toolchanger settings from the spec.
  - `toolchanger/tool_0.cfg`..`tool_7.cfg` — shared extruder, 8 heaters,
    `max_extrude_cross_section`, `min_extrude_temp: 0`, dock fans and `Tn`.
  - `toolchanger/01_core.cfg`..`08_compat.cfg` — the proven YUDX macros ported
    from CNCTrix/yudx-klipper.
  - `manifest.json` — file hashes, findings, computed limits, hardware labels
    and the three board ID placeholders the builder must replace.
- **Virtual Klippy tests** for BBox-Launchpad (`tests/bbox_klippy/`) and for a
  generated bundle (`tests/bundle_klippy/`).

## Quick start

```bash
python -m pip install -e .
yudx-next validate examples/reference_corexy_350.json
yudx-next plan examples/reference_corexy_350.json --out out/reference
yudx-next generate examples/reference_corexy_350.json --out out/reference-bundle
python -m unittest discover -s tests -v
```

Without installing, run `PYTHONPATH=src python -m yudx_next validate ...`.

To load the generated bundle in the WSL Klippy batch harness:

```bash
wsl.exe -d Ubuntu-24.04 -- bash -lc \
  'bash /mnt/g/Projects/next-level/tools/run_bundle_klippy_test.sh'
```

The runner writes a scratch copy under `/tmp/next_bundle_test`, replaces the
board IDs with `/dev/null` and data dictionaries, then runs the config check,
dock calibration, dry dock move and T1/T0/T7 tool changes.

## Generated bundle limits

- M1 supports the reference build hardware only: Octopus V1.1 mainboard,
  Pulsar3D Hydra heater board, Fly Tool-Lite CAN carriage, Omron D2F-01 probe,
  8 tools and `corexy` kinematics. Other specs stop with a clear error.
- The bundle keeps three placeholders: `__MAINBOARD_USB_ID__`,
  `__HYDRA_USB_ID__` and `__TOOLHEAD_CAN_UUID__`. Fill them with
  `ls /dev/serial/by-id/` and `scripts/canbus_query.py`.
- Set the bed thermistor type and tune PID values before heating.
- Park the tool (`T-1`) before Z homing, QGL or bed mesh: the Omron switch sits
  above the nozzle.
- Calibrate the dock row, probe `z_offset` and tool offsets before the first
  tool change.

## Repository layout

| Path | Contents |
|---|---|
| `src/yudx_next/` | Core package: `spec.py`, `rules.py`, `plan.py`, `catalog.py`, `generate.py`, `cli.py` |
| `src/yudx_next/templates/` | Shared toolchanger macros ported from CNCTrix/yudx-klipper |
| `examples/` | Reference build spec |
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
