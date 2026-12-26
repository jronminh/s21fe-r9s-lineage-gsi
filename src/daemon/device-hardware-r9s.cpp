// device-hardware-r9s: small bridge between LineageOS settings and Samsung kernel nodes on SM-G990E (r9s).
//   vendor.lineage.health.IChargingControl/default   -> battery/batt_full_capacity   (charge limit)
//   vendor.lineage.livedisplay.IDisplayModes/default -> mdnie/mode                   (panel colour mode)
//   vendor.lineage.touch.IGloveMode/default          -> sec/tsp/cmd                  (touch works with gloves)
//   vendor.lineage.powershare.IPowerShare/default     -> battery/wc_tx_en             (charge another device from the back)
//   battery age: One UI's cycle count from /efs (read only), counted on in our own file -> battery/battery_cycle. The kernel then uses a lower full voltage
//   (measured: 4.42 V without it, 4.36 V with 865 cycles) and lower currents for an old battery.
//   heat: slower charging while the screen is on and the phone is warm -> battery/siop_level. Dimming is not here: Android does it
//   from product/etc/displayconfig.
// Written by hand against libbinder_ndk: transaction numbers and parcel layout follow the interfaces in the LineageOS 22.2 image
// (IChargingControl V2, IDisplayModes V1). No Samsung code. Node behaviour was measured on the phone.
#include <android/binder_ibinder.h>
#include <android/binder_parcel.h>
#include <android/binder_status.h>
#include <android/log.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <mutex>
#include <string>
#include <thread>

extern "C" {  // in the platform's libbinder_ndk.so, not in the NDK headers
binder_exception_t AServiceManager_addService(AIBinder* binder, const char* instance);
void AIBinder_markVintfStability(AIBinder* binder);
AIBinder* AServiceManager_checkService(const char* instance);
bool ABinderProcess_setThreadPoolMaxThreadCount(uint32_t n);
void ABinderProcess_startThreadPool(void);
void ABinderProcess_joinThreadPool(void);
}

#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "device-hardware", __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, "device-hardware", __VA_ARGS__)

static const char kCap[] = "/sys/class/power_supply/battery/batt_full_capacity";
static const char kMode[] = "/sys/class/mdnie/mdnie/mode";
static const char kSaved[] = "/data/misc/device-hardware-r9s/display_mode";
static std::mutex gLock;

static bool writeFile(const char* path, const std::string& v, int flags = 0) {
    int fd = open(path, O_WRONLY | O_CLOEXEC | flags, 0600);
    if (fd < 0) { LOGE("open %s: %s", path, strerror(errno)); return false; }
    bool ok = write(fd, v.c_str(), v.size()) == (ssize_t)v.size();
    if (!ok) LOGE("write %s to %s: %s", v.c_str(), path, strerror(errno));
    close(fd);
    return ok;
}
static bool readInt(const char* path, int* out) {
    char b[32]; int fd = open(path, O_RDONLY | O_CLOEXEC); if (fd < 0) return false;
    ssize_t n = read(fd, b, sizeof b - 1); close(fd); if (n <= 0) return false;
    b[n] = 0; char* e; long v = strtol(b, &e, 10); if (e == b) return false; *out = (int)v; return true;
}

// ---- parcel helpers -------------------------------------------------------------------------------------------------
#define TRY(x) do { binder_status_t s_ = (x); if (s_ != STATUS_OK) return s_; } while (0)
static binder_status_t reply(AParcel* out, binder_exception_t ex) {
    AStatus* s = ex == EX_NONE ? AStatus_newOk() : AStatus_fromExceptionCode(ex);
    binder_status_t r = AParcel_writeStatusHeader(out, s); AStatus_delete(s); return r;
}
struct Sized {  // AIDL parcelable: int32 size, then the fields
    AParcel* p; int32_t at;
    explicit Sized(AParcel* o) : p(o), at(AParcel_getDataPosition(o)) { AParcel_writeInt32(p, 0); }
    binder_status_t end() {
        int32_t e = AParcel_getDataPosition(p); TRY(AParcel_setDataPosition(p, at)); TRY(AParcel_writeInt32(p, e - at));
        return AParcel_setDataPosition(p, e);
    }
};
static binder_status_t meta(uint32_t code, AParcel* out, int version, const char* hash) {
    TRY(reply(out, EX_NONE));
    return code == 16777215 ? AParcel_writeInt32(out, version) : AParcel_writeString(out, hash, (int32_t)strlen(hash));
}

