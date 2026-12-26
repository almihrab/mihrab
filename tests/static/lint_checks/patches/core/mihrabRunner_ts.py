# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabRunner.ts` [PHN-01 · T365]: وصلُ البرنامج بالطرفيّة وإيقافُه، بقراءة نصّه: لا متصفّحَ في L0.
وقياسُه الحيُّ في `tests/android/smoke.mjs`: برنامجٌ يهمل ‏Ctrl+C يُشغَّل ثمّ يُوقَف، ولا يبقى منه شيء.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabRunner_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("المشغّل: البرنامجُ وحدَه في طرفيّته ورمزُ خروجه كما هو، ويُنهى بما ولّد بعد ثانيتين أو بلمسةٍ ثانية، ولا يبقى بعد إعادة تحميل الصفحة [T365]",
       subject="patches/core/mihrabRunner.ts")
def _runner_wiring():
    flat = re.sub(r"\s+", " ", re.sub(r"(?<![:\\])//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabRunner.ts")), flags=re.S)))
    for what, needle in (
        ("يُدخل اسمَ الملفّ في نصّ أمر", "executable: 'bash', args: ['-c', START, command.executable, ...command.args], cwd: command.cwd,"),
        ("يقول «نجح» عمّا قتله النظام، أو يضيع رمزُه بـCtrl+C", """const START = 'command -v -- "$0" > /dev/null || exit 127; trap : INT; exec 3>&2 2> /dev/null; "$0" "$@" 2>&3 3>&-; exit $?', NOT_HERE = 127;"""),
        ("يعدّ برنامجًا ليس في هذه النسخة خطأً في الملفّ", "} else if (exit === NOT_HERE && !this.raw) { this.notStarted = this.command.executable; }"),
        ("تُغلق طرفيّتُه قبل أن يُقرأ ناتجُها", "waitOnExit: true, env: { [MARK]: mark },"),
        ("يظهر بين طرفيّات صاحبه، أو يُستعاد بعد إعادة التحميل", "{ ...config, hideFromUser: true, isTransient: true, ignoreShellIntegration: true }"),
        ("يظهر حيث لا خادم", "return this.terminalService.isProcessSupportRegistered;"),
        ("لا يطلب من البرنامج أن يقف قبل أن ينهيه", "this.state = 'stopping'; this.instance.sendText('\\x03', false); this.killing.value = disposableTimeout(() => this.kill(), STOP_AFTER);"),
        ("يمهله أكثرَ من ثانيتين أو أقلّ", "const STOP_AFTER = 2000;"),
        ("لا يأخذ ما يُكتب له", "type(): void { this.instance.focus(true); }"),
        ("يخفت سطرُ أمره فلا يُقرأ", "initialText: `\\x1b[90m$ ${commandLine(command)}\\x1b[39m`"),
        ("يترك ما وُلد والبحثُ جارٍ", "for i in 1 2 3; do f=; for e in"),
        ("يعيد البحثَ ولم يجد شيئًا، أو لا يعيده وقد وجد", "&& f=1; done; [ \"$f\" ] || break; done; true"),
        ("لا تنهيه لمسةٌ ثانية", "} else if (this.state === 'stopping') { this.kill(); }"),
        ("ينهي رقمًا صار لغيره", "if (!isRunning(this.state)) { return; } this.killing.clear();"),
        ("يترك ما ولّده البرنامجُ يعمل بعد أن وقف", "if (stopped) { this.kill(); }"),
        ("يترك البرنامجَ يعمل حين يُشغَّل غيرُه", "override dispose(): void { if (isRunning(this.state)) { this.kill(); } this.instance.dispose();"),
        ("لا ينهي مجموعةَ البرنامج", "`kill -KILL -- -${pid} 2>/dev/null; `"),
        ("يترك ما خرج من مجموعته", "grep -qs '${MARK}=${mark}' \"$e\" && kill -KILL"),
        ("لا يحفظ علامةَ البرنامج قبل أن يبدأ", "mainWindow.localStorage.setItem(MARK, mark); const instance = await this.create({"),
        ("تُنسى علامتُه بنهاية برنامجٍ قبله", "if (mainWindow.localStorage.getItem(MARK) === mark) { mainWindow.localStorage.removeItem(MARK); }"),
        ("ينسى البرنامجَ والصفحةُ تُغلق وهو يعمل، أو يذكره بعد أن انتهى", "if (exit !== undefined) { this.forget(); } const xterm"),
        ("لا ينهي برنامجَ الصفحة السابقة", "if (mark) { mainWindow.localStorage.removeItem(MARK); this.killAll(mark, undefined); }"),
        ("يقول المنبعُ «انتهت العمليّة» تحت الناتج", "xterm.write = () => { }; mainWindow.setTimeout(() => { xterm.write = write; }, 0);"),
        ("يغلقه أوّلُ مفتاحٍ بعد أن ينتهي", "xterm.textarea.disabled = true;"),
        ("لا يقيس الحرفَ إن لم تُفتح لوحةُ الطرفيّة", "this.configurationService.setPanelContainer(host); this.instance.attachToElement(host);"),
        ("يعدّ ما لم يبدأ برنامجًا انتهى", "if (typeof exit === 'object') { this.notStarted = exit.message; }"),
        ("يقول مع كلّ سطرٍ إنّ حاله تغيّرت", "this.raw = keepOutput(this.raw, data); this._onDidWrite.fire(); }));"),
    ):
        assert needle in flat, f"المشغّل {what}"
