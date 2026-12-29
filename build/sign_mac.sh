#!/usr/bin/env bash
# توقيعُ حزمة ماك قبل أرشفتها [MAC-SIGN]. يناديه `build/package_assets.sh` بمسار `.app`.
#
#   build/sign_mac.sh <مسار-الحزمة.app>      # يوقّع بالطريقة التي يختارها `MIHRAB_MAC_SIGN`
#   build/sign_mac.sh --plan                 # يطبع الطريقةَ وحدها ويخرج — يعمل على أيّ نظام
#
# ── طريقتان، والاختيارُ صريحٌ لا مُستنتَج ──
#   ‏`MIHRAB_MAC_SIGN` فارغٌ أو `adhoc` ⇒ توقيعٌ مؤقّت: كلُّ دفعةٍ وكلُّ طلبِ دمج، والنسخُ المتفرّعة — والإصدارُ
#                                     نفسُه ما دام سيرُه لا يضبط المتغيّر.
#   ‏`MIHRAB_MAC_SIGN=developer-id`  ⇒ شهادةُ Developer ID + وقتُ تشغيلٍ مُقسًّى + توثيقُ آبل + ختم.
#
# لماذا لا يُستنتَج من حضور الأسرار: حضورُها يعني أنّ المستودعَ يملك شهادة، لا أنّ **هذا** البناءَ يُنشَر.
# والتوثيقُ دقائقُ إلى ساعةٍ في كلّ وظيفة، وكلُّ إرسالٍ يُسجَّل عند آبل باسم صاحب الحساب — فالتوقيعُ
# الحقيقيُّ للإصدار وحده، كما في سير SignPath لويندوز. وطلبُه بلا أسرارٍ **خطأ** لا رجوعٌ صامتٌ إلى
# المؤقّت: إصدارٌ يُنشَر بتوقيعٍ مؤقّتٍ ظنًّا أنّه موثَّقٌ هو ما يمنعه هذا الملف.
#
# ── المرجع ──
# ‏`.upstream/build/osx/prepare_assets.sh` في VSCodium: سلسلةُ مفاتيحَ مؤقّتة، و`vscode/build/darwin/sign.ts`
# (ملفّاتُ الاستحقاقات لكلّ مساعد، ووقتُ التشغيل المُقسّى)، ثمّ `notarytool` فـ`stapler`. والفرقُ عندنا:
# مفتاحُ App Store Connect بدل كلمةِ مرورِ التطبيق — يُلغى وحدَه دون مسّ حساب Apple ID، ولا يمرّ بالتحقّق
# الثنائيّ؛ والحالةُ تُقرأ من JSON لا من رمز الخروج؛ وGatekeeper يُسأل بعد الختم؛ وأسماءُ «Visual Studio
# Code» في نصوص الأذونات تصير «Mihrab» قبل التوقيع.
#
# ── الشهادة ──
# ملفُّ p12 يحمل المفتاحَ والشهادةَ **والوسيطَ** «Developer ID Certification Authority G2»: بلا الوسيط لا يجد
# ‏`find-identity -v` هويّةً صالحة. ويُصدَّر بتشفيرٍ قديم (‏`-keypbe PBE-SHA1-3DES -certpbe PBE-SHA1-3DES
# -macalg sha1` في OpenSSL 3): ‏`security import` لا يقرأ الافتراضَ الجديد («MAC verification failed»).
#
# ── ما يُقاس وأين ──
# الحارسُ (‏tests/static/lint_checks/build/sign_mac_sh.py) يشغّل هذا السكربتَ كلَّه على أيّ نظامٍ بأدواتِ ماك
# بديلة، ويقيس: أنّ كلَّ فشلٍ يُسقط البناء، وأنّ الختمَ يسبق Gatekeeper، وأن لا سرَّ في المخرجات. وما لا تقيسه
# البدائلُ — آبل نفسُها وأذوناتُ الملفّات — يُقاس أوّلَ مرّةٍ في تشغيلٍ تجريبيٍّ لسير الإصدار على عدّاء ماك
# بالأسرار الحقيقيّة. وإن كان Gatekeeper معطّلًا على العدّاء فالمقيسُ هناك شرطُ notarized في التوقيع، ويُسأل
# Gatekeeper الحقيقيّ بتنزيل الأرشيف على جهازٍ نظيف.
set -euo pipefail
# لا تتبّعَ للأوامر ولو ورثه السكربتُ من بيئته (‏SHELLOPTS=xtrace): فحصُ الأسرار أدناه يُوسِّع قيمَها، والتتبّعُ
# يطبعها في السجلّ — وأسطرٌ بعدُ تحمل كلماتِ مرور.
set +x

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UP="$HERE/.upstream"