// ---- charging -------------------------------------------------------------------------------------------------------
static int gMax = 100, gMin = 0;  // what Lineage last asked for
static bool setLimit(int max, int min) {
    std::string v = max >= 100 ? "100" : std::to_string(max) + " OPTION";
    if (!writeFile(kCap, v)) return false;
    gMax = max; gMin = min; LOGI("charge limit %d (min %d)", max, min); return true;
}
static binder_status_t onCharging(AIBinder*, transaction_code_t code, const AParcel* in, AParcel* out) {
    std::lock_guard<std::mutex> l(gLock);
    switch (code) {
        case 4: TRY(reply(out, EX_NONE)); return AParcel_writeInt32(out, 8);  // getSupportedMode: LIMIT only
        case 6: {                                                            // getChargingLimit
            TRY(reply(out, EX_NONE)); TRY(AParcel_writeInt32(out, 1));
            Sized s(out); TRY(AParcel_writeInt32(out, gMax)); TRY(AParcel_writeInt32(out, gMin)); return s.end();
        }
        case 7: {                                                            // setChargingLimit
            int32_t some, start, size, max = 0, min = 0; TRY(AParcel_readInt32(in, &some));
            if (!some) return reply(out, EX_NULL_POINTER);
            start = AParcel_getDataPosition(in); TRY(AParcel_readInt32(in, &size));
            if (size < 12) return reply(out, EX_BAD_PARCELABLE);
            TRY(AParcel_readInt32(in, &max)); TRY(AParcel_readInt32(in, &min)); TRY(AParcel_setDataPosition(in, start + size));
            if (max < 50 || max > 100 || min < 0 || min > max) return reply(out, EX_ILLEGAL_ARGUMENT);
            return reply(out, setLimit(max, min) ? EX_NONE : EX_ILLEGAL_STATE);
        }
        case 1: case 2: case 3: case 5: return reply(out, EX_UNSUPPORTED_OPERATION);  // toggle and deadline modes
        case 16777214: case 16777215: return meta(code, out, 2, "745393651c0a97dde18e89afa9d77409b4896bc2");
    }
    return STATUS_UNKNOWN_TRANSACTION;
}

// ---- colour modes ---------------------------------------------------------------------------------------------------
struct Mode { int id; const char* name; };
static const Mode kModes[] = {{4, "Vivid"}, {3, "Natural"}};  // One UI's two choices; the panel also accepts 0, 1, 2
static const Mode* find(int id) { for (auto& m : kModes) if (m.id == id) return &m; return nullptr; }
static int savedMode() { int v; return readInt(kSaved, &v) && find(v) ? v : kModes[0].id; }
static binder_status_t putMode(AParcel* out, const Mode* m) {
    TRY(AParcel_writeInt32(out, 1)); Sized s(out); TRY(AParcel_writeInt32(out, m->id));
    TRY(AParcel_writeString(out, m->name, (int32_t)strlen(m->name))); return s.end();
}
static binder_status_t onModes(AIBinder*, transaction_code_t code, const AParcel* in, AParcel* out) {
    std::lock_guard<std::mutex> l(gLock);
    switch (code) {
        case 1: TRY(reply(out, EX_NONE)); TRY(AParcel_writeInt32(out, (int32_t)(sizeof kModes / sizeof *kModes)));
                for (auto& m : kModes) TRY(putMode(out, &m)); return STATUS_OK;
        case 2: { int v; const Mode* m = readInt(kMode, &v) ? find(v) : nullptr;
                  TRY(reply(out, EX_NONE)); return putMode(out, m ? m : find(savedMode())); }
        case 3: TRY(reply(out, EX_NONE)); return putMode(out, find(savedMode()));
        case 4: { int32_t id; bool def; TRY(AParcel_readInt32(in, &id)); TRY(AParcel_readBool(in, &def));
                  if (!find(id)) return reply(out, EX_ILLEGAL_ARGUMENT);
                  if (!writeFile(kMode, std::to_string(id))) return reply(out, EX_ILLEGAL_STATE);
                  if (def) writeFile(kSaved, std::to_string(id), O_CREAT | O_TRUNC);
                  LOGI("display mode %d%s", id, def ? ", saved" : ""); return reply(out, EX_NONE); }
        case 16777214: case 16777215: return meta(code, out, 1, "1cf17f6e8d1bc4b3fe962ea0144d00e414201811");
    }
    return STATUS_UNKNOWN_TRANSACTION;
}

