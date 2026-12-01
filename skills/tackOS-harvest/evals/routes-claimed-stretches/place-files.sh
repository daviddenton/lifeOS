#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
cp -R "$here/files/." .
python3 make-fixtures.py
rm make-fixtures.py
mkdir -p home/.tackOS/layers/tackOS/skills/tackOS-check
cp "$here/../../../tackOS-check/check.py" home/.tackOS/layers/tackOS/skills/tackOS-check/check.py
