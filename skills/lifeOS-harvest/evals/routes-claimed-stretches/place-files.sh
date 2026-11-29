#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
python3 make-fixtures.py
rm make-fixtures.py
