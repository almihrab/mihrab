#!/bin/bash
# يشغل مراحل T376 على المحاكي ويجمع السجل واللقطات.
set -u; cd "$(dirname "$0")"; OUT=$PWD/out; mkdir -p "$OUT"; ID=dev.mihrab.spike; D=$1
APP=$(find build/dd/Build/Products -name MihrabSpike.app -maxdepth 3 | head -1)
xcrun simctl install "$D" "$APP"
box() { xcrun simctl get_app_container "$D" $ID data; }
start() { xcrun simctl launch --terminate-running-process "$D" $ID -stage "$1" >/dev/null; }
wait_for() { for _ in $(seq 1 "$2"); do grep -q "$1" "$(box)/Documents/log.txt" 2>/dev/null && return 0; sleep 1; done; echo "TIMEOUT $1"; return 1; }
shot() { xcrun simctl io "$D" screenshot "$OUT/$1.png" >/dev/null 2>&1; }
crashes() { find ~/Library/Logs/DiagnosticReports "$HOME/Library/Developer/CoreSimulator/Devices/$D/data/Library/Logs" -name '*MihrabSpike*' -newer "$APP/Info.plist" 2>/dev/null; }
report() { crashes | while read -r f; do cp "$f" "$OUT/"; echo "crash: $f"; grep -E '"(exception|termination|asi|procLaunch|captureTime)"|"indicator"' "$f" | cut -c1-400 | head -8; done; }
# أول إطلاق بعد التثبيت: يُسجل الفشل ولا يُخفى، ثم يعاد
for n in 1 2 3; do T0=$(date +%s); start warm$n; wait_for "\[warm$n\].*WORKBENCH" 90 && { echo "first launch ok on attempt $n after $(( $(date +%s) - T0 )) s"; break; }; echo "first launch FAILED attempt $n after $(( $(date +%s) - T0 )) s"; shot warm$n; done; sleep 5; report
for i in 1 2 3 4 5; do start cold$i; wait_for "\[cold$i\].*WORKBENCH" 60 || { [ $i = 1 ] && { shot cold; cp "$(box)/Documents/log.txt" "$OUT/"; cat "$OUT/log.txt"; exit 1; }; }; sleep 2; [ $i = 1 ] && shot cold; done
for s in set get; do start $s; wait_for "\[$s\] .*DONE" 60; done
start idle; wait_for "\[idle\] .*DONE" 90; shot idle
links() { mkdir -p "$1/موارد"; ln -sfn "$(box)/Documents" "$1/رابط-للخارج"; ln -sfn "$1" "$1/موارد/رابط-للمجلد"; ln -sfn "$(box)/Documents" "$1/موارد/رابط-للخارج"; ls -la "$1" "$1/موارد"; }
links "$(box)/Documents/مشروع"; start files
wait_for "\[files\] .*DONE" 140; shot files
P="$(box)/Documents/مشروع"; { echo "## container folder"; ls -la "$P" "$P/مجلد"; cat "$P/مثال.js"; } > "$OUT/disk-files.txt" 2>&1
# مجلد خارج حاوية التطبيق، في تخزين تطبيق الملفات
DATA=$HOME/Library/Developer/CoreSimulator/Devices/$D/data; EXT=""
for g in "$DATA"/Containers/Shared/AppGroup/*; do
  [ "$(plutil -extract MCMMetadataIdentifier raw "$g/.com.apple.mobile_container_manager.metadata.plist" 2>/dev/null)" = group.com.apple.FileProvider.LocalStorage ] && EXT="$g/File Provider Storage/مشروع-خارجي"; done
echo "external: $EXT"; mkdir -p "$EXT" && echo "كتبه الحاسوب" > "$EXT/من-الحاسوب.txt"; links "$EXT"
xcodebuild test-without-building -project MihrabSpike.xcodeproj -scheme MihrabSpike -destination "id=$D" -derivedDataPath build/dd -resultBundlePath "$OUT/ui.xcresult" > "$OUT/ui.log" 2>&1; echo "ui exit $?"
xcrun xcresulttool export attachments --path "$OUT/ui.xcresult" --output-path "$OUT/ui" >/dev/null 2>&1
{ echo "## external folder"; ls -la "$EXT" "$EXT/مجلد"; cat "$EXT/مثال.js"; } > "$OUT/disk-picker.txt" 2>&1
start again; wait_for "\[again\] .*DONE" 90; shot again
start store; wait_for "\[store\] .*DONE" 60; shot store
cp "$(box)/Documents/log.txt" "$OUT/log.txt"; grep -E "PASS|FAIL|WORKBENCH|DONE|start iOS|picked|FATAL|died" "$OUT/log.txt"; cat "$OUT"/disk-*.txt; tail -15 "$OUT/ui.log"; exit 0
