#!/usr/bin/env bash
set -euo pipefail

PORT="/dev/ttyUSB0"
BAUD="9600"
SETTLE="2"
READ_SECONDS="2"
LINE_ENDING="lf"
DRAIN_ON_OPEN=0
MESSAGE=""

usage() {
    cat <<EOF
Usage: $0 [message] [--port DEV] [--baud N] [--settle S] [--read-seconds S] [--line-ending none|lf|cr|crlf] [--drain-on-open]

Send text to an Arduino-style serial console and print the response.

Defaults:
  --port         /dev/ttyUSB0
  --baud         9600
  --settle       2
  --read-seconds 2
  --line-ending  lf
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --port)
            PORT="$2"
            shift 2
            ;;
        --baud)
            BAUD="$2"
            shift 2
            ;;
        --settle)
            SETTLE="$2"
            shift 2
            ;;
        --read-seconds)
            READ_SECONDS="$2"
            shift 2
            ;;
        --line-ending)
            LINE_ENDING="$2"
            shift 2
            ;;
        --drain-on-open)
            DRAIN_ON_OPEN=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            if [[ -z "$MESSAGE" ]]; then
                MESSAGE="$1"
                shift
            else
                echo "Unknown argument: $1" >&2
                usage >&2
                exit 1
            fi
            ;;
    esac
done

case "$LINE_ENDING" in
    none) SUFFIX="" ;;
    lf) SUFFIX=$'\n' ;;
    cr) SUFFIX=$'\r' ;;
    crlf) SUFFIX=$'\r\n' ;;
    *)
        echo "ERROR: unsupported --line-ending '$LINE_ENDING'" >&2
        exit 1
        ;;
esac

if [[ ! -e "$PORT" ]]; then
    echo "ERROR: serial device not found: $PORT" >&2
    exit 1
fi

echo "Opened $PORT @ $BAUD baud"
stty -F "$PORT" "$BAUD" cs8 -cstopb -parenb -ixon -ixoff -echo raw

if [[ "$SETTLE" != "0" && "$SETTLE" != "0.0" ]]; then
    sleep "$SETTLE"
fi

if [[ "$DRAIN_ON_OPEN" -eq 1 ]]; then
    drained="$(timeout 0.2s dd if="$PORT" bs=4096 count=1 status=none 2>/dev/null || true)"
    if [[ -n "$drained" ]]; then
        echo "Drained on open:"
        printf '%s' "$drained"
        [[ "$drained" == *$'\n' ]] || printf '\n'
    fi
fi

payload="${MESSAGE}${SUFFIX}"
printf 'Sending %q\n' "$payload"
printf '%s' "$payload" > "$PORT"

echo "Response:"
timeout "${READ_SECONDS}s" cat "$PORT" || true
