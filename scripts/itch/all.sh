#!/usr/bin/env bash
# From work/ (the makers' packs from itch.io, unpacked) to clean/. About a minute. finish.py is next.
set -e
cd "$(dirname "$0")/../.."
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
rm -rf clean
python -I -X utf8 scripts/itch/clean.py
for i in 0 1 2 3; do "$BLENDER" -b --factory-startup --disable-autoexec -P scripts/itch/fix_models.py -- $i 4 >/dev/null 2>&1 & done; wait
"$BLENDER" -b --factory-startup --disable-autoexec -P scripts/itch/extras.py >/dev/null 2>&1
uv run --quiet --with numpy python -I -X utf8 scripts/itch/people.py
uv run --quiet --with pillow python -I -X utf8 scripts/itch/leaves.py
python -I -X utf8 scripts/itch/clips.py
