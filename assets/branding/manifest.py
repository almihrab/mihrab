# -*- coding: utf-8 -*-
"""مانيفست أصول هويّة محراب — من أين يُؤخذ كلُّ أصل، وأين يُجهَّز ويُحقَن في شجرة البناء.

ليس من الطبقة الثالثة: أصولٌ تُنسَخ لا شيفرةٌ تُرقَّع، فمكانُه بجانب الأصول التي يصفها.
يقرؤه L0، و`tests/bundle/check_injected.py` (‏L2)، و`tests/brand/check_icons.py`، و`build/dev_sync.py`.
ويحمّله كلُّ قارئٍ عبر `build/lib/manifests.py`، لا بـ`import manifest`: فالاسمُ مكرَّر — في `patches/`
مانيفست الرُّقَع، وفي `tests/static/lint_checks/` وحدةُ فحصٍ بالاسم نفسه.
"""

# أيقوناتُ أنواع الملفّات التي نشحنها بأيقونات محراب: ما في ‎resources/win32/*.ico‎ (قائمةُ التحزيم الصريحة في
# gulpfile.vscode.ts، ويقرنها code.iss بامتداداتها) وما في ‎resources/darwin/*.icns‎ (يقرنها electron.ts في
# Info.plist) — **بعد** build/patch_filetype_icons.py: يوجّه إلى أيقونتها كلَّ لغةٍ كان المنبعُ يرسمها بـdefault
# (Rust وLua…)، ويضمّ أيقوناتِ ويندوز الجديدة إلى قائمة التحزيم. ‏bat وipynb وswift على macOS وحدها (لا اقترانَ لها
# في سجلّ ويندوز). يطابقها L0 بلقطة المنبع مُرقَّعةً بالمرقِّع نفسِه.
BRANDING_FILETYPES_WIN = (
    "bower", "c", "clojure", "cmake", "coffee", "config", "cpp", "csharp", "css", "csv", "dart", "default",
    "diff", "docker", "dot", "fsharp", "go", "groovy", "handlebars", "html", "jade", "java", "javascript", "json",
    "less", "log", "lua", "makefile", "markdown", "objc", "ocaml", "perl", "php", "powershell", "python", "r",
    "react", "rst", "ruby", "rust", "sass", "shell", "sql", "svg", "tex", "toml", "txt", "typescript",
    "vb", "vue", "xml", "yaml",
)
BRANDING_FILETYPES_MAC = (
    "bat", "bower", "c", "clojure", "cmake", "coffee", "config", "cpp", "csharp", "css", "csv", "dart",
    "default", "diff", "docker", "dot", "fsharp", "go", "groovy", "handlebars", "html", "ipynb", "jade", "java",
    "javascript", "json", "less", "log", "lua", "makefile", "markdown", "objc", "ocaml", "perl", "php", "powershell",
    "python", "r", "react", "rst", "ruby", "rust", "sass", "shell", "sql", "svg", "swift", "tex",
    "toml", "txt", "typescript", "vb", "vue", "xml", "yaml",
)

# أصول الهوية البصريّة: يجهّزها build.sh في .mihrab-branding ويحقنها patch_bundle_extensions
# فوق resources/win32/ (electron.ts:winIcon='resources/win32/code.ico' ⇒ أيقونة الـexe؛
# code.iss:SetupIconFile ⇒ المُثبِّت؛ code_*x*.png ⇒ بلاطات ابدأ؛ و<نوع>.ico ومنها default.ico ⇒ أيقوناتُ
# الملفّات المقترنة في المستكشف، من filetypes/ في آخر الجدول). تُفحَص في L0 (وجود) وL2 (تطابق بايتيّ مع الحزمة).
# قائمة أزواج (مصدر، هدف في resources/win32/) — الأصل الواحد قد يُنسَخ لهدفين.
BRANDING_ASSETS = [
    ("assets/branding/windows/mihrab.ico", "code.ico"),
    # نافذةُ الوكلاء (Agents): أيقونةُ شريط المهامّ وقائمةُ القفز (‏windowImpl.ts ⇐ resources/win32/sessions.ico،
    # ويشحنها gulpfile.vscode.ts في قائمته الصريحة). الشعارُ نفسُه عمدًا، كأيقونة المحرّر.
    ("assets/branding/windows/mihrab.ico", "sessions.ico"),
    ("assets/branding/windows/mihrab_150x150.png", "code_150x150.png"),
    ("assets/branding/windows/mihrab_70x70.png", "code_70x70.png"),
] + [
    # أيقوناتُ أنواع الملفّات (‏default.ico ورقةُ مستندٍ بقوس محراب بلا شريطِ نوع: كانت شعارَ التطبيق، فبدا كلُّ ملفٍّ مقترنٍ
    # بلا أيقونةٍ خاصّة نسخةً من المحرّر نفسه).
    (f"assets/branding/filetypes/{t}.ico", f"{t}.ico") for t in BRANDING_FILETYPES_WIN
]

# صورُ معالج التثبيت Inno بأسمائها في code.iss (‏WizardImageFile/WizardSmallImageFile): كبيرةٌ وصغيرة بسبعة
# مقاييس DPI. تشتقّ منها BRANDING_WIN32_TREE وBRANDING_STAGE وBRANDING_INJECT.
BRANDING_INNO = [f"inno-{k}-{s}" for k in ("big", "small") for s in (100, 125, 150, 175, 200, 225, 250)]

# أصولٌ في resources/win32 **لا تُشحن داخل التطبيق** (فلا يقيسها L2 في ‎app/resources/win32‎): صورُ معالج
# التثبيت يقرؤها code.iss من شجرة vscode وقتَ التغليف، والبلاطةُ يعيد gulpfile.vscode.ts تسميتَها
# ‏`<nameShort>.VisualElementsManifest.xml` في جذر الحزمة. (مصدر، هدف في resources/win32/) — يقيسها L2 في
# الشجرة بعد الحقن، والبلاطةَ في الحزمة. ومجموعُها مع BRANDING_ASSETS = كلُّ ما يحقنه الحقنُ في resources/win32.
BRANDING_WIN32_TREE = [
    (f"assets/branding/windows/installer/{n}.bmp", f"{n}.bmp") for n in BRANDING_INNO
] + [
    ("assets/branding/windows/VisualElementsManifest.xml", "VisualElementsManifest.xml"),
]

