# Progress — Next Level (YUDX platform)

Current state only. History is in git.

## Tech stack

- Python 3.11+ standard library core, package `yudx-next`, CLI `yudx-next`
- JSON build spec as the single source of truth
- GitHub Actions CI (Ubuntu + Windows) with a virtual Klippy batch-test job;
  local Klippy runs in WSL2 (see `docs/bbox-launchpad-wsl-test.md`)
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
- Hardware catalog `src/yudx_next/catalog.py` + `data/*.json`: all 19
  mainboards from CNCTrix/yudx-klipper-config-gen (pins, firmware options,
  CAN notes), Pulsar3D Hydra and 4 x Mellow Fly Micro 4 V1.0 heater boards,
  Fly Tool-Lite CAN carriage, Omron D2F-01, Cartographer V1 (archived) and
  V2/V3/V4 USB/CAN variants, Beacon RevD/RevH (USB), CAN adapters, and
  firmware/flash notes. `yudx-next catalog [--json]` lists them all.
- `yudx-next generate` (`src/yudx_next/generate.py`) writes a complete bundle
  for any catalog mainboard, Hydra or Micro 4 heater boards, Tool-Lite CAN and
  an Omron, Cartographer or Beacon probe: `printer.cfg`, `essential_macros.cfg`,
  `toolchanger/00_config.cfg`, `toolchanger/tool_0..7.cfg`, shared macros
  `01_core.cfg`..`08_compat.cfg`, `manifest.json` with hashes, findings,
  computed limits, firmware/flash data and board ID placeholders, and
  `WIRING_AND_BOM.md` (`src/yudx_next/wiring.py`): mainboard and carriage
  pinout, heater-board wiring for one Pulsar3D Hydra or four Micro 4 boards,
  parts list, all six catalog USB-to-CAN adapters (BTT U2C, FLY-UTOC 1,
  FLY-UTOC 3, FYSETC UCAN, PiCAN, ToqueCAN; the last three marked unverified),
  fuses, 24 V supply sizing and grounding rules.
- Micro 4 copy matches CNCTrix/yudx-klipper R264: scheduler `max_ramping 4`,
  `max_watts 200`, `hard_watts 220`; the generated bundle rewrites the Hydra
  120 W text and the README and calibration notes quote the two-board limits.
- Generated reference config values: `max_extrude_cross_section: 5`,
  `min_extrude_temp: 0`, `max_temp: 270`, Y homes at min (`position_endstop: 0`),
  `[homing_override]` homes Y then X then Z, docks at Y=340 with 28 mm
  clearance and Y+ push, Omron on `^toolhead:gpio22`.
- Unit tests: 63 pass locally (`PYTHONPATH=src python -m unittest discover -s tests -v`).
- Generated reference bundle passes the Klippy batch test:
  `tools/run_bundle_klippy_test.sh` -> `All 1 test cases passed`, rc=0.
  CI job `klippy` runs it on every push with `tests/bundle_klippy/bundle.test`.
- Micro 4 bundle (`examples/micro4_corexy_350.json`) passes the same batch
  test with `tests/bundle_klippy/micro4.test`; the four heater boards use the
  RP2040 dictionary. CI job `klippy` runs it on every push, so the two-board
  scheduler copy (max_ramping 4, 200 W soft, 220 W hard) is checked
  automatically. The runner takes optional Klipper folder, dictionary folder,
  spec and test file arguments.
  The test loads the MCUs with dictionaries, runs the config check,
  sets a dock row, dry-runs `TEST_DOCK`, runs `CHANGE_TOOL` T1/T0/T7/park and
  prints status.

## Verified limits

- The generator covers corexy and 8 tools. Cartographer and Beacon configs
  need their third-party host plugins and are not loaded in the mainline
  Klippy batch test (Omron reference only). `WIRING_AND_BOM.md` is a wiring
  plan and parts list only: no heat, current, CAN or fuse measurement exists.
  The Klippy batch test uses virtual MCUs only; no heat, motion, CAN wiring or
  fuse behavior is simulated.
- Nothing has run on physical hardware.
- Klipper default `max_extrude_cross_section` is 0.64 mm² for a 0.4 mm nozzle;
  BBox YUDX retract of 8 mm over the 15 mm approach needs 1.283 mm² and the
  12 mm ceiling needs 1.924 mm² at 1.75 mm filament. Current tool templates and
  the generator use 5.0 (enough).

## Exact next step

M1 in `docs/roadmap.md` is done except user approval of the reference build
sheet. Next: start M2 (BBox YUDX ooze controls and calibration state in our own
runtime) and check the generated `WIRING_AND_BOM.md` with the user.
