# -*- coding: utf-8 -*-
"""‏`extensions/mihrab-welcome/package.json`، مانيفستُ امتداد الترحيب، وما يَعِد به: كلُّ أمرٍ معلَنٍ له مُسجِّلٌ في مدخل العقدة،
وخطواتُ الجولة تشير إلى وسائطَ موجودة، ووحداتُ الامتداد (الإشعارات، وكاشفُ الاتّجاه، وحارسُ الاسم، ولوحةُ المساعدة،
وإشعارُ الإصدار) تفي بعقودها؛ ومدخلُ المتصفّح موصولٌ بحقل `browser` وخالٍ من وحدات العقدة، وأوامرُه مسجَّلةٌ فيه [WEB-06].

الفحصان يمشيان ملفّاتِ الامتداد (‏`*.js` ووسائطَه وسلسلةَ استيراد مدخل المتصفّح) ولا يعلنانها كلَّها في `reads`.

منقولان من نقطة الدخول [TST-04]، ورسائلُهما تسمّي extension.js وbuild/patch_bundle_extensions.py حيث كانت تقول
«نقطة الدخول» و«كتلة الحقن». يكتشفهما L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُهما وحدَهما: ‏`python tests/static/lint_patchers.py --module extensions.mihrab_welcome.package_json` (ثوانٍ)،
و`--where extensions/mihrab-welcome/package.json` يسردهما.
"""
import json
import os
import re
import shutil
import subprocess
import sys

from lint_checks._framework import ROOT, _read, check
from lint_checks._source import _code


# أوامرُ المنبع المسموحُ استدعاؤها من روابط `command:` في خطوات الجولة. تُسرَد بالاسم
# لا بقاعدةٍ عامّة: `workbench.*` كان سيُمرِّر خطأً مطبعيًّا في اسمٍ لا نملكه.
UPSTREAM_CMDS_IN_WALKTHROUGH = (
    "workbench.action.openSettings",
    # [WEB-06] فتحُ مجلّدٍ في المتصفّح (بالرقعة 050 [T417])، وهو أمرُ بند لوح الترحيب نفسُه في `patch_welcome_web_entries.py` [T459]؛
    # وفتحُ ملفٍّ حيث لا يفتح المتصفّحُ مجلّدًا [T422]. المعرّفان من `workspaceActions.ts` في المنبع المثبَّت.
    "workbench.action.files.openFolder",
    "workbench.action.files.openFile",
)


# ── امتدادُ ترحيب محراب ومدخلُ متصفّحه [L0-15 · WEB-06] (من نقطة الدخول)
@check("امتداد ترحيب محراب: JSON صالح، أوامر ↔ JS متطابقة، خطوات الجولة تشير لوسائط موجودة",
       subject="extensions/mihrab-welcome/package.json", reads=[
           "extensions/mihrab-welcome/extension.js",
           "extensions/mihrab-welcome/terminal-notice.js",
           "extensions/mihrab-welcome/bidi-scan.js",
           "extensions/mihrab-welcome/arabic-normalize.js",
           "extensions/mihrab-welcome/bidi-decorate.js",
           "extensions/mihrab-welcome/validate-name.js",
           "extensions/mihrab-welcome/name-guard.js",
           "extensions/mihrab-welcome/help-panel.js",
           "extensions/mihrab-welcome/.gitignore",
           "extensions/mihrab-welcome/release-notice.js",
           "extensions/mihrab-shell/package.json",
           "build/lib/help_data.py",
           "build/build.sh",
           "build/dev_sync.py"])
