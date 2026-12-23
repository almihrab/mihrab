set -uo pipefail
mkdir -p out; cmd //c ver > out/env-windows.txt
S=$(find art -name '*-setup.exe' | grep -v -i user | head -1); DIR="$RUNNER_TEMP/mihrab"
MSYS2_ARG_CONV_EXCL='*' /usr/bin/timeout 600 "$S" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART '/MERGETASKS=!runcode' "/DIR=$(cygpath -w "$DIR")" || exit 1
EXE="$DIR/Mihrab.exe"; W="$RUNNER_TEMP/ws"; mkdir -p "$W"; echo x > "$W/a.txt"; WU="file:///$(cygpath -m "$W")"
D='"workbench.startupEditor":"none","update.mode":"none","telemetry.telemetryLevel":"off","security.workspace.trust.enabled":false,"terminal.integrated.lineHeight":1'
KB='[{"key":"ctrl+alt+shift+t","command":"workbench.action.terminal.focus"},{"key":"ctrl+alt+shift+f","command":"workbench.action.terminal.focusFind"},{"key":"ctrl+alt+shift+k","command":"workbench.action.toggleSidebarVisibility"},{"key":"ctrl+alt+shift+y","command":"workbench.action.terminal.moveIntoNewWindow"},{"key":"ctrl+alt+shift+s","command":"workbench.action.terminal.split"},{"key":"ctrl+alt+shift+e","command":"workbench.action.createTerminalEditor"}]'
P=9700
run() { P=$((P+1)); U="$RUNNER_TEMP/ud$P"; mkdir -p "$U/User"; echo "{$D$2}" > "$U/User/settings.json"; echo "$KB" > "$U/User/keybindings.json"
 ("$EXE" --remote-debugging-port=$P "--user-data-dir=$(cygpath -w "$U")" "--extensions-dir=$(cygpath -w "$RUNNER_TEMP/ext")" --use-angle=d3d11-warp --ignore-gpu-blocklist --folder-uri "$WU" > "out/win-$1-app.log" 2>&1 &)
 /usr/bin/timeout 200 node spike/t297/term2.mjs "win-$1" $P "$3" | tee -a out/verdicts.txt; taskkill //F //IM Mihrab.exe > /dev/null 2>&1; sleep 3; }
run modern-before "" 0
run modern-after "" 1
run classic-after ',"workbench.experimental.modernUI":false' 1
exit 0