# أصول SVG لهوية الأسطح غير resources/win32/ (شعار رأس التطبيق + خلفية المحرّر الفارغ).
# (مصدر, مسار الوجهة المنبعيّ داخل src/) — تُحقَن في كتلة INJECT بـcp -f.
BRANDING_SVG_ASSETS = [
    ("assets/branding/workbench/mihrab-appicon.svg", "src/vs/workbench/browser/media/code-icon.svg"),
    ("assets/branding/workbench/mihrab-letterpress-dark.svg", "src/vs/workbench/browser/parts/editor/media/letterpress-dark.svg"),
    ("assets/branding/workbench/mihrab-letterpress-light.svg", "src/vs/workbench/browser/parts/editor/media/letterpress-light.svg"),
    ("assets/branding/workbench/mihrab-letterpress-hcDark.svg", "src/vs/workbench/browser/parts/editor/media/letterpress-hcDark.svg"),
    ("assets/branding/workbench/mihrab-letterpress-hcLight.svg", "src/vs/workbench/browser/parts/editor/media/letterpress-hcLight.svg"),
]

# أصول مساحة sessions التجريبيّة (شعار حوض الأسماك المطموس + أيقونة Open-in + خلفيّة فارغة + شعارُها)،
# وزرُّ الوكلاء في المحرّر. (مصدر, وجهة داخل src/). vscodeLogoPath.ts مسار مطموس مملوء يُبنَى في
# sessions.desktop.main.js؛ وملفّاتُ ‎browser/media‎ يشحنها البناءُ في ‎out/media/‎ مُصغَّرةً (فيقيسها L2 بألوان القوس).
#   • sessions-logo-{dark,light}.svg: شعارُ الوكلاء في تخطيط الجوّال (‏mobileChatShell.css) وفي بطاقة حالة نافذة
#     الوكلاء (‏sessionsPolicyBlocked.css: التحميل، والحظر بالسياسة، وطلب التحديث). في اسمه يصف «dark» لونَ الشعار
#     لا الأرضيّة.
#   • sessions-icon.svg: زرُّ «افتح في الوكلاء» في شريط عنوان المحرّر (‏openInAgents.css، بعرض 16 بكسل ورماديٌّ في
#     السكون): القوسُ المملوء (بديلُ التطوير لزرّ «افتح في المحرّر»؛ الحزمةُ تعرض هناك code-icon.svg): القوسُ
#     الخطّيّ يكاد يختفي بهذا المقاس، ويكرّر أيقونةَ التطبيق في الشريط نفسه.
BRANDING_SESSIONS_ASSETS = [
    ("assets/branding/sessions/mihrab-sessions-icon.svg", "src/vs/sessions/browser/media/vscode-icon.svg"),
    ("assets/branding/sessions/mihrab-vscodeLogoPath.ts", "src/vs/sessions/contrib/aquarium/browser/vscodeLogoPath.ts"),
    ("assets/branding/sessions/mihrab-letterpress-sessions-dark.svg", "src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-dark.svg"),
    ("assets/branding/sessions/mihrab-letterpress-sessions-light.svg", "src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-light.svg"),
    ("assets/branding/sessions/mihrab-sessions-logo-dark.svg", "src/vs/sessions/browser/media/sessions-logo-dark.svg"),
    ("assets/branding/sessions/mihrab-sessions-logo-light.svg", "src/vs/sessions/browser/media/sessions-logo-light.svg"),
    ("assets/branding/sessions/mihrab-sessions-icon.svg", "src/vs/sessions/browser/media/sessions-icon.svg"),
]

