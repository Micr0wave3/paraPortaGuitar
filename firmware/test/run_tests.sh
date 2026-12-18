#!/bin/sh
# Build and run the host tests for the firmware's plain-C modules.
#   ./run_tests.sh                      uses $CC, else cc / gcc / clang / zig cc
#   CC="python -m ziglang cc" ./run_tests.sh      (pip install ziglang: no other compiler needed)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
SRC="$HERE/../app_usb_aud_paraportaguitar/src"
OUT="${OUT:-$HERE/build}"
mkdir -p "$OUT"
if [ -z "$CC" ]; then
    for c in cc gcc clang "zig cc" "python -m ziglang cc"; do
        if $c --version >/dev/null 2>&1; then CC="$c"; break; fi
    done
fi
[ -n "$CC" ] || { echo "no C compiler found (try: pip install ziglang)"; exit 2; }
FLAGS="-std=c99 -O1 -Wall -Wextra -Werror -I$SRC/logic -I$SRC/extensions"

$CC $FLAGS -o "$OUT/test_logic.exe" "$HERE/test_logic.c" \
    "$SRC/logic/encoder.c" "$SRC/logic/controls.c" "$SRC/logic/meter.c" "$SRC/logic/settings.c" "$SRC/logic/osc.c"
"$OUT/test_logic.exe"

$CC $FLAGS -o "$OUT/test_tac5212.exe" "$HERE/test_tac5212.c" "$SRC/extensions/tac5212.c"
"$OUT/test_tac5212.exe"
echo "all host tests passed"
