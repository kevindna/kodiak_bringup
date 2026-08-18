#!/bin/bash
# Read bootrom at 0x10000 (4 x 8-byte words = 32 bytes)
# Expected testchipip bootrom starts with:
#   lui t0, 0x10040   -> encodes near 0x100402b7 / 0x02028293
SCRIPT="$(dirname "$0")/udp_tsi_host.py"
for i in 0 1 2 3; do
    addr=$(printf "0x%X" $((0x10000 + i * 8)))
    printf "%s: " "$addr"
    python3 "$SCRIPT" read "$addr" 8
done
