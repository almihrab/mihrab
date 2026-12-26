#!/bin/bash
# يفتح محراب على محاكي آيفون في هذا الماك، للتجربة باليد. لا يحتاج حساب آبل ولا آيفون.
#   bash spike/ios/sim.sh          يبني ويفتح
#   bash spike/ios/sim.sh log      يعرض السجل
#   bash spike/ios/sim.sh remove   يحذف المحاكي الذي صنعه السكربت بما فيه
# يصنع محاكيًا خاصًا اسمه Mihrab، ويحفظ معرفه في build/sim.id، فلا يمس غيره ولو كان بالاسم نفسه.
set -euo pipefail; cd "$(dirname "$0")"; . ./lib.sh; . ./prefs.sh; ID=dev.mihrab.spike
mkdir -p build; D=$(cat build/sim.id 2>/dev/null || true); DEVICES=$(xcrun simctl list devices)
[ -z "$D" ] || grep -q "$D" <<<"$DEVICES" || { D=; rm -f build/sim.id; }
case "${1:-open}" in
log) [ -n "$D" ] || stop "لم يُصنع المحاكي بعد"; cat "$(xcrun simctl get_app_container "$D" $ID data)/Documents/log.txt"; exit ;;
remove) [ -n "$D" ] || stop "هذا السكربت لم يصنع محاكيًا هنا، فلا يحذف شيئًا"; xcrun simctl shutdown "$D" 2>/dev/null || true; xcrun simctl delete "$D"; rm -f build/sim.id; say "حُذف"; exit ;;
open) ;; *) stop "الأوامر: log أو remove، أو بلا كلمة للفتح" ;; esac
if [ -z "$D" ]; then
  ! grep -qE "^ *Mihrab \(" <<<"$DEVICES" || stop "في هذا الماك محاكٍ اسمه Mihrab لم يصنعه هذا السكربت، أو صنعته نسخة سابقة منه، فلن نمسه. غير اسمه أو احذفه من Xcode ثم أعد الأمر"
  PICK=$(xcrun simctl list runtimes available -j | node -e 'const v=r=>r.version.split(".").map(Number),r=JSON.parse(require("fs").readFileSync(0)).runtimes.filter(r=>r.platform==="iOS"||/SimRuntime\.iOS/.test(r.identifier)).sort((a,b)=>v(b)[0]-v(a)[0]||v(b)[1]-v(a)[1])[0];if(r){const p=r.supportedDeviceTypes.filter(t=>/^iPhone/.test(t.name)),t=p.find(t=>t.name==="iPhone 17")||p.find(t=>t.name==="iPhone 16")||p.at(-1);console.log(r.identifier,t.identifier,r.version)}')
  read -r RT TYPE OS <<<"$PICK"
  [ -n "${TYPE:-}" ] || stop "Xcode بلا نظام iOS للمحاكي. نزله (عدة جيجابايت): xcodebuild -downloadPlatform iOS"
  [ "${OS%%.*}" -ge 26 ] || stop "المحاكي بنظام iOS ${OS}، ومحراب يحتاج iOS 26. نزله: xcodebuild -downloadPlatform iOS"
  D=$(xcrun simctl create Mihrab "$TYPE" "$RT")
  # محاكٍ لم يكتمل إعداده يحذف، فلا يبقى بلا عربية
  trap '[ -s build/sim.id ] || { xcrun simctl shutdown "$D" 2>/dev/null; xcrun simctl delete "$D"; }' EXIT; say "محاكي جديد بنظام iOS $OS"
  say "إعداد المحاكي بالعربية (مرة واحدة)"; xcrun simctl boot "$D"; sim_prefs "$D" ar "ar en"; echo "$D" > build/sim.id
fi
xcrun simctl boot "$D" 2>/dev/null || xcrun simctl list devices booted | grep -q "$D" || stop "المحاكي لا يعمل، وقد يكون نظامه حذف من Xcode. احذفه ثم أعد الأمر: bash $0 remove"; open -a Simulator --args -CurrentDeviceUDID "$D"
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
echo "لفتح مشروع-تجريبي: في منتقي الملفات اضغط اسم المجلد في الأعلى واختر iPhone. لوحة المفاتيح على الشاشة: Command مع K. زر الرجوع قد يغلق المنتقي على ماك Intel، وهو عيب في محاكي آبل"
