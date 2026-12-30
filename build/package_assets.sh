#!/usr/bin/env bash
# تغليفُ مخرَج البناء إلى **أصولِ تنزيلٍ** بأسماءِ مانيفست الموقع.
#
#   build/package_assets.sh win-x64-zip win-x64-setup
#   build/package_assets.sh linux-x64-tar linux-x64-deb linux-x64-rpm
#   build/package_assets.sh mac-arm64
#   build/package_assets.sh web          # نسخةُ الويب: الشجرةُ الثابتة أرشيفًا [WEB-11]
#
# يُشغَّل **بعد** `build/build.sh` وفي المنصّة نفسِها (لا تغليفَ عابرَ منصّة: حزمةُ
# دبيان تُبنى بأدوات دبيان، والمثبِّتُ بـInno على ويندوز).
#
# ── لماذا ملفٌّ مستقلّ ──
# كان التغليفُ سطرَي `case` داخل `build-matrix.yml`: أرشيفٌ واحدٌ لكلّ منصّة. فكانت
# صفحةُ التنزيل تُعلِن **ثمانيَ** منصّاتٍ ولا يُبنى منها إلّا **ثلاث**، وخمسةُ صفوفٍ
# رماديّةٍ تقول «لم يُبنَ بعد» — أي أنّ أغلبَ الجدول «لا». والصياغةُ في سير عملٍ
# ‏YAML لا تُختبَر محلّيًّا ولا يحرسها حارس.
#
# فصار المُغلِّفُ سكربتًا واحدًا: يُقرأ، ويُشغَّل على جهاز مطوّر، **ويحرسه [PKG-01]**
# الذي يشترط أن يكون لكلّ `id` في `site/data/site.json` فرعُ تغليفٍ هنا. فمن أضاف
# منصّةً إلى الصفحة ولم يبنِها يحمرّ في L0 لا عند الزائر.
#
# ── وصفةُ التغليف مأخوذةٌ من VSCodium لا مخترَعة ──
# `.upstream/build/{linux,windows}/prepare_assets.sh` هي المرجع: مهامُّ gulp نفسُها
# وبالترتيب نفسِه. وما لا نشحنه (‏AppImage ‏· snap ‏· MSI) متروكٌ عمدًا لا سهوًا.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UP="$HERE/.upstream"
DIST="${MIHRAB_DIST:-$HERE/dist}"

. "$HERE/build/lib/pybin.sh"
resolve_py_bin || exit 1

# المنصّةُ تُكشَف كما يكشفها `build.sh` حرفًا بحرف — ومصدرُ ذلك `build.sh --platform`
# لا نسخةٌ ثانيةٌ من المنطق هنا: نسختان تنحرفان بصمتٍ يومَ يتغيّر الكشف، فيُغلَّف
# مخرَجٌ لمنصّةٍ ويُسمّى باسم أخرى.
read -r _PLAT _OUTKV <<<"$(bash "$HERE/build/build.sh" --platform)"
OS_NAME="${_PLAT%%/*}"
VSCODE_ARCH="${_PLAT##*/}"
OUT_NAME="${_OUTKV#out=}"
OUT="$UP/$OUT_NAME"
export VSCODE_ARCH

[[ -d "$OUT" ]] || { echo "❌ لا مخرَجَ بناءٍ في $OUT — شغّل build/build.sh أوّلًا" >&2; exit 1; }
(( $# >= 1 )) || { echo "الاستعمال: $0 <معرّف-أصل> [معرّف-أصل …]" >&2; exit 2; }

# ── الإصدارُ يُقرأ من الهويّة المشحونة لا يُمرَّر ──
# هو ما يراه المستخدمُ في «حول»، وأيُّ مصدرٍ آخرَ يمكن أن ينحرف عنه — فيحمل اسمُ
# الملفّ إصدارًا غيرَ الذي بداخله، وتصير البصمةُ المنشورةُ تصف شيئًا آخر.
APP_PJ="$(find "$OUT" -path '*/[Rr]esources/app/product.json' -print -quit)"
[[ -n "$APP_PJ" ]] || { echo "❌ لم يُعثر على product.json المشحون في $OUT" >&2; exit 1; }
VERSION="$("$PY_BIN" -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['version'])" "$APP_PJ")"
STEM="Mihrab-$VERSION"

mkdir -p "$DIST"

# المعرّفاتُ المسموحة تُقرأ من الصفحة لا تُكتَب هنا: معرّفٌ لا تعرفه الصفحةُ يُنتِج
# أصلًا لا يظهر في الجدول، ومعرّفٌ تعرفه الصفحةُ ولا نعرفه يُنتِج صفًّا رماديًّا.
VALID="$("$PY_BIN" - "$HERE/site/data/site.json" <<'PY'
import json, sys
print(" ".join(p["id"] for p in json.load(open(sys.argv[1], encoding="utf-8"))["platforms"]))
PY
)"
# و`web` أصلٌ خارجَ الجدول: نسخةُ الويب يجلبها نشرُ المحرِّر من الإصدار، ولا يُنزّلها زائرُ الصفحة.
VALID="$VALID web"

# ‏gulp داخل شجرة المنبع: المهامُّ تقرأ `product.json` المرقَّعَ هناك و`../VSCode-*`.
gulp_task() {
  echo "▶ gulp $1 …"
  ( cd "$UP/vscode" && npm run gulp "$1" )
}

