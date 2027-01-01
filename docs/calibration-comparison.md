# Calibration comparison

Compared on 2026-12-28 from:

- `CNCTrix/yudx-klipper`: `docs/offset-calibration.md`, `docs/first-change.md`,
  `toolchanger/02_setup.cfg`, `optional/calibration.cfg.example`.
- `CNCTrix/yudx-klipper-config-gen`: `README.md`, generated `VERIFY.md`.
- `sakitume/BBox-Launchpad`: `README.md`, `bbox_toolchanger/*.cfg`,
  `bbox_toolchanger_impl.py`, `z-setup-guide.md`.
- `stealthchanger.com` calibration tools and Axiscope pages.

## Step-by-step flow

| Job | yudx-klipper | yudx-klipper-config-gen | BBox-Launchpad |
|---|---|---|---|
| Initial settings | `configure.py` writes board, pins, dock row; `printer_snippet.txt` | `printer.cfg` with probe and pin choices, plus `VERIFY.md` checklist | Setup > Checklist in the web panel; saves into `bt_config/bt_customize.cfg` |
| Dock positions | `SET_DOCK_ROW X=… Y=… Z=… PITCH=…` for the row; `SET_DOCK TOOL=n X=… Y=…` for one dock; a change is refused until set | — (machine only) | Dock Calibrate wizard (`BT_CALIBRATE_DOCK`, with `AUTO` using `dock_pitch_x`); slow undock test; `BT_TEST_CYCLE` / `BT_TEST_CHANGE` |
| Z reference | Omron D2F-01 NC switch as `[probe]`; `z_offset` is **negative**; T0 paper method in `docs/offset-calibration.md`; no `PROBE_CALIBRATE`; `position_min: -5`; no hotend during Z home, QGL/Z tilt or bed mesh | Probe profile (incl. stock Omron with starting X 3, Y 12); user measures offsets and `z_offset` | Z switch (`max_refine`): `BT_CALIBRATE_Z_SWITCH`, `BT_REFINE_Z`; guards probing with a tool mounted; `z_switch_x/y` one bed point; `z_refine_max_correction` 0.5 mm. Nozzle probe can also calibrate the bed probe `z_offset` (`BT_NOZZLE_PROBE_PROBE_Z`, `trigger_to_bottom_z` 0.25) |
| XY / Z tool offsets | Sexball: T1-T7 relative to T0; `SAVE_TOOL_OFFSET TOOL=n X=… Y=… Z=…`; stored in `variables.cfg`; `SET_GCODE_OFFSET` on change; trim with `SET_TOOL_Z_ADJUST` | — | 1) Nozzle probe: `BT_NOZZLE_PROBE_BASELINE`, `BT_NOZZLE_PROBE_CALIBRATE TOOL=n` (or `_ALL`), saves via `BT_SAVE_TOOL_OFFSET`. 2) Eddy/camera hybrid: `ZPROBE_TOOL_OFFSET`, `BT_SAVE_TOOL_EDDY_BASELINE`, `BT_EDDY_CALIBRATE`; stores `tool_offsets` and `tool_eddy` baselines in `bt_tool_offsets.cfg`. 3) Manual `BT_SAVE_TOOL_OFFSET` |
| Tool-change checks | `TEST_DOCK TOOL=n DRY=1` then real; `TEST_ALL_TOOLS`; `TOOLCHANGE_DEMO SAMPLES=20`; `TOOL_ALIGN_START/DONE` for a dock | — | `BT_TEST_TOOL`, `BT_TEST_CYCLE`, `BT_TEST_CHANGE`; slow undock wizard (homes XY if needed after M84) |
| Wipe | `SET_WIPE_POS TOOL=n X=… Y=… DIR=Y-`; skipped with a message until set | — | Setup > Modules writes the nozzle-wipe brush rectangle; `BT_NOZZLE_WIPE` |
| Tool detect | Not used (`has_hall_sensor` False) | — | `[gcode_button tool_detect]` confirmed on every load/unload; wizard `BT_TOOL_DETECT`; `none` allows running without one (failures not detected) |
| Heaters / fans | `_TCH_POWER_STATUS`, heater budget in tool files, `PID_CALIBRATE` in validation doc | Heater and thermistor per board set config | Setup > Hotend Tools: configure and test each heater (`BT_HEATER_TEST`), fan test (`BT_TEST_FAN`), fan location (`on_tool` vs `toolhead` with dock fans) |
| Filament / spool | Spoolman macros; Orca `TOOLS_ORDER` | — | Tool assignment / filament remap (`BT_SET_TOOL_MAP`, `BT_SET_GATE_MAP`); prime only the tools used (`BT_PRIME_TOOLS`); `BT_TEMP_HOLD` |
| Safety guards | `START_PRINT` refuses while a tool is mounted; no hotend rule for Z homing; `TOOLCHANGER_STATUS` shows `current=T-1` | `VERIFY.md` commissioning checklist | Tool-presence guards on probe/home commands; `BT_SENSOR_BYPASS` (test only); `BT_TOOL_PROTECTION`; `BT_CHECK_CONFIG` |
| External calibration hooks | `optional/calibration.cfg.example` calls viesturz `CALIBRATE_TOOL_OFFSETS`, klipper-toolchanger-easy `CALIBRATE_ALL_OFFSETS`, PrintStructor Nudge/Beacon, or a custom `TOOL_Z_CALIBRATE` | — | Built-in Python helpers (nozzle probe, eddy, dock calibration) plus panel wizards |

