"""PIXY 328f:00c0. Linux V4L2 controls and USB HID reports."""
import fcntl
import select
import struct
import time
from pathlib import Path

# name: (minimum, maximum, Japanese UI label)
CONTROLS = {
    "pan": (-150, 150, "パン °"), "tilt": (-90, 90, "チルト °"),
    "zoom": (100, 150, "ズーム %"),
    "tracking": (0, 1, "AI 追尾"), "autofocus": (0, 1, "オートフォーカス"),
    "focus": (0, 1023, "手動フォーカス"),
    "target": (0, 2, "追尾対象"), "gesture": (0, 1, "ジェスチャー"),
    "privacy": (0, 1, "プライバシー"),
    "pan_speed": (1, 240, "パン速度 °/s"), "tilt_speed": (1, 240, "チルト速度 °/s"),
    "hflip": (0, 1, "左右反転"), "vflip": (0, 1, "上下反転"),
    "autorotate": (0, 1, "自動回転"), "audio": (1, 3, "マイク"),
    "brightness": (0, 255, "明るさ"), "contrast": (0, 255, "コントラスト"),
    "saturation": (0, 255, "彩度"), "hue": (0, 255, "色相"),
    "gamma": (0, 255, "ガンマ"), "sharpness": (0, 255, "シャープネス"),
    "awb": (0, 1, "自動ホワイトバランス"), "temperature": (2300, 7500, "色温度 K"),
    "autoexposure": (0, 1, "自動露出"), "exposure": (1, 5000, "露出 × 100 µs"),
    "gain": (0, 100, "ゲイン"), "frequency": (0, 2, "フリッカー対策"),
    "backlight": (1, 2, "逆光補正"),
}
V4L = dict(pan=0x9a0908, tilt=0x9a0909, zoom=0x9a090d, autofocus=0x9a090c,
           focus=0x9a090a, autoexposure=0x9a0901, exposure=0x9a0902,
           brightness=0x980900, contrast=0x980901, saturation=0x980902,
           hue=0x980903, gamma=0x980910, sharpness=0x98091b, awb=0x98090c,
           temperature=0x98091a, gain=0x980913, frequency=0x980918, backlight=0x98091c)
# SET, GET, selector (if any)
HID = {
    "mode": ("010100", "010101", b""),
    "target": ("040100", "040101", b""),
    "gesture": ("040200", "040201", b"\x02"),
    "audio": ("050003", "050004", b""),
    "pan_speed": ("030102", "030103", b"\x01"),
    "tilt_speed": ("030102", "030103", b"\x02"),
    "hflip": ("040008", "040007", b"\x01"),
    "vflip": ("040008", "040007", b"\x02"),
    "autorotate": ("040008", "040007", b"\x04"),
}


def devices():
    for node in sorted(Path("/sys/class/video4linux").glob("video*")):
        usb = (node / "device").resolve().parent
        if (node / "index").read_text().strip() != "0" or not (usb / "idVendor").exists():
            continue
        if [ (usb / k).read_text().strip() for k in ("idVendor", "idProduct")] == ["328f", "00c0"]:
            hid = next(usb.glob("*/0003:328F:00C0.*/hidraw/hidraw*"), None)
            yield Path("/dev") / node.name, Path("/dev") / hid.name if hid else None


def report(command, payload=b""):
    size = len(payload)
    return (bytes.fromhex("09" + command) + bytes([0, size, 0, size]) + payload).ljust(32, b"\0")


class Pixy:
    def __init__(self):
        found = list(devices())
        if len(found) != 1:
            raise RuntimeError(f"Connect one PIXY (328f:00c0), found {len(found)}")
        video, hid = found[0]
        self.video = video.open("r+b", buffering=0)
        self.hid = hid.open("r+b", buffering=0) if hid else None

    def uvc(self, key, value=None):
        scale = 3600 if key in ("pan", "tilt") else 1
        if value is not None:
            raw = (3 if value else 1) if key == "autoexposure" else value * scale
            fcntl.ioctl(self.video, 0xc008561c, struct.pack("Ii", V4L[key], raw))  # S_CTRL
        data = fcntl.ioctl(self.video, 0xc008561b, struct.pack("Ii", V4L[key], 0))  # G_CTRL
        raw = struct.unpack("Ii", data)[1]
        return int(raw == 3) if key == "autoexposure" else round(raw / scale)

    def vendor(self, key, value=None):
        if not self.hid:
            raise OSError("PIXY hidraw unavailable")
        put, get, selector = HID[key]
        speed = key.endswith("_speed")
        while select.select([self.hid], [], [], 0)[0]:
            if not self.hid.read(64):
                raise OSError("PIXY disconnected")
        if value is not None:
            data = struct.pack("<f", value) if speed else bytes([value])
            if key == "target":
                data += bytes(20)
            self.hid.write(report(put, selector + data))
            time.sleep(0.2)
        query = report(get, selector)
        self.hid.write(query)
        end = time.monotonic() + 0.6
        while select.select([self.hid], [], [], max(0, end - time.monotonic()))[0]:
            reply = self.hid.read(64)
            if not reply:
                raise OSError("PIXY disconnected")
            head = query[:4].replace(b"\x09\x03", b"\x09\x63") if speed else query[:4]
            if reply[:4] in (head, query[:4]) and reply[8:].startswith(selector):
                data = reply[8 + len(selector):]
                if len(data) >= (4 if speed else 1):
                    return round(struct.unpack_from("<f", data)[0]) if speed else data[0]
            if time.monotonic() >= end:
                break
        raise TimeoutError(f"No HID reply for {key}")

    def change(self, key, value):
        if key in V4L:
            actual = self.uvc(key, value)
        elif key in ("tracking", "privacy"):
            mode = self.vendor("mode")
            if key == "tracking" and mode == 2:
                raise ValueError("Disable privacy first")
            if key == "privacy" and not value and mode != 2:
                return mode_state(mode)
            requested = value * (2 if key == "privacy" else 1)
            mode = self.vendor("mode", requested)
            for _ in range(4):
                if mode == requested:
                    break
                time.sleep(0.15)
                mode = self.vendor("mode")
            return mode_state(mode)
        else:
            actual = self.vendor(key, value)
        return {key: actual}


def mode_state(mode):
    return dict(tracking=None if mode == 3 else int(mode == 1), privacy=int(mode == 2), mode=mode)
