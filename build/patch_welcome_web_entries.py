#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""لوحُ الترحيب لا يَعِد بما لا خلفيّةَ له في محرابِ المتصفّح.

**العطب.** بندُ «‏Open Repository…» في `gettingStartedContent.ts` شرطُه
`workspacePlatform == 'webworker'` — وهو **متحقّقٌ عندنا بالضبط**، لأنّ البناءَ
الثابت بلا `remoteAuthority` فمضيفُ الامتدادات عاملُ ويب. وأمرُه
`command:remoteHub.openRepository` من إضافةِ **مايكروسوفت المِلكيّة**، ولا وجودَ لها
في محراب ولا في Open VSX.

فالنتيجةُ سطرٌ في **أوّل ثلاثةٍ يقرؤها الزائرُ الجديد**، بأيقونةٍ ووصفٍ مقنع، ونقرتُه
تُنتج «الأمرُ غيرُ معروف». وهو أسوأُ من زرٍّ معطَّل: يَعِد بميزةٍ مركزيّةٍ ثمّ يُكذّب
نفسَه في أوّل تفاعل.

**والعلاج** `when: 'false'` لا حذفُ البند: أصغرُ تغييرٍ يُبقي البنيةَ كما هي، ويسقط
من تلقائه يومَ يُدمَج مقترحُ المنبع أو تُشحَن إضافةٌ تُنفّذ الأمرَ فعلًا.

**وحين يكون خلف الصفحة خادم** [T346] (تطبيقُ أندرويد مثلًا) فالمجلّداتُ عليه لا على جهاز الزائر: بندُنا «اختر مجلّداً من جهازك»
لا يظهر، ويظهر بندُ المنبع «فتح مجلد...» الذي كان شرطُه `!isWeb`. ولا يظهر بندُنا في سطح المكتب: ‏`hasWebFileSystemAccess` صحيحٌ في
Electron أيضًا، فكان البندان يظهران معًا.

    python patch_welcome_web_entries.py <مسار شجرة vscode>
"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

REL = os.path.join("src", "vs", "workbench", "contrib", "welcomeGettingStarted",
                   "common", "gettingStartedContent.ts")

# ‏[PM-01] الملفُّ المقصودُ **مُعلَنٌ للطبقات** لا مستنبَطٌ منها. المُرقِّع يأخذ جذرَ
# الشجرة (لا مسارَ ملفّ)، فلا سبيلَ لـL1 أن يعرف ما يمسّه إلّا بإعلانٍ منه — وبلا
# الإعلان لا يدخل L1 أصلًا. وهذا بالضبط ما وقع: بقي خارجَ القياس حتّى كسر بناءَ
# ويندوز بمِرساةٍ فيها `\n` حرفيًّا. الصيغةُ `FILES` هي التي يقرأها
# `ROOT_PATCHER_FILES_ATTR` في `patches/manifest.py`.
FILES = (REL.replace(os.sep, "/"),)

# المِرساةُ **بمعرّف البند** لا بالشرط وحدَه: الشرطُ `workspacePlatform == 'webworker'`
# يرد على بنودٍ أخرى مشروعة، واستبدالُه أينما ورد يُطفئ ما يعمل.
#
# والفجوةُ `[^{}]*?` لا `(?:.*?\n)*?`: الأخيرةُ **تعبُر البنودَ** — الملفُّ فيه شرطا
# `webworker` (‏184 و264)، فيومَ يتغيّر شرطُ `topLevelGitOpen` في المنبع (وهو ما
# يقترحه م-٢٨ بالضبط) تسقط `DONE` وتقع المِرساةُ مرّةً واحدةً على **البند الخطأ**،
# فيُطفَأ «استكشف الإضافات» ويُطبَع ✅. الدفاعُ بترتيب `DONE` قبل `ANCHOR` مصادفةٌ
# لا تصميم. و`[^{}]` تحبس المطابقةَ داخل حدود البند الواحد.
ANCHOR = re.compile(
    r"(id:\s*'topLevelGitOpen',[^{}]*?when:\s*)'workspacePlatform == \\?'webworker\\?''")
DONE = re.compile(r"id:\s*'topLevelGitOpen',[^{}]*?when:\s*'false'")