# الأسرارُ بأسمائها في إعدادات المستودع. تُذكر أسماؤها في الرسائل، ولا تُطبع قيمُ السرّيّة منها أبدًا (الشهادةُ
# وكلمتُها ومفتاحُ آبل). ومعرّفُ الفريق ليس سرًّا: يُطبع ليُقرأ الخطأ.
SECRETS=(MACOS_CERT_P12_BASE64 MACOS_CERT_PASSWORD APPLE_API_KEY_P8 APPLE_API_KEY_ID APPLE_API_ISSUER_ID APPLE_TEAM_ID)

# ‏`plan` يقرّر وحده ولا يلمس شيئًا: يطبع `adhoc` أو `developer-id`، أو يسقط بأسماء ما ينقص.
plan() {
  case "${MIHRAB_MAC_SIGN:-adhoc}" in
    adhoc) echo adhoc ;;
    developer-id)
      local missing="" s
      for s in "${SECRETS[@]}"; do
        [[ -n "${!s:-}" ]] || missing="$missing $s"
      done
      if [[ -n "$missing" ]]; then
        echo "❌ طُلب توقيعُ Developer ID وتنقص أسرار:$missing" >&2
        echo "   لا رجوعَ إلى التوقيع المؤقّت: هذا بناءٌ للنشر، وحزمةٌ غيرُ موثَّقةٍ فيه عطب." >&2
        echo "   أضِفها في إعدادات المستودع (Secrets › Actions)، أو أزِل MIHRAB_MAC_SIGN من السير إن لم يكن هذا إصدارًا." >&2
        return 1
      fi
      echo developer-id ;;
    *)
      echo "❌ MIHRAB_MAC_SIGN=«${MIHRAB_MAC_SIGN}» غيرُ معروف: adhoc أو developer-id" >&2
      return 2 ;;
  esac
}

if [[ "${1:-}" == "--plan" ]]; then
  plan
  exit $?
fi

