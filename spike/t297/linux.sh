set -uo pipefail
mkdir -p out unz; find art -type f | tee out/files.txt; T=$(find art -name '*.tar.gz' ! -name '*server*' ! -name '*reh*' ! -name '*web*' ! -name '*cli*' | head -1); echo "TAR $T"; tar -xzf "$T" -C unz; J=$(find unz -path '*resources/app/product.json' | head -1); A=$(dirname "$(dirname "$(dirname "$J")")")
EXE=$(find "$A" -maxdepth 1 -type f -perm -u+x ! -name '*.so*' ! -name 'chrome*' -printf '%s %p\n' | sort -rn | head -1 | cut -d' ' -f2-)
echo "EXE=$EXE"; [ -n "$EXE" ] || { find unz -maxdepth 3 | head -40; exit 1; }
export DISPLAY=:99; Xvfb :99 -screen 0 1280x800x24 & sleep 2; openbox & sleep 1
W=$HOME/ws; mkdir -p "$W"; echo x > "$W/a.txt"; P=9800
D='"workbench.startupEditor":"none","update.mode":"none","telemetry.telemetryLevel":"off","security.workspace.trust.enabled":false,"terminal.integrated.lineHeight":1'
KB='[{"key":"ctrl+alt+shift+t","command":"workbench.action.terminal.focus"},{"key":"ctrl+alt+shift+f","command":"workbench.action.terminal.focusFind"},{"key":"ctrl+alt+shift+k","command":"workbench.action.toggleSidebarVisibility"},{"key":"ctrl+alt+shift+y","command":"workbench.action.terminal.moveIntoNewWindow"},{"key":"ctrl+alt+shift+s","command":"workbench.action.terminal.split"},{"key":"ctrl+alt+shift+e","command":"workbench.action.createTerminalEditor"}]'
run() { P=$((P+1)); U=/tmp/ud$P; mkdir -p $U/User; echo "{$D$2}" > $U/User/settings.json; echo "$KB" > $U/User/keybindings.json
 dbus-run-session -- "$EXE" --no-sandbox --disable-gpu --remote-debugging-port=$P --user-data-dir=$U --extensions-dir=/tmp/ext --folder-uri "file://$W" > "out/$1-app.log" 2>&1 &
 timeout 200 node spike/t297/term2.mjs "$1" $P "$3" | tee -a out/verdicts.txt; pkill -9 -f -- "--user-data-dir=$U"; sleep 2; }
run modern-before "" 0
run modern-after "" 1
run classic-after ',"workbench.experimental.modernUI":false' 1
exit 0