// ---- glove mode -----------------------------------------------------------------------------------------------------
static const char kTsp[] = "/sys/class/sec/tsp/cmd";
static const char kTspStatus[] = "/sys/class/sec/tsp/cmd_status";
static const char kGlove[] = "/data/misc/device-hardware-r9s/glove_mode";
static bool gGlove = false;
static bool setGlove(bool on) {  // the panel answers in a second file: OK, FAIL, NG, NOT_APPLICABLE
    if (!writeFile(kTsp, on ? "glove_mode,1" : "glove_mode,0")) return false;
    char b[32] = {}; int fd = open(kTspStatus, O_RDONLY | O_CLOEXEC); if (fd < 0) return false;
    ssize_t n = read(fd, b, sizeof b - 1); close(fd);
    if (n < 2 || strncmp(b, "OK", 2)) { LOGE("glove mode %d refused: %s", on, b); return false; }
    gGlove = on; LOGI("glove mode %d", on); return true;
}
static binder_status_t onGlove(AIBinder*, transaction_code_t code, const AParcel* in, AParcel* out) {
    std::lock_guard<std::mutex> l(gLock);
    switch (code) {
        case 1: TRY(reply(out, EX_NONE)); return AParcel_writeBool(out, gGlove);
        case 2: { bool on; TRY(AParcel_readBool(in, &on)); if (!setGlove(on)) return reply(out, EX_ILLEGAL_STATE);
                  writeFile(kGlove, on ? "1" : "0", O_CREAT | O_TRUNC); return reply(out, EX_NONE); }
        case 16777214: case 16777215: return meta(code, out, 1, "b868107791478ef97bb468839375758fbc460e51");
    }
    return STATUS_UNKNOWN_TRANSACTION;
}

// ---- power share ----------------------------------------------------------------------------------------------------
static const char kTx[] = "/sys/class/power_supply/battery/wc_tx_en";
static const char kTxStop[] = "/sys/class/power_supply/battery/wc_tx_stop_capacity";
static binder_status_t onShare(AIBinder*, transaction_code_t code, const AParcel* in, AParcel* out) {
    std::lock_guard<std::mutex> l(gLock);
    int v = 0;
    switch (code) {
        case 1: TRY(reply(out, EX_NONE)); return AParcel_writeInt32(out, readInt(kTxStop, &v) ? v : 30);  // getMinBattery
        case 2: TRY(reply(out, EX_NONE)); return AParcel_writeBool(out, readInt(kTx, &v) && v == 1);      // isEnabled
        case 3: { bool on; TRY(AParcel_readBool(in, &on));                                               // setEnabled
                  // The kernel accepts the write but stays at 0 while a cable charges the phone.
                  bool ok = writeFile(kTx, on ? "1" : "0") && readInt(kTx, &v) && (v == 1) == on;
                  LOGI("power share %d%s", on, ok ? "" : ", refused"); return reply(out, ok ? EX_NONE : EX_ILLEGAL_STATE); }
        case 16777214: case 16777215: return meta(code, out, 1, "");
    }
    return STATUS_UNKNOWN_TRANSACTION;
}

