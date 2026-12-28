# Progress — Next Level (YUDX platform)

Current state only. History is in git.

## Tech stack

- Python 3.11+ standard library core, package `yudx-next`, CLI `yudx-next`
- JSON build spec as the single source of truth
- GitHub Actions CI (Ubuntu + Windows); virtual Klippy batch tests in WSL
  (see `docs/bbox-launchpad-wsl-test.md`)
- GPL-3.0-or-later

## What works now (M0 + first M1 part)

- Build spec model `src/yudx_next/spec.py` and reference spec
  `examples/reference_corexy_350.json`.
- Safety rules in `src/yudx_next/rules.py`: 8 tools/docks, dock layout inside
  the bed, Y homes away from docks, Y-first homing, cold latch moves,
  `min_extrude_temp: 0`, probe/type runtime checks, and the BBox YUDX
  `max_extrude_cross_section` calculation.
- `yudx-next validate` and `yudx-next plan` write `build-plan.json` and
  `BUILD_SHEET.md` (`src/yudx_next/plan.py`, `cli.py`).
- Hardware catalog `src/yudx_next/catalog.py`: Octopus V1.1, Pulsar3D Hydra
  (8 heater/thermistor/fan rows, 8 dock LEDs), Fly Tool-Lite CAN carriage and
  Omron D2F-01 probe. Unsupported boards, probes and counts are refused with
  a clear reason.
- `yudx-next generate` (`src/yudx_next/generate.py`) writes a complete bundle:
  `printer.cfg`, `essential_macros.cfg`, `toolchanger/00_config.cfg`,
  `toolchanger/tool_0..7.cfg`, shared macros `01_core.cfg`..`08_compat.cfg`
  (ported from CNCTrix/yudx-klipper) and `manifest.json` with file hashes,
  findings, computed limits and the three board ID placeholders.
- Generated reference config values: `max_extrude_cross_section: 5`,
  `min_extrude_temp: 0`, `max_temp: 270`, Y homes at min (`position_endstop: 0`),
  `[homing_override]` homes Y then X then Z, docks at Y=340 with 28 mm
  clearance and Y+ push, Omron on `^toolhead:gpio22`.
- Unit tests: 47 pass locally (`PYTHONPATH=src python -m unittest discover -s tests -v`).
- Generated reference bundle passes the WSL Klippy batch test:
  `tools/run_bundle_klippy_test.sh` -> `All 1 test cases passed`, rc=0.
  The test loads the three MCUs with dictionaries, runs the config check,
  sets a dock row, dry-runs `TEST_DOCK`, runs `CHANGE_TOOL` T1/T0/T7/park and
  prints status.

## Verified limits

- M1 covers the reference hardware and 8 tools only. Wiring/BOM output and the
  wider board catalog are not built yet. CI does not run the Klippy batch test
  yet (local WSL only).
- Nothing has run on physical hardware.
- Klipper default `max_extrude_cross_section` is 0.64 mm² for a 0.4 mm nozzle;
  BBox YUDX retract of 8 mm over the 15 mm approach needs 1.283 mm² and the
  12 mm ceiling needs 1.924 mm² at 1.75 mm filament. Current tool templates and
  the generator use 5.0 (enough).

## Exact next step

Finish M1 in `docs/roadmap.md`: add wiring/BOM generation and expand the board
catalog, then add the generated-bundle Klippy test to CI. After that start M2
(BBox YUDX ooze controls and calibration state in our own runtime).
