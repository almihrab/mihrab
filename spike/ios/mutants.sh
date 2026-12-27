#!/bin/bash
# يفسد أربعة حدود في التطبيق معًا، ويشغل مرحلة files: لكل حد فحص باسمه يجب أن يفشل. فحص لا يفشل هنا لا يحمي شيئًا.
#   bash spike/ios/mutants.sh <معرف محاكي Mihrab-Tests>     بعد run.sh ناجح. لا يمس الشيفرة نفسها.
set -euo pipefail; cd "$(dirname "$0")"; D=${1:?simulator id}; ID=dev.mihrab.spike
xcrun simctl list devices | grep -E "^ *Mihrab-Tests \(" | grep -q "$D" || { echo "mutants.sh works only in a simulator named Mihrab-Tests"; exit 2; }
# في نسخة مؤقتة: إيقاف السكربت في منتصفه لا يترك في المصدر حدًا معطلًا، ولا يفحص بناءً قديمًا
SRC=$PWD; mkdir -p out; T=$(mktemp -d); trap 'rm -rf "${T:?}"' EXIT
mkdir "$T/build"; cp -R App UITests MihrabSpike.xcodeproj project.yml run.sh "$T/"; cp -R build/web build/Info.plist "$T/build/"; cd "$T"
python3 - <<'P'
def sub(p, a, b):
    s = open(p, encoding="utf8").read(); assert s.count(a) == 1, (p, a, s.count(a)); open(p, "w", encoding="utf8").write(s.replace(a, b))
sub("App/FileBridge.swift", "guard m.frameInfo.isMainFrame, m.", "guard m.")
sub("App/FileBridge.swift", 'guard let g = folder, a["folder"] as? String == g.id else', "guard let g = folder else")
sub("App/Main.swift", "within: roots)", 'within: ["/" + g.name])')
sub("App/Main.swift", "c.userContentController.add(list); ", "_ = list; ")
P
xcodebuild build -project MihrabSpike.xcodeproj -scheme MihrabSpike -destination "id=$D" -derivedDataPath build/mutants -quiet 2>&1 | { grep "error:" || true; }
APP=build/mutants/Build/Products/Debug-iphonesimulator/MihrabSpike.app; [ -d "$APP" ] || { echo "the sabotaged app did not build"; exit 1; }
xcrun simctl uninstall "$D" $ID; xcrun simctl install "$D" "$APP"
eval "$(sed -n '/^prepare() {/,/^}/p' run.sh)"
BOX=$(xcrun simctl get_app_container "$D" $ID data); prepare "$BOX/Documents/مشروع"
xcrun simctl launch --terminate-running-process "$D" $ID -stage files >/dev/null
for _ in $(seq 180); do grep -q "\[files\] .*DONE" "$BOX/Documents/log.txt" 2>/dev/null && break; sleep 1; done
cp "$BOX/Documents/log.txt" "$SRC/out/mutants.log"; xcrun simctl uninstall "$D" $ID; bad=0
grep -q "\[files\] .*DONE" "$SRC/out/mutants.log" || { echo "NOT OK the sabotaged run did not finish"; bad=1; }
for c in "framed bridge" "outside: another folder id" "webview limited to its roots" "webview with no roots" "offline"; do
  if grep -qF " FAIL $c" "$SRC/out/mutants.log"; then echo "caught: $c"; else echo "NOT OK not caught: $c"; bad=1; fi; done
# ضابط: فحص لا علاقة له بما أفسدناه يبقى ناجحًا، فالفشل ليس عامًا
grep -qF " PASS outside: read through link" "$SRC/out/mutants.log" || { echo "NOT OK control check failed too"; bad=1; }
exit $bad
