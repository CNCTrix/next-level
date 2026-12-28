# Directions and open questions

## 1. Cartographer V4 instead of the Omron switch

The user is redesigning the YUDX toolhead housing to use a Cartographer V4
eddy-current probe in place of the Omron D2F-01 microswitch.

What this touches in `yudx-klipper` (to review, not yet changed):

- `[probe]` in `toolchanger/00_config.cfg`: pin, `z_offset` and probe speed.
  The Omron uses a negative `z_offset` and `position_min: -5`; a Cartographer
  has its own Klipper module, calibration flow and z reference.
- The "no hotend during Z homing, QGL/Z tilt or bed mesh" rule exists because
  the Omron sits above the nozzle tip. A Cartographer can probe with a tool
  mounted, so `START_PRINT` and the docs need a new rule.
- `docs/offset-calibration.md`, `docs/hardware.md`, `docs/upstream.md`,
  `wiring/`, `board-sets/` and `configure.py` probe options.
- `yudx-klipper-config-gen` probe list (`data/probes.json`) and `[probe]`
  rendering, if the housing changes the generated config.
- `BBox-Launchpad` already has eddy tool-offset baselines
  (`tool_eddy_N`, `tool_eddy_z_N`) and a nozzle-probe bed `z_offset`
  calibration, which is a useful reference for comparing eddy behaviour per
  tool.

## 2. Axiscope / OV9726 XY nozzle alignment camera

The user likes the Axiscope idea for XY nozzle alignment.

- Axiscope is a StealthChanger community usermod
  (https://stealthchanger.com/hardware/guides/usermods/N3MI%20-%20axiscope/).
- The module is an OV9726 camera.
- BBox-Launchpad documents a camera + eddy hybrid: the camera measures the
  nozzle bore, the eddy sensor the centre of mass; the difference is fixed per
  nozzle.
- Compare with our sexball manual flow, the `SAVE_TOOL_OFFSET` macro path and
  external hooks (Nudge, viesturz).

## 3. How to use BBox-Launchpad

BBox-Launchpad replaces `T0`-`T15`, `M104`, `M109`, `M106`, `M107` and
`TURN_OFF_HEATERS`. It does not configure heater boards, wiring or a BOM, and
it assumes a working Klipper printer with X and Y endstops and a `[printer]`
section. The two macro sets must not be active together.

Options to decide later:

- Keep BBox as reference only (current state).
- Add BBox-Launchpad as a documented alternative for builders who want the web
  panel, with the `yudx-klipper` toolchanger macros removed.
- Reuse specific ideas (nozzle probe, Z guards, ooze controls) in our macros.

## 4. Repository combination

This hub links the 12 source repositories (two CNCTrix YUDX repos, BBox-Launchpad,
DraftShift CableManagement and StealthChanger, Fluidd, Klipper, KIAUH, Kalico,
klipper-macros, Katapult, klipper-led_effect) and the StealthChanger docs. It
does not vendor their code: each keeps its own repository, history and licence.
