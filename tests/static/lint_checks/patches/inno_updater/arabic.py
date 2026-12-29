# -*- coding: utf-8 -*-
"""رقعةُ أداة التحديث ‏`patches/inno-updater/001-arabic.patch`: نصوصٌ وعرضٌ وحدَهما [UPD-09].

الأداةُ تحذف نسخةَ محراب المثبَّتة وتضع الجديدةَ مكانها، وشيفرتُها من VSCodium. فالرقعةُ لا تمسّ التبديلَ: سطرٌ يُحذف
من `main.rs` أو `util.rs` غيرُ أسطر الرسائل يحمرّ هنا قبل البناء. وأثرُ ما بقي يقيسه tests/updater/test_updater_exe.py
على الملفّ التنفيذيّ. تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module patches.inno_updater.arabic`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

PATCH = "patches/inno-updater/001-arabic.patch"
# النوافذُ وقالبُها. وmain.rs وutil.rs لما يُحذف منهما أدناه وحدَه.
SHOW = {"resources/main.manifest", "resources/resources.rc.template", "src/gui.rs", "src/resources.rs"}
REMOVED = {
    "src/main.rs": [
        "let msg = format!(",
        '"Failed to install Visual Studio Code update.\\n\\n\\',
        "Updates may fail due to anti-virus software and/or runaway processes. Please try restarting your machine before attempting to update again.\\n\\n\\",
        "Please read the log file for more information:\\n\\n\\",
        '{log_path}"',
        'gui::message_box(&msg, "Visual Studio Code", gui::MessageBoxType::Error);',
        '"vscode-inno-updater-{:?}.log",',
    ],
    "src/util.rs": [
        "pub fn retry<F, R, T>(task: &str, closure: F, max_attempts: T) -> Result<R, Box<dyn error::Error>>",
        "let msg = format!(",
        '"There was an error while {}:\\n\\n{}\\n\\nPlease verify there are no Visual Studio Code processes still executing.",',
        "task, err",
        ");",
        "&msg,",
        '"Visual Studio Code - Updater",',
    ],
}
# ما يُضاف إليهما: نصٌّ (سطرُه الأوّلُ يبدأ بعلامة الاقتباس، وتكملتُه بحرفٍ عربيّ)، أو نداءُ النافذة ومعاملاتُه، أو تعليق،
# أو اسمُ ملفّ السجلّ، أو توقيعُ `retry` وقد سُبق معاملُه الذي لم يعد يُقرأ بشرطة.
ADDED = re.compile(
    r'(?:"[^"{}]*[\u0600-\u06ff]|[\u0621-\u064a])[^"{}]*(\\n\\|",)$|gui::message_box\($|Some\(log_path\),$|None,$'
    r'|gui::MessageBoxType::Error,$|\);$|// |"mihrab-updater-\{:\?\}\.log",$'
    r'|pub fn retry<F, R, T>\(_task: &str, closure: F, max_attempts: T\) -> Result<R, Box<dyn error::Error>>$')


def _files(patch):
    """لكلّ ملفٍّ في الرقعة: ما يُحذف منه وما يُضاف إليه، بلا إزاحة."""
    out = {}
    for part in re.split(r"(?m)^diff --git ", patch)[1:]:
        name = re.match(r"a/(\S+) b/\1", part).group(1)
        body = part[part.index("\n@@"):]
        out[name] = tuple([ln[1:].strip() for ln in body.split("\n") if ln.startswith(sign) and ln[1:].strip()]
                          for sign in "-+")
    return out


@check("رقعةُ أداة التحديث نصوصٌ وعرضٌ وحدَهما: تبديلُ الملفّات كما هو في VSCodium [UPD-09]",
       subject=PATCH, reads=["build/build_inno_updater.sh"])
def _patch_leaves_the_swap_alone():
    # السكربتُ يطبّق هذه وحدَها، فلا تُبنى رقعةٌ لم تُفحص هنا
    script = re.sub(r"(?m)(^|\s)#.*$", "", _read(os.path.join(ROOT, "build", "build_inno_updater.sh")))
    applied = re.findall(r'patches/inno-updater/?[^\s"]*', script)
    assert applied == [PATCH] and script.count(" apply ") == 1, (
        f"build_inno_updater.sh يطبّق غيرَ {PATCH} وحدَها: {applied} [UPD-09]")
    files = _files(_read(os.path.join(ROOT, *PATCH.split("/"))))
    other = sorted(set(files) - SHOW - set(REMOVED))
    assert not other, f"{PATCH} تمسّ {', '.join(other)} — المسموحُ النوافذُ ونصوصُها [UPD-09]"
    for name, allowed in REMOVED.items():
        removed, added = files.get(name, ([], []))
        assert removed == allowed, (
            f"{PATCH}: ما يُحذف من {name} غيرُ أسطر الرسائل المعروفة: "
            f"{[x for x in removed if x not in allowed] or 'نقص سطر'} [UPD-09]")
        odd = [x for x in added if not ADDED.match(x)]
        assert not odd, f"{PATCH}: ما يُضاف إلى {name} ليس نصًّا ولا نداءَ نافذة: {odd} [UPD-09]"