## Calibration tips worth keeping

From `yudx-klipper`:

- Never home Z, run QGL/Z tilt or mesh with a hotend mounted. The Omron sits
  above the nozzle tip. Park the tool and check `current=T-1`.
- Measure the positive paper gap and store `z_offset` with a minus sign; do not
  use `PROBE_CALIBRATE` with the Omron.
- Rebuild the bed mesh after changing `z_offset`.
- Clear old saved offsets before re-measuring a tool; always pass X, Y and Z to
  `SAVE_TOOL_OFFSET`.
- Use `TOOL_ALIGN_START` / `TOOL_ALIGN_DONE` when a dock needs to be set from
  the carriage position.
- Lower speeds for the first change; test a dry dock first; run `TEST_ALL_TOOLS`
  after changing any dock.
- Extra travel retraction can open the gears: keep `retract_dist` at 1 mm.
- Heater power limits: Hydra 2 ramps / 100 W soft / 115 W hard; Micro 4
  4 ramps / 200 W soft / 220 W hard (two boards, four heaters, at a time).

From `yudx-klipper-config-gen`:

- The generated `VERIFY.md` is a commissioning checklist; probe offsets and
  `z_offset` still need measurement on the printer.
- Stock Omron starting offsets X 3, Y 12 come from upstream and are a starting
  point only.

From BBox-Launchpad:

- The Setup > Checklist page lists every missing item and links to the page
  that fixes it. Changes are saved to `bt_config/` and Klipper restarts when
  needed.
- Test each heater separately; if the test fails, check the pin and wiring.
- Calibrate a dock position, run a slow undock test, then a full cycle test.
- Use a tool-detect switch if the machine has one; without it a failed pickup
  or drop-off is not detected.
- During a print the closing unretract can be shortened
  (`unretract_during_dock_delta`) to reduce oozing; prime tower purge covers the
  difference. Do not change the full unretract for unloads or outside prints.
- `unretract_over_nozzle_stop` 1 closes the gears over the nozzle stop to catch
  ooze before leaving the dock.
- Camera + eddy hybrid: the camera finds the nozzle bore, the eddy sensor the
  centre of mass. After one camera sync, later checks need only the eddy sensor.
  Store the eddy baseline together with the offset; T0 is measured first and
  last to correct drift; a nozzle change invalidates its baseline.
- Z switch: one bed spot for `z_switch_x/y`, same as `[bed_mesh]
  zero_reference_position`; `[probe] z_offset` is only valid at that spot.
- A `[stepper_z]` with `probe:z_virtual_endstop` gets no `max_refine` behaviour
  and `BT_CHECK_CONFIG` warns. This is the current YUDX pattern, so replacing
  the Omron with a Cartographer needs a deliberate probe strategy.
- Keep `z_switch_retract` 5 mm and approach speed 10 mm/s unless tests say
  otherwise; `BT_REFINE_Z` refuses corrections above 0.5 mm.

From stealthchanger.com:

- Calibration tools: Sexball probe, Nudge multi-axis probe, Axiscope XY
  alignment camera (OV9726 module), and calibration prints.
- Axiscope is a community usermod for XY nozzle alignment — the same idea the
  user proposed for this project.

## Key difference

BBox-Launchpad automates calibration in a Python extension and web panel. Our
`yudx-klipper` stays macro-based with manual saved-variable commands and
optional hooks to external tools. BBox's nozzle probe, eddy baselines and Z
switch guards are the closest reference for the planned Cartographer V4 and
camera alignment work.
