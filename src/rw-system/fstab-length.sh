
# The stock fstab gives /data "length=-20480". vold in this GSI passes it on as a
# size, make_f2fs rejects it ("invalid option -- 5"), and /data never gets formatted.
# Overlay a copy without that flag before init runs mount_all --late. /vendor is not written.
f=/vendor/etc/fstab.exynos2100
if grep -q ',length=-[0-9]*' "$f" 2>/dev/null; then
    cp "$f" /mnt/phh/fstab.exynos2100
    sed -i 's/,length=-[0-9]*//' /mnt/phh/fstab.exynos2100
    chmod 644 /mnt/phh/fstab.exynos2100
    chcon u:object_r:vendor_configs_file:s0 /mnt/phh/fstab.exynos2100
    mount -o bind /mnt/phh/fstab.exynos2100 "$f"
    grep -q ',length=-' "$f" && r=FAILED || r=ok
    echo "r9s: fstab length overlay $r" > /dev/kmsg
fi
