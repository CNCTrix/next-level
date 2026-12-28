"""Check BBox-Launchpad macro templates and Python files.

Usage: python tools/check_bbox.py <path-to-BBox-Launchpad>

Compiles every gcode_macro / template block in bbox_toolchanger/*.cfg with
Klipper's Jinja delimiters, and byte-compiles the Python extras. Read-only.
"""

import pathlib
import py_compile
import re
import sys

from jinja2 import Environment


def cfg_template_blocks(text):
    """Yield (section_name, template_text) for every gcode: block in a cfg file."""
    lines = text.splitlines()
    current = None
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("[") and line.rstrip().endswith("]"):
            current = line.strip()[1:-1]
            i += 1
            continue
        if re.match(r"^gcode:\s*$", line) and current:
            block = []
            i += 1
            # Klipper strips comment lines from a config value and keeps
            # indented and blank lines. An unindented option ends the value.
            while i < len(lines):
                nxt = lines[i]
                if nxt.strip() == "" or nxt.lstrip().startswith("#"):
                    i += 1
                    continue
                if nxt[:1] in (" ", chr(9)):
                    block.append(nxt)
                    i += 1
                else:
                    break
            yield current, "\n".join(block)
            continue
        i += 1


def main():
    root = pathlib.Path(sys.argv[1])
    env = Environment("{%", "%}", "{", "}")
    failed = 0
    checked = 0
    for cfg in sorted((root / "bbox_toolchanger").glob("*.cfg")):
        text = cfg.read_text(encoding="utf-8", errors="replace")
        for name, block in cfg_template_blocks(text):
            checked += 1
            try:
                env.parse(block)
            except Exception as err:
                failed += 1
                print("FAIL template %s [%s]: %s" % (cfg.name, name, err))
    for py in sorted((root / "bbox_toolchanger").glob("*.py")):
        try:
            py_compile.compile(str(py), doraise=True)
            checked += 1
        except Exception as err:
            failed += 1
            print("FAIL python %s: %s" % (py.name, err))
    print("checked=%d failed=%d" % (checked, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
