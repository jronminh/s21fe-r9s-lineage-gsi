"""Every text edit of the build. Each one checks that the text it changes is there as often as expected (nearly always once), so a different GSI stops the build."""
import os, sys, xml.dom.minidom
kind, *a = sys.argv[1:]
read = lambda p: open(p, encoding='utf-8', newline='').read()
def write(p, s): open(p, 'w', encoding='utf-8', newline='').write(s)
def once(s, old, new, times=1):
    assert s.count(old) == times, (s.count(old), old)
    return s.replace(old, new)

if kind == 'rw-system':
    # A stray "done" ends the script about 400 lines early. In its place: TrebleDroid's own condition. Without the file "secure" the script then
    # no longer pretends that the bootloader is locked.
    s = read(a[0]); assert 'samsung.software.media.c2-base-policy' not in s
    s = once(s, '    done\n\n    resetprop_phh ro.build.user nobody\n', '\nif [ -f /system/phh/secure ] || [ -f /metadata/phh/secure ];then\n    resetprop_phh ro.build.user nobody\n')
    write(a[1], once(s, '    resetprop_phh ro.adb.secure 1\n', '    resetprop_phh ro.adb.secure 1\nfi\n'))
elif kind == 'prop':
    s = read(a[0]); where = a[2]
    if where == 'system/product/etc': s = once(s, 'ro.com.android.mobiledata=false', 'ro.com.android.mobiledata=true')
    else: s = once(s, 'ro.adb.secure=0\n', 'ro.adb.secure=1\n', 2 if where == 'system' else 1)   # computers must be allowed on the phone
    if where == 'system':
        s = once(s, 'persist.sys.phh.mainkeys=0\n', 'persist.sys.phh.mainkeys=0\n# r9s: expose the ultrawide and tele cameras\npersist.sys.phh.samsung.camera_ids=true\npersist.sys.phh.include_all_cameras=true\n')
        assert 'esco_transport' not in s and 'full_brightness' not in s
        s += ('' if s.endswith('\n') else '\n') + '# r9s: Bluetooth calls, was set by the Treble app\npersist.sys.bt.esco_transport_unit_size=16\n' \
            '# r9s: the panel goes to level 486, see product/etc/displayconfig\npersist.sys.samsung.full_brightness=true\n'
    write(a[1], s)
elif kind == 'apn':   # Viettel's entry for calls; Android adds a default "ims" for other carriers by itself
    s = read(a[0]); i = s.index('v-mms', s.index('Viettel MMS')); e = s.index('/>', i) + 2; assert 'mnc="04"' in s[s.rindex('<apn', 0, i):e]
    s = s[:e] + '\n  <!-- r9s: calls over 4G -->\n  <apn carrier="VIETTEL IMS" mcc="452" mnc="04" apn="ims" type="ims" protocol="IPV4V6" authtype="1" />' + s[e:]
    xml.dom.minidom.parseString(s.encode()); write(a[1], s)
elif kind == 'tele':
    # Four hwbinder threads instead of one, before the radio HAL is opened. With one thread rild waits for it, it waits for the RIL lock, and the
    # main thread holds that lock while waiting for rild. Then our signal poll, once the phone service is up.
    p = a[0] + '/com/android/phone/PhoneApp.smali'; s = read(p)
    s = once(s, '.method public onCreate()V\n    .registers 2\n', '''.method public onCreate()V
    .registers 5

    const-wide/16 v0, 0x4

    const/4 v2, 0x0

    invoke-static {v0, v1, v2}, Landroid/os/HwBinder;->configureRpcThreadpool(JZ)V

    const-string v0, "r9s"

    const-string v1, "phone: 4 hwbinder threads"

    invoke-static {v0, v1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I
''')
    c = '    invoke-virtual {v0}, Lcom/android/phone/PhoneGlobals;->onCreate()V\n'
    write(p, once(s, c, c + '\n    invoke-static {p0}, Lr9s/SignalPoll;->start(Landroid/content/Context;)V\n'))
elif kind == 'settings':   # the two values on the Battery information page come from the kernel
    k = 'Lcom/android/settings/deviceinfo/batteryinfo/KernelBattery;->'; get = 'invoke-virtual {v0, %s, v2}, Landroid/content/Intent;->getIntExtra(Ljava/lang/String;I)I\n\n    move-result v0\n'
    for name, old, add in (('BatteryCycleCount', get % 'v1', '\n    invoke-static {v0}, ' + k + 'cycles(I)I\n\n    move-result v0\n'),
                           ('BatteryMaximumCapacity', get % 'v3', '\n    invoke-static {v1, v0}, ' + k + 'maximum(II)I\n\n    move-result v1\n')):
        p = f'{a[0]}/com/android/settings/deviceinfo/batteryinfo/{name}PreferenceController.smali'; write(p, once(read(p), old, old + add))
else: sys.exit('unknown edit ' + kind)
