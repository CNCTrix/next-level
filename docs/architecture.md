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
| CLI | `src/yudx_next/cli.py` | `yudx-next validate` / `plan` |
| Generator | planned `generate` module | Klipper configs, wiring and BOM |
| Runtime | planned `runtime/` | Toolchanger macros and optional Klipper extra |
| Web UI | planned `web/` | Guided setup and calibration panel |
| Verification | `tests/`, `tests/bbox_klippy/`, CI | Unit checks and virtual Klippy runs |
| Research | `docs/` | Motion, calibration, BBox test results and references |

## Data flow

```text
build.json ──► spec.py ──► rules.py ──► plan.py ──► CLI / web UI
                              │
                              ├──► generate (planned): printer.cfg, toolchanger/*.cfg, BOM
                              └──► runtime (planned): macros / extension
```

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
