# BBox-Launchpad test in WSL2 (2026-12-28)

## Environment

- WSL2 `Ubuntu-24.04`, user `/home/rob15`.
- Klipper checkout at `~/klipper`, commit `9ef7a5b01`
  (`probe_accuracy: Move PROBE_ACCURACY to new module`), with `~/klippy-env`
  Python 3.12.
- BBox-Launchpad cloned from `https://github.com/sakitume/BBox-Launchpad` at
  `main` (`3817dda v0.1.0: first beta`, 2026-12-28). The installer test used
  `/home/rob15/bbox-test/BBox-Launchpad`; the Klippy test uses
  `/home/rob15/bbox-klippy-src`.

## Installer test (scratch tree)

1. First run of `install.sh` in the scratch directory:
   - Stopped at the preflight check: `klipper.service not found`. WSL has no
     systemd service for Klipper. No files were changed.
2. Second run with scratch paths and a stub `systemctl` that reports
   `klipper.service`:
   - `INSTALL_PATH`, `CONFIG_PATH`, `KLIPPER_PATH` and `NGINX_SITES_DIR` all
     pointed inside `/home/rob15/bbox-test`.
   - Non-interactive (no TTY), so every confirmation question returned "no".
   - Exit code 0.

### What the installer did in the scratch tree

- Cloned/kept the repository at `INSTALL_PATH`.
- Symlinked three Klipper extras into `<KLIPPER_PATH>/klippy/extras/`:
  `bbox_toolchanger.py`, `bbox_toolchanger_impl.py`, `bbox_nozzle_probe.py`.
- Created `<CONFIG_PATH>/bbox_toolchanger/` with symlinks to six `.cfg` files:
  `bt_base.cfg`, `bt_utils.cfg`, `bt_zprobe.cfg`, `bt_nozzle_probe.cfg`,
  `bt_nozzle_wipe.cfg`, `bt_customize_examples.cfg`.
- Linked `<CONFIG_PATH>/bbox-ui` to the repository's `bbox-ui-dist`.
- Seeded `<CONFIG_PATH>/bt_config/bt_customize.cfg` and
  `bt_prime_tools.cfg` (no overwrite of existing files).
- With no Nginx site, `moonraker.conf` or `printer.cfg` found, it printed the
  exact blocks for: Nginx `/bbox/` location, Moonraker `[update_manager]`,
  Mainsail sidebar/webcam sections, and the `printer.cfg` include block:
  ```ini
  [include bbox_toolchanger/bt_base.cfg]
  [include bbox_toolchanger/bt_utils.cfg]
  [include bt_config/bt_customize.cfg]
  [include bt_config/bt_tool_offsets*.cfg]
  [bbox_toolchanger]
  ```
- Tried to restart Klipper through Moonraker; none was running in WSL, so it
  printed the manual restart hint. Exit code remained 0.

## Template and Python check

`python tools/check_bbox.py <BBox-Launchpad>` ran on the same clone:
44 items checked (41 gcode macro templates in `bt_base.cfg`, `bt_nozzle_probe.cfg`,
`bt_nozzle_wipe.cfg`, `bt_utils.cfg` and 3 Python extras), 0 failed.

## Klippy batch test

### Fixture and runner

- `tests/bbox_klippy/printer.cfg`: minimal Voron-style CoreXY on the STM32F103
  virtual dictionary, with a working `[extruder]`, `[fan]`, `[probe]`,
  `[heater_bed]`, `[save_variables]` and the BBox include block from the
  installer.
- `tests/bbox_klippy/bt_tools.cfg`: seven heater-only `[extruder1]`..`[extruder7]`
  sections (each only `heater_pin` and `sensor_pin`). BBox copies the other 12
  options down from `[extruder]` at startup.
- `tests/bbox_klippy/bt_customize.cfg`: 8 YUDX docks at `x_locs` 20..300,
  `dock_y: 340`, `dock_side: 'max_y'`, `retract_during_dock: 8`,
  `tool_detect: 'none'`, `hotend_fan_location: 'toolhead'`, `virtual_map`
  0..7, `[include bt_tools*.cfg]`, and BBox's generated `[homing_override]`
  block (homes Y before X).
