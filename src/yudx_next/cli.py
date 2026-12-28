"""Command line interface for yudx-next."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .catalog import (
    ADAPTERS,
    CARRIAGES,
    HEATER_BOARDS,
    MAINBOARDS,
    PROBES,
    firmware_to_dict,
)
from .generate import GenerateError, write_bundle
from .plan import build_plan, write_plan
from .rules import has_errors, validate
from .spec import SpecError, load_spec


def _load(path: str):
    try:
        return load_spec(path)
    except SpecError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return None


def cmd_validate(args: argparse.Namespace) -> int:
    spec = _load(args.spec)
    if spec is None:
        return 2
    findings = validate(spec)
    if args.json:
        print(json.dumps([item.to_dict() for item in findings], indent=2))
    else:
        if not findings:
            print(f"OK: {spec.name} has no errors or warnings")
        for item in findings:
            print(f"{item.severity.upper()} [{item.code}] {item.message}")
    return 1 if has_errors(findings) else 0


def cmd_plan(args: argparse.Namespace) -> int:
    spec = _load(args.spec)
    if spec is None:
        return 2
    plan = build_plan(spec)
    if args.json:
        print(json.dumps(plan, indent=2))
    else:
        plan_path, sheet_path = write_plan(spec, args.out)
        print(f"Wrote {plan_path}")
        print(f"Wrote {sheet_path}")
        print(f"Status: {plan['status']}")
    return 1 if plan["status"] == "blocked" else 0


def cmd_generate(args: argparse.Namespace) -> int:
    spec = _load(args.spec)
    if spec is None:
        return 2
    try:
        paths, manifest = write_bundle(spec, args.out)
    except GenerateError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote {len(paths)} files to {args.out}")
    for path in paths:
        print(f"  {path}")
    for item in manifest["findings"]:
        if item["severity"] == "warning":
            print(f"WARNING [{item['code']}] {item['message']}")
    if manifest["placeholders"]:
        print("User input still required:")
        for item in manifest["placeholders"]:
            print(f"  {item['token']}: {item['what']}")
    return 0


def cmd_catalog(args: argparse.Namespace) -> int:
    payload = {
        "schema": 1,
        "mainboards": [
            {
                "id": board.id,
                "label": board.label,
                "can": board.can,
                "can_note": board.can_note,
                "confidence": board.confidence,
                "firmware": [firmware_to_dict(item) for item in board.firmware],
            }
            for board in MAINBOARDS.values()
        ],
        "heater_boards": [
            {
                "id": heater.id,
                "label": heater.label,
                "mcus": [mcu.name for mcu in heater.mcus],
                "firmware": [firmware_to_dict(item) for item in heater.firmware],
            }
            for heater in HEATER_BOARDS.values()
        ],
        "carriages": [
            {
                "id": carriage.id,
                "label": carriage.label,
                "interfaces": list(carriage.interfaces),
                "firmware": [firmware_to_dict(item) for item in carriage.firmware],
            }
            for carriage in CARRIAGES.values()
        ],
        "probes": [
            {
                "id": probe.id,
                "label": probe.label,
                "connection": probe.connection,
                "mcu": probe.mcu,
                "supported": probe.supported,
                "reason": probe.reason,
                "plugin": probe.plugin,
                "firmware_update": probe.firmware_update,
            }
            for probe in PROBES.values()
        ],
        "can_adapters": [
            {
                "id": adapter.id,
                "manufacturer": adapter.manufacturer,
                "name": adapter.name,
                "mcu": adapter.mcu,
            }
            for adapter in ADAPTERS.values()
        ],
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    print(f"Mainboards ({len(MAINBOARDS)}):")
    for board in MAINBOARDS.values():
        can = "yes" if board.can is True else "no" if board.can is False else "unknown"
        print(f"  {board.id} — {board.label} | CAN: {can}")
        for item in board.firmware:
            print(f"    firmware: {item.label}")
        if board.can_note:
            print(f"    CAN: {board.can_note}")
    print(f"Heater boards ({len(HEATER_BOARDS)}):")
    for heater in HEATER_BOARDS.values():
        print(f"  {heater.id} — {heater.label} | MCUs: {', '.join(m.name for m in heater.mcus)}")
        for item in heater.firmware:
            print(f"    firmware: {item.label}")
        print(f"    flash: {heater.firmware[0].flash}")
    print(f"Carriages ({len(CARRIAGES)}):")
    for carriage in CARRIAGES.values():
        print(f"  {carriage.id} — {carriage.label} | interfaces: {', '.join(carriage.interfaces)}")
        for item in carriage.firmware:
            print(f"    firmware: {item.label}")
            print(f"    flash: {item.flash}")
    print(f"Probes ({len(PROBES)}):")
    for probe in PROBES.values():
        status = "supported" if probe.supported else "not supported"
        print(f"  {probe.id} — {probe.label} | {probe.connection} | {status}")
        if probe.plugin:
            print(f"    plugin: {probe.plugin}")
        if probe.firmware_update:
            print(f"    firmware: {probe.firmware_update}")
    print(f"CAN adapters ({len(ADAPTERS)}):")
    for adapter in ADAPTERS.values():
        print(f"  {adapter.id} — {adapter.manufacturer} {adapter.name} ({adapter.mcu})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yudx-next",
        description="Validate, plan and generate YUDX toolchanger builds.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    validate_parser = sub.add_parser("validate", help="check a build spec JSON file")
    validate_parser.add_argument("spec")
    validate_parser.add_argument("--json", action="store_true")
    validate_parser.set_defaults(func=cmd_validate)

    plan_parser = sub.add_parser("plan", help="write build-plan.json and BUILD_SHEET.md")
    plan_parser.add_argument("spec")
    plan_parser.add_argument("--out", default="out")
    plan_parser.add_argument("--json", action="store_true")
    plan_parser.set_defaults(func=cmd_plan)

    generate_parser = sub.add_parser(
        "generate", help="write a Klipper config bundle from a build spec"
    )
    generate_parser.add_argument("spec")
    generate_parser.add_argument("--out", default="out/bundle")
    generate_parser.set_defaults(func=cmd_generate)

    catalog_parser = sub.add_parser(
        "catalog", help="list boards, probes, carriages and flashing data"
    )
    catalog_parser.add_argument("--json", action="store_true")
    catalog_parser.set_defaults(func=cmd_catalog)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
