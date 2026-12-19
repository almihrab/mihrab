#!/usr/bin/env bash
# [SIGN-08] ما قبل التوقيع وما بعده، واحدٌ للتوقيع الحقيقيّ وللبروفة:
#   ‏release-windows.yml (‏SignPath، بعد القبول) و‏build-matrix.yml (وظيفةُ «بروفةُ التوقيع»، بشهادةٍ مؤقّتة).
# فالخطواتُ التي تمرّ بها البروفةُ على كلّ دفعة هي التي يمرّ بها الموقَّعُ حقًّا، لا نسخةٌ منها قد تنجرف.
# وعنوانُ الأخطاء يقول أيّهما: ‏`SIGN_TITLE` من البيئة (وظيفةُ البروفة تضبطه)، و`verify` بسياسة ‏rehearsal يفرضه.
#
#   bash tests/bundle/verify_signed.sh collect <آثارُ البناء> <غيرُ الموقَّع> <الإصدار>
#       المثبِّتان (‏x64 وarm64) باسمَي الإصدار المبنيّ، وحدهما: لا zip ولا ملفَّ آخرَ يدخل التوقيع.
#   bash tests/bundle/verify_signed.sh verify <غيرُ الموقَّع> <الموقَّع> <الإصدار> <السياسة>
#       ‏check_signed.py (بايتًا ببايت إلّا التوقيع، والبيانات، والتوقيعُ وموقِّعُه بحسب السياسة)،
#       ثمّ تثبيتٌ صامتٌ لمثبِّت x64 الموقَّع (التوقيعُ يُلحق جدولَ الشهادات بعد بيانات Inno)،
#       ثمّ البصماتُ من الملفّات بعد التوقيع في ‏<الموقَّع>/SHA256SUMS.
# يُشغَّل من جذر المستودع، على عدّاء ويندوز x64 (‏Git Bash).
set -euo pipefail

ARCHES=(x64 arm64)
REHEARSAL_TITLE="بروفةُ التوقيع (لا توقيعَ حقيقيّ)"
TITLE="${SIGN_TITLE:-توقيع ويندوز}"

die() {
  local msg=$1
  # البروفةُ الحمراءُ في طلب دمجٍ ليست عطبًا في SignPath: يُقال ذلك ويُقال أين السبب.
  [[ "$TITLE" == "$REHEARSAL_TITLE" ]] && msg+=" — بروفةٌ بشهادةٍ مؤقّتة، لم يُرسَل شيءٌ إلى SignPath: السببُ في البناء أو المثبِّت (ما يقيسه tests/bundle/verify_signed.sh وcheck_signed.py)"
  [[ "${GITHUB_ACTIONS:-}" == true ]] && echo "::error title=$TITLE::$msg"
  echo "❌ [SIGN-08] $msg" >&2
  exit 1
}

# الجذرُ بعلامته (‏upstream.json) لا بعدّ المستويات [TST-02]: السيران يناديانه من جذر المستودع.
ROOT="$PWD"
[[ -f "$ROOT/upstream.json" ]] || die "يُشغَّل من جذر المستودع (لا upstream.json في $ROOT)"
# ‏[PY-01]: لا `python` مجرَّد.
. "$ROOT/build/lib/pybin.sh"

cmd=${1:-}
(( $# > 0 )) && shift

case "$cmd" in
  collect)
    (( $# == 3 )) || die "الاستعمال: verify_signed.sh collect <آثارُ البناء> <غيرُ الموقَّع> <الإصدار>"
    built=$1 out=$2 version=$3
    [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "إصدارٌ غيرُ صالحٍ من البناء: '$version'"
    mkdir -p "$out"
    for arch in "${ARCHES[@]}"; do
      f="$built/mihrab-$arch-Windows/Mihrab-$version-win-$arch-setup.exe"
      if [[ ! -f "$f" ]]; then
        ls -R "$built" >&2 || true
        die "لا مثبِّت: $f"
      fi
      cp "$f" "$out/"
    done
    ls -l "$out"
    ;;
  verify)
    (( $# == 4 )) || die "الاستعمال: verify_signed.sh verify <غيرُ الموقَّع> <الموقَّع> <الإصدار> <السياسة>"
    unsigned=$1 signed=$2 version=$3 policy=$4
    [[ "$policy" == rehearsal ]] && TITLE=$REHEARSAL_TITLE
    resolve_py_bin || die "لا بايثون 3 لقياس الموقَّع"
    "$PY_BIN" "$ROOT/tests/bundle/check_signed.py" "$unsigned" "$signed" "$version" "$policy" \
      || die "قياسُ الموقَّع لم يمرّ (أسبابُه أعلاه)"

    dir="${RUNNER_TEMP:-${TMPDIR:-/tmp}}/mihrab-install-$policy"
    # ‏MSYS2_ARG_CONV_EXCL: لا يحوّل Git Bash ‏`/VERYSILENT` وأخواتِه إلى مسارات. وعشرُ دقائق: مثبِّتٌ صامتٌ عالقٌ لا ينتظر سقفَ الوظيفة.
    # و`/usr/bin/timeout` بمساره: في System32 أمرٌ آخرُ بالاسم نفسِه ينتظر ولا يشغّل شيئًا.
    MSYS2_ARG_CONV_EXCL='*' /usr/bin/timeout 600 "$signed/Mihrab-$version-win-x64-setup.exe" \
      /VERYSILENT /SUPPRESSMSGBOXES /NORESTART '/MERGETASKS=!runcode' "/DIR=$(cygpath -w "$dir")" \
      || die "المثبِّتُ الموقَّع خرج بخطأ أو لم ينتهِ في عشر دقائق ($?)"
    if [[ ! -f "$dir/Mihrab.exe" ]]; then
      ls "$dir" >&2 || true
      die "المثبِّتُ الموقَّع لم يُنزل Mihrab.exe في $dir"
    fi
    if [[ "$policy" == rehearsal ]]; then
      echo "✅ [SIGN-08] المثبِّتُ الموقَّعُ بشهادة البروفة يُثبِّت: $dir/Mihrab.exe"
    else
      echo "✅ [SIGN-08] المثبِّتُ الموقَّع ($policy) يُثبِّت: $dir/Mihrab.exe"
    fi

    # البصماتُ من الملفّات بعد التوقيع: هي ما يُنشر في السير الحقيقيّ. وفي البروفة تُطبع ثمّ تُمحى مع ملفّاتها.
    (cd "$signed" && sha256sum Mihrab-*-setup.exe | tee SHA256SUMS)
    ;;
  *)
    die "الاستعمال: verify_signed.sh collect|verify …"
    ;;
esac
