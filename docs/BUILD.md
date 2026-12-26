# Building

Requires Linux on x86-64 (tested on Debian 13 in WSL2) and about 15 GB free on a Linux file system. Root and a connected device are not required.

## Inputs
| Input | Version | Source |
|---|---|---|
| GSI | `LineageOS-22.2-20260105-VANILLA-EXT4-GSI.7z`, 895,742,353 bytes, sha256 `024c216b348dd39c26164aaaabdcd2e3bb88abc97b5595fb46034d0aadc449f0` | [release v2026.01.05-lineage22.2](https://github.com/MisterZtr/LineageOS_gsi/releases/tag/v2026.01.05-lineage22.2) by MisterZtr, [file on SourceForge](https://sourceforge.net/projects/misterztr-gsi/files/LineageOS/Android%2015/LineageOS-22.2-20260105-VANILLA-EXT4-GSI.7z/download) |
| the image inside | sha256 `ad4d00d5b865c35964033c7ac8aafe74c67a1921b7fcd3f9491df643ac17fd8f` | |
| Floss IMS | github.com/CE1CECL/krazey-floss-ims, commit `bfe45c9f6fa68655c12279924a820e0366922b52` | fetched by `floss-ims/build.sh` |
| Kotlin compiler | `kotlin-compiler-1.9.25.zip` | JetBrains' GitHub releases |
| coroutines | `kotlinx-coroutines-core-jvm-1.6.4.jar`, `kotlinx-coroutines-android-1.6.4.jar` | Maven Central, org.jetbrains.kotlinx |

All hashes are in `inputs.sh` and are checked. Any other GSI build is rejected by design.

## Tools
| Tool | Tested version |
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
export WORK=$HOME/r9s-gsi-work      # work files and the generated key ($WORK/keys)
floss-ims/build.sh
./build.sh LineageOS-22.2-20260105-VANILLA-EXT4-GSI.7z r9s.img
```
To use the public demo key instead of a generated one: `export KEYS=$PWD/demo-key`. See the warning in the [README](../README.md#signing-key).

## Verification
The image hash differs in every build because of file dates and the signing key. Instead, `build.sh` verifies that only the listed files changed and that each has the
expected content, mode, owner and SELinux label. The build stops if a text to be edited does not occur exactly once, or if one of the two patched apps loses a code reference.

`check-policy.sh` compiles the SELinux policy with the compiler from the LineageOS image. It requires the policy files of the target device (`/vendor/etc/selinux`) and `qemu-aarch64`.
It must be run after any change in `src/daemon`: a device does not boot with a policy that does not compile.