// ---- battery age ----------------------------------------------------------------------------------------------------
// One UI's rule (BattInfoManager.processDischargingLevel): every 1 % the level falls adds 1; 100 make a cycle. EFS is only read: it is the
// starting point, and whichever count is higher wins. Ours is lost when /data is erased.
static const char kUsage[] = "/data/misc/device-hardware-r9s/battery_usage";
static int gUsage = 0;  // hundredths of a cycle
static void tellCycles() {
    int cycles = gUsage / 100;
    if (writeFile("/sys/class/power_supply/battery/battery_cycle", std::to_string(cycles))) LOGI("battery cycles %d", cycles);
}
static void batteryAge() {
    int stored = 0, own = 0;  // One UI adds 1000000 to its count when its old "protect battery" switch is on
    if (readInt("/efs/FactoryApp/batt_discharge_level", &stored) && stored > 0) gUsage = stored % 1000000;
    if (readInt(kUsage, &own) && own > gUsage && own < 1000000) gUsage = own;
    if (gUsage <= 0) { LOGE("no stored cycle count"); return; }
    tellCycles();
}
static void countUsage() {
    static int last = -1; int now;
    if (gUsage <= 0 || !readInt("/sys/class/power_supply/battery/capacity", &now) || now < 0 || now > 100) return;
    if (last > 0 && now < last) {
        int before = gUsage / 100; gUsage += last - now;
        char b[16]; snprintf(b, sizeof b, "%09d\n", gUsage);  // always the same length and never truncated first, so a power cut cannot leave it empty
        writeFile(kUsage, b, O_CREAT);
        if (gUsage / 100 != before) tellCycles();
    }
    last = now;
}

static void* onCreate(void* a) { return a; }
static void onDestroy(void*) {}
static bool add(const char* desc, AIBinder_Class_onTransact fn) {
    AIBinder_Class* c = AIBinder_Class_define(desc, onCreate, onDestroy, fn);
    AIBinder* b = AIBinder_new(c, nullptr); AIBinder_markVintfStability(b);
    std::string name = std::string(desc) + "/default";
    binder_exception_t e = AServiceManager_addService(b, name.c_str());
    if (e == EX_NONE) LOGI("registered %s", name.c_str()); else LOGE("cannot register %s: %d", name.c_str(), e);
    return e == EX_NONE;
}

// ---- heat -----------------------------------------------------------------------------------------------------------
// One UI's rule for this model (siop_r9s_exynos2100.xml, component CHG+DISPLAY): 70 % charging from 37.0 C skin temperature,
// back to full below 35.0 C, only while charging with the screen on.
static const char kSiop[] = "/sys/class/power_supply/battery/siop_level";
static const char kStatus[] = "/sys/class/power_supply/battery/status";
static const char kLight[] = "/sys/class/backlight/panel/brightness";
static const float kWarm = 37.0f, kCool = 35.0f;

