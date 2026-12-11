#!/usr/bin/env bash
# تحضير بناء محراب (م0): استنسخ المنبع المثبَّت في upstream.json.
# لا يبني — يهيّئ شجرة المصدر فقط. البناء يتبع توثيق المنبع (راجع build/README.md).
#
#   bash build/prepare.sh           # استنسخ أو حدّث ثمّ تحقّق من الإيداع المثبَّت
#   bash build/prepare.sh --check   # تحقّقْ من شجرةٍ موجودةٍ وحدَها، بلا شبكة [PIN-01]
set -euo pipefail

CHECK_ONLY=no
(( $# <= 1 )) || { echo "خطأ: وسيطٌ واحدٌ على الأكثر (المعروف: --check)، وأُعطيَ $#: $*" >&2; exit 2; }
case "${1:-}" in
  --check) CHECK_ONLY=yes ;;
  "") ;;
  *) echo "خطأ: وسيطٌ غيرُ معروف: $1 (المعروف: --check)" >&2; exit 2 ;;
esac

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM_JSON="$ROOT/upstream.json"
WORK="$ROOT/.upstream"          # شجرة المنبع المُحضَّرة (مُتجاهَلة في git)

# اقرأ التثبيت (jq إن وُجد، وإلا تحليل بسيط). والمفتاحُ الغائبُ نصٌّ فارغٌ في الطريقين.
read_pin() {
  local key="$1" obj="${1#.}"
  obj="${obj%%.*}"
  if command -v jq >/dev/null 2>&1; then
    jq -r "$key // empty" "$UPSTREAM_JSON"
  else
    # تحليل احتياطيّ بسيط: داخل كتلة الكائن الأوّل في المفتاح وحدَها (‏`commit` في vscodium
    # وفي vscode معًا)، و`|| true` لأنّ مفتاحًا غائبًا يُسقط الأنبوبَ تحت pipefail بلا رسالة.
    # والكتلةُ تنتهي بسطرٍ هو القوسُ وحدَه: يفترض ملفًّا منسَّقًا سطرًا لكلّ مفتاح، بلا كائنٍ
    # متداخلٍ قبل المفتاح المطلوب. وما خالف ذلك يفشل مغلقًا (فحصُ الصيغة أو الإيداع) لا صامتًا.
    sed -n "/\"$obj\"[[:space:]]*:/,/^[[:space:]]*}/p" "$UPSTREAM_JSON" \
      | grep -oE "\"${key##*.}\"[[:space:]]*:[[:space:]]*\"[^\"]*\"" | head -1 \
      | sed -E 's/.*:[[:space:]]*"([^"]*)"/\1/' || true
  fi
}

REPO="$(read_pin '.vscodium.repo')"
TAG="$(read_pin '.vscodium.tag')"
# [PIN-01] الوسمُ اسمٌ يمكن نقلُه إلى إيداعٍ آخر، والإيداعُ لا. وسكربتاتُ VSCodium تُشغَّل في بنائنا
# ولا نصونها نحن، فما يُبنى يجب أن يكون الإيداعَ الذي راجعناه بعينه لا ما يشير إليه الوسمُ اليوم.
COMMIT="$(read_pin '.vscodium.commit')"

if [[ -z "$REPO" || -z "$TAG" ]]; then
  echo "خطأ: تعذّر قراءة تثبيت المنبع من $UPSTREAM_JSON" >&2
  exit 1
fi
if [[ ! "$COMMIT" =~ ^[0-9a-f]{40}$ ]]; then
  echo "❌ [PIN-01] vscodium.commit في $UPSTREAM_JSON ليس إيداعًا كاملًا (40 حرفًا من 0-9 وa-f): '$COMMIT'" >&2
  exit 1
fi

# [PIN-01] الشجرةُ على الإيداع المثبَّت، وإلّا فلا بناء: وسمٌ نُقل يُسقط البناءَ هنا لا يمرّ صامتًا.
# ‏`rev-parse HEAD` لا غيرُه: `rev-parse <إيداعٍ كامل>` يعيد الإيداعَ كما هو ولو غاب عن الشجرة.
check_pin() {
  local head_sha
  head_sha="$(git -C "$WORK" rev-parse HEAD)"
  if [[ "$head_sha" != "$COMMIT" ]]; then
    echo "❌ [PIN-01] شجرةُ المنبع على $head_sha (الوسم $TAG)، والمثبَّتُ في upstream.json هو $COMMIT." >&2
    echo "   إن كانت هذه ترقيةً مقصودة فراجع فرقَ المنبع وحدّث vscodium.commit في طلبِ دمجٍ مستقلّ." >&2
    exit 1
  fi
}

if [[ "$CHECK_ONLY" == yes ]]; then
  [[ -d "$WORK/.git" ]] || { echo "❌ [PIN-01] لا شجرةَ منبعٍ في $WORK لتُفحَص" >&2; exit 1; }
  check_pin
  echo "✅ [PIN-01] شجرةُ المنبع على الإيداع المثبَّت: $COMMIT"
  exit 0
fi

echo "▶ المنبع المثبَّت: $REPO @ $TAG ($COMMIT)"

# [NET-01] GitHub يردّ أحيانًا بـ429 أو 504 على العدّاءات المشتركة، وجلبٌ واحدٌ بلا إعادةٍ يُسقط
# بناءً لا عطبَ فيه (‏#107: ‎429‎ على ويندوز x64). أربعُ محاولاتٍ بانتظارٍ يطول، والأخيرةُ فشلٌ.
NET_TRIES=4
NET_WAIT=30   # ثوانٍ × رقمِ المحاولة
net_retry() {
  local n
  for (( n = 1; ; n++ )); do
    "$@" && return 0
    if (( n >= NET_TRIES )); then
      echo "❌ [NET-01] فشل بعد $NET_TRIES محاولات: $*" >&2
      return 1
    fi
    echo "⚠️ [NET-01] فشلت المحاولة $n — إعادةٌ بعد $(( n * NET_WAIT )) ثانية" >&2
    sleep $(( n * NET_WAIT ))
  done
}
clone_fresh() { rm -rf "$WORK" && git clone --depth 1 --branch "$TAG" "$REPO" "$WORK"; }

if [[ -d "$WORK/.git" ]]; then
  echo "▶ تحديث شجرة المنبع الموجودة إلى $TAG"
  # ‏`+` يقبل وسمًا نُقل: بلاه يرفض git الجلبَ («would clobber existing tag») فتُعاد المحاولةُ
  # ثلاثَ دقائق وتنتهي بخطأ «شبكة» كاذب، ورسالةُ [PIN-01] بعده هي التي تقول ما جرى.
  net_retry git -C "$WORK" fetch --depth 1 origin "+refs/tags/$TAG:refs/tags/$TAG"
  git -C "$WORK" checkout -f "$TAG"
else
  echo "▶ استنساخ المنبع (depth=1) عند $TAG"
  net_retry clone_fresh
fi

check_pin

# لا رُقَع هنا: رُقَع الطبقة الثالثة تعدّل مصدر vscode، وتلك الشجرة يستنسخها build.sh
# في VSCodium ويُعيد ضبطها (reset) لاحقًا — فيطبّقها حقنُ build/patch_bundle_extensions.py بعد
# الـreset، لا هذا السكربت (الذي يرى شجرة VSCodium وحدها). راجع patches/README.md.

echo "✅ شجرة المنبع جاهزة في: $WORK"
echo "   التالي: اتبع توثيق بناء المنبع (راجع build/README.md)."
