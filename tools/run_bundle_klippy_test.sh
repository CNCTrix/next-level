#!/bin/bash
# Generate the reference bundle and load it in Klipper's batch test harness.
# Run in WSL:
#   bash /mnt/g/Projects/next-level/tools/run_bundle_klippy_test.sh [KLIPPER_DIR] [DICT_DIR]
#
# Defaults: ~/klipper and the YUDX virtual dictionaries. Everything is assembled
# in a scratch directory (/tmp/next_bundle_test). The real bundle keeps its board
# placeholders; the test copy uses /dev/null MCUs with data dictionaries.

set -u
HERE=$(cd "$(dirname "$0")/.." && pwd)
K=${1:-$HOME/klipper}
DICT=${2:-/mnt/g/Projects/yudx-klipper/Virtual Testing/dict}
S=${NEXT_BUNDLE_TEST_DIR:-/tmp/next_bundle_test}
PY=$HOME/klippy-env/bin/python

rm -rf "$S"
mkdir -p "$S/bundle"

PYTHONPATH="$HERE/src" python3 -m yudx_next generate \
    "$HERE/examples/reference_corexy_350.json" --out "$S/bundle" || exit 1
python3 "$HERE/tools/prepare_bundle_test.py" "$S/bundle" "$S/config" "$S" || exit 1
cp "$HERE/tests/bundle_klippy/bundle.test" "$S/config/bundle.test"
rm -f "$S/variables.cfg"

cd "$K" || exit 1
"$PY" scripts/test_klippy.py -d "$DICT" "$S/config/bundle.test" -v
rc=$?
echo "bundle_klippy_test rc=$rc scratch=$S"
exit $rc