static binder_status_t noCalls(AIBinder*, transaction_code_t, const AParcel*, AParcel*) { return STATUS_UNKNOWN_TRANSACTION; }
static bool keepString(void* d, int32_t len, char** buf) {
    auto* v = static_cast<std::string*>(d); v->resize(len > 0 ? len : 0); *buf = len > 0 ? &(*v)[0] : nullptr; return true;
}
// Skin temperature from Android's thermal service, which gets it from Samsung's thermal HAL.
static bool skin(float* out) {
    static AIBinder_Class* c = AIBinder_Class_define("android.os.IThermalService", onCreate, onDestroy, noCalls);
    static AIBinder* b = nullptr;
    if (b && !AIBinder_isAlive(b)) { AIBinder_decStrong(b); b = nullptr; }
    if (!b) { b = AServiceManager_checkService("thermalservice"); if (!b) return false;
              if (!AIBinder_associateClass(b, c)) { AIBinder_decStrong(b); b = nullptr; return false; } }
    AParcel *in = nullptr, *re = nullptr; bool ok = false;
    if (AIBinder_prepareTransaction(b, &in) != STATUS_OK) return false;
    AParcel_writeInt32(in, 3);  // SKIN
    if (AIBinder_transact(b, 5 /* getCurrentTemperaturesWithType */, &in, &re, 0) == STATUS_OK) {
        AStatus* st = nullptr; int32_t n = 0, some, type, level; float v; std::string name;
        if (AParcel_readStatusHeader(re, &st) == STATUS_OK && AStatus_isOk(st) && AParcel_readInt32(re, &n) == STATUS_OK)
            for (; n > 0 && !ok; n--) {
                if (AParcel_readInt32(re, &some) != STATUS_OK || !some || AParcel_readFloat(re, &v) != STATUS_OK ||
                    AParcel_readInt32(re, &type) != STATUS_OK || AParcel_readString(re, &name, keepString) != STATUS_OK ||
                    AParcel_readInt32(re, &level) != STATUS_OK) break;
                if (type == 3 && v > 0 && v < 120) { *out = v; ok = true; }
            }
        if (st) AStatus_delete(st);
    }
    if (re) AParcel_delete(re);
    return ok;
}
static bool charging() {
    char b[16] = {}; int fd = open(kStatus, O_RDONLY | O_CLOEXEC); if (fd < 0) return false;
    ssize_t n = read(fd, b, sizeof b - 1); close(fd); return n > 7 && !strncmp(b, "Charging", 8);
}
static void heatLoop() {
    bool slow = false, told = false;
    writeFile(kSiop, "100");
    for (;; sleep(15)) {  // the sleep stops counting while the phone is suspended, so this never wakes it
        countUsage();
        int light = 0; float t = 0; bool want = slow;
        if (!readInt(kLight, &light) || light <= 0 || !charging()) want = false;
        else if (skin(&t)) { told = false; if (t >= kWarm) want = true; else if (t < kCool) want = false; }
        else { want = false; if (!told) LOGE("no skin temperature"); told = true; }  // no reading: leave charging to the kernel's own limits
        if (want != slow && writeFile(kSiop, want ? "70" : "100")) { slow = want; LOGI("charging %s, skin %.1f, light %d", want ? "70 %" : "full", t, light); }
    }
}

// Lineage waits without a limit for a service that the manifest declares, so all are always registered: a missing node
// must give a failing setting, not a phone that hangs at boot.
static bool ready(const char* path) {
    for (int i = 0; i < 50; i++) { if (access(path, W_OK) == 0) return true; usleep(100000); }
    LOGE("%s not writable after 5 s: %s", path, strerror(errno)); return false;
}

int main() {
    ABinderProcess_setThreadPoolMaxThreadCount(1);
    int v;
    if (ready(kMode)) writeFile(kMode, std::to_string(savedMode()));
    if (ready(kCap) && readInt(kCap, &v) && v >= 50 && v < 100) gMax = v;
    if (readInt(kGlove, &v) && v == 1 && ready(kTsp)) setGlove(true);
    if (!add("vendor.lineage.livedisplay.IDisplayModes", onModes)) return 1;
    if (!add("vendor.lineage.touch.IGloveMode", onGlove)) return 1;
    if (!add("vendor.lineage.powershare.IPowerShare", onShare)) return 1;
    if (!add("vendor.lineage.health.IChargingControl", onCharging)) return 1;
    batteryAge();
    ABinderProcess_startThreadPool();
    std::thread(heatLoop).detach();
    ABinderProcess_joinThreadPool(); return 1;
}
