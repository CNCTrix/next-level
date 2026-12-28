#!/usr/bin/env python3
"""Prepare a test-only copy of a generated bundle for Klippy batch mode.

Usage: python3 tools/prepare_bundle_test.py BUNDLE_DIR CONFIG_DIR SCRATCH_DIR

The real bundle keeps placeholder board IDs and real host paths. The batch
harness has no boards and never advances its clock, so the copy:
  * turns every MCU into /dev/null (a data dictionary stands in for the board);
  * moves save_variables and virtual_sdcard to writable scratch paths;
  * converts delayed_gcode sections into callable gcode_macro sections and
    disables UPDATE_DELAYED_GCODE calls.
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

def test_copy(text: str, scratch: Path) -> str:
    text = re.sub(r"serial: /dev/serial/by-id/__[A-Z0-9_]+__", "serial: /dev/null", text)
    text = re.sub(r"canbus_uuid: __[A-Z0-9_]+__", "serial: /dev/null", text)
    text = text.replace("~/printer_data/config/variables.cfg", str(scratch / "variables.cfg"))
    text = text.replace("~/printer_data/gcodes", "/tmp")
    # The batch harness never advances the clock, so delayed gcode never fires.
    text = re.sub(r"\[delayed_gcode ([^\]]+)\]", r"[gcode_macro \1]", text)
    text = re.sub(r"^\s*initial_duration:.*\n", "", text, flags=re.MULTILINE)
    text = re.sub(
        r"^\s*UPDATE_DELAYED_GCODE.*$",
        '  RESPOND MSG="test copy: reschedule disabled"',
        text,
        flags=re.MULTILINE,
    )
    return text


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    bundle, config, scratch = Path(argv[1]), Path(argv[2]), Path(argv[3])
    if config.exists():
        shutil.rmtree(config)
    config.mkdir(parents=True)
    scratch.mkdir(parents=True, exist_ok=True)
    for source in sorted(bundle.rglob("*")):
        if not source.is_file() or source.name == "manifest.json":
            continue
        relative = source.relative_to(bundle)
        target = config / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        text = source.read_text(encoding="utf-8")
        if source.suffix == ".cfg":
            text = test_copy(text, scratch)
        target.write_text(text, encoding="utf-8", newline="\n")
    print(f"prepared test copy in {config}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
