# -*- coding: utf-8 -*-
"""رسائلُ الامتدادات المدمجة وقتَ التشغيل (قسمُ `bundle` في ملفّات الحزمة): كلُّ ترجمةٍ تحمل ما في مفتاحها من حواملَ
وأيقوناتٍ وروابط، ولا نصَّ فارغًا ولا متروكًا بالإنجليزيّة بلا سبب، والمفاتيحُ هي ما تناديه شيفرةُ المنبع [T635].

المفتاحُ نصُّ الرسالة الإنجليزيّ، وبعده ‏`/` وتعليقُ المنبع إن وُجد (‏extHostLocalizationService.ts)، فمفتاحٌ تغيّر في
المنبع يعيد رسالتَه إنجليزيّةً بلا خطأ. ويكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.langpack_bundles` (ثانية).
"""
import glob
import json
import os
import re
from collections import Counter

from lint_checks._framework import ROOT, _read, _upstream, check

PATTERN = "extensions/language-pack-ar/translations/extensions/*.i18n.json"

# إضافاتٌ مدمجةٌ تُرجمت رسائلُها كلُّها، ومنها رسائلُ المكتبات في LIBS: غيابُ القسم فيها رجوعٌ إلى الإنجليزيّة.
COVERED = tuple("vscode." + e for e in (
    "configuration-editing", "css-language-features", "debug-auto-launch", "debug-server-ready", "emmet", "extension-editing",
    "git", "git-base", "github", "github-authentication", "grunt", "gulp", "html-language-features", "ipynb", "jake",
    "json-language-features", "markdown-language-features", "media-preview", "merge-conflict", "mermaid-markdown-features",
    "microsoft-authentication", "npm", "php-language-features", "references-view", "simple-browser", "tunnel-forwarding",
    "typescript-language-features"))

# مكتباتٌ في node_modules تقرأ رسائلَها من ترجمة الإضافة نفسِها، وتظهر في لوحة المشكلات: ‏(الإضافة، مجلّدُ شيفرتها).
_CSS = "server/node_modules/vscode-css-languageservice/lib/esm"
LIBS = {
    "vscode.css-language-features": (_CSS,),
    "vscode.html-language-features": (_CSS, "server/node_modules/vscode-html-languageservice/lib/esm"),
    "vscode.json-language-features": ("server/node_modules/vscode-json-languageservice/lib/esm",),
    "vscode.markdown-language-features": ("node_modules/vscode-markdown-languageservice/out",),
}

# نصٌّ يبقى كالإنجليزيّة، وسببُه. ويحمرّ إن تُرجم: يُحذف من هنا أوّلًا.
SAME = {
    ("vscode.git", "yes"): "الجوابُ يعود إلى ssh نفسِه (askpass.ts)، وهو لا يقبل إلّا yes",
    ("vscode.git", "no"): "الجوابُ يعود إلى ssh نفسِه (askpass.ts)، وهو لا يقبل إلّا no",
    ("vscode.git", "Git: {0}"): "اسمُ Git ثمّ رسالتُه كما هي",
    ("vscode.git-base", "URL"): "اختصارٌ يُكتب كما هو",
    ("vscode.configuration-editing", "GitHub"): "اسمُ الموقع",
    ("vscode.configuration-editing", "gist"): "اسمُ خدمةٍ في GitHub",
    ("vscode.simple-browser", "https://example.com"): "مثالٌ لعنوانٍ يُكتب في الحقل",
    ("vscode.css-language-features", "@font-face"): "اسمُ قاعدةٍ في CSS كما تُكتب",
    ("vscode.css-language-features", "@keyframes {0}"): "اسمُ قاعدةٍ في CSS كما تُكتب",
    ("vscode.html-language-features", "@font-face"): "اسمُ قاعدةٍ في CSS كما تُكتب",
    ("vscode.html-language-features", "@keyframes {0}"): "اسمُ قاعدةٍ في CSS كما تُكتب",
}

