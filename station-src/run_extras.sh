#!/bin/bash
# the swan boat, the ramp, and everybody who moves. about an hour on 4 cores. resumable
cd "$(dirname "$0")"; O=${1:-/tmp/final3}; mkdir -p $O
printf '%s\n' "masks.py dead $O 4096" "extras.py props $O" "extras.py tiles $O "{cardinal,goldfinch,fisher,commuter,duck,duckling,hat,jay,robin,swanbird,rider,queue,tree1,tree2,tree3,tree4} | xargs -P 2 -I{} bash -c 'python3 {} >> '$O'/log 2>&1 || echo "FAILED {}" >> '$O'/log'
touch $O/ALL
