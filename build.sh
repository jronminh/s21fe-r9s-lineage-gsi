#!/bin/bash
# LineageOS 22.2 GSI -> image for the Galaxy S21 FE SM-G990E (r9s), in one pass. Works on files only: no root, no mounts, no phone.
# usage: build.sh GSI.7z|GSI.img OUT.img      Run floss-ims/build.sh first. Settings: env.sh. Every file it changes: docs/CHANGES.md
set -euo pipefail; H=$(cd "$(dirname "$0")" && pwd); . "$H/inputs.sh"; . "$H/env.sh"
[ $# = 2 ] || die "usage: build.sh GSI.7z|GSI.img OUT.img"
IN=$(realpath "$1"); OUT=$(realpath -m "$2"); [ ! -e "$OUT" ] || die "$OUT exists"; FLOSS=$WORK/PhhIms.apk; [ -s "$FLOSS" ] || die "run floss-ims/build.sh first"
W=$WORK/image; rm -rf "$W"; mkdir -p "$W"/{tree,new,signed}; make_keys; N=$W/new; S=$H/src; LIST=$W/list; : > "$LIST"
FILE=u:object_r:system_file:s0; SEL=/system/system_ext/etc/selinux
rep(){ printf '%s\t%s\t=\n' "$1" "$2" >> "$LIST"; }                                    # replace, keep mode, owner and label
new(){ printf '%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "${3:-644}" "${4:-0}" "${5:-$FILE}" >> "$LIST"; }
del(){ printf '%s\tDELETE\n' "$1" >> "$LIST"; }
fsck(){ local r=0; e2fsck -fy "$1" > "$W/fsck.log" 2>&1 || r=$?; [ $r -le 1 ] || { cat "$W/fsck.log"; die "e2fsck $r"; }; }
step(){ echo "== $*"; }

step "1 base image: check, drop the AVB footer, grow to 2716 MiB"
case $IN in
  *.7z) echo "$GSI_7Z_SHA256  $IN" | sha256sum -c --quiet -; 7z x -y -o"$W/7z" "$IN" >/dev/null; mv "$(find "$W/7z" -name '*.img')" "$W/base.img"; rm -r "$W/7z";;
  *) cp --sparse=always "$IN" "$W/base.img";;
esac
echo "$GSI_IMG_SHA256  $W/base.img" | sha256sum -c --quiet -
blocks=$(dumpe2fs -h "$W/base.img" 2>/dev/null | awk '/^Block count:/{print $3}'); truncate -s $((blocks*4096)) "$W/base.img"
fsck "$W/base.img"; resize2fs "$W/base.img" 695296 > "$W/resize.log" 2>&1; fsck "$W/base.img"
debugfs -R "rdump / $W/tree" "$W/base.img" >/dev/null 2>&1; T=$W/tree; [ -s "$T/system/build.prop" ] || die "unpacking failed"

step "2 start script: stray 'done', Samsung codec policy, /data size in fstab"
python3 -I "$H/lib/edit.py" rw-system "$T/system/bin/rw-system.sh" "$N/rw-system.sh"
cat "$S/rw-system/c2-seccomp.sh" "$S/rw-system/fstab-length.sh" >> "$N/rw-system.sh"; sh -n "$N/rw-system.sh"; rep /system/bin/rw-system.sh "$N/rw-system.sh"

step "3 properties, mobile network entry"
for p in system system/product/etc system/system_ext/etc; do o=$N/$(echo $p | tr / _).prop; python3 -I "$H/lib/edit.py" prop "$T/$p/build.prop" "$o" "$p"; rep "/$p/build.prop" "$o"; done
python3 -I "$H/lib/edit.py" apn "$T/system/product/etc/apns-conf.xml" "$N/apns-conf.xml"; rep /system/product/etc/apns-conf.xml "$N/apns-conf.xml"

step "4 hardware service"
"$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang++" -std=c++17 -O2 -Wall -Wextra -Werror -fPIE -pie -static-libstdc++ -s \
  -o "$N/device-hardware-r9s" "$S/daemon/device-hardware-r9s.cpp" "$T/system/lib64/libbinder_ndk.so" -llog -Wl,--allow-shlib-undefined
new /system/bin/device-hardware-r9s "$N/device-hardware-r9s" 755 2000 u:object_r:device_hardware_r9s_exec:s0
new /system/etc/init/device-hardware-r9s.rc "$S/daemon/device-hardware-r9s.rc"; new /system/etc/vintf/manifest/device-hardware-r9s.xml "$S/daemon/device-hardware-r9s.xml"
join(){ cp "$T$SEL/$1" "$N/$1"; [ -z "$(tail -c1 "$N/$1")" ] || echo >> "$N/$1"; cat "$S/daemon/$2" >> "$N/$1"; rep "$SEL/$1" "$N/$1"; }
join system_ext_sepolicy.cil sepolicy.cil; join system_ext_file_contexts file_contexts; join system_ext_service_contexts service_contexts

step "5 small files"
new /system/etc/init/device-r9s-simslots.rc "$S/etc/device-r9s-simslots.rc"; new /system/etc/permissions/device-r9s-no-fingerprint.xml "$S/etc/device-r9s-no-fingerprint.xml"
new /system/product/etc/displayconfig DIR 755; new /system/product/etc/displayconfig/display_id_4633128672291735937.xml "$S/etc/display_id_4633128672291735937.xml"
new /system/etc/permissions/privapp-permissions-me.phh.ims.xml "$S/etc/privapp-permissions-me.phh.ims.xml"

