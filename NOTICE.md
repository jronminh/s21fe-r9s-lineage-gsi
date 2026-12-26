# Origins and licence

This repository is under the GNU General Public License, version 2 (`LICENSE`), the licence of Floss IMS, which `floss-ims/r9s.patch` changes.

| Part | From | Licence at the origin |
|---|---|---|
| `floss-ims/` | build script and changes to CE1CECL/krazey-floss-ims, based on phhusson/ims | GPL-2.0 |
| `src/rw-system/c2-seccomp.sh` | TrebleDroid, device_phh_treble | that repository names no licence |
| `src/overlays/framework`: basis of `config.xml`, `values-land`, and `power_profile.xml` unchanged | TrebleDroid, vendor_hardware_overlay, `Samsung/r9s` | that repository names no licence |
| same: corner radius; cutout path | Daubfy/android_device_samsung_r9s | Apache-2.0 |
| same: brightness curve (255 numbers), and the curve in `src/etc/display_id_*.xml` | read from this phone's One UI settings | numbers describing the panel |
| Everything else | written for this project | - |

We can license only what is ours. For the two TrebleDroid pieces, whose repositories name no licence, ask their authors if you need certainty.

No Samsung program, library or picture is included, and the build adds none to the image. (The phone's own vendor partition, which stays on the phone, is Samsung's.)
The Lineage interfaces in `src/daemon` were written against the interface numbers in the LineageOS image.