# نصوصُ نافذة الوكلاء التي تسمّي «VS Code» تعني نافذةَ المحرّر [BR-09]. تطبيعُ الاسم وحده يُخرج «فتح محراب» من داخل
# محراب نفسِه، و«Return to محراب Editor» بالإنجليزيّة لأنّها بلا ترجمة؛ فتُقال «المحرّر» بالمصدر كبقيّة أوامر
# الواجهة. ‏(وحدةٌ كما في ‎nls.keys.json‎، مفتاح، الإنجليزيّةُ في المنبع، العربيّةُ المخبوزة). العربيّةُ في
# ‏build/mihrab_ar_supplement.json، إلّا `openInVSCode` ففي حزمة اللغة (والمفتاحُ يفوز على النصّ في الخَبز).
# والملفُّ التكميليّ عامٌّ بالنصّ لا بالوحدة: «Open in VS Code» وأخواتُه تُترجَم «المحرّر» في كلّ وحدةٍ بلا ترجمة.
# قِيس على بناءٍ حقيقيّ: لا يحملها اليومَ إلّا وحداتُ الوكلاء والصوت (تغيّرت 9 نصوصٍ من 28021).
# يقرؤه L0 (يشغّل الخَبزَ نفسَه على شجرةٍ صغيرة، ويقابل المنبع) وL2 (‏nls.messages.json المشحون: صفوفُ ‎vs/sessions‎
# كلُّها مطلوبة، وصفّا ‎agentsVoice‎ يُقاسان إن شُحنت وحدتاهما، فمكوّناتُ الصوت ليست في الحزمة المكتبيّة اليوم).
_EDITOR = ("العودة إلى المحرّر", "فتح في نافذة المحرّر", "فتح في المحرّر", "فتح المحرّر", "فتح نافذة المحرّر")
BRANDING_AGENTS_EDITOR_TEXTS = [
    ("vs/sessions/browser/sessionsSignInDialog", "sessions.returnToVSCodeEditor", "Return to VS Code Editor", _EDITOR[0]),
    ("vs/sessions/browser/widget/openInVSCodeWidget", "openInVSCodeHover", "Open in VS Code Editor Window", _EDITOR[1]),
    ("vs/sessions/contrib/applyCommitsToParentRepo/browser/applyChangesToParentRepo", "openInVSCode", "Open in VS Code",
     _EDITOR[2]),
    ("vs/sessions/contrib/policyBlocked/browser/sessionsPolicyBlocked", "policyBlocked.openVSCode", "Open VS Code", _EDITOR[3]),
    ("vs/sessions/contrib/policyBlocked/browser/sessionsPolicyBlocked", "managedSettingsRefresh.openVSCode", "Open VS Code",
     _EDITOR[3]),
    # المفتاحُ نفسُه بنصٍّ آخر في وحدةٍ لا تعرفها الحزمة: يأخذ ترجمتَها بارتداد المفتاح (وكان «فتح في محراب»).
    ("vs/sessions/electron-browser/actions/vscodeActions", "openInVSCode", "Open in Editor", _EDITOR[2]),
    ("vs/sessions/electron-browser/actions/vscodeActions", "openVSCodeWindow", "Open VS Code Window", _EDITOR[4]),
    ("vs/sessions/electron-browser/actions/vscodeActions", "returnToVSCodeEditor", "Return to VS Code Editor", _EDITOR[0]),
    ("vs/sessions/electron-browser/actions/vscodeActions", "shouldShowReturnToVSCodeEditor",
     "Check Whether to Show Return to VS Code Editor", "التحقّق من إظهار أمر العودة إلى المحرّر"),
    ("vs/workbench/contrib/agentsVoice/browser/components/confirmationComponent", "agentsVoice.openInVSCode",
     "Open in VS Code", _EDITOR[2]),
    ("vs/workbench/contrib/agentsVoice/browser/components/sessionListComponent", "agentsVoice.openInVSCode",
     "Open in VS Code", _EDITOR[2]),
]

