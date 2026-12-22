#!/bin/bash
# every 360 at full size. resumable: finished files are skipped. then run_train.sh, then pack.py (see README)
cd "$(dirname "$0")"
for w in dead live ride; do python3 panos.py $w /tmp/final 5120 6 2048 8; done
for w in dead live; do python3 patch.py $w /tmp/final; done
for w in dead live ride; do python3 masks.py $w /tmp/final 4096; done
python3 masks.py live /tmp/final 4096 gone
touch /tmp/final/ALL
