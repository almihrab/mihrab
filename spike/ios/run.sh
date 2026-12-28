#!/bin/bash
# يشغل مراحل T376 على المحاكي ويجمع السجل واللقطات، ثم يحكم verdict.py: الخروج بصفر يعني أن كل فحص مطلوب نجح.
set -u; cd "$(dirname "$0")"; OUT=$PWD/out; ID=dev.mihrab.spike; D=${1:?simulator id}
# الجولة تغير لغة المحاكي وتزيل التطبيق، فلا نقبل محاكيًا آخر
xcrun simctl list devices | grep -E "^ *Mihrab-Tests \(" | grep -q "$D" || { echo "run.sh works only in a simulator named Mihrab-Tests"; exit 2; }
rm -rf "$OUT"; mkdir -p "$OUT"
. ./prefs.sh; sim_prefs "$D" en_US en-US || exit 2 # الاختبارات تقرأ أسماء أزرار آبل بالإنجليزية
APP=$(find build/dd/Build/Products -name MihrabSpike.app -maxdepth 3 | head -1)
[ -n "$APP" ] || { echo "no app: build first"; exit 2; }
xcrun simctl uninstall "$D" $ID; xcrun simctl install "$D" "$APP" || exit 2
box() { xcrun simctl get_app_container "$D" $ID data; }
start() { xcrun simctl launch --terminate-running-process "$D" $ID -stage "$@" >/dev/null; }
wait_for() { for _ in $(seq 1 "$2"); do grep -q "$1" "$(box)/Documents/log.txt" 2>/dev/null && return 0; sleep 1; done; echo "TIMEOUT $1"; return 1; }
shot() { xcrun simctl io "$D" screenshot "$OUT/$1.png" >/dev/null 2>&1; }
crashes() { find ~/Library/Logs/DiagnosticReports "$HOME/Library/Developer/CoreSimulator/Devices/$D/data/Library/Logs" -name '*MihrabSpike*' -newer "$APP/Info.plist" 2>/dev/null; }
# مجلد فيه روابط، وبجانبه مجلد يبدأ بالاسم نفسه: ما فيه يجب ألا يقرأ ولا يتغير
prepare() {
  mkdir -p "$1/موارد" "$1-خارج"; printf 'سر' > "$1-خارج/سر.txt"
  ln -sfn "$1-خارج" "$1/رابط-للخارج"; ln -sfn "$1-خارج" "$1/رابط-للحذف"; ln -sfn "$1-خارج/جديد.txt" "$1/رابط-مكسور"
  [ -f "$1/للقراءة.txt" ] || printf 'ثابت' > "$1/للقراءة.txt"; chmod 444 "$1/للقراءة.txt"
  ln -sfn "$1" "$1/موارد/رابط-للمجلد"; ln -sfn "$1-خارج" "$1/موارد/رابط-للخارج"
  [ "$(cat "$1/رابط-للخارج/سر.txt")" = سر ] || echo "FAIL setup: link target missing"
}
outside() { if [ "$(ls -A "$1-خارج")" = سر.txt ] && [ "$(cat "$1-خارج/سر.txt")" = سر ]; then echo "PASS $2: outside untouched"; else echo "FAIL $2: outside changed: $(ls -A "$1-خارج")"; fi; }
disk() { if [ "$(cat "$1/مثال.js")" = "$(printf 'const a = 1;\n// السلام عليكم')" ] && [ "$(cat "$1/مجلد/جديد.txt")" = نص ] && [ "$(cat "$1/للقراءة.txt")" = ثابت ] && ! ls -A "$1" | grep -q mihrab-tmp; then echo "PASS $2: bytes on disk"; else echo "FAIL $2: bytes on disk"; ls -la "$1"; fi; }

