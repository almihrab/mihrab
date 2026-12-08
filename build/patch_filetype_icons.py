#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""أيقوناتُ أنواع الملفّات المقترنة: كلُّ لغةٍ يقرنها المنبع بمحراب تُرسَم بأيقونتها.

## العطب

المنبعُ يقرن بالمحرّر نحو مئةٍ وأربعين امتدادًا، لكنّه لا يرسم أيقونةً خاصّةً إلّا لستّةٍ وعشرين
نوعًا في ويندوز (وسبعةٍ وعشرين في macOS مع bat). والباقي (‏Rust وDart وLua وSwift وF# وCSV وTOML…) يُرسَم كلُّه بـ`default.ico`/
`default.icns`، فتبدو ملفّاتُ مشروعٍ بلغة Rust في المستكشف أوراقَ default متطابقة.

والأيقوناتُ وحدَها لا تكفي: ‏`assets/branding/gen_ico.py` يولّدها، و`build.sh` يحقنها في
`resources/{win32,darwin}/`، لكنّ **المرجعَ** إليها في ثلاثة مواضع من مصادر البناء:

  ‏`build/win32/code.iss`      ⇐ سجلُّ ويندوز: `…\<امتداد>\DefaultIcon` = `…\win32\<أيقونة>.ico`
  ‏`build/gulpfile.vscode.ts`  ⇐ حزمةُ ويندوز تشحن قائمةً صريحةً من `resources/win32/*.ico` وحدَها
  ‏`build/lib/electron.ts`     ⇐ ‏Info.plist على macOS: `darwinBundleDocumentType(…, '<أيقونة>')`

فأيقونةٌ في `resources/` لا يشير إليها أحدٌ ملفٌّ ميّتٌ في الحزمة، وسجلٌّ يشير إلى أيقونةٍ لم تُشحن
يرسم الملفَّ بلا أيقونةٍ أصلًا. هذا المرقِّعُ يعيد توجيه المرجع من `default` إلى الأيقونة الخاصّة،
ويضمّ أيقوناتِ ويندوز الجديدة إلى قائمة التحزيم، ولا يضيف اقترانًا جديدًا ولا يحذف واحدًا.

## الحدود

- ما يبقى على `default` عمدًا: ‏`.pp` و`.rt` وملفُّ «SourceFile» العامّ، وعلى macOS
  ‏`code-workspace` و`lock` و`xcodeproj`/`xcworkspace` — لا لغةَ لها يُرسَم رمزُها.

## المراسي

سطرٌ واحدٌ لكلّ مرساة (لا `\n` داخلها): الشجرةُ قد تُستنسَخ بـCRLF [CRLF-02]. وكلُّ مرساةٍ
تقع مرّةً واحدةً بالضبط، وإلّا توقّف المرقِّعُ ولم يكتب شيئًا.

idempotent عبر الوسم `mihrab-filetype-icons`. كتابةٌ ذرّيّة تحفظ نهايات الأسطر.

الاستعمال: python build/patch_filetype_icons.py <جذر مصدر vscode>
"""
import io
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-filetype-icons"

# ── ويندوز: امتدادٌ ⇐ أيقونة (اسمُ ملفٍّ في resources/win32/ بلا ‎.ico) ──
WIN_ICONS = {
    ".bib": "tex", ".cls": "tex", ".tex": "tex",
    ".clj": "clojure", ".cljs": "clojure", ".cljx": "clojure", ".clojure": "clojure", ".edn": "clojure",
    ".cmake": "cmake", ".coffee": "coffee", ".csv": "csv", ".ctp": "php", ".dart": "dart",
    ".diff": "diff", ".dockerfile": "docker", ".containerfile": "docker", ".dot": "dot",
    ".fs": "fsharp", ".fsi": "fsharp", ".fsscript": "fsharp", ".fsx": "fsharp",
    ".gradle": "groovy", ".groovy": "groovy", ".handlebars": "handlebars", ".hbs": "handlebars",
    ".log": "log", ".lua": "lua", ".m": "objc", ".makefile": "makefile", ".mk": "makefile",
    ".ml": "ocaml", ".mli": "ocaml", ".npmignore": "config", ".properties": "config",
    ".pl": "perl", ".pl6": "perl", ".pm": "perl", ".pm6": "perl", ".pod": "perl", ".psgi": "perl",
    ".t": "perl", ".plist": "xml", ".wxi": "xml", ".wxl": "xml", ".wxs": "xml",
    ".r": "r", ".rs": "rust", ".rst": "rst", ".svg": "svg", ".toml": "toml", ".txt": "txt",
    ".vb": "vb",
}

_ISS_HEAD = 'Subkey: "Software\\Classes\\{#RegValueName}'
_ISS_TAIL = '\\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\\{#VersionedResourcesFolder}\\resources\\app\\resources\\win32\\'


def _iss_edit(ext, icon, mark=False):
    """سطرُ `DefaultIcon` لامتدادٍ واحد. والوسمُ (إن طُلب) تعليقُ Inno (‏`;`) في سطرٍ يليه."""
    tail = '"; Tasks: associatewithfiles'
    old = _ISS_HEAD + ext + _ISS_TAIL + "default.ico" + tail
    new = _ISS_HEAD + ext + _ISS_TAIL + icon + ".ico" + tail + ("\n; " + MARK if mark else "")
    return ((old,), new, 1)


_ISS_EDITS = [_iss_edit(e, i, mark=(n == 0)) for n, (e, i) in enumerate(WIN_ICONS.items())]

# ── macOS: تُنزَع المداخلُ من كتلة «default» وتُعاد بأيقونتها ──
_REMOVED = "// " + MARK + ": نُقل إلى أيقونته أعلاه"
_DARWIN_MOVE = [
    "'Clojure source code': ['clj', 'cljs', 'cljx', 'clojure'],",
    "'CoffeeScript source code': 'coffee',",
    "'Comma Separated Values': 'csv',",
    "'CMake script': 'cmake',",
    "'Dart script': 'dart',",
    "'Diff file': 'diff',",
    "'Dockerfile': 'dockerfile',",
    "'Gradle file': 'gradle',",
    "'Groovy script': 'groovy',",
    "'Makefile': ['makefile', 'mk'],",
    "'Lua script': 'lua',",
    "'Pug document': 'pug',",
    "'Jupyter': 'ipynb',",
    "'Log file': 'log',",
    "'Plain Text File': 'txt',",
    "'Visual Basic script': 'vb',",
    "'R source code': 'r',",
    "'Rust source code': 'rs',",
    "'Restructured Text document': 'rst',",
    "'LaTeX document': ['tex', 'cls'],",
    "'F# source code': 'fs',",
    "'F# signature file': 'fsi',",
    "'F# script': ['fsx', 'fsscript'],",
    "'SVG document': ['svg'],",
    "'TOML document': 'toml',",
    "'Swift source code': 'swift',",
]
_DARWIN_ADD = """// {mark}: أنواعٌ كانت تُرسَم بـdefault، ولكلٍّ منها أيقونتُه الآن
		darwinBundleDocumentType(['clj', 'cljs', 'cljx', 'clojure', 'edn'], 'clojure', 'Clojure source code'),
		darwinBundleDocumentType(['coffee'], 'coffee', 'CoffeeScript source code'),
		darwinBundleDocumentType(['csv'], 'csv', 'Comma Separated Values'),
		darwinBundleDocumentType(['cmake'], 'cmake', 'CMake script'),
		darwinBundleDocumentType(['dart'], 'dart', 'Dart script'),
		darwinBundleDocumentType(['diff'], 'diff', 'Diff file'),
		darwinBundleDocumentType(['dockerfile', 'containerfile'], 'docker', 'Dockerfile'),
		darwinBundleDocumentType(['dot'], 'dot', 'Graphviz document'),
		darwinBundleDocumentType(['gradle'], 'groovy', 'Gradle file'),
		darwinBundleDocumentType(['groovy'], 'groovy', 'Groovy script'),
		darwinBundleDocumentType(['handlebars', 'hbs'], 'handlebars', 'Handlebars template'),
		darwinBundleDocumentType(['makefile', 'mk'], 'makefile', 'Makefile'),
		darwinBundleDocumentType(['lua'], 'lua', 'Lua script'),
		darwinBundleDocumentType(['pug'], 'jade', 'Pug document'),
		darwinBundleDocumentType(['ipynb'], 'ipynb', 'Jupyter'),
		darwinBundleDocumentType(['log'], 'log', 'Log file'),
		darwinBundleDocumentType(['txt'], 'txt', 'Plain Text File'),
		darwinBundleDocumentType(['vb'], 'vb', 'Visual Basic script'),
		darwinBundleDocumentType(['r'], 'r', 'R source code'),
		darwinBundleDocumentType(['rs'], 'rust', 'Rust source code'),
		darwinBundleDocumentType(['rst'], 'rst', 'Restructured Text document'),
		darwinBundleDocumentType(['tex', 'cls'], 'tex', 'LaTeX document'),
		darwinBundleDocumentType(['fs'], 'fsharp', 'F# source code'),
		darwinBundleDocumentType(['fsi'], 'fsharp', 'F# signature file'),
		darwinBundleDocumentType(['fsx', 'fsscript'], 'fsharp', 'F# script'),
		darwinBundleDocumentType(['svg'], 'svg', 'SVG document'),
		darwinBundleDocumentType(['toml'], 'toml', 'TOML document'),
		darwinBundleDocumentType(['swift'], 'swift', 'Swift source code'),
		darwinBundleDocumentType(['ml', 'mli'], 'ocaml', 'OCaml source code'),
		darwinBundleDocumentType(['pl', 'pl6', 'pm', 'pm6', 'pod', 'psgi', 't'], 'perl', 'Perl script'),
		darwinBundleDocumentType(['ctp'], 'php', 'CakePHP template'),
		darwinBundleDocumentType(['properties'], 'config', 'Configuration file'),
		// Default icon with specified names""".format(mark=MARK)

_TS_EDITS = (
    [(("// Default icon with specified names",), _DARWIN_ADD, 1)]
    + [((line,), _REMOVED, 1) for line in _DARWIN_MOVE]
    + [
        (("darwinBundleDocumentType(['m'], 'default', 'Objective-C source code'),",),
         "darwinBundleDocumentType(['m'], 'objc', 'Objective-C source code'),", 1),
        # مصفوفةُ «default باسمٍ افتراضيّ»: يبقى فيها ما لا أيقونةَ له.
        (("'containerfile', 'ctp', 'dot', 'edn', 'handlebars', 'hbs', 'ml', 'mli',",),
         "// " + MARK + ": containerfile ctp dot edn handlebars hbs ml mli ⇐ أيقوناتُها أعلاه", 1),
        (("'pl', 'pl6', 'pm', 'pm6', 'pod', 'pp', 'properties', 'psgi', 'rt', 't'",),
         "'pp', 'rt'", 1),
    ]
)

# ── ويندوز: أيقوناتٌ لا يشحنها المنبع تُضمّ إلى قائمة التحزيم الصريحة (بعد yaml، آخرِ أيقونات الأنواع فيها).
# كلُّ أيقونةٍ في WIN_ICONS يجب أن تقع في القائمة بعد الترقيع (يحرسه L0 على لقطة المنبع).
GULP_ICONS = ("clojure", "cmake", "coffee", "csv", "dart", "diff", "docker", "dot", "fsharp", "groovy",
              "handlebars", "log", "lua", "makefile", "objc", "ocaml", "perl", "r", "rst", "rust", "svg",
              "tex", "toml", "txt", "vb")
_GULP_ANCHOR = "'resources/win32/yaml.ico',"
_GULP_EDITS = [((_GULP_ANCHOR,), _GULP_ANCHOR + "\n\t\t\t\t// " + MARK + "\n"
                + "\n".join("\t\t\t\t'resources/win32/%s.ico'," % i for i in GULP_ICONS), 1)]

FILES = [
    ("build/win32/code.iss", MARK, _ISS_EDITS),
    ("build/gulpfile.vscode.ts", MARK, _GULP_EDITS),
    ("build/lib/electron.ts", MARK, _TS_EDITS),
]

# كلُّ أيقونةٍ يُشار إليها هنا يجب أن يولّدها gen_ico.py (يحرسه L0).
ICONS = sorted(set(WIN_ICONS.values()) | {
    "clojure", "coffee", "csv", "cmake", "dart", "diff", "docker", "dot", "groovy", "handlebars",
    "makefile", "lua", "jade", "ipynb", "log", "txt", "vb", "r", "rust", "rst", "tex", "fsharp",
    "svg", "toml", "swift", "ocaml", "perl", "php", "config", "objc"})


def _read(path):
    with io.open(path, encoding="utf-8", newline="") as f:
        return f.read()


def _write_atomic(path, text):
    # [CRLF-01] المُدرَجُ يتبع نهاياتِ الملفّ (انظر patch_win_metadata.py).
    _crlf = text.count("\r\n")
    if _crlf > text.count("\n") - _crlf:
        text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    tmp = path + ".mihrab-tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def _apply(root, relpath, mark, edits):
    path = os.path.join(root, relpath.replace("/", os.sep))
    try:
        text = _read(path)
    except OSError as e:
        print("⚠️ تعذّر فتح %s: %s" % (relpath, e), file=sys.stderr)
        return False
    if mark in text:
        print("  ⏭️  %s — مُرقَّع مسبقًا." % relpath)
        return True
    for forms, new, count in edits:
        hit = None
        for form in forms:
            n = text.count(form)
            if n == count:
                hit = form
                break
            if n > count:
                print("⚠️ %s: المرساة وُجدت %d مرّة والمتوقَّع %d — تغيّر المنبع؟\n   المرساة: %s"
                      % (relpath, n, count, form[:120]), file=sys.stderr)
                return False
        if hit is None:
            print("⚠️ %s: لا مرساة — تغيّر المنبع؟\n   المُجرَّب: %s"
                  % (relpath, " · ".join(f[:120] for f in forms)), file=sys.stderr)
            return False
        text = text.replace(hit, new, count)
    try:
        _write_atomic(path, text)
    except OSError as e:
        print("⚠️ تعذّر كتابة %s: %s" % (relpath, e), file=sys.stderr)
        return False
    print("  ✅ %s" % relpath)
    return True


def main():
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_filetype_icons.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    ok = all([_apply(sys.argv[1], rel, mark, edits) for rel, mark, edits in FILES])
    if not ok:
        print("❌ رقعةُ أيقونات أنواع الملفّات لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ رُبطت %d امتدادًا في ويندوز (و%d أيقونةً في قائمة التحزيم) وأنواعُ macOS بأيقوناتها."
          % (len(WIN_ICONS), len(GULP_ICONS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