def _welcome_ext():
    ext = os.path.join(ROOT, "extensions", "mihrab-welcome")
    if not os.path.isdir(ext):
        return  # لا امتداد ترحيب في هذا الفرع — تخطٍّ
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    contrib = pkg.get("contributes", {})

    # (١) نقطة الدخول main موجودة فعلًا (وإلّا فالأوامر لن تُفعَّل).
    main_rel = pkg.get("main")
    assert main_rel, "لا حقل main في امتداد الترحيب (الأوامر تحتاج نقطة دخول JS)"
    main_path = os.path.join(ext, *main_rel.lstrip("./").split("/"))
    assert os.path.isfile(main_path), f"ملفّ main مفقود: {main_rel}"
    js = _read(main_path)
    # نقطة الدخول تصدّر activate (وإلّا لن يُفعَّل الامتداد إطلاقًا).
    assert "module.exports" in js and "function activate" in js, \
        "‏extension.js (مدخلُ الامتداد) لا يصدّر activate (module.exports/function activate)"
    # صحّة نحو JS إن توفّر node (لا يُفشِل حين غيابه — L0 صالح لـCI بلا اعتماد).
    node = shutil.which("node")
    if node:
        r = subprocess.run([node, "--check", main_path], capture_output=True, text=True)
        assert r.returncode == 0, f"خطأ نحويّ في {main_rel}:\n{r.stderr.strip()}"

    # (١ب) الفتح التلقائيّ للجولة يعتمد على تنشيط عند اكتمال الإقلاع؛ بدونه لا تظهر لمستخدم عائد.
    assert "onStartupFinished" in pkg.get("activationEvents", []), \
        "activationEvents لا يحوي onStartupFinished — الجولة لن تُفتَح تلقائيًّا أوّل مرّة"
    assert "maybeShowWelcome" in js and "openTour" in js, \
        "لا منطق فتح تلقائيّ للجولة (maybeShowWelcome/openTour) في extension.js"

    import re as _re
    # (١ب٢) كلّ أمرٍ معلَنٍ مُسجَّل — أمرٌ يُعلَن في مانيفست
    #       الترحيب بلا `registerCommand` كان يمرّ أخضرَ ويظهر في لوحة الأوامر ثمّ يرمي
    #       «command not found» عند النقر. التسجيلُ قد يمرّ بثابتٍ مسمّى فنحلّه.
    _wcmds = {c.get("command") for c in (pkg.get("contributes", {}).get("commands") or [])}
    assert _wcmds, "لا أوامر معلَنة في امتداد الترحيب"
    # التسجيلُ قد يُنقَل إلى وحدةٍ مستقلّة («التسجيل الموزّع»)، فنمسح كلَّ ملفّات
    # JS لا نقطةَ الدخول وحدَها — وإلّا يُسقِط أوّلُ نقلٍ الفحصَ أحمرَ كاذبًا.
    #       والثوابتُ تُجمَع **عبر ملفّات الامتداد كلِّها** لا لكلّ ملفٍّ وحدَه، ويُحَلّ معها
    #       نمطُ الإسناد من وحدةٍ أخرى (`const A = mod.B;`): المستودعُ يضع معرّفَ الأمر في
    #       الوحدة التي تنفّذه ويسنده في نقطة الدخول (مصدرُ حقيقةٍ واحد)، فحصرُ الحلّ في
    #       الحرفيّة داخل الملفّ كان سيُجبِر على تكرار السلسلة — وهو ما يمنعه المستودعُ نفسُه.
    #       والثوابتُ **مفهرَسةٌ بالملفّ** لا مسطَّحةٌ عبره: التسطيحُ يجعل آخرَ ملفٍّ يفوز
    #       صامتًا، وفي الشجرة الحاليّة `STATE_KEY` مُعرَّفٌ بقيمتين مختلفتين في ملفّين.
    #       لا يضرّ اليومَ (ليس وسيطَ `registerCommand`)، لكنّ أوّلَ اسمٍ يتصادم ويكون وسيطًا
    #       يجعل الحارسَ يصادق على خريطةٍ خاطئة. الحلُّ: ابدأ من ملفّ الاستدعاء ثمّ اسقط.
    _wreg = set()
    _wfiles = sorted(f for f in os.listdir(ext) if f.endswith(".js"))
    _wconst = {}   # (ملفّ، اسم) ⇒ حرفيّة
    _walias = {}   # (ملفّ، اسم) ⇒ اسمٌ في وحدةٍ أخرى
    _wmods = {}    # (ملفّ، اسمُ الوحدة المستوردة) ⇒ ملفُّها
    for _jf in _wfiles:
        _js = _read(os.path.join(ext, _jf))
        for _n, _v in _re.findall(r'const\s+([A-Za-z_$][\w$]*)\s*=\s*"([^"]+)"', _js):
            _wconst[(_jf, _n)] = _v
        # إسنادٌ من وحدةٍ أخرى بصيغتَيه الشائعتين: `const A = mod.B;` و`const { B: A } = require(…)`.
        # الثانيةُ اصطلاحُ JS الغالبُ لإعادة التسمية عند التفكيك، وإغفالُها كان يجعل الحارسَ
        # يحمرّ كاذبًا على كودٍ سليم — وحارسٌ يكذب أحمرَ يُعلَّم تجاهُلُه كما يُعلَّم الأخضرُ الكاذب.
        # كلُّ إسنادٍ يحمل **ملفَّ مصدره** حين يُعرَف: بلا ذلك يُحَلّ `OPEN_CMD` من أوّل ملفٍّ
        # أبجديًّا لا من الوحدة المستورَدة — وفي هذه الشجرة يوجد `OPEN_CMD` بقيمتين مختلفتين
        # فعلًا (‏`vscode.open` في نقطة الدخول، و`mihrab.openHelp` في لوحة المساعدة).
        # ‏**ووحدةُ المصدر تُحَلّ من الـrequire لا تُترَك مجهولة**: كان هذا الفرعُ يسجّل
        # ‏`None` مصدرًا، فيسقط الحلُّ إلى «أوّلُ ملفٍّ فيه اسمٌ مطابق». ولمّا صار
        # ‏`SHOW_AGAIN_CMD` مُصدَّرًا من وحدتَي إشعارٍ (الطرفيّة والمقارنة) حَلّ الاسمُ
        # الواحدُ إلى قيمة الأخرى فاحمرّ الحارسُ على **الأمر القديم السليم** — والعطبُ
        # نفسُه الموصوف أعلاه لصيغة التفكيك، بصيغةٍ لم تُغطَّ.
        _wmod = dict(_re.findall(
            r'const\s+([A-Za-z_$][\w$]*)\s*=\s*require\(\s*["\']\./([^"\']+)["\']\s*\)', _js))
        for _n, _obj, _p in _re.findall(
                r'const\s+([A-Za-z_$][\w$]*)\s*=\s*([A-Za-z_$][\w$]*)\.([A-Za-z_$][\w$]*)\s*;', _js):
            _walias[(_jf, _n)] = (_p, _wmod.get(_obj))
        # ‏`const { B: A } = require("./mod.js")` — اصطلاحُ JS الغالبُ لإعادة التسمية عند
        # التفكيك. وإغفالُه كان يجعل الحارسَ يحمرّ كاذبًا على كودٍ سليم، وحارسٌ يكذب أحمرَ
        # يُعلَّم تجاهُلُه كما يُعلَّم الأخضرُ الكاذب.
        for _inner, _src in _re.findall(
                r'const\s*\{([^}]*)\}\s*=\s*require\(\s*["\']\./([^"\']+)["\']\s*\)', _js):
            for _p, _n in _re.findall(r'([A-Za-z_$][\w$]*)\s*:\s*([A-Za-z_$][\w$]*)', _inner):
                _walias[(_jf, _n)] = (_p, _src)

    def _resolve_const(name, home):
        """حرفيّةُ ثابتٍ: من ملفّه أوّلًا، ثمّ عبر الإسناد (بملفّ مصدره)، ثمّ من بقيّة الملفّات."""
        if (home, name) in _wconst:
            return _wconst[(home, name)]
        # ‏`registerCommand(mod.PROP, …)` — تعبيرُ عضوٍ **في موضع الوسيط مباشرةً** بلا ثابتٍ
        # وسيطٍ مسمًّى. كان الحارسُ يعمى عنه فيحمرّ على كودٍ سليم؛ وحارسٌ يكذب أحمرَ يُعلَّم
        # تجاهُلُه كما يُعلَّم الأخضرُ الكاذب. يُحَلّ **بملفّ الوحدة المستوردة أوّلًا**، لأنّ
        # السقوطَ إلى «أوّل اسمٍ مطابق» هو العطبُ الموصوفُ أعلاه بعينه.
        if "." in name:
            _obj, _, _prop = name.partition(".")
            _src = _wmods.get((home, _obj))
            if _src and (_src, _prop) in _wconst:
                return _wconst[(_src, _prop)]
            for (_f3, _n3), _v3 in _wconst.items():
                if _n3 == _prop:
                    return _v3
        alias = _walias.get((home, name))
        if alias:
            prop, src = alias
            # **ملفُّ المصدر أوّلًا** حين يُعرَف — وإلّا فُضّ الاشتباكُ بأوّل ملفٍّ أبجديًّا،
            # وهو خطأٌ صامتٌ حين يتصادم اسمُ ثابتٍ بين وحدتين (وقد تصادم فعلًا).
            if src and (src, prop) in _wconst:
                return _wconst[(src, prop)]
            for (_f, _n), _v in _wconst.items():
                if _n == prop and (not src or _f != home):
                    return _v
        for (_f, _n), _v in _wconst.items():
            if _n == name:
                return _v
        return None

    for _jf in _wfiles:
        _js = _read(os.path.join(ext, _jf))
        for _arg in _re.findall(r"registerCommand\(\s*([^,]+?)\s*,", _js):
            _arg = _arg.strip()
            _lit = _re.fullmatch(r"""["']([^"']+)["']""", _arg)
            _wreg.add(_lit.group(1) if _lit else (_resolve_const(_arg, _jf) or _arg))
    assert not (_wcmds - _wreg), (
        f"أوامرُ معلَنةٌ في مانيفست الترحيب بلا registerCommand: {sorted(_wcmds - _wreg)}")
    for _c in pkg.get("contributes", {}).get("commands", []):
        assert _c.get("title"), f"أمرُ ترحيبٍ بلا عنوان: {_c.get('command')}"
    # (١هـ) [BS-01] كاشفُ قلب الاتّجاه موصولٌ فعلًا: الوحدةُ مستهلَكة، والحارسُ **مُنشَأ** (لا
    #       مستورَدًا فقط — استيرادٌ بلا إنشاءٍ يمرّ `node --check` ولا يشخّص شيئًا: نجاحٌ كاذب)،
    #       ومزوّدُ الإجراءات مسجَّل كي يكون للتشخيص مخرَجُ إصلاحٍ لا مجرّدُ لومٍ أحمر.
    assert "bidi-guard" in js and _re.search(r"new\s+(?:[A-Za-z_$][\w$]*\.)?BidiGuard\(", js), \
        "كاشفُ قلب الاتّجاه غيرُ مُنشَأ في extension.js (new BidiGuard) — لا تشخيصَ لهجمات قلب الاتّجاه [BS-01]"
    assert "registerCodeActionsProvider" in js and "BidiCodeActionProvider" in js, \
        "لا مزوّدَ إجراءاتٍ لتشخيص الاتّجاه — تشخيصٌ بلا إصلاحٍ لومٌ بلا مخرَج [BS-01]"
    # ومُحدِّدُ المزوّد **مشتقٌّ من مخطّطات الحارس** لا مكتوبٌ بيده: `{scheme:"file"}` وحدَه
    # كان يترك ملفًّا غيرَ محفوظ (أوّلُ ما يُلصَق فيه من الشابكة) مُشخَّصًا بلا مصباحِ إصلاح.
    assert "SCANNED_SCHEMES" in js, (
        "مُحدِّدُ مزوّد الإجراءات لا يُشتَقّ من SCANNED_SCHEMES — تشخيصٌ في مخطّطٍ بلا إصلاحٍ فيه [BS-01]")

    # (١و) [DR-03] شارةُ الطرفيّة موصولة، ورسالتُها **تُسمّي القيدَ منبعيًّا**. الثانية ليست
    #      تدقيقَ صياغة: بدونها يستنتج المستخدمُ أنّ **برنامجَه** لا يُخرِج العربيّةَ صحيحة،
    #      والعطبُ في مكتبة طرفيّةٍ منبعيّةٍ لا في برنامجه.
    assert "activateTerminalNotice" in js, \
        "شارةُ الطرفيّة غيرُ موصولة (activateTerminalNotice) — الحدُّ المنبعيُّ يبقى صامتًا [DR-03]"
    _tn = _read(os.path.join(ext, "terminal-notice.js"))
    assert "xterm" in _tn and "لا في برنامجك" in _tn, \
        "رسالةُ الطرفيّة لا تُسمّي القيدَ منبعيًّا (xterm) ولا تُبرِّئ البرنامج — يُحمَّل وزرَ غيره [DR-03]"

    # (١ز) [BS-01] الكاشفُ **يميّز** ولا يبرز فقط. وهذا **فحصٌ سلوكيٌّ لا نصّيّ**: توكيدٌ
    #      نصّيٌّ على وجود `MARKS` كان يمرّ أخضرَ لو صارت `new Set()` وشُخِّصت كلُّ علامةٍ
    #      مفردة — أي على الانحدار الذي وُجد الحارسُ لمنعه بعينه. فنُشغِّل الوحدةَ ونسألها.
    #      (علاماتُ الاتّجاه المفردة شرعيّةٌ في نصٍّ عربيّ — ٣١٢ منها في نواة نهلة — وتشخيصُها
    #      ضجيجٌ يُدرِّب على العمى، فيصير التحذيرُ غطاءً للهجوم لا حاجزًا دونه.)
    if node:
        _probe = (
            'const s=require(process.argv[1]);'
            'const c=n=>String.fromCharCode(n);'
            'const A=[["RLM",s.scanBidi("x"+c(0x200F)+"y","python").length,0],'
            '["FSI..PDI",s.scanBidi(c(0x2068)+"a"+c(0x2069),"python").length,0],'
            '["PDF-يتيم",s.scanBidi("x"+c(0x202C),"python").length,0],'
            '["RLO-معلَّق",s.scanBidi("#"+c(0x202E)+"م","python").length,1],'
            '["تسرُّب",s.scanBidi("/* "+c(0x202E)+" */ x"+c(0x202C)+";","javascript").length,1]];'
            'const bad=A.filter(([,g,w])=>g!==w);'
            'if(bad.length){console.error(JSON.stringify(bad));process.exit(1)}'
        )
        _r = subprocess.run([node, "-e", _probe, os.path.join(ext, "bidi-scan.js")],
                            capture_output=True, text=True)
        assert _r.returncode == 0, (
            "كاشفُ الاتّجاه لا يميّز الشرعيَّ من المتسرّب — [اسم، ما ردّ، المتوقَّع]: "
            f"{_r.stderr.strip() or _r.stdout.strip()} [BS-01]")
    _bs = _read(os.path.join(ext, "bidi-scan.js"))
    assert "MARKS" in _bs and "OPENERS" in _bs and "CLOSERS" in _bs, \
        "كاشفُ الاتّجاه لا يفصل العلاماتِ عن القوالب (MARKS/OPENERS/CLOSERS) [BS-01]"
    # ولا محرفَ خفيًّا **داخل تعبيرٍ نمطيّ** في الوحدتين: صنفٌ نمطيٌّ فيه محرفٌ لا يُرى لا
    # يراه المراجعُ ولا يمسكه `diff` — وهو أوّلُ ما يجب أن يُرى في كاشفِ الخفيّ نفسِه.
    _INVISIBLE = set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A)) | {
        0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x061C}
    for _mod in ("bidi-scan.js", "arabic-normalize.js"):
        for _m in _re.finditer(r"/\[[^\]\n]*\]/[gimsuy]*", _read(os.path.join(ext, _mod))):
            _bad = sorted({hex(ord(c)) for c in _m.group(0) if ord(c) in _INVISIBLE})
            assert not _bad, (
                f"{_mod}: محرفٌ خفيٌّ حرفيٌّ داخل تعبيرٍ نمطيّ ({_bad}) — استعمل ترميز \\u صريحًا")

    # (١ي) [TY-04] الأشكالُ السياقيّةُ مثبَّتةٌ صراحةً لا موروثة: إطفاءُ «الروابط» نصيحةٌ
    #      لاتينيّةٌ شائعةٌ **تفكّك الكلمةَ العربيّة** إلى حروفٍ منفصلة.
    _sh = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    assert os.path.isfile(_sh), "‏mihrab-shell/package.json مفقود — لا تُقاس الأشكالُ السياقيّة [TY-04]"
    _d = json.load(open(_sh, encoding="utf-8")).get("contributes", {}).get(
        "configurationDefaults", {})
    assert _d.get("editor.fontLigatures") is True, (
        "‏`editor.fontLigatures` غيرُ مضبوطٍ صراحةً — الأشكالُ السياقيّةُ في العربيّة "
        "شرطُ قراءةٍ لا زخرفة، وإطفاؤها يفكّك الكلمة [TY-04]")

    # (١ك) [BS-02] تسميةُ محارف الاتّجاه: موصولةٌ و**مطفأةٌ افتراضيًّا**. الإظهارُ الدائمُ
    #      يملأ نصَّ العربيّة السويَّ برقاقاتٍ على علاماتٍ مشروعة — عودةُ الضجيج بابٍ آخر.
    _bd = os.path.join(ext, "bidi-decorate.js")
    assert os.path.isfile(_bd), "وحدةُ تسمية محارف الاتّجاه مفقودة (bidi-decorate.js) [BS-02]"
    assert "BidiMarkerDecorator" in js and "TOGGLE_CMD" in _read(_bd), \
        "مبدِّلُ أسماء محارف الاتّجاه غيرُ موصول [BS-02]"
    assert _re.search(r"this\.enabled\s*=\s*false", _read(_bd)), \
        "تسميةُ محارف الاتّجاه ليست مطفأةً افتراضيًّا — ضجيجٌ يوميٌّ على علاماتٍ مشروعة [BS-02]"

    # (١ل) [BS-03] حارسُ الأسماء معمَّمٌ على الإنشاء وإعادة التسمية، ومنطقُه في **وحدةٍ
    #      نقيّةٍ مشتركة** لا مكرَّرًا: تكرارُه يعني تباعدَ حارسَين يحرسان الشيءَ نفسَه.
    _vn = os.path.join(ext, "validate-name.js")
    assert os.path.isfile(_vn), "وحدةُ تحقّق الأسماء المشتركة مفقودة (validate-name.js) [BS-03]"
    _ng = _read(os.path.join(ext, "name-guard.js"))
    assert "onDidCreateFiles" in _ng and "onDidRenameFiles" in _ng, \
        "حارسُ الأسماء لا يراقب الإنشاءَ وإعادةَ التسمية — محروسٌ في بابٍ ومفتوحٌ في أوسع [BS-03]"
    assert "activateNameGuard" in js, "حارسُ الأسماء غيرُ موصولٍ في extension.js [BS-03]"

    # (١م) [ON-03] المساعدةُ داخل المحرّر: بياناتُها **تُولَّد من `site/data/`** في كلّ حزم
    #      (‏build/lib/help_data.py) ولا تُحفَظ نسخةً ثانية — كانت تُحفَظ ويُقارَن تطابقُها، فتعديلُ
    #      الموقع وحدَه كان يُحمِّر CI بعد وقوعه. فيُقاس هنا أنّ الخطأ لا يقع أصلًا:
    _hp = os.path.join(ext, "help-panel.js")
    assert os.path.isfile(_hp), "لوحةُ المساعدة مفقودة (help-panel.js) [ON-03]"
    assert "openHelp" in js or "OPEN_HELP_CMD" in js, \
        "أمرُ المساعدة غيرُ موصولٍ في extension.js [ON-03]"
    sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        import help_data as _hd
    finally:
        sys.dont_write_bytecode = _dwb
    _hpsrc = _read(_hp)
    # (أ) ما يكتبه المولِّدُ هو ما تقرؤه اللوحة: الملفّاتُ ومجلّدُها.
    for _const, _val in (("GLOSSARY_FILE", _hd.FILES[0]), ("KEYBINDINGS_FILE", _hd.FILES[1]),
                         ("DATA_DIR", _hd.DATA_DIR)):
        assert re.search(r"\b%s\s*=\s*\"%s\"" % (_const, re.escape(_val)), _hpsrc), (
            f"‏help-panel.js لا يقرأ ‎{_const}‎ = «{_val}» الذي يكتبه help_data.py — اللوحةُ فارغة [ON-03]")
    for _df in _hd.FILES:
        assert os.path.isfile(os.path.join(ROOT, "site", "data", _df)), \
            f"بياناتُ المساعدة مفقودة في المصدر: site/data/{_df} [ON-03]"
    # (ب) لا نسخةَ محفوظة: ملفٌّ متعقَّبٌ في data/ يعود فيتباعد عن الموقع بلا حارس.
    _trk = subprocess.run(["git", "ls-files", "--", "extensions/mihrab-welcome/" + _hd.DATA_DIR],
                          cwd=ROOT, capture_output=True, text=True)
    assert _trk.returncode == 0, "‏git ls-files فشل — لا يُقاس أنّ بياناتِ المساعدة غيرُ محفوظة [ON-03]"
    assert not _trk.stdout.strip(), (
        f"بياناتُ المساعدة محفوظةٌ في الامتداد: {_trk.stdout.split()} — تُولَّد من site/data/ "
        f"(‏build/lib/help_data.py)، فاحذفها [ON-03]")
    assert re.search(r"^/%s/$" % _hd.DATA_DIR, _read(os.path.join(ext, ".gitignore")), re.M), \
        "‏extensions/mihrab-welcome/.gitignore لا يتجاهل /data/ — نسخةٌ مولَّدةٌ تُودَع خطأً [ON-03]"
    # (ج) كلُّ خطوةٍ تحزم الامتدادَ تولّدها: البناءُ (المكتبُ والمتصفّحُ من مجلّدٍ واحد)، والتطوير.
    # يُشغَّل فعلًا وعلى المجلّد الذي يُنسَخ إليه الامتداد: الشرطُ ثمّ بايثونُ البناء أوّلَ السطر —
    # لا ذكرُ المسار وحدَه (‏`true …` أو تعليقٌ يمرّان به)، ولا شرطٌ على مجلّدٍ آخرَ يتخطّاه بصمت.
    assert re.search(r'^if \[\[ -d "\$STAGE_EXT/mihrab-welcome" \]\]; then\n'
                     r'\s*"\$PY_BIN" "\$ROOT/build/lib/help_data\.py" "\$STAGE_EXT/mihrab-welcome"',
                     _read(os.path.join(ROOT, "build", "build.sh")), re.M), \
        "‏build.sh لا يولّد بياناتِ المساعدة في امتداد الترحيب المحزوم — اللوحةُ فارغةٌ في المنتَج [ON-03]"
    assert re.search(r'^(\s+)if ext == "mihrab-welcome":\n\1\s+help_data\.sync\(dst\)',
                     _read(os.path.join(ROOT, "build", "dev_sync.py")), re.M), \
        "‏dev_sync.py لا يولّد بياناتِ المساعدة — اللوحةُ فارغةٌ في شجرة التطوير [ON-03]"
    # ولوحةُ المساعدة **تُرشِّح بالتطبيع**: بلا ذلك يبحث المستخدمُ بما يكتبه فلا يجد.
    assert "normalizeArabic" in _read(_hp), \
        "لوحةُ المساعدة لا تستعمل تطبيعَ البحث العربيّ — «لوحه الاوامر» لن تجد «لوحة الأوامر» [ON-03·DX-01]"

    # (١ن) [ON-04] إخبارُ الإصدارات: **بإذنٍ صريح** — محرابٌ لا يمسّ الشبكةَ بلا سؤال.
    _rn = os.path.join(ext, "release-notice.js")
    assert os.path.isfile(_rn), "وحدةُ إخبار الإصدارات مفقودة (release-notice.js) [ON-04]"
    _rnsrc = _read(_rn)
    assert "CONSENT_KEY" in _rnsrc and "askNo" in _rnsrc, \
        "فحصُ الإصدارات بلا إذنٍ صريح — يناقض موقفَ محرابٍ من التتبّع [ON-04]"
    assert "checkForUpdate" in js, "فحصُ الإصدارات غيرُ موصولٍ في extension.js [ON-04]"
    # ‏[UPD-03] وحيث يعمل المحدِّث يتنحّى الإشعار: منطقُه في الوحدة ويحرسه wave3.test.js، والوصلُ هنا.
    # بلاه يرى مستخدمُ ويندوز سؤالَ إذنٍ وخبرًا ثانيًا لإصدارٍ ينزّله المحدِّثُ أصلًا.
    # ‏[UPD-08] والفحصُ يسأل المحدِّثَ عن حاله: معطَّلٌ (يعمل كمسؤول، ‎--disable-updates‎) ⇒ لا يتنحّى الإشعار.
    for _needle in ("updater: await updaterActiveNow(force),", "remote: Boolean(vscode.env.remoteName),",
                    "releaseNotice.readUpdaterState(vscode,", "sleep: (ms) => new Promise((r) => setTimeout(r, ms)),",
                    "if (!updaterActive()) return false;", "tries: force ? 1 : undefined,",
                    "releaseNotice.updaterActive(vscode, readProductJson, process.platform, state)",
                    "releaseNotice.updaterActive(vscode, readProductJson, process.platform)",
                    'path.join(appRoot, "product.json")',
                    'executeCommand("setContext", releaseNotice.UPDATER_CONTEXT_KEY',
                    'e.affectsConfiguration("update.mode")'):
        assert _needle in js, f"الإشعارُ لا يعرف المحدِّث: لا «{_needle}» في extension.js [UPD-03]"
    # ‏[UPD-07] والمقارنةُ بإصدار محرابٍ المثبَّت: إصدارُ الامتداد ثابتٌ (‏0.1.0)، فعُرض أقدمُ إصدارٍ «جديدًا».
    for _needle in ("currentVersion: releaseNotice.installedVersion(vscode, readPackageJson),",
                    'path.join(appRoot, "package.json")'):
        assert _needle in js, f"فحصُ الإصدارات لا يقارن بإصدار محرابٍ المثبَّت: لا «{_needle}» في extension.js [UPD-07]"
    # والمفتاحُ يُكتب عند الإقلاع أيضًا، لا عند تغيير الإعداد وحدَه.
    assert js.count("syncUpdaterContext();") >= 2, \
        "مفتاحُ السياق لا يُكتب عند الإقلاع: أمرُ الفحص لا يُخفى إلّا بعد تغيير update.mode [UPD-03]"
    # وأمرُ الفحص يُخفى من لوحة الأوامر حيث يعمل المحدِّث، بالمفتاح نفسِه الذي تكتبه الوحدة — ويظهر إن قال
    # المحدِّثُ إنّه معطَّل (مفتاحُ المنبع `updateState`، يتبع حالَه بلا انتظار) [UPD-08].
    _rn_key = re.search(r'UPDATER_CONTEXT_KEY = "([^"]+)"', _rnsrc)
    assert _rn_key, "release-notice.js بلا UPDATER_CONTEXT_KEY [UPD-03]"
    _palette = [m for m in pkg.get("contributes", {}).get("menus", {}).get("commandPalette", [])
                if m.get("command") == "mihrab.checkForUpdate"]
    assert [m.get("when") for m in _palette] == ["!" + _rn_key.group(1) + " || updateState == disabled"], \
        f"أمرُ الفحص لا يُخفى من لوحة الأوامر حيث يعمل المحدِّث، أو يُخفى وهو معطَّل (‏when: {[m.get('when') for m in _palette]}) [UPD-03·UPD-08]"

    # (١س) [DX-03] اختصاراتٌ **محايدةٌ للتخطيط**: حرفٌ لاتينيٌّ في اختصارٍ لا يوجد على
    #      لوحةٍ عربيّة — والاختصارُ الذي لا يُعثَر عليه اختصارٌ غيرُ موجود.
    _kbs = pkg.get("contributes", {}).get("keybindings", [])
    assert _kbs, "لا اختصاراتٍ في امتداد الترحيب — المساعدةُ بلا مفتاح [DX-03]"
    _bound = {k.get("command") for k in _kbs}
    assert "mihrab.openHelp" in _bound, "أمرُ المساعدة بلا اختصار [DX-03]"
    # **التمييزُ الدقيق، لا المنعُ الجملة.** المفتاحُ الحرفيُّ في تركيبةٍ (‏`Ctrl+Alt+C`)
    # **يعمل** على التخطيط العربيّ — VS Code يسقط إلى تخطيطٍ لاتينيٍّ للإرسال حين لا تُنتِج
    # لوحةُ المستخدم حرفًا لاتينيًّا. فالعطبُ فيه **اكتشافيٌّ لا وظيفيّ**. ولذلك يوجب الحارسُ:
    #   ‏(١) ألّا يوجد مفتاحٌ حرفيٌّ **بلا مُعدِّل** (ذاك يُكتَب في الملفّ فيُبتلَع الحرف).
    #   ‏(٢) أن يُسرَد اختصارُ المساعدة في خطوة الجولة، فيجده من لا يقرأ لوحتَه.
    _FUNCTION_KEY = _re.compile(r"^f\d{1,2}$")
    _MODIFIERS = {"ctrl", "shift", "alt", "cmd", "meta", "win"}
    _help_key = next((k.get("key", "") for k in _kbs if k.get("command") == "mihrab.openHelp"), "")
    for _k in _kbs:
        for _field in ("key", "mac", "linux", "win"):
            _combo = (_k.get(_field) or "").strip().lower()
            if not _combo:
                continue
            for _chord in _combo.split():
                _parts = [p for p in _chord.split("+") if p]
                if not _parts:
                    continue
                assert (len(_parts) > 1 or _FUNCTION_KEY.match(_parts[-1])
                        or _parts[-1] in _MODIFIERS), (
                    f"اختصارُ «{_k.get('command')}» يستعمل مفتاحًا حرفيًّا بلا مُعدِّل "
                    f"(«{_chord}») — يُبتلَع حرفًا في المحرّر بدل أن يُنفَّذ [DX-03]")
    _steps_md = " ".join(
        _read(os.path.join(ext, "media", m)) for m in os.listdir(os.path.join(ext, "media"))
        if m.endswith(".md"))
    assert _help_key and _help_key.upper() in _steps_md.upper(), (
        f"اختصارُ المساعدة «{_help_key}» غيرُ مسرودٍ في وسائط الجولة — الاختصارُ الذي لا "
        f"يُعثَر عليه اختصارٌ غيرُ موجود [DX-03]")

    # (٢) كلّ أمر معلَن في المانيفست مُسجَّل فعلًا (احتواء لا تطابق تامّ: يجوز أن يسجّل JS
    #     أمرًا داخليًّا غير معلَن، لكن كلّ معلَن يجب أن يُنفَّذ). يُعاد استعمال المسح الموزّع
    #     أعلاه (`_wreg`) بدل مسحٍ ثانٍ مقصورٍ على نقطة الدخول: كان الثاني أضيق من الأوّل،
    #     فيمرّ أمرٌ سجّلته وحدةٌ مستقلّةٌ في الأوّل ويسقط في الثاني — تناقضٌ في الحارس نفسِه.
    manifest_cmds = {c.get("command") for c in contrib.get("commands", [])}
    assert manifest_cmds, "لا أوامر معلَنة في امتداد الترحيب"
    missing = manifest_cmds - _wreg
    assert not missing, f"أوامر معلَنة في المانيفست بلا registerCommand في JS: {missing}"
    # كلّ أمر معلَن له عنوان غير فارغ (يظهر في لوحة الأوامر).
    for c in contrib.get("commands", []):
        assert c.get("title"), f"أمر بلا عنوان: {c.get('command')}"

    # (٣) الجولة: خطوات تشير لوسائط ماركداون موجودة، ومعرّفات فريدة، وactivationEvents مربوط.
    walks = contrib.get("walkthroughs", [])
    assert walks, "لا جولات (walkthroughs) في امتداد الترحيب"
    seen_step_ids = set()
    for w in walks:
        assert w.get("id") and w.get("title") and w.get("description"), f"عقد جولة ناقص: {w.get('id')}"
        # ملاحظة: onWalkthrough:<id> يولّده VS Code تلقائيًّا من contributes.walkthroughs (≥1.74)،
        # فلا نُلزِمه صراحةً في activationEvents (كان زائدًا يحذّر منه المحرّر). التنشيط مضمون بـ
        # onStartupFinished (يُفحَص أعلاه) + التوليد التلقائيّ. [تدقيق #6]
        steps = w.get("steps", [])
        assert steps, f"جولة بلا خطوات: {w['id']}"
        for st in steps:
            sid = st.get("id")
            assert sid and sid not in seen_step_ids, f"معرّف خطوة مفقود/مكرّر: {sid}"
            seen_step_ids.add(sid)
            assert st.get("title") and st.get("description"), f"خطوة ناقصة: {sid}"
            md = (st.get("media") or {}).get("markdown")
            assert md, f"خطوة بلا وسيط ماركداون: {sid}"
            mp = os.path.join(ext, *md.lstrip("./").split("/"))
            assert os.path.isfile(mp), f"وسيط جولة مفقود: {md} (للخطوة {sid})"
            # أيّ رابط command: في وصف الخطوة يجب أن يشير لأمر معلَن (لا رابط ميّت).
            # وأوامرُ المنبع المستدعاةُ من الجولة تُسرَد **بالاسم** لا بقاعدةٍ عامّة
            # (`workbench.*` مثلًا): قاعدةٌ عامّةٌ تُمرِّر خطأً مطبعيًّا في اسمٍ منبعيّ،
            # والقائمةُ الصريحةُ تُفشِله. وكلُّ اسمٍ هنا متحقَّقٌ منه في المنبع المثبَّت.
            for cmd in _re.findall(r"command:([A-Za-z0-9_.]+)", st["description"]):
                assert cmd in manifest_cmds or cmd in UPSTREAM_CMDS_IN_WALKTHROUGH, (
                    f"رابط أمر ميّت «{cmd}» في الخطوة {sid}")


