# -*- coding: utf-8 -*-
"""ما يستورده حارسُ Python من المستودع، بلا تشغيله — لـ`mutation.mjs --changed` [TST-07].

    python tests/meta/guard_deps.py <guardFile>...   ⇒ JSON: {guardFile: [مساراتٌ نسبيّةٌ مرتَّبة]}

يقرأ `import` بـ`modulefinder` (يتبع الاستيرادَ داخل الدوالّ أيضًا) على مسار بحثٍ أوّلُه مجلّدُ الحارس — أو،
إن كان داخل حزمة، أوّلُ مجلّدٍ فوقها ليس حزمة (‏`tests/static/lint_checks/langpack.py` ⇒ `tests/static`،
فيُحَلّ `from lint_checks.core import …` كما يحلّه L0، ويُعَدّ `__init__.py` كلِّ حزمةٍ بينهما) — ثمّ `SEARCH`،
ثمّ الجذر، ومجلّدُ الحارس أخيرًا إن كان حزمة (لسكربتٍ يستورد جارَه). هذه مواضعُ ما تضعه حرّاسُنا في `sys.path`.
**ولا يرى** ما يُقرأ بمساره (جدولٌ يُحمَّل بـ`importlib` من مسارٍ مكتوب، أو ملفُّ بياناتٍ)، ولا استيرادًا من
مجلّدٍ يضيفه حارسٌ وليس في `SEARCH`: لذلك `--changed` تغذيةٌ لا إثبات.
"""
import itertools
import json
import modulefinder
import os
import pathlib
import sys

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات

# ما تضيفه حرّاسُنا إلى `sys.path` غيرَ مجلّدها (قِيس بـ`grep sys.path.insert` في tests/ يومَ 2026-12-11):
# ‏build/lib، وbuild لـ`mihrab_brand`، وsite لـ`sitegen`، وextensions/mihrab-themes لـ`gen_themes` (‏L0).
# مجلّدٌ يضيفه حارسٌ جديدٌ ولا يُذكر هنا تُفقَد مستورداتُه منه بصمت — والرسالةُ «تغذيةٌ لا إثبات» لذلك.
SEARCH = [("build", "lib"), ("build",), ("site",), ("extensions", "mihrab-themes")]


def deps(guard_file, root=ROOT):
    full = os.path.join(root, *guard_file.split("/"))
    # ‏حارسٌ داخل حزمة يُستورد باسمه المنقَّط من أوّل مجلّدٍ فوقها ليس حزمة — ومجلّدُه هو ليس على المسار: وحدةُ
    # المرآة ‎lint_checks/build/x.py‎ تكتب `import x` فيُحَلّ إلى ‎build/x.py‎ (‏SEARCH) لا إلى نفسها.
    here = pathlib.Path(full).parent
    pkgs = list(itertools.takewhile(lambda p: (p / "__init__.py").is_file(), [here, *here.parents]))
    inits = [str(p / "__init__.py") for p in pkgs]   # ‏‎__init__‎ كلِّ حزمةٍ فوقه يُنفَّذ باستيراده
    # ‏ومجلّدُه آخرَ المسار إن كان حزمة: سكربتٌ يُشغَّل منها يرى جارَه باسمه، ولا يغلب ذلك ما قبله.
    path = [str(pkgs[-1].parent if pkgs else here), *(os.path.join(root, *d) for d in SEARCH), root,
            *[str(here)] * bool(pkgs)]
    mf = modulefinder.ModuleFinder(path=path)
    mf.run_script(full)
    out = set()
    rootn = os.path.normcase(os.path.abspath(root)) + os.sep
    for f in [*(getattr(m, "__file__", None) for m in mf.modules.values()), *inits]:
        if f and os.path.normcase(os.path.abspath(f)).startswith(rootn):
            rel = os.path.relpath(os.path.abspath(f), root).replace(os.sep, "/")
            if rel != guard_file:
                out.add(rel)
    return sorted(out)


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    missing = [g for g in argv if not os.path.isfile(os.path.join(ROOT, *g.split("/")))]
    if missing:
        print("لا حارسَ بهذا المسار (نسبيًّا إلى الجذر): " + "، ".join(missing), file=sys.stderr)
        return 2
    json.dump({g: deps(g) for g in argv}, sys.stdout, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
