"""Which programs on this computer answer at an address of their own, such as the test server of a project (localhost:5173)."""
import ctypes
from ctypes import wintypes

LISTENS, IPV4, IPV6 = 3, 2, 23   # TCP_TABLE_OWNER_PID_LISTENER, AF_INET, AF_INET6
EVERYWHERE = {bytes(4), bytes([127, 0, 0, 1]), bytes(16), bytes(15) + b'\1'}


def _table(family):
    size, ask = wintypes.DWORD(0), ctypes.windll.iphlpapi.GetExtendedTcpTable
    for _ in range(4):   # it can grow between the two questions
        room = ctypes.create_string_buffer(size.value or 1)
        if ask(room if size.value else None, ctypes.byref(size), False, family, LISTENS, 0) == 0 and size.value:
            return room.raw
    return b''


def listening():
    """[(port, the number of the program)]"""
    found = set()
    for family, long, address, port, owner in ((IPV4, 24, slice(4, 8), 8, 20), (IPV6, 56, slice(0, 16), 20, 52)):
        table = _table(family)
        for at in range(4, 4 + long * int.from_bytes(table[:4], 'little'), long):
            line = table[at:at + long]
            if len(line) == long and line[address] in EVERYWHERE:
                found.add((int.from_bytes(line[port:port + 2], 'big'), int.from_bytes(line[owner:owner + 4], 'little')))
    return sorted(found)
