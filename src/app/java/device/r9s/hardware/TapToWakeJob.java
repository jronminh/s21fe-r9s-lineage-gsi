package device.r9s.hardware;

import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;
import android.provider.Settings;
import android.util.Log;

/**
 * Passes Android's own "Tap to wake" switch to the touch panel (aot_enable). Samsung's power HAL ignores that switch.
 * The job runs when the setting changes, so no process has to wait for it. Two ids take turns: scheduling the id that is
 * running would cancel it.
 */
public class TapToWakeJob extends JobService {
    private static final String KEY = "double_tap_to_wake"; // Settings.Secure.DOUBLE_TAP_TO_WAKE is hidden

    static void arm(Context c, int id) {
        // Job ids are shared by everything that runs as the system user; without a namespace LineageParts replaced ours.
        c.getSystemService(JobScheduler.class).forNamespace("device.r9s.hardware").schedule(new JobInfo.Builder(id, new ComponentName(c, TapToWakeJob.class))
                .addTriggerContentUri(new JobInfo.TriggerContentUri(Settings.Secure.getUriFor(KEY), 0))
                .setTriggerContentUpdateDelay(0).setTriggerContentMaxDelay(0).build());
    }

    static void apply(Context c) {
        boolean on = Settings.Secure.getInt(c.getContentResolver(), KEY, 0) != 0;
        if (Node.write(Node.TSP + "cmd", on ? "aot_enable,1" : "aot_enable,0"))
            Log.i(Node.TAG, "tap to wake " + on + ": " + Node.read(Node.TSP + "cmd_status"));
    }

    @Override
    public boolean onStartJob(JobParameters p) {
        arm(this, 3 - p.getJobId()); // first, so that a change made meanwhile is not lost
        apply(this);
        return false;
    }

    @Override
    public boolean onStopJob(JobParameters p) {
        return false;
    }
}
