# What we change in the GSI, and why

| Change | Why |
|---|---|
| AVB footer dropped, file system grown to 2716 MiB | Room for our files. Needs vbmeta flags 3 (verification off) on a real flash |
| `/system/bin/rw-system.sh`: stray `done` | It ended the script about 400 lines early, so none of the later Samsung setup ran |
| same: codec seccomp policy | Samsung's software codec service was killed at start, which could hang the boot (TrebleDroid's fix) |
| same: `length=` in the phone's fstab | vold passed it on as a size and /data could not be formatted. A corrected copy is mounted over it; /vendor is not written |
| all apps with the platform key signed again | Our helper app and Floss IMS run as the system user and must carry the platform key of the image |
| `TeleService.apk`: 4 hwbinder threads | With one thread, the phone process and the radio service could wait for each other for ever |
| same: `SignalPoll` | The modem service sends LineageOS no signal updates, so the icon froze. Asks every 15 s while the screen is on |
| `PhhIms.apk`, its permission list, two overlays | Calls and SMS over LTE. See `floss-ims/r9s.patch` for our three changes |
| `apns-conf.xml` | An `ims` entry for Viettel |
| `device-hardware-r9s` with its SELinux rules | Links LineageOS's own settings to Samsung's kernel nodes: charge limit, colour mode, glove mode, reverse charging. Also slower charging when warm, and the battery's age |
| `DeviceHardware.apk` | Double tap to wake and the reverse charging switch. No process stays running |
| `Settings.apk` | Battery information page reads cycle count and capacity from the kernel |
| overlays, `displayconfig` | Brightness curve, cutout, corners, always-on display, sunlight mode, cameras |
| `build.prop` files | Hidden cameras, Bluetooth call setting, full brightness range, mobile data on by default, adb asks for permission |
| `device-r9s-simslots.rc` | The radio service reads this property; One UI sets it |
| `device-r9s-no-fingerprint.xml` | Only because our phone's sensor is broken, see README |
| Treble app, two apps and about 440 overlays for other phones removed | Their useful parts for this phone moved into the parts above |

## What we learned on the way
- Do not mount overlayfs over a system folder on this kernel: it locked up a CPU at once. Bind mounts work.
- All builds from the same GSI have the same fingerprint, so Android keeps parsed packages from an older build while files look old. Hence real file dates.
- Leaving out P-Access-Network-Info made Viettel treat calls as outside the home area; answering SMS on the wrong flow made it send each one four times. Both are in the patch.

## Still rough
- Fingerprint is off for everybody by default, although only our phone's sensor is broken.
- Colour mode names are English only.
- The battery's cycle count starts from One UI's value in EFS (read only) and is lost when /data is erased.
- Charging with the phone switched off ignores the charge limit.
- `src/etc/display_id_4633128672291735937.xml` was made by a script from our measurements, which are not in this repository.
