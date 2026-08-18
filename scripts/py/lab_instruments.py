import argparse

# Global instrument handles, intended for use from an interactive REPL.
rm = None
freq = None
psu = None


def connect(psu_resource: str | None, freq_resource: str | None):
    """
    Open the VISA resource manager and connect to the power supply and
    frequency generator.

    Example:
        connect("USB0::...::INSTR", "USB0::...::INSTR")
    """
    global rm, psu, freq

    try:
        import pyvisa
    except ImportError as exc:
        raise RuntimeError(
            "pyvisa is required to control instruments. Install it with: pip install pyvisa"
        ) from exc

    rm = pyvisa.ResourceManager()

    psu = None
    freq = None

    print(f" PSU: {psu_resource}")
    print(f" FREQ: {freq_resource}")
    if psu_resource is not None:
        psu = rm.open_resource(psu_resource)
        psu.timeout = 5000
        psu.write_termination = "\n"
        psu.read_termination = "\n"

    if freq_resource is not None:
        freq = rm.open_resource(freq_resource)
        freq.timeout = 5000
        freq.write_termination = "\n"
        freq.read_termination = "\n"

    print("Connected")
    return {"psu": psu, "freq": freq}


def _require_connected():
    if psu is None or freq is None:
        raise RuntimeError(
            "Instruments are not connected. Call connect(psu_resource, freq_resource) first."
        )


def _psu_state(channel: int) -> bool:
    _select_psu_channel(channel)
    state = psu.query("OUTP?").strip()
    return state in {"1", "ON"}


def _psu_voltage(channel: int) -> float:
    _select_psu_channel(channel)
    return float(psu.query("VOLT?").strip())


def _select_psu_channel(channel: int):
    psu.write(f"INST:NSEL {int(channel)}")


def _psu_current(channel: int) -> float:
    _select_psu_channel(channel)
    return float(psu.query("MEAS:CURR?").strip())


def _psu_reading(channel: int):
    _select_psu_channel(channel)
    voltage = float(psu.query("MEAS:VOLT?").strip())
    current = float(psu.query("MEAS:CURR?").strip())
    return {
        "voltage": voltage,
        "current": current,
        "power": voltage * current,
    }


def _freq_state(channel: int) -> bool:
    state = freq.query(f"OUTP{int(channel)}?").strip()
    return state in {"1", "ON"}


def _freq_value(channel: int) -> float:
    return float(freq.query(f"FREQ?").strip())


def states(psu_channels=(1, 2, 3), freq_channels=(1, 2)):
    """
    Read state and value for requested PSU and function generator channels.
    """
    if psu_channels and psu is None:
        raise RuntimeError(
            "PSU is not connected. Call connect(psu_resource=..., freq_resource=None) or include a PSU resource."
        )
    if freq_channels and freq is None:
        raise RuntimeError(
            "Function generator is not connected. Call connect(psu_resource=None, freq_resource=...) or include a function generator resource."
        )

    data = {
        "psu": {},
        "freq": {},
    }

    for ch in psu_channels:
        data["psu"][int(ch)] = {
            "on": _psu_state(ch),
            "voltage": _psu_voltage(ch),
            "current": _psu_current(ch),
        }

    for ch in freq_channels:
        data["freq"][int(ch)] = {
            "on": _freq_state(ch),
            "frequency": _freq_value(ch),
        }

    return data


def combine(psu_channels=(1, 2, 3), freq_channels=(1, 2)):
    """
    Read:
      - PSU on/off state and voltage for each requested PSU channel
      - Function generator on/off state and frequency for each requested channel

    Returns a dictionary that is easy to inspect in a REPL.
    """
    _require_connected()

    data = {
        "psu": {},
        "freq": {},
    }

    for ch in psu_channels:
        data["psu"][int(ch)] = {
            "on": _psu_state(ch),
            "voltage": _psu_voltage(ch),
            "current": _psu_current(ch),
        }

    for ch in freq_channels:
        data["freq"][int(ch)] = {
            "on": _freq_state(ch),
            "frequency": _freq_value(ch),
        }

    return data


def set_psu_voltage(channel: int, voltage: float):
    """
    Set PSU voltage on the given channel.
    """
    _require_connected()

    ch = int(channel)
    v = float(voltage)

    psu.write(f"INST:NSEL {ch}")
    psu.write(f"VOLT {v}")

    return _psu_voltage(ch)


