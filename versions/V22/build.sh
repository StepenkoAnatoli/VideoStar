#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
python -m unittest test_studio
python studio.py build Moon Coral Lumen Seconds LumenPlus
bash benchmark.sh
python reuse.py
python comparison.py
python guide.py