# ونصوصُها الباقية التي تسمّي «VS Code» تعني المنتجَ نفسَه («لا تُحرَّر في VS Code»، «VS Code pet»…)، فتطبيعُ الاسم
# إلى «محراب» صادقٌ فيها. وكانت بلا ترجمة فتُعرض خليطًا («محراب Customizations»)؛ وعربيّتُها في
# build/mihrab_ar_supplement.json بمفتاح النصّ الإنجليزيّ [BR-09]. ‏(وحدة، مفتاح، أوّلُ الإنجليزيّة). يقرؤه L0 وL2:
# كلُّ نصٍّ مشحونٍ من ‎vs/sessions/‎ إنجليزيّتُه تسمّي «VS Code» إمّا في الجدول أعلاه أو هنا، فنصٌّ جديدٌ من المنبع
# يُحمِّر حتّى يُقرَّر: أيعني المحرّرَ أم المنتج. وكلُّ ما هنا يُشحن عربيًّا.
BRANDING_AGENTS_PRODUCT_TEXTS = [
    ("vs/sessions/common/sessionApplication", "application.vscode",
     "VS Code"),
    ("vs/sessions/contrib/accountMenu/browser/chatPetAchievementBadges", "sessionsChatPetBadgeHatSelected",
     "VS Code pet is now wearing {0}"),
    ("vs/sessions/contrib/automations/browser/providerAutomationService", "automationStopUnavailable",
     "This automation run cannot be stopped from VS Code."),
    ("vs/sessions/contrib/chat/browser/chat.contribution", "chat.agentSessions.backgroundType.codicons.detail",
     "Use a theme-aware pattern of built-in VS Code icons."),
    ("vs/sessions/contrib/chat/browser/newChatWidget", "petAction",
     "Pet (/vscode-pet)"),
    ("vs/sessions/contrib/chat/browser/sessionsChatAccessibilityHelp", "sessionsChat.remoteConnections",
     "On desktop, the title bar offers Allow Remote Connections."),
    ("vs/sessions/contrib/chat/browser/sessionsChatAccessibilityHelp", "sessionsChat.sessionCreationFilters",
     "Created In lists the applications that created sessions,"),
    ("vs/sessions/contrib/chat/browser/sessionsChatAccessibilityHelp", "sessionsChat.sessionFilters",
     "The Environment, Created In, and Harness submenus filter"),
    ("vs/sessions/contrib/chat/browser/sessionsChatAccessibilityHelp", "sessionsChat.vscodePet",
     "Use the checked Pet item in the new-session view context"),
    ("vs/sessions/contrib/chat/browser/slashCommands", "slashCommand.vscodePet",
     "Toggle an interactive VS Code pet (Experimental)"),
    ("vs/sessions/contrib/providers/agentHost/browser/agentHostAutomationStore", "agentHostAutomation.customSchedule",
     "This automation uses a schedule that cannot be edited in VS"),
    ("vs/sessions/contrib/providers/agentHost/browser/agentHostAutomationStore", "agentHostAutomation.syncedCustomizationDescription",
     "Customizations synced from VS Code."),
    ("vs/sessions/contrib/providers/agentHost/browser/agentHostAutomationStore", "agentHostAutomation.syncedCustomizations",
     "VS Code Customizations"),
    ("vs/sessions/contrib/providers/copilotChatSessions/browser/cloudAutomationStore", "cloudAutomations.customSchedule",
     "This automation uses triggers that cannot be edited in VS"),
    ("vs/sessions/contrib/providers/copilotChatSessions/browser/cloudAutomationStore", "cloudAutomations.unsupportedEdit",
     "This automation uses triggers that cannot be edited in VS"),
    ("vs/sessions/contrib/providers/remoteAgentHost/browser/remoteAgentHost.contribution", "chat.remoteAgentHosts",
     "A list of WebSocket remote agent host addresses to connect"),
    ("vs/sessions/contrib/providers/remoteAgentHost/electron-browser/devContainerAgentHostConnector.contribution", "devContainerAgentHost.unsupportedHost",
     "This remote Agent Host does not support Dev Container"),
    ("vs/sessions/contrib/sessions/browser/views/automationsAccessibility", "automationsCustomView.help.cloudHistory",
     "Cloud history shows the repository, status, and last"),
    ("vs/sessions/contrib/sessions/browser/views/automationsView", "automationRunStopUnavailable",
     "This automation run cannot be stopped from VS Code."),
]
# عربيّةٌ بلا الملفّ التكميليّ: الأوّلُ الاسمُ وحدَه فيكفيه تطبيعُه، والثاني ترجمته حزمةُ اللغة (وترجمتُها تسقط الجملةَ
# التي تسمّي المنتج).
BRANDING_AGENTS_PRODUCT_NO_SUPPLEMENT = {"application.vscode", "chat.remoteAgentHosts"}
# وأربعةٌ منها مساعداتُ وصولٍ تسمّي أزرارَ النافذة وقوائمَها. وأكثرُ تلك الأسماء إنجليزيٌّ بعدُ، فتُذكر بين «» كما تُعرض
# على الشاشة حرفًا بحرف: من يسمع «أُنشئت في» لا يجد إلّا «Created In». فإن تُرجم اسمٌ منها أو تغيّر احمرّ L0 وL2 حتّى
# يتبعه الشرح. ‏(مفتاحُ الشرح، وحدةُ الاسم، مفتاحُه، إنجليزيّتُه).
BRANDING_AGENTS_HELP_LABELS = [
    ("sessionsChat.remoteConnections", "vs/sessions/contrib/tunnelHost/electron-browser/tunnelHost.contribution", "toggleSharing", "Allow Remote Connections"),
    ("sessionsChat.sessionCreationFilters", "vs/sessions/contrib/sessions/browser/views/sessionsViewActions", "createdIn", "Created In"),
    ("sessionsChat.sessionCreationFilters", "vs/sessions/contrib/sessions/browser/views/sessionsListFilters", "environment.local", "This Computer"),
    ("sessionsChat.sessionCreationFilters", "vs/sessions/contrib/sessions/browser/views/sessionsListFilters", "environment.cloud", "Cloud"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsView", "environment", "Environment"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsViewActions", "createdIn", "Created In"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsViewActions", "harness", "Harness"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsListFilters", "environment.local", "This Computer"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsListFilters", "environment.cloud", "Cloud"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsView", "resetFilters", "Reset Filters"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsView", "showDone", "Show Done"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsView", "showArchived", "Show Archived"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsViewActions", "toggleCompactSessionsView", "Compact View"),
    ("sessionsChat.sessionFilters", "vs/sessions/contrib/sessions/browser/views/sessionsViewActions", "collapseAllGroups", "Collapse All Groups"),
    ("automationsCustomView.help.cloudHistory", "vs/sessions/contrib/sessions/browser/views/automationsView", "openAutomationOnGitHub", "Open on GitHub"),
    ("automationsCustomView.help.cloudHistory", "vs/sessions/contrib/sessions/browser/views/automationsView", "stopAutomationRunSessionAction", "Stop"),
    ("automationsCustomView.help.cloudHistory", "vs/sessions/contrib/sessions/browser/views/automationsView", "refreshAutomations", "Refresh"),
    ("automationsCustomView.help.cloudHistory", "vs/platform/chat/common/sessionArchiveActions", "chatSession.markAsDone", "Mark as Done"),
]

# مؤشّرُ «يعمل…» في المحادثة وإعداداتُه [NLS-02]: نصوصٌ أحدثُ من حزمة اللغة، فكانت تُعرض إنجليزيّةً — وما يذكر علامةَ
# VS Code منها يصير بتطبيع الاسم «the محراب mark» داخل جملةٍ إنجليزيّة (قِيس على بناء 1.143.18298). العربيّةُ في
# build/mihrab_ar_supplement.json (مفتاحُه النصُّ الإنجليزيّ)، وهي **صادقةٌ عن محراب** لا ترجمةٌ حرفيّة: افتراضُ قشرة
# محراب ‎drawMonochromeNoIcon‎ وفي خانته قوسُ محراب ساكنًا (patches/mihrab-identity.css القسم 34)، و«رسم» يرسم شعارَ
# المنبع فيُقال «(VS Code)» — صيغةٌ يصونها تطبيعُ الاسم. ‏(وحدةٌ كما في ‎nls.keys.json‎، مفتاح، أوّلُ الإنجليزيّة).
# يقرؤه L0 (‏_progress_texts_baked: الخَبزُ نفسُه على شجرةٍ صغيرة، ومقابلةُ المنبع إن وُجد) وL2 (‏nls.messages.json
# المشحون). و`BRANDING_PROGRESS_SCOPE` اكتمالٌ لا جدول: كلُّ مفتاحٍ في هذه الوحدات يطابق النمطَ يُشحن عربيًّا، فنصٌّ
# جديدٌ من المنبع يُحمِّر حتّى يُترجَم.
_PP_CFG = "vs/workbench/contrib/chat/browser/chatProgressConfiguration"
_PP_LIST = "vs/workbench/contrib/chat/browser/widget/chatListRenderer"
_PP_PART = "vs/workbench/contrib/chat/browser/widget/chatContentParts/chatProgressContentPart"
_PP_HELP = "vs/workbench/contrib/chat/browser/actions/chatAccessibilityHelp"
BRANDING_PROGRESS_SCOPE = [
    (_PP_CFG, r"chat\.(?:experimental\.persistentProgress|progressAnimation|progressVerbosity)"),
    (_PP_LIST, r"persistentProgress\."),
    (_PP_PART, r"persistentProgress\."),
    (_PP_HELP, r"chat\.persistentProgress"),
]
BRANDING_PROGRESS_TEXTS = [
    (_PP_HELP, "chat.persistentProgress", "The chat.experimental.persistentProgress setting defaults to Draw"),
    (_PP_HELP, "chat.persistentProgressHandoff", "While a response is running, automatically collapsing"),
    (_PP_HELP, "chat.persistentProgressSimplifiedTools", "With Compact persistent progress, a single tool"),
    (_PP_CFG, "chat.experimental.persistentProgress", "Keep a working progress indicator at the bottom"),
    (_PP_CFG, "chat.experimental.persistentProgressVerbosity", "Control tool call details when {0} is enabled."),
    (_PP_CFG, "chat.progressAnimation.draw", "Tie the VS Code mark with fast parabolic ribbon motion"),
    (_PP_CFG, "chat.progressAnimation.drawMonochrome", "Use the Draw animation with the same grayscale"),
    (_PP_CFG, "chat.progressAnimation.drawMonochrome.label", "Draw (Monochrome)"),
    (_PP_CFG, "chat.progressAnimation.drawMonochromeNoIcon", "Keep the same persistent progress text and tool"),
    (_PP_CFG, "chat.progressAnimation.drawMonochromeNoIcon.label", "Draw (Monochrome, No Icon)"),
    (_PP_CFG, "chat.progressAnimation.off", "Keep the original thinking, tool, and working progress"),
    (_PP_CFG, "chat.progressAnimation.off.label", "Off"),
    (_PP_CFG, "chat.progressVerbosity.compact", "Preview tool calls while they run"),
    (_PP_CFG, "chat.progressVerbosity.verbose", "Keep tool calls in expanded, headerless chains"),
    (_PP_CFG, "chat.progressVerbosity.verbose.label", "Verbose"),
    (_PP_PART, "persistentProgress.takingLonger", "This is taking a little longer than usual"),
    (_PP_LIST, "persistentProgress.backgroundCommands", "{0} background commands"),
    (_PP_LIST, "persistentProgress.backgroundCommandsRunning", "{0} background commands running"),
    (_PP_LIST, "persistentProgress.oneBackgroundCommand", "1 background command"),
    (_PP_LIST, "persistentProgress.oneBackgroundCommandRunning", "1 background command running"),
    (_PP_LIST, "persistentProgress.oneSubagent", "1 subagent"),
    (_PP_LIST, "persistentProgress.oneSubagentRunning", "1 subagent running"),
    (_PP_LIST, "persistentProgress.runningBackgroundWork", "{0} and {1} running"),
    (_PP_LIST, "persistentProgress.subagents", "{0} subagents"),
    (_PP_LIST, "persistentProgress.subagentsRunning", "{0} subagents running"),
    (_PP_LIST, "persistentProgress.waitingForResponse", "Waiting for your response"),
    (_PP_LIST, "persistentProgress.waitingForSubagent", "Waiting for 1 subagent"),
    (_PP_LIST, "persistentProgress.waitingForTerminal", "Waiting for terminal output"),
]
# نصوصُ الجدول التي تبلغ وحداتٍ خارج المؤشّر: الملفُّ التكميليّ عامٌّ بالنصّ، فترجمتُها تصل كلَّ وحدةٍ بلا ترجمة.
# قِيس على بناء 1.143.18298: «Off» في ستّ وحداتٍ أخرى (قيمةٌ منطقيّةٌ كاذبة في مضيف الوكلاء، «لا دمجَ أبدًا»)، فتُرجم
# «معطّل» حالةً تصلح لها كلِّها كما في حزمة اللغة. يقرؤه L2: نصٌّ آخرُ يبلغ ما وراء النطاق يُحمِّر حتّى يُقرَّر هنا.
BRANDING_PROGRESS_SHARED = ("Off",)
# اسمُ قيمة الافتراض بالعربيّة كما تعرضها قائمةُ الإعداد، وتذكره الأوصافُ التي تقول «الافتراضُ في محراب».
BRANDING_PROGRESS_DEFAULT_AR = "قوسُ محراب (ساكن)"

# صفحةُ إتمام الدخول التي يفتحها امتدادُ GitHub للمصادقة في المتصفّح (‏authServer.ts يخدم ‎media/‎ كما هي:
# ‏index.html فيها ‎<img src="code-icon.svg">‎، والمتصفّحُ يطلب ‎/favicon.ico‎ لتبويبها من تلقاء نفسه).
# (مصدر, وجهة في شجرة vscode). تُشحن بلا تصغير، فيقيسها L2 بايتيًّا. امتدادُ Microsoft ليس هنا عمدًا:
# صفحتُه قالبٌ مضمَّن في ‎loopbackTemplate.ts‎ يرقّعه ‎build/patch_ms_loopback.py‎ [BR-08]، و‎media/‎ فيه لا يقرؤها شيء.
# شعارُ رأس صفحة الدخول بحساب Microsoft [BR-08] (يقرؤه ‎build/patch_ms_loopback.py‎ وL0 وL2 من هنا): القوسُ
# **المملوء** (أيقونةُ الوكلاء)، لا الخطّيُّ الذي تأخذه صفحةُ GitHub. الصفحةُ ترسمه ‎24px‎ على ‎#2C2C32‎، فخطُّ
# القوس الخطّيّ هناك ‎≈1.2px‎ يهبط بالتنعيم دون ‎3:1‎ (‏WCAG 1.4.11، قِيس ‎2.79:1‎)، والمملوءُ كتلةٌ تُقرأ.
BRANDING_MS_LOOPBACK_LOGO = "assets/branding/sessions/mihrab-sessions-icon.svg"

# لونُ هالة الشعار في صفحة الدخول بحساب GitHub [BR-08] (يقرؤه ‎build/patch_github_auth_halo.py‎ وL0 وL2): تيلُ
# القوس الذي يُرسم به شعارُها (‏mihrab-appicon.svg، أوّلُ صفٍّ أدناه) — فالهالةُ امتدادُ القوس لا لونٌ ثانٍ. زخرفيّة،
# فلا حدَّ تباينٍ لها. يُلزمه L0 بأن يكون لونَ خطِّ ذلك الشعار.
BRANDING_GITHUB_AUTH_HALO = "#1E8A79"

# ألوانُ سمك «الحوض» في نافذة الوكلاء وماؤه [BR-10] (يقرؤها ‎build/patch_aquarium_fish.py‎ و‎patch_aquarium_water.py‎
# وL0 وL2). كان السمكُ بألوان قنوات إصدار VS Code (‏#007ACC و#24bfa5 و#E04F00) والماءُ بمثلها؛ وشكلُه قوسُ محراب
# (‏BRANDING_SESSIONS_ASSETS). فصار بلونَي شعار التطبيق (‏mihrab-appicon.svg): تيلُ القوس ثمّ ذهبيُّ المؤشّر. لونان لا
# ثلاثة: أيُّ ثلاثيٍّ من تيلٍ وأزرقَ ودافئٍ يُقرأ صدى قنوات VS Code. والنوعُ الثالث في المنبع يأخذ التيل، فتصير
# النسبةُ ‎70/30‎ بأوزان المنبع نفسِها (‎50 + 20‎ تيلًا، ‎30‎ ذهبيًّا) بلا مساسٍ بمنطقه. وكلاهما فوق ‎3:1‎ على خلفيّتَي
# سمتَي محراب، محرّرًا وشريطًا جانبيًّا (قِيس: تيلٌ ‎3.46–4.10‎، ذهبيٌّ ‎3.14–4.52‎)، فلا يُربطان بالسمة. يُلزمهما L0
# بلونَي ذلك الشعار ويقيسهما على الخلفيّات الأربع.
BRANDING_AQUARIUM_TEAL = "#1E8A79"
BRANDING_AQUARIUM_GOLD = "#A87A22"

# اسمُ قوس محراب في منتقيات الأيقونات [BR-11] (يقرؤها ‎build/patch_icon_select_label.py‎ وL0 وL2). منذ 5a تُرسم
# رموزُ VS Code الأربعة قوسَ محراب (‏mihrab-identity.css، القسم 35)، لكنّ المنتقي المشترك (‏iconSelectBox.ts: ملفُّ
# التعريف والطرفيّة وشريطُ المشاريع في نافذة الوكلاء) يعرض المعرّفَ نفسَه تلميحًا واسمًا ومفتاحَ بحث: «vscode».
#   • المعرّفُ `vscode` يُعرض «mihrab»، ويُبحث عنه بالاسم وبالبدائل (القادمُ من VS Code يكتب ما اعتاده).
#   • صيغُه الثلاث تُسقَط من القائمة المعروضة: تُرسم القوسَ نفسَه، فأربعُ خاناتٍ متطابقة لا تعطي خيارًا. وما خُزّن
#     بإحداها يبقى يُرسم قوسًا، فلا ينكسر ملفٌّ شخصيٌّ ولا إعداد.
# الاسمُ إنجليزيٌّ كبقيّة المعرّفات في المنتقي. والمعرّفُ المخزَّن لا يتغيّر. يُلزم L0 الأربعةَ بأنّها رموزُ القوس في
# IDENTITY_UPSTREAM_TARGETS.
BRANDING_ICON_SELECT_ID = "vscode"
BRANDING_ICON_SELECT_LABEL = "mihrab"
BRANDING_ICON_SELECT_ALIASES = ("vscode", "محراب")
BRANDING_ICON_SELECT_HIDDEN = ("vscode-insiders", "vscode-outline", "vscode-insiders-outline")

BRANDING_AUTH_ASSETS = [
    ("assets/branding/workbench/mihrab-appicon.svg", "extensions/github-authentication/media/code-icon.svg"),
    ("assets/branding/windows/mihrab.ico", "extensions/github-authentication/media/favicon.ico"),
]

# مصدرا code.png (لينكس، 1024) وcode.icns (macOS، بمقاساته الحقيقيّة) — يرسمهما gen_ico.py ويُلتزَمان، فيُنسخان
# في التجهيز. لا يفحص الحقنُ غيابَهما فحصًا قاتلًا، فيحرسهما L0 عبر BRANDING_STAGE، وL2 على الحزمة.
BRANDING_LINUX_SOURCE = "assets/branding/logo/mihrab-mark-color-1024.png"   # ‏resources/linux/code.png
BRANDING_MAC_SOURCE = "assets/branding/logo/mihrab.icns"                     # ‏resources/darwin/code.icns
# أيقوناتُ أنواع الملفّات في macOS: (مصدرٌ ملتزَم، اسمٌ في resources/darwin/). يرسمه gen_ico.py بكتلٍ بمقاساتها
# حتّى 256 (‏BRANDING_ICNS_DOC_TYPES)، فيُنسخ ويقيسه L2 في الحزمة بايتيًّا.
BRANDING_MAC_FILETYPES = [(f"assets/branding/filetypes/{t}.icns", f"{t}.icns") for t in BRANDING_FILETYPES_MAC]
# كتلُ ‎code.icns‎ (النوع، المقاسُ بالبكسل) — مواصفةُ Apple، مستقلّةً عن المولِّد: ‏icp4 = 16، ‏icp5 = 32،
# ‏ic11 = ‏16@2x، ‏ic12 = ‏32@2x، ‏ic07 = 128، ‏ic08 = 256، ‏ic13 = ‏128@2x، ‏ic09 = 512، ‏ic14 = ‏256@2x،
# ‏ic10 = ‏512@2x. يطابقها ICNS_TYPES في gen_ico.py (الحارس)، ويقرأ L0 الملفَّ الملتزَم بلا Pillow فيطابقه بها.
BRANDING_ICNS_TYPES = (("icp4", 16), ("icp5", 32), ("ic11", 32), ("ic12", 64), ("ic07", 128), ("ic08", 256),
                       ("ic13", 256), ("ic09", 512), ("ic14", 512), ("ic10", 1024))
# كتلُ ‎.icns‎ أيقونات الأنواع: ما حتّى 256 (رسمُ المستند 256، فكتلةُ 512 تكبيرٌ لا تفصيل). ‏16 و32 من إطارات
# ‎.ico‎ المُلمَّحة، فيبقى شريطُ النوع مقروءًا في قائمة Finder على الشاشات العاديّة.
BRANDING_ICNS_DOC_TYPES = tuple((t, px) for t, px in BRANDING_ICNS_TYPES if px <= 256)
# أصولٌ لينكسيّة لا تُشحن داخل التطبيق: أيقونةُ RPM يقرؤها gulpfile.vscode.linux.ts من الشجرة وقتَ بناء الحزمة.
# (مصدر، هدف في resources/linux/) — يقيسها L2 في الشجرة بعد الحقن.
BRANDING_LINUX_TREE = [("assets/branding/linux/mihrab.xpm", "rpm/code.xpm")]

# ما يجهّزه build.sh في ‎.upstream/.mihrab-branding/‎: (مصدر ← اسمُه في مجلّد التجهيز). يطابقه L0
# **زوجًا زوجًا** في الاتّجاهين (‏سطورُ cp)، ويشترط أن تقرأ كتلةُ الحقن كلَّ اسم. فلا يمرّ
# مسارٌ خاطئ ولا اسمُ وجهةٍ خاطئ ولا سطرٌ محذوف — وكلُّها يتخطّاها ‎[[ -f ]]‎ بصمت.
BRANDING_STAGE = [
    ("assets/branding/windows/mihrab.ico", "code.ico"),
    ("assets/branding/windows/mihrab_150x150.png", "code_150x150.png"),
    ("assets/branding/windows/mihrab_70x70.png", "code_70x70.png"),
    (BRANDING_LINUX_SOURCE, "code.png"),
    (BRANDING_MAC_SOURCE, "code.icns"),
    ("assets/branding/linux/mihrab.xpm", "code.xpm"),
    ("assets/branding/workbench/mihrab-appicon.svg", "code-icon.svg"),
] + [
    (f"assets/branding/windows/installer/{n}.bmp", f"{n}.bmp") for n in BRANDING_INNO
] + [
    ("assets/branding/windows/VisualElementsManifest.xml", "VisualElementsManifest.xml"),
] + [
    (f"assets/branding/workbench/mihrab-letterpress-{v}.svg", f"letterpress-{v}.svg")
    for v in ("dark", "light", "hcDark", "hcLight")
] + [
    ("assets/branding/sessions/mihrab-sessions-icon.svg", "vscode-icon.svg"),
    ("assets/branding/sessions/mihrab-vscodeLogoPath.ts", "vscodeLogoPath.ts"),
] + [
    (f"assets/branding/sessions/mihrab-letterpress-sessions-{v}.svg", f"letterpress-sessions-{v}.svg")
    for v in ("dark", "light")
] + [
    (f"assets/branding/sessions/mihrab-sessions-logo-{v}.svg", f"sessions-logo-{v}.svg")
    for v in ("dark", "light")
] + [
    (f"assets/branding/filetypes/{t}.ico", f"ft-{t}.ico") for t in BRANDING_FILETYPES_WIN
] + [
    (f"assets/branding/filetypes/{t}.icns", f"ft-{t}.icns") for t in BRANDING_FILETYPES_MAC
]

# كتلةُ حقن الهويّة في build/patch_bundle_extensions.py **سطرًا سطرًا**: (الاسمُ في مجلّد التجهيز،
# الوجهةُ في شجرة vscode، قاتل؟). يطابقها L0 في الاتّجاهين بأسطر cp كاملة (بعد توسيع الحلقات):
#   • قاتل: الاسمُ في قائمة فحصٍ قاتلة (‏`for _x in …` يليها `[ -f … ] || { …; exit 1; }`) — غيابُه
#     يُفشِل البناء لا يُشحن مكانَه أصلُ VSCodium؛
#   • غيرُ قاتل: سطرُ cp تحت ‎`if [ -f ../.mihrab-branding/<الاسم نفسه> ]`‎ مباشرةً (سقوطٌ رشيق مقصود،
#     واسمُ الشرط هو اسمُ ما يُنسخ، فلا يتخطّاه خطأٌ إملائيّ بصمت). ويحرسه L2 على الحزمة.
# وتشتقّ منه جداولُ الوجهات أعلاه (‏L0 يشترط اتّساقها)، وأسماؤه = أسماءُ BRANDING_STAGE.
BRANDING_INJECT = [
    ("code.ico", "resources/win32/code.ico", True),
    ("code.ico", "resources/win32/sessions.ico", True),
    ("code_150x150.png", "resources/win32/code_150x150.png", True),
    ("code_70x70.png", "resources/win32/code_70x70.png", True),
    ("code.png", "resources/linux/code.png", False),
    ("code.icns", "resources/darwin/code.icns", False),
    ("code.xpm", "resources/linux/rpm/code.xpm", True),
    ("code-icon.svg", "src/vs/workbench/browser/media/code-icon.svg", True),
] + [
    (f"{n}.bmp", f"resources/win32/{n}.bmp", True) for n in BRANDING_INNO
] + [
    ("VisualElementsManifest.xml", "resources/win32/VisualElementsManifest.xml", True),
] + [
    (f"letterpress-{v}.svg", f"src/vs/workbench/browser/parts/editor/media/letterpress-{v}.svg", True)
    for v in ("dark", "light", "hcDark", "hcLight")
] + [
    ("vscode-icon.svg", "src/vs/sessions/browser/media/vscode-icon.svg", True),
    ("vscodeLogoPath.ts", "src/vs/sessions/contrib/aquarium/browser/vscodeLogoPath.ts", True),
] + [
    (f"letterpress-sessions-{v}.svg", f"src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-{v}.svg", True)
    for v in ("dark", "light")
] + [
    (f"sessions-logo-{v}.svg", f"src/vs/sessions/browser/media/sessions-logo-{v}.svg", True) for v in ("dark", "light")
] + [
    ("vscode-icon.svg", "src/vs/sessions/browser/media/sessions-icon.svg", True),
    ("code-icon.svg", "extensions/github-authentication/media/code-icon.svg", True),
    ("code.ico", "extensions/github-authentication/media/favicon.ico", True),
] + [
    (f"ft-{t}.ico", f"resources/win32/{t}.ico", True) for t in BRANDING_FILETYPES_WIN
] + [
    (f"ft-{t}.icns", f"resources/darwin/{t}.icns", True) for t in BRANDING_FILETYPES_MAC
]

# ── أصولٌ يولّدها assets/branding/gen_ico.py ويقيس L0 بنيتَها والحارسُ tests/brand/check_icons.py
#    بكسلاتِها. **مصادرُ لا وجهات**: ما لم يُوصَل منها بالبناء بعدُ مسرودٌ في README (لا عمودَ وجهةٍ
#    لا يقرؤه فحص). ──
# صور معالج التثبيت Inno بمقاييس DPI السبعة التي يسردها build/win32/code.iss، ومقاساتُها بالبكسل
# منسوخةٌ من أصول المنبع (Inno يمطّ ما عداها فيُضبِّبها). ويطابقها INNO_BIG/INNO_SMALL في gen_ico.py.
BRANDING_INSTALLER_SCALES = (100, 125, 150, 175, 200, 225, 250)
BRANDING_INSTALLER_SIZES = {
    "big": {100: (164, 314), 125: (192, 386), 150: (246, 459), 175: (273, 556),
            200: (328, 604), 225: (355, 700), 250: (410, 797)},
    "small": {100: (55, 55), 125: (64, 68), 150: (83, 80), 175: (92, 97),
              200: (110, 106), 225: (119, 123), 250: (138, 140)},
}
BRANDING_INSTALLER_FILES = [
    f"assets/branding/windows/installer/inno-{kind}-{scale}.bmp"
    for kind in ("big", "small") for scale in BRANDING_INSTALLER_SCALES
]
# أيقونات أنواع الملفّات (الأسماءُ مفاتيحُ في code.iss وInfo.plist فلا تُغيَّر): ‎.png‎ لكلّ نوع، و‎.ico‎
# لما له اقترانٌ في ويندوز. يطابق FILETYPES وMAC_ONLY في gen_ico.py (يحرسه check_icons).
BRANDING_FILETYPES = (
    "bat", "bower", "c", "config", "cpp", "csharp", "css", "default", "go", "html",
    "jade", "java", "javascript", "json", "less", "markdown", "php", "powershell",
    "python", "react", "ruby", "sass", "shell", "sql", "typescript", "vue", "xml", "yaml",
    "clojure", "cmake", "coffee", "csv", "dart", "diff", "docker", "dot", "fsharp", "groovy",
    "handlebars", "ipynb", "log", "lua", "makefile", "objc", "ocaml", "perl", "r", "rst",
    "rust", "svg", "swift", "tex", "toml", "txt", "vb",
)
BRANDING_FILETYPES_MAC_ONLY = ("bat", "ipynb", "swift")
# إطاراتُ كلّ ‎.ico‎ (أيقونة التطبيق وأيقونات الأنواع): يطابق SIZES في gen_ico.py.
BRANDING_ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
# أصولٌ نقطيّةٌ مربّعة ومقاسُها بالبكسل (يقيسه L0 من ترويسة PNG بلا Pillow).
BRANDING_PNG_SIZES = {
    "assets/branding/logo/mihrab-mark-color-256.png": 256,
    "assets/branding/logo/mihrab-mark-color-1024.png": 1024,
    "assets/branding/logo/mihrab-mark-dark-256.png": 256,
    "assets/branding/windows/mihrab_150x150.png": 150,
    "assets/branding/windows/mihrab_70x70.png": 70,
    "assets/branding/web/mihrab-pwa-192.png": 192,
    "assets/branding/web/mihrab-pwa-512.png": 512,
}
BRANDING_LINUX_FILES = ["assets/branding/linux/mihrab.svg", "assets/branding/linux/mihrab.xpm"]
# أيقوناتُ الويب: (اسمُها، مصدرُها) — في جذر مضيف الويب الثابت (‏vscode-web) وفي ‎resources/server/‎ لخادم
# الويب (‏vscode-reh-web-*). يطابقها جدولُ ICONS في build/patch_web_host.py (يقرؤها من assets/branding مباشرةً
# بلا تجهيز، ويكتبها في الشجرتين ويقارنها بها بايتيًّا)؛ L0 يقيس المقاسَ والبنية.
BRANDING_WEB_ICONS = [
    ("favicon.ico", "assets/branding/windows/mihrab.ico"),
    ("code-192.png", "assets/branding/web/mihrab-pwa-192.png"),
    ("code-512.png", "assets/branding/web/mihrab-pwa-512.png"),
]
# مراجعُ لا يُشحن منها شيء (الموقع والوثائق، ومصدرُ هندسة المولِّد)، وملفّاتُ المجلّد نفسِه (وهذا الملفُّ
# منها). كلُّ ملفٍّ آخر في assets/branding يجب أن يظهر في جدولٍ يحرسه (يفحصه L0: لا أصلَ بلا حارس).
BRANDING_REFERENCE_FILES = [
    "assets/branding/README.md",
    "assets/branding/gen_ico.py",
    "assets/branding/manifest.py",
    "assets/branding/logo/mihrab-mark-color.svg",
    "assets/branding/logo/mihrab-mark-dark.svg",
    "assets/branding/logo/mihrab-mark-mono.svg",
    "assets/branding/logo/mihrab-lockup.svg",
]