def read_psu_channels(psu_channels=(1, 2, 3), on_only=True):
    """
    Read measured voltage/current/power for PSU channels.

    By default, only channels that are currently ON are included.
    """
    if psu is None:
        raise RuntimeError(
            "PSU is not connected. Call connect(psu_resource=..., freq_resource=None) or include a PSU resource."
        )

    data = {}
    for ch in psu_channels:
        ch = int(ch)
        on = _psu_state(ch)
        if on_only and not on:
            continue
        reading = _psu_reading(ch)
        reading["on"] = on
        data[ch] = reading
    return data


def set_freq(channel: int, frequency: float):
    """
    Set function generator frequency on the given channel.
    """
    _require_connected()

    ch = int(channel)
    f = float(frequency)

    freq.write(f"SOUR{ch}:FREQ {f}")

    return _freq_value(ch)


def turn_on_psu_channels(channels):
    """
    Turn on the requested PSU channels.

    Example:
        turn_on_psu_channels([1, 2])
    """
    _require_connected()

    updated = {}
    for ch in channels:
        ch = int(ch)
        psu.write(f"INST:NSEL {ch}")
        psu.write("OUTP ON")
        updated[ch] = _psu_state(ch)

    return updated


def turn_on_freq_channels(channels):
    """
    Turn on the requested function generator channels.

    Example:
        turn_on_freq_channels([1])
    """
    _require_connected()

    updated = {}
    for ch in channels:
        ch = int(ch)
        freq.write(f"OUTP{ch} ON")
        updated[ch] = _freq_state(ch)

    return updated


def turn_off_psu_channels(channels):
    """
    Turn off the requested PSU channels.

    Example:
        turn_off_psu_channels([1, 2])
    """
    _require_connected()

    updated = {}
    for ch in channels:
        ch = int(ch)
        psu.write(f"INST:NSEL {ch}")
        psu.write("OUTP OFF")
        updated[ch] = _psu_state(ch)

    return updated


def turn_off_freq_channels(channels):
    """
    Turn off the requested function generator channels.

    Example:
        turn_off_freq_channels([1])
    """
    _require_connected()

    updated = {}
    for ch in channels:
        ch = int(ch)
        freq.write(f"OUTP{ch} OFF")
        updated[ch] = _freq_state(ch)

    return updated


def close_all():
    """
    Close open VISA resources.
    """
    global psu, freq, rm

    for inst_name in ("psu", "freq"):
        inst = globals()[inst_name]
        if inst is not None:
            try:
                inst.close()
            except Exception:
                pass
            globals()[inst_name] = None

    if rm is not None:
        try:
            rm.close()
        except Exception:
            pass
        rm = None


def list_resources():
    """
    List available VISA resources.
    """
    try:
        import pyvisa
    except ImportError as exc:
        raise RuntimeError(
            "pyvisa is required to control instruments. Install it with: pip install pyvisa"
        ) from exc

    local_rm = pyvisa.ResourceManager()
    try:
        return tuple(local_rm.list_resources())
    finally:
        local_rm.close()


