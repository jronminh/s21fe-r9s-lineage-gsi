# LineageOS 22.2 GSI for the Galaxy S21 FE SM-G990E (r9s, Exynos 2100)

Build scripts that turn a prebuilt LineageOS 22.2 GSI (Android 15) into an image for the SM-G990E, with calls over LTE and support for device-specific hardware.
The Samsung vendor partition is not modified.

Experimental, provided as is, not maintained as a ROM. No image, APK or Samsung file is included. Build inputs: [docs/BUILD.md](docs/BUILD.md).

## Status, 2026-12-26
- Tested only through DSU, with One UI still installed. **Never flashed to the device.** See [docs/INSTALL.md](docs/INSTALL.md).
- Development went through a series of test images, A to A9.1. This repository reproduces the result in a single build.
- File comparison of the single build with A9.1: same 7652 files, modes, owners and labels. Differences: signatures, SDK version stamps, one unused class in Floss IMS,
  and SELinux rules for two Samsung programs no longer in the image.
- Boot test of the single build: one DSU boot, observed for a few minutes. 146 s from restart to ready, no crash or hang in the log, SELinux enforcing,
  all four hardware services and six overlays present, LTE signal shown, calls over LTE reported as enabled (Viettel).
- Calls and SMS were not retested on the single build. The table below lists the image each function was tested on.

## What works
| Function | Tested on image |
|---|---|
| Calls and SMS over LTE, both directions, through Floss IMS (open source). Viettel (Vietnam) only | A9v, app installed manually |
| Mobile data over LTE | A8 |
| Charge limit, slower charging when warm, colour modes, battery health page | A5 to A8 |
| Always-on display, extra brightness in sunlight (544 nit measured) | A8 |
| Double tap to wake, reverse wireless charging, glove mode | A6 to A8 |

## Known issues
| Function | State |
|---|---|
| Emergency calls | **Not tested. Must not be relied on** |
| Fingerprint | Disabled in this build, see below |
| EVS codec, Wi-Fi calling, video calls | Not available |
| Carriers other than Viettel | Default settings, not tested |
| Bluetooth headset, USB-C video, hotspot | Not tested |

Minor issues: [docs/CHANGES.md](docs/CHANGES.md#known-issues).

### Fingerprint
Disabled because of a hardware fault on the test device: the sensor on its replacement screen fails calibration, on One UI as well. Function with a healthy sensor is unknown.
To enable it, delete the line with `device-r9s-no-fingerprint.xml` from `build.sh` before building.

## Signing key
`build.sh` generates a new platform key on the first run. The key must stay private and be reused for later builds.

`demo-key/` contains the key of the test build, **published intentionally**, for experiments only. Any app signed with it can run with system rights on a device whose
image was built with it. Not suitable for a device holding important data.

## Documentation
- [docs/BUILD.md](docs/BUILD.md): inputs, tools, build steps
- [docs/CHANGES.md](docs/CHANGES.md): changes to the GSI and reasons
- [docs/INSTALL.md](docs/INSTALL.md): DSU, flashing risks, recovery
- [NOTICE.md](NOTICE.md): origins. Licence: GPL-2.0

Not affiliated with Samsung, LineageOS, TrebleDroid or any carrier.
