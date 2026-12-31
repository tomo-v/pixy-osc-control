# pixy-osc-control

**English** · [日本語](README.ja.md)

Control one EMEET PIXY webcam (USB ID `328f:00c0`) on Linux from Max/MSP or another OSC client. This experimental service includes a browser panel that sends real OSC packets over UDP, so you can test the same receiver without Max.

```text
Browser → HTTP POST /send → Python OSC sender ─┐
                                              ├→ UDP 9000 → validation → V4L2 / hidraw → PIXY
Max [udpsend] ─────────────────────────────────┘
```

## Quick start

Use Python 3.11 or later with venv. On Ubuntu, install missing system tools with `sudo apt install python3-venv acl`. The camera driver uses the Python standard library. The only Python dependency is python-osc.

```sh
git clone https://github.com/tomo-v/pixy-osc-control.git
cd pixy-osc-control
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c 'from pixy import devices; print(list(devices()))'
```

The service needs read and write access to both device nodes. **Check the paths printed above** and grant access only where needed. For example, if the camera uses video0 and hidraw1, the following grants last until the device is disconnected. Device numbers can change on reconnection.

```sh
sudo setfacl -m "u:$USER:rw" /dev/hidraw1
sudo setfacl -m "u:$USER:rw" /dev/video0
```

For persistent HID access by the active desktop user, an administrator can save the following line in `/etc/udev/rules.d/70-emeet-pixy.rules`, run `sudo udevadm control --reload-rules`, then reconnect the camera.

```udev
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="328f", ATTRS{idProduct}=="00c0", TAG+="uaccess"
```

Start the service from the project directory.

```sh
.venv/bin/python server.py
```

Open the [control panel](http://127.0.0.1:8080/) on the Linux machine hosting the camera. The panel uses Japanese when the browser's preferred language is Japanese and English otherwise. Reload after changing your language. OSC addresses and diagnostic logs are shared across languages.

Stop with Ctrl+C. Restart after reconnecting USB. Use `--mock` to test OSC without hardware, or change ports with `--port 9001 --http 8081`.

- Start the preview or open the PIXY video stream in another application. Tracking status is unavailable in standby (mode 3). Preview uses the browser's local camera. It sends no audio or video to the service and cannot display a remote VM's camera.
- Turn off AI tracking before manual PTZ. Allow room for the camera to move and start with small angles. Release a slider or press Enter in a number field to send a value. Leaving the field also commits changes.
- The terminal and panel show TX (panel sent), RX (UDP received), READ (setting matched), CHECK (mismatch or standby) and ERROR (failure). READ does not confirm physical movement. The panel retains 80 events. Settings are read at startup and after changes. Tracking and privacy are also polled roughly every two seconds.

## Max/MSP

Open [pixy.maxpat](pixy.maxpat) and click a message box. The default destination is localhost. For Max on another computer, replace the example Linux host address below with yours.

1. On Linux, run `.venv/bin/python server.py --bind 192.168.1.50`.
2. In Max, edit the object to `udpsend 192.168.1.50 9000`. The web panel remains local to Linux.
3. Connect a message box such as `/pixy/pan 5` to [udpsend](https://docs.cycling74.com/reference/udpsend/) and click it. Look for RX and READ. For a number box, use `/pixy/pan $1`.

UDP has no authentication. Use a trusted network and restrict incoming traffic to trusted senders. The service sends no OSC replies. It processes packets serially and does not wait for bundle timetags. Allow at least 0.2 seconds for HID changes and throttle repeated commands.

## OSC reference

Prefix each control with `/pixy/`, for example `/pixy/zoom 110`. Send one integer or float. Continuous values are rounded to the nearest integer. Switches and discrete modes require whole numbers. Out-of-range values are rejected. For switches, send 1 for on and 0 for off.

| Control | Values |
|---|---|
|pan / tilt|Absolute angle in degrees, −150 to 150 / −90 to 90|
|zoom|100–150%|
|tracking|AI person tracking on/off|
|autofocus / focus|Continuous autofocus on/off / manual focus 0–1023 with autofocus off|
|target|0 automatic, 1 face, 2 upper body|
|gesture / privacy|Gesture control / privacy on/off. Privacy blocks tracking changes. Leaving privacy restores normal mode.|
|pan_speed / tilt_speed|1–240 degrees per second per axis|
|hflip / vflip / autorotate|Horizontal flip / vertical flip / automatic rotation on/off|
|audio|1 noise reduction, 2 live, 3 original|
|brightness / contrast / saturation / hue / gamma / sharpness|0–255 each|
|awb / temperature|Auto white balance on/off / 2300–7500 K with automatic adjustment off|
|autoexposure / exposure|Auto exposure on/off / 1–5000 in units of 100 µs with automatic exposure off|
|gain / frequency / backlight|Gain 0–100 / anti-flicker 0 off, 1 50 Hz, 2 60 Hz / backlight compensation 1–2|

## Development and testing

- [pixy.py](pixy.py) matches devices by USB parent and uses V4L2 ioctls and 32-byte HID reports. Register controls in CONTROLS and V4L or HID, then add the English label in [index.html](index.html).
- [server.py](server.py) handles OSC and local HTTP. The browser panel displays the controls and logs.
- Run `.venv/bin/python -m unittest -v` without a camera.
- Hardware tests used USB passthrough on an Ubuntu 26.04 VM. They covered PTZ, continuous autofocus and AI tracking settings, readback and motor position feedback. Tracking and focus accuracy, all optional settings, browser video and the patch in Max itself have not been fully tested. Firmware versions may differ.

Protocol references include [pixy-control](https://github.com/aronpc/pixy-control/blob/HEAD/helper/pixyd.py) and [emeet-pixyd](https://github.com/LarsArtmann/emeet-pixyd/blob/HEAD/hid.go). Neither project is required at runtime.

[MIT License](LICENSE)
