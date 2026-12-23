# -*- coding: utf-8 -*-
"""فحصُ `build/patch_crash_dialog_reason.py` [T169]: رسالةُ انهيار الصفحة عنوانُها `appGone` وحدها، والسببُ مترجَمًا
والرمزُ بين علامتي LRM في سطر التفاصيل، على لقطة L1؛ ولكلّ كلمةٍ من كلمات Electron ترجمةٌ عربيّة في حزمة اللغة.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_crash_dialog_reason` (نحو ثانية)،
و`--where build/patch_crash_dialog_reason.py` يسرده.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._patchers import _diff_lines
from lint_checks._framework import M, ROOT, _read, _upstream, check

_REL = "src/vs/platform/windows/electron-main/windowImpl.ts"
_MODULE = "vs/platform/windows/electron-main/windowImpl"
_PACK = "extensions/language-pack-ar/translations/main.i18n.json"
# كلماتُ ‏RenderProcessGoneDetails.reason في Electron، مكتوبةً هنا من توثيقه لا مقروءةً من المرقِّع: فلو أسقط
# المرقِّعُ كلمةً احمرّ الفحص.
_REASONS = ("clean-exit", "abnormal-exit", "killed", "crashed", "oom", "launch-failed", "integrity-failure",
            "memory-eviction")
_LRM = "\\u200e"  # كما في مصدر TS: سلسلةُ الهروب لا المحرفُ نفسُه

# ما يحذفه المرقِّع من المنبع، سطرًا سطرًا: العنوانُ بفرعيه، وأوّلُ سطر التفاصيل وآخرُه.
_UPSTREAM_DELS = [
    "\t\t\t\t\tlet message: string;",
    "\t\t\t\t\tif (!details) {",
    "\t\t\t\t\t\tmessage = localize('appGone', \"The window terminated unexpectedly\");",
    "\t\t\t\t\t} else {",
    "\t\t\t\t\t\tmessage = localize('appGoneDetails', \"The window terminated unexpectedly (reason: '{0}', code: '{1}')\","
    " details.reason, details.exitCode ?? '<unknown>');",
    "\t\t\t\t\t}",
    "\t\t\t\t\t\tdetail: this._config?.workspace ?",
    "\t\t\t\t\t\t\tlocalize('appGoneDetailEmptyWindow', \"We are sorry for the inconvenience. You can open a new empty window"
    " to start again.\"),",
]
_DETAIL_MID = ("\t\t\t\t\t\t\tlocalize('appGoneDetailWorkspace', \"We are sorry for the inconvenience. You can reopen the window to"
               " continue where you left off.\") :")
_TITLE = "\t\t\t\t\tconst message = localize('appGone', \"The window terminated unexpectedly\");"
_REASON_LINE = ("\t\t\t\t\tconst mihrabGone = details ? '\\n\\n' + localize('mihrab.appGoneReason', \"Reason: {0} (code: {1})\","
                " mihrabGoneReason(details.reason), mihrabLtr(String(details.exitCode ?? '<unknown>'))) : '';"
                " /* mihrab-gone-reason */")
_LTR = "\t\t\t\t\tconst mihrabLtr = (text: string) => '" + _LRM + "' + text + '" + _LRM + "';"
_DEFAULT = "\t\t\t\t\t\t\tdefault: return mihrabLtr(reason ?? '<unknown>');"
_DETAIL_END = ("\t\t\t\t\t\t\tlocalize('appGoneDetailEmptyWindow', \"We are sorry for the inconvenience. You can open a new empty"
               " window to start again.\")) + mihrabGone,")


def _case(reason):
    return f"\t\t\t\t\t\t\tcase '{reason}': return localize('mihrab.goneReason.{reason}', \"{reason}\");"


# المضافُ كلُّه بترتيبه، مكتوبًا هنا لا مقروءًا من المرقِّع: سطرٌ زائدٌ أو متغيّرٌ في أيّ موضعٍ يحمرّ.
_WANT_ADDS = [
    "\t\t\t\t\t// Mihrab [T169]: the title is one short sentence in every language; reason and code move to the detail,",
    "\t\t\t\t\t// the reason as a localized noun, and the code between LRM marks so its minus sign stays in front in RTL text.",
    _TITLE,
    _LTR,
    "\t\t\t\t\tconst mihrabGoneReason = (reason: string | undefined): string => {",
    "\t\t\t\t\t\tswitch (reason) {",
    *[_case(r) for r in _REASONS],
    _DEFAULT,
    "\t\t\t\t\t\t}",
    "\t\t\t\t\t};",
    _REASON_LINE,
    "\t\t\t\t\t\tdetail: (this._config?.workspace ?",
    _DETAIL_END,
]


def _run(path):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_crash_dialog_reason.py"), path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _crash_errors(before, after):
    """ما يخالف العقدَ في فرق المُرقِّع. يقرأ ما كتبه لا أين وقعت مراسيه: العنوانُ بلا معاملات، ولكلّ كلمةٍ فرعُها،
    والمجهولةُ والرمزُ بين علامتي LRM، وسطرُ السبب يُلحق بالتفاصيل لا يحلّ محلّها."""
    errs = []
    dels, adds = _diff_lines(before, after)
    if dels != _UPSTREAM_DELS:
        errs.append(f"حُذف {dels[:3]}… لا العنوانُ بفرعيه وطرفا التفاصيل وحدها")
    if adds != _WANT_ADDS:
        odd = [a for a in adds if a not in _WANT_ADDS] or [w for w in _WANT_ADDS if w not in adds]
        errs.append(f"المضافُ ليس قائمةَ الرقعة بترتيبها (أوّلُ ما يخالف: {odd[:1]})")
    if "appGoneDetails" in after:
        errs.append("قالبُ appGoneDetails باقٍ: السببُ والرمزُ ما زالا في العنوان")
    if adds.count(_TITLE) != 1:
        errs.append("العنوانُ ليس localize('appGone') وحدها مرّةً واحدة")
    missing = [r for r in _REASONS if adds.count(_case(r)) != 1]
    if missing:
        errs.append(f"كلماتُ Electron بلا فرعٍ يترجمها: {missing}")
    extra = [a for a in adds if "case '" in a and a not in {_case(r) for r in _REASONS}]
    if extra:
        errs.append(f"فروعٌ لكلماتٍ لا يعرفها الفحص: {extra[:2]}")
    if adds.count(_DEFAULT) != 1:
        errs.append("الكلمةُ المجهولة لا تمرّ بين علامتي LRM")
    if adds.count(_LTR) != 1:
        errs.append("mihrabLtr لا تحيط النصَّ بعلامتي LRM")
    if adds.count(_REASON_LINE) != 1:
        errs.append("سطرُ السبب ليس «Reason: {0} (code: {1})» بالسبب مترجَمًا والرمزِ بين علامتي LRM موسومًا")
    if adds.count(_DETAIL_END) != 1:
        errs.append("سطرُ السبب لا يُلحق بالتفاصيل")
    return errs


@check("رسالةُ انهيار الصفحة: العنوانُ appGone وحدها، والسببُ مترجَمًا والرمزُ بين علامتي LRM في التفاصيل، "
       "والمُرقِّعُ يُعيد التشغيلَ بلا أثر ولا يكتب نصفَ رقعة [T169]",
       subject="build/patch_crash_dialog_reason.py", reads=["tests/apply/snapshot/" + _REL])
def _crash_output():
    """قِيس: العنوانُ «… (السبب: 'crashed'، الرمز: '-2147483645')» على سطرين، والسالبُ يقفز إلى آخر الرمز. والفحصُ
    يُشغِّل المرقِّعَ على اللقطة مرّتين ويقرأ الفرق، ثمّ على CRLF، ثمّ بكلّ مرساةٍ مكرَّرةً ثمّ غائبةً فيجب أن يفشل
    صراحةً والملفُّ كما هو — والمرساةُ الثانية غائبةً تثبت أنّ الأولى لا تُكتب وحدها."""
    tmp = tempfile.mkdtemp(prefix="mihrab-crash-reason-")
    try:
        dst = os.path.join(tmp, "windowImpl.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/")), dst)
        before = _read(dst)
        for line in _UPSTREAM_DELS:
            assert before.count(line + "\n") >= 1, f"سطرُ المنبع {line.strip()[:60]} غائبٌ من اللقطة (تغيّر المنبع؟)"
        rc, msg = _run(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc}: {msg[:200]}"
        after = _read(dst)
        errs = _crash_errors(before, after)
        assert not errs, "؛ ".join(errs)
        rc, msg = _run(dst)
        assert rc == 0 and _read(dst) == after, f"التشغيلُ الثاني غيّر الملفّ أو فشل ({rc}): {msg[:200]}"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(before.replace("\n", "\r\n"))
        rc, msg = _run(dst)
        crlf = _read(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc} على CRLF: {msg[:200]}"
        assert crlf.count("\n") == crlf.count("\r\n") and crlf.replace("\r\n", "\n") == after, \
            "المخرَجُ على شجرة CRLF ليس الفرقَ نفسَه بنهاياتها (سطرٌ بنهاية LF وسط CRLF)"
        title_line, detail_line = _UPSTREAM_DELS[4], _UPSTREAM_DELS[7]
        for label, bad in [
            ("العنوانُ مكرَّر", before + "\n".join(_UPSTREAM_DELS[:6]) + "\n"),
            ("العنوانُ غائب", before.replace(title_line, title_line.replace("appGoneDetails", "appGoneDetailz"))),
            ("التفاصيلُ مكرَّرة", before + "\n".join([_UPSTREAM_DELS[6], _DETAIL_MID, _UPSTREAM_DELS[7]]) + "\n"),
            ("التفاصيلُ غائبة", before.replace(detail_line, detail_line.replace("start again", "begin again"))),
        ]:
            assert bad != before, f"حالةُ «{label}» لم تغيّر اللقطة"
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(bad)
            rc, msg = _run(dst)
            assert rc != 0 and _read(dst) == bad, f"المُرقِّعُ مرّ و«{label}» أو كتب نصفَ رقعة ({rc}): {msg[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # اختبارُ الحكم: سلبيّاتٌ من المخرَج نفسِه، ولكلٍّ الحكمُ الذي يجب أن يمسكها.
    for label, bad, want in [
        ("سطرٌ زائدٌ في الكتلة", after.replace(_TITLE + "\n", _TITLE + "\n\t\t\t\t\tvoid 0;\n", 1),
         "المضافُ ليس قائمةَ الرقعة"),
        ("switch على غير السبب", after.replace("switch (reason) {", "switch (details?.reason) {", 1),
         "المضافُ ليس قائمةَ الرقعة"),
        ("كلمةٌ بلا فرع", after.replace(_case("oom") + "\n", "", 1), "بلا فرعٍ يترجمها"),
        ("فرعٌ زائد", after.replace(_case("oom") + "\n", _case("oom") + "\n" + _case("gone") + "\n", 1),
         "لا يعرفها الفحص"),
        ("المجهولةُ بلا LRM", after.replace(_DEFAULT, _DEFAULT.replace("mihrabLtr(reason ?? '<unknown>')", "reason ?? ''")),
         "الكلمةُ المجهولة"),
        ("الرمزُ بلا LRM", after.replace(_REASON_LINE, _REASON_LINE.replace(
            "mihrabLtr(String(details.exitCode ?? '<unknown>'))", "String(details.exitCode ?? '<unknown>')")), "سطرُ السبب"),
        ("السببُ غيرُ مترجَم", after.replace(_REASON_LINE, _REASON_LINE.replace("mihrabGoneReason(details.reason)",
                                                                              "details.reason ?? ''")), "سطرُ السبب"),
        ("LRM علامةٌ أخرى", after.replace(_LTR, _LTR.replace(_LRM, "\\u200f")), "mihrabLtr"),
        ("التفاصيلُ بلا سطر السبب", after.replace(_DETAIL_END, _DETAIL_END.replace(" + mihrabGone,", ",")), "لا يُلحق"),
        ("العنوانُ بالقالب القديم", after.replace(_TITLE, _UPSTREAM_DELS[4].replace("\t\t\t\t\t\tmessage =",
                                                                                  "\t\t\t\t\tconst message =")),
         "appGoneDetails"),
    ]:
        assert bad != after, f"اختبارُ الحكم «{label}» لم يغيّر شيئًا"
        errs = _crash_errors(before, bad)
        assert any(want in e for e in errs), f"الفحصُ لم يمسك «{label}» بحكم «{want}» (أحكامُه: {errs})"


_ARABIC = re.compile(r"[؀-ۿ]")
_LATIN = re.compile(r"[A-Za-z]")


def _pack_errors(entries, reasons):
    """ما ينقص حزمةَ اللغة: لكلّ كلمةٍ ترجمةٌ عربيّةٌ بلا حرفٍ لاتينيّ، وسطرُ السبب بمعاملَيه بلا علامات اقتباس،
    والعنوانُ بلا معاملات."""
    errs = []
    for r in reasons:
        v = entries.get("mihrab.goneReason." + r, "")
        if not _ARABIC.search(v) or _LATIN.search(v):
            errs.append(f"mihrab.goneReason.{r} = {v!r} ليست كلمةً عربيّة")
    line = entries.get("mihrab.appGoneReason", "")
    if not _ARABIC.search(line) or "{0}" not in line or "{1}" not in line or "'" in line:
        errs.append(f"mihrab.appGoneReason = {line!r}: لا عربيّةً بـ{{0}} و{{1}} بلا علامات اقتباس")
    title = entries.get("appGone", "")
    if "{" in title or not _ARABIC.search(title) or _LATIN.search(title):
        errs.append(f"appGone = {title!r}: لا جملةً عربيّةً بلا معاملات")
    return errs


# أسطرُ التفاصيل الثلاثة: TaskDialog على ويندوز يرسم الفقرةَ من اليسار، فتُضمَّن يمينًا بين RLE وPDF.
_RLE, _PDF = "\u202b", "\u202c"
_EMBEDDED = ("mihrab.appGoneReason", "appGoneDetailWorkspace", "appGoneDetailEmptyWindow")
_MARKS = re.compile("[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def _embed_errors(contents):
    """ما يخالف تضمينَ الأسطر الثلاثة: زوجٌ واحدٌ يحيط النصَّ كلَّه ولا علامةَ اتّجاهٍ غيره، ولا RLE أو PDF في نصٍّ آخر من الحزمة."""
    errs = []
    entries = contents.get(_MODULE, {})
    for key in _EMBEDDED:
        v = entries.get(key, "")
        if v[:1] != _RLE or v[-1:] != _PDF or _MARKS.search(v[1:-1]):
            errs.append(f"{key} = {ascii(v[:1])}…{ascii(v[-1:])}: لا زوجَ RLE وPDF واحدًا حول النصّ كلِّه")
    others = [f"{mod}:{key}" for mod, es in contents.items() for key, v in es.items()
              if (_RLE in v or _PDF in v) and not (mod == _MODULE and key in _EMBEDDED)]
    if others:
        errs.append(f"RLE أو PDF في غير أسطر التفاصيل الثلاثة: {others[:3]}")
    return errs


@check("أسطرُ التفاصيل الثلاثة في رسالة الانهيار مضمَّنةٌ يمينًا بزوج RLE وPDF واحد، ولا أثرَ لهما في غيرها من حزمة اللغة [T169]",
       subject="build/patch_crash_dialog_reason.py", reads=[_PACK])
def _crash_embedding():
    """قِيس على ويندوز 2025: مربّعُ النظام يرسم الفقرةَ من اليسار، فيقع الرمزُ يمينَ «السبب: انهيار» وتقفز النقطةُ إلى أوّل
    الجملة؛ وبالعلامتين استقام الترتيب. وتُكتبان ‏\\u202b و‏\\u202c صريحتين في الملفّ: المحرفُ الخفيُّ لا يُرى في المراجعة."""
    raw = _read(os.path.join(ROOT, *_PACK.split("/")))
    contents = json.loads(raw)["contents"]
    errs = _embed_errors(contents)
    if _RLE in raw or _PDF in raw:
        errs.append("RLE أو PDF محرفٌ خفيٌّ في main.i18n.json — اكتبه صريحًا \\u202b و\\u202c")
    assert not errs, "؛ ".join(errs)
    good = contents[_MODULE]
    line = good["mihrab.appGoneReason"]

    def bad(**kv):
        return {**contents, _MODULE: {**good, **kv}}
    for label, tree, want in [
        ("بلا RLE", bad(**{"mihrab.appGoneReason": line[1:]}), "mihrab.appGoneReason ="),
        ("بلا PDF", bad(appGoneDetailWorkspace=good["appGoneDetailWorkspace"][:-1]), "appGoneDetailWorkspace ="),
        ("زوجان", bad(**{"mihrab.appGoneReason": _RLE + line + _PDF}), "mihrab.appGoneReason ="),
        ("علامةٌ في الوسط", bad(**{"mihrab.appGoneReason": line.replace("{1}", "\u2066{1}\u2069")}), "mihrab.appGoneReason ="),
        ("الهروبُ نصًّا لا علامة", bad(appGoneDetailEmptyWindow="\\u202b" + good["appGoneDetailEmptyWindow"][1:]),
         "appGoneDetailEmptyWindow ="),
        ("في نصٍّ آخر من الوحدة", bad(appStalledDetail=_RLE + "س" + _PDF), "في غير أسطر التفاصيل"),
        ("في وحدةٍ أخرى", {**contents, "vs/x": {"appGoneDetailWorkspace": _RLE + "س"}}, "في غير أسطر التفاصيل"),
    ]:
        assert any(want in e for e in _embed_errors(tree)), f"حكمُ التضمين لم يمسك «{label}»"


def _electron_reasons(dts):
    """كلماتُ ‏`RenderProcessGoneDetails.reason` في electron.d.ts بترتيبها؛ ‏() إن لم توجد الواجهة."""
    m = re.search(r"interface RenderProcessGoneDetails \{.*?\breason: \(([^)]*)\);", dts, re.S)
    return tuple(re.findall(r"'([^']+)'", m.group(1))) if m else ()


@check("لكلّ كلمةٍ من كلمات Electron الثماني ترجمةٌ عربيّة، وسطرُ السبب بمعاملَيه في حزمة اللغة، والمرقِّعُ يعرف الكلماتِ نفسَها [T169]",
       subject="build/patch_crash_dialog_reason.py",
       reads=[_PACK, "build/patch_crash_dialog_reason.py", "patches/manifest.py"])
def _crash_translations():
    """المفاتيحُ الجديدة نصُّها الإنجليزيّ كلمةُ Electron، فبلا ترجمتها يعود السببُ إنجليزيًّا كما كان. وحزمةُ اللغة تُخبز
    في nls.messages.json بالوحدة والمفتاح (‏build/bake_nls_arabic.py)، فالترجمةُ في وحدة windowImpl نفسِها. ومعنى سطر
    السبب قائمٌ على أنّ ‏details هي ما يمرّره Electron كما هو: عقدٌ [T169] في UPSTREAM_CONTRACTS."""
    entries = json.loads(_read(os.path.join(ROOT, *_PACK.split("/"))))["contents"].get(_MODULE, {})
    errs = _pack_errors(entries, _REASONS)
    sys.path.insert(0, os.path.join(ROOT, "build"))
    try:
        import patch_crash_dialog_reason as patcher
    finally:
        sys.path.pop(0)
    dts = _upstream("vscode/.build/typings/electron.d.ts", "كلماتُ RenderProcessGoneDetails.reason في Electron المبنيّ [T169]")
    # قارئُ الكلمات يُختبر على مقطعٍ وهميّ هنا، فيُقاس محلّيًّا بلا المنبع.
    fake = ("export interface RenderProcessGoneDetails {\n  /**\n   * `crashed` - Process crashed\n   */\n"
            "  reason: ('clean-exit' | 'crashed');\n  exitCode: number;\n}\ninterface Other {\n  reason: ('x');\n}\n")
    assert _electron_reasons(fake) == ("clean-exit", "crashed"), f"قارئُ كلمات Electron يقرأ المقطعَ الوهميّ {_electron_reasons(fake)}"
    assert _electron_reasons("interface Other {\n  reason: ('x');\n}\n") == (), "قارئُ كلمات Electron يقرأ واجهةً أخرى"
    if dts:
        got = _electron_reasons(_read(dts))
        if got != _REASONS:
            errs.append(f"كلماتُ Electron المبنيّ {got} لا {_REASONS} — كلمةٌ جديدة تمرّ إنجليزيّة: أضِفها وترجمتَها")
    if tuple(patcher.REASONS) != _REASONS:
        errs.append(f"كلماتُ المرقِّع {patcher.REASONS} ليست كلماتِ Electron الثماني")
    if not any(rel == _REL and "'render-process-gone', (event, details) => details)" in n and "[T169]" in why
               for rel, n, why in M.UPSTREAM_CONTRACTS):
        errs.append("لا عقدَ [T169] في UPSTREAM_CONTRACTS على أنّ details هي RenderProcessGoneDetails كما هي")
    assert not errs, "؛ ".join(errs)
    # اختبارُ الحكم.
    for label, bad, want in [
        ("كلمةٌ بلا ترجمة", {k: v for k, v in entries.items() if k != "mihrab.goneReason.oom"}, "goneReason.oom"),
        ("ترجمةٌ إنجليزيّة", {**entries, "mihrab.goneReason.killed": "killed"}, "goneReason.killed"),
        ("سطرُ السبب باقتباس", {**entries, "mihrab.appGoneReason": "السبب: '{0}' (الرمز {1})"}, "appGoneReason"),
        ("العنوانُ بمعامل", {**entries, "appGone": "انتهت ({0})"}, "appGone"),
        ("العنوانُ إنجليزيّ", {**entries, "appGone": "The window terminated unexpectedly"}, "appGone"),
    ]:
        assert any(want in e for e in _pack_errors(bad, _REASONS)), f"الفحصُ لم يمسك «{label}»"
