# قياسُ T172: ما يمرّ من زجاج «مموَّهة» في فجوات القشرة، بخلفيّتين معلومتين (سوداءَ ثمّ بيضاء) تحت النافذة.
# الاستعمال: bash mac.sh <اسم المشغّل>. البناءُ في art/ (x64 على Intel، وarm64 على arm).
set -uo pipefail
OS=$1; mkdir -p out unz; { sw_vers; uname -m; sysctl -n machdep.cpu.brand_string; } > out/env-$OS.txt 2>&1
{ echo "-- write"; defaults write com.apple.universalaccess reduceTransparency -bool false; echo "rc=$?"; sudo defaults write /Users/runner/Library/Preferences/com.apple.universalaccess reduceTransparency -bool false; echo "sudo rc=$?"; killall cfprefsd; } >> out/env-$OS.txt 2>&1
defaults read com.apple.universalaccess >> out/env-$OS.txt 2>&1
swiftc -O -o bg spike/t172/bg.swift 2>> out/env-$OS.txt || exit 1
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
  if [ -n "${3:-}" ]; then perl -e "alarm 60; exec @ARGV" node spike/t172/act.mjs $((P+100)) $3 > "out/$OS-$1-act.json"; cat "out/$OS-$1-act.json" >> out/verdicts.txt; perl -e "alarm 150; exec @ARGV" node spike/t172/pts.mjs $P top > "out/$OS-$1-pts.json"; fi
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
run dark-blur-fs "" fs
run light-blur-fs ',"workbench.colorTheme":"محراب الفاتحة"' fs
run dark-clear-fs ',"mihrab.appearance.windowBackdrop":"clear"' fs
run dark-none-fs ',"mihrab.appearance.windowBackdrop":"none"' fs
run dark-clear-resize ',"mihrab.appearance.windowBackdrop":"clear"' resize
run dark-blur-resize "" resize
pkill -9 -f "$A/Contents/MacOS"; pkill -9 -x bg
exit 0
