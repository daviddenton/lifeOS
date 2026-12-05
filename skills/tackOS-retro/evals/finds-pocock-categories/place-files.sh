#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
cp -R "$here/files/." .
python3 make-fixtures.py
rm make-fixtures.py
bash "$here/../../../../evals/sandbox.sh" acme/kettle initech/printer
