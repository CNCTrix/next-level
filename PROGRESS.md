# Progress — Next Level (YUDX platform)

Current state only. History is in git.

## Tech stack

- Python 3.11+ standard library core, package `yudx-next`, CLI `yudx-next`
- JSON build spec as the single source of truth
- GitHub Actions CI; virtual Klippy batch tests in WSL (see `docs/bbox-launchpad-wsl-test.md`)
- GPL-3.0-or-later

## What works now (M0)

- Build spec model `src/yudx_next/spec.py` and reference spec
  `examples/reference_corexy_350.json`.
- Safety rules in `src/yudx_next/rules.py`: 8 tools/docks, dock layout inside
  the bed, Y homes away from docks, Y-first homing, cold latch moves,
  `min_extrude_temp: 0`, probe/type runtime checks, and the BBox YUDX
  `max_extrude_cross_section` calculation.
- `yudx-next validate` and `yudx-next plan` write `build-plan.json` and
  `BUILD_SHEET.md` (`src/yudx_next/plan.py`, `cli.py`).
- Unit tests (spec, rules, plan, CLI) and CI workflow `.github/workflows/ci.yml`.
- Research docs kept: motion values, calibration comparison, BBox WSL tests,
  ideas, and the `tests/bbox_klippy/` fixture with runner.

## Verified limits

- M0 is a planner/validator only; it does not emit Klipper config files yet.
- Nothing has run on physical hardware.
- Klipper default `max_extrude_cross_section` is 0.64 mm² for a 0.4 mm nozzle;
  BBox YUDX retract of 8 mm over the 15 mm approach needs 1.283 mm² and the
  12 mm ceiling needs 1.924 mm² at 1.75 mm filament. Current `yudx-klipper`
  tool templates set 5.0 (enough).

## Exact next step

Implement M1 in `docs/roadmap.md`: add the generator that turns a validated
build spec into `printer.cfg`, `essential_macros.cfg`, toolchanger files and a
manifest, then load the generated bundle in the existing WSL Klippy batch
harness.
