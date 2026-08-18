#!/usr/bin/env python3
"""
verify_load.py

Loads an ELF onto the FPGA over UDP-TSI (like `udp_tsi_host.py load-elf`),
then reads back every PROGBITS section (e.g. .text, .data) via TSI and
compares it byte-for-byte against the contents of the ELF itself.

This checks whether TSI *writes* (the program-load path) are landing in
DRAM correctly, independent of whether the core ever runs the program.

Usage:
    python3 verify_load.py path/to/hello-write.riscv
    python3 verify_load.py path/to/hello-write.riscv --ip 192.168.1.10 --port 7000
"""

import argparse
import socket
import sys

from elftools.elf.elffile import ELFFile

import udp_tsi_host as tsi


def verify(sock, dest, filename, chunk_size, chunk_delay, cflush_addr):
    print(f"Loading {filename} ...")
    tsi.load_elf(sock, dest, filename, chunk_size=chunk_size, chunk_delay=chunk_delay)

    print("\nReading back PROGBITS sections for verification ...")
    ok = True
    with open(filename, 'rb') as f:
        elf = ELFFile(f)
        for section in elf.iter_sections():
            if section['sh_type'] != 'SHT_PROGBITS':
                continue
            if section['sh_addr'] == 0:
                continue
            expected = section.data()
            if not expected:
                continue

            addr = section['sh_addr']
            size = len(expected)
            print(f"\n  Section {section.name}: 0x{addr:08X}, {size} bytes")

            actual = tsi.read_bytes(sock, dest, addr, size, cflush_addr=cflush_addr)

            if actual == expected:
                print(f"    OK: matches ELF contents")
                continue

            ok = False
            if len(actual) != len(expected):
                print(f"    MISMATCH: read {len(actual)} bytes, expected {len(expected)}")

            n = min(len(actual), len(expected))
            first_diff = None
            ndiffs = 0
            for i in range(n):
                if actual[i] != expected[i]:
                    ndiffs += 1
                    if first_diff is None:
                        first_diff = i

            print(f"    MISMATCH: {ndiffs}/{n} bytes differ")
            if first_diff is not None:
                off = first_diff
                ctx = 16
                lo = max(0, off - ctx)
                hi = min(n, off + ctx)
                print(f"    First diff at offset 0x{off:X} (addr 0x{addr+off:08X}):")
                print(f"      expected: {expected[lo:hi].hex()}")
                print(f"      actual:   {actual[lo:hi].hex()}")

    print("\n" + ("PASS: loaded sections match ELF" if ok else "FAIL: mismatches found, see above"))
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="ELF file to load and verify")
    parser.add_argument("--ip", default=tsi.FPGA_IP)
    parser.add_argument("--port", type=int, default=tsi.FPGA_PORT)
    parser.add_argument("--chunk-size", type=int, default=512)
    parser.add_argument("--chunk-delay", type=float, default=0.1)
    parser.add_argument("--cflush-addr", type=lambda x: int(x, 0), default=tsi.CFLUSH_ADDR)
    args = parser.parse_args()

    dest = (args.ip, args.port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
    sock.bind(('192.168.1.1', 0))

    try:
        ok = verify(sock, dest, args.file, args.chunk_size, args.chunk_delay, args.cflush_addr)
    finally:
        sock.close()

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