(( $# == 1 )) || { echo "الاستعمال: $0 <مسار-الحزمة.app> | --plan" >&2; exit 2; }
APP="$1"
[[ -d "$APP" && "$APP" == *.app ]] || { echo "❌ ليس حزمةَ .app: $APP" >&2; exit 1; }
# الأسرارُ تبقى قيمًا في هذا السكربت ولا تُورَّث لأيّ أمرٍ يشغّله، على الطريقين ومن هنا قبل أيّ أمر: لا لـnode
# وحزمِ npm التي يحمّلها sign.ts، ولا لـpython وxcrun وغيرهما. ‏codesign وnotarytool يأخذان ما يحتاجانه من
# سلسلة المفاتيح ومن ملفّ المفتاح. وما قبل هذا السكربت (خطوةُ البناء كلُّها) على سير الإصدار، لا هنا.
export -n "${SECRETS[@]}"
MODE="$(plan)"

# ══════════════════════ التوقيعُ المؤقّت (ad-hoc) ══════════════════════
# الفرقُ بين ثنائيٍّ **موقَّعٍ مؤقّتًا** وثنائيٍّ **بلا توقيعٍ البتّة** هو الفرقُ بين رسالتين:
#
#   بلا توقيع  ⇒ «محراب تالف ولا يمكن فتحه. انقله إلى سلّة المهملات»
#   مؤقّتًا     ⇒ «لا يمكن فتحه لأنّ المطوّرَ غير موثَّق»  + زرٌّ في لوحة الأمان
#
# الأولى رسالةُ **عطب**: تقول إنّ الملفَّ خرب، وهو سليم، وآخرُ ما يراه المستخدمُ من محراب. والثانية رسالةُ
# **سياسة**: تقول إنّنا لسنا في سجلّ آبل، وهذا صحيحٌ ومكتوبٌ على صفحة التنزيل. ولا زرَّ للأولى أصلًا.
# وعلى Apple Silicon ليست تجميلًا: النواةُ **ترفض تنفيذ** ثنائيٍّ arm64 بلا أيّ توقيع.
#
# ⚠️ **إعادةُ التوقيع (`--force`) بلا `--entitlements` تمسح استحقاقاتِ إلكترون**، و`--deep` يمدّها إلى
# المساعدات، وفيها `allow-jit`. وهي لا تلزم ما دام `--options runtime` غائبًا (بلا وقتِ تشغيلٍ مُقسًّى الـJIT
# مسموحٌ افتراضًا). **فمن أضاف `--options runtime` هنا دون `--entitlements` قتل مصيِّرَ الصفحات كلَّه.**
# والتقسيةُ مكانُها طريقُ Developer ID أدناه، بملفّاتها.
if [[ "$MODE" == adhoc ]]; then
  echo "▶ توقيعٌ مؤقّت (MIHRAB_MAC_SIGN غيرُ developer-id) …"
  # ‏`--force` لازمٌ: إلكترون يصل موقَّعًا سلفًا بتوقيعٍ لا يخصّنا.
  codesign --force --deep --sign - "$APP"   || { echo "❌ فشل التوقيعُ المؤقّت — البناءُ لن يُقلِع على Apple Silicon" >&2; exit 1; }
  codesign --verify --deep --strict "$APP"   || { echo "❌ التوقيعُ لا يجتاز التحقّق" >&2; exit 1; }
  echo "   ✅ موقَّعٌ مؤقّتًا: $(basename "$APP")"
  exit 0
fi

# ══════════════════════ Developer ID + توثيقُ آبل ══════════════════════
. "$HERE/build/lib/pybin.sh"
resolve_py_bin || exit 1

# ‏`sign.ts` يبني المسارَ بنفسه: ‏`<buildDir>/VSCode-darwin-<arch>/<nameLong>.app`. فإن كانت الحزمةُ في غيره
# وقّع شيئًا آخرَ أو لا شيء — يُقارَن قبل البدء لا بعد ساعة.
: "${VSCODE_ARCH:?VSCODE_ARCH غيرُ مضبوط}"
# ‏universal لا يُبنى عندنا، وsign.ts لا يكتب فيه نصوصَ الأذونات (يأخذها من نسخة x64)، فيُزيل `plutil -remove`
# أدناه مفتاحين لا يعيدهما أحد: لا يعرض ماك طلبَ الأتمتة، وتفشل الإضافاتُ التي تحتاجه بصمت.
[[ "$VSCODE_ARCH" != universal ]] || { echo "❌ universal غيرُ مدعومٍ في build/sign_mac.sh (نصوصُ الأذونات تُفقد)" >&2; exit 1; }
NAME_LONG="$("$PY_BIN" -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['nameLong'])" "$UP/vscode/product.json")"
EXPECT="$UP/VSCode-darwin-$VSCODE_ARCH/$NAME_LONG.app"
[[ "$(cd "$APP" && pwd -P)" == "$(cd "$EXPECT" 2>/dev/null && pwd -P)" ]] \
  || { echo "❌ sign.ts يوقّع $EXPECT والحزمةُ المطلوبة $APP" >&2; exit 1; }

# كلُّ ما يُكتب من الأسرار يُكتب في WORK، بأذوناتٍ لصاحبه وحده (‏umask في قوقعةٍ فرعيّةٍ حول الكتابة وحدها:
# لو سرى على السكربت كلِّه لخرجت ملفّاتٌ تُكتب **داخل الحزمة** — Info.plist وملفّاتُ التوقيع — لصاحبها وحده،
# فلا يفتح محرابَ مستخدمٌ آخرُ على الجهاز). ويُمحى ذلك كلُّه على أيّ خروج.
OLD_KEYCHAINS="$(security list-keychains -d user | xargs)"
WORK="$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/mihrab-sign.XXXXXX")"
KEYCHAIN="$WORK/buildagent.keychain"    # الاسمُ الذي يطلبه sign.ts تحت AGENT_TEMPDIRECTORY
SIGN_TS="$UP/vscode/build/darwin/sign-mihrab.ts"
# ‏bash 3.2 على ماك: خطأُ توسيعٍ قاتل (متغيّرٌ غيرُ معرّفٍ مع set -u) يصل إلى الفخّ و`$?` صفر، فيخرج السكربتُ
# بحالة آخر أمرٍ في التنظيف: 0، والسقوطُ نجاحٌ يكمل بعده التغليف. فلا يُوثَق بـ`$?` وحده: يُعدّ النجاحُ
# في آخر السكربت، وما لم يبلغه فهو فشل [SH-03].
SIGN_DONE=0
cleanup() {
  local rc=$?
  # shellcheck disable=SC2086
  security list-keychains -d user -s $OLD_KEYCHAINS >/dev/null 2>&1 || true
  security delete-keychain "$KEYCHAIN" >/dev/null 2>&1 || true
  rm -f "$SIGN_TS"
  rm -rf "$WORK"
  (( SIGN_DONE )) || exit $(( rc ? rc : 1 ))
}
trap cleanup EXIT
chmod 700 "$WORK"

