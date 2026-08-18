#!/usr/bin/env bash

set -uo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PROJECT_DIR="$(cd -- "$SCRIPTS_DIR/.." && pwd)"
DEFAULT_ELF_DIR="$PROJECT_DIR/sw/models/merlin-int8-rvv-kodiak-v3"
BITSTREAM="$PROJECT_DIR/bitstreams/nexysvideo/ethernet/chisel-3-startup/NexysVideoDualChipBringUpHarness.bit"
LOG_DIR="$SCRIPTS_DIR/log"
OUTPUT_DIR="$SCRIPTS_DIR/output"
RUN_LOG="$LOG_DIR/run-$(date '+%Y%m%d-%H%M%S').log"
SET_PREFIX=""
ACK_TEXT="ACK magic: 0xAC010001"
MAX_ATTEMPTS=3
RUN_TIMEOUT_SECONDS=600
FPGA_SETTLE_SECONDS=4
POWER_STOP_KEY="q"

usage() {
    cat <<EOF
Usage: $(basename "$0") [FILE_OR_DIRECTORY ...]

Test one or more ELF files. Each directory contributes its immediate *.elf
files. File and directory operands may be mixed. With no operands, the default
directory is:
  $DEFAULT_ELF_DIR
EOF
}

if (( $# == 1 )) && [[ "$1" == "-h" || "$1" == "--help" ]]; then
    usage
    exit 0
fi

declare -a INPUTS=()
declare -a PROGRAMS=()
if (( $# == 0 )); then
    INPUTS=("$DEFAULT_ELF_DIR")
else
    INPUTS=("$@")
fi

shopt -s nullglob
for input in "${INPUTS[@]}"; do
    if [[ -d "$input" ]]; then
        directory_programs=("$input"/*.elf)
        if (( ${#directory_programs[@]} == 0 )); then
            printf 'No ELF files found in directory: %s\n' "$input" >&2
            exit 1
        fi
        PROGRAMS+=("${directory_programs[@]}")
    elif [[ -f "$input" ]]; then
        PROGRAMS+=("$input")
    else
        printf 'File or directory not found: %s\n' "$input" >&2
        exit 1
    fi
done

mkdir -p "$LOG_DIR" "$OUTPUT_DIR"
exec > >(tee "$RUN_LOG") 2>&1
printf 'Logging output to %s\n' "$RUN_LOG"
printf '\n\033[1;31m************************************************************************\n'
printf '** Testing %d ELF file(s)\n' "${#PROGRAMS[@]}"
printf '************************************************************************\033[0m\n\n'

# Keep this invocation in the latest numbered result set already present. If
# the log directory has no set-prefixed logs yet, begin with set1_.
latest_set=0
for existing_log in "$LOG_DIR"/set[0-9]*_*.log; do
    existing_name="$(basename "$existing_log")"
    if [[ "$existing_name" =~ ^set([0-9]+)_ ]]; then
        set_number=$((10#${BASH_REMATCH[1]}))
        if (( set_number > latest_set )); then
            latest_set=$set_number
        fi
    fi
done
if (( latest_set == 0 )); then
    latest_set=1
fi
SET_PREFIX="set${latest_set}_"
printf 'Using result-set prefix %s for program logs.\n' "$SET_PREFIX"

declare -a RESULTS=()
declare -a RETRIES=()

print_results() {
    local i

    printf '\n%-55s | %s\n' "program name" "PASS/FAIL"
    printf '%-55s-+-%s\n' "-------------------------------------------------------" "---------"
    for ((i = 0; i < ${#PROGRAMS[@]}; i++)); do
        printf '%-55s | %s\n' "$(basename "${PROGRAMS[$i]}")" "${RESULTS[$i]}"
    done

    printf '\nRetries (after the initial ping attempt):\n'
    printf '%-55s | %s\n' "program name" "retries"
    printf '%-55s-+-%s\n' "-------------------------------------------------------" "-------"
    for ((i = 0; i < ${#PROGRAMS[@]}; i++)); do
        printf '%-55s | %s\n' "$(basename "${PROGRAMS[$i]}")" "${RETRIES[$i]}"
    done
}

run_with_timeout() {
    local program="$1"
    local program_name timestamp program_log power_log run_pid timer_pid power_pid rc
    local control_dir host_control_fifo power_control_fifo
    local host_control_fd power_control_fd

    program_name="$(basename "$program" .elf)"
    timestamp="$(date '+%Y%m%d-%H%M%S')"
    program_log="$LOG_DIR/${SET_PREFIX}${timestamp}-${program_name}.log"
    power_log="$OUTPUT_DIR/${SET_PREFIX}${timestamp}-${program_name}-power.csv"
    control_dir="$(mktemp -d "${TMPDIR:-/tmp}/merlin-run-control.XXXXXX")"
    host_control_fifo="$control_dir/host.fifo"
    power_control_fifo="$control_dir/power.fifo"
    mkfifo "$host_control_fifo" "$power_control_fifo"
    exec {host_control_fd}<>"$host_control_fifo"
    exec {power_control_fd}<>"$power_control_fifo"

    RUN_TIMED_OUT=false
    RUN_EXIT_STATUS=0
    power_pid=""

    printf 'Logging udp_tsi_host.py output to %s\n' "$program_log"
    python "$SCRIPTS_DIR/py/udp_tsi_host.py" run "$program" \
        <&$host_control_fd \
        > >(tee "$program_log") 2>&1 &
    run_pid=$!

    (
        sleep "$RUN_TIMEOUT_SECONDS"
        if kill -0 "$run_pid" 2>/dev/null; then
            kill -TERM "$run_pid" 2>/dev/null || true
        fi
    ) &
    timer_pid=$!

    # Without --auto, udp_tsi_host.py pauses after loading the ELF. Start power
    # capture at that boundary, then send Enter to kick hart 0.
    while kill -0 "$run_pid" 2>/dev/null; do
        if [[ -f "$program_log" ]] && grep -qF 'ELF load complete.' "$program_log"; then
            printf 'ELF load complete; starting power recording in %s\n' "$power_log"
            python "$SCRIPTS_DIR/py/record_power.py" \
                "$power_log" --stop-key "$POWER_STOP_KEY" \
                <&$power_control_fd &
            power_pid=$!

            # Give the recorder time to open the instrument before execution.
            sleep 0.2
            if ! kill -0 "$power_pid" 2>/dev/null; then
                echo 'Warning: power recorder exited before program start.' >&2
            fi
            printf '\n' >&$host_control_fd
            break
        fi
        sleep 0.05
    done

    wait "$run_pid"
    rc=$?

    if [[ -n "$power_pid" ]]; then
        printf 'Program finished; sending %q to power recorder.\n' "$POWER_STOP_KEY"
        printf '%s\n' "$POWER_STOP_KEY" >&$power_control_fd
        wait "$power_pid" || echo 'Warning: power recorder exited with an error.' >&2
    fi

    exec {host_control_fd}>&-
    exec {power_control_fd}>&-
    rm -f "$host_control_fifo" "$power_control_fifo"
    rmdir "$control_dir"

    if kill -0 "$timer_pid" 2>/dev/null; then
        kill "$timer_pid" 2>/dev/null || true
        wait "$timer_pid" 2>/dev/null || true
        RUN_EXIT_STATUS=$rc
        return
    fi

    # The watchdog finished before the program, so this run reached the limit.
    RUN_TIMED_OUT=true
}

for program in "${PROGRAMS[@]}"; do
    program_name="$(basename "$program")"
    result="FAIL"
    retry_count=0
    ping_ok=false

    printf '\n=== Testing %s ===\n' "$program_name"

    for ((attempt = 1; attempt <= MAX_ATTEMPTS; attempt++)); do
        printf '\nProgramming FPGA (attempt %d/%d)...\n' "$attempt" "$MAX_ATTEMPTS"
        if ! "$SCRIPT_DIR/program_fgpa.sh" "$BITSTREAM"; then
            echo "FPGA programming failed; recording FAIL." >&2
            break
        fi

        printf 'Waiting %d seconds for the FPGA to settle...\n' "$FPGA_SETTLE_SECONDS"
        sleep "$FPGA_SETTLE_SECONDS"

        echo "Checking FPGA ping ACK..."
        ping_output="$(python "$SCRIPTS_DIR/py/udp_tsi_host.py" ping 2>&1)"
        ping_rc=$?
        printf '%s\n' "$ping_output"

        if (( ping_rc == 0 )) && [[ "$ping_output" == *"$ACK_TEXT"* ]]; then
            ping_ok=true
            break
        fi

        if (( attempt < MAX_ATTEMPTS )); then
            ((retry_count++))
            printf 'Ping ACK mismatch or ping error; retrying entire sequence (%d/%d retries used).\n' \
                "$retry_count" "$((MAX_ATTEMPTS - 1))"
        else
            echo "Ping failed after $MAX_ATTEMPTS attempts; recording FAIL." >&2
        fi
    done

    if [[ "$ping_ok" == true ]]; then
        printf '\nLaunching %s (timeout: 10 minutes)...\n' "$program_name"
        run_with_timeout "$program"
        if [[ "$RUN_TIMED_OUT" == true ]]; then
            echo "Run timed out after 10 minutes; recording FAIL." >&2
        else
            result="PASS"
            printf 'Run exited before the timeout (exit status %d); recording PASS.\n' "$RUN_EXIT_STATUS"
        fi
    fi

    RESULTS+=("$result")
    RETRIES+=("$retry_count")
done

print_results
