# قياسُ T313: اتّجاهُ مربّع النظام في أوّل تشغيل، بصيغٍ من Info.plist. كلُّ حالةٍ بإعداداتٍ ممحوّة.
set -uo pipefail
OS=$1; mkdir -p out unz; sw_vers > out/env-$OS.txt
ditto -xk "$(find art -name '*.zip' | head -1)" unz; SRC=$(find unz -maxdepth 3 -name '*.app' -print -quit)
{ echo "== lproj"; ls "$SRC/Contents/Resources" | grep lproj | tr '\n' ' '; echo; echo "== fw"; ls "$SRC/Contents/Frameworks/Electron Framework.framework/Versions/A/Resources" | grep lproj | tr '\n' ' '; echo; plutil -p "$SRC/Contents/Info.plist" | grep -A60 -E "CFBundle(DevelopmentRegion|Localizations|AllowMixed)" | grep -vE "TypeIcon|Extensions" | head -20; echo "== system"; defaults read -g AppleLanguages; } >> out/env-$OS.txt 2>&1
BID=$(plutil -extract CFBundleIdentifier raw "$SRC/Contents/Info.plist"); echo "bid $BID" >> out/env-$OS.txt
W="$HOME/ws"; mkdir -p "$W"; echo 'const a = 2;' > "$W/b.ts"
A="/Applications/$(basename "$SRC")"; N=0
kill_app() { pkill -9 -f "$A/Contents/MacOS"; for _ in $(seq 20); do pgrep -f "$A/Contents/MacOS" > /dev/null || break; sleep 1; done; }
run() { # <اسم> <تعديل> <لغة أو -> [again]
  N=$((N+1)); P=$((9600+N)); kill_app
  if [ "${4:-}" != again ]; then rm -rf "$A"; ditto "$SRC" "$A"; ( cd "$A/Contents"; eval "$2" ) 2>&1 | tail -2; xattr -cr "$A"; codesign --force --deep -s - "$A" 2>&1 | tail -1
    /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$A"
    defaults delete $BID > /dev/null 2>&1; rm -f "$HOME/Library/Preferences/$BID.plist"; killall cfprefsd; sleep 1; [ "$3" = - ] || defaults write $BID AppleLanguages -array "$3"; fi
  EXE=$(find "$A/Contents/MacOS" -maxdepth 1 -type f | head -1)
  { echo "== $1"; defaults read $BID; } >> out/defaults-$OS.txt 2>&1
  rm -rf /tmp/ud /tmp/ext; mkdir -p /tmp/ud/User; echo '{"workbench.startupEditor":"none","update.mode":"none","telemetry.telemetryLevel":"off","security.workspace.trust.enabled":false}' > /tmp/ud/User/settings.json
  ("$EXE" --remote-debugging-port=$P --user-data-dir=/tmp/ud --extensions-dir=/tmp/ext --use-mock-keychain --folder-uri "file://$W" > "out/$OS-$1-app.log" 2>&1 &)
  perl -e "alarm 150; exec @ARGV" node spike/t313/crash.mjs "$OS-$1" $P crash /tmp/ud "$EXE" "$W/b.ts" | tee -a out/verdicts-$OS.txt
}
# نظامٌ عربيّ: المفاتيحُ في النطاق العامّ، لا في نطاق التطبيق.
gkeys() { { echo "== global: $1"; for k in AppleLanguages AppleLocale AppleTextDirection NSForceRightToLeftWritingDirection; do echo "$k: $(defaults read -g $k 2>&1 | tr -d '\n' | tail -c 90)"; done; } >> out/global-$OS.txt; }
gkeys start
run app-ar-1 : ar
run app-ar-2 : ar again
sudo languagesetup -langspec ar >> out/global-$OS.txt 2>&1; killall cfprefsd; sleep 2; gkeys languagesetup
defaults write -g AppleLanguages -array ar-SA; defaults write -g AppleLocale ar_SA; killall cfprefsd; sleep 1; gkeys lang-only
run sys-lang-1 : -
defaults write -g AppleTextDirection -bool true; defaults write -g NSForceRightToLeftWritingDirection -bool true; killall cfprefsd; sleep 1; gkeys full
run sys-full-1 : -
run sys-full-2 : - again
kill_app; exit 0
