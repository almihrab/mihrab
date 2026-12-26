# -*- coding: utf-8 -*-
"""فحصُ `build/patch_welcome_web_entries.py` [T346]: المُرقِّعُ على لقطة L1، ثمّ بنودُ «بدء» التي تفتح مجلّدًا كما يراها المستخدمُ في
سطح المكتب والمتصفّح بلا خادمٍ وبخادم.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_welcome_web_entries` (نحو ثانية)،
و`--where build/patch_welcome_web_entries.py` يسرده.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import ROOT, _read, check

_REL = "src/vs/workbench/contrib/welcomeGettingStarted/common/gettingStartedContent.ts"
_STEP = "extensions/mihrab-welcome/media/step-web-files.md"
_FOLDER = ("topLevelOpenMac", "topLevelOpenFolder", "topLevelOpenFolderWeb", "mihrabOpenFolderWeb", "topLevelGitOpen")
# حالةُ السياق ⇒ ما يظهر من بنود فتح المجلّد: بندٌ واحدٌ على الأكثر. بندُنا «من جهازك»، فلا يصحّ مع خادم. و`openFolder` يعمل في المتصفّح مع
# الخادم، وبلا خادمٍ بالرقعة 050 [T417]. وبعد أوّل مجلّدٍ يظهر بندُ المنبع بأمر `openFolderViaWorkspace`، فيغيب بندُنا [T459].
# و`hasWebFileSystemAccess` صحيحٌ في سطح المكتب أيضًا (قِيس في ويندوز): يسأل عن `showDirectoryPicker`، وهي في Electron.
_WEBWORKER = "workspacePlatform == 'webworker'"  # شرطُ ‏topLevelGitOpen في المنبع، صحيحٌ في متصفّحٍ بلا خادم
_CASES = (
    ("سطح المكتب، ويندوز ولينكس", {"hasWebFileSystemAccess"}, ["topLevelOpenFolder"]),
    ("سطح المكتب، ماك", {"isMac", "hasWebFileSystemAccess"}, ["topLevelOpenMac"]),
    ("سطح المكتب، ماك، وخادمٌ بعيد", {"isMac", "hasWebFileSystemAccess", "remoteName"}, ["topLevelOpenMac"]),
    ("متصفّحٌ بلا خادم", {"isWeb", "hasWebFileSystemAccess", _WEBWORKER}, ["mihrabOpenFolderWeb"]),
    ("متصفّحٌ بلا خادم بعد أوّل مجلّد", {"isWeb", "hasWebFileSystemAccess", _WEBWORKER, "workbenchState == 'workspace'"}, ["topLevelOpenFolderWeb"]),
    ("متصفّحٌ بلا خادم ولا وصولٍ إلى الملفّات", {"isWeb", _WEBWORKER}, []),
    ("متصفّحٌ وخادم", {"isWeb", "hasWebFileSystemAccess", "remoteName", "openFolderWorkspaceSupport"}, ["topLevelOpenFolder"]),
    ("متصفّحٌ على ماك وخادم", {"isWeb", "isMac", "remoteName", "openFolderWorkspaceSupport"}, ["topLevelOpenFolder"]),
)


def _run(tree):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_welcome_web_entries.py"), tree],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _holds(when, on):
    """قيمةُ شرط ‏`when` البسيط: مفاتيحُ و‏`!` و‏`&&` قبل ‏`||`، و‏`key == 'value'` يصحّ إن وردت المقارنةُ نفسُها في الحالة."""
    def term(t):
        t = t.strip()
        if t in ("true", "false"):
            return t == "true"
        if "!=" in t:
            return t.replace("\\", "").replace("!=", "==") not in on
        if "==" in t:
            return t.replace("\\", "") in on
        assert re.fullmatch(r"!?[\w.]+", t), f"شرطٌ لا يقرؤه الفحص: {t!r}"
        return (t[1:] not in on) if t[0] == "!" else t in on
    return any(all(term(t) for t in part.split("&&")) for part in when.split("||"))


def _folder_entries(src, on):
    seen = {}
    for m in re.finditer(r"\{\s*id: '(\w+)',([^{}]*)content: \{\s*type: 'startEntry'", src):
        w = re.search(r"when: '((?:[^'\\]|\\.)*)'", m.group(2))
        seen[m.group(1)] = w.group(1) if w else "true"
    missing = [i for i in _FOLDER if i not in seen]
    assert not missing, f"بنودٌ لم يجدها الفحصُ في محتوى الترحيب: {missing}"
    return [i for i in _FOLDER if _holds(seen[i], on)]


@check("بنودُ «بدء» لفتح مجلّد: من جهاز الزائر بلا خادم، ومن الخادم حين يكون خلف الصفحة، والمُرقِّعُ يُعيد التشغيلَ بلا أثر وعلى CRLF [T346]",
       subject="build/patch_welcome_web_entries.py", reads=["tests/apply/snapshot/" + _REL, _STEP])
def _welcome_folder_entries():
    tmp = tempfile.mkdtemp(prefix="mihrab-welcome-entries-")
    try:
        dst = os.path.join(tmp, *_REL.split("/"))
        os.makedirs(os.path.dirname(dst))
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/")), dst)
        before = _read(dst)
        code, out = _run(tmp)
        assert code == 0, f"المُرقِّعُ فشل على اللقطة: {out}"
        after = _read(dst)
        wrong = [f"{name}: {got} لا {want}" for name, on, want in _CASES
                 if (got := _folder_entries(after, set(on))) != want]
        assert not wrong, "بنودُ فتح المجلّد في صفحة الترحيب: " + "؛ ".join(wrong)
        ours = after[after.index("id: 'mihrabOpenFolderWeb'"):]
        cmd = re.search(r"command: '([^']+)'", ours).group(1)
        assert cmd == "command:workbench.action.files.openFolder", f"أمرُ بندنا {cmd} لا openFolder — و`addRootFolder` يضيف إلى المفتوح، والبندُ اسمُه «افتح» [T459]"
        title = re.search(r"localize\('mihrab\.openFolderWeb\.title', \"([^\"]+)\"\)", after).group(1)
        assert f"«{title}» في صفحة الترحيب" in _read(os.path.join(ROOT, _STEP)), f"{_STEP} لا يسمّي البندَ باسمه «{title}»"
        code, out = _run(tmp)
        assert code == 0 and _read(dst) == after, f"التشغيلُ الثاني غيّر الملفّ أو فشل: {out}"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(before.replace("\n", "\r\n"))
        code, out = _run(tmp)
        with open(dst, encoding="utf-8", newline="") as f:
            crlf = f.read()
        assert code == 0 and crlf == after.replace("\n", "\r\n"), f"المُرقِّعُ على CRLF ليس كما على LF: {out}"
        # بندُنا بصيغةٍ أقدم، ثمّ شرطٌ تغيّر في المنبع: فشلٌ صريحٌ والملفُّ كما هو.
        older = after.replace("when: 'isWeb && hasWebFileSystemAccess && !remoteName && workbenchState != \\'workspace\\''", "when: 'hasWebFileSystemAccess'")
        assert older != after, "شرطُ بندنا في المُرقِّع ليس كما يفترضه الفحص"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(older)
        code, _ = _run(tmp)
        assert code != 0 and _read(dst) == older, "المُرقِّعُ قبل بندَه بصيغةٍ أقدم، أو كتب الملفَّ وهو يفشل"
        moved = before.replace("when: '!isWeb && !isMac'", "when: '!isWeb'")
        assert moved != before, "شرطُ topLevelOpenFolder في اللقطة ليس كما يفترضه الفحص (تغيّر المنبع؟)"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(moved)
        code, _ = _run(tmp)
        assert code != 0 and _read(dst) == moved, "المُرقِّعُ مرّ والشرطُ ليس كما قِيس، أو كتب الملفَّ وهو يفشل"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
