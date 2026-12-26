# Building

Linux on x86-64 (we used Debian 13 in WSL2), about 15 GB free on a Linux file system. No root, no phone.

## Inputs
| What | Exactly | Where |
|---|---|---|
| GSI | `LineageOS-22.2-20260105-VANILLA-EXT4-GSI.7z`, 895,742,353 bytes, sha256 `024c216b348dd39c26164aaaabdcd2e3bb88abc97b5595fb46034d0aadc449f0` | [release v2026.01.05-lineage22.2](https://github.com/MisterZtr/LineageOS_gsi/releases/tag/v2026.01.05-lineage22.2) by MisterZtr, [file on SourceForge](https://sourceforge.net/projects/misterztr-gsi/files/LineageOS/Android%2015/LineageOS-22.2-20260105-VANILLA-EXT4-GSI.7z/download) |
| the image inside | sha256 `ad4d00d5b865c35964033c7ac8aafe74c67a1921b7fcd3f9491df643ac17fd8f` | |
| Floss IMS | github.com/CE1CECL/krazey-floss-ims, commit `bfe45c9f6fa68655c12279924a820e0366922b52` | fetched by `floss-ims/build.sh` |
| Kotlin compiler | `kotlin-compiler-1.9.25.zip` | JetBrains' GitHub releases |
| coroutines | `kotlinx-coroutines-core-jvm-1.6.4.jar`, `kotlinx-coroutines-android-1.6.4.jar` | Maven Central, org.jetbrains.kotlinx |

All hashes are in `inputs.sh` and are checked. Another GSI build will stop at one of the checks; that is intended.

## Tools
| Tool | Version we used |
|---|---|
| Android SDK build-tools | 35.0.1 |
| Android SDK platform | android-35, revision 2 |
| Android NDK | r27c (27.2.12479018) |
| JDK | OpenJDK 21 |
| smali and baksmali | 2.5.2, Debian package `libsmali-java` |
| e2fsprogs | 1.47.2 |
| Also | python3, openssl, git, 7z, unzip |

## Build
```bash
export BUILD_TOOLS=/path/to/build-tools/35.0.1 ANDROID_JAR=/path/to/platforms/android-35/android.jar NDK=/path/to/android-ndk-r27c
export DL=/path/to/downloads        # the Kotlin zip and the two coroutines jars
export WORK=$HOME/r9s-gsi-work      # work files and your key ($WORK/keys)
floss-ims/build.sh
./build.sh LineageOS-22.2-20260105-VANILLA-EXT4-GSI.7z r9s.img
```
To use the public demo key instead of your own: `export KEYS=$PWD/demo-key`. Read the warning in the README first.

## Checking the result
The image hash is different in every build: files get the date of the build, and your key differs. So `build.sh` proves something else:
only the files on its list changed, and each has the right content, mode, owner and SELinux label. Edits stop the build if the text they change is not there exactly once,
and the two patched apps must keep every code reference they had.

`check-policy.sh` compiles the SELinux policy with LineageOS's own compiler. It needs the policy files of your own phone (`/vendor/etc/selinux`) and `qemu-aarch64`.
Run it after changing anything in `src/daemon`: a policy that does not compile means a phone that does not boot.
