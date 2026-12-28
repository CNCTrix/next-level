# Next Level — YUDX toolchanger research hub

This repository is the planning and reference hub for the next stage of the
YUDX toolchanger projects. It collects comparisons, calibration notes and test
results. It does not copy code from the source repositories: each source stays
in its own repository under its own licence.

## Source repositories

| Repository | What it gives | Licence |
|---|---|---|
| [CNCTrix/yudx-klipper](https://github.com/CNCTrix/yudx-klipper) | Klipper side for YUDX: 8 tools, board sets, wiring, BOM, config converter, macros | GPL-3.0 |
| [CNCTrix/yudx-klipper-config-gen](https://github.com/CNCTrix/yudx-klipper-config-gen) | Machine-side `printer.cfg` generator (printer, probe, wiring, verify checklist) | GPL-3.0 |
| [sakitume/BBox-Launchpad](https://github.com/sakitume/BBox-Launchpad) | Klipper extension and web panel for toolchangers, including YUDX | GPL-3.0 extras, MIT UI |
| [DraftShift/CableManagement](https://github.com/DraftShift/CableManagement) | Toolchanger cable management, umbilical and backpack projects | GPL-3.0 |
| [DraftShift/StealthChanger](https://github.com/DraftShift/StealthChanger) | StealthChanger toolchanger hardware and configuration | GPL-3.0 |
| [fluidd-core/fluidd](https://github.com/fluidd-core/fluidd) | Fluidd Klipper web UI | GPL-3.0 |
| [Klipper3d/klipper](https://github.com/Klipper3d/klipper) | Klipper firmware | GPL-3.0 |
| [dw-0/kiauh](https://github.com/dw-0/kiauh) | KIAUH installer for Klipper and helpers | GPL-3.0 |
| [KalicoCrew/kalico](https://github.com/KalicoCrew/kalico) | Kalico, a Klipper fork | Check repository |
| [jschuh/klipper-macros](https://github.com/jschuh/klipper-macros) | Collection of Klipper macros | GPL-3.0 |
| [Arksine/katapult](https://github.com/Arksine/katapult) | Bootloader for Klipper boards | GPL-3.0 |
| [julianschill/klipper-led_effect](https://github.com/julianschill/klipper-led_effect) | LED effects plugin for Klipper | Check repository |

Related reading:

- [stealthchanger.com](https://stealthchanger.com/) — StealthChanger and
  DraftShift documentation, including cable management, toolheads and
  calibration tools.
- [Calibration tools](https://stealthchanger.com/hardware/calibration_tools/) —
  Sexball probe, Nudge, and the community Axiscope and camera options.
- [Axiscope camera usermod](https://stealthchanger.com/hardware/guides/usermods/N3MI%20-%20axiscope/) —
  XY nozzle alignment camera (OV9726 module).

## Documents

- [Motion values comparison](docs/motion-values.md) — dock, gear, speed and
  probe values in `yudx-klipper`, `yudx-klipper-config-gen` and BBox-Launchpad.
- [Calibration comparison](docs/calibration-comparison.md) — calibration flows
  and tips in the same projects, plus StealthChanger tools.
- [BBox-Launchpad WSL test](docs/bbox-launchpad-wsl-test.md) — installer test,
  and Klippy batch test of the configs and Python extras on a virtual YUDX
  printer with 8 tools (what loads and what fails).
- [Directions and open questions](docs/ideas.md) — Cartographer V4 housing,
  Axiscope camera alignment, and how to use BBox-Launchpad.

## Status

Research start: 2026-12-28. No source repository was changed. Nothing has run on
a physical printer.

## Related CNCTrix repositories

- [CNCTrix/CNCTrix](https://github.com/CNCTrix/CNCTrix) — profile and shared
  agent rules.
- [CNCTrix/yudx-klipper](https://github.com/CNCTrix/yudx-klipper)
- [CNCTrix/yudx-klipper-config-gen](https://github.com/CNCTrix/yudx-klipper-config-gen)

The mechanical YUDX design lives upstream in
[dumplinglab/YUDX-tool-changer](https://github.com/dumplinglab/YUDX-tool-changer).
