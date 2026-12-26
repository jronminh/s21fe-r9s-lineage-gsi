# LineageOS 22.2 GSI for the Galaxy S21 FE SM-G990E (r9s, Exynos 2100)

Build scripts and notes that turn a prebuilt LineageOS 22.2 GSI (Android 15) into an image with working LTE calls and hardware support on
this one phone. Samsung's vendor partition stays as it is. **This is an experiment, published as it is.** It is not a maintained ROM.

There is nothing to flash here: no image, no APK, no Samsung file. You bring the inputs listed in [docs/BUILD.md](docs/BUILD.md) and build it yourself.

## Status, 2026-12-26
- The original image (called A9.1 in these notes) grew in many steps, tested only through DSU (Android's "try a system without installing it"), with One UI still installed.
- **Never flashed for real.** [docs/INSTALL.md](docs/INSTALL.md) says what is known and what is not.
- The scripts here are a rewrite that does all steps in one pass. Built from the original archive with a new key, the result was compared with A9.1 file by file:
  the same 7652 files with the same modes, owners and labels. The differences are the signatures, SDK version stamps, one unused class in Floss IMS, and SELinux rules for
  two Samsung programs that are no longer in the image. The SELinux policy compiles.
- **An image made by these scripts started on the phone through DSU on 2026-12-26**: 146 s from restart to ready, no crash or hang in the log, SELinux enforcing,
  all four hardware services and six overlays present, LTE signal shown, and Android reports calls over LTE as enabled (Viettel). That was one start of a few minutes.
  Calls and SMS were not repeated on this build; the table says on which earlier image each thing was seen.

| Works, seen on the phone | On |
|---|---|
| Calls and SMS both ways over LTE, with the open-source app Floss IMS. Viettel (Vietnam) only | A9v, app installed by hand |
| Mobile data over LTE | A8 |
| Charge limit, slower charging when warm, colour modes, battery health page | A5 to A8 |
| Always-on display, extra brightness in sunlight (544 nit measured) | A8 |
| Double tap to wake, reverse wireless charging, glove mode | A6 to A8 |

| Not working or not tested | |
|---|---|
| Fingerprint | Switched off in this build, see below |
| Emergency calls | **Not tested. Do not rely on this phone for them** |
| EVS codec, Wi-Fi calling, video calls | Not there |
| Other carriers | Untested defaults |
| Bluetooth headset, USB-C video, hotspot | Not tested |

## Fingerprint: off because the author's sensor is broken
The author's phone has a hardware fault: its fingerprint sensor came with a replacement screen and fails calibration, on One UI too. So fingerprint was left out.
That says nothing about other phones. If yours is healthy, delete the line with `device-r9s-no-fingerprint.xml` from `build.sh` before building.
Whether fingerprint then works on this system is unknown; nobody could test it here.

## Signing key
`build.sh` makes you a platform key of your own. Keep it private, and use the same one for later builds.

`demo-key/` holds the key of the test build described here, **public on purpose**, for experiments only. Anyone can sign an app with it that runs with system rights
on a phone built with it. Do not use it on a phone that holds anything you care about.

## More
- [docs/BUILD.md](docs/BUILD.md): inputs, tools, building
- [docs/CHANGES.md](docs/CHANGES.md): every change to the GSI and why
- [docs/INSTALL.md](docs/INSTALL.md): trying it through DSU, the risks of a real flash, the way back
- [NOTICE.md](NOTICE.md): origins. Licence: GPL-2.0

Not affiliated with Samsung, LineageOS, TrebleDroid or any carrier.
