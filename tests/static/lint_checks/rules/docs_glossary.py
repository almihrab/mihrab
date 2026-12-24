# -*- coding: utf-8 -*-
"""L0-5: كلُّ صفحةٍ في توثيق الموقع تقول مصطلحَ المسرد لا بديلَه الممنوع، إلّا نصَّ الشاشة مقتبَسًا بحرفه.

نُقل من lint_checks/langpack.py [TST-04]: شرطٌ على كلّ صفحةٍ يطابقها النمط لا على ملفٍّ واحد، فهو قاعدة.
يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.docs_glossary` (ثانية).
"""
import ast
import glob
import json
import os
import re

from lint_checks._framework import ROOT, check

PATTERN = "site/content/*.md"


@check("موقع التوثيق: مصطلحاتُ الترجمة من المسرد (لا انفصال عن الواجهة)",
       pattern=PATTERN,
       reads=["site/data/glossary.json", "extensions/language-pack-ar/translations/main.i18n.json", "build/mihrab_ar_supplement.json", "build/mihrab_ext_nls_ar.json"])
def _docs_glossary_respected():
    """
    الشرطُ الذي يُفشِل مشروعَ التعريب إن أُغفِل: توثيقٌ يقول «لوحة الأوامر» وواجهةٌ
    تقول «لوحة الأوامر السريعة» **أسوأُ من توثيقٍ إنجليزيّ** — لأنّه يُشكِّك المستخدمَ
    في فهمه هو. فالمسردُ مصدرُ حقيقةٍ واحد، وهذا الفحصُ يمسك البدائلَ الممنوعة.
    """
    gpath = os.path.join(ROOT, "site", "data", "glossary.json")
    pages = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert len(pages) > 1, (f"‏{PATTERN} يطابق أقلَّ من ملفّين — نُقلت صفحاتُ الموقع؟ حدِّث PATTERN في tests/static/lint_checks/rules/docs_glossary.py، "
                            "وإلّا عمِيَ الفحص")
    assert os.path.isfile(gpath), ("site/data/glossary.json: المسرَدُ مفقود — مصدرُ المصطلحات، وبلا مسردٍ لا يُقاس شيء؛ "
                                  "أعِده (git checkout)")
    terms = json.load(open(gpath, encoding="utf-8"))["terms"]

    # ── ما يُقتبَس بحرف الشاشة بين «» يُعفى ──
    # المسردُ فصيحٌ والشاشةُ (حزمةُ اللغة المورَّدة) تقول غيرَه في مواضع؛ فحين يذكر
    # التوثيقُ **زرًّا أو لسانًا** بحرفه («وحدة تحكم التصحيح») يجب أن يقول ما يراه
    # القارئُ لا ما يفضّله المسرد — وإلّا لم يجد الزرّ. الإعفاءُ مشروطٌ بأنّ المقتبَسَ
    # قيمةٌ **حرفيّةٌ** في الحزمة أو الملحقين (ما تعرضه الشاشةُ فعلًا) — فلا يُعفى
    # لفظٌ ممنوعٌ لمجرّد أنّه بين قوسين. النثرُ خارج «» يبقى للمسرد (قرار (ج) عند
    # الكاتب التقنيّ).
    screen = set()
    def _walk(o):
        if isinstance(o, dict):
            for v in o.values():
                _walk(v)
        elif isinstance(o, list):
            for v in o:
                _walk(v)
        elif isinstance(o, str):
            screen.add(o.strip())
    for _sp in ("extensions/language-pack-ar/translations/main.i18n.json",
                "build/mihrab_ar_supplement.json", "build/mihrab_ext_nls_ar.json"):
        _spp = os.path.join(ROOT, *_sp.split("/"))
        assert os.path.isfile(_spp), (f"{_sp}: ملفُّ ترجمةٍ مفقود — المسرَدُ يُقاس على نصوص الشاشة فيه؛ أعِده (git checkout)، "
                                      "أو حدِّث قائمةَ الملفّات في هذا الفحص إن نُقل")
        try:
            _walk(json.load(open(_spp, encoding="utf-8")))
        except ValueError as e:
            raise AssertionError(f"{_sp}: ملفُّ ترجمةٍ ليس JSON صالحًا — {e}")

    bad = []
    for path in pages:
        fn = os.path.relpath(path, ROOT).replace(os.sep, "/")
        text = open(path, encoding="utf-8").read()
        text = re.sub(r"«([^»\n]{1,80})»",
                      lambda m: "«…»" if m.group(1).strip() in screen else m.group(0), text)
        for t in terms:
            for wrong in t.get("forbidden", []):
                if wrong in text:
                    bad.append(f"{fn}: «{wrong}» ⇐ المعتمد «{t['ar']}» (أو اقتبس نصَّ الشاشة بحرفه بين «»)")
    assert not bad, "مصطلحاتٌ خارج المسرد:\n    " + "\n    ".join(bad)