# ── وبديلٌ يعمل مكانَ ما أُطفئ ──
# عمودُ «بدء» بعد الإطفاء **بندان** فقط: `topLevelOpenFolder` شرطُه `!isWeb`، و
# `topLevelOpenFolderWeb` شرطُه `workbenchState == 'workspace'` — و`boot.js` يمرّر
# `workspace: undefined` فالحالةُ `empty`. فالفعلُ الذي يتفاخر به شريطُ التنبيه
# («فتح مجلّد يحتاج Chrome أو Edge») **غائبٌ عن أوّل شاشة**.
#
# و`hasWebFileSystemAccess` هو المفتاحُ الصحيح (‏`common/contextkeys.ts`): يراه زائرُ
# Chrome/Edge ولا يراه زائرُ فايرفوكس — وهو **بعينه** الانقسامُ الذي يشرحه الشريط.
# لا وعدَ كاذبًا في أيٍّ من الحالتين.
#
# و`openFolder` لا `addRootFolder` [T459]: الثاني يضيف مجلّدًا إلى المفتوح واسمُ البند «افتح». والأوّلُ يعمل في المتصفّح
# بالرقعة 050 [T417]. وبعد أوّل مجلّدٍ يظهر بندُ المنبع «فتح مجلد...» (‏`topLevelOpenFolderWeb`)، فيغيب بندُنا: بندٌ واحدٌ في كلّ حال.
NEW_ENTRY = """	{
		id: 'mihrabOpenFolderWeb',
		title: localize('mihrab.openFolderWeb.title', "افتح مجلّداً…"),
		description: localize('mihrab.openFolderWeb.description', "اختر مجلّداً من جهازك. لا يُرفَع شيء — يبقى عندك."),
		when: 'isWeb && hasWebFileSystemAccess && !remoteName && workbenchState != \\'workspace\\'',
		icon: Codicon.folderOpened,
		content: {
			type: 'startEntry',
			command: 'command:workbench.action.files.openFolder',
		}
	},
"""
ENTRY_ID = "mihrabOpenFolderWeb"
# ‏[T346] بندُ المنبع بأمر `openFolder`: يعمل في المتصفّح أيضًا حين يكون خلف الصفحة خادم (‏`remoteName`)، وشرطُه يستثنيه.
FOLDER_ANCHOR = re.compile(r"(id:\s*'topLevelOpenFolder',[^{}]*?when:\s*)'!isWeb && !isMac'")
FOLDER_WHEN = "isWeb && remoteName || !isWeb && !isMac"
# ‏`\r?\n` لا `\n`: الملفُّ يُقرأ بـ`newline=""` (بلا ترجمةِ أسطر) كي يُكتَب كما
# وُجِد، فنهاياتُ سطره هي نهاياتُ **شجرة العمل** لا نهاياتٌ موحَّدة. وشجرةُ ويندوز
# تُستنسَخ بـ`core.autocrlf` مفعَّلًا، فسطرُها `\r\n` — والمِرساةُ الحرفيّةُ لا تراه.
#
# وثمنُ الإغفال قِيس: بناءُ ويندوز مضى في `npm ci` وترقيعِ المنبع كلِّه ثمّ سقط هنا،
# ونجح البناءُ نفسُه على لينكس من الالتزام عينِه. أي أنّ الرقعةَ كانت **تعمل حيث
# نقيس ولا تعمل حيث نشحن**. و`ANCHOR` أعلاه نجت مصادفةً لا تصميمًا: `[^{}]*?`
# يبتلع `\r` في طريقه.
INSERT_AT = re.compile(r"(?=\t\{\r?\n\t\tid: 'topLevelGitOpen',)")


def fail(msg):
    print("❌ " + msg, file=sys.stderr)
    return 1


def main(tree):
    path = os.path.join(tree, REL)
    if not os.path.isfile(path):
        return fail("لا ملفَّ محتوى الترحيب: " + path)
    src = io.open(path, encoding="utf-8", newline="").read()

    out = src
    changed = []

    if DONE.search(out):
        print("  ⏭️ بندُ «فتح المستودع» مُطفَأٌ سلفًا")
    else:
        n = len(ANCHOR.findall(out))
        if n != 1:
            return fail("مِرساةُ «topLevelGitOpen» وقعت " + str(n) + " مرّةً لا مرّةً "
                        "واحدة — بنيةُ الملفّ ليست ما قِيس. لا يُرقَّع موضعٌ لم يُقرأ.")
        out = ANCHOR.sub(lambda m: m.group(1) + "'false'", out, count=1)
        changed.append("«فتح المستودع…» مُطفَأ — أمرُه من إضافةٍ لا نشحنها")

    if ENTRY_ID in out:
        if NEW_ENTRY not in out.replace("\r\n", "\n"):
            return fail("بندُ «" + ENTRY_ID + "» موجودٌ بصيغةٍ غير هذه (شجرةٌ رقّعتها نسخةٌ أقدم؟) — أعِد الملفَّ إلى أصله ثمّ أعِد التشغيل.")
        print("  ⏭️ بندُ «افتح مجلّداً» موجودٌ سلفًا")
    else:
        m = len(INSERT_AT.findall(out))
        if m != 1:
            return fail("موضعُ الإدراج وقع " + str(m) + " مرّةً لا مرّةً واحدة.")
        # المُدرَجُ يتبع نهاياتِ الملفّ لا نهاياتِ هذا المصدر: سطورُ LF داخل ملفٍّ
        # بـCRLF تُنتج ملفًّا مختلطًا — يُصرَّف ويُشحَن، ويُفسِد كلَّ فرقٍ بعده.
        eol = "\r\n" if "\r\n" in out else "\n"
        entry = NEW_ENTRY.replace("\n", eol) if eol != "\n" else NEW_ENTRY
        out = INSERT_AT.sub(lambda _m: entry, out, count=1)
        changed.append("«افتح مجلّداً…» مُضافٌ في المتصفّح بلا خادم، بشرط hasWebFileSystemAccess")

    if "when: '" + FOLDER_WHEN + "'" in out:
        print("  ⏭️ بندُ «فتح مجلد...» يظهر مع الخادم سلفًا")
    else:
        k = len(FOLDER_ANCHOR.findall(out))
        if k != 1:
            return fail("مِرساةُ «topLevelOpenFolder» وقعت " + str(k) + " مرّةً لا مرّةً واحدة.")
        out = FOLDER_ANCHOR.sub(lambda m: m.group(1) + "'" + FOLDER_WHEN + "'", out, count=1)
        changed.append("«فتح مجلد...» يظهر في المتصفّح حين يكون خلفه خادم")

    if not changed:
        return 0
    tmp = path + ".mihrab-tmp"
    io.open(tmp, "w", encoding="utf-8", newline="").write(out)
    os.replace(tmp, path)
    for c in changed:
        print("  ✅ " + c)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
