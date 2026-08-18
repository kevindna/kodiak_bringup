#!/usr/bin/env python3
"""
arduino_serial_test.py

Small standalone helper to talk to an Arduino-style serial console.
Useful for checking whether a USB-connected board that expects input
from the serial monitor can be driven from a script.
"""

import argparse
import sys
import time

try:
    import serial
except ImportError:
    serial = None


def build_payload(text, line_ending):
    if line_ending == "none":
        suffix = ""
    elif line_ending == "lf":
        suffix = "\n"
    elif line_ending == "cr":
        suffix = "\r"
    elif line_ending == "crlf":
        suffix = "\r\n"
    else:
        raise ValueError(f"unsupported line ending {line_ending}")
    return (text + suffix).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description="Send text to an Arduino serial console and print the response")
    parser.add_argument("message", nargs="?", default="", help="Text to send to the device")
    parser.add_argument("--port", default="/dev/ttyUSB0", help="Serial device (default: /dev/ttyUSB0)")
    parser.add_argument("--baud", type=int, default=9600, help="Baud rate (default: 9600)")
    parser.add_argument("--timeout", type=float, default=1.0, help="Read timeout in seconds (default: 1.0)")
    parser.add_argument("--settle", type=float, default=2.0, help="Delay after opening port before sending (default: 2.0)")
    parser.add_argument("--line-ending", choices=("none", "lf", "cr", "crlf"), default="lf",
                        help="Line ending to append to the message (default: lf)")
    parser.add_argument("--read-seconds", type=float, default=2.0,
                        help="How long to keep reading response data after send (default: 2.0)")
    parser.add_argument("--drain-on-open", action="store_true",
                        help="Read and discard any banner/output present before sending")
    args = parser.parse_args()

    if serial is None:
        print("ERROR: pyserial is not installed. Install with: pip install pyserial", file=sys.stderr)
        return 1

    payload = build_payload(args.message, args.line_ending)

    try:
        ser = serial.Serial(port=args.port, baudrate=args.baud, timeout=args.timeout)
    except Exception as e:
        print(f"ERROR: failed to open {args.port}: {e}", file=sys.stderr)
        return 1

    try:
        print(f"Opened {args.port} @ {args.baud} baud")
        if args.settle > 0:
            time.sleep(args.settle)

        ser.reset_input_buffer()
        ser.reset_output_buffer()

        if args.drain_on_open:
            drained = ser.read(4096)
            if drained:
                print("Drained on open:")
                sys.stdout.write(drained.decode("utf-8", errors="replace"))
                if not drained.endswith(b"\n"):
                    print()

        print(f"Sending {payload!r}")
        ser.write(payload)
        ser.flush()

        deadline = time.time() + args.read_seconds
        chunks = []
        while time.time() < deadline:
            chunk = ser.read(4096)
            if chunk:
                chunks.append(chunk)
            else:
                time.sleep(0.05)

        if not chunks:
            print("No response received")
            return 0

        data = b"".join(chunks)
        print("Response:")
        sys.stdout.write(data.decode("utf-8", errors="replace"))
        if not data.endswith(b"\n"):
            print()
        return 0
    finally:
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
