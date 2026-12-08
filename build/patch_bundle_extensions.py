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
  # محراب: رُقَعُ النواة تُطبَّق **عاديًّا أوّلًا** ثمّ بـ`--3way` عند الفشل — لا `--3way`
  # مباشرةً. ‏`--3way` يشترط أن يطابق ملفُّ شجرة العمل **الفهرسَ** قبل أن يلمسه، ورقعُ
  # VSCodium (‏`apply_patch` في utils.sh) تعدّل الشجرةَ بلا تهيئة. فأيُّ رقعةٍ لنا تمسّ
  # ملفًّا مسّته رقعةُ VSCodium قبلها تسقط بـ«does not match index» **مهما كان سياقُها
  # صحيحًا** — وقد سقطت ‎036‎ (‏`product.ts` و`update.config.contribution.ts` تمسّهما
  # ‎00-brand-remove-branding‎ و‎12-update-add-cooldown‎) في ثلاثَ عشرةَ دفعةً متتالية
  # ولم تُطبَّق على CI قطّ، بينما مرّت رُقَعُنا التسعُ قبلها لأنّ ملفّاتها لم يمسّها أحد.
  # قِيس في مستودعٍ مؤقّت: الأربعةُ من HEAD + رقعتا VSCodium بلا تهيئة ⇒ `git apply
  # --check` يمرّ، و`git apply --3way --check` يردّ «does not match index» على الملفَّين.
  # و`--3way` يبقى احتياطًا لانجراف المنبع؛ ويحرس الصيغةَ [APPLY-01].
  _mihrab_apply() {
    git apply "$1" 2>/dev/null && return 0
    # وقبل `--3way` تُسجَّل مساراتُ الرقعة في الفهرس (ما فعلته رقعةُ ‎030‎ يدويًّا) —
    # فالاحتياطُ نفسُه كان يسقط بـ«does not match index» على ملفٍّ مسّه VSCodium.
    sed -n 's|^+++ b/||p' "$1" | while read -r _mp; do
      [ -n "${_mp}" ] && git add -- "${_mp}" 2>/dev/null || true
    done
    git apply --3way "$1"
  }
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
  if [ -f ../.mihrab-patch-main-locale.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-main-locale.py src/mainImpl.ts || { echo "محراب: فشلت رُقعة اللغة الافتراضيّة" >&2; exit 1; }
  fi
  # رُقعة الاتّجاه RTL-0: انسخ ورقة الأنماط إلى media/ ثمّ رقّع workbench.ts ليستوردها ويضبط dir=rtl.
  # **الشرطُ على المرقِّع وحدَه** [VA-05]: كانت الورقتان داخل شرطٍ يذكر `.mihrab-rtl.css`،
  # فغيابُ ورقةِ الاتّجاه كان يُسقِط ورقةَ الهويّة والاستيرادَ معها بلا كلمة — أي أنّ
  # «الفصل» يبقى صوريًّا ما دامت إحداهما رهينةَ الأخرى. وكلُّ ورقةٍ تفشل الآن بذاتها.
  if [ -f ../.mihrab-patch-workbench-rtl.py ]; then
    # ثلاثُ أوراقٍ إلزاميّة: الرُقعةُ تحقن استيرادَها كلَّها بلا شرط، فغيابُ أيٍّ منها يُسقِط
    # esbuild بخطأ «Could not resolve» غامضٍ بعد دقائق. والفشلُ هنا يقولها بالعربيّة.
    for _sheet in mihrab-rtl mihrab-identity mihrab-glass; do
      if [ ! -f "../.${_sheet}.css" ]; then
        echo "محراب: ورقة الأنماط .${_sheet}.css مفقودة — واستيرادُها محقونٌ في workbench.ts" >&2
        exit 1
      fi
      cp -f "../.${_sheet}.css" "src/vs/workbench/browser/media/${_sheet}.css"
    done
    # [AR-02] الخطّ العربيّ المحزوم (Kawkab Mono): يُحقَن كـ@font-face بمصدر **data: URI (base64)**
    # مُقدَّمًا إلى نسخة media من الورقة. **لا url() نسبيّ**: esbuild (optimize.ts) يحلّ url() في CSS
    # المحزوم زمن البناء و.woff2 بلا loader (ttf/svg/png/sh فقط) ⇒ يفشل البناء «No loader…»، وغيابُ
    # الملفّ يفشل «Could not resolve» (كلاهما مثبَت تجريبيًّا). data: URI يتركه esbuild حرفيًّا فلا
    # loader ولا رُقعة نواة. سقوط رشيق: غياب الخطّ ⇒ لا حقن ⇒ لا @font-face ⇒ بناء نظيف والسقوط لبقيّة المكدّس.
    if [ -f ../.mihrab-kawkab-mono.woff2 ]; then
      # ‏`-w0` غنو، و`-i` بي‌إس‌دي (ماك)، وopenssl احتياطٌ للاثنين. كان الاحتياطُ الثاني
      # `base64 file` يفشل على ماك أيضًا فيخرج المتغيّرُ فارغًا ويسقط خطُّ القشرة صامتًا.
      _mfont_b64="$( base64 -w0 ../.mihrab-kawkab-mono.woff2 2>/dev/null || base64 -i ../.mihrab-kawkab-mono.woff2 2>/dev/null | tr -d '\\n' || openssl base64 -A -in ../.mihrab-kawkab-mono.woff2 2>/dev/null )"
      if [ -n "${_mfont_b64}" ]; then
        _mfont_css="src/vs/workbench/browser/media/mihrab-rtl.css"
        printf '@font-face{font-family:"Kawkab Mono";font-style:normal;font-weight:400;font-display:swap;src:url("data:font/woff2;base64,%s") format("woff2");}\\n' "${_mfont_b64}" > "${_mfont_css}.font"
        cat "${_mfont_css}" >> "${_mfont_css}.font"
        mv -f "${_mfont_css}.font" "${_mfont_css}"
        echo "محراب: حُقِن الخطّ العربيّ Kawkab Mono (@font-face بـdata: URI)"
      else
        echo "محراب: تعذّر ترميز base64 للخطّ العربيّ — السقوط لبقيّة مكدّس editor.fontFamily"
      fi
    else
      echo "محراب: لا خطّ عربيّ محزوم (kawkab-mono.woff2) — السقوط لبقيّة مكدّس editor.fontFamily"
    fi
    "${_MIHRAB_PY}" ../.mihrab-patch-workbench-rtl.py src/vs/workbench/browser/workbench.ts || { echo "محراب: فشلت رُقعة اتّجاه RTL" >&2; exit 1; }
  fi
  # رُقعة RTL-2: محاذاة منسدلة شريط القوائم يمينًا في RTL (لا تخرج من حافّة النافذة).
  if [ -f ../.mihrab-patch-menubar-rtl.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-menubar-rtl.py src/vs/base/browser/ui/menu/menubar.ts || { echo "محراب: فشلت رُقعة قوائم RTL" >&2; exit 1; }
  fi
  # رُقعة RTL-2: تعاقب القائمة الفرعيّة يسارًا في RTL (menu.ts).
  if [ -f ../.mihrab-patch-menu-rtl.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-menu-rtl.py src/vs/base/browser/ui/menu/menu.ts || { echo "محراب: فشلت رُقعة القائمة الفرعيّة RTL" >&2; exit 1; }
  fi
  # رُقعة RTL-2: وسم splitview الشبكة (يُمكِّن استثناءها في رُقعتَي splitview/sash).
  if [ -f ../.mihrab-patch-gridview-marker.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-gridview-marker.py src/vs/base/browser/ui/grid/gridview.ts || { echo "محراب: فشلت رُقعة وسم الشبكة" >&2; exit 1; }
  fi
  # ‏[DR-08] xterm المكتبيّ يُحزَم في node_modules.asar منذ 1.143، فيُرقَّع هنا قبل التحزيم
  # (بعد npm ci). شجرةُ vscode نفسُها جذرٌ صالحٌ للمرقِّع: ./node_modules/@xterm/xterm.
  if [ -f ../.mihrab-patch-xterm-bidi.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-xterm-bidi.py . || { echo "محراب: فشلت رُقعة اتّجاه أعمدة xterm" >&2; exit 1; }
  fi
  # رُقعة RTL-2: اتّجاه SplitView الأفقيّ المستقلّ (كلّ اللوحات، باستثناء splitview الشبكة) + المقبض.
  if [ -f ../.mihrab-patch-splitview-rtl.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-splitview-rtl.py src/vs/base/browser/ui/splitview/splitview.ts || { echo "محراب: فشلت رُقعة SplitView RTL" >&2; exit 1; }
  fi
  if [ -f ../.mihrab-patch-sash-rtl.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-sash-rtl.py src/vs/base/browser/ui/sash/sash.ts || { echo "محراب: فشلت رُقعة المقبض RTL" >&2; exit 1; }
  fi
  # رُقعة إفلات تبويبات المحرّر RTL (البند #18): اتّجاه الإدراج + مؤشّره البصريّ (LTR مطابق بايتًا).
  if [ -f ../.mihrab-patch-tabsdrop-rtl.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-tabsdrop-rtl.py src/vs/workbench/browser/parts/editor/multiEditorTabsControl.ts || { echo "محراب: فشلت رُقعة إفلات التبويبات RTL" >&2; exit 1; }
  fi
  # محرّر Monaco RTL: تعديلٌ **منبعيٌّ** كامل (خيار editor.textDirection: auto|ltr|rtl) مُصاغٌ
  # للرفع إلى microsoft/vscode، لا رُقعةً خاصّة. يُطبَّق diff واحدًا بـ`_mihrab_apply` (عاديًّا ثمّ
  # ‏`--3way` احتياطًا لانجراف المنبع — انظر تعليلَه أعلاه). فشلٌ قاتل لا تخطٍّ صامت: بلا هذه الرقعة يخرج محرّرٌ إنجليزيّ الاتّجاه.
  if [ -f ../.mihrab-editor-text-direction.patch ]; then
    _mihrab_apply ../.mihrab-editor-text-direction.patch || { echo "محراب: فشل تطبيق رُقعة اتّجاه المحرّر" >&2; exit 1; }
    echo "محراب: طُبِّق اتّجاه نصّ المحرّر (editor.textDirection)"
  fi
  # حدُّ الكلمة في المطابقة الضبابيّة [م-١٥/ب]: تعديلٌ **منبعيّ** أيضًا (لا هويّةَ فيه ولا
  # عربيّةَ في شيفرته سوى المحرفين اللذين يعرّفهما). بلا هذه الرقعة تسقط الكتابةُ من وسط
  # المعرّف العربيّ سقوطًا كاملًا — مقيسًا في tests/dx/completion_rank.mjs.
  if [ -f ../.mihrab-nonlatin-word-start.patch ]; then
    _mihrab_apply ../.mihrab-nonlatin-word-start.patch || { echo "محراب: فشل تطبيق رُقعة حدّ الكلمة غير اللاتينيّ" >&2; exit 1; }
    echo "محراب: طُبِّق حدُّ الكلمة بعد أداة التعريف (المطابقة الضبابيّة)"
  fi
  # صناديقُ الإدخال البسيطة [SC-01]: اتّجاهُ النصّ وأشكالُه السياقيّة يبلغان رسالةَ الالتزام
  # وحقلَ وحدة التصحيح وشرطَ نقطة التوقّف والدردشة — أحدَ عشرَ مستهلكًا من موضعٍ واحد.
  # وارتفاعُ سطر صندوق الالتزام يحترم `editor.lineHeight` بدل نسبةٍ لاتينيّةٍ ثابتة (1.5)
  # تقصُّ التشكيلَ العربيّ. فشلٌ قاتل: بلا هذه الرقعة يعود أطولُ نصٍّ عربيٍّ يُكتَب إلى LTR.
  if [ -f ../.mihrab-simple-editor-rtl-input.patch ]; then
    # **تُسجَّل مساراتُ الرقعة في الفهرس قبل تطبيقها.** `git apply --3way` يطلب أن يجد
    # مُدخَلَ الفهرس مطابقًا لما في الشجرة، و`scmInput.ts` **ترقّعه VSCodium نفسُها** في
    # مرحلةٍ سابقة (‏00-ui-custom-font · 00-copilot-fix-action-condition) بلا تسجيل —
    # فيخرج «does not match index» ويسقط البناء. والمساراتُ تُشتقّ من الرقعة لا تُكتَب،
    # فتعديلُها لا يترك هنا اسمًا بائتًا.
    sed -n 's|^+++ b/||p' ../.mihrab-simple-editor-rtl-input.patch | while read -r _mp; do
      [ -n "${_mp}" ] && git add -- "${_mp}" 2>/dev/null || true
    done
    _mihrab_apply ../.mihrab-simple-editor-rtl-input.patch || { echo "محراب: فشل تطبيق رُقعة صناديق الإدخال البسيطة" >&2; exit 1; }
    echo "محراب: طُبِّقت صناديقُ الإدخال البسيطة (اتّجاه + أشكال سياقيّة + ارتفاع سطر)"
  fi
  # حجمُ خطّ شجرة التنقيح [DG-01]: الصفُّ يُحجَّم بالمفتاح والحبرُ لا — فتكبيرُ الخطّ
  # يزيد الفراغَ وحدَه في اللوحة التي يقرأ فيها المستخدمُ قيمَ متغيّراته. سطرا CSS
  # مربوطان بمتغيّرٍ منبعيٍّ قائم. فشلٌ قاتل كسابقتيها: إصلاحٌ لم يُطبَّق لا يُشحَن صامتًا.
  if [ -f ../.mihrab-debug-tree-font-size.patch ]; then
    _mihrab_apply ../.mihrab-debug-tree-font-size.patch || { echo "محراب: فشل تطبيق رُقعة حجم خطّ شجرة التنقيح" >&2; exit 1; }
    echo "محراب: طُبِّق حجمُ خطّ شجرة التنقيح (يتبع مفتاحَ الشريط الجانبيّ)"
  fi
  # تجدُّدُ خيارات صندوق الالتزام حيًّا [SC-01 + م-١٧]: الشقُّ الحاملُ ليس المرشِّحَ بل
  # الحمولة — `textDirection` و`fontLigatures` لم يكونا في `getEditorOptions()` أصلًا،
  # فإضافتُهما إلى المرشِّح وحدَه رقعةٌ تبدو مغلِقةً وهي فارغةٌ في اثنين من ثلاثة.
  # فشلٌ قاتلٌ كسابقاتها.
  if [ -f ../.mihrab-scm-input-live-options.patch ]; then
    _mihrab_apply ../.mihrab-scm-input-live-options.patch || { echo "محراب: فشل تطبيق رُقعة تجدُّد خيارات صندوق الالتزام" >&2; exit 1; }
    echo "محراب: طُبِّق تجدُّدُ خيارات صندوق الالتزام حيًّا (اتّجاه · أشكال · ارتفاع سطر)"
  fi
  # خلطُ الكتابتَين في إبراز يونيكود [AR-05 · م-١٣/ب]: بند الهروب المنبعيّ يعدّ **أيَّ**
  # محرف ASCII خلطًا، فالشَرطةُ السفليّةُ في `حقل_اسم` تُسقِط الإعفاءَ وتُصنَّد كلُّ ألفٍ
  # وهاءٍ في المعرّفات العربيّة. مقيسٌ على مفردات.yaml: ‎622‎ إبرازًا مرسومًا ⇐ ‎0‎، وصفرُ حمايةٍ
  # تسقط (`exampاe` و`faiا` و`pcb_ديناميّ` تبقى مُشخَّصة). فشلٌ قاتل: بلا هذه الرقعة
  # يعود المستطيلُ الأصفر حول كلّ ألفٍ في كلّ معرّفٍ عربيّ.
  if [ -f ../.mihrab-unicode-word-script-mixing.patch ]; then
    _mihrab_apply ../.mihrab-unicode-word-script-mixing.patch || { echo "محراب: فشل تطبيق رُقعة خلط الكتابتَين في إبراز يونيكود" >&2; exit 1; }
    echo "محراب: طُبِّق خلطُ الكتابتَين (حروفُ ASCII وحدَها تُعدّ خلطًا)"
  fi
  # الطرفيّةُ حيث لا طرفيّة [WEB-05]: في بنائنا الثابت `processSupported` كاذبٌ —
  # لا خادمَ خلف الصفحة يُطلِق عمليّة. ومع ذلك بقي أربعةُ مداخلَ تفتح لوحًا لا يُنتج
  # طرفيّةً أبدًا: لسانُ اللوحة، وأمرُ فتحه (Ctrl+Backquote) وبندُ قائمة العرض
  # المشتقّان من وصف العرض نفسِه، وبندُ «طرفيّة جديدة» في قائمة الطرفيّة،
  # وCtrl+Shift+C. والوعدُ الذي لا خلفيّةَ له أسوأُ من غياب الميزة: المستخدم يظنّ
  # العطبَ في جهازه. فشلٌ قاتل: بلا هذه الرقعة يعود اللوحُ الميّت.
  if [ -f ../.mihrab-terminal-unavailable-in-web.patch ]; then
    _mihrab_apply ../.mihrab-terminal-unavailable-in-web.patch || { echo "محراب: فشل تطبيق رُقعة الطرفيّة في المتصفّح" >&2; exit 1; }
    echo "محراب: طُبِّقت الطرفيّةُ حيث لا طرفيّة (أربعةُ مداخلَ تُقيَّد بـprocessSupported)"
  fi
  # اتّجاهُ حقل الإدخال يتبع محتواه: `dir="auto"` على حقل `InputBox`. بلا هذه الرقعة يعود
  # الاستعلامُ العربيُّ الطويل يخرج من الحقل بلا تمرير — الكاتبُ لا يرى ما يكتب. فشلٌ قاتل.
  if [ -f ../.mihrab-inputbox-content-direction.patch ]; then
    _mihrab_apply ../.mihrab-inputbox-content-direction.patch || { echo "محراب: فشل تطبيق رُقعة اتّجاه حقول الإدخال" >&2; exit 1; }
    echo "محراب: طُبِّق اتّجاهُ حقول الإدخال (يتبع المحتوى، وافتراضُه اتّجاهُ المستند)"
  fi
  # مصدرُ ملاحظات الإصدار: بلا هذه الرقعة يجلب المحرِّرُ `code.visualstudio.com/raw`
  # مهما كتبنا في الهويّة — فيقرأ المستخدمُ ملاحظاتِ منتَجٍ آخر. فشلٌ قاتل.
  if [ -f ../.mihrab-release-notes-source.patch ]; then
    _mihrab_apply ../.mihrab-release-notes-source.patch || { echo "محراب: فشل تطبيق رُقعة مصدر ملاحظات الإصدار" >&2; exit 1; }
    echo "محراب: طُبِّق مصدرُ ملاحظات الإصدار (releaseNotesBaseUrl + اتّجاهُ المستند)"
  fi
  # رُقعة صفحة الترحيب: شعار القوس + الجملة الاستعاريّة في ترويسة Get Started (شكل الشعار في mihrab-identity.css — ورقةُ الهويّة [VA-05]).
  if [ -f ../.mihrab-patch-welcome-rtl.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-welcome-rtl.py src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts || { echo "محراب: فشلت رُقعة صفحة الترحيب" >&2; exit 1; }
  fi
  # رُقعة صفحة الترحيب (ب-١): اتّجاهُ لوح شرح الجولة. اللوحُ إطارُ webview بمستندٍ مستقلّ
  # يخرج بـ<html> عارية، فيرتدّ إلى ltr مهما كانت القشرة (قِسناه حيًّا). ولا مخرجَ من طبقةٍ
  # أدنى: مطهِّرُ الـmarkdown ينزع dir من محتوانا، وورقتُنا لا تعبر حدَّ الـwebview.
  if [ -f ../.mihrab-patch-walkthrough-dir.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-walkthrough-dir.py src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStartedDetailsRenderer.ts || { echo "محراب: فشلت رُقعة اتّجاه لوح الجولة" >&2; exit 1; }
  fi
  # رُقعة صفحة الترحيب (ب): إسقاط جولات المنبع التعريفيّة (Setup/SetupWeb/Beginner) كي تتصدّر
  # جولاتُ محراب. SetupAccessibility وnotebooks تبقيان عمدًا (انظر المرقِّع).
  if [ -f ../.mihrab-patch-walkthroughs-drop.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-walkthroughs-drop.py src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStartedService.ts || { echo "محراب: فشلت رُقعة إسقاط جولات المنبع" >&2; exit 1; }
  fi
  # بندُ «فتح المستودع» في لوح الترحيب: شرطُه `workspacePlatform == 'webworker'` وهو
  # متحقّقٌ في البناء الثابت، وأمرُه `remoteHub.openRepository` من إضافةِ مايكروسوفت
  # المِلكيّة — لا وجودَ لها عندنا ولا في Open VSX. سطرٌ في أوّل ثلاثةٍ يقرؤها الزائر،
  # ونقرتُه تُنتج «الأمرُ غيرُ معروف».
  if [ -f ../.mihrab-patch-welcome-web-entries.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-welcome-web-entries.py . || { echo "محراب: فشلت رُقعة بنود ترحيب الويب" >&2; exit 1; }
  fi
  # تصريح لغة المستند: العربيّة مخبوزة في nls الافتراضيّ فلا يحلّ NLS لغةً ⇒ كان <html lang="en"
  # على واجهة عربيّة (يُضلّل قارئات الشاشة ويُبطِل :lang(ar)). نرتدّ إلى product.defaultLocale.
  if [ -f ../.mihrab-patch-html-lang.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-html-lang.py src/vs/code/electron-browser/workbench/workbench.ts || { echo "محراب: فشلت رُقعة تصريح لغة المستند" >&2; exit 1; }
  fi
  # افتراضُ الحوار المشروط: 'native' يعني حوارَ ويندوز بلغته وباتّجاه LTR في لحظة فقدِ عمل.
  # 'custom' يُصيّره الـworkbench فيرث dir=rtl والسلاسلَ العربيّة المخبوزة (نطاقُه APPLICATION
  # فلا تبلغه configurationDefaults من إضافة — قِسناه).
  if [ -f ../.mihrab-patch-dialog-style.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-dialog-style.py src/vs/workbench/electron-browser/desktop.contribution.ts || { echo "محراب: فشلت رُقعة نمط الحوار" >&2; exit 1; }
  fi
  # رابطُ «الامتدادات المسموحة» [BR-05]: وصفُ السياسة (في ملفّ ADML وبيان ماك) ووصفُ الإعداد
  # يحيلان إلى توثيق مايكروسوفت (aka.ms)، فيصيران إلى صفحة محراب. يُرقَّع مصدرُ المولِّد هنا،
  # قبل `policyGenerator.ts` في خطوة التغليف — بعدها تكون الملفّاتُ قد كُتبت. فشلٌ قاتل.
  if [ -f ../.mihrab-patch-policy-links.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-policy-links.py . || { echo "محراب: فشلت رُقعة روابط ملفّات السياسة" >&2; exit 1; }
  fi

  # مجلّد إعدادات المشروع: `.محراب` يُكتَب، و`.mihrab` و`.vscode` يُقرآن ويُدمجان تحته.
  # الرقعةُ تشمل ستّةَ عشرَ ملفًّا لأنّ المنبع يكتب '.vscode' حرفيًّا خارج ثابته: لو
  # بُدّل الثابتُ وحده لقرأ محراب من مكانٍ وكتب في آخر — بلا خطأ ولا سجلّ.
  if [ -f ../.mihrab-patch-config-folder.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-config-folder.py . || { echo "محراب: فشلت رُقعة مجلّد الإعدادات" >&2; exit 1; }
  fi

  # عناوين لوحة الإعدادات: تُشتَقّ حسابيًّا من اسم المفتاح وقت التشغيل، فلا مدخلَ لها
  # في NLS ولا يمسّها خبزُ العربيّة. التعريبُ يُلحَق بمخرَج wordifyKey.
  if [ -f ../.mihrab-patch-settings-labels.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-settings-labels.py . || { echo "محراب: فشلت رُقعة عناوين الإعدادات" >&2; exit 1; }
  fi
  # فجوةُ البطاقات العائمة (تصميمُ الزجاج): ثابتُ الشيفرة ومتغيّرُ الورقة معًا. فشلٌ قاتل —
  # نصفُ رُقعةٍ يجعل المحتوى يفيض عن بطاقته.
  if [ -f ../.mihrab-patch-floating-gap.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-floating-gap.py . || { echo "محراب: فشلت رُقعة فجوة البطاقات العائمة" >&2; exit 1; }
  fi
  # شريطُ الأنشطة بطاقةٌ مستقلّةٌ مع سمتَي محراب — **بعد** رقعة الفجوة (يستعمل isMihrabFloatingGap). فشلٌ قاتل.
  if [ -f ../.mihrab-patch-activitybar-card.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-activitybar-card.py . || { echo "محراب: فشلت رُقعة بطاقة شريط الأنشطة" >&2; exit 1; }
  fi
  # شريطُ العنوان يتّسع لحبّةٍ بفجوة البطاقات مع سمتَي محراب — **بعد** رقعة الفجوة. فشلٌ قاتل: دالّةٌ تُستورَد بلا تعريف.
  if [ -f ../.mihrab-patch-titlebar-card.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-titlebar-card.py . || { echo "محراب: فشلت رُقعة شريط العنوان" >&2; exit 1; }
  fi
  # [AC-05] نافذةٌ يُرى ما خلفها على ويندوز (زجاجُ النظام افتراضًا على ويندوز ١١). فشلٌ قاتل: دالّةٌ تُستورَد بلا تعريف.
  if [ -f ../.mihrab-patch-window-backdrop.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-window-backdrop.py . || { echo "محراب: فشلت رُقعة شفافيّة النافذة" >&2; exit 1; }
  fi
  # أزرارُ النافذة يرسمها المحرّرُ ما لم يختر المستخدمُ أزرارَ النظام (طبقةُ النظام مصمتةٌ لا تبلغها ورقةُ الزجاج). فشلٌ قاتل:
  # دالّةٌ تُستورَد في طلب إعادة التشغيل.
  if [ -f ../.mihrab-patch-glass-window-controls.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-glass-window-controls.py . || { echo "محراب: فشلت رُقعة أزرار النافذة" >&2; exit 1; }
  fi
  # ارتفاعُ بنود القوائم وتمويهُها: متغيّران بقيم المنبع افتراضًا، فلا أثرَ لهما بلا ورقة الزجاج.
  if [ -f ../.mihrab-patch-menu-tokens.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-menu-tokens.py src/vs/base/browser/ui/menu/menu.ts || { echo "محراب: فشلت رُقعة متغيّرات القوائم" >&2; exit 1; }
  fi

  # بياناتُ نسخةِ ويندوز: `CompanyName`/`LegalCopyright` في الثنائيّات المشحونة. تسبق
  # التصريفَ والتحزيمَ لأنّ الحقول تُكتَب وقتَ حزمِ Electron وrcedit وبناءِ CLI.
  if [ -f ../.mihrab-patch-win-metadata.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-win-metadata.py . || { echo "محراب: فشلت رُقعة بيانات نسخة ويندوز" >&2; exit 1; }
  fi
  # أيقوناتُ أنواع الملفّات: كلُّ لغةٍ يرسمها المنبع بـdefault تُوجَّه إلى أيقونتها في سجلّ ويندوز (‏code.iss) وفي
  # Info.plist (‏electron.ts)، وتُضمّ أيقوناتُ ويندوز الجديدة إلى قائمة التحزيم. تسبق التحزيم. فشلٌ قاتل: بلاها
  # تُشحن الأيقوناتُ ولا يشير إليها شيء، أو يشير السجلُّ إلى أيقونةٍ لم تُشحن.
  if [ -f ../.mihrab-patch-filetype-icons.py ]; then
    "${_MIHRAB_PY}" ../.mihrab-patch-filetype-icons.py . || { echo "محراب: فشلت رُقعة أيقونات أنواع الملفّات" >&2; exit 1; }
  fi"""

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
