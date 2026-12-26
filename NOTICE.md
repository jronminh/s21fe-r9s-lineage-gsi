# Origins and licence

This repository is under the GNU General Public License, version 2 (`LICENSE`), the licence of Floss IMS, which `floss-ims/r9s.patch` changes.

| Part | From | Licence at the origin |
|---|---|---|
| `floss-ims/` | build script and changes to CE1CECL/krazey-floss-ims, based on phhusson/ims | GPL-2.0 |
| `src/rw-system/c2-seccomp.sh` | TrebleDroid, device_phh_treble | that repository names no licence |
| `src/overlays/framework`: basis of `config.xml`, `values-land`, and `power_profile.xml` unchanged | TrebleDroid, vendor_hardware_overlay, `Samsung/r9s` | that repository names no licence |
| same: corner radius; cutout path | Daubfy/android_device_samsung_r9s | Apache-2.0 |
| same: brightness curve (255 numbers), and the curve in `src/etc/display_id_*.xml` | read from the One UI settings of the test device | numbers describing the panel |
| Everything else | written for this project | - |

The GPL-2.0 grant covers only the parts written for this project. The licence of the two TrebleDroid pieces is unclear, since their repositories name none; only their authors can clarify it.

No Samsung program, library or picture is included, and the build adds none to the image. (The vendor partition, which stays on the device, is Samsung's.)
The Lineage interfaces in `src/daemon` were written against the interface numbers in the LineageOS image.
