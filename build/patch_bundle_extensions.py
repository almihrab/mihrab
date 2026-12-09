#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ترقيع build.sh الخاصّ بـVSCodium لحقن إضافات محراب المدمجة (الطبقة 1).

السبب: في وضع -s يُجري dev/build.sh «git add . ; git reset --hard» على vscode
فيحذف أيّ إضافة غير متعقَّبة نُسِخت قبله. لذا نحقن الإضافات من داخل build.sh
بعد «cd vscode» (بعد reset، قبل gulp) من مرحلة تجهيز محزومة (.mihrab-extensions).

idempotent: يتحقّق من وسم قبل التعديل.
الاستعمال: python patch_bundle_extensions.py <مسار build.sh>
"""
import hashlib
import os
import sys

# فرض UTF-8 على المخرجات (كونسول ويندوز قد يكون cp125x فيفشل مع العربيّة).
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "محراب: حقن الإضافات المدمجة"  # كاشف عامّ: أيّ حقن محراب سابق (مستقلّ عن الإصدار)
# وسم الإصدار الحاليّ للرُقَع؛ يجب أن يطابق حرفيًّا الوسم في build.sh والتعليق داخل INJECT أدناه.
# بدّله عند توسيع كتلة INJECT (وبدّل نظيرَيه) كي يُعاد الترقيع لا أن يُبقى حقنٌ بائت.
# ── وسمُ الإصدار: **مشتقٌّ من المحتوى لا مكتوبٌ بيد** ──────────────────────────
# الحاقنُ يتخطّى صامتًا حين يرى وسمَه الحاليَّ في `build.sh` المُرقَّع سلفًا. فتغييرُ
# الحقن بلا تغيير الوسم = بناءٌ ناجحٌ برقعةٍ لم تُطبَّق. وقع مرّةً فعلًا.
#
# وحُرِس أوّلًا ببصمةٍ مكتوبةٍ بيد، ثمّ بسجلٍّ بالإصدارات — وكلاهما يسأل «هل حدّثتَ
# الثابت؟» لا «هل تغيّر المحتوى؟». والمسارُ الذي يُبطلهما: أوسّع INJECT ⇒ يحمرّ
# الحارسُ ⇒ أنسخ البصمةَ الجديدةَ من رسالة الخطأ ⇒ يخضرّ، والوسمُ لم يتحرّك.
# (جُرِّب: مرّ أخضرَ.)
#
# فالعلاجُ إزالةُ الخطوةِ اليدويّة أصلًا: **الوسمُ يحمل بصمةَ المحتوى**. تغييرُ حرفٍ
# واحدٍ في INJECT يغيّر الوسمَ فيرى الحاقنُ وسمًا مجهولًا ويُعيد الحقن. لا ذاكرةَ
# تُطلَب من أحد، ولا ثابتَ يُنسى.
#
# والسلسلةُ اليدويّة (`v33`) تبقى للقراءة البشريّة ولربطِ الوثائق — لا للصحّة.
CORE_PATCH_SERIES = "v33"

# القالبُ يحمل `{MARK}` موضعًا للوسم، فتُحسَب البصمةُ على محتوًى **لا يحوي الوسم**
# (وإلّا لدارت: الوسمُ يدخل في بصمته).
def _derive_mark(template: str) -> str:
    digest = hashlib.sha256(template.encode("utf-8")).hexdigest()[:12]
    return f"محراب: رُقَع النواة {CORE_PATCH_SERIES}-{digest}"


ANCHOR = '  cd vscode || { echo "\'vscode\' dir not found"; exit 1; }'

_INJECT_TEMPLATE = """
  # محراب: مفسّرُ بايثون يُحلّ هنا أيضًا. هذه الشيفرة تعمل داخل build.sh المنبع، وقد
  # مات بناءُ لينكس الأوّلُ عندها بـ«python: command not found»: أوبونتو 24.04 لا
  # ‏`python` فيها، والرسالةُ تشير إلى سطرٍ في المنبع فتبدو عطبًا فيه لا في البيئة.
  # يُفضَّل ما ورّثه build.sh عندنا، ثمّ يُحلّ ذاتيًّا كي تبقى الرقعةُ قائمةً بنفسها.
  _MIHRAB_PY="${PY_BIN:-}"
  if [ -z "${_MIHRAB_PY}" ]; then
    for _pc in python3 python; do
      if command -v "${_pc}" >/dev/null 2>&1 && "${_pc}" -c 'import sys; sys.exit(0 if sys.version_info[0]==3 else 1)' 2>/dev/null; then
        _MIHRAB_PY="${_pc}"; break
      fi
    done
  fi
  [ -n "${_MIHRAB_PY}" ] || { echo "محراب: لا مفسّرَ بايثون 3 — رُقَع النواة كلُّها بايثون" >&2; exit 1; }
  # محراب: حقن الإضافات المدمجة المُجهَّزة في ../.mihrab-extensions (الطبقة 1).
  # نستعمل if لا «[ -d ] && cmd» (الأخيرة تُفشِل البناء تحت set -e عند غياب التطابق).
  for _mext in ../.mihrab-extensions/*/; do
    if [ -d "${_mext}" ]; then
      _mname="$( basename "${_mext}" )"
      rm -rf "extensions/${_mname}"
      cp -r "${_mext}" "extensions/${_mname}"
      echo "محراب: حُقِنت إضافة مدمجة ${_mname}"
    fi
  done
  # ── [WEB-06] حزمُ مداخلِ المتصفّح ─────────────────────────────────────────────
  # مُضيفُ الامتدادات في المتصفّح عاملُ ويبٍ لا عقدة: `require` فيه يحلّ `vscode` وحدَها
  # (‏`_fakeModules.getModule` وإلّا رمى «Cannot load module»). فامتدادٌ من عدّة ملفّاتٍ
  # لا يُحمَّل هناك إلّا محزومًا ملفًّا واحدًا — وهو ما تفعله إضافاتُ المنبع نفسِها.
  #
  # وأثرُ الغياب لم يكن نقصَ ميزةٍ بل **سقوطَ الامتداد كلِّه**: `main` بلا `browser` ⇒
  # لا يُحمَّل في مضيف الويب ولا تُقرأ مساهماتُه التصريحيّة. فكان بناءُ المتصفّح بلا
  # جولاتِ الترحيب.
  #
  # فشلٌ قاتلٌ لا تخطٍّ صامت: مانيفستُ الامتداد **يَعِد** بـ`dist/web/extension.js`،
  # ووعدٌ في مانيفستٍ بلا ملفٍّ يُنتج امتدادًا يفشل تنشيطُه عند المستخدم لا عندنا.
  for _wext in mihrab-welcome; do
    _wsrc="extensions/${_wext}/extension.web.js"
    [ -f "${_wsrc}" ] || { echo "محراب: لا مدخلَ متصفّحٍ في ${_wsrc} — والمانيفست يَعِد به" >&2; exit 1; }
    mkdir -p "extensions/${_wext}/dist/web"
    ./build/node_modules/.bin/esbuild "${_wsrc}"       --bundle --format=cjs --platform=browser --target=es2022       --external:vscode --legal-comments=none       --outfile="extensions/${_wext}/dist/web/extension.js"       || { echo "محراب: فشل حزمُ مدخل المتصفّح لـ${_wext}" >&2; exit 1; }
    # الحزمةُ تُبنى ولا تُقرأ: ملفٌّ فارغٌ يمرّ من esbuild بخروجٍ صفر، ثمّ يسقط عند
    # المستخدم بلا `activate`. فيُقاس ما خرج لا ما أُمِر به.
    grep -q 'function activate' "extensions/${_wext}/dist/web/extension.js"       || { echo "محراب: حزمةُ متصفّح ${_wext} بلا activate — حُزِمت فارغةً" >&2; exit 1; }
    # ومصدرُ الحزمة لا يُشحَن: نسختان من الشيفرة نفسِها في المنتَج، والثانيةُ لا تُحمَّل.
    rm -f "${_wsrc}"
    echo "محراب: حُزِم مدخلُ المتصفّح لـ${_wext}"
  done
  # {MARK} (+بيانات
  # أيقونة التطبيق وبلاطتا ويندوز: استبدل resources/win32/ (electron.ts:winIcon=resources/win32/code.ico
  # ⇒ أيقونة الـexe؛ code.iss:SetupIconFile ⇒ المُثبِّت؛ code_*x*.png ⇒ بلاطات ابدأ). فشل قاتل (لا تخطٍّ صامت) إن غاب أصلٌ متوقَّع كي لا تُشحَن هوية VSCodium
  # زورًا مع إعلان نجاح — على غرار رُقَع RTL/اللغة القاتلة.
  # ومجلّدُ التجهيز نفسُه قاتلٌ: build.sh ينشئه دائمًا، فغيابُه هنا يعني أنّ المجلّدَ الحاليّ تغيّر (‏cd في فرعٍ
  # قبلها) أو أنّ التجهيز لم يجرِ — وكلاهما كان يتخطّى الكتلةَ كلَّها بصمت والبناءُ أخضر.
  [ -d ../.mihrab-branding ] || { echo "محراب: مجلّد التجهيز ../.mihrab-branding غائب (من $(pwd)) — يجهّزه build/build.sh (BRAND_STAGE)؛ شغِّله لا build.sh المنبع وحده، أو أزِل cd قبل الحقن" >&2; exit 1; }
  if [ -d ../.mihrab-branding ]; then
    for _masset in code.ico code_150x150.png code_70x70.png code.xpm code-icon.svg letterpress-dark.svg letterpress-light.svg letterpress-hcDark.svg letterpress-hcLight.svg; do
      [ -f "../.mihrab-branding/${_masset}" ] || { echo "محراب: أصل هوية مفقود ../.mihrab-branding/${_masset}" >&2; exit 1; }
    done
    cp -f ../.mihrab-branding/code.ico resources/win32/code.ico
    cp -f ../.mihrab-branding/code.ico resources/win32/sessions.ico
    cp -f ../.mihrab-branding/code_150x150.png resources/win32/code_150x150.png
    cp -f ../.mihrab-branding/code_70x70.png resources/win32/code_70x70.png
    # أيقونةُ حزمة RPM (‏gulpfile.vscode.linux.ts: ‏resources/linux/rpm/code.xpm ⇐ رأسُ spec).
    cp -f ../.mihrab-branding/code.xpm resources/linux/rpm/code.xpm
    echo "محراب: طُبِّقت أيقونة التطبيق وبلاطات ويندوز"
    # صورُ معالج التثبيت (‏code.iss يقرؤها من resources/win32 وقتَ التغليف) وبلاطةُ قائمة ابدأ (‏gulpfile يعيد
    # تسميتَها <nameShort>.VisualElementsManifest.xml ويصيّر مجلّدَ الإصدار فيها). قاتلةٌ: مكانَها تُشحن صورُ VSCodium.
    for _wasset in inno-big-100.bmp inno-big-125.bmp inno-big-150.bmp inno-big-175.bmp inno-big-200.bmp inno-big-225.bmp inno-big-250.bmp inno-small-100.bmp inno-small-125.bmp inno-small-150.bmp inno-small-175.bmp inno-small-200.bmp inno-small-225.bmp inno-small-250.bmp VisualElementsManifest.xml; do
      [ -f "../.mihrab-branding/${_wasset}" ] || { echo "محراب: أصل ويندوز مفقود ../.mihrab-branding/${_wasset}" >&2; exit 1; }
    done
    for _wasset in inno-big-100.bmp inno-big-125.bmp inno-big-150.bmp inno-big-175.bmp inno-big-200.bmp inno-big-225.bmp inno-big-250.bmp inno-small-100.bmp inno-small-125.bmp inno-small-150.bmp inno-small-175.bmp inno-small-200.bmp inno-small-225.bmp inno-small-250.bmp VisualElementsManifest.xml; do
      cp -f "../.mihrab-branding/${_wasset}" "resources/win32/${_wasset}"
    done
    echo "محراب: طُبِّقت صورُ المُثبِّت وبلاطةُ قائمة ابدأ"
    # أيقوناتُ أنواع الملفّات: ويندوز (‏code.iss يقرن الامتدادَ بـresources/win32/<نوع>.ico، ويشحنها
    # gulpfile.vscode.ts) وmacOS (‏electron.ts يكتب <نوع>.icns في Info.plist)؛ ومراجعُ الأنواع الجديدة فيها
    # الثلاثةِ تكتبها رقعةُ أيقونات الأنواع أدناه. و‏default.ico ورقةُ
    # مستندٍ بقوس محراب بلا شريطِ نوع. قاتلةٌ: بغيابها تُشحن أيقوناتُ VSCodium مكانَها.
    for _ft in bower c clojure cmake coffee config cpp csharp css csv dart default diff docker dot fsharp go groovy handlebars html jade java javascript json less log lua makefile markdown objc ocaml perl php powershell python r react rst ruby rust sass shell sql svg tex toml txt typescript vb vue xml yaml; do
      [ -f "../.mihrab-branding/ft-${_ft}.ico" ] || { echo "محراب: أيقونةُ نوع ملفٍّ مفقودة ../.mihrab-branding/ft-${_ft}.ico" >&2; exit 1; }
    done
    for _ft in bat bower c clojure cmake coffee config cpp csharp css csv dart default diff docker dot fsharp go groovy handlebars html ipynb jade java javascript json less log lua makefile markdown objc ocaml perl php powershell python r react rst ruby rust sass shell sql svg swift tex toml txt typescript vb vue xml yaml; do
      [ -f "../.mihrab-branding/ft-${_ft}.icns" ] || { echo "محراب: أيقونةُ نوع ملفٍّ مفقودة ../.mihrab-branding/ft-${_ft}.icns" >&2; exit 1; }
    done
    for _ft in bower c clojure cmake coffee config cpp csharp css csv dart default diff docker dot fsharp go groovy handlebars html jade java javascript json less log lua makefile markdown objc ocaml perl php powershell python r react rst ruby rust sass shell sql svg tex toml txt typescript vb vue xml yaml; do
      cp -f "../.mihrab-branding/ft-${_ft}.ico" "resources/win32/${_ft}.ico"
    done
    for _ft in bat bower c clojure cmake coffee config cpp csharp css csv dart default diff docker dot fsharp go groovy handlebars html ipynb jade java javascript json less log lua makefile markdown objc ocaml perl php powershell python r react rst ruby rust sass shell sql svg swift tex toml txt typescript vb vue xml yaml; do
      cp -f "../.mihrab-branding/ft-${_ft}.icns" "resources/darwin/${_ft}.icns"
    done
    echo "محراب: طُبِّقت أيقوناتُ أنواع الملفّات"
    # أيقونتا لينكس وmacOS. **سقوط رشيق لا قاتل** (بخلاف أصول ويندوز أعلاه): ينسخهما build.sh
    # من الأصلَين الملتزَمين logo/mihrab-mark-color-1024.png وlogo/mihrab.icns، وشجرةُ منبعٍ قديمة قد تسبق وجودهما.
    # وقاطعُ الغيابِ الحقيقيّ فحصُ ما بعد البناء لا هنا.
    if [ -f ../.mihrab-branding/code.png ]; then
      cp -f ../.mihrab-branding/code.png resources/linux/code.png
      echo "محراب: طُبِّقت أيقونة لينكس"
    fi
    if [ -f ../.mihrab-branding/code.icns ]; then
      cp -f ../.mihrab-branding/code.icns resources/darwin/code.icns
      echo "محراب: طُبِّقت أيقونة macOS"
    fi
    # شعار رأس التطبيق: .window-appicon في titlebarpart.css يشير إلى media/code-icon.svg.
    cp -f ../.mihrab-branding/code-icon.svg src/vs/workbench/browser/media/code-icon.svg
    # خلفية المحرّر الفارغ: .letterpress في editorgroupview.css يشير إلى letterpress-{dark,light,hcDark,hcLight}.svg.
    for _lp in dark light hcDark hcLight; do
      cp -f "../.mihrab-branding/letterpress-${_lp}.svg" "src/vs/workbench/browser/parts/editor/media/letterpress-${_lp}.svg"
    done
    echo "محراب: طُبِّق شعار رأس التطبيق وخلفية المحرّر"
    # أصول مساحة sessions التجريبيّة: شعار حوض الأسماك (vscodeLogoPath.ts، مسار مطموس مملوء)،
    # أيقونة Open-in-VSCode (بديل تطوير)، وخلفيّة sessions الفارغة، وشعارُها (تخطيطُ الجوّال وبطاقةُ حالة نافذة الوكلاء).
    for _sasset in vscode-icon.svg vscodeLogoPath.ts letterpress-sessions-dark.svg letterpress-sessions-light.svg sessions-logo-dark.svg sessions-logo-light.svg; do
      [ -f "../.mihrab-branding/${_sasset}" ] || { echo "محراب: أصل هوية sessions مفقود ../.mihrab-branding/${_sasset}" >&2; exit 1; }
    done
    cp -f ../.mihrab-branding/vscode-icon.svg src/vs/sessions/browser/media/vscode-icon.svg
    cp -f ../.mihrab-branding/vscodeLogoPath.ts src/vs/sessions/contrib/aquarium/browser/vscodeLogoPath.ts
    cp -f ../.mihrab-branding/letterpress-sessions-dark.svg src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-dark.svg
    cp -f ../.mihrab-branding/letterpress-sessions-light.svg src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-light.svg
    cp -f ../.mihrab-branding/sessions-logo-dark.svg src/vs/sessions/browser/media/sessions-logo-dark.svg
    cp -f ../.mihrab-branding/sessions-logo-light.svg src/vs/sessions/browser/media/sessions-logo-light.svg
    # زرُّ «افتح في الوكلاء» في شريط عنوان المحرّر (‏openInAgents.css، ‎16px‎ رماديّ): القوسُ المملوء (بديلُ التطوير
    # لزرّ «افتح في المحرّر»؛ الحزمةُ تعرض هناك code-icon.svg): القوسُ الخطّيّ يكاد يختفي بهذا المقاس، ويكرّر
    # أيقونةَ التطبيق في الشريط نفسه.
    cp -f ../.mihrab-branding/vscode-icon.svg src/vs/sessions/browser/media/sessions-icon.svg
    echo "محراب: طُبِّقت أصول مساحة sessions (شعار الحوض + أيقونة + خلفية + شعار)"
    # صفحةُ إتمام الدخول لامتداد GitHub في المتصفّح (‏authServer.ts يخدم media/): شعارُها code-icon.svg،
    # وأيقونةُ تبويبها favicon.ico. (صفحةُ Microsoft قالبٌ مضمَّن لا يقرأ media/.)
    cp -f ../.mihrab-branding/code-icon.svg extensions/github-authentication/media/code-icon.svg
    cp -f ../.mihrab-branding/code.ico extensions/github-authentication/media/favicon.ico
    echo "محراب: طُبِّقت هويّةُ صفحة الدخول بحساب GitHub"
  fi
  # محراب: الطبقةُ الثالثة — منفِّذُ `patches/apply.py` بوضع build على هذه الشجرة، من المستودع نفسِه
  # (‏build.sh يصدّر MIHRAB_ROOT). خطّتُه ‏APPLY_STEPS في patches/manifest.py: المرقِّعاتُ ورُقَعُ المنبع
  # وأوراقُ القشرة بترتيبها، وأوّلُ فشلٍ يوقفه ويسمّي خطوتَه برقمها. لا نسخَ إلى جوار الشجرة.
  if [ -z "${MIHRAB_ROOT:-}" ] || [ ! -f "${MIHRAB_ROOT}/patches/apply.py" ]; then
    echo "محراب: لا منفِّذَ للطبقة الثالثة في MIHRAB_ROOT=«${MIHRAB_ROOT:-}» — يصدّره build/build.sh؛ شغِّله لا build.sh المنبع وحده" >&2
    exit 1
  fi
  "${_MIHRAB_PY}" "${MIHRAB_ROOT}/patches/apply.py" --mode build --tree . || { echo "محراب: فشلت الطبقةُ الثالثة — الخطوةُ وسببُها أعلاه" >&2; exit 1; }"""

# الوسمُ يُشتقّ من القالب (وهو خالٍ منه) ثمّ يُحقَن فيه. فأيُّ تغييرٍ في الحقن
# يغيّر الوسمَ حتمًا، فيرى الحاقنُ وسمًا مجهولًا ويُعيد الترقيع بدل أن يتخطّى صامتًا.
VERSION_MARK = _derive_mark(_INJECT_TEMPLATE)
CORE_PATCH_VERSION = VERSION_MARK.split()[-1]   # للقراءة والسجلّات لا للصحّة
INJECT = _INJECT_TEMPLATE.replace("{MARK}", VERSION_MARK)


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_bundle_extensions.py <مسار build.sh>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    try:
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
        return 1
    # حارس انجراف داخليّ: تأكّد أنّ وسم الإصدار مضمَّن فعلًا في INJECT (لا يفترقان بصمت).
    if VERSION_MARK not in INJECT:
        print(f"⚠️ تناقض داخليّ: {VERSION_MARK} غير موجود في INJECT — حدّث CORE_PATCH_VERSION.", file=sys.stderr)
        return 1
    # idempotency واعٍ بالإصدار: تخطٍّ فقط لو كان الحقن الحاليّ بالضبط موجودًا. لو وُجِد حقنٌ
    # محرابيّ بإصدار أقدم (MARK دون VERSION_MARK) فلا نتخطّى صامتًا (يُبقي حقنًا بائتًا) ولا نُضاعف
    # الحقن — بل نُخفِق بوضوح ونطلب استعادة build.sh نظيفًا (كما يفعل مسار build.sh قبل الاستدعاء).
    if VERSION_MARK in text:
        print("مُرقَّع بالإصدار الحاليّ مسبقًا — تخطٍّ.")
        return 0
    if MARK in text:
        print("مُرقَّع بإصدار أقدم — استعِد build.sh نظيفًا قبل إعادة الترقيع (تفاديًا لحقن بائت/مزدوج).", file=sys.stderr)
        return 1
    if ANCHOR not in text:
        print("⚠️ لم يُعثر على سطر «cd vscode» المتوقّع في build.sh — ربّما تغيّر المنبع.", file=sys.stderr)
        return 1
    text = text.replace(ANCHOR, ANCHOR + INJECT, 1)
    # نكتب لملفّ مؤقّت ثمّ نُبدِّل ذرّيًّا: فشل الكتابة لا يُتلِف build.sh الأصليّ.
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return 1
    print("✅ رُقِّع build.sh (حقن الإضافات المدمجة).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
