# Trying it, and what a real flash would mean

Only for SM-G990E. Other S21 FE models are different phones. You can lose all data or the phone. Needs an unlocked bootloader and root.

## DSU: the only way we tested
The image and its data live in files inside One UI's /data. With the one-shot flag any restart returns to One UI. As root in One UI:
```bash
cat r9s.img | gsi_tool install --gsi-size $(stat -c %s r9s.img) --userdata-size 8589934592 --wipe --no-reboot
gsi_tool enable -s      # one boot only
reboot
```
`gsi_tool wipe` removes it. Compare the image's sha256 on the phone first. adb asks for permission on the phone's screen; until you allow it, the computer cannot see the test system.

## Real flash: we have never done it
What we know comes from reading and measuring, not from doing it:
- The image fits the start of the logical partition `system`. Nothing else has to be written.
- vbmeta must have flags 3. A stock vbmeta will not boot this image.
- /data uses metadata encryption. After erasing it, this system must set that up by itself on its first boot. DSU never takes that path, so this is the biggest unknown.

Before anything: have the full stock firmware for your exact model at the same or a newer bootloader revision, know how to enter download mode and recovery with the keys,
and copy your EFS. Never relock the bootloader, never write EFS, modem or persist.
The way back is that full firmware in download mode; it erases the phone.
