#!/usr/bin/env bash
# يدُ المستخدم وعينُه على لينكس [UXJ-01]، داخل شاشة Xvfb. يناديه desktop.mjs.
set -euo pipefail
case "$1" in
  shot) import -window root "$2"; identify -format '%wx%h' "$2" ;;
  click) xdotool mousemove "$2" "$3" sleep 0.15 click 1 ;;
  type) xdotool type --delay 40 -- "$2" ;;
  # رموزُ مفاتيح على لوحةٍ عربيّة: ‏`xdotool type` يُسقط حرفًا عربيًّا أحيانًا لأنّه يبدّل خريطةَ اللوحة لكلّ حرف.
  arabic) setxkbmap ara; sleep 0.5; shift; for c in "$@"; do xdotool key "$c"; sleep 0.05; done; sleep 0.2; setxkbmap us ;;
  key) xdotool key "${2:+$2+}$3" ;;
  windows) wmctrl -l ;;
  *) echo "فعلٌ مجهول: $1" >&2; exit 2 ;;
esac