# نقلُ ناتجٍ واحدٍ إلى `dist/` باسمِ المانيفست. الصرامةُ مقصودة: صفرُ ملفّاتٍ أو
# أكثرُ من واحدٍ يعني أنّ المهمّةَ غيّرت مخرَجَها — وتخمينُ «الأوّلِ أبجديًّا» هنا
# يشحن حزمةَ بناءٍ سابقٍ بهدوء.
take_one() {
  local glob="$1" dest="$2" n
  # shellcheck disable=SC2086
  n=$(ls -1 $glob 2>/dev/null | wc -l)
  (( n == 1 )) || { echo "❌ تُوقِّع ناتجٌ واحدٌ من «$glob» فوُجد $n" >&2
                    # shellcheck disable=SC2086
                    ls -la $glob 2>/dev/null || true; exit 1; }
  # shellcheck disable=SC2086
  mv $glob "$DIST/$dest"
  echo "   ✅ $dest  ($(du -h "$DIST/$dest" | cut -f1))"
}

want() { [[ " $ASSETS " == *" $1 "* ]]; }

# ── ‏`inno_updater` من VSCodium بنسخةٍ وبصمةٍ مثبَّتتين، لـx64 **وarm64** [UPD-06] ──
# بعد أن يثبّت مثبِّتُ التحديث الملفّاتِ في `_\`، يشغّل `tools\inno_updater.exe` ليبدّلها. ومثبِّتُ VSCodium لا
# يكتب `new_Mihrab.exe`؛ فنسخةُ المنبع (‏0.26.0) تعدّ غيابَه خطأً وتعرض رسالةً تنتظر من يغلقها — والتحديثُ لا يتمّ.
# ونسخةُ VSCodium (‏0.26.1) تنتقل عندها إلى الطريقة التقليديّة وتنجح. و`.upstream/build.sh` يبدّلها لـx64 **وحدَها**
# (‏`install_inno_update.sh` تحت `if VSCODE_ARCH == x64`)، فبقي arm64 على نسخة المنبع: كشفه الاختبارُ الحيّ
# [UPD-05] على عدّاء arm64 — «New executable not found» ثمّ انتظارٌ بلا نهاية.
# والنسختان ثنائيٌّ x86 واحدٌ للمعماريّتين (ويندوز arm64 يشغّله بالمحاكاة كما كان يشغّل نسخة المنبع)، فلا ثنائيَّ
# arm64 يُنتظَر. والبصمةُ مثبَّتة: سكربتُ VSCodium ينزّل بلا تحقّق، وما نشحنه أداةٌ تكتب في مجلّد التثبيت.
# ويُكتب الملفُّ في شجرة المنبع، ثمّ يُنسخ إلى `tools/` كما وصل (‏`copy_inno_updater` أدناه).
# والمستخدمُ على نسخةٍ معطوبةٍ يصله الإصلاح: ‏code.iss يكتب `{app}\tools\` من الحزمة الجديدة **قبل** أن يشغّل الأداة.
# ونسخةٌ حاضرةٌ ببصمةٍ أخرى تُستبدل بالمثبَّتة ويُقال ذلك: إن رفعت VSCodium نسختَها لـx64 فالرفعُ قرارٌ هنا لا صامت.
INNO_UPDATER_VERSION="0.26.1"
INNO_UPDATER_SHA256="7459e6276fd13a303a695ab016a70f8890636c52caec01ee03826c9d9d592991"
sha256_of() { "$PY_BIN" -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$1"; }
install_inno_updater() {
  local dest="$UP/vscode/build/win32/inno_updater.exe" sha="" rc=0
  [[ -f "$dest" ]] && sha="$(sha256_of "$dest")"
  if [[ "$sha" == "$INNO_UPDATER_SHA256" ]]; then
    echo "   ✅ inno_updater $INNO_UPDATER_VERSION حاضرٌ ببصمته"
    return 0
  fi
  [[ -n "$sha" ]] && echo "⚠️  inno_updater الحاضرُ ببصمةٍ غيرِ المثبَّتة ($sha): يُستبدل بـ$INNO_UPDATER_VERSION" >&2
  echo "▶ inno_updater $INNO_UPDATER_VERSION من VSCodium (لـ$VSCODE_ARCH) …"
  # خياراتُ إعادة المحاولة خياراتُ غلاف التغليف [PKG-02]: رشقةُ 429/503 من GitHub لا تُسقط تغليفًا بعد ساعة بناء.
  # ونقلٌ انقطع في منتصفه لا يترك ‎.part‎ بجوار الأداة.
  curl -fsSL --retry 5 --retry-connrefused --retry-delay 10 --retry-max-time 180 -o "$dest.part" \
       "https://github.com/VSCodium/inno-updater/releases/download/v$INNO_UPDATER_VERSION/inno_updater.exe" || rc=$?
  (( rc == 0 )) || { rm -f "$dest.part"; echo "❌ تنزيلُ inno_updater $INNO_UPDATER_VERSION فشل (curl ‏$rc)" >&2; exit "$rc"; }
  sha="$(sha256_of "$dest.part")" || { rm -f "$dest.part"; exit 1; }
  [[ "$sha" == "$INNO_UPDATER_SHA256" ]] || { rm -f "$dest.part"
    echo "❌ بصمةُ inno_updater $INNO_UPDATER_VERSION ليست المثبَّتة: $sha" >&2; exit 1; }
  mv -f "$dest.part" "$dest"
  echo "   ✅ inno_updater $INNO_UPDATER_VERSION ($INNO_UPDATER_SHA256)"
}

# ── ‏`tools/` كما وصلت: الأداةُ ومكتبتُها بلا ختم [SIGN-06] ──
# مهمّةُ gulp في المنبع (‏`vscode-win32-<arch>-inno-updater`) تنسخ الملفّين ثمّ تختم أيقونتَنا على الأداة بـ`rcedit`:
# ثنائيٌّ من VSCodium يُشحن معدَّلًا، خلافَ «ثنائيّاتُ الأطراف الأخرى كما وصلت» (‏docs/سياسة-توقيع-الشيفرة.md).
# والأداةُ لا تُرى (نافذتُها لحظةٌ أثناء التحديث)، فلا شيءَ يُفقد بلا الأيقونة. فيُنسخ الملفّان هنا بلا المهمّة.
# والمكتبةُ (‏vcruntime140.dll) شرطٌ: الأداةُ بلاها لا تبدأ، والتحديثُ لا يتمّ — وغيابُها خطأٌ، لا نسخٌ صامتٌ كـgulp.
copy_inno_updater() {
  local src="$UP/vscode/build/win32" dest="$OUT/tools" f
  mkdir -p "$dest"
  for f in inno_updater.exe vcruntime140.dll; do
    [[ -f "$src/$f" ]] || { echo "❌ لا $f في $src — الأداةُ لا تعمل بلاه" >&2; exit 1; }
    cp -f "$src/$f" "$dest/$f"
  done
}

# وتُقاس الأداةُ **بعد** أن يقرأ المثبِّتُ `tools/` (مهمّةُ ‎user-setup‎ تشغّل Inno Setup): ما فيها عندئذٍ هو ما شُحن،
# فختمٌ يقع بين النسخ والمثبِّت، من أيّ خطوة، يُسقط التغليف. والمكتبةُ حاضرة (بصمتُها تتبع المنبع، فلا تُثبَّت هنا).
verify_inno_tools() {
  local dest="$OUT/tools" sha
  [[ -f "$dest/vcruntime140.dll" ]] || { echo "❌ لا tools/vcruntime140.dll في المثبِّت — الأداةُ لا تبدأ [SIGN-06]" >&2; exit 1; }
  sha="$(sha256_of "$dest/inno_updater.exe")" || exit 1
  [[ "$sha" == "$INNO_UPDATER_SHA256" ]] || {
    echo "❌ tools/inno_updater.exe ببصمةٍ غيرِ المثبَّتة ($sha) — خُتم بعد التنزيل؟ [SIGN-06]" >&2; exit 1; }
  echo "   ✅ tools/: inno_updater $INNO_UPDATER_VERSION كما وصل، وvcruntime140.dll حاضرة"
}

ASSETS=""
for a in "$@"; do
  [[ " $VALID " == *" $a "* ]] || { echo "❌ معرّفُ أصلٍ لا تعرفه صفحةُ التنزيل: $a" >&2
                                    echo "   المسموح: $VALID" >&2; exit 1; }
  ASSETS="$ASSETS $a"
done

# ── وتُنظَّف أصولُ **هذه الدورة** قبل البدء ──
# الفحصُ في نهاية السكربت يقرأ **المجلّد** لا ما وُلِد في هذه الدورة. وفي CI
# المجلّدُ نظيفٌ دائمًا فلا أثر؛ أمّا على جهاز مطوّرٍ يُعيد التغليفَ بالإصدار
# نفسِه، فملفٌّ من دورةٍ سابقةٍ يُرضي الفحصَ بينما الفرعُ الحاليُّ لم يُنتج شيئًا —
# وهو بالضبط ما بُني الفحصُ ليمنعه. ويُحذف بالمعرّف لا بـ`"$DIST/$STEM-"*`: لا يُمسّ
# إلّا ما هذه الدورةُ مسؤولةٌ عن توليده.
for a in $ASSETS; do
  rm -f "$DIST/$STEM-$a."* 2>/dev/null || true
done

# ══════════════════════════ ويندوز ══════════════════════════
if [[ "$OS_NAME" == "windows" ]]; then
  # ‏`tools/` للمثبِّت وحده: الأرشيفُ المحمولُ يستثنيها (‏`-x!tools` أدناه).
  if want win-x64-setup || want win-arm64-setup; then
    install_inno_updater
    copy_inno_updater
  fi

  if want "win-$VSCODE_ARCH-zip"; then
    echo "▶ أرشيفٌ محمول …"
    # ‏`-x!tools` كما يفعل المنبع: أدواتُ المثبِّت ليست جزءًا من النسخة المحمولة.
    ( cd "$OUT" && 7z a -tzip -mx=5 "$DIST/$STEM-win-$VSCODE_ARCH-zip.zip" \
        -x'!'CodeSignSummary'*'.md -x'!'tools './*' -r >/dev/null )
    echo "   ✅ $STEM-win-$VSCODE_ARCH-zip.zip"
  fi

  if want "win-$VSCODE_ARCH-setup"; then
    # **مثبِّتُ المستخدِم لا مثبِّتُ النظام.** الأوّلُ يعمل بلا صلاحيّاتِ مدير،
    # والثاني يرفع نافذةَ UAC على أوّلِ نقرة. وجمهورُ محرابٍ أكثرُه على أجهزةٍ
    # لا يملك عليها الصلاحيّة، ومثبِّتٌ يُرفَض في الثانية الأولى تنزيلٌ ضائع.
    # (‏`win32UserAppId` ومعرّفاه المعماريّان مضبوطةٌ في `product-overrides`.)
    gulp_task "vscode-win32-$VSCODE_ARCH-user-setup"
    verify_inno_tools
    take_one "$UP/vscode/.build/win32-$VSCODE_ARCH/user-setup/*.exe" \
             "$STEM-win-$VSCODE_ARCH-setup.exe"
  fi
fi

# ══════════════════════════ لينكس ══════════════════════════
# **مالكُ الأعضاء المديرُ رقمًا، وبلا عضوِ `./`** [TAR-01]. أوبنتو 24.04 يمنع عزلَ كروميوم بمساحات
# أسماء المستخدم، فيلجأ إلى `chrome-sandbox` ولا يقبله إلّا ملكًا لـroot ببتّ setuid، وإلّا لم يفتح محرابٌ أصلًا.
# وفكُّ الأرشيف بحسابٍ عاديٍّ لا يعطيه ذلك أبدًا، فالعلاجُ الموثَّق في صفحة التنزيل فكُّه بالمدير في ‎/opt‎.
# وبلا هذه الخيارات حمل الأرشيفُ رقمَ حساب عدّاء البناء (‎1001‎)، فيصير ما يُفكّ بالمدير ملكًا لحسابٍ آخرَ
# على جهاز المستخدم، ومنه `chrome-sandbox` ببتّ setuid: يعمل بصلاحيّة ذلك الحساب. وعضوُ `./` يغيّر مالكَ
# المجلّد الذي يُفكّ فيه: فكٌّ بالمدير في المجلّد الشخصيّ كان يقفله على صاحبه. فكلُّ عضوٍ تحت مجلّدٍ واحدٍ
# في الأعلى باسم ‎$3‎ (‏mihrab-linux-x64) [T153]: من فكّه في التنزيلات وجد مجلّدًا لا عشرين ملفًّا مبعثرة. والاسمُ بلا
# رقم إصدار، ففكُّ الأحدث بـtar في المكان نفسِه يبقى في المسار نفسِه (وإذنُ mihrab-sandbox-fix لمسار)، ومديرُ الملفّات يفكّه في مجلّدٍ باسم الأرشيف. و‏`r` و`h` في
# ‎--transform‎ للأسماء والروابط الصلبة، لا أهدافِ الروابط الرمزيّة. و‎--sort=name‎ يرتّب كلَّ مجلّدٍ بالبايتات، فأرشيفان
# من شجرةٍ واحدةٍ متطابقان على أيّ نظام ملفّات. ومن يفكّه بحسابه ينال ملفّاتٍ له كما كان، ويُسقط tar بتَّ setuid.
# وحزمتا deb وrpm تُبنيان من `$OUT` نفسِه لا من هذا الأرشيف، فلا يمسّهما شيءٌ هنا.
# ‏‎$1‎ المجلّدُ، و‎$2‎ الأرشيف، و‎$3‎ اسمُ المجلّد في أعلاه. دالّةً لا سطرًا في الفرع: `tests/static/test_linux_tar.py` يقتطعها ويقيس ما تُخرجه.
# و‎-H‎ لأنّ `find` لا يتبع نقطةَ بدءٍ هي رابطٌ رمزيّ: مجلّدٌ مربوطٌ كان يعطي أرشيفًا فارغًا بخروجٍ سليم.
# و‎--mode=go-w‎ لأنّ في الشجرة ملفّاتٍ 664 (‏81 في ‏ms-vscode.js-debug من تشغيلة 50485238803): فكُّها بالمدير يجعلها
# لمجموعة root فلا يكتب فيها إلّا root، إلّا حيث على ‎/opt‎ ACL افتراضيّ: يرث كلُّ ملفٍّ مدخلَ ‎user:runner:rwx‎ منه،
# وبتّا المجموعة ‎rw-‎ يصيران قناعَه، فيكتب فيه ذلك الحساب (قيس على عدّاء 24.04 في رحلة linux-x64-tar-opt).
# و‎go-w‎ لا يمسّ بتَّ setuid.
pack_linux_tar() {
  [[ -n "$(find -H "$1" -mindepth 1 -maxdepth 1 -print -quit)" ]] \
    || { echo "❌ $1 فارغٌ أو غائب: لا أرشيفَ محمولًا منه [TAR-01]" >&2; return 1; }
  [[ "$3" =~ ^[a-z0-9-]+$ ]] || { echo "❌ اسمُ مجلّد الأرشيف «$3» فيه ما لا يدخل --transform [T153]" >&2; return 1; }
  tar -C "$1" --owner=0 --group=0 --numeric-owner --mode=go-w --sort=name --transform="flags=rh;s|^\.|$3|" -czf "$2" .
}
# وعلاجُ ‎/opt‎ كلُّه قائمٌ على أنّ الشجرةَ تحمل بتَّ setuid (‏gulp-electron يضعه، والمنبعُ يُسقطه في خطّ بنائه
# بـ`chmod u-s`): فإن أسقطه أحدٌ يومًا لم يفتح محرابٌ من ‎/opt‎ ولم يحمرّ شيءٌ قبل الرحلة. والقراءةُ إلى متغيّرٍ
# لا `| grep -q`: ‏grep يخرج عند أوّل تطابق فيموت tar بـSIGPIPE، و‎pipefail‎ يجعل النجاحَ فشلًا.
# وعضوٌ يكتب فيه غيرُ مالكه (عدا الروابط، وأذوناتُها ‎rwxrwxrwx‎ دائمًا) يُرفض: ‎--mode=go-w‎ أعلاه هو ما يمنعه.
# و‏awk يقرأ القائمةَ كلَّها، فلا SIGPIPE، والقصُّ في bash. ويطبع ما بعد الحقول الخمسة الأولى: الاسمُ قد يحمل مسافة.
# و‎--quoting-style=literal‎ لأنّ tar بلغة C يطبع العربيّةَ رموزًا ثُمانيّة، فتُسمّى الملفّاتُ بغير أسمائها.
verify_linux_tar() {
  local line loose
  # ‏[T153] كلُّ عضوٍ تحت المجلّد ‎$2‎، والمجلّدُ نفسُه أوّلُها 755: أذوناتُه من الأرشيف لا من قناع من يفكّه.
  line="$(tar -tvzf "$1" --no-recursion "$2/")" || return 1
  [[ "$line" == "drwxr-xr-x 0/0 "* ]] \
    || { echo "❌ المجلّدُ $2 في أعلى $1 ليس للمدير 755: ${line:-غائب} [T153]" >&2; return 1; }
  loose="$(tar --quoting-style=literal -tzf "$1" | awk -v t="$2/" 'index($0, t) != 1')" || return 1
  [[ -z "$loose" ]] \
    || { echo "❌ في $1 ما ليس تحت $2: ${loose:0:400} [T153]" >&2; return 1; }
  line="$(tar -tvzf "$1" "$2/chrome-sandbox")" || return 1
  [[ "$line" == "-rwsr-xr-x 0/0 "* ]] \
    || { echo "❌ chrome-sandbox في $1 ليس root ببتّ setuid: ${line:-غائب} [TAR-01]" >&2; return 1; }
  loose="$(tar --quoting-style=literal -tvzf "$1" | awk 'substr($1,1,1) != "l" && (substr($1,6,1) == "w" || substr($1,9,1) == "w") { s = $0; for (i = 0; i < 5; i++) sub(/^[^ ]+ +/, "", s); print s }')" || return 1
  [[ -z "$loose" ]] \
    || { echo "❌ في $1 ما يكتب فيه غيرُ مالكه: ${loose:0:400} [TAR-01]" >&2; return 1; }
}

# ‏نسخةُ الأرشيف من الشجرة: ‏`bin/mihrab` فيها يفحص قبل التشغيل هل يُفتح محرابٌ هنا بحاجزه، ويقول لمن فكّه بحسابه
# على أوبنتو 24.04 لماذا لا يُفتح وما يفعل (‏build/lib/tar_sandbox_check.sh). وحزمتا deb وrpm تُبنيان من `$OUT`
# بعد هذا، فلا يُمسّ: النسخةُ روابطُ صلبةٌ إليه (‎cp -al‎، بلا نسخ مئات الميغابايتات)، و`bin/mihrab` فيها يُحذف
# ثمّ يُكتب ملفًّا جديدًا. والكتابةُ فوقه بلا حذفٍ تكتب في ملفّ `$OUT` نفسِه عبر الرابط، فالفرعُ يقيس بصمتَه قبل وبعد.
# ‏‎$1‎ الشجرة، و‎$2‎ النسخةُ (تُحذف إن وُجدت)، و‎$3‎ الفحصُ مُصيَّرًا. والفحصُ بعد سطر `ELECTRON=` الوحيد: قبله لا
# ‏`$ELECTRON` الذي يُسأل عن ملفّ AppArmor، وبعده يبدأ التشغيل. و‎"$1/."‎ لا ‎"$1"‎: شجرةٌ هي رابطٌ رمزيّ
# ‏(‏`pack_linux_tar` يقبلها بـ‎-H‎) كان ‎cp -a‎ ينسخ الرابطَ نفسَه، فيحذف `rm` أدناه `bin/mihrab` من الشجرة.
# ويقف إن لم يجد السطرَ مرّةً واحدةً بالضبط، أو بقي رمزُ عنوان، أو لم يُقرأ السكربتُ بـ`sh -n`. ‏`tests/static/test_linux_tar.py` يقتطعها ويقيسها.
stage_linux_tar() {
  local anchor='ELECTRON="$VSCODE_PATH/' n
  n="$(awk -v a="$anchor" 'index($0, a) == 1 { n++ } END { print n + 0 }' "$1/bin/mihrab")" || return 1
  [[ "$n" == 1 ]] || { echo "❌ سطرُ ${anchor} في $1/bin/mihrab ‏${n} مرّة لا مرّةً واحدة [TAR-01]" >&2; return 1; }
  ! grep -qE '@@[A-Za-z_|]+@@' "$3" || { echo "❌ رمزُ عنوانٍ باقٍ في $3 [TAR-01]" >&2; return 1; }
  rm -rf "$2"
  mkdir "$2" && cp -al "$1/." "$2/" && chmod 755 "$2" || return 1
  rm "$2/bin/mihrab"
  awk -v a="$anchor" -v snip="$3" '{ print } index($0, a) == 1 { while ((getline l < snip) > 0) print l }' \
    "$1/bin/mihrab" > "$2/bin/mihrab" || return 1
  chmod 755 "$2/bin/mihrab"
  sh -n "$2/bin/mihrab" || { echo "❌ $2/bin/mihrab لا يُقرأ بـsh بعد إدراج الفحص [TAR-01]" >&2; return 1; }
}

# ‏[T238] ‏`اقرأني.txt` في مجلّد الأرشيف: من فكّه ونقر الملفَّ `mihrab` نفسَه لا يرى شيئًا (لا يمرّ بفحص `bin/mihrab`)،
# فيجد هنا كيف يشغّله وأمرَ ‎/opt‎ باسم الأرشيف نفسِه. ‏‎$1‎ القالبُ مُصيَّرًا (‏build/lib/tar_readme.txt)، و‎$2‎ النسخة،
# و‎$3‎ اسمُ الأرشيف. والأمرُ في القالب هو أمرُ الصفحة (‏`_tar_opt_install` في site/sitegen/pages.py)، ويقارنهما
# ‏`tests/static/test_linux_tar.py`. ويقف إن بقي في الناتج ‎{{‎ أو رمزُ عنوان، أو كان في ‎$3‎ ما لا يدخل sed.
readme_linux_tar() {
  local out="$2/اقرأني.txt"
  # ‏الاسمُ يدخل sed بديلًا: حرفٌ من ‎| & \‎ يكسره، فلا يُقبل إلّا اسمٌ من هذه الحروف. و‎rm‎ قبل الكتابة: المرحلةُ
  # روابطُ صلبة إلى ‎$OUT‎، فلو كان فيه ملفٌّ بهذا الاسم لكتب ‎>‎ فيه هو.
  [[ "$3" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "❌ اسمُ الأرشيف «$3» فيه ما لا يدخل sed [T238]" >&2; return 1; }
  rm -f "$out"
  sed "s|{{tar}}|$3|g" "$1" > "$out" || return 1
  ! grep -qE '\{\{|@@[A-Za-z_|]+@@' "$out" || { echo "❌ في $out ما لم يُستبدل [T238]" >&2; return 1; }
  chmod 644 "$out"
}

# ‏[T150] ‏`mihrab-sandbox-fix` في أعلى النسخة (‏build/lib/tar_sandbox_fix.sh): من فكّ الأرشيفَ بحسابه على أوبنتو 24.04
# يكتب به لمحراب في ذلك المسار ملفَّ AppArmor فيُفتح هناك، بلا نقلٍ إلى ‎/opt‎. ‏‎$1‎ الأداة، و‎$2‎ النسخة. ‏[T152] وبصمةُ
# `chrome-sandbox` في النسخة تُكتب فيها: ما سواه لا تعطيه بتَّ setuid. و‎rm‎ قبل
# النسخ كـ`readme_linux_tar`: المرحلةُ روابطُ صلبة إلى ‎$OUT‎. ويقف إن لم تُقرأ بـ`sh -n`.
# ‏[T926] و‎$3‎ أيقونةُ محراب، تصير ‎mihrab.png‎ بجانبها للمدخل الذي تضعه في قائمة التطبيقات: هي أيقونةُ حزمة deb، و‎code-icon.svg‎ في
# الحزمة يبدأ بتعليقٍ طويلٍ فلا تعرفه GNOME صورةً (قيس: مدخلٌ بلا أيقونة).
fix_linux_tar() {
  local out="$2/mihrab-sandbox-fix" sha
  sh -n "$1" || { echo "❌ $1 لا يُقرأ بـsh [T150]" >&2; return 1; }
  sha="$(sha256sum < "$2/chrome-sandbox")" || return 1
  rm -f "$out"
  sed "s|{{helper_sha}}|${sha%% *}|" "$1" > "$out" || return 1
  grep -qx "_fix_helper='[0-9a-f]\{64\}'" "$out" || { echo "❌ بصمةُ chrome-sandbox لم تُكتب في $out [T152]" >&2; return 1; }
  chmod 755 "$out"
  [[ "$(head -c 4 "$3" | tail -c 3)" == PNG ]] || { echo "❌ الأيقونةُ $3 ليست PNG [T926]" >&2; return 1; }
  rm -f "$2/mihrab.png"
  cp "$3" "$2/mihrab.png" && chmod 644 "$2/mihrab.png"
}

if [[ "$OS_NAME" == "linux" ]]; then
  if want "linux-$VSCODE_ARCH-tar"; then
    echo "▶ أرشيفٌ محمول …"
    TAR_STAGE="$UP/.mihrab-tar-stage"
    TAR_CHECK="$UP/.mihrab-tar-sandbox-check.sh"
    "$PY_BIN" "$HERE/build/lib/urls.py" render "$HERE/build/lib/tar_sandbox_check.sh" "$TAR_CHECK"
    BIN_SHA="$(sha256_of "$OUT/bin/mihrab")"
    stage_linux_tar "$OUT" "$TAR_STAGE" "$TAR_CHECK"
    [[ "$(sha256_of "$OUT/bin/mihrab")" == "$BIN_SHA" ]] \
      || { echo "❌ $OUT/bin/mihrab تغيّر: حزمتا deb وrpm تُبنيان منه [TAR-01]" >&2; exit 1; }
    TAR_README="$UP/.mihrab-tar-readme.txt"
    "$PY_BIN" "$HERE/build/lib/urls.py" render "$HERE/build/lib/tar_readme.txt" "$TAR_README"
    readme_linux_tar "$TAR_README" "$TAR_STAGE" "$STEM-linux-$VSCODE_ARCH-tar.tar.gz"
    fix_linux_tar "$HERE/build/lib/tar_sandbox_fix.sh" "$TAR_STAGE" "$HERE/assets/branding/logo/mihrab-mark-color-1024.png"
    pack_linux_tar "$TAR_STAGE" "$DIST/$STEM-linux-$VSCODE_ARCH-tar.tar.gz" "mihrab-linux-$VSCODE_ARCH"
    verify_linux_tar "$DIST/$STEM-linux-$VSCODE_ARCH-tar.tar.gz" "mihrab-linux-$VSCODE_ARCH"
    rm -rf "$TAR_STAGE" "$TAR_CHECK" "$TAR_README"
    echo "   ✅ $STEM-linux-$VSCODE_ARCH-tar.tar.gz"
  fi

  # ── ‏`curl` يعيد المحاولة ويفشل بصوتٍ أثناء مهامّ دبيان وردهات [PKG-02] ──
  # المنبعُ يجلب `dpkg-shlibdeps.pl` و`sysroots.json` من raw.githubusercontent.com بـ`curl` بلا
  # ‏`-f` ولا إعادة محاولة، فحين ردّ الخادمُ ‎429‎ حُفظت صفحةُ الخطأ سكربتًا وانهار perl عليها
  # (‏#43، مرّتين). فغلافٌ لـ`curl` أوّلَ `PATH` لهذه المهامّ وحدَها — العلّةُ والاحتياطُ في
  # ‏`build/lib/curl_shim.sh`، ويحرسه `tests/static/test_curl_shim.sh`. ولا يُرقَّع المنبع.
  # ويُبنى فقط إن طُلبت حزمةُ دبيان أو ردهات: عطبٌ فيه لا يُسقط الأرشيفَ المحمول.
  if want "linux-$VSCODE_ARCH-deb" || want "linux-$VSCODE_ARCH-rpm"; then
    MIHRAB_REAL_CURL="$(command -v curl)" || { echo "❌ curl غيرُ موجود — تغليفُ دبيان وردهات يحتاجه" >&2; exit 1; }
    export MIHRAB_REAL_CURL
    CURL_SHIM="$(mktemp -d)"
    trap 'rm -rf "$CURL_SHIM"' EXIT
    cp "$HERE/build/lib/curl_shim.sh" "$CURL_SHIM/curl"
    chmod +x "$CURL_SHIM/curl"
    "$CURL_SHIM/curl" --version >/dev/null || { echo "❌ غلافُ curl لا يعمل (curl ≥ 7.52 لـ--retry-connrefused)" >&2; exit 1; }
  fi

  if want "linux-$VSCODE_ARCH-deb"; then
    PATH="$CURL_SHIM:$PATH" gulp_task "vscode-linux-$VSCODE_ARCH-prepare-deb"
    PATH="$CURL_SHIM:$PATH" gulp_task "vscode-linux-$VSCODE_ARCH-build-deb"
    take_one "$UP/vscode/.build/linux/deb/*/deb/*.deb" \
             "$STEM-linux-$VSCODE_ARCH-deb.deb"
  fi

  if want "linux-$VSCODE_ARCH-rpm"; then
    PATH="$CURL_SHIM:$PATH" gulp_task "vscode-linux-$VSCODE_ARCH-prepare-rpm"
    PATH="$CURL_SHIM:$PATH" gulp_task "vscode-linux-$VSCODE_ARCH-build-rpm"
    take_one "$UP/vscode/.build/linux/rpm/*/*.rpm" \
             "$STEM-linux-$VSCODE_ARCH-rpm.rpm"
  fi
fi

# ══════════════════════════ macOS ══════════════════════════
if [[ "$OS_NAME" == "osx" ]]; then
  if want "mac-$VSCODE_ARCH"; then
    # ── توقيعٌ مؤقّتٌ (ad-hoc) قبل الأرشفة ──
    # لا شهادةَ مطوّرٍ من آبل بعد، ولا نَعِد بواحدة. لكنّ الفرقَ بين ثنائيٍّ
    # **موقَّعٍ مؤقّتًا** وثنائيٍّ **بلا توقيعٍ البتّة** هو الفرقُ بين رسالتين:
    #
    #   بلا توقيع  ⇒ «محراب تالف ولا يمكن فتحه. انقله إلى سلّة المهملات»
    #   مؤقّتًا     ⇒ «لا يمكن فتحه لأنّ المطوّرَ غير موثَّق»  + زرٌّ في لوحة الأمان
    #
    # الأولى رسالةُ **عطب**: تقول إنّ الملفَّ خرب، وهو سليم، وآخرُ ما يراه
    # المستخدمُ من محراب. والثانية رسالةُ **سياسة**: تقول إنّنا لسنا في سجلّ
    # آبل، وهذا صحيحٌ ومكتوبٌ على صفحة التنزيل. ولا زرَّ للأولى أصلًا.
    #
    # وعلى Apple Silicon ليست تجميلًا: النواةُ **ترفض تنفيذ** ثنائيٍّ arm64 بلا
    # أيّ توقيع. فبلا هذه الخطوة لا يُقلِع بناءُ ماك عند أحدٍ إطلاقًا.
    #
    # ⚠️ **و`--deep` يمسح استحقاقاتِ إلكترون**، وفيها `allow-jit`. وهي لا تلزم
    # ما دام `--options runtime` غائبًا (بلا وقتِ تشغيلٍ مُقسَّى الـJIT مسموحٌ
    # افتراضًا). **فمن أضاف `--options runtime` لاحقًا دون `--entitlements`
    # قتل مصيِّرَ الصفحات كلَّه** — وذلك عطبٌ يظهر عند المستخدم لا في البناء.
    #
    # ⏳ وتُستبدَل بتوقيعٍ حقيقيٍّ وتوثيقٍ (notarization) يومَ تتوفّر الشهادة —
    # ويُحذَف عندها قسمُ «أوّلُ تشغيل» من صفحة التنزيل.
    _APP="$(find "$OUT" -maxdepth 1 -name '*.app' -print -quit)"
    [[ -n "$_APP" ]] || { echo "❌ لا حزمةَ .app في $OUT" >&2; exit 1; }
    echo "▶ توقيعٌ مؤقّت …"
    # ‏`--force` لازمٌ: إلكترون يصل موقَّعًا سلفًا بتوقيعٍ لا يخصّنا.
    codesign --force --deep --sign - "$_APP"       || { echo "❌ فشل التوقيعُ المؤقّت — البناءُ لن يُقلِع على Apple Silicon" >&2; exit 1; }
    codesign --verify --deep --strict "$_APP"       || { echo "❌ التوقيعُ لا يجتاز التحقّق" >&2; exit 1; }
    echo "   ✅ موقَّعٌ مؤقّتًا: $(basename "$_APP")"

    echo "▶ أرشيفٌ …"
    # ‏`zip -y` يحفظ الوصلاتِ الرمزيّة كما هي: حزمةُ `.app` مليئةٌ بها (الأُطُر
    # ونسخُها)، واتّباعُها يضاعف الحجمَ **ويكسر توقيعَ الحزمة**.
    ( cd "$OUT" && zip -qry "$DIST/$STEM-mac-$VSCODE_ARCH.zip" . )
    echo "   ✅ $STEM-mac-$VSCODE_ARCH.zip"
  fi
fi

# ══════════════════════ نسخةُ الويب [WEB-11] ══════════════════════
# الشجرةُ الثابتة (‏`vscode-web`) لا تخرج في `$OUT`، فلا يحملها أثرُ البناء: تُحزَم هنا أصلًا
# في الإصدار، وينشرها المضيفُ الثابتُ من هناك. فنسخةُ الويب هي نسخةُ المكتب نفسُها.
# ‏`--verify` أوّلًا: أرشيفٌ من شجرةٍ لم تُعرَّب أو بقيت فيها صفحةُ مضيفٍ قديمة يُنشَر كما هو.
# والحدودُ قبل الرفع (‏`build/lib/web_tree.py`): ملفٌّ فوق حدّ المضيف يُرفض عند النشر بعد أن
# صار الإصدارُ عامًّا. والأرشيفُ حتميٌّ بالأداة نفسِها، والمصفوفةُ تطلبه من لينكس x64 وحده.
if want web; then
  WEB="$UP/vscode-web"
  [[ -d "$WEB" ]] || { echo "❌ لا شجرةَ ثابتةً في $WEB — بُني بـMIHRAB_BUILD_WEB=no؟" >&2; exit 1; }
  "$PY_BIN" "$HERE/build/patch_web_host.py" --verify "$WEB" \
    || { echo "❌ الشجرةُ الثابتةُ لا تجتاز تحقّقَ صفحة المضيف — لا تُحزَم" >&2; exit 1; }
  echo "▶ نسخةُ الويب …"
  "$PY_BIN" "$HERE/build/lib/web_tree.py" pack "$WEB" "$DIST/$STEM-web.tar.gz" || exit 1
fi

# ── وكلُّ أصلٍ طُلِب قد وُلِد فعلًا ──
# بلا هذا يخرج السكربتُ بـ0 و`dist/` فارغة، فيرفع `upload-artifact` لا شيء
# **والسيرُ أخضر**، وتَعِد صفحةُ التنزيل بملفٍّ لا وجودَ له. ويقع ذلك بأسبابٍ
# ثلاثة: معماريّةٌ مخالفة (المُغلِّفُ كُشِف على x64 والبناءُ arm64) · فرعٌ عُطِّل
# بغير `want` · معرّفٌ بلا فرع. و[PKG-01] يقيس النصَّ لا التشغيل، فهذه هي
# الطبقةُ الوحيدةُ التي تمسكها — ولذلك يشترط ذلك الحارسُ بقاءَ هذا الفحص.
_missing=""
for a in $ASSETS; do
  compgen -G "$DIST/$STEM-$a."* >/dev/null || _missing="$_missing $a"
done
if [[ -n "$_missing" ]]; then
  echo "❌ طُلِبَ تغليفُها ولم يُولَد لها ملفّ:$_missing" >&2
  echo "   المنصّةُ المكشوفة: $OS_NAME/$VSCODE_ARCH · المخرَج: $OUT_NAME" >&2
  echo "   إن كان الهدفُ معماريّةً أخرى فصرِّح بـMIHRAB_ARCH قبل التغليف." >&2
  exit 1
fi

echo
echo "📦 في $DIST:"
ls -lh "$DIST"
