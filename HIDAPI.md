# Phase 1 · Linux HIDAPI experiment

[日本語](HIDAPI.ja.md)

**Result** — HIDAPI detected the PIXY and read the same mode and gesture values as the existing Linux driver. Tracking writes succeeded across three cycles. This is an isolated probe. The OSC service still uses the original driver.

## Reproduce

Use the device permissions in [README](README.md) and stop other PIXY control clients, including server.py. Connect one PIXY. From the project root in an activated virtual environment, run the following.

```sh
python -m pip install -r requirements-hidapi.txt
python hidapi_probe.py
python hidapi_probe.py --compare
```

These queries leave the settings unchanged. The first command after installation uses HIDAPI alone. The second also opens the Linux video and hidraw nodes through pixy.py and checks both paths and values.

To test writes, start a PIXY video stream in another application. Allow room for motor movement. Keep the stream active throughout the test.

```sh
python hidapi_probe.py --compare --toggle
```

This switches tracking to the opposite state and attempts to restore the original state even after a failed comparison. It refuses to toggle in standby or privacy mode. Check the final state manually if the device disconnects or the process is interrupted. Stop video and repeat the read-only comparison to check standby.

## Hardware observations

Ubuntu 26.04 VM, USB passthrough, PIXY 328f:00c0, CPython 3.14 x86-64, hidapi 0.16.0. The Linux wheel exposed both hid and hidraw. We used the HIDAPI **hidraw** extension with the existing device ACL. The reference used direct Linux file I/O. Both paths ultimately use the same kernel driver. No USB driver replacement was needed.

| Stage | HIDAPI mode | Direct mode | Gesture on both |
|---|---|---|---|
| Before capture | 3 | 3 | 1 |
| Capture started | 0 | 0 | 1 |
| Tracking enabled | 1 | 1 | 1 |
| Tracking restored | 0 | 0 | 1 |
| After capture stopped | 3 | 3 | 1 |

OpenCV opened the V4L2 stream and grabbed frames without saving them. Each of three separate probe invocations during capture returned 0 → 1 → 0. Mode and gesture matched at all 11 checkpoints including standby before and after capture. Only tracking was written. This checks device settings, not subject recognition or tracking accuracy.

Reports were 32 bytes including ID 0x09. Mode used GET 09 01 01 01 and SET 09 01 01 00. Gesture used GET 09 04 02 01 with selector 02.

## Next experiment

Windows remains untested. The standalone path imports hid there and avoids Linux-only pixy.py. Start with the read-only probe without --compare. Check how many HID collections Windows exposes before trying --toggle. The probe currently refuses ambiguous matches. Test concurrent capture with OBS separately. Windows UVC control is outside this experiment.
