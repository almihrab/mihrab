set -uo pipefail
OS=$1; mkdir -p out unz; sw_vers > out/env-$OS.txt; uname -m >> out/env-$OS.txt
defaults write com.apple.universalaccess reduceTransparency -bool false 2>> out/env-$OS.txt
ditto -xk "$(find art -name '*.zip' | head -1)" unz; A=$(find "$PWD/unz" -maxdepth 3 -name '*.app' -print -quit); xattr -cr "$A"; EXE=$(find "$A/Contents/MacOS" -maxdepth 1 -type f | head -1); echo "$EXE" >> out/env-$OS.txt
W="$HOME/ws"; mkdir -p "$W"; echo x > "$W/a.txt"; P=9600
D='"workbench.startupEditor":"none","update.mode":"none","telemetry.telemetryLevel":"off","security.workspace.trust.enabled":false,"terminal.integrated.lineHeight":1'
KB='[{"key":"ctrl+alt+shift+t","command":"workbench.action.terminal.focus"},{"key":"ctrl+alt+shift+f","command":"workbench.action.terminal.focusFind"},{"key":"ctrl+alt+shift+k","command":"workbench.action.toggleSidebarVisibility"},{"key":"ctrl+alt+shift+y","command":"workbench.action.terminal.newInNewWindow"},{"key":"ctrl+alt+shift+s","command":"workbench.action.terminal.split"},{"key":"ctrl+alt+shift+e","command":"workbench.action.createTerminalEditor"}]'
run() { P=$((P+1)); U=/tmp/ud$P; mkdir -p $U/User; echo "{$D$2}" > $U/User/settings.json; echo "$KB" > $U/User/keybindings.json
 ("$EXE" --remote-debugging-port=$P --user-data-dir=$U --extensions-dir=/tmp/ext --use-mock-keychain --folder-uri "file://$W" > "out/$OS-$1-app.log" 2>&1 &)
 perl -e "alarm 240; exec @ARGV" node spike/t297/term2.mjs "$OS-$1" $P "$3" | tee -a out/verdicts.txt; pkill -9 -f "$A/Contents"; sleep 3; }
run modern-before "" 0
run modern-after "" 1
run classic-after ',"workbench.experimental.modernUI":false' 1
exit 0
