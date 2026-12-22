# قياسُ T172: ما يمرّ من زجاج «مموَّهة» في فجوات القشرة، بخلفيّتين معلومتين (سوداءَ ثمّ بيضاء) تحت النافذة.
# الاستعمال: bash mac.sh <اسم المشغّل>. البناءُ في art/ (x64 على Intel، وarm64 على arm).
set -uo pipefail
OS=$1; PART=${2:-all}; mkdir -p out unz; { sw_vers; uname -m; sysctl -n machdep.cpu.brand_string; } > out/env-$OS.txt 2>&1
{ echo "-- write"; defaults write com.apple.universalaccess reduceTransparency -bool false; echo "rc=$?"; sudo defaults write /Users/runner/Library/Preferences/com.apple.universalaccess reduceTransparency -bool false; echo "sudo rc=$?"; killall cfprefsd; } >> out/env-$OS.txt 2>&1
defaults read com.apple.universalaccess >> out/env-$OS.txt 2>&1
cp spike/t172/grab.swift main.swift; swiftc -O -o grab main.swift 2>> out/env-$OS.txt; swiftc -O -o bg spike/t172/bg.swift 2>> out/env-$OS.txt || exit 1
ditto -xk "$(find art -name '*.zip' | head -1)" unz
A=$(find unz -maxdepth 3 -name '*.app' -print -quit); [ -n "$A" ] || exit 1
ditto "$A" "/Applications/$(basename "$A")"; A="/Applications/$(basename "$A")"
chmod -R u+x "$A/Contents/MacOS" "$A/Contents/Frameworks"; xattr -cr "$A"; codesign --force --deep -s - "$A" 2>&1 | tail -1
EXE=$(find "$A/Contents/MacOS" -maxdepth 1 -type f | head -1); file "$EXE" >> out/env-$OS.txt
echo "$(grep -m1 '"commit"' "$A/Contents/Resources/app/product.json")" >> out/env-$OS.txt
W="$HOME/ws"; mkdir -p "$W"; echo x > "$W/a.txt"
D='"workbench.startupEditor":"none","update.mode":"none","telemetry.telemetryLevel":"off","security.workspace.trust.enabled":false'
N=0
run() {
  N=$((N+1)); P=$((9800+N)); pkill -9 -f "$A/Contents/MacOS"; pkill -9 -x bg; sleep 2
  rm -rf /tmp/ud /tmp/ext; mkdir -p /tmp/ud/User; echo "{$D$2}" > /tmp/ud/User/settings.json
  (./bg 0 0 0 &); sleep 2
  ("$EXE" --inspect=$((P+100)) --remote-debugging-port=$P --user-data-dir=/tmp/ud --extensions-dir=/tmp/ext --use-mock-keychain --folder-uri "file://$W" > "out/$OS-$1-app.log" 2>&1 &)
  perl -e "alarm 150; exec @ARGV" node spike/t172/pts.mjs $P > "out/$OS-$1-pts.json"; perl -e "alarm 60; exec @ARGV" node spike/t172/gpu.mjs $((P+100)) > "out/$OS-$1-gpu.json"
  if [ -n "${3:-}" ]; then
    if [ "$3" = reopen ]; then pkill -9 -x bg; (./bg 230 30 30 &); sleep 2; (for i in $(seq -w 1 24); do screencapture -x "out/$OS-$1-t$i.png"; sleep 0.4; done) & fi
    perl -e "alarm 60; exec @ARGV" node spike/t172/act.mjs $((P+100)) $3 > "out/$OS-$1-act.json"; [ "$3" = reopen ] && { sleep 12; pkill -9 -x bg; (./bg 0 0 0 &); }; cat "out/$OS-$1-act.json" >> out/verdicts.txt; perl -e "alarm 150; exec @ARGV" node spike/t172/pts.mjs $P top > "out/$OS-$1-pts.json"; fi
  SW=$(node -e "console.log(JSON.parse(require('fs').readFileSync('out/$OS-$1-pts.json','utf8')).sw||0)")
  osascript -e "tell application \"System Events\" to set frontmost of (first process whose unix id is $(pgrep -f "$A/Contents/MacOS/" | head -1)) to true" 2>/dev/null; sleep 2
  screencapture -x -t bmp "out/$OS-$1-black.bmp"; screencapture -x "out/$OS-$1-black.png"
  pkill -9 -x bg; (./bg 255 255 255 &); sleep 3
  screencapture -x -t bmp "out/$OS-$1-white.bmp"; screencapture -x "out/$OS-$1-white.png"
  for c in black white; do node spike/t172/px.mjs "out/$OS-$1-$c.bmp" "out/$OS-$1-pts.json" "$SW" > "out/$OS-$1-$c.json"; done
  node -e "
    const f = c => JSON.parse(require('fs').readFileSync('out/$OS-$1-' + c + '.json', 'utf8')).at;
    const p = JSON.parse(require('fs').readFileSync('out/$OS-$1-pts.json', 'utf8'));
    const b = f('black'), w = f('white');
    console.log('$OS-$1', p.backdrop || '-', p.cls, 'rt=' + p.reducedTransparency, 'shell=' + p.shellBg, 'dpr=' + p.dpr, b.map((x, i) => x.name + ' ' + (100 * w[i].rgb.reduce((s, v, k) => s + v - x.rgb[k], 0) / 765).toFixed(1) + '% (' + x.rgb + ' / ' + w[i].rgb + ')').join(' · '));
  " | tee -a out/verdicts.txt
  node -e "const g = JSON.parse(require('fs').readFileSync('out/$OS-$1-gpu.json', 'utf8')); console.log('$OS-$1 gpu_compositing=' + g.feature?.gpu_compositing, JSON.stringify(g.devices ?? g.error ?? ''))" | tee -a out/verdicts.txt
  rm -f out/$OS-$1-*.bmp
}
L=',"workbench.colorTheme":"محراب الفاتحة"'; C=',"mihrab.appearance.windowBackdrop":"clear"'; X=',"mihrab.appearance.windowBackdrop":"none"'
# خلفيّةٌ ملوّنة: ما يصل من الأحمر والأزرق إلى الفجوة، بعد التشغيل السابق والتطبيقُ مفتوح.
colour() {
  for c in "230 30 30" "30 30 230"; do pkill -9 -x bg; (./bg $c &); sleep 2; t=${c// /_}
    screencapture -x -t bmp "out/c.bmp"; screencapture -x "out/$OS-$1-$t.png"
    echo "$OS-$1 bg=$t $(node spike/t172/px.mjs out/c.bmp "out/$OS-$1-pts.json" "$SW")" | tee -a out/verdicts.txt; rm -f out/c.bmp; done
}
agents() {
  N=$((N+1)); P=$((9800+N)); pkill -9 -f "$A/Contents/MacOS"; pkill -9 -x bg; sleep 2; rm -rf /tmp/ud /tmp/ext; mkdir -p /tmp/ud/User; echo "{$D}" > /tmp/ud/User/settings.json
  if [ "$1" = ar ]; then defaults write dev.mihrab.ide AppleLanguages -array ar; else defaults delete dev.mihrab.ide AppleLanguages 2>/dev/null; fi
  ("$EXE" --agents --skip-sessions-welcome --inspect=$((P+100)) --remote-debugging-port=$P --user-data-dir=/tmp/ud --extensions-dir=/tmp/ext --use-mock-keychain > "out/$OS-agents-$1-app.log" 2>&1 &)
  perl -e "alarm 120; exec @ARGV" node spike/t172/agents.mjs "$OS-agents-$1" $P > "out/$OS-agents-$1.json"
  osascript -e 'tell application "System Events" to tell (first process whose frontmost is true) to get {name, position of window 1, size of window 1, position of (first button of window 1 whose subrole is "AXCloseButton")}' > "out/$OS-agents-$1-ax.txt" 2>&1
  screencapture -x "out/$OS-agents-$1.png"
  { echo "$OS-agents-$1 ax=$(cat "out/$OS-agents-$1-ax.txt")"; cat "out/$OS-agents-$1.json"; } | tee -a out/verdicts.txt
}
boot() { # <الاسم> <الإعدادات>: إقلاعٌ باردٌ ثمّ «إعادة فتح»، فوق أحمر
  N=$((N+1)); P=$((9800+N)); pkill -9 -f "$A/Contents/MacOS"; pkill -9 -x bg; sleep 2; rm -rf /tmp/ud /tmp/ext; mkdir -p /tmp/ud/User; echo "{$D$2}" > /tmp/ud/User/settings.json
  (./bg 230 30 30 &); sleep 2
  for k in first second; do # الثاني: لونُ السمة محفوظٌ من الأوّل
    ./grab 14 500,400 900,200 300,600 > "out/$OS-$1-$k.txt" 2>&1 & G=$!; sleep 1
    ("$EXE" --inspect=$((P+100)) --remote-debugging-port=$P --user-data-dir=/tmp/ud --extensions-dir=/tmp/ext --use-mock-keychain --folder-uri "file://$W" > /dev/null 2>&1 &)
    wait $G; { echo "== $OS $1 $k"; cat "out/$OS-$1-$k.txt" | head -60; } >> out/verdicts.txt
    if [ $k = first ]; then osascript -e "tell application id \"dev.mihrab.ide\" to quit"; sleep 4; pkill -9 -f "$A/Contents/MacOS"; sleep 1; fi
  done
  ./grab 12 500,400 900,200 300,600 > "out/$OS-$1-reopen.txt" 2>&1 & G=$!; sleep 1
  node spike/t172/act.mjs $((P+100)) reopen > "out/$OS-$1-act.json" 2>&1 & wait $G; { echo "== $OS $1 reopen"; head -60 "out/$OS-$1-reopen.txt"; } >> out/verdicts.txt
}
case $PART in
  rest) agents en; agents ar; boot light "$L"; run light-blur-late "$L" late; [ "$OS" = macos-26 ] && { run dark-blur-fs "" fs; run light-blur-fs "$L" fs; }; [ "$OS" = macos-15 ] && { boot dark ""; boot light-clear "$L$C"; } ;;
  boot-light) boot light "$L" ;;
  boot-dark) boot dark "" ;;
  boot-clear) boot light-clear "$L$C" ;;
  fs) run dark-blur-fs "" fs; run light-blur-fs "$L" fs; run dark-clear-fs "$C" fs; run dark-none-fs "$X" fs ;;
  size) run dark-clear-resize "$C" resize; run dark-blur-resize "" resize; colour dark-blur-resize ;;
  reopen) run dark-blur-reopen "" reopen; run light-blur-reopen "$L" reopen; run dark-clear-reopen "$C" reopen ;;
  agents) agents en; agents ar ;;
esac
pkill -9 -f "$A/Contents/MacOS"; pkill -9 -x bg
exit 0
