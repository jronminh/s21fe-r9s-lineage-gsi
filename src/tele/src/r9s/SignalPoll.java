package r9s;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.util.Log;
import com.android.internal.telephony.Phone;
import com.android.internal.telephony.PhoneFactory;
import com.android.internal.telephony.SignalStrengthController;

/**
 * This modem service sends LineageOS no signal updates; Android asks once when the radio comes up and then shows that answer for ever.
 * So ask again every 15 s, only while the screen is on, and twice in a row when it comes on: the first answer can be empty.
 */
public final class SignalPoll extends BroadcastReceiver implements Runnable {
    private static final int EVENT_POLL_SIGNAL_STRENGTH_DONE = 9;
    private static final long EVERY = 15_000, AGAIN = 1_500;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final PowerManager power;

    private SignalPoll(Context c) { power = c.getSystemService(PowerManager.class); }

    public static void start(Context c) {
        try {
            SignalPoll p = new SignalPoll(c);
            IntentFilter f = new IntentFilter(Intent.ACTION_SCREEN_ON);
            c.registerReceiver(p, f);
            p.handler.postDelayed(p, EVERY);
            Log.i("r9s", "signal poll ready");
        } catch (RuntimeException e) { Log.e("r9s", "signal poll", e); }
    }

    @Override public void onReceive(Context c, Intent i) {
        ask();
        handler.removeCallbacks(this);
        handler.postDelayed(this, AGAIN);
    }

    @Override public void run() {
        if (!power.isInteractive()) return;   // the screen-on message starts it again
        ask();
        handler.postDelayed(this, EVERY);
    }

    private void ask() {
        try {
            for (Phone p : PhoneFactory.getPhones()) {
                SignalStrengthController s = p.getSignalStrengthController();
                if (s != null && p.mCi != null && p.mCi.getRadioState() == 1) p.mCi.getSignalStrength(s.obtainMessage(EVENT_POLL_SIGNAL_STRENGTH_DONE));
            }
        } catch (RuntimeException e) { Log.e("r9s", "signal poll", e); }
    }
}