echo "▶ سلسلةُ مفاتيحَ مؤقّتة …"
KC_PASS="$(openssl rand -hex 24)"
security create-keychain -p "$KC_PASS" "$KEYCHAIN"
security set-keychain-settings -lut 21600 "$KEYCHAIN"
security unlock-keychain -p "$KC_PASS" "$KEYCHAIN"
# shellcheck disable=SC2086
security list-keychains -d user -s "$KEYCHAIN" $OLD_KEYCHAINS
( umask 077; printf '%s' "$MACOS_CERT_P12_BASE64" | base64 --decode > "$WORK/cert.p12" )
# كلمتا المرور (كلمةُ الشهادة وكلمةُ السلسلة) في وسائط security: لا يقرأ `security import` الكلمةَ من الدخل
# بلا سؤالٍ تفاعليّ. يُقبل هذا على عدّاء GitHub المستضاف (آلةٌ لكلّ مهمّةٍ تُمحى بعدها، ولا مستخدمَ غيرُنا
# يرى قائمةَ العمليّات)، فلا يُشغَّل هذا الطريق على عدّاءٍ مشترَكٍ أو ذاتيّ الاستضافة — شرطٌ على سير الإصدار لا يفحصه هذا السكربت.
security import "$WORK/cert.p12" -k "$KEYCHAIN" -P "$MACOS_CERT_PASSWORD" -T /usr/bin/codesign >/dev/null
security set-key-partition-list -S apple-tool:,apple:,codesign: -s -k "$KC_PASS" "$KEYCHAIN" >/dev/null
rm -f "$WORK/cert.p12"

# هويّةٌ واحدةٌ من نوع Developer ID Application ولفريقنا: شهادةُ «Apple Development» تُوقّع ولا تُوثَّق،
# وشهادةُ فريقٍ آخرَ تُوثَّق باسمه، وهويّتان للفريق نفسِه اختيارٌ أعمى بينهما.
IDS="$(security find-identity -v -p codesigning "$KEYCHAIN" | grep -F "Developer ID Application:" | grep -F "($APPLE_TEAM_ID)" || true)"
if (( $(printf '%s' "$IDS" | grep -c . || true) != 1 )); then
  echo "❌ المطلوب هويّةُ Developer ID Application واحدةٌ للفريق ${APPLE_TEAM_ID}، وفي الشهادة:" >&2
  # بلا ‎-v‎ تظهر الهويّاتُ غيرُ الصالحة وسببُها (وسيطٌ ناقص، شهادةٌ منتهية). لا سرَّ فيها.
  security find-identity -p codesigning "$KEYCHAIN" >&2 || true
  exit 1
fi
CODESIGN_IDENTITY="$(printf '%s' "$IDS" | grep -oE '[0-9A-F]{40}' | head -n 1)"
echo "   ✅ $(printf '%s' "$IDS" | sed -E 's/^.*"(.*)".*$/\1/')"

