# Motion values comparison

Compared on 2026-12-28 from tracked files:

- `CNCTrix/yudx-klipper`: `toolchanger/00_config.cfg` defaults, `01_core.cfg`
  motion, `docs/upstream.md`, `docs/first-change.md`.
- `CNCTrix/yudx-klipper-config-gen`: `data/printers.json`, `yudxcfg/render.py`.
- `sakitume/BBox-Launchpad` (main, 2026-12-28): `bbox_toolchanger/bt_base.cfg`,
  `bt_customize_examples.cfg`, `bbox_toolchanger_impl.py`.

## Toolchanger motion

| Setting | yudx-klipper | yudx-klipper-config-gen | BBox-Launchpad (YUDX) |
|---|---|---|---|
| Where motion lives | `toolchanger/*.cfg` macros | Not in the generator; machine side only | Klipper extra `bbox_toolchanger` plus `bt_base.cfg` macros |
| Dock X positions | `dock_origin` `{'x': 10.0, 'y': 0.0}`, `dock_pitch` `{'x': 40.0, 'y': 0.0}` (examples); per-tool `SET_DOCK` override | — | `x_locs` list, placeholder `[10000]`; `dock_pitch_x` 30.0 (signed, used by dock auto-calibration) |
| Dock Y position | One row Y from `dock_origin` | — | `dock_y` placeholder `10000` |
| Dock entry direction | `dock_direction` `Y+` (also `Y-`, `X+`, `X-`) | — | `dock_side` `min_y` / `max_y`; Y must home away from docks |
| Dock mount | `dock_mount` `frame_front_top` (also `fixed_gantry`, `flying_gantry`), `dock_position_z` | — | Not modelled; one Y row and a side |
| Dock clearance / safe offset | `dock_clearance` 50 mm | — | `dock_safe_y` -28 mm (entrance is `dock_y + safe_y`) |
| Dodge Y | None (straight approach and push) | — | `dock_dodge_y` -13 mm (position before latch engage / after latch release) |
| Lateral shift | None | — | `dock_shift_x` 3.5 mm (BBox/CxChanger only; not used by the YUDX sequence) |
| Push distance | `push_distance` 1 mm past the standoff | — | No separate push value; `dock_y` is full engagement |
| Gear open / close (E) | `extruder_open_dist` 5 mm, `extruder_close_dist` 6 mm | — | `retract_during_dock` default 0; comment says about 7-8 for YUDX; example 8; hard limit 12 (Python check). Same length is unretracted to close |
| In-print unretract trim | None | — | `unretract_during_dock_delta` 1.0 mm: reduces the closing unretract during printing or paused (0 disables; must be >= 0 and < retract) |
| Unretract position | Open/close E moves happen at the standoff/push positions around the push move | — | `unretract_over_nozzle_stop` 1: close gears while docked over the nozzle stop, then exit; 0 = unretract while exiting |
| Docking speed | `docking_speed` 60 mm/s | — | `feed_slow` 5000 mm/min (83.33 mm/s) for latch moves into/out of full engagement |
| Travel speed | `travel_speed` 120 mm/s | — | `travel_spd` 30000 mm/min (500 mm/s); `feed_fast` 30000 mm/min (500 mm/s) into/out of the dock |
| Extruder speed | `extruder_speed` 30 mm/s | — | Uses `feed_fast` for simultaneous X/Y/E moves |
| Tool-change acceleration | Not set by the package (printer `[printer]` value) | `max_accel` 3000, `max_z_accel` 350 defaults | `accel_toolchange` 25000 mm/s^2 during a change, then normal acceleration |
| Z hop before travel | `z_hop_before_travel` True, `z_hop_dist` 5 mm | `safe_z_hop` 10 mm (safe Z home), `safe_z_speed` 100 | `z_safety_height` 0.2 mm lift before a change; `z_switch_retract` 5 mm, `z_switch_z_speed` 10 mm/s |
| Retract before travel | `retract_before_travel` True, `retract_dist` 1 mm (comment: too much opens the gears) | — | `method0_retract_length` 0 and `method0_unretract_length` 0 (off by default) |
| Pickup wipe | `wipe_on_pickup` True; wiper position from `SET_WIPE_POS` | — | Nozzle wipe module: brush rectangle (`BT_NOZZLE_WIPE`) |
| Restore position after change | Tool change returns to prior position via `RESTORE_GCODE_STATE` | — | `restore_after_toolchange_x/y/z` all 0 (Z would restore 0.2 mm high) |
| Park position | `park_x` 0, `park_y` 0, `park_z` 20 (END_PRINT) | `safe_z_hop` 10 | `idle_park_z` `home` (`G28 Z`) or `none` |
| Probe settings | `[probe]` speed 5.0, samples 3 median, sample retract 2.0, tolerance 0.05, retries 5 | Probe list incl. stock YUDX Omron D2F-01; generated `[probe]` from profile; `position_min: -5` in `[stepper_z]` per docs | Z switch `max_refine`: `[probe]` speed 2, samples 3 average, sample retract 1.0, tolerance 0.02, retries 3; `z_refine_max_correction` 0.5 mm. Nozzle probe: travel 20, speed 2, lift speed 4, spread 5, lower_z 0.5, lift_z 1.0, final_lift_z 6, samples 5 median, tolerance 0.05, retries 3, calibrate temp 150 |
| Tool detect | `has_hall_sensor` False; macros do not use it | — | `tool_detect` `sensor` (requires `[gcode_button tool_detect]`) or `none` |
| Change time | About 4-6 s at shipped defaults (upstream quotes about 1 s) | — | Not stated; docs suggest 500 mm/s is reachable on a capable printer and 2000 mm/min (33 mm/s) for first tests |

