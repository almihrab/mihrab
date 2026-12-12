# -*- coding: utf-8 -*-
"""[SIGN-03] ثنائيّاتُ الأطراف الأخرى في حزمة ويندوز تُشحن كما وصلت: بلا اسمنا وبلا تعديل.

مهمّةُ المنبع `patchWin32DependenciesTask` كانت تكتب بـ`rcedit` بياناتِ نسختنا (الجهة Mihrab، والمنتَج محراب،
وحقوقَنا) على كلّ `*.node` و`rg.exe` في الحزمة — 21 ملفًّا في 1.143.18259 ليست لنا، وأصولُها في
‏`node_modules` بلا بياناتٍ وبلا توقيع (قِيس). و`build/patch_win_metadata.py` يُسقط نداءها الآن.

وهذا الحارسُ يقيس المشحون نفسَه بقاعدتين:
  • **البايتات:** كلُّ ملفٍّ يطابق نظيرَه في شجرة المصدر بايتًا ببايت — فأيُّ ختمٍ بعد البناء يُمسَك، باسمنا
    أو باسم مايكروسوفت (إن سقطت رقعةُ VSCodium ‏59 فعاد نصُّ المنبع) أو بغيرهما. ولا يُمنع اسمُ «Microsoft»
    نصًّا: ملفٌّ من مايكروسوفت قد يحمله بحقٍّ يومًا.
  • **الحقول:** اسمُنا (‏Mihrab/محراب) لا يقع في حقلٍ من ثنائيٍّ ليس لنا، طابقت بايتاتُه أم لا. واسمُ VSCodium
    يُمنع **حيث لم تُطابَق البايتات** وحده (لا نظيرَ أو لا شجرة): هو ما تكتبه المهمّةُ إن عادت (‏`!!ORG_NAME!!`
    وافتراضُه VSCodium)، وثلاثةٌ من الملفّات من VSCodium نفسِه (‏`@vscodium/*`) فقد تحمله بحقٍّ يومًا —
    والمطابقةُ حينها أصدقُ من الاسم.

**ونظيرُ الملفّ يُطلب أوّلًا في شجرة المصدر الثابتة** (‏`extensions/<…>`) ثمّ في `.build/extensions`: بناءُ
‏REH-web بعد سطح المكتب يمسح `.build/extensions` ويعيد بناءه، فالأوّلُ لا يتغيّر بعد التغليف والثاني قد يتغيّر.
ولثنائيَّي js-debug نظيرٌ في `.build/extensions` وحده (حزمةٌ مثبَّتةُ الإصدار تُنزَّل).

يقيس حزمةَ سطح المكتب وحدها: الخادمُ البعيد (‏REH) لا يُشحن بعدُ، ونداءُ المهمّة فيه يسقط بالمرقِّع نفسِه.

وحدةٌ نقيّةٌ (لا PowerShell ولا حزمة) كي يقيسها جدولٌ في `tests/static/test_thirdparty_bins.py`؛
ويناديها `check_injected.py` بقارئ VERSIONINFO الحقيقيّ.
"""
import fnmatch
import os

# أنماطُ المهمّة نفسِها في `build/gulpfile.vscode.ts` (‏`glob(...)` في `patchWin32DependenciesTask`):
# ما كانت تختمه هو ما نقيسه. والمطابقةُ على اسم الملفّ وحده، كـ`**/` في المنبع، **وبلا حالة**: ‏glob في Node
# على ويندوز لا يفرّق بين `RG.EXE` و`rg.exe`.
PATTERNS = ("*.node", "rg.exe", "tgrep.exe", "*explorer_command*.dll", "OneAuthInterop.dll")

# حروفٌ صغيرة: المقارنةُ بلا حالة.
OURS = ("mihrab", "محراب")
UPSTREAM_STAMP = ("vscodium",)
# الحقولُ التي تكتبها المهمّة (‏`version-string` في rcedit).
FIELDS = ("CompanyName", "ProductName", "FileDescription", "LegalCopyright")