step "6 helper app and overlays"
A=$W/app; mkdir -p "$A"/{gen,cls}; aapt2 compile --dir "$S/app/res" -o "$A/res.zip"; aapt2 link -I "$ANDROID_JAR" --manifest "$S/app/AndroidManifest.xml" --java "$A/gen" -o "$A/u.apk" "$A/res.zip"
$JC -cp "$ANDROID_JAR" -d "$A/cls" $(find "$S/app/java" "$A/gen" -name '*.java'); java_to_dex "$A/dex" "$A/cls"; python3 -I "$H/lib/apk.py" add "$A/u.apk" "$A/dex/classes.dex"; sign "$A/u.apk" "$N/DeviceHardware.apk"
new /system/app/DeviceHardware DIR 755; new /system/app/DeviceHardware/DeviceHardware.apk "$N/DeviceHardware.apk"
for o in framework telephony carrierconfig aperture systemui settings; do f=device-r9s-$o-overlay.apk
  aapt package -f -M "$S/overlays/$o/AndroidManifest.xml" -S "$S/overlays/$o/res" -I "$ANDROID_JAR" -F "$W/$o.u"; python3 -I "$H/lib/axml_overlay.py" "$W/$o.u" "$W/$o.p"; sign "$W/$o.p" "$N/$f"; new /system/product/overlay/$f "$N/$f"; done

step "7 Floss IMS"
apksigner verify --min-sdk-version 33 --print-certs "$FLOSS" | grep -q "$(openssl x509 -in "$KEYS/platform.x509.pem" -outform DER | sha256sum | cut -c1-64)" || die "PhhIms.apk is signed with another key"
new /system/priv-app/PhhIms DIR 755; new /system/priv-app/PhhIms/PhhIms.apk "$FLOSS"

step "8 phone service and Settings: patch the code"
bak(){ java -Xmx4g -cp "$SMALI_CP" org.jf.baksmali.Main d -a 30 --di false -o "$2" "$1"; }; asm(){ java -Xmx4g -cp "$SMALI_CP" org.jf.smali.Main a -a 30 -o "$2" "$1"; }
P=$W/tele; mkdir -p "$P"/{stub,cls}; APK=$T/system/priv-app/TeleService/TeleService.apk; unzip -qo "$APK" classes.dex -d "$P/orig"; [ "$(unzip -l "$APK" | grep -c 'classes.*\.dex')" = 1 ] || die "TeleService has more than one dex"
$JC -cp "$ANDROID_JAR" -d "$P/stub" $(find "$S/tele/stubs" -name '*.java'); $JC -cp "$P/stub:$ANDROID_JAR" -d "$P/cls" "$S/tele/src/r9s/SignalPoll.java"; java_to_dex "$P/dex" "$P/cls" --classpath "$P/stub"
bak "$P/orig/classes.dex" "$P/sm"; python3 -I "$H/lib/edit.py" tele "$P/sm"; asm "$P/sm" "$P/classes.dex"; python3 -I "$H/lib/dexcheck.py" "$P/orig/classes.dex" "$P/classes.dex" 5
python3 -I "$H/lib/apk.py" replace "$APK" "$P/u.apk" classes.dex="$P/classes.dex" classes2.dex="$P/dex/classes.dex"; sign "$P/u.apk" "$N/TeleService.apk"; rep /system/priv-app/TeleService/TeleService.apk "$N/TeleService.apk"
P=$W/settings; mkdir -p "$P/cls"; APK=$T/system/system_ext/priv-app/Settings/Settings.apk; unzip -qo "$APK" classes2.dex -d "$P/orig"; [ "$(unzip -l "$APK" | grep -c 'classes.*\.dex')" = 3 ] || die "Settings does not have three dex files"
$JC -cp "$ANDROID_JAR" -d "$P/cls" "$S/settings/KernelBattery.java"; java_to_dex "$P/dex" "$P/cls"
bak "$P/orig/classes2.dex" "$P/sm"; python3 -I "$H/lib/edit.py" settings "$P/sm"; asm "$P/sm" "$P/classes2.dex"; python3 -I "$H/lib/dexcheck.py" "$P/orig/classes2.dex" "$P/classes2.dex" 2
python3 -I "$H/lib/apk.py" replace "$APK" "$P/u.apk" classes2.dex="$P/classes2.dex" classes4.dex="$P/dex/classes.dex"; sign "$P/u.apk" "$N/Settings.apk"; rep /system/system_ext/priv-app/Settings/Settings.apk "$N/Settings.apk"

step "9 parts for other phones out"
for d in priv-app/TrebleApp priv-app/QcRilAm priv-app/MtkInCallService app/QcRilAm; do [ -d "$T/system/$d" ] && del /system/$d; done
del /system/etc/permissions/privapp-permissions-me.phh.treble.app.xml; del /system/etc/sysconfig/sysconfig-me.phh.treble.app.xml
kept=0; for f in "$T"/system/product/overlay/treble-overlay-*.apk; do case $(aapt dump xmltree "$f" AndroidManifest.xml 2>/dev/null | grep -m1 -oE 'package="[^"]+"' | cut -d'"' -f2) in
  me.phh.treble.overlay.highpriomisc|me.phh.treble.overlay.nightmode|me.phh.treble.overlay.tethering|me.phh.treble.overlay.wifi) kept=$((kept+1));; *) del "/system/product/overlay/$(basename "$f")";; esac; done; [ $kept = 4 ] || die "expected to keep 4 treble overlays, found $kept"

step "10 sign every remaining app that carried the GSI builder's platform key"
python3 -I "$H/lib/resign.py" "$T" "$W/signed" "$KEYS" "$LIST"

step "11 write the image and prove that only the listed files changed"
python3 -I "$H/lib/apply.py" "$W/base.img" "$OUT" "$LIST" "$W/apply"
(cd "$(dirname "$OUT")" && sha256sum "$(basename "$OUT")" | tee "$(basename "$OUT").sha256")
