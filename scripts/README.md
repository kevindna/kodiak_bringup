# Bring-up Scripts

Utilities for FPGA programming, Ethernet and UART setup, Chipyard UDP-TSI
communication, hardware testing, and lab-instrument control.

Run commands from the repository root unless a script's help text says
otherwise. Scripts that support command-line options can generally be queried
with `--help`.

## Shell scripts

| Script | Description |
| --- | --- |
| [`bash/arduino_all.sh`](bash/arduino_all.sh) | Opens an Arduino serial console, sends `all` (or a supplied message), and streams the response. The port and timing can be adjusted with environment variables. |
| [`bash/arduino_serial_test.sh`](bash/arduino_serial_test.sh) | Sends a configurable text message to an Arduino-style serial device and prints its response; supports baud rate, line ending, settle time, and read duration options. |
| [`bash/assign_ip_addr.sh`](bash/assign_ip_addr.sh) | Assigns the host address `192.168.1.1/24` to the configured USB Ethernet interface. |
| [`bash/bounce_nic.sh`](bash/bounce_nic.sh) | Resets and configures the USB Ethernet interface, including link speed, duplex mode, IPv4 address, and queue state. |
| [`bash/credit_sweep.sh`](bash/credit_sweep.sh) | Runs an ELF through `udp_tsi_host.py` with a range of TSI credit-window sizes, records elapsed time and return status, and writes a CSV summary to `output/`. |
| [`bash/execute_program.sh`](bash/execute_program.sh) | Programs the FPGA and executes one or more ELF files. Accepts files, directories, or mixed inputs; retries failed pings, enforces a timeout, records power, and prints pass/fail results. |
| [`bash/increase_queues.sh`](bash/increase_queues.sh) | Increases the kernel transmit queue length and NIC receive-ring size for the USB Ethernet interface. |
| [`bash/new_startup.sh`](bash/new_startup.sh) | Waits for the FPGA startup FSM, configures PHY timing and the requested 10/100/1000 Mbps mode over UART MDIO, checks the link, pings the FPGA, and selects chip 0. |
| [`bash/program_fgpa.sh`](bash/program_fgpa.sh) | Programs a selected FPGA device with a bitstream through Vivado Hardware Manager and an optional hardware-server address. |
| [`bash/read_bootrom.sh`](bash/read_bootrom.sh) | Reads and prints the first four 64-bit words of the SoC boot ROM through UDP-TSI. |
| [`bash/reduce_eth_noise.sh`](bash/reduce_eth_noise.sh) | Resets the USB Ethernet interface, disables IPv6 on it, and restores the static FPGA-network IPv4 address. |
| [`bash/set_phy_rx_delay.sh`](bash/set_phy_rx_delay.sh) | Enables and verifies the RTL8211E PHY's RX-only RGMII delay through the UART-to-MDIO bridge. |
| [`bash/startup.sh`](bash/startup.sh) | Performs the basic PHY link check, RX-delay setup, PHY mode write, and FPGA connectivity ping used during startup. |

## Python scripts

| Script | Description |
| --- | --- |
| [`py/arduino_serial_test.py`](py/arduino_serial_test.py) | Python serial-console tester for sending text with a configurable line ending and reading the response from an Arduino-style device. |
| [`py/eth_bw_test.py`](py/eth_bw_test.py) | Measures FPGA Ethernet/UDP-TSI throughput and acknowledgement latency, with legacy and DDR-fastpath modes and an optional terminal latency plot. |
| [`py/lab_instruments.py`](py/lab_instruments.py) | Connects to the bench power supply and frequency generator through PyVISA and provides commands for reading and changing instrument settings. |
| [`py/mem_test.py`](py/mem_test.py) | Writes pseudorandom data to a configurable memory range through UDP-TSI, reads it back, reports mismatches, and can save detailed JSON results. |
| [`py/old_eth_bw_test.py`](py/old_eth_bw_test.py) | Retained earlier implementation of the FPGA UDP bandwidth and acknowledgement-latency test. |
| [`py/record_power.py`](py/record_power.py) | Samples voltage and current from a PyVISA power supply until stopped and writes timestamped voltage, current, and computed power measurements to CSV. |
| [`py/serial_test.py`](py/serial_test.py) | Minimal fixed-configuration serial smoke test that sends the hexadecimal value `DEADBEEF` on `/dev/ttyUSB0`. |
| [`py/set_idelay.py`](py/set_idelay.py) | Sets an FPGA IDELAYE2 tap value from 0–31 through a compact UART command and checks the acknowledgement. |
| [`py/udp_tsi_host.py`](py/udp_tsi_host.py) | Main host-side UDP-TSI utility for FPGA connectivity, memory access, ELF/binary loading and execution, chip selection, reset/control operations, and UART MDIO/PHY commands. |
| [`py/verify_load.py`](py/verify_load.py) | Loads an ELF through UDP-TSI, reads every loadable PROGBITS section back from memory, and compares it byte-for-byte with the ELF. |

## Generated files

Generated artifacts are kept separate from the scripts:

| Directory | Contents |
| --- | --- |
| [`log/`](log/) | Run-level and per-program text logs. |
| [`output/`](output/) | Generated result files such as power measurements, credit-sweep CSVs, and explicitly requested JSON reports. |

The `log/` and `output/` directories are created automatically by scripts that
write to them.
