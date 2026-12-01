#!/bin/bash
# Placebo runs on repositories without a rule (main cells, family differences, incumbent exit). Usage: placebo_battery.sh FIRST LAST B R
cd "$(dirname "$0")"
for k in $(seq $1 $2); do
  python3 -I run_accepted_work.py --dry-run --light --seed-placebo $k --B $3 --R $4 --out ../out/placebo/seed_$k > ../out/placebo/log_$k.txt 2>&1
done
