# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneShell.ts` [PHN-01 · T394]: وصلُ تطبيق أندرويد ولوحةِ المفاتيح بالمنضدة، بقراءة نصّه: لا متصفّحَ
في L0. والمنطقُ في ‏mihrabShell.ts، يشغّله `tests/apply/phone_shell.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneShell_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("قناةُ تطبيق أندرويد: لا يفتحها إطارٌ في الصفحة، ولا مستمعَ لها على الحاسوب، والرجوعُ يتبع لوحةَ الأوامر والقائمةَ ونافذةَ السؤال، واسمُها ما يبحث عنه L2 [T394]",
       subject="patches/core/mihrabPhoneShell.ts", reads=["tests/bundle/check_injected.py"])
def _phone_shell_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneShell.ts"))
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    assert flat.count("if (!isMobile) { return; }") == 2, "أحدُ الجزأين يسجّل مستمعين على الحاسوب"
    for what, needle in (
        ("لا تعرف ما يُكتب به في المحرّر أو الطرفيّة", "const TEXT_INPUT = '.native-edit-context, .inputarea, .xterm-helper-textarea';"),
        ("لا تعرف ما يُلمس في المحرّر أو الطرفيّة", "const TEXT_AREA = '.monaco-editor .editor-scrollable, .xterm-screen';"),
        ("تحسب لوحةَ المفاتيح مفتوحةً بعد أن يُترك الحقلُ في المتصفّح", "addDisposableListener(mainWindow, EventType.FOCUS_OUT, measure)"),
        ("لا تسمع التطبيق", "addDisposableListener(mainWindow, 'message', (e: MessageEvent) => this.connect(e))"),
        ("لا تنفّذ الرجوع", "if (m?.type === 'back') { this.back.run(); }"),
        ("لا تسمع الرجوعَ في المتصفّح [T424]، أو تسمعه والتطبيقُ يسمعه", "this.send({ type: 'back', any }); this.browserBack.set(any && !this.port); });"),
        ("لا تطلب الرجوعَ من المتصفّح [T424]", "CloseWatcher } = mainWindow as unknown as { CloseWatcher?: new () => ICloseWatcher }; return CloseWatcher && new CloseWatcher(); }, () => this.back.run());"),
        ("تبقي رجوعَ المتصفّح بعد أن يتّصل التطبيق [T424]", "this.port = e.ports[0]; this.browserBack.set(false);"),
        ("تقرأ الحافظةَ من المتصفّح، وWebView يمنعها", "mainWindow.navigator.clipboard.readText = () => new Promise(resolve => { this.pastes.set(++this.asked, resolve); this.send({ type: 'paste', id: this.asked }); });"),
        ("ترفض النافذةَ المستقلّةَ بلا رسالةٍ أو على هيئة عطل [T982]", "refuseWindow = () => { dialogService.info('لا نوافذ مستقلة في تطبيق أندرويد', 'لم يُنقل شيء من مكانه.'); throw new CancellationError(); };"),
        ("تنقل المحرّرَ إلى نافذةٍ لا تظهر [T982]", "const open = mainWindow.open; mainWindow.open = (url, target, features) => { if (opensDetachedWindow(url?.toString(), features)) { refuseWindow?.(); }"),
        ("تُخرج الطرفيّةَ من اللوحة قبل أن تُرفض نافذتُها [T982]", "TerminalService.prototype.moveIntoNewEditor = function (source) { refuseWindow?.(); return moveIntoNewEditor.call(this, source); };"),
        ("تُنشئ طرفيّةً لا تظهر قبل أن تُرفض نافذتُها [T982]", "?.viewColumn === AUX_WINDOW_GROUP) { refuseWindow?.(); } return createTerminal.call(this, options); };"),
        ("لا تفتح رابطًا ولا مجلّدًا [T982]", "} return open.call(mainWindow, url, target, features); }; }; if (shell.app) { oneWindow(); } else { this._register(Event.once(shell.onDidConnect)(oneWindow)); }"),
        ("لا توصل الحافظةَ إلى من سأل عنها", "else if (m?.type === 'clipboard') { this.pastes.get(m.id)?.(m.text); this.pastes.delete(m.id); }"),
        ("تفتح لوحةَ المفاتيح بعد ضغطٍ مطوّلٍ أُجيب", "held(): void { this.touch = undefined; }"),
        ("تفتح لوحةَ المفاتيح لمن أغلق لوحَ التلميح ليقرأ [T700]", "read(): void { this.intent.elsewhere(); }"),
        ("لا تفتح لوحةَ المفاتيح لمن لمس «اكتب للبرنامج»", "type(): void { this.intent.typing = true; this.allowKeyboard(getActiveElement()); }"),
        ("لا تأخذ من التطبيق حالَ لوحة المفاتيح", "else if (m) { this.setKeyboard(m.keyboard);"),
        ("لا تنقل خطَّ النظام إلى وضع الهاتف", "this._onDidChangeFontScale.fire(m.fontScale);"),
        ("لا تنقل حالَ لوحة المفاتيح إلى المنضدة", "this._onDidChangeKeyboard.fire(open);"),
        ("لا تسمع تغيّرَ لوحة المفاتيح", "this._register(shell.onDidChangeKeyboard(open => this.setKeyboard(open))); this.setKeyboard(shell.keyboard);"),
        ("لا تغلق بالرجوع لوحةَ الأوامر", "shell.back.add(BackRank.QuickInput, () => quickInputService.cancel())"),
        ("لا تغلق بالرجوع القائمة، أو تغلقها كلَّها من صفحةٍ فرعيّة", "shell.back.add(BackRank.Menu, () => phoneMenuBack() || contextViewService.hideContextView(true))"),
        ("لا تلغي بالرجوع نافذةَ السؤال", "shell.back.add(BackRank.Dialog, () => this.pressEscape())"),
        ("لا يتبع الرجوعُ ما بقي من الأسئلة", "const asking = () => dialog.set(model.dialogs.length > 0);"),
        ("لا يتبع الرجوعُ فتحَ نافذة السؤال", "model.onWillShowDialog(asking)"),
        ("لا يتبع الرجوعُ إغلاقَ نافذة السؤال", "model.onDidShowDialog(asking)"),
        ("تنسى سؤالًا فُتح قبلها", "onDidShowDialog(asking)); asking();"),
        ("تضغط مفتاحَ الهروب ناقصًا، والنافذةُ لا تُلغى إلّا برفعه", "for (const type of [EventType.KEY_DOWN, EventType.KEY_UP]) {"),
        ("تضغط مفتاحًا لا تعرفه النافذة", "key: 'Escape', code: 'Escape', keyCode: 27, bubbles: true"),
        ("تبدأ بغير خطّ النظام المحفوظ", "this.fontScale = Number(mainWindow.localStorage.getItem(FONT_SCALE_KEY)) || 1;"),
        ("لا تقيس في المتصفّح حين تقصر النافذة", "addDisposableListener(mainWindow.visualViewport ?? mainWindow, EventType.RESIZE, measure)"),
        ("تترك المؤشّرَ في حقلٍ أُغلقت لوحتُه", "{ active.blur(); }"),
        ("تقبل المنفذَ من أيّ إطار", "if (e.data !== SHELL_HELLO || e.source !== null || e.origin !== '' || !e.ports[0]) { return; }"),
        ("لا تجيب التطبيقَ حين تسمعه", "this.port.onmessage = m => this.receive(m.data); this.send({ type: 'ready' });"),
        ("لا تخبره بما فُتح قبله", "this.send({ type: 'ready' }); this.send({ type: 'back', any: this.back.any });"),
        ("تنسى محرّرًا سبق التطبيقَ إلى المؤشّر", "any: this.back.any }); this.allowKeyboard(getActiveElement());"),
        ("تقيس بالظنّ والتطبيقُ يخبرها", "if (this.port) { return; } const viewport"),
        ("لا تعدّ التكبيرَ بإصبعين", "viewport.height * viewport.scale"),
        ("تغلق لوحةَ الأوامر حين تُغلق لوحةُ المفاتيح", "!active.closest('.quick-input-widget')"),
        ("تُخرج المؤشّرَ في المتصفّح بالظنّ، أو من المحرّر فلا يعمل فيه «نسخ»", "if (!open && !text && this.port && "),
        ("تفتح لوحةَ المفاتيح بعد كلّ أمر", "e => { this.allowKeyboard(e.target); measure(); }"),
        ("تمنع لوحةَ المفاتيح في المتصفّح بالظنّ، أو لا تمنعها", "if (this.port && isHTMLElement(target) && target.matches(TEXT_INPUT)) { target.inputMode = this.intent.typing ? '' : 'none'; }"),
        ("تعدّ لمسَ ما فوق المحرّر كتابة", "EventType.POINTER_DOWN, e => { const target = isHTMLElement(e.target) ? e.target : undefined; this.touch = target?.closest(TEXT_AREA) ? e : undefined; if"),
        ("تنسى من كان يكتب إن لمس القائمة", "if (!this.touch && !this.keyboard && !target?.closest(MENU)) {"),
        ("تفتحها لملفٍّ اختير بعد لمسِ ما لا يُكتب فيه", "!target?.closest(MENU)) { this.intent.elsewhere(); } }, true)"),
        ("لا تعرف القائمة", "const MENU = '.context-view, .shadow-root-host';"),
        ("لا تأذن قبل أن يصل المؤشّر", "this.allowKeyboard(getActiveElement()); } this.touch = undefined; }, true)"),
        ("تعدّ فتحَ القائمة كتابة", "EventType.CONTEXT_MENU, () => { this.touch = undefined; }, true)"),
        ("تمنع لوحةَ المفاتيح بعد إغلاقها ولا تأذن بعد فتحها", "'menu' : 'other'); this.allowKeyboard(active);"),
        ("لا تعيد من فتح قائمةً إلى الكتابة", "text ? 'text' : active?.closest(MENU) ? 'menu'"),
        ("لا تتذكّر خطَّ النظام فيقفز عند كلّ فتح", "mainWindow.localStorage.setItem(FONT_SCALE_KEY, String(m.fontScale));"),
        ("لا يتبع الرجوعُ فتحَ لوحة الأوامر", "quickInputService.onShow(() => quickInput.set(true))"),
        ("لا يتبع الرجوعُ إغلاقَ لوحة الأوامر", "quickInputService.onHide(() => quickInput.set(false))"),
        ("لا يتبع الرجوعُ فتحَ القائمة", "contextMenuService.onDidShowContextMenu(() => menu.set(true))"),
        ("لا يتبع الرجوعُ إغلاقَ القائمة", "contextMenuService.onDidHideContextMenu(() => menu.set(false))"),
        ("تضيع المؤشّرَ إن لُمس ما حول القائمة", "const target = e.composedPath()[0]; if (isHTMLElement(target) && target.classList.contains('context-view-block')) { e.preventDefault(); contextViewService.hideContextView(true); } }, true)"),
        ("لا تضع الصنف", "this.layoutService.mainContainer.classList.toggle(KEYBOARD_CLASS, open);"),
        ("لا تضع مفتاحَ السياق", "this.context.set(open);"),
        ("لا تُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabPhoneShell.ID, MihrabPhoneShell, WorkbenchPhase.BlockRestore);"),
        ("لا تعرف أهي في التطبيق، فيسكت «لصق» والحافظةُ فارغة", "get app(): boolean { return !!this.port; }"),
        ("تترك «لصق» ينتظر جوابَ منفذٍ أُغلق", "this.pastes.forEach(answer => answer('')); this.pastes.clear(); this.port?.close();"),
    ):
        assert needle in flat, f"قناةُ التطبيق {what}"
    mode = re.sub(r"\s+", " ", _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneMode.ts")))
    assert "const fonts = () => { this.scaleText(); this.defaults.setFontScale(shell.fontScale, zoomScale(EditorZoom.getZoomLevel())); }; fonts(); this._register(shell.onDidChangeFontScale(fonts));" in mode, (
        "وضعُ الهاتف لا يتبع خطَّ النظام")
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    l2 = re.search(r"^_SHELL_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
