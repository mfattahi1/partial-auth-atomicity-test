"""SocketCAN + ISO-TP connection helper for authorized lab use."""


def get_connection(channel, txid, rxid, fd=True):
    try:
        import can
        import isotp
        from udsoncan.connections import PythonIsoTpConnection
    except ImportError as e:
        raise RuntimeError("Install the dependencies from requirements.txt for live lab mode") from e

    bus = can.Bus(interface="socketcan", channel=channel, fd=fd)
    address = isotp.Address(isotp.AddressingMode.Normal_29bits, txid=txid, rxid=rxid)
    stack = isotp.NotifierBasedCanStack(bus=bus, notifier=can.Notifier(bus, []), address=address)
    conn = PythonIsoTpConnection(stack)
    stack.start()
    return conn, bus, stack
