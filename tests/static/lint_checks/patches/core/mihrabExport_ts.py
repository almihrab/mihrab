# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabExport.ts` [PHN-01 · T402]: تصديرُ المشروع من تطبيق أندرويد، ورسائلُه كما يكتبها `Shell.java`.
وما يُكتب في الملفّ يقيسه `tests/apply/phone_export.test.mjs`، والمنتقي نفسُه `tests/android/smoke.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabExport_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_SRC = ("android", "src", "dev", "mihrab", "android")


def _flat(*parts):
    return re.sub(r"\s+", " ", re.sub(r"(?<![:\\])//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, *parts)), flags=re.S)))


@check("تصديرُ المشروع: في تطبيق أندرويد وحدَه، بعد الحفظ، ولا يقطع كتابةً ليقول إنّ المشاريعَ تُحذف مع التطبيق، ونصفُ ملفٍّ لا يبقى [T402]",
       subject="patches/core/mihrabExport.ts",
       reads=["patches/core/mihrabPhoneShell.ts", "/".join(_SRC) + "/Shell.java", "/".join(_SRC) + "/MainActivity.java", "android/AndroidManifest.xml", "tests/bundle/check_injected.py"])
def _export_wiring():
    page, bridge = _flat("patches", "core", "mihrabExport.ts"), _flat("patches", "core", "mihrabPhoneShell.ts")
    shell, activity, manifest = _flat(*_SRC, "Shell.java"), _flat(*_SRC, "MainActivity.java"), _read(os.path.join(ROOT, "android", "AndroidManifest.xml"))
    for what, needle, text in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; }", page),
        ("يعمل في متصفّحٍ لا تطبيقَ وراءه", "if (shell.app && !started) {", page),
        ("لا يبدأ إن اتّصل التطبيقُ بعده", "this._register(shell.onDidConnect(start)); start();", page),
        ("أمرُه في لوحة أوامر المتصفّح", "f1: true, precondition: MihrabAppContext }", page),
        ("بندُه في قائمة المتصفّح", "when: ContextKeyExpr.and(MihrabAppContext, ContextKeyExpr.or(ExplorerFolderContext, ExplorerRootContext))", page),
        ("يترك «تنزيل» بلا أثر في التطبيق", "CommandsRegistry.registerCommand('explorer.download', accessor => exportItems(accessor, chosen(accessor)))", page),
        ("ينسخ ما لم يُحفظ", "if (!(await editors.saveAll()).success) {", page),
        ("لا يقول إنّه فشل", "if (done.result === 'failed') { notifications.prompt(Severity.Error,", page),
        ("لا يقول ما تركه", "if (done.skipped) { notifications.prompt(Severity.Warning, `النسخة ناقصة: لم يُنسخ منها ${done.skipped} ", page),
        ("يخفي خبرَ النقص قبل أن يُقرأ", "[{ label: 'حسنًا', run: () => { } }], { sticky: true });", page),
        ("لا يقول إنّ شيئًا لم يُصدَّر", "if (!items.length) { notifications.info('لا مشروع مفتوح. افتح مجلدًا أولًا.'); return; }", page),
        ("يسكت عن الحذف وقد خرج ملفٌّ واحد", "const all = projects(accessor).every(p => items.some(i => isEqualOrParent(p.resource, i.resource)));", page),
        ("يسكت عن الحذف وقد خرج ملفٌّ واحد", "if (all) { storage.store(TOLD_KEY, true,", page),
        ("لا يقول إنّ المشاريعَ تُحذف مع التطبيق", "this.saving.value = this.workingCopyService.onDidSave(() => this.tell());", page),
        ("يخفي خبرَ الحذف قبل أن يُقرأ", "{ label: 'لاحقًا', run: () => { } }, ], { sticky: true });", page),
        ("يقطع الكتابةَ بإشعار", "this.due = this.shell.keyboard && !this.told; if (this.due || this.told) { return; }", page),
        ("يعيد قولَه كلَّ مرّة", "this.saving.clear(); this.storageService.store(TOLD_KEY, true,", page),
        ("لا يعرف أنّه في التطبيق", "this._register(shell.onDidConnect(() => app.set(true)));", bridge),
        ("لا يصل طلبُه إلى التطبيق", "this.send({ type: 'export', id: this.asked, paths, zip, name });", bridge),
        ("لا يصل جوابُه إلى من طلبه", "else if (m?.type === 'exported') { this.exports.get(m.id)?.(m); this.exports.delete(m.id); }", bridge),
        ("لا يسمع التطبيقُ طلبَه", 'case "export": askWhere(m); break;', shell),
        ("يكتب ما خارج مجلّد المستخدم", 'e = new Export(new File(activity.getFilesDir(), "home"));', shell),
        ("يبقى «يجري التصدير…» لمن رجع من شاشة النظام", 'if (to == null) { exported(m, "cancelled", null, null); return; }', shell),
        ("يترك نصفَ ملفٍّ يُظنّ كاملًا", 'android.util.Log.w("Mihrab", "export", x); delete(to); }', shell),
        ("لا يحذف ما كُتب", "private void delete(Uri to) { try { DocumentsContract.deleteDocument(activity.getContentResolver(), to); }", shell),
        ("يترك ملفًّا فارغًا حين يغلق النظامُ التطبيقَ والشاشةُ مفتوحة", "if (m == null) { if (to != null) delete(to); return; }", shell),
        ("يترك آخرَ ملفٍّ أطول مكتوبٍ فوقه", 'openOutputStream(to, "wt")', shell),
        ("يجمّد الواجهةَ وهو يكتب", '}, "export").start();', shell),
        ("لا يصل ما اختاره صاحبُه", "if (code == Shell.EXPORT && shell != null) shell.exportTo(result == RESULT_OK && data != null ? data.getData() : null);", activity),
        ("يحذف النظامُ المشاريعَ مع التطبيق بلا سؤال", 'android:hasFragileUserData="true"', manifest),
    ):
        assert needle in text, f"التصدير {what}"
    l2 = re.search(r"^_EXPORT_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    ident = re.search(r"static readonly ID = '([^']+)'", page).group(1)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