def _build_parser():
    epilog = """Command switches:
  list-resources
      List VISA resources visible on this machine.

  combine [--psu-channels CH ...] [--freq-channels CH ...]
      Read state + voltage/frequency for selected channels.

  state [--psu-channels CH ...] [--freq-channels CH ...]
      Read ON/OFF plus VOLT/CURR/FREQ for selected channels.
      Add --psu-only or --freq-only to query just one instrument.

  read [--psu-channels CH ...] [--all]
      Read measured voltage/current/power for PSU channels.
      By default, only channels that are ON are shown.

  set-psu --channel CH --voltage V
      Set PSU voltage on one channel, then print resulting state.

  set-freq --channel CH --frequency HZ
      Set function generator frequency on one channel, then print resulting state.
      Alias: --freq HZ

  on-psu CH [CH ...]
      Turn on one or more PSU channels, then print resulting state.

  on-freq CH [CH ...]
      Turn on one or more function generator channels, then print resulting state.

  off-psu CH [CH ...]
      Turn off one or more PSU channels, then print resulting state.

  off-freq CH [CH ...]
      Turn off one or more function generator channels, then print resulting state.

Examples:
  lab_instruments.py list-resources
  lab_instruments.py state
  lab_instruments.py read
  lab_instruments.py read --all
  lab_instruments.py set-psu --channel 1 --voltage 3.3
  lab_instruments.py set-freq --channel 1 --freq 1000000
"""
    parser = argparse.ArgumentParser(
        description="Control PSU and function generator over VISA."
        " Use --help to see global options and commands.",
        epilog=epilog,
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--psu-resource",
        default="USB0::0x2A8D::0x8F01::CN63420433::INSTR",
        help='VISA resource string for PSU, e.g. "USB0::...::INSTR"',
    )
    parser.add_argument(
        "--freq-resource",
        default="USB0::0x0957::0x4008::DE42800131::INSTR",
        help='VISA resource string for function generator, e.g. "USB0::...::INSTR"',
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_combine = subparsers.add_parser(
        "combine", help="Read PSU and function generator status/values."
    )
    p_combine.add_argument(
        "--psu-channels",
        nargs="+",
        type=int,
        default=[1, 2, 3],
        help="PSU channels to read (default: 1 2 3)",
    )
    p_combine.add_argument(
        "--freq-channels",
        nargs="+",
        type=int,
        default=[1, 2],
        help="Function generator channels to read (default: 1 2)",
    )

    p_state = subparsers.add_parser(
        "state", help="Read PSU and function generator on/off states."
    )
    p_state.add_argument(
        "--psu-channels",
        nargs="+",
        type=int,
        default=[1, 2, 3],
        help="PSU channels to read (default: 1 2 3)",
    )
    p_state.add_argument(
        "--freq-channels",
        nargs="+",
        type=int,
        default=[1, 2],
        help="Function generator channels to read (default: 1 2)",
    )
    state_group = p_state.add_mutually_exclusive_group()
    state_group.add_argument(
        "--psu-only",
        action="store_true",
        help="Query only the PSU state.",
    )
    state_group.add_argument(
        "--freq-only",
        action="store_true",
        help="Query only the function generator state.",
    )

    p_read = subparsers.add_parser(
        "read", help="Read measured voltage/current/power from PSU channels."
    )
    p_read.add_argument(
        "--psu-channels",
        "--channels",
        dest="psu_channels",
        nargs="+",
        type=int,
        default=[1, 2, 3],
        help="PSU channels to read (default: 1 2 3)",
    )
    p_read.add_argument(
        "--all",
        action="store_true",
        help="Include PSU channels that are OFF.",
    )

    p_set_psu = subparsers.add_parser("set-psu", help="Set PSU voltage.")
    p_set_psu.add_argument("--channel", required=True, type=int)
    p_set_psu.add_argument("--voltage", required=True, type=float)

    p_set_freq = subparsers.add_parser(
        "set-freq", help="Set function generator frequency."
    )
    p_set_freq.add_argument("--channel", required=True, type=int)
    p_set_freq.add_argument(
        "--frequency", "--freq", dest="frequency", required=True, type=float
    )

    p_on_psu = subparsers.add_parser("on-psu", help="Turn on PSU channels.")
    p_on_psu.add_argument("channels", nargs="+", type=int)

    p_on_freq = subparsers.add_parser(
        "on-freq", help="Turn on function generator channels."
    )
    p_on_freq.add_argument("channels", nargs="+", type=int)

    p_off_psu = subparsers.add_parser("off-psu", help="Turn off PSU channels.")
    p_off_psu.add_argument("channels", nargs="+", type=int)

    p_off_freq = subparsers.add_parser(
        "off-freq", help="Turn off function generator channels."
    )
    p_off_freq.add_argument("channels", nargs="+", type=int)

    subparsers.add_parser(
        "list-resources", help="List available VISA resources."
    )

    return parser


def _on_off(value: bool) -> str:
    return "ON" if value else "OFF"


def _print_states_block(state_data):
    psu_state = state_data.get("psu", {})
    freq_state = state_data.get("freq", {})

    if psu_state:
        print("PSU state:")
        for ch in sorted(psu_state):
            ch_data = psu_state[ch]
            print(
                f"  CH{ch}: {_on_off(ch_data['on'])} | "
                f"{ch_data['voltage']:.6g} V | {ch_data['current']:.6g} A"
            )

    if freq_state:
        print("Function generator state:")
        for ch in sorted(freq_state):
            ch_data = freq_state[ch]
            print(f"  CH{ch}: {_on_off(ch_data['on'])} | {ch_data['frequency']:.6g} Hz")


def _print_command_result(command: str, result):
    if command == "combine":
        print("Measurements:")
        if result.get("psu"):
            print("  PSU:")
            for ch in sorted(result["psu"]):
                ch_data = result["psu"][ch]
                print(
                    f"    CH{ch}: state={_on_off(ch_data['on'])}, "
                    f"voltage={ch_data['voltage']:.6g} V, current={ch_data['current']:.6g} A"
                )
        if result.get("freq"):
            print("  Function generator:")
            for ch in sorted(result["freq"]):
                ch_data = result["freq"][ch]
                print(
                    f"    CH{ch}: state={_on_off(ch_data['on'])}, frequency={ch_data['frequency']:.6g} Hz"
                )
    elif command == "state":
        _print_states_block(result)
    elif command == "read":
        print("PSU readings:")
        if result:
            for ch in sorted(result):
                ch_data = result[ch]
                print(
                    f"  CH{ch}: {_on_off(ch_data['on'])} | "
                    f"{ch_data['voltage']:.6g} V | "
                    f"{ch_data['current']:.6g} A | "
                    f"{ch_data['power']:.6g} W"
                )
        else:
            print("  (no PSU channels are ON)")
    elif command == "set-psu":
        print(
            f"Set PSU CH{result['channel']} voltage to {result['voltage']:.6g} V (measured)."
        )
    elif command == "set-freq":
        print(
            f"Set function generator CH{result['channel']} frequency to {result['frequency']:.6g} Hz (measured)."
        )
    elif command == "on-psu":
        print("Turned on PSU channels:")
        for ch in sorted(result):
            print(f"  CH{ch}: {_on_off(result[ch])}")
    elif command == "on-freq":
        print("Turned on function generator channels:")
        for ch in sorted(result):
            print(f"  CH{ch}: {_on_off(result[ch])}")
    elif command == "off-psu":
        print("Turned off PSU channels:")
        for ch in sorted(result):
            print(f"  CH{ch}: {_on_off(result[ch])}")
    elif command == "off-freq":
        print("Turned off function generator channels:")
        for ch in sorted(result):
            print(f"  CH{ch}: {_on_off(result[ch])}")
    elif command == "list-resources":
        print("Available VISA resources:")
        if result:
            for resource in result:
                print(f"  {resource}")
        else:
            print("  (none found)")


def main():
    parser = _build_parser()
    args = parser.parse_args()

    if args.command == "list-resources":
        result = list_resources()
        _print_command_result(args.command, result)
        return 0

    try:
        connect_psu_resource = args.psu_resource
        connect_freq_resource = args.freq_resource
        if args.command == "state":
            if args.psu_only:
                connect_freq_resource = None
            elif args.freq_only:
                connect_psu_resource = None
        elif args.command == "read":
            connect_freq_resource = None

        connect(connect_psu_resource, connect_freq_resource)

        probed_psu_channels = []
        probed_freq_channels = []

        if args.command == "combine":
            result = combine(
                psu_channels=args.psu_channels,
                freq_channels=args.freq_channels,
            )
            probed_psu_channels = list(args.psu_channels)
            probed_freq_channels = list(args.freq_channels)
        elif args.command == "state":
            state_psu_channels = [] if args.freq_only else args.psu_channels
            state_freq_channels = [] if args.psu_only else args.freq_channels
            result = states(
                psu_channels=state_psu_channels,
                freq_channels=state_freq_channels,
            )
        elif args.command == "read":
            result = read_psu_channels(
                psu_channels=args.psu_channels,
                on_only=not args.all,
            )
        elif args.command == "set-psu":
            value = set_psu_voltage(args.channel, args.voltage)
            result = {"channel": args.channel, "voltage": value}
            probed_psu_channels = [args.channel]
        elif args.command == "set-freq":
            value = set_freq(args.channel, args.frequency)
            result = {"channel": args.channel, "frequency": value}
            probed_freq_channels = [args.channel]
        elif args.command == "on-psu":
            result = turn_on_psu_channels(args.channels)
            probed_psu_channels = list(args.channels)
        elif args.command == "on-freq":
            result = turn_on_freq_channels(args.channels)
            probed_freq_channels = list(args.channels)
        elif args.command == "off-psu":
            result = turn_off_psu_channels(args.channels)
            probed_psu_channels = list(args.channels)
        elif args.command == "off-freq":
            result = turn_off_freq_channels(args.channels)
            probed_freq_channels = list(args.channels)
        else:
            parser.error(f"Unknown command: {args.command}")
            return 2

        if args.command not in ("state", "read"):
            state = {}
            if probed_psu_channels:
                state["psu"] = states(
                    psu_channels=probed_psu_channels, freq_channels=[]
                )["psu"]
            if probed_freq_channels:
                state["freq"] = states(
                    psu_channels=[], freq_channels=probed_freq_channels
                )["freq"]
        else:
            state = {}

        _print_command_result(args.command, result)
        if state:
            print("")
            _print_states_block(state)
        return 0
    finally:
        close_all()


if __name__ == "__main__":
    raise SystemExit(main())