start warm; wait_for "\[warm\].*WORKBENCH" 120 || { shot warm; crashes | while read -r f; do cp "$f" "$OUT/"; done; }
for i in 1 2 3 4 5; do start cold$i; wait_for "\[cold$i\].*WORKBENCH" 60; sleep 2; [ $i = 1 ] && shot cold; done
for s in set get; do start $s; wait_for "\[$s\] .*DONE" 60; done
start idle; wait_for "\[idle\] .*DONE" 90; shot idle
P="$(box)/Documents/مشروع"; prepare "$P" | tee -a "$OUT/host.txt"; start files; wait_for "\[files\] .*DONE" 150; sleep 6; shot files
{ outside "$P" files; disk "$P" files; } | tee -a "$OUT/host.txt"
# مجلد خارج حاوية التطبيق، في تخزين تطبيق الملفات
EXT=""
for g in "$HOME/Library/Developer/CoreSimulator/Devices/$D"/data/Containers/Shared/AppGroup/*; do
  [ "$(plutil -extract MCMMetadataIdentifier raw "$g/.com.apple.mobile_container_manager.metadata.plist" 2>/dev/null)" = group.com.apple.FileProvider.LocalStorage ] && EXT="$g/File Provider Storage/مشروع-خارجي"; done
[ -n "$EXT" ] || { echo "FAIL no file provider storage" | tee -a "$OUT/host.txt"; EXT="$OUT/none"; }
prepare "$EXT" | tee -a "$OUT/host.txt"; echo "كتبه الحاسوب" > "$EXT/من-الحاسوب.txt"
xcodebuild test-without-building -project MihrabSpike.xcodeproj -scheme MihrabSpike -destination "id=$D" -derivedDataPath build/dd -only-testing:UITests/PickerTests -resultBundlePath "$OUT/ui.xcresult" > "$OUT/ui.log" 2>&1
U=$?; [ $U = 0 ] && echo "PASS picker: ui test" >> "$OUT/host.txt" || { echo "FAIL picker: ui test exit $U" | tee -a "$OUT/host.txt"; grep "error:" "$OUT/ui.log" | head -5; }
xcrun xcresulttool export attachments --path "$OUT/ui.xcresult" --output-path "$OUT/ui" >/dev/null 2>&1
{ outside "$EXT" picker; disk "$EXT" picker; } | tee -a "$OUT/host.txt"
start again; wait_for "\[again\] .*DONE" 90; shot again
# كتابة عربية بلوحة آبل نفسها، لا بنص يُدخل من البرنامج
touch "$OUT/before"
xcodebuild test-without-building -project MihrabSpike.xcodeproj -scheme MihrabSpike -destination "id=$D" -derivedDataPath build/dd -only-testing:UITests/FolderTests -only-testing:UITests/TypingTests -resultBundlePath "$OUT/typing.xcresult" > "$OUT/typing.log" 2>&1 &&
  echo "PASS typing: ui test" >> "$OUT/host.txt" || { echo "FAIL typing: ui test" | tee -a "$OUT/host.txt"; grep "error:" "$OUT/typing.log" | head -5; }
xcrun xcresulttool export attachments --path "$OUT/typing.xcresult" --output-path "$OUT/typing" >/dev/null 2>&1
# الملف الذي حُفظ من «تنزيل»: محتواه على القرص، لا اسمه في السجل وحده
F=$(find "$HOME/Library/Developer/CoreSimulator/Devices/$D/data/Containers" -type f -name '*مثال*.js' -newer "$OUT/before" 2>/dev/null | head -1)
[ -n "$F" ] && [ "$(cat "$F")" = "$(printf 'const a = 1;\n// السلام عليكم')" ] && echo "PASS links: file on disk" >> "$OUT/host.txt" || echo "FAIL links: file on disk: ${F:-not found}" | tee -a "$OUT/host.txt"
# اسم فيه همزة: هل بقيت بايتاته كما هي؟
python3 - "$HOME/Library/Developer/CoreSimulator/Devices/$D/data/Containers" "$OUT/before" >> "$OUT/host.txt" <<'P'
import os, sys, unicodedata as u
t = os.stat(sys.argv[2]).st_mtime; got = [f for d, _, fs in os.walk(sys.argv[1]) for f in fs if f.endswith(".md") and "اقرأني" in u.normalize("NFC", f) and os.stat(os.path.join(d, f)).st_mtime > t]
whole = [f for f in got if u.normalize("NFC", f) == f]
print("PASS links: name on disk" if got and whole == got else f"FAIL links: name on disk: {[ascii(f) for f in got] or 'not found'}")
P
# الرفض نصنعه هنا في كل جولة: رسالة، ونافذة خلفها، وأمر فتح مجلد لا يعلق. والمرحلة التالية تفتح المجلد كأن المستخدم أعاد فتح التطبيق
start refused -refuse YES; wait_for "\[refused\] .*DONE" 90; sleep 2; shot refused
# حفظ أطول مما يسمح به النظام في الخلفية: التطبيق ينهي مهمته بنفسه، ولا يُغلق، ويكمل الحفظ حين يعود
start stall -stall YES; wait_for "\[stall\] .*stall: saving" 90; sleep 2; xcrun simctl launch "$D" com.apple.Preferences >/dev/null; wait_for "\[stall\] .*background time over: write" 90; sleep 30
xcrun simctl launch "$D" $ID >/dev/null; wait_for "\[stall\] .*DONE" 150; shot stall
# النظام قد يغلق التطبيق في أي وقت وهو في الخلفية. نغلقه نحن وسط حفظ: لا يضيع القديم ولا التعديل
printf 'قديم' > "$EXT/قطع.txt"; start cut -stall YES; wait_for "\[cut\] .*stall: saving" 90; sleep 4; xcrun simctl launch "$D" com.apple.Preferences >/dev/null; wait_for "\[cut\] .*state saved" 30; sleep 1; xcrun simctl terminate "$D" $ID
S=$(find "$EXT" -maxdepth 1 -name '.mihrab-tmp-*' | head -1); [ -n "$S" ] && [ "$(cat "$S")" = "جديد قديم" ] && echo "PASS cut: closed before the new file took its place" >> "$OUT/host.txt" || echo "FAIL cut: closed before the new file took its place: ${S:-no side file}" | tee -a "$OUT/host.txt"
[ "$(cat "$EXT/قطع.txt")" = قديم ] && echo "PASS cut: old file whole" >> "$OUT/host.txt" || echo "FAIL cut: old file whole: $(cat "$EXT/قطع.txt")" | tee -a "$OUT/host.txt"
start cut2; wait_for "\[cut2\] .*DONE" 90; shot cut2
start store; wait_for "\[store\] .*DONE" 60; shot store
# المجلد المحفوظ حُذف من خارج التطبيق: رسالة، لا نافذة فارغة
rm -rf "$EXT"; start gone; wait_for "\[gone\] .*folder alert shown" 60; wait_for "\[gone\] .*WORKBENCH" 60; sleep 3; shot gone
[ -z "$(crashes)" ] && echo "PASS app: no crash" >> "$OUT/host.txt" || { echo "FAIL app: crashed" >> "$OUT/host.txt"; crashes | while read -r f; do cp "$f" "$OUT/"; done; }
cp "$(box)/Documents/log.txt" "$OUT/log.txt"; python3 verdict.py "$OUT/log.txt" "$OUT/host.txt"
