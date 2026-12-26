package device.r9s.hardware;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        if (!Intent.ACTION_LOCKED_BOOT_COMPLETED.equals(i.getAction())) return;
        TapToWakeJob.arm(c, 1);
        TapToWakeJob.apply(c);
    }
}
