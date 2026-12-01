#!/usr/bin/env bash
# عنوانٌ من urls.json لسكربتات bash — بعد `resolve_py_bin` (‏build/lib/pybin.sh).
#
#   . "$ROOT/build/lib/pybin.sh"; resolve_py_bin || exit 1
#   . "$ROOT/build/lib/urls.sh"
#   _def="$(url_get tunnel_server)" || exit 1      # سطرٌ وحدَه، و`|| exit 1` صريحة
#   VAR="${VAR-$_def}"
#
# ‏`local x="$(…)"` و`export x="$(…)"` (و`readonly` و`declare`) تُرجع حالةَ الأمر نفسِه —
# صفرًا — لا حالةَ الاستبدال: يمرّ الإخفاقُ تحت `set -e` وتصير القيمةُ فارغةً بصمت. ويحرس
# الصيغةَ [URL-04] في L0.
_URLS_PY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/urls.py"

url_get() {
  if [ -z "${PY_BIN:-}" ]; then
    echo "❌ url_get $1: ‏PY_BIN غيرُ مضبوط — نادِ resolve_py_bin قبلها" >&2
    return 1
  fi
  "$PY_BIN" "$_URLS_PY" get "$1"
}
