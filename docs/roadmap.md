# Next Level roadmap

Last updated: 2026-12-28.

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
- [ ] Wiring and BOM generation merged from the machine and toolchanger sides
- [ ] Board catalog, probe catalog and validation reasons in one data set
      (reference boards, Hydra and Omron are in `catalog.py`; more boards and
      Cartographer V4 are pending)
- [x] `yudx-next generate` writes a complete bundle with manifest
- [ ] Klippy batch test runs the generated bundle in CI (virtual MCU)
      (local WSL run passes with `tools/run_bundle_klippy_test.sh`; CI job next)

## M2 — Runtime and calibration

- [ ] Migrate the proven `yudx-klipper` macros into the runtime package
      (the M1 bundle already carries the shared `01_core.cfg`..`08_compat.cfg`
      macros as package templates)
- [ ] Keep Y-first homing, cold latch moves and Omron guards; add Cartographer
      V4 and eddy-probe planning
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
- Probe strategy: Omron D2F-01 default; Cartographer V4 as a planned option.
- How long the old CNCTrix repositories stay maintained after parity.