# ترجمةٌ تُسقط من مفتاحها شيئًا عمدًا: ‏(ما تُسقطه بالضبط، وسببُه). وتحمرّ إن زادت أو أسقطت غيرَه، أو لم تُسقط شيئًا.
RESHAPED = {
    ("vscode.git", "\n and {0} more file{1}..."): (["{1}"], "حرفُ s لجمع الإنجليزيّة"),
    ("vscode.github-authentication", "Open [{0}]({0}) in a new tab and paste your one-time code: {1}"):
        (["{0}"], "الرابطُ خلف «افتح الصفحة» لا عنوانًا مكتوبًا: نصُّ تصميم الهاتف (T405)"),
    **{(f"vscode.{e.lower()}", f"Auto detecting {e} for folder {{0}} failed with error: {{1}}', this.workspaceFolder.name, "
        "err.error ? err.error.toString() : 'unknown"):
       (["{0}", "{1}"], "علامةُ اقتباسٍ أخطأها المنبع: المعاملاتُ داخل النصّ، فلا يملأ الحاملين أحد")
       for e in ("Grunt", "gulp", "Jake")},
}

# كلمةٌ يطلب المنبعُ إبقاءها لاتينيّةً ولها عندنا لفظٌ واحد: واجهتُنا تقول «الفرع» في كلّ موضع، و«نشر Branch» بينها يُقرأ خطأ.
UNLOCKED = {"Branch": "الفرع"}

_COMMENT = re.compile(r"/(?=\{Locked=|The \[?\{|Do not translate|do not change link|Prefix displayed|Typings refers)")
_LOCKED = re.compile(r'\{Locked="(.*?)"\}')
_TOKENS = re.compile(r"\{\d+\}|\$\([\w~-]+\)|\]\([^)\s]*\)|`[^`]*`|command:[\w.-]+|\n")
_ISOLATES = re.compile("[\u2068\u2069]")

_STR = r"""(?:'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\$]|\\.)*`)"""
_CALL = re.compile(r"\bl10n\.t\(\s*(?:(?P<text>" + _STR + r")\s*[,)]|\{\s*(?:comment:\s*(?P<before>\[(?:\s*" + _STR + r"\s*,?)*\s*\]|" + _STR
                   + r")\s*,\s*)?message:\s*(?P<message>" + _STR + r")\s*,?"
                   r"(?:\s*args:\s*\[[^\]]*\]\s*,?)?(?:\s*comment:\s*(?P<comment>\[(?:\s*" + _STR + r"\s*,?)*\s*\]|" + _STR
                   + r")\s*,?)?\s*\}\s*\))", re.S)
_ESCAPE = re.compile(r"\\(?:u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2})|(.))", re.S)


def _js(literal):
    return _ESCAPE.sub(lambda m: chr(int(m[1] or m[2], 16)) if m[1] or m[2] else {"n": "\n", "t": "\t", "r": "\r"}.get(m[3], m[3]),
                       literal[1:-1])


def _code_keys(source):
    """⇒ (مفاتيحُ نداءات `l10n.t` في الشيفرة، عددُ النداءات التي لم تُقرأ)."""
    keys, calls = set(), 0
    for m in _CALL.finditer(source):
        calls += 1
        comment = "".join(_js(s) for s in re.findall(_STR, m["comment"] or m["before"] or ""))
        keys.add(_js(m["text"] or m["message"]) + (f"/{comment}" if comment else ""))
    return keys, len(re.findall(r"\bl10n\.t\(", source)) - calls


def _tree_keys(root, ends=(".ts", ".tsx"), skip=("test", "node_modules", "out", "dist")):
    """مفاتيحُ مجلّدٍ كلِّه، وعددُ نداءاته التي لم تُقرأ. الاختباراتُ والمبنيُّ والمكتباتُ ليست رسائلَ الإضافة."""
    code, unread = set(), 0
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in skip]
        for f in files:
            if f.endswith(ends) and not f.endswith((".d.ts", ".test.ts")):
                keys, n = _code_keys(_read(os.path.join(d, f)))
                code, unread = code | keys, unread + n
    return code, unread


