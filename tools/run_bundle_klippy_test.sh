#!/bin/bash
# Generate a bundle and load it in Klipper's batch test harness.
# Run in WSL:
#   bash /mnt/g/Projects/next-level/tools/run_bundle_klippy_test.sh \
#     [KLIPPER_DIR] [DICT_DIR] [SPEC] [TEST]
#
# Defaults: ~/klipper, the YUDX virtual dictionaries, the reference spec and
# tests/bundle_klippy/bundle.test. Everything is assembled in a scratch
# directory (/tmp/next_bundle_test for the reference spec, otherwise
# /tmp/next_bundle_test_<spec name>; override with NEXT_BUNDLE_TEST_DIR). The
# real bundle keeps its board placeholders; the test copy uses /dev/null MCUs
# with data dictionaries.

set -u
HERE=$(cd "$(dirname "$0")/.." && pwd)
K=${1:-$HOME/klipper}
DICT=${2:-/mnt/g/Projects/yudx-klipper/Virtual Testing/dict}
SPEC=${3:-$HERE/examples/reference_corexy_350.json}
TEST=${4:-$HERE/tests/bundle_klippy/bundle.test}
PY=$HOME/klippy-env/bin/python

case "$SPEC" in
    "$HERE/examples/reference_corexy_350.json") default_s=/tmp/next_bundle_test ;;
    *) default_s=/tmp/next_bundle_test_$(basename "$SPEC" .json) ;;
esac
S=${NEXT_BUNDLE_TEST_DIR:-$default_s}
LOG=$S/klippy.log

rm -rf "$S"
mkdir -p "$S/bundle"

PYTHONPATH="$HERE/src" python3 -m yudx_next generate "$SPEC" --out "$S/bundle" || exit 1
python3 "$HERE/tools/prepare_bundle_test.py" "$S/bundle" "$S/config" "$S" || exit 1
cp "$TEST" "$S/config/$(basename "$TEST")"
rm -f "$S/variables.cfg"

cd "$K" || exit 1
"$PY" scripts/test_klippy.py -d "$DICT" "$S/config/$(basename "$TEST")" -v > "$LOG" 2>&1
rc=$?
cat "$LOG"
# test_klippy.py exits 0 even on an internal error, so the log line is the check.
if [ "$rc" -eq 0 ] && grep -q "test cases passed" "$LOG"; then
    echo "bundle_klippy_test spec=$(basename "$SPEC") rc=0 scratch=$S"
    exit 0
fi
grep -E -i "error|exception|failed|undefined|expected|invalid|unknown|not defined|could not|cannot|Traceback|Template" "$LOG" | tail -n 20
echo "bundle_klippy_test spec=$(basename "$SPEC") rc=$rc scratch=$S"
if [ "$rc" -eq 0 ]; then
    exit 1
fi
exit "$rc"