- `tests/bbox_klippy/bbox.test`: `SET_KINEMATIC_POSITION`, `BT_STATS`,
  `BT_CHECK_CONFIG`, `M104`/`M109`/`TURN_OFF_HEATERS`, `BT_CHANGE_TOOL` 0, 1
  and -1, `T2`, `BT_TEST_TOOL TOOL=3 COUNT=1`, `BT_UNLOAD_TOOL`,
  `BT_EXPORT_SETTINGS`, `BT_STATS`.
- `tools/run_bbox_klippy_test.sh`: copies Klipper and BBox files into
  `/tmp/bbox_klippy_test` (never edits `~/klipper`, `~/printer_data` or the
  BBox clone) and runs `scripts/test_klippy.py -d <dicts> ... -v`.

Command used in WSL:

```bash
bash "/mnt/g/Projects/next-level/tools/run_bbox_klippy_test.sh" \
  /home/rob15/klipper /home/rob15/bbox-klippy-src \
  "/mnt/g/Projects/yudx-klipper/Virtual Testing/dict" [shim]
```

### Unmodified BBox: fails at startup in batch mode

The config files and all three Python extras load, `[extruder1]`..`[extruder7]`
inherit options, the MCU configures, and then the test exits with code 255:

```
WARNING:root:
Printer is not ready
The klippy host software is attempting to connect.  Please
retry in a few moments.
...
Test case /tmp/bbox_klippy_test/config/bbox.test FAILED (Error during test)!
```

Cause: `ToolLogic.__init__` calls `sync_and_init_arrays()`, which calls
`set_var('virtual_map', ...)`; `set_var()` runs `SET_GCODE_VARIABLE` before
`klippy:ready`. Klipper answers "Printer is not ready". On a normal printer
Klipper only logs this error and BBox retries the sync in its `klippy:ready`
handler. In batch mode (`is_fileinput`), Klipper's `_respond_error` treats it
as fatal and requests `error_exit`, so the whole run ends.

### With test-only `shim`: full batch passes

The runner's optional `shim` mode patches the scratch copy of
`bbox_toolchanger_impl.py` only: `set_var()` returns early while
`self.gcode.is_printer_ready` is false. It is a test workaround, not a BBox
fix.

Result: `All 1 test cases passed`, exit code 0.

What loads and runs:

- `[bbox_toolchanger]`, `bt_base.cfg`, `bt_utils.cfg`, `bt_customize.cfg`,
  `bt_tools.cfg` (via `[include bt_tools*.cfg]`) and the three extras load.
- `BT_CHECK_CONFIG`: 8 extruder heaters (`extruder`, `extruder1`..`extruder7`),
  8 docking bays, YUDX type. All seven extra extruders inherit 12 options
  (PID, thermistor type, limits, nozzle/filament size, `max_extrude_cross_section`,
  `max_extrude_only_distance`) from `[extruder]`.
- `BT_STATS` prints; `M104 S0 T0/T1`, `M109 S0` and `TURN_OFF_HEATERS` work.
- Tool changes `BT_CHANGE_TOOL TOOL=0`, `TOOL=1`, `T2` execute with full dock
  motion (`accel_toolchange` applied then restored to 3000). Stats show
  3 lifetime changes (T0, T1, T2).
