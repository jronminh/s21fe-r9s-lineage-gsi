# LineageOS 22.2 GSI for the Galaxy S21 FE SM-G990E (r9s, Exynos 2100)

We took a prebuilt LineageOS 22.2 GSI (Android 15) and worked out what it needs to be usable on our Galaxy S21 FE: calls over LTE, and support for this
phone's hardware. Samsung's vendor partition stays as it is. This repository is our report and the build scripts. **It is an experiment, published as it is**, not a ROM we maintain.

We publish no image, no APK and no Samsung file. With the inputs listed in [docs/BUILD.md](docs/BUILD.md) you can build the same thing yourself.

## Where we are, 2026-12-26
- We worked in many small steps, from image A to A9.1, and tested only through DSU (Android's way to try a system without installing it), with One UI still installed.
- **We have never flashed it for real.** [docs/INSTALL.md](docs/INSTALL.md) says what we know about that and what we do not.
- We then rewrote all steps as the single build in this repository. We built it from the original archive with a new key and compared it with A9.1 file by file:
  the same 7652 files with the same modes, owners and labels. The differences are the signatures, SDK version stamps, one unused class in Floss IMS, and SELinux rules for
  two Samsung programs that are no longer in the image.
- **That build started on our phone through DSU**: 146 s from restart to ready, no crash or hang in the log, SELinux enforcing, all four hardware services and six overlays
  present, LTE signal shown, and Android reports calls over LTE as enabled (Viettel). It was one start, watched for a few minutes.
  We did not repeat calls and SMS on it; the table says on which earlier image we saw each thing work.

| What we saw working | On image |
|---|---|
| Calls and SMS both ways over LTE, with the open-source app Floss IMS. Viettel (Vietnam) only | A9v, app installed by hand |
| Mobile data over LTE | A8 |
| Charge limit, slower charging when warm, colour modes, battery health page | A5 to A8 |
| Always-on display, extra brightness in sunlight (544 nit measured) | A8 |
| Double tap to wake, reverse wireless charging, glove mode | A6 to A8 |

| What does not work, or what we have not tested | |
|---|---|
| Fingerprint | Switched off in this build, see below |
| Emergency calls | **Not tested. Do not rely on this phone for them** |
| EVS codec, Wi-Fi calling, video calls | Not there |
| Other carriers | Untested defaults |
| Bluetooth headset, USB-C video, hotspot | Not tested |

## Fingerprint: off because our sensor is broken
Our phone has a hardware fault: its fingerprint sensor came with a replacement screen and fails calibration, on One UI too. So we left fingerprint out.
That says nothing about other phones. If yours is healthy, delete the line with `device-r9s-no-fingerprint.xml` from `build.sh` before building.
We cannot test whether fingerprint then works on this system. If you try it, tell us.

## Signing key
`build.sh` makes you a platform key of your own. Keep it private, and use the same one for later builds.

`demo-key/` holds the key of our own test build. We made it **public on purpose**, for experiments only. Anyone can sign an app with it that runs with system rights
on a phone built with it. Do not use it on a phone that holds anything you care about.

## More
- [docs/BUILD.md](docs/BUILD.md): inputs, tools, building
- [docs/CHANGES.md](docs/CHANGES.md): every change we made to the GSI and why
- [docs/INSTALL.md](docs/INSTALL.md): trying it through DSU, the risks of a real flash, the way back
- [NOTICE.md](NOTICE.md): origins. Licence: GPL-2.0

We are not affiliated with Samsung, LineageOS, TrebleDroid or any carrier.
