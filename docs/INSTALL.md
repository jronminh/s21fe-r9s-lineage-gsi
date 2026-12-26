# Installation

For SM-G990E only; other S21 FE models have different hardware. Requires an unlocked bootloader and root. Risk of total data loss or an unusable device.

## DSU (tested)
The image and its data are stored as files in the /data partition of One UI. With the one-shot flag, any restart returns to One UI.
The sha256 of the image should be verified on the device before installation. Commands, as root in One UI:
```bash
cat r9s.img | gsi_tool install --gsi-size $(stat -c %s r9s.img) --userdata-size 8589934592 --wipe --no-reboot
gsi_tool enable -s      # one boot only
reboot
```
Removal: `gsi_tool wipe`.

adb requires confirmation on the device screen; until then the test system is not accessible from a computer.

## Real flash (never tested)
The following is based on reading and measurement only:
- The image fits the start of the logical partition `system`. No other partition needs to be written.
- vbmeta must have flags 3. The image does not boot with a stock vbmeta.
- /data uses metadata encryption. After /data is erased, the system must set up encryption on first boot. DSU never takes this path; this is the largest unknown.

Prerequisites:
- Full stock firmware for the exact model, at the same or a newer bootloader revision
- Known key combinations for download mode and recovery
- A backup of EFS

The bootloader must never be relocked. EFS, modem and persist must never be written.

Recovery: flash the full stock firmware in download mode. This erases the device.
