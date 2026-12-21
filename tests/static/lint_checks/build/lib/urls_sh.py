# -*- coding: utf-8 -*-
"""‏`build/lib/urls.sh` ومن يقرأ urls.json خارج بايثون المستودع [URL-04]: كلُّ سكربتِ bash أو سيرِ عملٍ ينادي `url_get`
(أو المحمِّلَ مباشرةً) يقرأ سطرًا وحدَه بصيغةٍ لا تُخفي الفشل، بعد `resolve_py_bin` واستيرادِ urls.sh، بمفتاحٍ موجود؛
والمرقِّعاتُ التي تحمل عنوانًا تستورد urls.

يمشي ملفّاتِ `*.sh` و`*.yml` التي يراها git ولا يعلنها في `reads` (يعلن urls.json والقرّاءَ المطلوبين بأسمائهم).

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.lib.urls_sh` (ثانية)، و`--where build/lib/urls.sh` يسرده.
"""
import os
import re
import subprocess

from lint_checks._framework import M, ROOT, _read, _urls_mod, check


# ── bash والمرقِّعاتُ تقرأ urls.json بصيغةٍ لا تُخفي الفشل [URL-04] (من نقطة الدخول)
# ‏[URL-04] من يقرأ العنوانَ خارج بايثون المستودع: سكربتاتُ bash بـ`url_get`، والمرقِّعاتُ التي
# ينسخها build.sh إلى شجرة المنبع فتُشغَّل هناك بلا `build/lib` بجوارها.
_URL_GET_LINE = re.compile(
    r'^\s*[A-Za-z_]\w*="\$\((?:url_get [a-z_]+|"\$PY_BIN" "\$(?:ROOT|HERE)/build/lib/urls\.py" '
    r'(?:get|product) [A-Za-z_]+)\)" \|\| exit 1\s*$')


# ‏`url_get k`، أو المحمِّلُ مباشرةً (‏`urls.py get|product k`) داخل استبدال: الخطرُ نفسُه.
_URL_READ = re.compile(r'url_get [A-Za-z_]+|urls\.py"?\s+(?:get|product)\b')


@check("bash والمرقِّعاتُ تقرأ urls.json بصيغةٍ لا تُخفي الفشل [URL-04]",
       subject="build/lib/urls.sh", reads=["urls.json", "build/build.sh", "build/publish_server.sh", "build/publish_release.sh", "build/patch_policy_links.py", "build/patch_win_metadata.py"])
def _url_get_readers():
    keys = set(_urls_mod().load())
    bad, users = [], set()
    # كلُّ ما يراه git — المتتبَّعُ وغيرُ المتتبَّع غيرُ المُهمَل، كما في [URL-01] — لا مجلّداتٌ مسمّاة:
    # سكربتٌ جديدٌ في الجذر أو في site/ يُرى قبل `git add`.
    tracked = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard", "-z", "--", "*.sh", "*.yml"],
                             cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
    for rel in sorted(p for p in tracked.split("\0") if p):
        path = os.path.join(ROOT, *rel.split("/"))
        if rel == "build/lib/urls.sh" or not os.path.isfile(path):
            continue
        code = [ln for ln in _read(path).splitlines() if not ln.lstrip().startswith("#")]
        # كلُّ سطرٍ يقرأ لا ما في `$(…)` وحده: العلامةُ المائلةُ العكسيّة واستبدالٌ يمتدّ على أسطرٍ
        # يُخفيان الفشلَ كذلك، و`_URL_GET_LINE` يرفض كلَّ صيغةٍ غيرِ المعروفة.
        calls = [i for i, ln in enumerate(code) if _URL_READ.search(ln)]
        if not calls:
            continue
        users.add(rel)
        # المفسّرُ قبل أوّلِ قراءة، و`urls.sh` قبل أوّلِ `url_get`: ‏`PY_BIN` موروثٌ من البيئة
        # يُستعمل بلا تحقّق، و`url_get` بلا تعريفٍ «command not found» داخل الاستبدال.
        first = calls[0]
        rp = next((i for i, ln in enumerate(code) if re.match(r"\s*resolve_py_bin\b", ln)), None)
        if rp is None or rp > first:
            bad.append(rel + ": يقرأ عنوانًا قبل `resolve_py_bin`")
        ug = [i for i in calls if "url_get" in code[i]]
        if ug:
            sh = next((i for i, ln in enumerate(code)
                       if re.match(r'\s*\. "\$(?:ROOT|HERE)/build/lib/urls\.sh"\s*$', ln)), None)
            if sh is None:
                bad.append(rel + ": ينادي url_get ولا يستورد build/lib/urls.sh")
            elif sh > ug[0]:
                bad.append(rel + ": ينادي url_get قبل أن يستورد build/lib/urls.sh")
        for i in calls:
            ln = code[i]
            for k in re.findall(r"(?:url_get|urls\.py\" get) ([A-Za-z_]+)", ln):
                if k not in keys:
                    bad.append(rel + ": ‏url_get " + k + " — مفتاحٌ ليس في urls.json")
            if re.match(r"\s*(?:local|export|readonly|declare)\b", ln):
                bad.append(rel + ": «" + ln.strip() + "» — يُخفي فشلَ القراءة فتصير القيمةُ فارغة")
            elif not _URL_GET_LINE.match(ln):
                bad.append(rel + ": «" + ln.strip() + "» — اقرأه سطرًا وحدَه: ‏`X=\"$(url_get k)\" || exit 1`")
    # شاهدٌ موجَب: بلا قارئٍ معروفٍ يكون الكنسُ أخضرَ على العدم.
    for need in ("build/build.sh", "build/publish_server.sh", "build/publish_release.sh"):
        if need not in users:
            bad.append(need + ": لا يقرأ عنوانَه من urls.json — الكنسُ لا يراه")

    # والمرقِّعاتُ في خطّة التطبيق يشغّلها المنفِّذُ من مكانها في المستودع، فتجد build/lib بجوارها.
    readers = []
    for kind, path, _arg in M.APPLY_STEPS:
        if kind != "patcher":
            continue
        t = _read(os.path.join(ROOT, *path.split("/")))
        if re.search(r"^\s*(?:import|from)\s+urls\b", t, re.M):
            readers.append(path.rsplit("/", 1)[-1])
    for need in ("patch_policy_links.py", "patch_win_metadata.py"):
        if need not in readers:
            bad.append("build/" + need + ": لا يستورد urls — العنوانُ مكتوبٌ فيه")
    assert not bad, " ؛ ".join(bad) + " [URL-04]"