# «الامتداد» في نصوص الموقع لامتداد الملفّ وحدَه. وهذه مواضعُه كلُّها: (الملفّ، ما حول الكلمة).
_FILE_EXT_TEXT = (
    ("site/content/folders.md", "ملفًّا بامتداد `.code-workspace`"),
    ("site/content/intellisense.md", "امتدادُ ملفٍّ غيرُ معروفٍ يعني لا خادم"),
    ("site/content/start.md", "الامتدادُ الذي تختاره عند الحفظ"),
    ("site/data/site.json", "احفظه بامتداد لغته"),
)
# وما ليس نثرًا: مرساةُ عنوانٍ أُعيدت تسميتُه، في سطر العنوان وحدَه (في غيره يراها القارئ حرفيًّا).
_OLD_ANCHOR = re.compile(r"^(#{2,3}\s.*?)\{قديم:[^{}]*\}", re.M)
_MARKS = re.compile("[\u064b-\u0652]")
_JSON_TEXT = ("network.json", "site/data/site.json", "site/data/keybindings.json",
              *(f"extensions/mihrab-{n}/package.json" for n in ("icons", "shell", "themes", "welcome")))
_PY_TEXT = ("site/sitegen/data.py", "site/sitegen/pages.py", "site/sitegen/privacy.py", "site/sitegen/signing.py",
            "site/sitegen/templates.py")
# ما تُولَّد منه صفحةُ سياسة التوقيع (‏DOC_REL في site/sitegen/signing.py): خارجَ site/ فلا يبلغه النمط.
_SIGNING_DOC = "docs/سياسة-توقيع-الشيفرة.md"


def _json_shown(node):
    """نصوصُ JSON إلّا مفاتيحَ التعليق."""
    if isinstance(node, dict):
        return [s for k, v in node.items() if not str(k).startswith("_") for s in _json_shown(v)]
    if isinstance(node, list):
        return [s for v in node for s in _json_shown(v)]
    return [node] if isinstance(node, str) else []


def _py_shown(src):
    """نصوصُ بايثون إلّا نصوصَ التوثيق (تعبيرٌ وحدَه في سطره)."""
    tree = ast.parse(src)
    docs = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr)}
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


@check("الموقعُ وREADME وبياناتُ إضافاتنا: «الامتداد» لامتداد الملفّ وحدَه، وما يُثبَّت من السوق «إضافة» [BR-15]",
       pattern=PATTERN, reads=["README.md", _SIGNING_DOC, *_JSON_TEXT, *_PY_TEXT])
def _site_extension_word():
    """المسردُ لا يمنع «الامتداد» لأنّه صحيحٌ لامتداد الملفّ، فتُعلَن مواضعُه الصحيحة هنا وما سواها خطأ.
    صفحةُ الخصوصيّة تُولَّد من `network.json`، فنصوصُها منه، وصفحةُ سياسة التوقيع من `_SIGNING_DOC`. والحكمُ بلا حركات: «امْتداد» كلمةٌ نفسُها."""
    assert _py_shown('"""امتداد"""\nx = "امتدادٌ"\n') == ["امتدادٌ"], "نصُّ التوثيق يُعدّ نصًّا، أو نصٌّ يُسقَط"
    assert _json_shown({"_comment": "امتداد", "a": ["ب"]}) == ["ب"], "التعليقُ يُعدّ نصًّا، أو نصٌّ يُسقَط"

    assert _OLD_ANCHOR.sub(r"\1", "## أ {قديم: امتداد}\nب {قديم: امتداد}") == "## أ \nب {قديم: امتداد}", (
        "المرساةُ القديمة تُتخطّى في سطر العنوان وحدَه")

    def _text(rel):
        with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as f:
            return f.read()
    pages = sorted(os.path.relpath(p, ROOT).replace(os.sep, "/")
                   for p in glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    shown = {rel: _OLD_ANCHOR.sub(r"\1", _text(rel)) for rel in [*pages, "README.md", _SIGNING_DOC]}
    shown.update({rel: "\n".join(_json_shown(json.loads(_text(rel)))) for rel in _JSON_TEXT})
    shown.update({rel: "\n".join(_py_shown(_text(rel))) for rel in _PY_TEXT})

    shown = {rel: _MARKS.sub("", text) for rel, text in shown.items()}
    allowed = [(rel, _MARKS.sub("", s)) for rel, s in _FILE_EXT_TEXT]
    stale = [f"{rel}: «{s}»" for rel, s in allowed if s not in shown.get(rel, "")]
    assert not stale, "مواضعُ في _FILE_EXT_TEXT لم تعد في ملفّاتها، فحدِّثها:\n       " + "\n       ".join(stale)
    bad = []
    for rel, text in shown.items():
        for r, s in allowed:
            if r == rel:
                text = text.replace(s, "")
        bad += [f"{rel}: …{text[max(0, m.start() - 30):m.end() + 20]}…".replace("\n", " ")
                for m in re.finditer("امتداد", text)]
    assert not bad, ("«امتداد» لغير امتداد الملفّ (ما يُثبَّت من السوق «إضافة»؛ وامتدادُ الملفّ يُعلَن في "
                     "_FILE_EXT_TEXT):\n       " + "\n       ".join(bad))
