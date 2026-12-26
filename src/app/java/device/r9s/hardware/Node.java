package device.r9s.hardware;

import android.util.Log;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

/** One-line kernel files. */
final class Node {
    static final String TAG = "device-hardware";
    static final String TSP = "/sys/class/sec/tsp/";

    static boolean write(String path, String value) {
        try (FileOutputStream o = new FileOutputStream(path)) {
            o.write(value.getBytes(StandardCharsets.US_ASCII));
            return true;
        } catch (IOException e) {
            Log.e(TAG, "write " + path + ": " + e.getMessage());
            return false;
        }
    }

    static String read(String path) {
        byte[] b = new byte[64];
        try (FileInputStream i = new FileInputStream(path)) {
            int n = i.read(b);
            return n <= 0 ? "" : new String(b, 0, n, StandardCharsets.US_ASCII).trim();
        } catch (IOException e) {
            Log.e(TAG, "read " + path + ": " + e.getMessage());
            return null;
        }
    }

    private Node() {}
}
