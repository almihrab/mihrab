#!/bin/bash
# يفتح محراب على محاكي آيفون في هذا الماك، للتجربة باليد. لا يحتاج حساب آبل ولا آيفون.
#   bash spike/ios/sim.sh          يبني ويفتح
#   bash spike/ios/sim.sh log      يعرض السجل
#   bash spike/ios/sim.sh remove   يحذف المحاكي الذي صنعه السكربت بما فيه
# يصنع محاكيًا خاصًا اسمه Mihrab، فلا يمس محاكيات أخرى.
set -euo pipefail; cd "$(dirname "$0")"; . ./lib.sh; ID=dev.mihrab.spike
D=$(xcrun simctl list devices available -j | node -e 'const d=Object.values(JSON.parse(require("fs").readFileSync(0)).devices).flat().find(x=>x.name==="Mihrab");if(d)console.log(d.udid)')
case "${1:-open}" in
log) [ -n "$D" ] || stop "لم يُصنع المحاكي بعد"; cat "$(xcrun simctl get_app_container "$D" $ID data)/Documents/log.txt"; exit ;;
remove) [ -n "$D" ] || stop "لا محاكي باسم Mihrab"; xcrun simctl shutdown "$D" 2>/dev/null || true; xcrun simctl delete "$D"; say "حُذف"; exit ;;
open) ;; *) stop "الأوامر: log أو remove، أو بلا كلمة للفتح" ;; esac
if [ -z "$D" ]; then
  PICK=$(xcrun simctl list runtimes available -j | node -e 'const v=r=>r.version.split(".").map(Number),r=JSON.parse(require("fs").readFileSync(0)).runtimes.filter(r=>r.platform==="iOS"||/SimRuntime\.iOS/.test(r.identifier)).sort((a,b)=>v(b)[0]-v(a)[0]||v(b)[1]-v(a)[1])[0];if(r){const p=r.supportedDeviceTypes.filter(t=>/^iPhone/.test(t.name)),t=p.find(t=>t.name==="iPhone 17")||p.find(t=>t.name==="iPhone 16")||p.at(-1);console.log(r.identifier,t.identifier,r.version)}')
  read -r RT TYPE OS <<<"$PICK"
  [ -n "${TYPE:-}" ] || stop "Xcode بلا نظام iOS للمحاكي. نزله (عدة جيجابايت): xcodebuild -downloadPlatform iOS"
  [ "${OS%%.*}" -ge 26 ] || say "تنبيه: المحاكي بنظام iOS ${OS}، والمعاينة تظهر فارغة قبل iOS 26"
  D=$(xcrun simctl create Mihrab "$TYPE" "$RT"); say "محاكي جديد بنظام iOS $OS"
  # قبل أول تشغيل: النظام بالعربية، ولوحة مفاتيح عربية ثم إنجليزية
  P=$HOME/Library/Developer/CoreSimulator/Devices/$D/data/Library/Preferences/.GlobalPreferences.plist; mkdir -p "$(dirname "$P")"
  defaults write "$P" AppleLanguages -array ar en; defaults write "$P" AppleLocale ar
  defaults write "$P" AppleKeyboards -array "ar@sw=Arabic;hw=Automatic" "en_US@sw=QWERTY;hw=Automatic"
fi
xcrun simctl boot "$D" 2>/dev/null || true; open -a Simulator --args -CurrentDeviceUDID "$D"
project
say "بناء (دقيقة أو أكثر في المرة الأولى)"
xcodebuild build -project MihrabSpike.xcodeproj -scheme MihrabSpike -destination "id=$D" -derivedDataPath build/sim -quiet
xcrun simctl bootstatus "$D" -b >/dev/null
xcrun simctl install "$D" build/sim/Build/Products/Debug-iphonesimulator/MihrabSpike.app
# مجلد للتجربة في تطبيق الملفات، على الـiPhone
for g in "$HOME/Library/Developer/CoreSimulator/Devices/$D"/data/Containers/Shared/AppGroup/*; do
  [ "$(plutil -extract MCMMetadataIdentifier raw "$g/.com.apple.mobile_container_manager.metadata.plist" 2>/dev/null)" = group.com.apple.FileProvider.LocalStorage ] || continue
  F="$g/File Provider Storage/مشروع-تجريبي"; [ -d "$F" ] || { mkdir -p "$F"; printf '# مرحبا بك في محراب\n\nهذه معاينة عربية.\n' > "$F/اقرأني.md"; printf 'const تحية = "السلام عليكم";\nconsole.log(تحية);\n' > "$F/مثال.js"; }
done
xcrun simctl launch --terminate-running-process "$D" $ID >/dev/null
say "محراب مفتوح في نافذة المحاكي"
