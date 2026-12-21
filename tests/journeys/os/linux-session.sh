#!/usr/bin/env bash
# سطحُ مكتبٍ صغير: مديرُ نوافذ على خلفيّةٍ ملوّنة، ثمّ الأمرُ المعطى. يُشغَّل داخل dbus-run-session وxvfb-run.
set -euo pipefail
xfwm4 --compositor=off > /dev/null 2>&1 &
sleep 3
xsetroot -solid '#336'
# ‏[T237] خطُّ طرفيّات الرحلات (‏XTERM_FONT في desktop.mjs) بحروفٍ عربيّة، وإلّا صُوّرت رسائلُ محراب مربّعات.
# ‏grep بلا ‎-q‎ يقرأ إلى النهاية، فلا يُقطع fc-list بـSIGPIPE فيُسقطَ pipefail جلسةً سليمة.
fc-list ':lang=ar:spacing=mono' family | grep -x 'DejaVu Sans Mono' > /dev/null \
  || { echo "❌ لا DejaVu Sans Mono بالعربيّة: طرفيّاتُ الرحلات تُصوَّر مربّعات (‏fonts-dejavu-core) [T237]" >&2; exit 1; }
"$@"
