# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabRunView.ts` [PHN-01 · T365 · T403]: وصلُ زرّ التشغيل والناتج وبطاقة الخطأ بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
وما يُشغَّل وما يقال في ‏mihrabRun.ts، يشغّله `tests/apply/phone_run.test.mjs`. والعمليّةُ في `mihrabRunner_ts.py`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabRunView_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("زرُّ التشغيل: على الهاتف وحدَه، ويحفظ قبل أن يشغّل، ولا تُحسب لمسةٌ على زرٍّ تبدّل، والرجوعُ يخفي ولا يوقف، ولا تُفتح لوحةُ المفاتيح إلّا لمن طلبها، واسمُه ما يبحث عنه L2 [T365]",
       subject="patches/core/mihrabRunView.ts", reads=["tests/bundle/check_injected.py"])
def _run_view_wiring():
    flat = re.sub(r"\s+", " ", re.sub(r"(?<![:\\])//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabRunView.ts")), flags=re.S)))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; } this._register("),
        ("يظهر على جهازٍ لوحيّ، أو فوق الملفّات والطرفيّة", "const covered = !phone || this.layoutService.isVisible(Parts.SIDEBAR_PART) || this.layoutService.isVisible(Parts.PANEL_PART); const open = this.open && !!run && !covered && !(this.beside && this.shell.keyboard);"),
        ("له زرٌّ حيث لا خادمَ يشغّل", "const shown = this.runner.available ? this.shown : undefined; return shown?.ours ? shown.resource : undefined;"),
        ("لا يظهر زرُّه إن جاء الخادمُ بعد الملفّ", "runner.onDidChangeAvailable(later)"),
        ("بلا زرٍّ لملفٍّ كان مفتوحًا حين بدأ التطبيق، حتّى يُبدَّل [T1126]", "this._register(runner.onDidChangeAvailable(later)); this.follow();"),
        ("يشغّل ما ليس ملفًّا في المحرّر، أو لا يعرف ما لم يُحفظ بلغته", "return model && resource ? { resource, ours: canRun(resource.path, model.getLanguageId(), !!this.editorService.activeEditor?.hasCapability(EditorInputCapabilities.Untitled)) } : undefined;"),
        ("يختفي زرُّه والبرنامجُ يعمل وملفٌّ آخرُ ظاهر، أو يبقى فوق الناتج أو فوق ما يُكتب بالعرض", "this.place(this.button, !covered && !(this.wide && this.shell.keyboard) && (open ? other : running || !!file));"),
        ("لا يتغيّر اسمُ زرّه حين يصير «أوقف»", "running ? `أوقف ${run.name}` : file ? `شغّل ${basename(file)}` : ''"),
        ("توقفه اللمسةُ الثانيةُ التي شغّلته", "this.tap.means(running ? 'stop' : 'run', performance.now());"),
        ("لا يمهل الزرَّ الدائريّ، أو يشغّل بلمسة «أوقف» برنامجًا انتهى الآن", "private pressed(): void { if (!this.tap.allowed(performance.now())) { return; } if (this.button.classList.contains('stop')) { this.stop(); } else { this.shell.tap(); this.start(); } }"),
        ("لا يوقفه زرُّ «أوقف»", "stop(): void { if (this.run && isRunning(this.run.state)) { this.shell.tap(); this.run.stop(); } }"),
        ("يوقف البرنامجَ حين يخفي الناتج، أو يترك لوحةَ المفاتيح مفتوحة", "hide(): void { this.open = this.tall = false; if (this.typing) { this.closeKeyboard(); } this.later(); }"),
        ("لا يفتحه شريطُه", "addDisposableListener(this.strip, EventType.CLICK, () => this.show())"),
        ("لا يكبّره عنوانُه", "addDisposableListener(this.title, EventType.CLICK, () => { this.tall = !this.tall; this.later(); })"),
        ("ينسخ غيرَ ناتجه، أو يقول «نُسخ» قبل أن يُنسخ", "await this.clipboardService.writeText(this.run.output); status('نُسخ الناتج');"),
        ("يعرض تكبيرًا لا يغيّر شيئًا، أو لا يُصغَّر بالعرض بعد أن كُبِّر [T409]", "this.whole = this.typing || !this.wide && half >= room;"),
        ("يبقى عنوانُه زرًّا حيث لا يُكبَّر", "this.title.disabled = this.whole;"),
        ("يغطّي زرُّه شريطَ الأنشطة أو شريطَ الحالة", "mainContainer.style.setProperty('--mihrab-editor-right', `${container.right - editor.right}px`); mainContainer.style.setProperty('--mihrab-editor-bottom', `${container.bottom - editor.bottom}px`);"),
        ("يُطلب من لوحة الأوامر فلا يُرى: الملفّاتُ أو الطرفيّةُ فوقه", "for (const part of [Parts.SIDEBAR_PART, Parts.PANEL_PART] as const) { if (this.open && this.layoutService.isVisible(part)) { this.layoutService.setPartHidden(true, part); } }"),
        ("يبقى تحت الملفّات من طلب إظهارَه", "this.open = !!this.run; this.uncover(); this.later();"),
        ("يشغّل من لوحة الأوامر تحت الملفّات", "this.open = true; this.uncover();"),
        ("يسكت حين يتعذّر التشغيل، أو يقول «تعذّر» لمن ألغاه", "} catch (error) { this.failed(error); } finally { this.busy = false; this.later(); } } private failed(error: unknown): void { if (isCancelled(error)) { return; } onUnexpectedError(error); this.notificationService.error('تعذّر التشغيل.'); }"),
        ("يسكت عن ملفٍّ سُمّي الآن بامتدادٍ لا يُشغَّل، أو يرفضه وإضافتُه تشغّله", "if (!command) { if (!this.startContributed()) { this.notificationService.error('هذا النوع لا يُشغَّل هنا. جرّب js أو ts أو py أو sh.'); } return; }"),
        ("لا يمهل «أعد التشغيل»", "if (this.run && this.tap.allowed(performance.now())) { this.start(this.run.command.path); }"),
        ("يأخذ المؤشّرَ من المحرّر", "for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) { this._register(addDisposableListener(node, type, e => e.preventDefault())); }"),
        ("يبقى فوق ملفٍّ فُتح الآن", "editorService.onDidActiveEditorChange(() => { this.makeRoom(); this.follow(); later(); })"),
        ("يغطّي ما يُكتب في الملفّ", "this.open &&= !keyboard || this.typing || this.wide;"),
        ("يسبق لوحةَ المفاتيح إلى زرّ الرجوع، أو يوقف به البرنامج", "shell.back.add(BackRank.Output, () => this.shell.keyboard ? this.closeKeyboard() : this.hide())"),
        ("لا يتبع زرَّ الرجوع", "this.back?.set(open);"),
        ("يترك برنامجَ الصفحة السابقة يعمل", "if (runner.available) { runner.endLeftover(); } else { this._register(Event.once(runner.onDidChangeAvailable)(() => runner.endLeftover())); } later();"),
        ("لا يُنسخ ناتجُه بزرّ", "[this.copying, !running && !result.silent]"),
        ("لا يقول إنّه نُسخ", "icon.classList.replace('codicon-copy', 'codicon-check');"),
        ("تفتح اللمسةُ الثانيةُ على الزرّ لوحةَ المفاتيح", "this.settling.value = disposableTimeout(() => this.host.classList.add('settled'), SETTLE);"),
        ("لا يمهل اللمسةَ إلّا أوّلَ مرّة", "this.settling.clear(); this.host.classList.remove('settled');"),
        ("يعيد رسمَ أزراره مع كلّ سطر، فتضيع لمسةُ «أوقف»، أو يبقى الاسمُ بعد أن يتبدّل الملفّ", "const drawn = `${run.name} ${run.state} ${this.tall} ${this.whole} ${other}`, same = drawn === this.drawn; if (!same) { this.drawn = drawn;"),
        ("لا يُنطق حين تتغيّر حالُه", "if (run.state !== this.told) { this.told = run.state; status(spokenStatus(result)); }"),
        ("يغطّي آخرَ المحرّر", "reservePhoneBar(this.layoutService, OWNER, height < room ? others + height : 0);"),
        ("لا يأخذ مكانَ المحرّر لمن يكتب للبرنامج", "const half = outputHeight(room, container.width, container.height), height = this.tall || this.typing ? room : half;"),
        ("يشغّل قبل أن يُسأل عن الثقة، أو يشغّل بأمر الإضافة ما شُغّل من قبل", "if (!await this.trustService.requestWorkspaceTrust()) { return; } if (!path && this.startContributed()) { return; }"),
        ("لا يعرف أمرَ التشغيل الذي تضيفه إضافة، أو لا يعرفه والمحرّرُ مقسوم [T1126]", "const context = isCodeEditor(control) ? control.invokeWithinContext(accessor => accessor.get(IContextKeyService)) : undefined; this.menu.value = context && this.menuService.createMenu(MenuId.EditorTitleRun, context);"),
        ("لا يظهر زرُّه حين تُثبَّت الإضافةُ والملفُّ مفتوح [T1126]", "this.changes.value = this.menu.value?.onDidChange(() => this.later());"),
        ("بلا زرٍّ لملفٍّ تشغّله إضافتُه [T1126]", "file = this.file ?? (this.contributed && this.shown?.resource), run = this.run;"),
        ("له زرٌّ ولا أمرَ له في لوحة الأوامر [T1126]", "this.runnable.set(!!file);"),
        ("تسبق الإضافةُ برنامجَ التطبيق، ولو قبل أن يتّصل الخادم [T1126]", "const shown = this.shown; if (!shown || shown.ours) { return undefined; }"),
        ("يأخذ من أوامر الإضافات غيرَ التشغيل [T1126]", "this.menu.value?.getActions({ arg: shown.resource }).flatMap(([, actions]) => actions).filter(action => action instanceof MenuItemAction); return runAction(actions ?? [], ({ item: { icon } }) => ThemeIcon.isThemeIcon(icon) ? icon.id : undefined);"),
        ("لا ينادي أمرَ الإضافة، أو ينتظره فيتعطّل الزرّ، أو يسكت حين يفشل [T1126]", "const action = this.contributed; if (action) { if (this.shell.keyboard) { this.closeKeyboard(); } action.run().catch(error => this.failed(error)); } return !!action; }"),
        ("يشغّل ما أُلغيت تسميتُه", "editor: this.editorService.activeEditor! })).success) { return; }"),
        ("يشغّل نسخةً لم تُحفظ", "if (!(await this.editorService.saveAll()).success) {"),
        ("لا يقول إنّه لم يُشغَّل", "فلم يُشغَّل.`); return; }"),
        ("يشغّل برنامجين معًا", "this.busy = true; try { await this.startNow(path); } catch"),
        ("يترك السابقَ يعمل", "this.listening.clear(); this.run = undefined; const run = this.run = await this.runner.start(command);"),
        ("لا تتبع حياتُه حياةَ برنامجه", "store.add(run); store.add(run.onDidChange(() => this.changed(run)));"),
        ("يُفتح ضيّقًا فوق لوحة المفاتيح", "this.uncover(); if (this.shell.keyboard) { this.closeKeyboard(); }"),
        ("لا يقول لمَ لم يبدأ", "if (run.notStarted) { this.notificationService.error(run.command.missing); this.run = undefined; this.listening.clear(); }"),
        ("لا يغلق لوحةَ المفاتيح حين ينتهي من كُتب له", "else if (!isRunning(run.state) && this.typing) { this.closeKeyboard(); }"),
        ("لا تُفتح لوحةُ المفاتيح لمن طلبها", "private type(): void { this.shell.type(); this.run?.type(); }"),
        ("يعرض خطأً لمن أوقف برنامجَه أو نجح", "this.error = run.state === 'failed' ? errorIn(run.output, run.command.cwd) : undefined; }"),
        ("لا يقول شريطُه لمن النتيجةُ وملفٌّ آخرُ مفتوح، أو يعكس الاسم، أو يضع نقطتَه عن يمينه [T691]", "if (other) { append(this.strip, $('span.owner', undefined, $('bdi', undefined, run.name))); } append(this.strip, this.line);"),
        ("لا يعرف أنّ الملفَّ الظاهرَ غيرُ الذي شُغّل [T691]", "const other = shown?.path !== run.command.path;"),
        ("لا ينطق شريطُه اسمَ من شُغّل [T691]", "this.strip.ariaLabel = stripLabel(result, other);"),
        ("يقول شريطُه المطويُّ آخرَ سطرٍ من الأثر لا الخطأ", "this.line.textContent = this.error?.message ?? run.last;"),
        ("يعيد رسمَ أزراره مع كلّ سطر، فتضيع لمسةُ «أوقف»", "if (same) { return; } this.drawError();"),
        ("لا تختفي بطاقةُ خطئه حين يُعاد التشغيل", "private drawError(): void { clearNode(this.card);"),
        ("لا يقول السطرَ في عنوانه، ولا ملفَّه إن لم يكن الذي شُغّل", "line: this.error?.line, file: fileName(this.error) };"),
        ("بلا بطاقةٍ حين يخطئ البرنامج", "if (!this.error) { return; } const { message, path, line } = this.error, name = fileName(this.error), at = line === undefined ? '' : `، السطر ${line}`;"),
        ("لا تنطق بطاقتُه الخطأَ وموضعَه", "{ 'aria-label': `اذهب إلى الخطأ: ${message}، ${name}${at}` }"),
        ("بطاقتُه بلا رسالة", "append(node, $('span.message', { dir: /[a-z]/i.test(message) ? 'ltr' : 'rtl' }, message));"),
        ("بطاقتُه بلا الملفّ والسطر", "append(node, $('span.place', undefined, $('bdi', undefined, name!), at));"),
        ("تأخذ لمسةُ بطاقته المؤشّرَ", "this.copying, this.closing, this.card]"),
        ("لا تفتح بطاقتُه ملفًّا عُرف وحدَه بلا سطر", "if (!this.error?.path || !this.origin) { return; }"),
        ("يغطّي السطرَ الذي فتحته بطاقتُه", "const { path, line, column } = this.error; this.makeRoom();"),
        ("يترك السطرَ في ربع المحرّر: يُطلب وسطُه والناتجُ ما زال يأخذ نصفَه", "this.makeRoom(); this.update(); const selection"),
        ("تفتح بطاقتُه الملفَّ عند غير السطر", "{ startLineNumber: line, startColumn: column ?? 1 }"),
        ("يترك السطرَ في طرف المحرّر", "control.revealLineInCenter(at);"),
        ("يلوّن غيرَ سطر الخطأ، أو لا يلوّنه ولا رقمَه", "{ range: new Range(at, 1, at, 1), options: { description: OWNER, isWholeLine: true, className: 'mihrab-run-error-line', lineNumberClassName: 'mihrab-run-error-number' } }"),
        ("لا يزيل اللون", "if (!model.isDisposed()) { model.deltaDecorations(marks, []); }"),
        ("بطاقتُه زرٌّ لا يفتح شيئًا", "append(this.card, path ? $<HTMLButtonElement>('button.error', "),
        ("تغطّي بطاقتُه آخرَ الناتج حين تظهر", "this.draw(run, running); if (this.card.offsetHeight !== card) { this.layout(open); }"),
        ("تغطّي بطاقتُه الناتج", "`${height - RUN_TITLE_HEIGHT - this.card.offsetHeight}px`"),
        ("لا تفتح بطاقتُه الملفّ", "this._register(addDisposableListener(this.card, EventType.CLICK, () => this.goToError()));"),
        ("تفتح بطاقتُه ملفًّا ليس في هذا المشروع", "resource: this.origin.with({ path })"),
        ("تفتح بطاقتُه لوحةَ المفاتيح قبل أن يُقرأ السطر", "options: { selection, preserveFocus: true }"),
        ("يلوّن سطرًا ليس في الملفّ", "const at = Math.min(line, model.getLineCount());"),
        ("يبقي لونَ السطر وقد عُدّل", "store.add(model.onDidChangeContent(() => this.marked.clear()));"),
        ("يبقي لونَ خطأٍ شُغّل بعده", "this.origin = file ?? this.origin; this.marked.clear();"),
        ("أوامرُه في لوحة أوامر الحاسوب", "f1: true, precondition: ContextKeyExpr.and(MihrabPhoneContext, precondition)"),
        ("يظهر زرُّه بعد الملفّ بثوانٍ", "registerWorkbenchContribution2(MihrabRunView.ID, MihrabRunView, WorkbenchPhase.BlockRestore);"),
        ("يعيد تخطيطَ الشاشة مع كلّ سطر، أو لا يتبعه سطرُ الشريط", "store.add(run.onDidWrite(() => this.wrote())); this.update(); }"),
        ("لا يكتب آخرَ سطرٍ في الشريط وحدَه", "if (this.strip.isConnected && !this.writing.value) { this.writing.value = scheduleAtNextAnimationFrame(mainWindow, () => { this.writing.clear(); this.line.textContent = this.error?.message ?? this.run?.last ?? ''; }); }"),
        ("يبقى فوق الشيفرة والهاتفُ بالعرض، أو تحتها [T409]", "private get beside(): boolean { return this.wide && !this.tall && !this.typing; }"),
        ("يخفي الناتجَ لمن فتح ملفًّا أو لمس الخطأ والهاتفُ بالعرض، أو يبقيه وهو بالطول [T409]", "private makeRoom(): void { this.tall = false; this.open &&= this.wide; }"),
        ("يقيس وضعَ الجهاز لا مكانَ المنضدة [T409]", "const { width, height } = this.layoutService.mainContainer.getBoundingClientRect(); return isSideBySide(width, height);"),
        ("يغطّي طرفَ الشيفرة والهاتفُ بالعرض، أو يُحسب التنقّلُ من عرضه [T409]", "reservePhoneBar(this.layoutService, OWNER, outputWidth(container.width - phoneSideWidth(OWNER)), 'left'); this.run!.show(this.host); return;"),
        ("يبقى نصفَ الشاشة بعد أن صار بجانب الشيفرة، أو لا يُكبَّر [T409]", "this.output.classList.toggle('beside', beside); if (beside) { this.whole = false; this.size(others, container.height - others);"),
        ("بلا زرٍّ بالعرض لملفٍّ غيرِ الذي شُغّل، أو له زرّان لملفٍّ واحد [T409]", "const other = this.beside && !running && !!file && file.path !== run?.command.path;"),
    ):
        assert needle in flat, f"الناتج {what}"
    for command, does in (("file", "start"), ("stop", "stop"), ("again", "restart"), ("copy", "copy"), ("show", "show")):
        assert re.search(rf"\['mihrab\.run\.{command}', '[^']+', '[^']+', \w+, view => view\.{does}\(\)\]", flat), \
            f"الأمرُ ‏mihrab.run.{command} ليس في لوحة الأوامر، أو يفعل غيرَ اسمه"
    l2 = re.search(r"^_RUN_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
