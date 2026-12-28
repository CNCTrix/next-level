# Next Level — YUDX toolchanger platform

Next Level is the unified engineering repository for the YUDX 8-tool changer
system. It brings the machine configuration, toolchanger runtime, calibration,
build documentation and web UI into one place. The existing repositories stay
the reference for proven behaviour until this repository reaches parity.

**Status:** M0 foundation. The typed build spec, safety rules, CLI and CI are
working. Config generation and the web UI come next (see
[docs/roadmap.md](docs/roadmap.md)).

## What works today

- **Build spec** (`examples/reference_corexy_350.json`): one JSON file defines
  the printer, boards, tools, docks, probe and runtime.
- **Validation rules** (`src/yudx_next/rules.py`): catches missing or low
  `max_extrude_cross_section` for BBox YUDX retract moves, docks outside the
  bed, Y homing toward the docks, missing Y-first homing, cold latch
  `min_extrude_temp` mistakes, wrong tool/dock counts and unknown probes.
- **Planner**: writes `build-plan.json` and `BUILD_SHEET.md` with the computed
  extrusion limit and findings.
- **Virtual Klippy tests** for BBox-Launchpad under `tests/bbox_klippy/`.

## Quick start

```bash
python -m pip install -e .
yudx-next validate examples/reference_corexy_350.json
yudx-next plan examples/reference_corexy_350.json --out out/reference
python -m unittest discover -s tests -v
```

Without installing, run `PYTHONPATH=src python -m yudx_next validate ...`.

## Repository layout

| Path | Contents |
|---|---|
| `src/yudx_next/` | Core package: `spec.py`, `rules.py`, `plan.py`, `cli.py` |
| `examples/` | Reference build spec |
| `tests/` | Unit tests and the `bbox_klippy` virtual test fixture |
| `tools/` | BBox-Launchpad template checker and Klippy batch runner |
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

Research started 2026-12-28. M0 is a planner and validator: it does not write
Klipper configuration files yet. Nothing has run on a physical printer.

## Related CNCTrix repositories

- [CNCTrix/yudx-klipper](https://github.com/CNCTrix/yudx-klipper)
- [CNCTrix/yudx-klipper-config-gen](https://github.com/CNCTrix/yudx-klipper-config-gen)
- [CNCTrix/yudx-config-gen](https://github.com/CNCTrix/yudx-config-gen) (archived)
- [CNCTrix/CNCTrix](https://github.com/CNCTrix/CNCTrix)

The mechanical YUDX design lives upstream in
[dumplinglab/YUDX-tool-changer](https://github.com/dumplinglab/YUDX-tool-changer).
