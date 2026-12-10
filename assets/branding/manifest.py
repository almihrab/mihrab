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
