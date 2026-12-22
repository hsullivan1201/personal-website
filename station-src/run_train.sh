#!/bin/bash
# the train pass, then the close-up pass. resumable, like run_all.sh
cd "$(dirname "$0")"
python3 train.py /tmp/final2
for w in dead live ride; do python3 detail.py $w /tmp/final2; done
touch /tmp/final2/ALL