# ── نصوصُ الأذونات باسم محراب ──
# ‏sign.ts يكتب في Info.plist ما يراه المستخدمُ حين يطلب تطبيقٌ الميكروفونَ أو الكاميرا: «An application
# in Visual Studio Code wants to use …». والتعديلُ بعد التوقيع يكسره، فتُعدَّل نسخةٌ من sign.ts **قبله**،
# بجانب الأصل (يقرأ مساراتِه من موضعه)، وتُحذف على الخروج. ولا يبقى «Visual Studio Code» في النسخة:
# صيغةٌ جديدةٌ في المنبع تُسقط البناءَ هنا لا تُشحن.
# والاسمُ لاتينيّ «Mihrab» عمدًا لا «محراب»: الجملةُ إنجليزيّة، وكلمةٌ عربيّةٌ فيها تخلط الاتّجاهين في نافذةِ
# نظامٍ لا نتحكّم في عرضها؛ وهو الاسمُ اللاتينيّ نفسُه في ‏`ProductName` مثبِّتَي ويندوز [SIGN-02]. وتعريبُ الجملة كلِّها
# (‏ar.lproj/InfoPlist.strings) عملٌ مستقلّ.
"$PY_BIN" - "$UP/vscode/build/darwin/sign.ts" "$SIGN_TS" <<'PY'
import sys
src = open(sys.argv[1], encoding="utf-8").read()
n = src.count("in Visual Studio Code wants")
if n == 0:
    sys.exit("❌ sign.ts بلا «in Visual Studio Code wants» — تغيّرت نصوصُ الأذونات في المنبع")
out = src.replace("in Visual Studio Code wants", "in Mihrab wants")
if "Visual Studio Code" in out:
    sys.exit("❌ بقي «Visual Studio Code» في sign.ts بعد الاستبدال — صيغةٌ جديدة")
open(sys.argv[2], "w", encoding="utf-8").write(out)
print(f"   ✅ نصوصُ الأذونات باسم Mihrab ({n})")
PY

# ‏sign.ts يُدرج مفتاحين بـ`plutil -insert`، وهو يسقط إن وُجد المفتاح: محاولةٌ ثانيةٌ على الشجرة نفسِها (بعد رفض
# توثيقٍ مثلًا) تسقط بـ«already exists». فيُزالان قبله، وغيابُهما ليس خطأ.
for _k in NSAppleEventsUsageDescription NSLocalNetworkUsageDescription; do
  plutil -remove "$_k" "$APP/Contents/Info.plist" >/dev/null 2>&1 || true
done

echo "▶ توقيعٌ بوقتِ تشغيلٍ مُقسًّى …"
( cd "$UP/vscode" && AGENT_TEMPDIRECTORY="$WORK" CODESIGN_IDENTITY="$CODESIGN_IDENTITY" VSCODE_ARCH="$VSCODE_ARCH" \
    node build/darwin/sign-mihrab.ts "$UP" )
codesign --verify --deep --strict --verbose=2 "$APP"
DETAIL="$(codesign -dv --verbose=4 "$APP" 2>&1)"
grep -qx "TeamIdentifier=$APPLE_TEAM_ID" <<<"$DETAIL" || { echo "❌ الحزمةُ ليست موقّعةً لفريق $APPLE_TEAM_ID" >&2; exit 1; }
grep -qE 'flags=0x[0-9a-f]+\([^)]*runtime' <<<"$DETAIL" || { echo "❌ بلا وقتِ تشغيلٍ مُقسًّى — آبل ترفض توثيقها" >&2; exit 1; }

