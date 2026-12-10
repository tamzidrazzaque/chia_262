#!/bin/bash
# Re-reads all data files and regenerates every figure, table and numbers.md. Usage: bash code/make_all.sh
set -e
cd "$(dirname "$0")"; mkdir -p ../figs ../tables ../logs
python3 -I -c "pass" 2>/dev/null; export PYTHONPATH="$PWD"
python3 tables.py && python3 figs.py && python3 make_numbers.py
echo "$(date -Is) refresh ok" >> ../logs/refresh.log
du -sh .. | tail -1