@check("امتداد الترحيب يعمل قبل الثقة بالمجلد، ولا يُطفأ تنبيهُه الأمنيُّ من مجلّدٍ لم يُوثَق به [T651]",
       subject="extensions/mihrab-welcome/package.json", reads=[])
def _untrusted_workspaces():
    """بلا الإعلان يعطّل المنبعُ كلَّ امتدادٍ له `main` في الوضع المقيّد، ولو كان مدمجًا. فيغيب كاشفُ قلب الاتّجاه حيث يلزم أكثر،
    وعلى الخادم تعمل بعد الثقة نسخةُ المتصفّح مكانَه إلى إعادة الفتح: لا أوامرَ عقدةٍ في أوّل جلسة، وجولةُ الترحيب تُفتح مرّتين."""
    pkg = json.load(open(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json"), encoding="utf-8"))
    trust = pkg.get("capabilities", {}).get("untrustedWorkspaces", {})
    # ‏`limited` لا `true`: المنبعُ لا يقرأ `restrictedConfigurations` إلّا معها.
    assert trust.get("supported") == "limited", (
        "‏mihrab-welcome لا يُعلن أنّه يعمل قبل الثقة إلّا إعدادًا (`supported` = %r): بلا إعلانٍ يُعطَّل في الوضع المقيّد، ومع true يُطفئ المجلّدُ تنبيهَ اللصق [T651]" % (trust.get("supported"),))
    assert "mihrab.clipboard.pasteNotice" in trust.get("restrictedConfigurations", []), (
        "إعداداتُ مجلّدٍ لم يُوثَق به تُطفئ تنبيهَ اللصق [T651]")
    assert trust.get("description", "").strip(), "المنبعُ يعرض `description` في صفحة الإضافة، وهو فارغ [T651]"


@check("مداخلُ المتصفّح موصولةٌ وخاليةٌ من العقدة [WEB-06]",
       subject="extensions/mihrab-welcome/package.json", reads=["extensions/mihrab-welcome/extension.web.js", "build/patch_bundle_extensions.py"])
def _web_extension_entries():
    """‏`main` بلا `browser` ⇒ الامتدادُ **يسقط من بناء المتصفّح كلِّه**، لا ميزةٌ منه.

    والقاعدةُ منبعيّة: مضيفُ الويب لا يُحمِّل امتدادًا بلا `browser`، فلا تُقرأ حتّى
    مساهماتُه التصريحيّة. وأثرُها مقيسٌ لا مفترَض: بناءُ محرابٍ الثابتُ خرج بلا
    جولاتِ ترحيبه — غيابٌ من حقلٍ واحدٍ ناقص، وصامت (لا رسالةَ ولا سجلّ: امتدادٌ لا يُحمَّل لا يشكو).

    والحارسُ يقيس **أربعةَ مفاصلَ لا نيّة**:
      (أ) الحقلُ موجودٌ ويشير إلى ما يكتبه البناءُ فعلًا لا إلى مسارٍ مُخترَع؛
      (ب) المصدرُ موجودٌ على القرص — والمانيفستُ يَعِد به؛
      (ج) حلقةُ الحزم في `patch_bundle_extensions.py` تسمّي الامتدادَ بالاسم؛
      (د) **ولا وحدةَ عقدةٍ تبلغه عبر أيّ سلسلةِ استيراد**. والأخيرُ هو الانحدارُ
          الواقعيُّ: يكفي أن يستورد فرعٌ من الشجرة `fs` يومًا ليفشل الحزمُ في البناء
          — أو أسوأ، ليمرّ ويسقط التنشيطُ عند المستخدم. فتُمشى السلسلةُ هنا في
          أجزاء من الثانية، بلا esbuild وبلا بناء.
    """
    import re as _re
    NODE_BUILTINS = {
        "fs", "path", "os", "child_process", "crypto", "util", "url", "http", "https",
        "net", "tls", "stream", "zlib", "worker_threads", "module", "vm", "process",
        "buffer", "events", "assert", "readline", "tty", "dns", "cluster", "perf_hooks",
    }
    inject = _read(os.path.join(ROOT, "build", "patch_bundle_extensions.py"))
    reach = {}
    for name in ("mihrab-welcome",):
        base = os.path.join(ROOT, "extensions", name)
        assert os.path.isdir(base), f"امتدادٌ مفقود: extensions/{name} — لا يُقاس ما يبلغه في الويب [WEB-06]"
        pkg = json.load(open(os.path.join(base, "package.json"), encoding="utf-8"))
        if not pkg.get("main"):
            continue  # امتدادٌ تصريحيٌّ بحت: يعمل في الويب بلا مدخل
        browser = pkg.get("browser")
        assert browser == "./dist/web/extension.js", (
            "‏%s: `browser` = %r — وبلا هذا الحقل يسقط الامتدادُ من بناء المتصفّح "
            "كلِّه، لا مساهماتِه التصريحيّةَ حتّى [WEB-06]" % (name, browser))
        src = os.path.join(base, "extension.web.js")
        assert os.path.isfile(src), (
            "‏%s: المانيفستُ يَعِد بـ%s ولا `extension.web.js` يُحزَم منه [WEB-06]"
            % (name, browser))
        assert "for _wext in mihrab-welcome;" in inject, (
            "حلقةُ حزم مداخل المتصفّح غابت عن كتلة الحقن في build/patch_bundle_extensions.py — المانيفستُ يَعِد والبناءُ "
            "لا يفي [WEB-06]")
        assert "dist/web/extension.js" in inject and "esbuild" in inject, (
            "كتلةُ الحقن في build/patch_bundle_extensions.py لا تحزم إلى `dist/web/extension.js` بـesbuild [WEB-06]")

        # (د) مشيُ سلسلة الاستيراد. يُتتبَّع النسبيُّ وحدَه؛ والمُطلَقُ إمّا `vscode`
        #     (يحلّها المضيف) وإمّا مبنيٌّ في العقدة فيُرفَض باسم السلسلة التي أوصلته.
        seen = set()
        reach[name] = seen
        stack = [(os.path.abspath(src), ())]
        while stack:
            f, chain = stack.pop()
            if f in seen or not os.path.isfile(f):
                continue
            seen.add(f)
            here = chain + (os.path.relpath(f, base).replace(os.sep, "/"),)
            # ‏`_code` لا `_read`: توثيقُ هذه الوحدات يذكر `require("fs")` بحرفيّته
            # ليشرح الفخَّ — فقراءةُ الخامِ تُحصي الشرحَ استيرادًا وتُنذِر كاذبةً.
            for req in _re.findall(r'require\(\s*"([^"]+)"\s*\)', _code(_read(f))):
                if req == "vscode":
                    continue
                if not req.startswith("."):
                    bare = req[5:] if req.startswith("node:") else req
                    assert bare not in NODE_BUILTINS, (
                        "‏%s: وحدةُ العقدة «%s» تبلغ مدخلَ المتصفّح عبر %s — وesbuild "
                        "يحلّ `require` نصًّا، فحتّى داخلَ دالّةٍ لا تُستدعى هناك "
                        "يسقط الحزمُ [WEB-06]" % (name, req, " ⇐ ".join(here)))
                    continue
                nxt = os.path.normpath(os.path.join(os.path.dirname(f), req))
                if not nxt.endswith(".js"):
                    nxt += ".js"
                stack.append((nxt, here))

    # وكلُّ أمرٍ معلَنٍ في مانيفست الترحيب يجد مُسجِّلًا في **المدخلَين**: مدخلُ العقدة
    # يُفحَص في حارسٍ سابق، والمتصفّحُ يقرأ المانيفستَ نفسَه — فأمرٌ بلا مُسجِّلٍ هناك
    # يردّ «الأمرُ غيرُ معروف»، وهي رسالةُ عطبٍ يقرؤها المستخدمُ خللًا في جهازه لا
    # حدًّا معلَنًا في منتَج. (والحدُّ المعلَنُ يُعلَّم؛ العطبُ المزعومُ يُفقِد الثقة.)
    wbase = os.path.join(ROOT, "extensions", "mihrab-welcome")
    if "mihrab-welcome" in reach:
        # المعرّفُ قد يُذكَر حرفيًّا في المدخل أو يُستورَد ثابتًا من وحدته، فتُقرأ
        # **كلُّ وحدةٍ يبلغها المدخلُ فعلًا** — لا قائمةٌ مكتوبةٌ بيد. وقد كتبتُ القائمةَ
        # أوّلًا فسقط منها `help-panel` وحدَه، فأنذر الحارسُ بحقٍّ عن أمرٍ مُسجَّل:
        # قائمةُ يدٍ تُنتِج إنذارًا كاذبًا اليوم وصمتًا كاذبًا غدًا. والمجموعةُ محسوبةٌ
        # سلفًا في مشي السلسلة أعلاه، فلا قراءةَ ثانيةً للشجرة.
        blob = "\n".join(_read(f) for f in sorted(reach["mihrab-welcome"]))
        pkg = json.load(open(os.path.join(wbase, "package.json"), encoding="utf-8"))
        declared = [c["command"] for c in pkg["contributes"]["commands"]]
        missing = [c for c in declared if ('"%s"' % c) not in blob]
        assert not missing, (
            "أوامرُ معلَنةٌ بلا مُسجِّلٍ في مدخل المتصفّح: " + "، ".join(missing) +
            " — والمانيفستُ واحدٌ للمنصّتين، فتظهر في لوحة أوامر المتصفّح وتردّ «الأمرُ "
            "غيرُ معروف» بدل أن تقول ما الحدُّ وأين البديل [WEB-06]")


@check("المستكشفُ الفارغُ في المتصفّح بزرٍّ واحدٍ لفتح المجلّد: زرِّ المنبع، ولا زرَّ من الترحيب [T417]",
       subject="extensions/mihrab-welcome/package.json")
def _explorer_single_open_button():
    pkg = json.loads(_read(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json")))
    # الاسمان لعرضٍ واحد: المنبعُ يحوّل ‏`explorer` (الاسمَ الموثَّق) إلى ‏`workbench.explorer.emptyView` (‏viewsWelcomeExtensionPoint.ts).
    views = [v for v in pkg["contributes"]["viewsWelcome"] if v["view"] in ("explorer", "workbench.explorer.emptyView")]
    assert {v.get("when") for v in views if "ولا شيءَ يُرفَع" in v["contents"]} >= {
            "isWeb && !remoteName && hasWebFileSystemAccess", "isWeb && !remoteName && !hasWebFileSystemAccess"}, (
        "لا كتلةَ للمستكشف الفارغ في المتصفّح تقول «ولا شيءَ يُرفَع» — ومنها وحدَها يعرف الزائرُ أنّ ملفّاتِه لا تُرفَع [WEB-06]")
    # سطرٌ كلُّه رابطٌ يرسمه المنبعُ زرًّا، وقد يكون للرابط عنوانٌ فيه قوس (‏linkedText.ts).
    dup = [ln for v in views for ln in v["contents"].split("\n") if re.fullmatch(r"\s*\[[^\]]+\]\([^)\s]+(?: ([\"']).+?\1)?\)\s*", ln)]
    assert not dup, f"زرٌّ ثانٍ في المستكشف الفارغ بجانب زرّ المنبع «فتح المجلد» الذي يعمل بالرقعة 050: {dup} [T417]"
