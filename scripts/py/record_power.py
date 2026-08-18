#!/usr/bin/env python3
"""Record PSU measurements until a configured key is received on stdin."""

from __future__ import annotations

import argparse
import csv
import select
import sys
import time
from pathlib import Path

import pyvisa


DEFAULT_RESOURCE = "USB0::0x2A8D::0x8F01::CN63420433::INSTR"


def stop_requested(stop_key: str, timeout: float) -> bool:
    """Wait up to timeout seconds and consume available stdin characters."""
    readable, _, _ = select.select([sys.stdin], [], [], timeout)
    if not readable:
        return False

    data = sys.stdin.readline()
    # EOF means the controlling process disappeared, so stop safely.
    return not data or stop_key in data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination CSV file")
    parser.add_argument(
        "--stop-key",
        default="q",
        help="Character received on stdin that stops recording (default: q)",
    )
    parser.add_argument(
        "--resource",
        default=DEFAULT_RESOURCE,
        help="VISA resource string for the power supply",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=0.1,
        help="Sampling interval in seconds (default: 0.1)",
    )
    args = parser.parse_args()

    if len(args.stop_key) != 1:
        parser.error("--stop-key must be exactly one character")
    if args.interval <= 0:
        parser.error("--interval must be positive")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    resource_manager = pyvisa.ResourceManager()
    psu = resource_manager.open_resource(args.resource)
    psu.timeout = 10000
    psu.write("INST:NSEL 1")
    psu.write("SENS:AVER OFF")

    print(
        f"Recording power to {args.output}; send {args.stop_key!r} on stdin to stop.",
        flush=True,
    )
    try:
        with args.output.open("w", newline="") as output_file:
            writer = csv.writer(output_file)
            writer.writerow(["Time (s)", "Voltage (V)", "Current (A)", "Power (W)"])
            output_file.flush()
            start_time = time.monotonic()

            while True:
                sample_started = time.monotonic()
                voltage = float(psu.query("MEAS:VOLT?"))
                current = float(psu.query("MEAS:CURR?"))
                power = voltage * current
                elapsed = time.monotonic() - start_time

                writer.writerow([elapsed, voltage, current, power])
                output_file.flush()
                print(
                    f"{elapsed:.2f}s | {voltage:.3f} V | "
                    f"{current:.3f} A | {power:.3f} W",
                    flush=True,
                )

                wait_time = max(0.0, args.interval - (time.monotonic() - sample_started))
                if stop_requested(args.stop_key, wait_time):
                    break
    except KeyboardInterrupt:
        pass
    finally:
        psu.close()
        resource_manager.close()

    print(f"Power recording stopped; wrote {args.output}.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
