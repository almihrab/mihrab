# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneMode.ts` [PHN-01 · T391]: وصلُ وضع الهاتف بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
والقرارُ والافتراضاتُ في ‏mihrabPhone.ts، يشغّلهما `tests/apply/phone_mode.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneMode_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("وضعُ الهاتف: يقيس الشاشةَ لا النافذة، ويعيد القياسَ مع كلّ تخطيط، ولا يسجّل شيئًا على الحاسوب، واسمُه ما يبحث عنه L2 [T391]؛ "
       "والشريطُ واللوحةُ موصولان بعد القياس، ولا مستمعَ خارج ‏wirePhonePanels [T364]",
       subject="patches/core/mihrabPhoneMode.ts", reads=["tests/bundle/check_injected.py"])
def _phone_mode_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneMode.ts"))
    code = re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S))
    flat = re.sub(r"\s+", " ", code)
    # ‏T689: الافتراضاتُ تُسجَّل عند الاستيراد قبل المنضدة؛ ولو سُجّلت في المساهمة لبلغ تغييرُ شريط النشاط تخطيطًا بلا شبكة.
    head = ("const phoneDefaultsEntry = new PhoneDefaults(Registry.as<IConfigurationRegistry>(Extensions.Configuration)); "
            "phoneDefaultsEntry.set(isPhone(isMobile, mainWindow.screen)); export class MihrabPhoneMode ")
    assert head in flat and flat.count("new PhoneDefaults(") == 1 and "this.defaults = phoneDefaultsEntry;" in flat, (
        "افتراضاتُ الهاتف لا تُسجَّل عند الاستيراد، أو تُنشأ في المساهمة: يرمي التخطيطُ «setViewVisible» قبل شبكته [T689]")
    calls = re.findall(r"isPhone\(([^()]*)\)", flat)
    assert calls == ["isMobile, mainWindow.screen"] * 3, f"القياسُ ليس من الشاشة في المواضع الثلاثة: {calls}"
    for what, needle in (
        ("لا يتبع التخطيط", "layoutService.onDidLayoutMainContainer(() => this.set(isPhone("),
        ("لا يبقى آخرَ السجلّ بعد تسجيل إضافة", "if (e.defaultsOverrides) { this.defaults.keepLast(); }"),
        ("يسجّل مستمعين على الحاسوب", "if (!isMobile) { return; } this._register("),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabPhoneMode.ID, MihrabPhoneMode, WorkbenchPhase.BlockStartup);"),
        ("مفتاحُه صحيحٌ قبل القياس", "new RawContextKey<boolean>(PHONE_CONTEXT, false, true)"),
        ("لا يضع الصنف", "this.layoutService.mainContainer.classList.toggle(PHONE_CLASS, phone);"),
        ("لا يضع مفتاحَ السياق", "this.context.set(phone);"),
        ("لا يضع الافتراضات", "this.defaults.set(phone);"),
        ("ينسى حجمَ الشيفرة بعد إعادة الفتح [T407]", "EditorZoom.setZoomLevel(storedZoom(mainWindow.localStorage.getItem(ZOOM_KEY)));"),
        ("لا يحفظ ما كُبِّر بإصبعين، أو لا تتبعه الطرفيّة [T407]", "new RunOnceScheduler(() => { mainWindow.localStorage.setItem(ZOOM_KEY, String(EditorZoom.getZoomLevel())); fonts(); }, 200)"),
        ("لا يعرف أنّ الحجمَ تغيّر [T407]", "this._register(EditorZoom.onDidChangeZoomLevel(() => zoomed.schedule()));"),
    ):
        assert needle in flat, f"وضعُ الهاتف {what}"
    # ‏T364: شاشةٌ واحدةٌ في كلّ مرّة. سلوكُ الوصل في ‏wirePhonePanels يشغّله phone_mode.test.mjs؛ وهنا ما يعطيه إيّاه:
    # أجزاءُ المنبع، وسؤالُ الهاتف ساعةَ الحدث، والتأجيلُ إلى آخر المهمّة، وأنّه بعد مستمع القياس ولا مستمعَ غيرَهما.
    for what, needle in (
        ("لا يعرف الهاتفَ وقتَ الحدث", "this.phone = phone;"),
        ("لا يصل الشريطَ واللوحة", "this._register(wirePhonePanels<Parts.SIDEBAR_PART | Parts.PANEL_PART, EditorInput>({ layout: layoutService, editors: editorService, "
                                  "parts: { sidebar: Parts.SIDEBAR_PART, panel: Parts.PANEL_PART }, userCloseContext: EditorCloseContext.UNKNOWN, isPhone: () => this.phone, "
                                  "isActive: editor => editorService.activeEditor?.matches(editor) === true, defer: run => mainWindow.setTimeout(run, 0), }));"),
        ("لا يعيد التخطيطَ حين يغادر الهاتف", "const left = this.phone && !phone;"),
    ):
        assert needle in flat, f"وضعُ الهاتف {what} [T364]"
    leave = re.search(r"if \(left\) \{ (.*?)this\.relayout\.schedule\(\); \}", flat)
    assert leave and "new RunOnceScheduler(() => this.layoutService.layout(), 0)" in flat, (
        "وضعُ الهاتف لا يعيد التخطيطَ حين يغادر الهاتف: قد يبقى المحرّرُ بعرضٍ قرب الصفر [T364]")
    # اللوحةُ مكبَّرةٌ بافتراض الهاتف (‏opensMaximized) تبقى بعده: قِيس المحرّرُ مخفيًّا على 720×840 (مِجَسُّ الهاتف، ‏fold وlate).
    assert leave.group(1) == "if (this.layoutService.isPanelMaximized()) { this.layoutService.toggleMaximizedPanel(); } ", (
        "وضعُ الهاتف لا يعيد اللوحةَ المكبَّرة إلى حجمها حين يغادر الهاتف: يبقى المحرّرُ مخفيًّا على الشاشة الواسعة [T364]")
    listens = re.findall(r"\b(?:layoutService|editorService)\.on\w+", flat)
    assert listens == ["layoutService.onDidLayoutMainContainer"], (
        f"مستمعٌ في الوصل خارج ‏wirePhonePanels، لا يختبره phone_mode.test.mjs: {listens} [T364]")
    # المستمعون يُنادَون بترتيب تسجيلهم: فالقياسُ قبل الوصل.
    assert flat.index("onDidLayoutMainContainer(() => this.set(isPhone(") < flat.index("wirePhonePanels<"), (
        "الملءُ يسبق القياس: يُملأ الشريطُ والمحرّرُ لم يعرف الهاتفَ بعد [T364]")
    assert "this.set(false)" not in flat and "dispose()" not in flat, "وضعُ الهاتف يُنزَع عند التخلّص: تقفز الصفحةُ قبل كلّ إعادة تحميل"
    # ‏T410: نصُّ الواجهة يتبع خطَّ النظام. النسبةُ في ‏mihrabPhone.ts؛ وهنا متى تُطبَّق وعلى ماذا.
    for what, needle in (
        ("تعيد الأجزاءُ قراءةَ حجمها قبل أن يتغيّر", "const fonts = () => { this.scaleText(); this.defaults.setFontScale("),
        ("لا يقيس النصَّ حين يعرف الهاتف، أو بعد أن غيّر الافتراضات", "this.context.set(phone); this.scaleText(); this.defaults.set(phone);"),
        ("ينسى خطَّ النظام إن كتب المستخدمُ حجمًا ثمّ حذفه", "if (e.affectsConfiguration(TEXT_SIZE)) { this.scaleText(); }"),
        ("يكبّر نصَّ الحاسوب والشاشة الواسعة", "scale = this.phone ? textScale(this.shell.fontScale) : 1;"),
        ("يغلب ما كتبه المستخدم", "const size = getFontSize(this.configurationService, TEXT_SIZE, TEXT_SIZE_DEFAULT * scale), lost = FONT.defaultSize !== size; updateDefaultSize(size); mainContainer.style.setProperty(TEXT_SIZE_VARIABLE, `${size}px`);"),
        ("لا يعطي النسبةَ لأوراقنا", "mainContainer.style.setProperty(TEXT_SCALE_VARIABLE, String(scale));"),
        ("لا يُخفي أسماءَ التنقّل المقصوصة، أو يُخفيها على شاشةٍ واسعة", "mainContainer.classList.toggle(LARGE_TEXT_CLASS, this.phone && isLargeText(this.shell.fontScale));"),
        ("يُبقي الأجزاءَ على الحجم الذي أعاده المنبعُ في الإقلاع", "if (lost) { this.defaults.announce(); }"),
    ):
        assert needle in flat, f"وضعُ الهاتف {what} [T410]"
    ident = re.search(r"static readonly ID = '([^']+)'", code).group(1)
    l2 = re.search(r"^_PHONE_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"


@check("وضعُ الهاتف: زرُّ الرجوع يغلق الشريطَ واللوحةَ برتبتيهما، ويسأل عن الهاتف ساعةَ الحدث، بعد القياس [T400]",
       subject="patches/core/mihrabPhoneMode.ts", reads=[])
def _phone_back_wiring():
    # سلوكُ ‏wirePhoneBack يشغّله phone_mode.test.mjs مع ‏BackActions الحقيقيّ؛ وهنا ما يعطيه إيّاه الوصل.
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneMode.ts"))
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    wiring = ("this._register(wirePhoneBack<Parts.SIDEBAR_PART | Parts.PANEL_PART>({ layout: layoutService, back: shell.back, "
              "parts: { sidebar: Parts.SIDEBAR_PART, panel: Parts.PANEL_PART }, ranks: { sidebar: BackRank.Sidebar, panel: BackRank.Panel }, "
              "isPhone: () => this.phone, }));")
    assert wiring in flat, ("وصلُ زرّ الرجوع في mihrabPhoneMode.ts غيرُ ما يُنتظر (الجزآن ورتبتاهما، وسؤالُ الهاتف ساعةَ الحدث): "
                            "فيخرج الرجوعُ من التطبيق والشريطُ مفتوح، أو يغلقه على شاشةٍ واسعة [T400]")
    assert flat.index("onDidLayoutMainContainer(() => this.set(isPhone(") < flat.index("wirePhoneBack<"), (
        "الرجوعُ يسأل أهاتفٌ هو قبل أن يُقاس، فيأخذ جوابَ التخطيط السابق: يبقى يغلق الشريطَ على شاشةٍ صارت واسعة [T400]")



@check("وضعُ الهاتف: يستورد ورقتَه، ويُسلم صفَّ الإشعار إلى ‏PhoneNotificationRow بخدمة المنبع وحدَه، مع كلّ قياس [T401]",
       subject="patches/core/mihrabPhoneMode.ts", reads=[])
def _phone_sheet_and_notification_row():
    # سلوكُ ‏PhoneNotificationRow يشغّله phone_mode.test.mjs؛ وهنا ما يعطيه إيّاه الوصل.
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneMode.ts")), flags=re.S)))
    assert "import './media/mihrabPhone.css';" in flat, "ورقةُ الهاتف لا تُستورد: بنودُ القوائم 24 بالاختصارات وزرُّ «تراجع» 24 [T401]"
    assert ("private readonly notificationRow = this._register(new PhoneNotificationRow(setNotificationRowHeight, "
            "onDidChangeNotificationRowHeight, () => FONT.sidebarSize42));") in flat, (
        "صفُّ الإشعار لا يُوصَل بضابط المنبع وحدثه: تعيده الواجهةُ الحديثة 34 فيُقصّ «تراجع»، أو لا يعود إليها بعد الهاتف [T401]")
    assert "this.notificationRow.set(phone);" in flat and flat.count("setNotificationRowHeight") == 2, (
        "صفُّ الإشعار يُضبط في غير ‏PhoneNotificationRow، أو لا يتبع القياس [T401]")


@check("وضعُ الهاتف: صنفُ صفوف الهاتف على الحاوية من جواب الإقلاع، على المحمول وحدَه [T401]",
       subject="patches/core/mihrabPhoneMode.ts", reads=[])
def _phone_rows_class():
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneMode.ts")), flags=re.S)))
    toggle = "layoutService.mainContainer.classList.toggle(PHONE_ROWS_CLASS, phoneAtStartup());"
    assert toggle in flat, "صفوفُ المستكشف 44 ولا صنفَ يرسمها 44: البندُ 22 في صفٍّ 44، أو الصنفُ يتبع القياسَ لا الإقلاع [T401]"
    assert flat.index("if (!isMobile) { return; }") < flat.index(toggle), "صنفُ صفوف الهاتف يُوضع قبل ‏`if (!isMobile) return` [T401]"