# جذورُ الحزمة ⇐ جذورُ نظيرها في شجرة المصدر، بالترتيب (كما قِيست في 1.143.18259).
_SOURCES = (
    (("resources", "app", "node_modules.asar.unpacked"), (("node_modules",),)),
    (("resources", "app", "node_modules"), (("node_modules",),)),
    (("resources", "app", "extensions"), (("extensions",), (".build", "extensions"))),
)


def find(dist):
    """⇐ مساراتُ الثنائيّات المساعدة في الحزمة، نسبيّةً إليها ومرتّبة."""
    pats = [p.lower() for p in PATTERNS]
    out = []
    for d, _dirs, files in os.walk(dist):
        for f in files:
            if any(fnmatch.fnmatchcase(f.lower(), p) for p in pats):
                out.append(os.path.relpath(os.path.join(d, f), dist))
    return sorted(out)


def candidates(rel, src_root):
    """⇐ مواضعُ نظير الملفّ في شجرة المصدر بالترتيب، أو [] إن لم يقع تحت جذرٍ معروف."""
    parts = tuple(rel.replace("\\", "/").split("/"))
    for shipped, sources in _SOURCES:
        if parts[:len(shipped)] == shipped:
            return [os.path.join(src_root, *s, *parts[len(shipped):]) for s in sources]
    return []


def source_of(rel, src_root):
    """⇐ أوّلُ نظيرٍ موجودٍ في شجرة المصدر، أو None."""
    return next((c for c in candidates(rel, src_root) if os.path.isfile(c)), None)


def _same_bytes(a, b):
    if os.path.getsize(a) != os.path.getsize(b):
        return False
    with open(a, "rb") as fa, open(b, "rb") as fb:
        while True:
            x, y = fa.read(1 << 20), fb.read(1 << 20)
            if x != y:
                return False
            if not x:
                return True


def problems(dist, src_root, read_fields, require_source):
    """⇐ (عددُ المقيس، قائمةُ العيوب). ‏`read_fields(path)` ⇐ dict بـ`FIELDS` أو None (تعذّرت القراءة).

    ‏`src_root` شجرةُ المصدر (‏`.upstream/vscode`) أو None؛ و`require_source` يجعل غيابَها أو غيابَ نظيرٍ عيبًا
    (‏CI)، وإلّا تُقاس الحقولُ وحدها حيث لا نظير.
    """
    rels = find(dist)
    out = []
    if not rels:
        return 0, ["لا ثنائيَّ مساعدًا في الحزمة (‏" + " · ".join(PATTERNS) + ") — تغيّرت الحزمة؟ الحارسُ لا يقيس شيئًا"]
    if src_root is None and require_source:
        out.append("لا شجرةَ مصدرٍ لمطابقة البايتات والشجرةُ مطلوبة")
    for rel in rels:
        path = os.path.join(dist, rel)
        matched = False
        if src_root is not None:
            src = source_of(rel, src_root)
            if src is None:
                if require_source:
                    out.append(rel + ": لا نظيرَ له في شجرة المصدر ("
                               + (" · ".join(candidates(rel, src_root)) or "جذرٌ غيرُ معروف") + ")")
            elif _same_bytes(path, src):
                matched = True
            else:
                out.append(rel + ": يختلف عن نظيره في المصدر بايتيًّا — عُدِّل بعد البناء (‏rcedit؟)")
        fields = read_fields(path)
        if fields is None:
            out.append(rel + ": تعذّرت قراءةُ VERSIONINFO")
            continue
        banned = OURS if matched else OURS + UPSTREAM_STAMP
        for k in FIELDS:
            v = (fields.get(k) or "").lower()
            hit = [n for n in banned if n in v]
            if hit:
                out.append("%s: ‏%s = %r يذكر %s — الملفُّ ليس لنا، وبياناتُه لأصحابه" % (rel, k, fields.get(k), hit[0]))
    return len(rels), out
