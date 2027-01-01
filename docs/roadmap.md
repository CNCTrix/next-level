# Next Level roadmap

Last updated: 2027-01-01.

## M0 — Foundation (done)

- [x] Repository structure, README, architecture and roadmap
- [x] Typed build specification (`src/yudx_next/spec.py`)
- [x] Safety rules from current findings (`src/yudx_next/rules.py`)
- [x] CLI `yudx-next validate` and `yudx-next plan`
- [x] Unit tests and GitHub Actions CI
- [ ] Reference build sheet approved by the user

## M1 — Unified config generator (in progress)

- [x] Machine `printer.cfg` and `essential_macros.cfg` from the build spec
- [x] Extruder/tool files (`tool_0.cfg`..`tool_7.cfg`) and toolchanger
      includes with the YUDX values
- [x] Wiring and BOM generation: `WIRING_AND_BOM.md` has the mainboard and
      carriage pinout, heater-board wiring for one Pulsar3D Hydra or four
      Micro 4 boards, all USB-to-CAN adapter options from the catalog, fuses,
      24 V supply sizing and grounding rules
- [x] Board, carriage and probe catalog with firmware/flashing data in one
      data set: 19 mainboards from yudx-klipper-config-gen, Hydra and 4 x Mellow
      Micro 4 V1.0 heater boards, Tool-Lite CAN, Omron, Cartographer V1-V4
      (USB/CAN) and Beacon RevD/RevH (USB), plus CAN adapters
- [x] `yudx-next generate` writes a complete bundle with manifest
- [x] Klippy batch test runs the generated bundles in CI (virtual MCU):
      CI job `klippy` runs the Hydra reference spec and the Micro 4 spec with
      `tools/run_bundle_klippy_test.sh`

## M2 — Runtime and calibration

- [ ] Migrate the proven `yudx-klipper` macros into the runtime package
      (the M1 bundle already carries the shared `01_core.cfg`..`08_compat.cfg`
      macros as package templates)
- [ ] Keep Y-first homing, cold latch moves and Omron guards; add eddy-probe
      runtime planning and calibration guards (Cartographer V2-V4 and Beacon
      RevD/RevH config generation is in M1)
- [ ] Add BBox YUDX ooze controls (`unretract_during_dock_delta`,
      `unretract_over_nozzle_stop`) in our own runtime
- [ ] Machine-readable calibration state and guided checks

## M3 — Modern web UI and installer

- [ ] Static web wizard sharing the same JSON build spec (no backend)
- [ ] Setup checklist with live findings from `rules.py`
- [ ] Calibration wizards: docks, tool offsets, Z switch/nozzle probe
- [ ] Optional Klipper extension API and panel, inspired by BBox-Launchpad
- [ ] Installer helper for Klipper/Moonraker hosts (KIAUH-friendly)

## M4 — Release and migration

- [ ] Parity matrix against `yudx-klipper` and `yudx-klipper-config-gen`
- [ ] Migration guide from existing configs and from BBox-Launchpad
- [ ] Tagged release, changelog and signed source archive
- [ ] Physical validation checklist for builders

## Open decisions

- Runtime form: pure macro package first, optional Python extension later.
- Web UI technology: static HTML/CSS/JS with Pyodide for parity with the
  current browser wizard, or a compiled frontend if the UI grows.
- Probe strategy: Omron D2F-01 default; Cartographer V2-V4 (USB/CAN) and
  Beacon RevD/RevH (USB) are catalog options; V1 is archived.
- How long the old CNCTrix repositories stay maintained after parity.