# ── التوثيق ──
# رمزُ خروج notarytool صفرٌ ولو كانت الحالةُ Invalid، فلا يُحكم به على القبول: الحالةُ تُقرأ من JSON. وسجلُّ
# الرفض يُطبع، ففيه اسمُ كلّ ثنائيٍّ داخليٍّ رُفض (‏rg، ‏node-pty …) وسببُه.
echo "▶ توثيقُ آبل (دقائقُ إلى ساعة) …"
( umask 077; printf '%s' "$APPLE_API_KEY_P8" > "$WORK/key.p8" )
NOTARY=(--key "$WORK/key.p8" --key-id "$APPLE_API_KEY_ID" --issuer "$APPLE_API_ISSUER_ID")
ditto -c -k --keepParent "$APP" "$WORK/notarize.zip"
xcrun notarytool submit "$WORK/notarize.zip" "${NOTARY[@]}" --wait --timeout 2h --output-format json > "$WORK/notary.json" || true
read -r SUB_ID SUB_STATUS < <("$PY_BIN" -c "
import json,sys
try: d=json.load(open(sys.argv[1],encoding='utf-8'))
except Exception: d={}
print(d.get('id','-'), d.get('status','-'))" "$WORK/notary.json") \
  || { echo "❌ تعذّرت قراءةُ ردّ notarytool" >&2; exit 1; }
SUB_STATUS="${SUB_STATUS%$'\r'}"   # بايثون على ويندوز يُنهي السطرَ بـ\r (حيث يُشغّل الحارسُ هذا الطريق)
if [[ "$SUB_STATUS" != "Accepted" ]]; then
  if [[ "$SUB_STATUS" == "-" ]]; then
    echo "❌ لا ردَّ مقروءًا من notarytool (انقطاعٌ أو مهلةُ الساعتين أو اعتمادٌ مرفوض): انظر ما طبعه أعلاه" >&2
  else
    echo "❌ لم يُقبل التوثيق: الحالة «${SUB_STATUS}» (الطلب $SUB_ID)" >&2
    xcrun notarytool log "$SUB_ID" "${NOTARY[@]}" >&2 || true
  fi
  exit 1
fi
echo "   ✅ وُثِّق (الطلب $SUB_ID)"

# ── الختم ──
# الختمُ يُلصق بالحزمة لا بالأرشيف، فيُفتح محرابُ بلا شبكة. ثمّ يُسأل Gatekeeper حيث يعمل: هذا ما يراه المستخدم.
# وإن كان Gatekeeper معطّلًا على العدّاء فـ`spctl --assess` يقبل كلَّ شيءٍ بلا مصدر: يُسأل عندها التوقيعُ نفسُه
# عن شرط «موثَّق» بدلًا منه.
xcrun stapler staple "$APP"
xcrun stapler validate "$APP"
# (لا `spctl --status | grep -q`: ‏grep يخرج عند أوّل تطابق، فيُقتل spctl بـSIGPIPE، و`pipefail` يقرؤه «معطّلًا».)
if [[ "$(spctl --status 2>&1 || true)" == *"assessments enabled"* ]]; then
  ASSESS="$(spctl --assess --type execute -vv "$APP" 2>&1)" || { echo "$ASSESS" >&2; echo "❌ Gatekeeper يرفض الحزمة" >&2; exit 1; }
  grep -q "source=Notarized Developer ID" <<<"$ASSESS" || { echo "$ASSESS" >&2; echo "❌ Gatekeeper يقبلها، لكن لا بصفة «Notarized Developer ID»" >&2; exit 1; }
else
  echo "   ⚠️ Gatekeeper معطّلٌ على هذا الجهاز: يُسأل التوقيعُ عن شرط notarized"
  codesign --verify --deep --strict --test-requirement="=notarized" "$APP" \
    || { echo "❌ التوقيعُ لا يستوفي شرط notarized" >&2; exit 1; }
fi

# ولا ملفَّ في الحزمة لا يقرؤه غيرُ صاحبه، ولا مجلّدَ لا يدخله: الأرشيفُ يحفظ الأذونات، ومحرابٌ في /Applications
# يُفتح لكلّ مستخدم.
_closed="$(find "$APP" \( ! -perm -o+r -o \( -type d ! -perm -o+x \) \) -print -quit)"
[[ -z "$_closed" ]] || { echo "❌ في الحزمة ما لا يقرؤه الآخرون أو لا يدخلونه: $_closed" >&2; exit 1; }
echo "   ✅ موقَّعةٌ وموثَّقةٌ ومختومة: $(basename "$APP")"
SIGN_DONE=1
