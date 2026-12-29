# -*- coding: utf-8 -*-
"""‏`extensions/language-pack-ar/translations/main.i18n.json`: الحزمةُ لا تنسب إلى Microsoft خدمةً لا يصلها محراب [BR-12].

أوصافُ خمسة إعداداتٍ كانت تقول إنّ التحديثاتِ وملاحظاتِ الإصدار والتجاربَ «تُجلب من خدمة Microsoft عبر الإنترنت»
(نصُّ المنبع مترجَمًا). ومحرابٌ لا يصل شيئًا من ذلك: الامتداداتُ من Open VSX، وملاحظاتُ الإصدار من موقعه، وتحديثُ
محرابٍ نفسِه في ويندوز وحده (يُسأل موقعُه ويُنزَّل من صفحة إصداراته على GitHub)، ولا خدمةَ تجارب. و«Browse
Marketplace» تُرجم «تصفح سوق Microsoft» وليس في الإنجليزيّة اسمٌ. فوصفٌ يقول للمستخدم إلى أين يتّصل محرابٌ يجب أن
يكون صادقًا، والفحصُ يقيس النصَّ وما يدّعيه معًا: كلُّ وصفٍ يسمّي مصدرَه الحقيقيّ، والمصدرُ نفسُه ما زال كذلك في
هويّة المنتج.

ومعه [BR-15 · T245]: ثلاثُ كلماتٍ لا تختلط في كلّ ما يُخبز — ما يُثبَّت من السوق «إضافة»، وامتدادُ الملفّ «امتداد»،
و‏plugin «ملحق» (قرار المالك في الأوليين).

سكنت `language_pack_ar/translations/` حتى TST-04 6و-1: ‏`translations/` مجلّدُ بياناتٍ لا يُعكَس، ففحصُه في المجلّد
الأعلى. ومعه [T919]: أوامرُ الحذف تقول ما قبل المؤشّر وما بعده، لا جهةً في الشاشة. تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module extensions.language_pack_ar.main_i18n_json` (ثانية)،
و`--where main.i18n.json` يسردها.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, _upstream, check

_PACK = "extensions/language-pack-ar/translations/main.i18n.json"
_PRODUCT = "product-overrides/product.json"
_PRODUCT_WIN = "product-overrides/product.win32.json"
_URLS = "urls.json"


def _tok(name):
    """رمزُ عنوانٍ من urls.json كما يُكتب في الهويّة. يُبنى ولا يُكتب: الملفُّ لا يصيّره البناء [URL-02]."""
    return "@" * 2 + name + "@" * 2

# كلُّ ما يُخبز عربيّةً في الواجهة: الحزمة، وترجماتُ امتداداتها، والملحقان.
_SCANNED = ("extensions/language-pack-ar/translations", "build/mihrab_ar_supplement.json", "build/mihrab_ext_nls_ar.json")

# خدمةٌ أو سوقٌ أو خادمٌ منسوبٌ إلى Microsoft، بحروفها اللاتينيّة أو العربيّة.
_MS_SERVICE = re.compile(r"(?:خدمة|خدمات|سوق|متجر|خادم|خوادم)\s*(?:عبر الإنترنت\s*)?(?:من|لـ|تابعة لـ|تابع لـ)?\s*"
                         r"(?:Microsoft|مايكروسوفت|ميكروسوفت)")

# خدمةٌ لـMicrosoft يصلها محراب ويسمّيها النصُّ بحقّ: صوتُ الإملاء السحابيّ، ليعرف المستخدمُ إلى أين يذهب صوتُه. فيُستثنى
# كلُّ نصٍّ يذكرها أصلُه الإنجليزيّ، بعدد ما يذكرها، ما دام عنوانُها في الهويّة عند Microsoft.
_MS_VOICE = "Microsoft AI voice service"

# (الوحدة، المفتاح، ما يجب أن يقوله الوصف) — المصدرُ الذي يصله محرابٌ فعلًا.
_UPD = "vs/platform/update/common/update.config.contribution"
_EXT = "vs/workbench/contrib/extensions/browser/extensions.contribution"
_SOURCES = (
    (_UPD, "showReleaseNotes", ("من موقع محراب",)),
    (_UPD, "updateMode", ("موقع محراب", "GitHub", "في ويندوز", "ماك ولينكس")),
    (_EXT, "extensions.autoUpdate", ("(Open VSX)",)),
    (_EXT, "extensionsCheckUpdates", ("(Open VSX)",)),
    ("vs/workbench/services/assignment/common/assignmentService", "workbench.enableExperiments",
     ("لا خدمة تجارب في محراب",)),
)
# وحدةٌ قديمةٌ للمفتاح نفسِه: لا تُشترط (قد تُحذف بتحديث الحزمة)، وإن بقيت فتقول ما تقوله أختُها.
_OPTIONAL = (("vs/workbench/contrib/experiments/browser/experiments.contribution", "workbench.enableExperiments",
              ("لا خدمة تجارب في محراب",)),)


def _strings(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)
    elif isinstance(o, str):
        yield o


def _json(rel):
    return json.loads(_read(os.path.join(ROOT, *rel.split("/"))))


@check("حزمةُ اللغة لا تنسب إلى Microsoft خدمةً لا يصلها محراب، وكلُّ وصف اتّصالٍ يسمّي مصدرَه الحقيقيّ [BR-12]",
       subject=_PACK, reads=[_PRODUCT, _PRODUCT_WIN, _URLS, *_SCANNED])
def _langpack_names_real_sources():
    files = [_SCANNED[1], _SCANNED[2]]
    for d, _dirs, names in os.walk(os.path.join(ROOT, *_SCANNED[0].split("/"))):
        files += [os.path.relpath(os.path.join(d, n), ROOT).replace("\\", "/") for n in names if n.endswith(".json")]
    supplement = _json(_SCANNED[1])
    voice = [en for en in supplement if _MS_VOICE in en]
    assert all("dictation" in en.lower() or "transcription" in en.lower() for en in voice), (
        f"‏_MS_VOICE يستثني نصًّا ليس عن الإملاء، فالاستثناءُ أوسعُ ممّا له [BR-12]: {voice}")
    bad = sorted([f"{f}: «{v[:80]}»" for f in files if f != _SCANNED[1] for v in _strings(_json(f)) if _MS_SERVICE.search(v)]
                 + [f"{_SCANNED[1]}: «{ar[:80]}»" for en, ar in supplement.items()
                    if len(_MS_SERVICE.findall(ar)) > en.count(_MS_VOICE)])
    assert not bad, "نصٌّ ينسب إلى Microsoft خدمةً، ومحرابٌ لا يصلها [BR-12]:\n    " + "\n    ".join(bad)
    contents = _json(_PACK)["contents"]
    for mod, key, wants in _SOURCES + _OPTIONAL:
        v = contents.get(mod, {}).get(key)
        if v is None and (mod, key, wants) in _OPTIONAL:
            continue
        assert v is not None, f"‏{mod} · {key} غائبٌ من الحزمة — يظهر الوصفُ الإنجليزيّ بـ«Microsoft» [BR-12]"
        for want in wants:
            assert want in v, f"‏{mod} · {key}: «{v}» لا يقول «{want}» — إلى أين يتّصل محراب؟ [BR-12]"
    mk = contents.get("vs/workbench/contrib/chat/browser/aiCustomization/pluginListWidget", {}).get("browseMarketplace")
    assert mk and not re.search(r"[A-Za-z]|مايكروسوفت|ميكروسوفت", mk), (
        f"‏browseMarketplace: «{mk}» — الإنجليزيّةُ «Browse Marketplace» بلا اسمٍ، والسوقُ ما يضبطه المستخدم [BR-12]")

    # والأوصافُ صادقةٌ ما دامت الهويّةُ كذلك.
    product = _json(_PRODUCT)
    url = (product.get("extensionsGallery") or {}).get("serviceUrl", "")
    assert "open-vsx.org" in url, f"‏{_PRODUCT}: سوقُ الامتدادات «{url}» ليس Open VSX — والحزمةُ تقول Open VSX [BR-12]"
    assert product.get("releaseNotesBaseUrl") == _tok("release_notes"), (
        f"‏{_PRODUCT}: ‏releaseNotesBaseUrl ليس رمزَ release_notes — والحزمةُ تقول «من موقع محراب» [BR-12]")
    assert _json(_URLS).get("release_notes", "").startswith(_tok("site")), (
        f"‏{_URLS}: ‏release_notes ليس على موقع محراب — والحزمةُ تقول «من موقع محراب» [BR-12]")
    assert "updateUrl" in product and product["updateUrl"] is None, (
        f"‏{_PRODUCT}: ‏updateUrl غيرُ فارغٍ في المشترك — والحزمةُ تقول «لا أثرَ في ماك ولينكس» [BR-12]")
    assert _json(_PRODUCT_WIN).get("updateUrl") == _tok("update_feed"), (
        f"‏{_PRODUCT_WIN}: ‏updateUrl ليس تغذيةَ الموقع — والحزمةُ تقول «يُسأل موقعُ محراب» [BR-12]")
    # وعنوانُ الصوت: ما نكتبه نحن يفوز على المنبع، ويُقاس بلا حاجةٍ إليه.
    ws = product.get("voiceWsUrl")
    if voice and "voiceWsUrl" not in product:
        p = _upstream("vscode/product.json", "عنوانُ خدمة الصوت في هويّة المنبع [BR-12]")
        ws = (json.loads(_read(p)).get("voiceWsUrl") or "") if p else None
    if voice and (ws is not None or "voiceWsUrl" in product):
        assert re.match(r"wss://[\w.-]+\.microsoft\.com/", ws or ""), (
            f"‏voiceWsUrl «{ws}» ليس عند Microsoft — ونصُّ الإملاء يقول إنّ الصوت يُبثّ إليها [BR-12]")
    # ولا خدمةَ تجارب: لا نضيفها نحن، ولا يحملها ما يُدمج تحتنا (‏product.json من VSCodium ومن المنبع).
    assert "tasConfig" not in product, f"‏{_PRODUCT} يعرّف tasConfig — والحزمةُ تقول لا خدمةَ تجارب [BR-12]"
    for rel in ("product.json", "vscode/product.json"):
        p = _upstream(rel, "لا tasConfig في هويّة المنبع [BR-12]")
        if p:
            assert "tasConfig" not in json.loads(_read(p)), (
                f"‏.upstream/{rel} يعرّف tasConfig، والدمجُ يُبقيه — والحزمةُ تقول لا خدمةَ تجارب [BR-12]")


# ── ثلاثُ كلماتٍ لا تختلط [BR-15 · T245] ──
# الحكمُ بمعنى الرسالة لا بإملاء الكلمة: «الملحق» بلا تشكيلٍ عمدًا، لأنّ أكثرَ قوائم البحث تقارن الحروفَ كما هي ولا أحدَ
# يكتب الحركات (ولوحةُ الأوامر والإعداداتُ تتجاهلها [T325]). والحزمةُ مفاتيحُها لا تقول الإنجليزيّة، فالجداولُ الثلاثةُ
# «وحدة/مفتاح» كتبها من قرأها؛ والجديدُ يُضاف كذلك.
_MARKS = re.compile("[\u064b-\u0652]")
# معناها امتدادُ الملفّ.
_FILE_EXT = frozenset((
    "abstractFileDialogService/noExt", "contextkeys/resourceExtname", "fileIconThemeSchema/schema.file",
    "fileIconThemeSchema/schema.fileExtensions", "files.contribution/sortOrder.type",
    "iconExtensionPoint/invalid.icons.default.fontPath.extension", "languageService/file extensions",
    "languageService/vscode.extension.contributes.languages.extensions", "search.contribution/searchSortOrder.type",
    "terminalSuggestConfiguration/runOnEnter.exactMatchIgnoreExtension",
    "terminalSuggestConfiguration/terminalWindowsExecutableSuggestionSetting",
    "workbench.contribution/workbench.editor.label.extname", "workbench.contribution/workbench.editor.label.filename",
    "workbench.contribution/workbench.editor.label.nthextname",
))
# معناها plugin ومفتاحُها لا يذكره.
_PLUGIN = frozenset((
    "agentPluginRepositoryService/cloneFailed", "agentPluginRepositoryService/preparingMarketplace",
    "agentPluginRepositoryService/pullFailed", "chatPluginActions/noMarketplaces",
    "chatPluginActions/selectMarketplace", "createPluginAction/selectResources", "createPluginAction/showAll",
    "pluginInstallService/cloneFailed", "pluginInstallService/cloneFailedDetail",
    "pluginInstallService/cloningSource", "pluginInstallService/invalidSource",
    "pluginInstallService/trustMarketplace", "pluginInstallService/trustMarketplaceDetail",
    "pluginInstallService/updateAllSuccess", "pluginListWidget/browseToAdd",
    "pluginListWidget/disabledGroupDescription", "pluginListWidget/emptyMarketplace",
    "pluginListWidget/enabledGroupDescription", "pluginListWidget/installFromSource",
    "pluginListWidget/installFromSourceTooltip", "pluginListWidget/noMarketplaceResults",
    "pluginListWidget/searchMarketplacePlaceholder", "pluginSources/cloneFailed",
    "pluginSources/terminalCommandFailed", "pluginUrlHandler/confirmAddMarketplace",
    "pluginUrlHandler/confirmAddMarketplaceDetail", "promptFileAttributes/claude.lsp", "promptValidator/claude.lsp",
))
# مفتاحُها يذكر plugin ونصُّها لا يذكره (اسمُ حقلٍ، أو نقطةُ المساهمة `chatPlugins` في إضافة).
_PLUGIN_SILENT = frozenset((
    "agentPluginServiceImpl/chatPluginsPath", "agentPluginServiceImpl/chatPluginsWhen",
    "agentPluginServiceImpl/extension.plugin.invalid.path", "agentPluginServiceImpl/extension.plugin.invalid.when",
    "agentPluginServiceImpl/extension.plugin.missing.path", "chatPluginActions/pluginSourcePlaceholder",
    "createPluginAction/pluginExists", "createPluginAction/pluginNameInvalid",
    "pluginListWidget/pluginGroupAriaLabel", "pluginListWidget/searchPluginsPlaceholder",
    "pluginSources/confirmPluginInstallDetail", "pluginSources/packagePluginNotFound",
))
# ترجماتُ الإضافات المدمجة مفاتيحُها الإنجليزيّةُ نفسُها، و«extension» فيها تحتمل المعنيين: هذه معناها امتدادُ الملفّ.
_BUNDLE_FILE_EXT = frozenset((
    "Files by Extension", "Files with Extension", "Files with Multiple Extensions",
    "Match all files of a specific file extension.", "Match all files with any of the file extensions.",
    "Match files that have siblings with the same name but a different extension.",
    "The current opened file's basename with no file extension", "The current opened file's extension",
    "The file extension of the editor (e.g. txt)",
    "The file name of the editor without its directory or extension (e.g. myFile)",
))
# الإنجليزيّةُ تعني امتدادَ ملفّ: تسمّيه، أو تذكر لاحقةً (‎`.js`‎ و‎.ipynb‎).
_EN_FILE_EXT = re.compile(r"file extension|ExtName\}|`\.\w+`|\.ipynb")
# plugin كلمةً في الجملة، لا جزءًا من معرّف إعدادٍ بين شولتين (‏`#js/ts.tsserver.pluginPaths#`).
_EN_PLUGIN = re.compile(r"\bplug-?ins?\b", re.I)
# لاحقةُ ملفٍّ قائمةٌ بذاتها: ‎.log‎ نعم، وpackage.json وgit.enabled وgithub.com لا.
_AR_SUFFIX = re.compile(r"(?<![\w.])\.[a-z0-9]{1,6}(?!\.?\w)")


def _term_problems(ar, file_ext=False, plugin=False, silent=False):
    """ما يخالف القاعدةَ في نصٍّ واحد. `file_ext` و`plugin`: معنى الرسالة امتدادُ ملفّ، أو تذكر plugin؛ و`silent`: مفتاحُها
    يذكر plugin ونصُّها لا يذكره."""
    bare = _MARKS.sub("", ar)
    file_word, plug_word, bad = "امتداد" in bare, "ملحق" in bare, []
    if file_word and not file_ext:
        bad.append("«امتداد» لغير امتداد الملفّ (ما يُثبَّت من السوق «إضافة»)")
    if file_ext and not file_word:
        bad.append("امتدادُ الملفّ بغير كلمته «امتداد»")
    if plug_word and not plugin:
        bad.append("«ملحق» لغير plugin (ما يُثبَّت من السوق «إضافة»)")
    if plugin and not silent and not plug_word:
        bad.append("plugin بغير كلمته «ملحق»")
    return bad


@check("ثلاثُ كلماتٍ لا تختلط في الواجهة: «الإضافة» من السوق، و«الامتداد» للملفّ، و«الملحق» لـplugin [BR-15 · T245]",
       subject=_PACK, reads=_SCANNED)
def _extension_terms():
    # الحكمُ نفسُه يُختبر أوّلًا: قاعدةٌ لا ترى الخطأ تمرّ خضراء على كلّ شيء.
    for ar, kw, n in (("تثبيت الامتدادات", {}, 1), ("امتداداتُ الملفّات", {"file_ext": True}, 0),
                      ("اسمُ الملفّ وإضافتُه", {"file_ext": True}, 1), ("إدارة الملحقات", {}, 1),
                      ("إدارة المُلحَقات", {}, 1), ("تثبيت ملحق", {"plugin": True}, 0),
                      ("تثبيت إضافة", {"plugin": True}, 1), ("المسار", {"plugin": True, "silent": True}, 0),
                      ("إدارة الإضافات", {}, 0), ("راجع policies/#الامتدادات-المسموحة", {}, 1)):
        got = _term_problems(ar, **kw)
        assert len(got) == n, f"الحكمُ على «{ar}» ({kw}): {got}"
    for text, want in (("للملفّات ذات الامتداد \u200e.log.", True), ("عدّل package.json", False),
                       ("فعّله عبر `git.enabled`", False), ("من github.com", False)):
        assert bool(_AR_SUFFIX.search(text)) == want, f"لاحقةُ الملفّ في «{text}»: المنتظَر {want}"

    bad, used, used_en, seen = [], set(), set(), {"ext": 0, "plugin": 0}

    def judge(where, ar, file_ext, plugin, silent=False):
        seen["ext"] += file_ext
        seen["plugin"] += plugin and not silent
        bad.extend(f"{where}: {p}: «{ar[:70]}»" for p in _term_problems(ar, file_ext, plugin, silent))

    for mod, keys in _json(_PACK)["contents"].items():
        for k, v in keys.items():
            mk = f"{mod.rsplit('/', 1)[-1]}/{k}"
            used.add(mk)
            for ar in _strings(v):
                judge(f"{_PACK} {mk}", ar, mk in _FILE_EXT, "plugin" in k.lower() or mk in _PLUGIN, mk in _PLUGIN_SILENT)
    # الملحقان مفتاحُهما النصُّ الإنجليزيّ، فهو الذي يقول المعنى.
    for rel in _SCANNED[1:]:
        for en, ar in _json(rel).items():
            if isinstance(ar, str) and not en.startswith("//"):
                judge(rel, ar, bool(_EN_FILE_EXT.search(en)) and "امتداد" in _MARKS.sub("", ar), bool(_EN_PLUGIN.search(en)))
    # ترجماتُ الإضافات المدمجة: رسائلُ التشغيل (bundle) مفتاحُها النصُّ الإنجليزيّ فيُحكم به، وما سواها مفاتيحُه لا تقول
    # شيئًا، فـ«امتداد» لا يُقبل فيه إلّا ومعه لاحقةُ ملفٍّ مكتوبة (‎.log).
    root = os.path.join(ROOT, _SCANNED[0], "extensions")
    for name in sorted(os.listdir(root)):
        doc = _json(f"{_SCANNED[0]}/extensions/{name}")
        for en, ar in doc.get("contents", {}).pop("bundle", {}).items():
            used_en.add(en)
            judge(name, ar, en in _BUNDLE_FILE_EXT or "file extension" in en.lower(), bool(_EN_PLUGIN.search(en)))
        for ar in _strings(doc):
            judge(name, ar, "امتداد" in _MARKS.sub("", ar) and bool(_AR_SUFFIX.search(ar)), False)

    assert not bad, f"{len(bad)} نصًّا يخلط بين الإضافة والامتداد والملحق:\n       " + "\n       ".join(bad[:12])
    assert seen["ext"] >= 20 and seen["plugin"] >= 100, f"الفحصُ لم يرَ ما يحكم عليه: {seen}"
    stale = ((_FILE_EXT | _PLUGIN | _PLUGIN_SILENT) - used) | (_BUNDLE_FILE_EXT - used_en)
    assert not stale, f"مفاتيحُ في جداول هذا الفحص غابت من الحزمة، فاحذفها منها: {sorted(stale)}"


# ── agent «الوكيل»، وproxy «الوسيط»، وmarketplace وgallery «السوق» [BR-15 · T583] ──
_L = "\u0621-\u064a"
_AGENT_OLD = re.compile("(?<![" + _L + "])[وفبكل]*(?:ال|لل)?مساعد(?:ين|ون|ات|و|ي|ا|ك|كم|ه|ها)?(?![" + _L + "])")
_SIDE_BAR = re.compile("(?:ال|لل)شريط المساعد(?![" + _L + "])|شريط مساعد(?![" + _L + "])")
_PROXY_OLD = re.compile("(?<![" + _L + "])[وفبكل]*(?:ال|لل)?(?:وكيل|وكلاء)(?![" + _L + "])")
_MARKET_OLD = re.compile("(?<![" + _L + "])[وفبكل]*(?:ال|لل)?(?:متجر|متاجر|معرض(?! لل(?:خطر|تلف|حذف))|معارض)(?![" + _L + "])")
# picker «المنتقي» لا «المحدّد» (وهذه تعني selected وspecified)، ومحرّرُ التخصيصات باسمٍ واحد [T906]. ولفظُ chat يوحّده البناء (CHAT_FORMS) [T52].
_PICKER_OLD = re.compile("(?<![" + _L + "])[وفبكل]*محدد (?:نموذج|نماذج|وضع|الأذونات|البيئة|الإفلات|اللصق|النموذج|الوكيل|الوكلاء|عنصر)(?![" + _L + "])")
_PICKER_ANY = re.compile("(?<![" + _L + "])[وفبكل]*(?:ال|لل)?محدد(?:ات)?(?![" + _L + "])")
_CUSTOM_OLD = re.compile("تخصيص(?:ات)? (?:المحادثة|الدردشة)")
# argument «الوسيطة» وجمعُها «الوسائط» [T900]. و«المعامل» لـparameter، و«الوسيط» لـproxy، فلا يُحكم إلّا على ما معناه argument:
# مفتاحُه يذكره، أو هو في الجدول، أو يذكره النصُّ الإنجليزيّ في الملفّ التكميليّ.
_ARG_OLD = re.compile("(?<![" + _L + "])[وفبكل]*(?:ال|لل)?(?:معامل(?:ات)?|وسيط(?:ات)?|معطى|معطيات)(?![" + _L + "])")
_ARG_KEY = re.compile(r"(?<![a-z])args?(?![a-z])|Args?(?![a-z])|[aA]rguments?")
_ARG_SILENT = frozenset((
    "main/statusWarning", "argv/installExtension", "argvHelper/gotoValidation",
    "terminalPlatformConfiguration/terminal.integrated.profile", "developerActions/stopTracing.message",
    "desktop.contribution/argv.passwordStore", "window/showArgvParseWarning",
    "languageModelToolsConfirmationService/allowCombinationGloballyTooltip",
    "languageModelToolsConfirmationService/allowCombinationSessionTooltip",
    "languageModelToolsConfirmationService/allowCombinationWorkspaceTooltip",
    "commands.contribution/runCommands.noCommandsToRun", "mcpCommandsAddConfiguration/mcp.command.placeholder",
    "mcpServerEditor/runtimeargs", "jsonSchema_v2/JsonSchema.tasks.quoting.strong",
    "jsonSchema_v2/JsonSchema.tasks.quoting.weak", "jsonSchema_v2/JsonSchema.tasks.suppressTaskName.deprecated",
    "jsonSchema_v2/JsonSchema.tasks.taskSelector.deprecated", "jsonSchemaCommon/JsonSchema.suppressTaskName",
    "jsonSchemaCommon/JsonSchema.taskSelector", "jsonSchemaCommon/JsonSchema.tasks.suppressTaskName",
))
# معناها proxy ومفتاحُها لا يذكره؛ ووحدةُ request كلُّها إعداداتُ الشبكة.
_PROXY_MODULE = "vs/platform/request/common/request"


def _about_agent(en):
    """هل «المساعد» في ترجمة هذا النصّ تعني agent؟ فقد تعني assistant أو helper، أو النموذجَ المساعد (utility model)."""
    return bool(re.search("agent", en, re.I)) and not re.search("assistant|helper|utility", en, re.I)


def _word_problems(ar, agent=True, proxy=False, store=False, picker=False, arg=False):
    """ما يخالف القاعدةَ في نصٍّ واحد. `agent`: «المساعد» فيه تعني agent (لا assistant ولا helper)، و`proxy`: يتكلّم عن proxy
    وحدَه، و`store`: يسمّي متجرَ تطبيقات (Microsoft Store)،
    و`picker`: نصُّه الإنجليزيّ فيه picker، فلا «محدد» فيه أصلًا، و`arg`: يتكلّم عن argument."""
    bare, bad = _MARKS.sub("", ar), []
    if agent and _AGENT_OLD.search(_SIDE_BAR.sub("", bare)):
        bad.append("agent «الوكيل» لا «المساعد»")
    if proxy and _PROXY_OLD.search(bare):
        bad.append("proxy «الوسيط» لا «الوكيل»")
    if not store and _MARKET_OLD.search(bare):
        bad.append("marketplace وgallery «السوق» لا «المتجر» ولا «المعرض»")
    if (_PICKER_ANY if picker else _PICKER_OLD).search(bare):
        bad.append("picker «المنتقي» لا «المحدّد»")
    if arg and _ARG_OLD.search(bare):
        bad.append("argument «الوسيطة» وجمعُها «الوسائط»، لا «المعامل» ولا «الوسيط» ولا «المعطى»")
    if _CUSTOM_OLD.search(bare):
        bad.append("«تخصيصات الوكيل» لا «تخصيص المحادثة» ولا جمعُها")
    return bad


@check("لفظٌ واحد لكلٍّ من agent «الوكيل» وproxy «الوسيط» وmarketplace «السوق» وargument «الوسيطة» [BR-15 · T583 · T900]",
       subject=_PACK, reads=_SCANNED)
def _one_word_terms():
    for ar, kw, n in (("جلسات المساعد", {}, 1), ("للمساعدين الفرعيّين", {}, 1), ("أنشئ مساعدك", {}, 1), ("المُساعِد", {}, 1),
                      ("مساعدة إمكانيّة الوصول", {}, 0), ("الشريط المساعد مرئيّ", {}, 0), ("للشريط المساعد وللمساعد", {}, 1),
                      ("مساعد لميزة الإرفاق", {"agent": False}, 0), ("إعداد الوكيل", {"proxy": True}, 1),
                      ("إعداد الوسيط", {"proxy": True}, 0), ("جلسات الوكيل", {}, 0), ("البحث في المتجر", {}, 1),
                      ("معرض MCP", {}, 1), ("النماذج المعرضة", {}, 0), ("معرَّضٌ للخطر", {}, 0), ("معرض للإضافات", {}, 1), ("سوق الإضافات", {}, 0),
                      ("من متجر Microsoft", {"store": True}, 0), ("في محدِّد نموذج المحادثة", {}, 1),
                      ("النموذج المحدّد", {}, 0), ("محدد المستودع", {"picker": True}, 1), ("محدد الوكيل", {}, 1),
                      ("فتح محرّر تخصيصات المحادثة", {}, 1), ("تخصيص المحادثة", {}, 1), ("تخصيصات الوكيل", {}, 0),
                      ("هذا الوسيط مطلوب", {"arg": True}, 1), ("المُعاملات", {"arg": True}, 1), ("وسيطات اختياريّة", {"arg": True}, 1),
                      ("عرض المعطيات", {"arg": True}, 1), ("كوسيط للأمر", {"arg": True}, 1), ("هذه الوسيطة مطلوبة", {"arg": True}, 0),
                      ("ومعه وسائطه", {"arg": True}, 0), ("تلميحات المعاملات", {}, 0), ("إعداد الوسيط", {}, 0)):
        got = _word_problems(ar, **kw)
        assert len(got) == n, f"الحكمُ على «{ar}» ({kw}): {got}"
    for en, want in (("The active agent names sessions", True), ("Agent helper", False), ("a utility model, not the agent", False),
                     ("A utility model", False)):
        assert _about_agent(en) == want, f"هل يتكلّم عن agent: «{en}»"

    bad, seen, used = [], {"proxy": 0, "agent": 0, "market": 0, "arg": 0}, set()

    def judge(where, ar, **kw):
        bare = _MARKS.sub("", ar)
        seen["proxy"] += bool(kw.get("proxy"))
        seen["arg"] += bool(kw.get("arg"))
        seen["agent"] += "وكيل" in bare or "وكلاء" in bare
        seen["market"] += "سوق" in bare
        bad.extend(f"{where}: {p}: «{ar[:70]}»" for p in _word_problems(ar, **kw))

    for mod, keys in _json(_PACK)["contents"].items():
        for k, v in keys.items():
            mk = f"{mod.rsplit('/', 1)[-1]}/{k}"
            used.add(mk)
            for ar in _strings(v):
                judge(f"{_PACK} {mk}", ar, proxy=mod == _PROXY_MODULE or "proxy" in k.lower(),
                      arg=bool(_ARG_KEY.search(k)) or mk in _ARG_SILENT)
    for rel in _SCANNED[1:]:
        for en, ar in _json(rel).items():
            if isinstance(ar, str) and not en.startswith("//"):
                judge(rel, ar, agent=_about_agent(en),
                      proxy=bool(re.search("proxy|proxies", en, re.I)) and not re.search("agent", en, re.I),
                      store=bool(re.search(r"\b(?:Microsoft|App|Play) Store\b", en)),
                      picker=bool(re.search(r"\bpickers?\b", en, re.I)),
                      arg=bool(re.search(r"\barguments?\b", en, re.I)) and not re.search(r"\bparameters?\b|\bproxy\b", en, re.I))
    root = os.path.join(ROOT, _SCANNED[0], "extensions")
    for name in sorted(os.listdir(root)):
        for keys in _json(f"{_SCANNED[0]}/extensions/{name}")["contents"].values():
            for k, v in keys.items():
                for ar in _strings(v):
                    judge(f"{name} {k}", ar, proxy="proxy" in k.lower(), arg=bool(_ARG_KEY.search(k)))
    assert not bad, f"{len(bad)} نصًّا بغير اللفظ المعتمد:\n       " + "\n       ".join(bad[:12])
    assert seen["proxy"] >= 15 and seen["agent"] >= 400 and seen["market"] >= 60 and seen["arg"] >= 60, f"الفحصُ لم يرَ ما يحكم عليه: {seen}"
    assert not _ARG_SILENT - used, f"مفاتيحُ في جدول argument غابت من الحزمة، فاحذفها منه: {sorted(_ARG_SILENT - used)}"


# (الوحدة، المفتاح، الجهةُ التي تُغلق على الشاشة): التبويباتُ من اليمين، فما بعد التبويب على يساره وما قبله على يمينه.
_CLOSE_SIDE = (
    ("vs/workbench/browser/parts/editor/editor.contribution", "closeRight", "اليسار"),
    ("vs/workbench/browser/parts/editor/editor.contribution", "closeRightEditors", "اليسار"),
    ("vs/workbench/browser/parts/editor/editorActions", "closeEditorsToTheLeft", "اليمين"),
)


@check("أوامرُ إغلاق ما بجانب التبويب تسمّي الجهةَ التي تُغلق على الشاشة، ولا يتطابق اسمان [UXJ-02]", subject=_PACK)
def _close_names_side():
    contents = json.loads(_read(os.path.join(ROOT, _PACK)))["contents"]
    names = [contents.get(module, {}).get(key, "") for module, key, _side in _CLOSE_SIDE]
    wrong = [f"{key}: «{name}» لا تقول «على {side}» وحدَها" for (_m, key, side), name in zip(_CLOSE_SIDE, names)
             if [s for s in ("اليمين", "اليسار") if f"على {s}" in name] != [side]]
    assert not wrong, " · ".join(wrong)
    assert len(set(names)) == len(names), f"اسمان متطابقان في لوحة الأوامر: {names}"


# مفتاحُ أمرِ حذفٍ أو نصُّه الإنجليزيّ المنتهي بجهة: ‏deleteAllLeft، و«Delete Word Right».
_DELETE_SIDE = re.compile(r"^(?:.*\.)?delete[A-Za-z]*?(Left|Right)(?![a-z])|^Delete (?:[A-Za-z]+ )*(Left|Right)$")

# نصٌّ عربيٌّ فيه حذفٌ ثمّ جهةٌ في الشاشة.
_DELETE_SIDED_AR = re.compile(r"(?:حذف|إزالة|مسح)(?:\s+\S+){0,8}?\s+\S*(?:يسار|يمين|يسرى|يمنى|أيسر|أيمن)")


def _delete_side_problems(pairs):
    """[(أين، المفتاحُ أو الإنجليزيّ، العربيّة)] ⇒ (كم أمرَ حذفٍ فيها، ما يسمّي جهةً أو لا يقول أقبل المؤشّر يحذف أم بعده)."""
    seen, bad = 0, []
    for where, key, ar in pairs:
        side = _DELETE_SIDE.match(key)
        if not side:
            continue
        seen += 1
        want, other = ("قبل المؤشر", "بعد المؤشر") if "Left" in side.groups() else ("بعد المؤشر", "قبل المؤشر")
        text = _MARKS.sub("", ar)
        if want not in text or other in text:
            bad.append(f"{where} {key}: «{ar}» بلا «{want}» وحدها")
    return seen, bad


@check("أوامرُ الحذف تقول «قبل المؤشر» و«بعد المؤشر» لا يسارًا ويمينًا: يسارُ السطر العربيّ ما بعد المؤشّر [T919]",
       subject=_PACK, reads=[*_SCANNED])
def _delete_names_follow_text():
    """‏«Delete All Left» يحذف من بداية السطر إلى المؤشّر، وبدايةُ السطر العربيّ يمينُه: قِيس في المتصفّح (قرارُ المالك)."""
    pack = [(mod.rsplit("/", 1)[-1], k, v) for mod, keys in _json(_PACK)["contents"].items() for k, v in keys.items() if isinstance(v, str)]
    supplement = [("التكميليّ", en, ar) for en, ar in _json(_SCANNED[2]).items() if isinstance(ar, str)]
    for name, pairs, least in (("الحزمة", pack, 4), ("التكميليّ", supplement, 6)):
        seen, bad = _delete_side_problems(pairs)
        assert seen >= least, f"{name}: {seen} من أوامر الحذف لا {least} — تغيّرت مفاتيحُها؟"
        assert not bad, "أمرُ حذفٍ لا يقول أقبل المؤشّر يحذف أم بعده: " + "؛ ".join(bad)
    for ar in ("حذف الجانب الأيسر", "مسح ما في الجزء\nالأيمن", "إزالة كلّ ما في هذا السطر من الجهة اليمنى"):
        assert _DELETE_SIDED_AR.search(_MARKS.sub("", ar)), f"الفحصُ لا يرى الجهةَ في «{ar}»"
    # ومن جهة العربيّة، مهما كان المفتاحُ أو الملفّ: أمرٌ جديدٌ لا يعرفه التعبيرُ أعلاه لا يعود بالجهة.
    files = [_SCANNED[1], _SCANNED[2]]
    for d, _dirs, names in os.walk(os.path.join(ROOT, *_SCANNED[0].split("/"))):
        files += [os.path.relpath(os.path.join(d, n), ROOT).replace(os.sep, "/") for n in sorted(names) if n.endswith(".json")]
    assert len(files) >= 50, f"ملفّاتُ الترجمة المقروءة {len(files)} لا 50 — انتقل مجلّدُها؟"
    sided = [f"{rel}: «{ar}»" for rel in files for ar in _strings(_json(rel)) if _DELETE_SIDED_AR.search(_MARKS.sub("", ar))]
    assert not sided, "نصُّ حذفٍ يسمّي جهةً في الشاشة: " + "؛ ".join(sided)
