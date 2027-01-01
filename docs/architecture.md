# Next Level architecture

Next Level is one repository for the YUDX toolchanger system: machine config,
toolchanger runtime, calibration, build documentation and web UI. The existing
repositories stay the reference for proven behaviour until this repository
reaches parity.

## Goals

1. **One build spec, one output.** A single JSON build spec describes the
   machine, boards, tools, docks and probe. The CLI, the web wizard and tests
   all use the same core.
2. **Safe by default.** Rules proven by the current packages (Y-first homing,
   cold latch moves, BBox YUDX extrusion limit, eight tools per dock row,
   probe guards) are enforced before a bundle is written.
3. **Tested against Klipper.** Every generated bundle has a virtual Klippy
   batch test and a matrix of mainboards/probe options in CI.
4. **Modern delivery.** Python 3.11+ package with a typed core and no runtime
   third-party dependencies, static web UI sharing the same JSON schema,
   GitHub Actions CI, versioned releases and clear user docs.

## Layers

| Layer | Package / area | Job |
|---|---|---|
| Core | `src/yudx_next/spec.py` | Typed build spec and JSON parsing |
| Rules | `src/yudx_next/rules.py` | Validation and safety calculations |
| Plan | `src/yudx_next/plan.py` | Deterministic plan and build sheet |
| Catalog | `src/yudx_next/catalog.py` + `data/*.json` | Verified mainboard, heater-board, carriage and probe data with firmware/flashing notes |
| Generator | `src/yudx_next/generate.py` + `templates/` | Klipper configs, manifest, wiring and BOM |
| CLI | `src/yudx_next/cli.py` | `yudx-next validate` / `plan` / `generate` |
| Runtime | `src/yudx_next/templates/toolchanger/` | Ported YUDX macros; optional Klipper extra later |
| Web UI | planned `web/` | Guided setup and calibration panel |
| Verification | `tests/`, `tests/bbox_klippy/`, `tests/bundle_klippy/`, CI | Unit checks and virtual Klippy runs |
| Research | `docs/` | Motion, calibration, BBox test results and references |

## Data flow

```text
build.json ──► spec.py ──► rules.py ──► plan.py ──► CLI / web UI
                              │
                              ├──► generate.py: printer.cfg, essential_macros.cfg,
                              │                 toolchanger/*.cfg, manifest.json,
                              │                 WIRING_AND_BOM.md (wiring.py)
                              └──► runtime (M2): ooze controls, calibration state, extra
```

## Generated bundle

`yudx-next generate` checks the spec and the hardware catalog first. It writes
the bundle in memory, adds `manifest.json` with SHA-256 hashes, findings,
computed extrusion limits and the required board IDs, then writes the files.
No partial bundle is written when validation fails.

- `printer.cfg`: mainboard MCU, steppers, TMC2209 UART, bed, QGL, Y-first
  `[homing_override]`, G32/PARK and includes.
- `essential_macros.cfg`: bed mesh bounds from the probe offsets and bed size,
  plus input-shaper starter comments.
- `toolchanger/00_config.cfg`: mainboard, heater-board (Hydra or four Micro 4)
  and Tool-Lite MCUs, toolchanger variables from the spec, fans, the selected
  probe section (Omron, Cartographer or Beacon), dock LEDs and heater verification.
- `toolchanger/tool_0.cfg`..`tool_7.cfg`: per-tool heater, thermistor, dock fan,
  `_VARS_Tn` and `Tn`; T0 carries the shared extruder stepper pins.
- `toolchanger/01_core.cfg`..`08_compat.cfg`: shared runtime macros ported from
  CNCTrix/yudx-klipper (GPL-3.0-or-later).
- `manifest.json`: provenance, spec snapshot, hardware labels, firmware/flash
  data, hashes, placeholders and findings.
- `WIRING_AND_BOM.md`: rendered by `wiring.py` from the spec and catalog:
  mainboard and carriage pinout, heater-board wiring (Hydra or four Micro 4),
  every catalog USB-to-CAN adapter, parts list, fuses, 24 V supply sizing,
  grounding rules and the power-on sequence. It is a plan, not a measurement.

## How the provided resources fit

| Resource | Role in Next Level |
|---|---|
| `CNCTrix/yudx-klipper` | Proven YUDX macros, board sets, converter, Omron probe and virtual test harness; basis for the runtime layer |
| `CNCTrix/yudx-klipper-config-gen` | Machine config model and browser wizard; basis for the generator and web UI |
| `sakitume/BBox-Launchpad` | Reference for the Klipper extension, setup checklist, calibration wizards and YUDX ooze controls; no code copied |
| DraftShift/StealthChanger + stealthchanger.com | Hardware/calibration references (Axiscope camera, Sexball, Nudge) |
| Klipper / Kalico | Target runtimes; generated configs are tested against Klipper master |
| KIAUH / Katapult | Install and firmware flashing flow in docs |
| Fluidd / Mainsail / klipper-macros | UI and macro integration references |

## Decisions

- **Build spec first.** No generator or UI writes config before the spec passes
  the rules.
- **No vendoring outside repositories.** The hub copies no code from
  BBox-Launchpad, StealthChanger or other outside projects. The CNCTrix
  packages are migrated in deliberate steps with tests.
- **Explicit hardware validation.** Simulation and Klippy batch tests never
  replace a physical check; every plan says what was not tested.
- **Standard library core.** The core package stays dependency-free so it runs
  in CI and in the browser wizard (Pyodide) without extra wheels.
