# Tools and folders. Sourced by the build scripts; override any of these in the environment.
# WORK must be on a Linux file system with about 15 GB free (not /mnt/c or another Windows drive).
: "${WORK:=$HOME/r9s-gsi-work}"
: "${KEYS:=$WORK/keys}"                       # your own platform key; made on the first run. Keep it: see docs/BUILD.md
: "${BUILD_TOOLS:?set BUILD_TOOLS to Android SDK build-tools 35.0.1}"
: "${ANDROID_JAR:?set ANDROID_JAR to platforms/android-35/android.jar (revision 2)}"
: "${NDK:?set NDK to android-ndk-r27c}"
export PATH="$BUILD_TOOLS:$PATH:/usr/sbin" LD_LIBRARY_PATH="$BUILD_TOOLS/lib64" DEBUGFS_PAGER=cat
SMALI_CP=$(ls /usr/share/java/{baksmali,smali,smali-util,dexlib2,guava,failureaccess,antlr3-runtime,jcommander,stringtemplate}.jar 2>/dev/null | tr '\n' ':' || true)
die(){ echo "ERROR: $*" >&2; exit 1; }
for t in aapt aapt2 zipalign apksigner java javac python3 openssl debugfs e2fsck resize2fs; do command -v $t >/dev/null || die "missing tool: $t"; done
make_keys(){
  [ -s "$KEYS/platform.pk8" ] && return 0
  mkdir -p "$KEYS"; chmod 700 "$KEYS"
  openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 10950 -subj "/CN=r9s local platform" -keyout "$KEYS/platform.pem" -out "$KEYS/platform.x509.pem" 2>/dev/null
  openssl pkcs8 -topk8 -nocrypt -in "$KEYS/platform.pem" -outform DER -out "$KEYS/platform.pk8"; chmod 600 "$KEYS"/*
  echo "new platform key in $KEYS"
}
sign(){ # unsigned.apk signed.apk [min sdk]
  zipalign -f -p 4 "$1" "$1.aligned"
  apksigner sign --key "$KEYS/platform.pk8" --cert "$KEYS/platform.x509.pem" --v1-signing-enabled false --v2-signing-enabled true \
    --v3-signing-enabled true --v4-signing-enabled false --min-sdk-version "${3:-35}" --in "$1.aligned" --out "$2"
}
java_to_dex(){ # OUT_DIR CLASS_DIR [extra d8 arguments]
  local out=$1 cls=$2; shift 2; mkdir -p "$out"
  java -cp "$BUILD_TOOLS/lib/d8.jar" com.android.tools.r8.D8 --min-api 35 --release --lib "$ANDROID_JAR" "$@" --output "$out" $(find "$cls" -name '*.class')
  [ -s "$out/classes.dex" ] || die "no dex in $out"
}
JC="javac -nowarn -Xlint:-options -source 17 -target 17"
