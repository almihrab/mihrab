# -*- coding: utf-8 -*-
"""فحصُ `build/lib/manifests.py`: المانيفستان في موضعيهما (رُقَعٌ في patches · هويّةٌ في assets/branding)، ويحمّلهما
كلُّ قارئٍ عبر المحمِّل build/lib/manifests.py، والاسمُ القديم لا يعود.

منقولٌ من manifest.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.lib.manifests` (ثانية)،
و`--where build/lib/manifests.py` يسرده.
"""
import os
import re
import subprocess

from lint_checks._framework import B, M, ROOT, check


# الاسمُ القديم مركَّبًا: لو كُتب حرفيًّا لوجده الحارسُ في نفسه.
_OLD_MANIFEST = "patch_" + "manifest"
_LOADER = "build/lib/manifests.py"
_LOADER_PATH_LINE = 'sys.path.insert(0, os.path.join(ROOT, "build", "lib"))'


@check("المانيفستان في موضعيهما، والاسمُ القديم لا يعود (رُقَعٌ في patches · هويّةٌ في assets/branding)",
       subject="build/lib/manifests.py", reads=["patches/manifest.py", "assets/branding/manifest.py"])
def _manifest_homes():
    """خرج مانيفست الرُّقَع من `tests/` إلى `patches/manifest.py`، وجداولُ الهويّة إلى
    `assets/branding/manifest.py`، ويحمّلهما كلُّ قارئٍ عبر `build/lib/manifests.py`. يُقاس:

    - ما حُمِّل هو الملفُّ المقصود، وأسماءُ `BRANDING_*` كلُّها في مانيفست الهويّة ولا شيءَ منها في
      مانيفست الرُّقَع: جدولٌ في الملفّ الخطأ لا يقرؤه أحد (القرّاءُ يقرؤون `B.BRANDING_*`).
    - لا قارئَ يحمّل مانيفستًا بنفسه (‏`import manifest` أو `spec_from_file_location`)، وكلُّ من ينادي
      المحمِّلَ يُدرج `build/lib` بالجذر. ويُقاس هذا نصًّا لا تشغيلًا: في عمليّة L0 الواحدة
      يُخبَّأ `manifests` بعد أوّل استيراد، فسطرُ إدراجٍ خاطئٌ في قارئٍ ثانٍ لا يظهر إلّا في CI.
    - الاسمُ القديم لا يعود في ملفٍّ متتبَّعٍ أو جديدٍ غيرِ مُتجاهَل (‏`git ls-files -co`)، ومنها مسوّداتُك
      المحلّيّة: استيرادٌ سيفشل أو مسارٌ يُضلّ القارئ. ويُستثنى سجلُّ المُصابات (‏`tests/meta/mutants/`) وحده: فيه
      مُصابُ هذا الحارس، ونصُّه الاسمُ القديم نفسُه.

    والقياسُ النصّيُّ **صيغٌ معروفة** لا برهان: يمسك `import manifest`، و`spec_from_file_location` بمسارٍ
    حرفيٍّ إلى `manifest.py`، وصيغتَي المحمِّل غيرِ المعتمدتين (‏`from manifests import` · `import manifests as`)؛
    ولا يمسك مسارًا في متغيّر، ولا `runpy`، ولا `importlib.import_module`. وسطرٌ يبدأ بـ`import manifest`
    في نصّ توثيقٍ يُحمِّر الفحصَ صاخبًا. ويُستثنى هذا الملفّ من القياس النصّيّ: فيه الصيغُ أمثلةً.

    وحدٌّ معروف: حملُ مانيفست الرُّقَع من غير موضعه لا مُصابَ له هنا، لأنّ L0 يقرأ منه عند الاستيراد
    (‏`IDENTITY_CLASSES`) فيسقط كلُّه قبل هذا الفحص — صاخبًا لا صامتًا.
    """
    for mod, rel in ((M, "patches/manifest.py"), (B, "assets/branding/manifest.py")):
        got = os.path.normcase(os.path.abspath(mod.__file__))
        assert got == os.path.normcase(os.path.join(ROOT, *rel.split("/"))), (
            f"حُمِّل {got} مكانَ {rel} — حمِّله عبر {_LOADER} لا بمسارٍ مكتوبٍ في القارئ")
    upper = lambda mod: sorted(n for n in vars(mod) if re.fullmatch(r"[A-Z][A-Z0-9_]*", n))
    stray = [n for n in upper(B) if not n.startswith("BRANDING_")]
    assert not stray, f"في assets/branding/manifest.py أسماءٌ ليست BRANDING_*: {stray} — مكانُها patches/manifest.py"
    stray = [n for n in upper(M) if n.startswith("BRANDING_")]
    assert not stray, f"في patches/manifest.py جداولُ هويّة: {stray} — انقلها إلى assets/branding/manifest.py"
    assert not os.path.exists(os.path.join(ROOT, "tests", _OLD_MANIFEST + ".py")), (
        f"tests/{_OLD_MANIFEST}.py عاد — انقل تعديلك إلى patches/manifest.py (أو assets/branding/manifest.py "
        "لجداول BRANDING_*) واحذفه")
    try:
        r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"],
                           cwd=ROOT, capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        raise AssertionError(f"يحتاج هذا الفحصُ نسخةَ git (‏git ls-files): {e}") from None
    needle = _OLD_MANIFEST.encode()
    hits, self_load, no_path = [], [], []
    for p in sorted(p for p in r.stdout.decode("utf-8").split("\0") if p):
        if p.startswith("tests/meta/mutants/"):
            continue
        try:
            with open(os.path.join(ROOT, p), "rb") as f:
                data = f.read()
        except OSError:
            continue
        if needle in data:
            hits.append(p)
        if not p.endswith(".py") or p in (_LOADER, "tests/static/lint_checks/build/lib/manifests.py"):
            continue
        text = data.decode("utf-8", "replace")
        if re.search(r"^\s*(?:import manifest\b|from manifest import|from manifests import|import manifests as)",
                     text, re.M) or re.search(
                r"spec_from_file_location\([^)]*manifest\.py", text):
            self_load.append(p)
        if re.search(r"\bmanifests\.(?:patches|branding)\(", text) and _LOADER_PATH_LINE not in text:
            no_path.append(p)
    assert not hits, (f"الاسمُ القديم {_OLD_MANIFEST} في: {hits} — اكتب المسارَ الجديد مكانه: patches/manifest.py، "
                      "أو assets/branding/manifest.py لجداول BRANDING_*")
    assert not self_load, f"يحمّل مانيفستًا بنفسه: {self_load} — استعمل manifests.patches(ROOT) / manifests.branding(ROOT)"
    assert not no_path, f"ينادي المحمِّلَ ولا يُدرج build/lib بالجذر: {no_path} — أضِف {_LOADER_PATH_LINE}"
