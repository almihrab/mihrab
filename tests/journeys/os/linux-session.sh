#!/usr/bin/env bash
# سطحُ مكتبٍ صغير: مديرُ نوافذ على خلفيّةٍ ملوّنة، ثمّ الأمرُ المعطى. يُشغَّل داخل dbus-run-session وxvfb-run.
set -euo pipefail
xfwm4 --compositor=off > /dev/null 2>&1 &
sleep 3
xsetroot -solid '#336'
"$@"