- `BT_CHANGE_TOOL TOOL=-1` and `BT_UNLOAD_TOOL` run; `BT_TEST_TOOL TOOL=3
  COUNT=1` loads T3 and tries to unload it (reports "No current tool to
  unload", T3 tool-change count stays 0).
- `BT_EXPORT_SETTINGS` writes `bt_config/bt_settings_export.json`: 6 settings,
  2 dock values, 8 tools, 0 fans, 0 saved variables. `virtual_map` is listed
  as not exported.

### Findings from the test

1. **Batch startup error** (above): unmodified BBox cannot run in Klippy batch
   mode because of the pre-ready `SET_GCODE_VARIABLE`.
2. **YUDX retract needs a larger `max_extrude_cross_section`.** With
   `retract_during_dock: 8` and the default (no option), Klipper rejects the
   simultaneous dock move + retract:
   `Move exceeds maximum extrusion (0.687mm^2 vs 0.640mm^2)`. The approach move
   is shorter (15 mm for 8 mm of filament), so the required limit is higher
   still. The test sets `max_extrude_cross_section: 2.5` in `[extruder]`
   (inherited by T1..T7) and the tool changes pass. A real YUDX printer config
   needs this raised, or a smaller `retract_during_dock`.
3. **One extruder per dock.** With only `[extruder]` and 8 docks,
   `BT_CHECK_CONFIG` reports `ERROR: 1 extruder but 8 docking bays`. Adding the
   seven heater-only `[extruderN]` sections clears the error.
4. **`BT_TEST_TOOL` requires the Y-first homing setup.** Without BBox's
   generated `[homing_override]` (or the "My homing homes Y before X" tick),
   `BT_TEST_TOOL` refuses: "finish the dock setup first. BBox Launchpad can't
   tell that your homing homes Y before X ... Nothing was moved." Adding the
   generated block in `bt_customize.cfg` clears it.
5. **Config-check warnings left open in the minimal fixture** (expected, not
   failures): tool detection off; `[stepper_z]` homes on `[probe]` without a
   BBox tool check; no BBox-managed toolhead fan or dock fans; no
   `PRINT_START`/`PRINT_END` macros. These are setup items for a real printer.

### Limits of the Klippy batch test

- Virtual MCU only (`stm32f103.dict`), no physical hardware, no endstop or probe
  sampling, and no real homing: position is set with `SET_KINEMATIC_POSITION`.
- No fans, thermistors or real heaters are simulated; temperatures stay at the
  virtual values.
- `tool_detect: 'none'`, so pickup/drop-off detection is not tested.
- No web panel, Moonraker or browser was opened.

## What was not touched

The real `~/klipper`, `~/klippy-env`, `~/printer_data`, `/etc/nginx`,
`moonraker.conf` and the BBox clone were not modified. The scratch test
directory is temporary.

## What the app can do (from repository files)

- Klipper extension commands: `BT_CHANGE_TOOL`, `BT_LOAD_TOOL`, `BT_UNLOAD_TOOL`,
  `BT_RELOAD`, `BT_FORCE_TOOL_STATE`, `BT_TEST_TOOL`, `BT_TEST_CYCLE`,
  `BT_TEST_CHANGE`, `BT_STATS`, `BT_FLUSH_STATS`, `BT_SAVE_TOOL_OFFSET`,
  `BT_SAVE_TOOL_EDDY_BASELINE`, `BT_CALIBRATE_DOCK`, `BT_CHECK_CONFIG`,
  `BT_CONFIG_WRITE`, `BT_EXPORT_SETTINGS`, `BT_IMPORT_SETTINGS`, `BT_TEST_FAN`,
  `BT_HEATER_TEST`, `BT_SENSOR_BYPASS`, `BT_TOOL_PROTECTION`, `BT_MIGRATE_TOOLS`,
  `ZPROBE_TOOL_OFFSET`, `BT_HOME_Z`, `BT_SAFE_Z_LIFT`, `BT_REFINE_Z`,
  `BT_CALIBRATE_Z_SWITCH`, `BT_SAVE_Z_ENDSTOP`, `BT_SET_GATE_MAP`,
  `BT_SET_TOOL_MAP`.
- Macro commands and features: YUDX retract-latch dock sequence, BBox/CxChanger
  lateral sequence, custom dock macros, tool detect, M104/M109/M106/M107 and
  `TURN_OFF_HEATERS` overrides, nozzle probe calibration, nozzle wipe, Z switch
  refine, filament gate/virtual tool remap, prime tools, temperature hold, print
  state reset.
- Web panel (`bbox-ui-dist`): Setup pages, Checklist, Docks, Toolchanger,
  Hotend Tools, Sensors, Z Switch, Modules, Speeds & Tuning, Tool Assignment,
  calibration wizards; served at `/bbox/` and embedded in Mainsail or Fluidd.
- Built-in dock motion types: `bbox`, `yudx`, `cxchanger`, `custom`.

## Limits of the host test

- Klipper was not installed as a systemd service, so the installer's service
  restart path and Moonraker restart path were not exercised on a live host.
- No mobile/web browser was opened, and nothing ran on printer hardware.
