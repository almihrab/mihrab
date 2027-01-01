#!/usr/bin/env bash
# يُقلع محاكيَ أندرويد على عدّاء لينكس، ويشغّل smoke.mjs عليه، ثمّ يُطفئه [T393].
#   bash tests/android/emulator.sh <ملفّ.apk> <مجلّد الخرج>
# يلزم: ‏ANDROID_HOME فيه cmdline-tools، وإذنُ ‎/dev/kvm‎ (يفتحه هنا بـsudo إن لم يكن). ومحلّيًّا يكفي smoke.mjs مع أيّ محاكٍ قائم.
set -euo pipefail
APK="$1" OUT="$2"
IMAGE="system-images;android-36;google_apis;x86_64"
SDK="${ANDROID_HOME:?لا ANDROID_HOME}"
export PATH="$SDK/cmdline-tools/latest/bin:$SDK/platform-tools:$SDK/emulator:$PATH"
export ANDROID_AVD_HOME="${RUNNER_TEMP:-/tmp}/avd" ANDROID_SERIAL=emulator-5554
mkdir -p "$OUT" "$ANDROID_AVD_HOME"

[[ -w /dev/kvm ]] || sudo chmod 666 /dev/kvm   # بلا KVM يُقلع المحاكي ببطءٍ شديد
# ‏`yes` ينتهي بـSIGPIPE حين يكتفي sdkmanager، فلا يُحسب فشلًا.
{ yes || true; } | sdkmanager --install emulator platform-tools "$IMAGE" > "$OUT/sdkmanager.log"
# هاتفٌ عرضُه 411: كما في مِجَسّ الهاتف [T392].
echo no | avdmanager create avd -n mihrab -k "$IMAGE" -d pixel_7 --force > /dev/null

emulator -avd mihrab -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect -memory 4096 > "$OUT/emulator.log" 2>&1 &
PID=$!
finish() {
  adb logcat -d > "$OUT/logcat.txt" 2>/dev/null || true
  adb emu kill > /dev/null 2>&1 || true
  wait "$PID" 2>/dev/null || true
}
trap finish EXIT

for ((i = 0; ; i++)); do
  [[ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" == 1 ]] && break
  kill -0 "$PID" 2>/dev/null || { echo "❌ خرج المحاكي:"; tail -20 "$OUT/emulator.log"; exit 2; }
  (( i < 120 )) || { echo "❌ لم يُقلع المحاكي في عشر دقائق"; exit 2; }
  sleep 5
done
echo "▶ أقلع المحاكي بعد $SECONDS ث"
# الرجوعُ بالإيماءة: سحبةُ صفّ المفاتيح من طرف الشاشة لا تُقاس بغيره [T1172].
adb shell cmd overlay enable-exclusive --category com.android.internal.systemui.navbar.gestural
# بلا شبكة: التطبيقُ يعمل من نفسه. والمحاكي وحدَه: لا يُقطع عن هاتفٍ ما هو فيه.
adb shell cmd connectivity airplane-mode enable
for ((i = 0; ; i++)); do
  [[ "$(adb shell dumpsys connectivity | tr -d '\r')" == *"Active default network: none"* ]] && break
  (( i < 30 )) || { echo "❌ لم تنقطع الشبكة"; exit 2; }
  sleep 1
done
# لمحاكي أندرويد لوحةُ مفاتيح موصولةٌ أو لا بحسب صورته، ولوحةُ الشاشة تُقاس في الحالين [T394].
adb shell settings put secure show_ime_with_hard_keyboard 1
# مرّتين: الثانيةُ تثبيتٌ فوق سابقه، وفيها يُقاس بقاءُ المشاريع.
for run in 1 2; do
  node "$(dirname "$0")/smoke.mjs" --apk "$APK" --serial "$ANDROID_SERIAL" --shot "$OUT/phone-$run.png" $([[ $run == 1 ]] || echo --again)
done