def _uncovered(root):
    """إضافاتٌ في المنبع تنادي l10n.t وليست في COVERED: رسائلُها إنجليزيّةٌ ولا يقول ذلك أحد."""
    return sorted(f"vscode.{e}" for e in os.listdir(root) if f"vscode.{e}" not in COVERED and "test" not in e
                  and os.path.isfile(os.path.join(root, e, "package.json")) and _tree_keys(os.path.join(root, e))[0])


def _tree_selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        for rel, text in (("npm/src/a.ts", "a"), ("npm/b.ts", "b"), ("npm/out/c.ts", "c"), ("npm/dist/d.ts", "d"),
                          ("npm/node_modules/e.ts", "e"), ("npm/node_modules/x/h.js", "h"), ("npm/src/f.test.ts", "f"), ("new-one/src/g.ts", "g"),
                          ("npm/package.json", ""), ("new-one/package.json", "")):
            p = os.path.join(t, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(f"l10n.t('{text}')")
        got = _tree_keys(os.path.join(t, "npm"))
        assert got == ({"a", "b"}, 0), f"قارئُ مجلّد الإضافة أخطأ العيّنة: {got} [T635]"
        lib = _tree_keys(os.path.join(t, "npm", "node_modules"), (".js",), ("test",))
        assert lib == ({"h"}, 0), f"قارئُ المكتبة أخطأ العيّنة: {lib} [T635]"
        assert _uncovered(t) == ["vscode.new-one"], f"إضافةٌ خارج COVERED لا تُرى: {_uncovered(t)} [T635]"


def _coverage_errors(code, bundle):
    return ([f"رسالةٌ في المنبع بعد الرقع بلا ترجمة: {k!r}" for k in sorted(code - set(bundle))]
            + [f"ترجمةٌ لا يناديها المنبعُ بعد الرقع: {k!r}" for k in sorted(set(bundle) - code)])


def _entry_errors(ext, key, ar):
    message = _COMMENT.split(key, 1)[0]
    if not isinstance(ar, str) or not ar.strip():
        return ["ترجمةٌ فارغة"]
    errs, plain = [], _ISOLATES.sub("", ar)
    if (ext, message) in SAME:
        if plain != message:
            errs.append(f"تُرجم ويجب أن يبقى كما هو: {SAME[ext, message]}")
    elif plain == message and re.search(r"[^\W\d_]", _TOKENS.sub("", message)):
        errs.append("متروكٌ بالإنجليزيّة (ترجِمه، أو أضِفه إلى SAME بسببه)")
    # من الترجمة كما هي لا بلا عزل: عزلٌ داخل رابطٍ أو أيقونةٍ يكسرهما.
    want, got = Counter(_TOKENS.findall(message)), Counter(_TOKENS.findall(ar))
    missing, extra = sorted((want - got).elements()), sorted((got - want).elements())
    lost = RESHAPED.get((ext, message), ([],))[0]
    locked = [w for w in _LOCKED.findall(key) if UNLOCKED.get(w, w) not in plain]
    if lost and not missing and not extra:
        errs.append("استثناءٌ بائتٌ في RESHAPED: الترجمةُ تطابق مفتاحَها — احذفه")
    elif missing != lost or extra:
        errs.append(f"اختلّت الحواملُ أو الأيقوناتُ أو الروابطُ أو الأسطر: ناقصٌ {missing}، وزائدٌ {extra}"
                    + (f"، والمأذونُ نقصُه في RESHAPED {lost}" if lost else ""))
    if locked and not lost:
        errs.append(f"كلمةٌ مقفلةٌ في المنبع (Locked) ليست في الترجمة، ولا لفظُها في UNLOCKED: {locked}")
    if ar.count("\u2068") != ar.count("\u2069"):
        errs.append("عزلٌ اتّجاهيٌّ لا يُغلَق (FSI بلا PDI)")
    return errs


@check("رسائلُ الامتدادات المدمجة في حزمة اللغة: كلُّ ترجمةٍ تطابق بنيةَ مفتاحها، والمفاتيحُ مفاتيحُ الشيفرة [T635]", pattern=PATTERN)
def _langpack_bundles_match_code():
    # قارئُ الشيفرة يُقاس أوّلًا على عيّنة: المنبعُ غائبٌ في الفحص السريع، وخطؤه كان سيُرى مفاتيحَ زائدة.
    sample = ("l10n.t('it\\'s {0} \\u2194', a); vscode.l10n.t(\"b\");\nl10n.t({\n message: 'c',\n args: [x.y],\n"
              " comment: ['The [{0}]', '{L}']\n}); l10n.t({ comment: 'C', message: 'd' }); l10n.t(name)")
    assert _code_keys(sample) == ({"it's {0} \u2194", "b", "c/The [{0}]{L}", "d/C"}, 1), f"قارئُ l10n.t أخطأ العيّنة: {_code_keys(sample)} [T635]"
    assert len(_coverage_errors({"a", "b"}, {"b": "", "c": ""})) == 2, "مقارنةُ المفاتيح لا ترى ناقصًا أو زائدًا [T635]"

    _tree_selftest()
    root = _upstream("vscode/extensions", "إضافاتُ المنبع التي تنادي l10n.t [T635]")
    out = _uncovered(root) if root else []
    assert not out, f"إضافاتٌ في المنبع رسائلُها بلا ترجمة، وليست في COVERED: {out} [T635]"

    paths = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert len(paths) > 1, f"‏{PATTERN} يطابق أقلَّ من ملفّين — نُقلت الحزمة؟ حدِّث PATTERN [T635]"
    bad, seen, used = [], set(), set()
    for path in paths:
        rel, ext = os.path.relpath(path, ROOT).replace(os.sep, "/"), os.path.basename(path)[:-len(".i18n.json")]
        bundle = json.loads(_read(path))["contents"].get("bundle")
        if not bundle:
            continue
        seen.add(ext)
        used |= {(ext, _COMMENT.split(k, 1)[0]) for k in bundle}
        errs = [f"{k!r}: {e}" for k, ar in bundle.items() for e in _entry_errors(ext, k, ar)]
        src = _upstream(f"vscode/extensions/{ext[len('vscode.'):]}", f"مفاتيحُ رسائل {ext} [T635]") if ext in COVERED else None
        if src:
            code, unread = _tree_keys(src)
            libs = [_upstream(f"vscode/extensions/{ext[len('vscode.'):]}/{x}", f"رسائلُ مكتبةٍ في {ext} [T635]") for x in LIBS.get(ext, ())]
            for lib in filter(None, libs):
                keys, n = _tree_keys(lib, (".js",), ("test",))
                code, unread = code | keys, unread + n
                if not keys:
                    errs.append(f"لا نداءَ l10n.t في {os.path.relpath(lib, src)} — نُقلت شيفرتُها؟ حدِّث LIBS")
            # مكتبةٌ لم تُثبَّت (شجرةٌ بلا npm): رسائلُها تبدو زائدة، فيُقاس النقصُ وحدَه.
            errs += _coverage_errors(code, bundle if all(libs) else {k: v for k, v in bundle.items() if k in code})
            if unread or not code:
                errs.append(f"نداءاتُ l10n.t لم تُقرأ: {unread}، وقُرئ {len(code)} — حدِّث _CALL")
        bad += [f"{rel}: {e}" for e in errs]
    gone = [e for e in COVERED if e not in seen]
    assert not gone, f"امتداداتٌ بلا قسم bundle، فرسائلُها إنجليزيّة: {gone} [T635]"
    stale = sorted((set(SAME) | set(RESHAPED)) - used)
    assert not stale, f"استثناءٌ في SAME أو RESHAPED لا مفتاحَ له: {stale} [T635]"
    assert not bad, f"رسائلُ الامتدادات في حزمة اللغة ({len(bad)}) [T635]:\n    " + "\n    ".join(bad[:20])
