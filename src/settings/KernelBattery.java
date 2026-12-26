package com.android.settings.deviceinfo.batteryinfo;

import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;

/** r9s: Samsung's health HAL reports the battery as new and gives no cycle count. The kernel has both, see device-hardware-r9s. */
final class KernelBattery {
    private static int read(String name) {
        try (BufferedReader r = new BufferedReader(new FileReader("/sys/class/power_supply/battery/" + name))) {
            return Integer.parseInt(r.readLine().trim());
        } catch (IOException | RuntimeException e) {
            return -1;
        }
    }

    static int cycles(int fromHal) {
        int n = read("battery_cycle");
        return n > 0 ? n : fromHal;
    }

    static int maximum(int fromHal, int design) {
        int percent = read("fg_asoc");
        return percent > 0 && percent <= 100 && design > 0 ? (int) ((long) design * percent / 100) : fromHal;
    }

    private KernelBattery() {}
}
