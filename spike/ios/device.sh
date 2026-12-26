#!/bin/bash
# يبني تجربة محراب ويثبتها على آيفون موصول بهذا الماك، بتوقيع آبل المجاني، ويقيس الإطلاق.
#   bash spike/ios/device.sh install    يبني ويثبت
#   bash spike/ios/device.sh measure    30 إطلاقًا، ثم الفحوص الآلية داخل التطبيق
#   bash spike/ios/device.sh log        ينسخ السجل إلى هذا الماك
# لا يرسل شيئًا إلى أي خدمة غير آبل (التوقيع) وGitHub (تنزيل محراب المتصفح).
set -euo pipefail; cd "$(dirname "$0")"; OUT=$PWD/out-device; mkdir -p "$OUT"; . ./lib.sh
xcrun devicectl list devices --json-output "$OUT/devices.json" >/dev/null
DEV=$(node -e 'const d=JSON.parse(require("fs").readFileSync(process.argv[1])).result.devices.filter(x=>x.hardwareProperties?.deviceType==="iPhone"&&x.connectionProperties?.pairingState==="paired");if(d.length)console.log([d[0].identifier,d[0].hardwareProperties.udid,d[0].deviceProperties.osVersionNumber].join(" "))' "$OUT/devices.json")
[ -n "$DEV" ] || stop "لا آيفون مقترن. صله بالسلك، وافتح قفله، واختر «وثوق»"
read -r ID UDID OS <<<"$DEV"
# المعرف يخص هذا الحساب، لأن آبل لا تقبل المعرف نفسه لحسابين
TEAM=${TEAM:-$(defaults export com.apple.dt.Xcode - 2>/dev/null | grep -A1 '<key>teamID</key>' | sed -n 's/.*<string>\(.*\)<\/string>.*/\1/p' | sort -u | head -2 || true)}
[ -n "$TEAM" ] || stop "أضف حساب آبل في Xcode: Settings ثم Accounts"
[ "$(wc -w <<<"$TEAM")" -eq 1 ] || stop "في Xcode أكثر من فريق، اختر واحدًا: TEAM=... bash $0 ${1:-install}   الموجود: $(tr '\n' ' ' <<<"$TEAM")"
APPID=dev.mihrab.spike.$(tr '[:upper:]' '[:lower:]' <<<"$TEAM")
run() { xcrun devicectl device process launch --terminate-existing --device "$ID" "$APPID" -- -stage "$1" >/dev/null; }
log() { xcrun devicectl device copy from --device "$ID" --domain-type appDataContainer --domain-identifier "$APPID" --source Documents/log.txt --destination "$OUT/log.txt" >/dev/null; }

case "${1:-install}" in
install)
  say "آيفون بنظام iOS $OS"
  [ "${OS%%.*}" -ge 26 ] || stop "محراب يحتاج iOS 26 أو أحدث"
  project
  say "بناء وتوقيع"
  xcodebuild build -project MihrabSpike.xcodeproj -scheme MihrabSpike -configuration Release -destination "id=$UDID" -derivedDataPath build/device -allowProvisioningUpdates \
    CODE_SIGNING_ALLOWED=YES CODE_SIGN_STYLE=Automatic DEVELOPMENT_TEAM="$TEAM" APP_ID="$APPID" -quiet
  say "تثبيت"; xcrun devicectl device install app --device "$ID" build/device/Build/Products/Release-iphoneos/MihrabSpike.app
  say "تم. إن رفض الهاتف فتح التطبيق: الإعدادات، عام، VPN وإدارة الجهاز، ثم ثق بحسابك" ;;
measure)
  say "أبق الهاتف مفتوح القفل. يستغرق نحو 10 دقائق"
  # السجل يلحق بما قبله: نحكم على سطور هذه الجولة وحدها
  OLD=0; if log 2>/dev/null; then OLD=$(wc -l < "$OUT/log.txt"); fi
  run warm; sleep 25
  for i in $(seq 1 30); do printf '%s ' "$i"; run "cold$i"; sleep 11; done; echo
  for s in set get; do run $s; sleep 20; done
  run idle; sleep 75; run files; sleep 100; run after; sleep 12; log; tail -n +$((OLD + 1)) "$OUT/log.txt" > "$OUT/round.txt"
  python3 verdict.py "$OUT/round.txt" --device && V=0 || V=$?
  say "السجل في $OUT/log.txt"; exit $V ;;
log) log; say "السجل في $OUT/log.txt" ;;
*) stop "الأوامر: install أو measure أو log" ;;
esac
