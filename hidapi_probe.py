"""Standalone PIXY HIDAPI experiment. Read-only unless --toggle is supplied."""
import argparse
import sys
import time
from contextlib import contextmanager


@contextmanager
def connect():
    # The Linux wheel's 'hid' uses libusb. Keep the kernel HID driver attached.
    if sys.platform.startswith("linux"):
        import hidraw as api
    else:
        import hid as api

    matches = api.enumerate(0x328F, 0x00C0)
    if len(matches) != 1:
        raise RuntimeError(f"Expected one PIXY HID interface, found {len(matches)}")
    path = matches[0]["path"]
    print(f"HIDAPI {api.version_str()} ({api.__name__}), one PIXY interface")
    device = api.device()
    device.open_path(path)
    try:
        yield device, path
    finally:
        device.close()


def exchange(device, command, payload=b""):
    """Send a query and read the matching 32-byte input report."""
    head = bytes.fromhex(command)
    n = len(payload)
    packet = (head + bytes([0, n, 0, n]) + payload).ljust(32, b"\0")
    if device.write(packet) != 32:
        raise OSError("Short HID write")
    deadline = time.monotonic() + 0.6
    while (remaining := deadline - time.monotonic()) > 0:
        reply = bytes(device.read(64, max(1, int(remaining * 1000))))
        if reply[:4] == head and len(reply) == 32:
            return reply
    raise TimeoutError(f"No 32-byte response for {command}")


def snapshot(device):
    mode = exchange(device, "09010101")[8]
    gesture = exchange(device, "09040201", b"\x02")
    if gesture[8] != 2 or gesture[9] not in (0, 1) or mode not in range(4):
        raise ValueError("Unexpected PIXY response")
    return {"mode": mode, "gesture": gesture[9]}


def compare(device, reference):
    result = snapshot(device)
    print("HIDAPI", result)
    if reference:
        direct = {key: reference.vendor(key) for key in result}
        print("direct", direct)
        if result != direct:
            raise RuntimeError("HIDAPI and direct hidraw disagree")
    return result


def set_tracking(device, value):
    if value not in (0, 1) or exchange(device, "09010101")[8] not in (0, 1):
        raise RuntimeError("Tracking requires an active stream with privacy off")
    packet = bytes.fromhex("0901010000010001") + bytes([value]) + bytes(23)
    if device.write(packet) != 32:
        raise OSError("Short tracking write")
    for _ in range(6):
        time.sleep(0.2)
        if exchange(device, "09010101")[8] == value:
            return
    raise RuntimeError(f"Tracking did not reach {value}")


def run(device, reference, toggle):
    initial = compare(device, reference)
    if not toggle:
        return
    original = initial["mode"]
    if original not in (0, 1):
        raise RuntimeError("Start PIXY video with privacy off before --toggle")
    try:
        set_tracking(device, 1 - original)
        if compare(device, reference) != dict(initial, mode=1 - original):
            raise RuntimeError("Unexpected state after toggle")
    finally:
        set_tracking(device, original)
        if compare(device, reference) != initial:
            raise RuntimeError("Failed to restore initial state")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="store_true", help="Compare Linux direct hidraw")
    parser.add_argument("--toggle", action="store_true", help="Switch tracking and restore")
    args = parser.parse_args()
    with connect() as (device, path):
        if not args.compare:
            run(device, None, args.toggle)
            return
        from pixy import Pixy
        camera = Pixy()
        with camera.video, camera.hid:
            if camera.hid.name.encode() != path:
                raise RuntimeError("HID paths differ")
            run(device, camera, args.toggle)


if __name__ == "__main__":
    main()
