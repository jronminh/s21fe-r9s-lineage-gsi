#!/bin/bash
# Builds Floss IMS (GPL-2.0) from the pinned commit plus r9s.patch, without Gradle, signed with your platform key. Output: $WORK/PhhIms.apk
# DL: folder with the Kotlin compiler zip and the two coroutines jars named in inputs.sh.   FLOSS_SRC: an existing clone (optional).
set -euo pipefail; H=$(cd "$(dirname "$0")" && pwd); . "$H/../inputs.sh"; . "$H/../env.sh"; : "${DL:?set DL}"
W=$WORK/floss; rm -rf "$W"; mkdir -p "$W"/{src,gen,kt,jv,dex}; make_keys
printf '%s  %s\n' "$KOTLIN_ZIP_SHA256" "$DL/$KOTLIN_ZIP" "$COROUTINES_CORE_SHA256" "$DL/$COROUTINES_CORE" "$COROUTINES_ANDROID_SHA256" "$DL/$COROUTINES_ANDROID" | sha256sum -c --quiet -
[ -x "$WORK/kotlinc/bin/kotlinc" ] || unzip -qo "$DL/$KOTLIN_ZIP" -d "$WORK"
git -C "$W/src" init -q; git -C "$W/src" fetch -q --depth 1 "${FLOSS_SRC:-$FLOSS_REPO}" "$FLOSS_COMMIT"; git -C "$W/src" -c advice.detachedHead=false checkout -q FETCH_HEAD
[ "$(git -C "$W/src" rev-parse HEAD)" = "$FLOSS_COMMIT" ] || die "wrong Floss IMS commit"
git -C "$W/src" apply "$H/r9s.patch"
S=$W/src/app; M=$S/src/main; LIBS=$S/libs/android.jar:$S/libs/ImsMediaFramework.jar; CO=$DL/$COROUTINES_CORE:$DL/$COROUTINES_ANDROID
aapt2 compile --dir "$M/res" -o "$W/res.zip"
aapt2 link -I "$ANDROID_JAR" --manifest "$M/AndroidManifest.xml" --min-sdk-version 33 --target-sdk-version 34 --version-code 1 --version-name 1.0-r9s --java "$W/gen" -o "$W/u.apk" "$W/res.zip"
mapfile -t J < <(find "$M/java" "$W/gen" -name '*.java'); mapfile -t K < <(find "$M/java" -name '*.kt')
JAVA_OPTS="-Xmx4g -Xss8m" "$WORK/kotlinc/bin/kotlinc" -nowarn -jvm-target 1.8 -no-jdk -no-reflect -cp "$LIBS:$ANDROID_JAR:$CO" -d "$W/kt" "${K[@]}" "${J[@]}" > "$W/kotlin.log" 2>&1 || { grep -m30 'error:' "$W/kotlin.log"; die "Kotlin failed, see $W/kotlin.log"; }
javac -nowarn -Xlint:-options -source 8 -target 8 -bootclasspath "$LIBS:$ANDROID_JAR" -cp "$W/kt:$CO" -d "$W/jv" "${J[@]}"
java -Xmx3g -cp "$BUILD_TOOLS/lib/d8.jar" com.android.tools.r8.D8 --min-api 33 --release --lib "$ANDROID_JAR" --classpath "$S/libs/android.jar" --output "$W/dex" \
  $(find "$W/kt" "$W/jv" -name '*.class') "$WORK/kotlinc/lib/kotlin-stdlib.jar" "$DL/$COROUTINES_CORE" "$DL/$COROUTINES_ANDROID" > "$W/d8.log" 2>&1 || { tail -20 "$W/d8.log"; die "d8 failed"; }
python3 -I "$H/../lib/apk.py" add "$W/u.apk" "$W"/dex/classes*.dex
sign "$W/u.apk" "$WORK/PhhIms.apk" 33
[ "$(unzip -p "$WORK/PhhIms.apk" classes.dex | wc -c)" -gt 1000000 ] || die "Floss IMS has no code"
echo "built $WORK/PhhIms.apk"
