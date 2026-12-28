# BBox-Launchpad test in WSL2 (2026-12-28)

## Environment

- WSL2 `Ubuntu-24.04`, user `/home/rob15`.
- Klipper checkout at `~/klipper`, commit `9ef7a5b01`
  (`probe_accuracy: Move PROBE_ACCURACY to new module`), with `~/klippy-env`
  Python 3.12.
- BBox-Launchpad cloned from `https://github.com/sakitume/BBox-Launchpad` at
  `main` (2026-12-28) into a scratch directory:
  `/home/rob15/bbox-test/BBox-Launchpad`.

## What was run

1. First run of `install.sh` in the scratch directory:
   - Stopped at the preflight check: `klipper.service not found`. WSL has no
     systemd service for Klipper. No files were changed.
2. Second run with scratch paths and a stub `systemctl` that reports
   `klipper.service`:
   - `INSTALL_PATH`, `CONFIG_PATH`, `KLIPPER_PATH` and `NGINX_SITES_DIR` all
     pointed inside `/home/rob15/bbox-test`.
   - Non-interactive (no TTY), so every confirmation question returned "no".
   - Exit code 0.

## What the installer did in the scratch tree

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

## What was not touched

The real `~/klipper`, `~/klippy-env`, `~/printer_data`, `/etc/nginx` and
`moonraker.conf` were not modified. The scratch test directory is temporary.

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

## Limits of this test

- Klipper was not loaded with the BBox configs in this host test, because the
  WSL Klipper has no systemd service, no printer MCU and no full printer.cfg.
  Loading `bt_base.cfg` and the Python extras into a Klippy batch test is the
  next check to add.
- No mobile/web browser was opened, and nothing ran on printer hardware.