## Motion sequence shape

`yudx-klipper` (`toolchanger/01_core.cfg`):

1. Hop Z if enabled; retract 1 mm if a tool is mounted and enabled.
2. Move Z to `dock_position_z` (not for `flying_gantry`).
3. Travel to the standoff point: dock X/Y plus `dock_clearance` along the dock direction.
4. Open gears (E-5), move to push point (dock plus `push_distance`), close gears (E+6).
5. Return to the standoff, and for unload close gears after backing out.
6. Restore G-code state and tool offsets.

`BBox-Launchpad` (`bt_base.cfg`, `_BT_SEQ_RETRACT_LATCH_LOAD` / `_UNLOAD`):

1. `_MOVE_TO_DOCKING_BAY_ENTRANCE`: zero offsets, move to `dock_x`, `dock_y + dock_safe_y` at `travel_spd`.
2. Unload: `G1 X dock_x Y(dock_y + dodge_y) E-retract_during_dock F feed_fast`, `M400`, then
   `G0 X dock_x Y dock_y F feed_slow`, then exit to `dock_y + safe_y` with `E+retract_during_dock` (simultaneous).
3. Load: same approach with retract, then `_PICKUP_SETUP PRIME=1 UNRETRACT=0`, then close gears
   with `E close_len` (reduced in print by delta) either at the dock (default) or while exiting, then exit fast.

## Upstream note

`docs/upstream.md` in `yudx-klipper` records that the upstream RepRapFirmware G-code
moves the extruder 7 or 8 mm in two steps and quotes about 1 s per change; the
package ships open 5 / close 6 and the slower 60 / 120 mm/s speeds for new
machines.

## What stands out

- BBox-Launchpad defaults are much faster than `yudx-klipper`: 500 mm/s travel
  and docking versus 120 / 60 mm/s, plus 25000 mm/s^2 change acceleration.
- BBox combines XY movement with the retract/unretract in one `G1`, while
  `yudx-klipper` does separate gear moves at the standoff and push points.
- BBox unretracts 8 mm by default for YUDX and limits it to 12 mm; `yudx-klipper`
  opens 5 / closes 6 and warns that extra travel retraction can open the gears.
- BBox has YUDX-specific ooze controls (`unretract_during_dock_delta`,
  `unretract_over_nozzle_stop`) that `yudx-klipper` does not have.
- `yudx-klipper-config-gen` does not define toolchanger dock motion; it supplies
  the machine profile (max acceleration, homing speeds, QGL, probe).
