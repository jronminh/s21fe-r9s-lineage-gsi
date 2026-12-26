package device.r9s.hardware;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import java.util.ArrayList;

/**
 * A switch on the system's Battery page that charges another device from the back.
 * Settings asks for it itself (action IA_SETTINGS); the names below are its protocol. Only callers that may write secure
 * settings get in, see the manifest.
 */
public class BatteryEntries extends ContentProvider {
    private static final String S = "com.android.settings.";
    private static final String B = "/sys/class/power_supply/battery/";
    private static final String SHARE = "power_share";

    private Bundle entry(String key, int title, int order) {
        Uri base = new Uri.Builder().scheme("content").authority(getContext().getPackageName() + ".battery").build();
        Bundle b = new Bundle();
        b.putString(S + "category", "com.android.settings.category.ia.battery");
        b.putString(S + "keyhint", key);
        b.putString(S + "title", getContext().getString(title));
        b.putInt(S + "order", order);
        b.putString(S + "summary_uri", base.buildUpon().appendPath("getDynamicSummary").appendPath(key).toString());
        b.putString(S + "switch_uri", base.toString()); // no path: Settings adds isChecked or onCheckedChanged
        return b;
    }

    private static int number(String path) {
        try {
            return Integer.parseInt(Node.read(path));
        } catch (NumberFormatException e) { // also for null
            return -1;
        }
    }

    @Override
    public Bundle call(String method, String uri, Bundle extras) {
        Bundle r = new Bundle();
        switch (method) {
            case "getEntryData":
                Bundle share = entry(SHARE, R.string.power_share, 101);
                if (extras != null && extras.containsKey(S + "keyhint")) return share;
                ArrayList<Bundle> all = new ArrayList<>();
                all.add(share);
                r.putParcelableArrayList("entry_data", all);
                return r;
            case "getDynamicSummary":
                r.putString(S + "summary", getContext().getString(R.string.power_share_summary, Math.max(number(B + "wc_tx_stop_capacity"), 0)));
                return r;
            case "isChecked":
                r.putBoolean("checked_state", number(B + "wc_tx_en") == 1);
                return r;
            case "onCheckedChanged":
                boolean on = extras != null && extras.getBoolean("checked_state");
                Node.write(B + "wc_tx_en", on ? "1" : "0");
                boolean refused = (number(B + "wc_tx_en") == 1) != on; // the kernel says no while a cable charges the phone
                r.putBoolean("set_checked_error", refused);
                if (refused) r.putString("set_checked_error_message", getContext().getString(R.string.unplug));
                return r;
            default:
                return null;
        }
    }

    @Override public boolean onCreate() { return true; }
    @Override public Cursor query(Uri u, String[] p, String s, String[] a, String o) { throw new UnsupportedOperationException(); }
    @Override public String getType(Uri u) { return null; }
    @Override public Uri insert(Uri u, ContentValues v) { throw new UnsupportedOperationException(); }
    @Override public int delete(Uri u, String s, String[] a) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri u, ContentValues v, String s, String[] a) { throw new UnsupportedOperationException(); }
}
