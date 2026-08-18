#!/usr/bin/env bash
set -euo pipefail

BITFILE="${1:?Usage: $0 design.bit [device-index] [hw-server-url]}"
DEVICE_INDEX="${2:-0}"
HW_SERVER="${3:-localhost:3121}"

BITFILE="$(realpath "$BITFILE")"

if [[ ! -f "$BITFILE" ]]; then
    echo "Error: bitstream not found: $BITFILE" >&2
    exit 1
fi

TCL_SCRIPT="$(mktemp --suffix=.tcl)"
trap 'rm -f "$TCL_SCRIPT"' EXIT

cat > "$TCL_SCRIPT" <<'TCL'
set bitfile     [lindex $argv 0]
set device_idx  [lindex $argv 1]
set server_url  [lindex $argv 2]

open_hw_manager
connect_hw_server -url $server_url
open_hw_target

set devices [get_hw_devices]

if {[llength $devices] == 0} {
    error "No FPGA devices found in the JTAG chain"
}

if {$device_idx >= [llength $devices]} {
    error "Device index $device_idx does not exist; found [llength $devices] device(s)"
}

set device [lindex $devices $device_idx]

puts "Programming device: $device"
puts "Using bitstream:   $bitfile"

current_hw_device $device
refresh_hw_device $device
set_property PROGRAM.FILE $bitfile $device
program_hw_devices $device

puts "FPGA programming completed successfully."
close_hw_manager
TCL

vivado \
    -mode batch \
    -nolog \
    -nojournal \
    -source "$TCL_SCRIPT" \
    -tclargs "$BITFILE" "$DEVICE_INDEX" "$HW_SERVER"
