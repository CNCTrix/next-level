#!/bin/bash
# Run the BBox-Launchpad Klippy batch test in WSL.
#
# Usage (from anywhere in WSL):
#   bash tools/run_bbox_klippy_test.sh [KLIPPER_DIR] [BBOX_CLONE] [DICT_DIR] [shim]
#
# Defaults: ~/klipper, ~/BBox-Launchpad, and the YUDX virtual dictionaries.
# It never edits the real Klipper checkout or printer_data: everything is
# assembled in a scratch directory (/tmp/bbox_klippy_test by default).
#
# Without "shim" the test uses BBox-Launchpad unmodified. It is expected to
# fail in batch mode: ToolLogic.__init__ runs SET_GCODE_VARIABLE before
# klippy:ready, Klipper answers "Printer is not ready", and the batch gcode
# handler requests error_exit. With "shim", a test-only guard in the scratch
# copy of bbox_toolchanger_impl.py skips set_var() before the printer is ready
# (the klippy:ready handler calls sync_and_init_arrays again).

set -u
HERE=$(cd "$(dirname "$0")/.." && pwd)
K=${1:-$HOME/klipper}
BBOX=${2:-$HOME/BBox-Launchpad}
DICT=${3:-/mnt/g/Projects/yudx-klipper/Virtual Testing/dict}
MODE=${4:-}
S=${BBOX_TEST_DIR:-/tmp/bbox_klippy_test}
PY=$HOME/klippy-env/bin/python

if [ ! -f "$BBOX/bbox_toolchanger/bbox_toolchanger.py" ]; then
    echo "BBox-Launchpad clone not found at $BBOX"
    echo "Clone it: git clone --depth 1 https://github.com/sakitume/BBox-Launchpad.git $BBOX"
    exit 1
fi

rm -rf "$S"
mkdir -p "$S/klipper" "$S/config/bbox_toolchanger" "$S/config/bt_config"

# Scratch copy of Klipper so the BBox extras can sit in klippy/extras
# without changing the real checkout.
cp -a "$K"/. "$S/klipper"/ || exit 1
for f in bbox_toolchanger.py bbox_toolchanger_impl.py bbox_nozzle_probe.py; do
    cp "$BBOX/bbox_toolchanger/$f" "$S/klipper/klippy/extras/$f"
done

cp "$BBOX"/bbox_toolchanger/*.cfg "$S/config/bbox_toolchanger/"
cp "$HERE/tests/bbox_klippy/printer.cfg" "$S/config/printer.cfg"
cp "$HERE/tests/bbox_klippy/bbox.test" "$S/config/bbox.test"
cp "$HERE/tests/bbox_klippy/bt_customize.cfg" "$S/config/bt_config/bt_customize.cfg"
cp "$HERE/tests/bbox_klippy/bt_tools.cfg" "$S/config/bt_config/bt_tools.cfg"

if [ "$MODE" = "shim" ]; then
    python3 - "$S/klipper/klippy/extras/bbox_toolchanger_impl.py" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
old = "    def set_var(self, name, value):\n        # We use repr(value)"
new = ("    def set_var(self, name, value):\n"
       "        # TEST-ONLY SHIM (next-level): Klipper refuses gcode commands\n"
       "        # before klippy:ready. On a real printer this call only logs an\n"
       "        # error and the klippy:ready handler reruns sync_and_init_arrays.\n"
       "        if not getattr(self.gcode, 'is_printer_ready', True):\n"
       "            return\n"
       "        # We use repr(value)")
if old not in s:
    print("shim pattern not found")
    sys.exit(1)
p.write_text(s.replace(old, new))
print("applied test-only pre-ready set_var shim")
PY
fi

cd "$S/klipper" || exit 1
rm -f /tmp/bbox_test_variables.cfg
"$PY" scripts/test_klippy.py -d "$DICT" "$S/config/bbox.test" -v
rc=$?
echo "bbox_klippy_test rc=$rc mode=${MODE:-plain} scratch=$S"
exit $rc
