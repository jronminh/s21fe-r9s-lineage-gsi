#!/bin/bash
# check-policy.sh SYSTEM_TREE VENDOR_SELINUX: compiles the policy as the phone does, with the secilc of the GSI, under qemu-aarch64.
# SYSTEM_TREE: an unpacked image (debugfs -R "rdump / DIR" r9s.img). VENDOR_SELINUX: /vendor/etc/selinux of your phone. A broken copy must be rejected.
set -euo pipefail; T=$(realpath "$1"); V=$(realpath "$2"); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; E=$T/system/system_ext/etc/selinux
F=("$T/system/etc/selinux/plat_sepolicy.cil" "$T/system/etc/selinux/mapping/30.0.cil"); for f in "$T/system/etc/selinux/mapping/30.0.compat.cil" "$E/system_ext_sepolicy.cil" "$E/mapping/30.0.cil" "$E/mapping/30.0.compat.cil" \
  "$T/system/product/etc/selinux/product_sepolicy.cil" "$T/system/product/etc/selinux/mapping/30.0.cil" "$V/plat_pub_versioned.cil" "$V/vendor_sepolicy.cil"; do [ -s "$f" ] && F+=("$f"); done
compile(){ local out=$1; shift; qemu-aarch64 -L "$T" -E LD_LIBRARY_PATH="$T/system/lib64/bootstrap:$T/system/lib64" "$T/system/bin/secilc" "$@" -m -M true -G -N -c 30 -o "$out" -f /dev/null > "$out.log" 2>&1 || true; [ -s "$out" ]; }
printf '%s\n' "${F[@]}"
compile "$W/good" "${F[@]}" || { tail -20 "$W/good.log"; echo "REJECTED"; exit 1; }
echo '(allow device_hardware_r9s no_such_type (file (read)))' > "$W/broken.cil"
if compile "$W/bad" "${F[@]}" "$W/broken.cil"; then echo "the broken copy was accepted: this check proves nothing"; exit 1; fi
echo "policy compiles ($(stat -c %s "$W/good") bytes); the broken copy is rejected"
