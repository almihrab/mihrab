# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabCommitBar.ts` [PHN-01 · T367]: وصلُ شريط الإيداع بالمنضدة وبإضافة git.
وما يفعله الزرُّ وما يقوله يقيسه `tests/apply/phone_commit.test.mjs`، والشريطُ على الجهاز `tests/android/smoke.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabCommitBar_ts`.
"""
import os
import re

from lint_checks._framework import M, ROOT, _read, check


@check("شريطُ الإيداع: في «التغييرات» على الهاتف وحدَه، لا يضيع فيه وصفٌ، ولا يبدأ عملان، وما نقص يبقى مقولًا، ولا يحلّ كلامُنا محلَّ سؤال الثقة [T367]",
       subject="patches/core/mihrabCommitBar.ts", reads=["tests/bundle/check_injected.py"])
def _commit_bar_wiring():
    src = re.sub(r"\s+", " ", re.sub(r"(?<![:\\])//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabCommitBar.ts")), flags=re.S)))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; }"),
        ("يظهر في غير «التغييرات»", "const screen = phone && this.layoutService.isVisible(Parts.SIDEBAR_PART) && this.panes.getActivePaneComposite(ViewContainerLocation.Sidebar)?.getId() === VIEWLET_ID;"),
        ("يبقى مكانُه محجوزًا بعد غيابه", "this.bar.remove(); reservePhoneBar(this.layoutService, OWNER, 0); return;"),
        ("يغطّي آخرَ القائمة", "reservePhoneBar(this.layoutService, OWNER, others + this.bar.offsetHeight);"),
        ("يغطّي شريطًا تحته", "this.bar.style.bottom = `${others}px`;"),
        ("معه حقلُ المنبع، فالوصفُ في موضعين", "if (phone && input.visible) { input.visible = false; this.hidden.add(input);"),
        ("يترك حقلَ المنبع في مستودعٍ من عدّةِ مستودعات", "scmService.onDidAddRepository(added => { this.hideInput(added);"),
        ("لا يُخفي حقلَ مستودعٍ كان قبله", "for (const repository of this.scmService.repositories) { this.hideInput(repository); }"),
        ("لا يبدأ بمستودع الملفّ المفتوح", "const wanted = [this.scmViewService.activeRepository.get()?.repository, this.scmViewService.focusedRepository];"),
        ("لا يتبع الملفَّ المفتوح", "this._register(editorService.onDidActiveEditorChange(() => { this.choose = 'always'; later(); }));"),
        ("يبدّل المستودعَ تحت من يكتب حين يُكتشف غيرُه، أو لا يعرف مستودعًا اكتُشف بعد أن فُتح ملفُّه", "scmService.onDidAddRepository(added => { this.hideInput(added); if (added === this.opened) { this.choose = 'always'; } else if (!scmViewService.didFinishLoadingRepositories.get()) { this.choose ??= 'hidden'; } later(); })"),
        ("يختار غيرَ مستودع الملفّ المفتوح", "repository = file && this.scmService.getRepository(file); return repository?.provider.providerId === 'git' ? repository : undefined;"),
        ("يعيد الاختيارَ مع كلّ رسم", "const { opened, choose } = this; this.choose = undefined;"),
        ("يُخفي مشروعَ الملفّ المفتوح وراء اختيار الجلسة السابقة", "if (opened && (choose === 'always' || choose === 'hidden' && !this.scmViewService.isVisible(opened))) { this.scmViewService.toggleVisibility(opened, true); this.scmViewService.focus(opened);"),
        ("يختار على الحاسوب", "if (phone) { this.chooseOpened(); }"),
        ("يقول غيرَ ما فعل", "now.step === 'commit' ? COMMITTED : synced(now.step, title)"),
        ("يودع في غير مستودع الملفّ المفتوح", "return wanted.map(r => git.find(of => of.id === r?.id)).find(r => r) ?? git[0];"),
        ("يُظهر حقلًا أخفاه صاحبُه", "} else if (!phone && this.hidden.delete(input)) { input.visible = true;"),
        ("يعكس اسمَ مشروعٍ أوّلُه رقم: «pub-0»", "several ? `صف ما غيّرت في \\u2068${basename(several)}\\u2069` : 'صف ما غيّرت';"),
        ("يقول «أُودع» فوق تعديلٍ جديد", "this.done = changes > this.done.changes ? undefined : { ...this.done, changes };"),
        ("يقول «يودع…» ولا شيءَ يعمل", "enabled: button.enabled || !of('index', 'workingTree') && command === 'git.commit' && of('untracked') > 0 },"),
        ("لا يعرف زرَّ المنبع باسمه المستعار، فلا يعرض النشرَ ولا الدفع", "command = button ? commandName(button.command.id, button.command.arguments) : ''; return {"),
        ("لا يصل ما كُتب إلى إضافة git", "this.repository?.input.setValue(this.field.value, true);"),
        ("لا يظهر وصفٌ كُتب من قبل", "if (this.field.value !== repository.input.value) { this.field.value = repository.input.value; }"),
        ("تشغّل كتابتُه اختصاراتِ المنضدة", "addDisposableListener(this.field, EventType.KEY_DOWN, e => e.stopPropagation())"),
        ("لمستان على «إيداع» تدفعان", "if (this.doing || !this.tap.allowed(performance.now())) { return;"),
        ("لا يعرف أنّ معنى زرّه تغيّر", "this.tap.means(now.step, performance.now());"),
        ("يمحو ما ينقص وهو ما زال ناقصًا", "if (this.told !== now.missing) { this.told = undefined; }"),
        ("يعمل وفي الطلب نقص", "if (now.missing) { status(now.missing); this.done = undefined; this.told = now.missing;"),
        ("لا ينقل من لا وصفَ عنده إلى الحقل", "if (now.step === 'commit' && !repository.input.value.trim()) { this.field.focus(); }"),
        ("يقول «أُودع» وما أُودع", "root)) { return;"),
        ("ينشر أو يدفع من يريد الإيداع", "now.step === 'commit' ? 'mihrab.phoneGit.commit' : 'mihrab.phoneGit.sync', root)"),
        ("يبقى معطَّلًا بعد الفشل", "} finally { this.doing = undefined; this.later(); }"),
        ("يعيد رسمَ الزرّ تحت الإصبع فتضيع اللمسة", "const drawn = JSON.stringify([note, now, doing]); if (drawn === this.drawn) { return; } this.drawn = drawn;"),
        ("يحلّ كلامُه محلَّ سؤال الثقة في مجلّدٍ لا يوثَق به أو مستودعٍ أعلى", "return of('git.state') === 'initialized' && !of('git.missing') && !['git.parentRepositoryCount', 'git.unsafeRepositoryCount', 'git.closedRepositoryCount'].some(of);"),
        ("يبدأ سجلًّا واحدًا لكلّ المشاريع", "return !!folder && (!this.home || ![this.home, `${this.home}/projects`].includes(folder.uri.path));"),
        ("لا يعود الدفعُ حين تعود الشبكة", "for (const type of ['online', 'offline']) { this._register(addDisposableListener(mainWindow, type, later)); }"),
        ("يأخذ الزرُّ المؤشّرَ فتُغلق لوحةُ المفاتيح قبل اللمسة", "for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) { this._register(addDisposableListener(node, type, e => e.preventDefault())); }"),
    ):
        assert needle in src, f"شريطُ الإيداع {what}"
    pinned = sum(rel == "src/vs/workbench/api/common/extHostCommands.ts" and "[T367]" in why for rel, _n, why in M.UPSTREAM_CONTRACTS)
    assert pinned == 3, f"صيغةُ الاسم المستعار في المنبع بلا عقودها الثلاثة [T367] في UPSTREAM_CONTRACTS ({pinned})"
    l2 = re.search(r"^_COMMIT_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    ident = re.search(r"static readonly ID = '([^']+)'", src).group(1)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
