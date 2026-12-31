# -*- coding: utf-8 -*-
"""فحوصُ ‏`urls.json`، مصدرِ عناوين المشروع الوحيد [URL-01، URL-02، ORG-01]: لا نطاقَ للمشروع مكتوبًا خارجه إلّا في
قائمة سماحٍ معدودة، وكلُّ رمزِ عنوانٍ (‏`@@مفتاح@@`) في ملفٍّ يصيّره البناء، وروابطُ المستودع المُصيَّرةُ تحت `repo`،
وكلُّ مرجعٍ للمستودع على منظّمته.

ثلاثةٌ منها تمشي الملفّاتِ التي يراها git كلَّها ولا تعلنها في `reads`: مرجعٌ يطابق كلَّ ملفٍّ في المستودع يكذب على
`--where`. وتعلن ما تقرؤه باسمه، إلّا package.json لامتداداتنا الأربعة (‏`extensions/mihrab-*`) في فحص روابط المستودع: إعلانُه
يُدخل هذا الفحصَ بين فحوص الامتداد حين يُسأل `--where` عن مجلّده، وهي تخصّ مراياه.

منقولةٌ من نقطة الدخول كما هي [TST-04]، إلّا مسارَ `url_allowlist.json` (كان بجوار نقطة الدخول فصار من ROOT)،
وهذه الوحدةُ صارت بين واصفي الرمز في `_URL_TOKEN_DESCRIBERS`. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module urls_json` (ثوانٍ)، و`--where urls.json` يسردها.
"""
import json
import os
import re
import subprocess

from lint_checks._framework import ROOT, _product, _read, _urls_mod, check
from lint_checks._mutants import _MUTANTS_DIR, _in_mutants


# ── نطاقاتُ المشروع ورموزُ عناوينه ومراجعُ مستودعه من مصدرٍ واحد [URL-01، URL-02، ORG-01] (من نقطة الدخول)
# يُبنى النمطُ من أجزاءٍ كي لا يعدّ الحارسُ نصَّه هو. ويلتقط الصيغةَ المهرَّبة في تعبيرٍ نمطيّ
# (شرطةٌ مائلةٌ قبل النقطة) كما يلتقط النطاقَ المكتوب، وبلا حساسيّةٍ لحالة الحروف.
# والحدودُ لاتينيّةٌ لا `\w`: ‏`\w` يطابق الحرفَ العربيّ، فـ«وapp.…» الملتصقةُ بواو العطف تفلت.
# ومسارُ المستودع (‏`<منظّمة>/<اسم>`) عنوانٌ للمشروع كالنطاق: روابطُ «أبلغ عن مشكلة» و«الرخصة»
# وبياناتُ المثبِّت تتبعه، فيُعَدّ ويُقرأ من `repo` في urls.json.
_URL_DOMAIN = re.compile(r"(?<![A-Za-z0-9_-])(?:[a-z0-9-]+\\?\.)*mihrab" + r"\\?\.dev(?![A-Za-z0-9_-])"
                         + r"|(?<![A-Za-z0-9_.-])almihrab" + r"\\?\.github\\?\.io(?![A-Za-z0-9_-])"
                         + r"|(?<![A-Za-z0-9_.-])almihrab" + r"/mihrab(?![A-Za-z0-9_-])"
                         # ونطاقُ إطارات الـwebview [WEB-13] نطاقٌ للمشروع كغيره، فلا يُكتَب خارج urls.json.
                         # ويُقبَل قبله وقبل نطاق الموقع حدُّ النقطة: يرد بعد `{{uuid}}.` أو `*.`، فلو
                         # مُنعت النقطةُ لفات العدَّ هناك.
                         + r"|(?<![A-Za-z0-9_-])(?:[a-z0-9-]+\\?\.)*mihrab-cdn" + r"\\?\.net(?![A-Za-z0-9_-])",
                         re.I)


_URL_KINDS = {"owner", "record", "historical", "mirror", "fixture"}


# والقائمةُ نفسُها مجمَّدةٌ هنا لا في `url_allowlist.json` الذي يُحرَّر بيدٍ مع كلّ نقل: مدخلٌ جديدٌ،
# أو فئةٌ تتبدّل، أو عددٌ يزيد، يحمرّ — فلا يدخل نطاقٌ مكتوبٌ ملفًّا جديدًا بوسم `historical` أو
# `record` (وهما لا يُقاسان على محتوى) إلّا بتعديلٍ مرئيٍّ هنا. والعددُ بالمساواة: إنقاصٌ في الملفّ
# وحده يترك فرقًا يتّسع لنطاقٍ جديدٍ يُرفَع إليه العددُ لاحقًا بلا أثرٍ هنا — فالنقصانُ والحذفُ من الاثنين.
_URL_ALLOW_FROZEN = {
    "README.md": ("mirror", 4),
    "docs/سياسة-توقيع-الشيفرة.md": ("mirror", 4),
    "docs/architecture/لماذا-لا-خادم.md": ("historical", 2),
    "release-notes/v1_126.md": ("historical", 9),
    "site/data/releases.json": ("record", 2),
    "site/dev/decisions.md": ("historical", 2),
    "tests/meta/mutants/": ("fixture", 24),       # مجلّدٌ يُعَدّ جملةً: ‏`_url_allow_key`
    "urls.json": ("owner", 4),
}


# ما يُقرأ دائمًا: لو لم يُمسَح أحدُها فالمسحُ أعمى.
_URL_SENTINELS = ("urls.json", "product-overrides/product.json", "web/index.html",
                  "site/content/start.md", "extensions/mihrab-welcome/extension.js")


def _url_scan_files():
    """⇒ [مسارٌ نسبيّ] للملفّات المتتبَّعة وغيرِ المتجاهَلة، بلا اللقطة (منبعٌ خام) ولا الثنائيّات."""
    # ‏`git ls-files` وحده يعرف ما يُتتبَّع وما يُتجاهَل. وكان الفشلُ يرجع إلى مشيٍ على الشجرة لا
    # يقرأ `.gitignore`، فيعدّ تقاريرَ وسجلّاتٍ محلّيّة: على نسخة مطوّرٍ ‏4763 ملفًّا لا 663 (قِيس).
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard",
                            "-z"], cwd=ROOT, capture_output=True)
    except OSError as e:
        raise AssertionError("[URL-01] يحتاج git ليعرف ما يُتتبَّع وما يُتجاهَل: " + str(e))
    assert r.returncode == 0, ("[URL-01] يحتاج git ليعرف ما يُتتبَّع وما يُتجاهَل: "
                               + r.stderr.decode("utf-8", "replace").strip())
    paths = [p for p in r.stdout.decode("utf-8").split("\0") if p]
    return [p for p in paths if not p.startswith("tests/apply/snapshot/")]


def _url_allow_key(rel):
    """⇒ مفتاحُ `rel` في url_allowlist.json: ملفّاتُ سجلّ المُصابات مفتاحٌ واحدٌ هو مجلّدها."""
    return _MUTANTS_DIR + "/" if _in_mutants(rel) else rel


@check("نطاقاتُ المشروع لا تُكتَب إلّا في urls.json وقائمةِ سماحٍ معدودة [URL-01]",
       subject="urls.json", reads=["tests/static/url_allowlist.json"])
def _project_urls_single_source():
    """عناوينُ المشروع في `urls.json` وحده، فتغييرُ قيمةٍ فيه يغيّر وجهةَ ما يُبنى ويُنشَر.

    خادمُ `site` توقّف، فظهر أنّ النطاقَ مكتوبٌ في عشرات الملفّات: هويّةِ المنتج، وامتدادِ
    الترحيب، والمرقِّعات، وسكربتاتِ النشر، والموقع. فيُعَدّ كلُّ نطاقٍ للمشروع في المستودع،
    ويُقارَن عددُه في كلّ ملفٍّ بـ`tests/static/url_allowlist.json` **بالمساواة**: موضعٌ جديدٌ
    يحمرّ، وموضعٌ نُقل إلى الثوابت يحمرّ حتّى يُنقَص عددُه — فالقائمةُ لا تتّسع ولا تبلى صامتة.
    وفئةُ `mirror` (نصٌّ يُعرَض كما هو على GitHub) يُطلَب فيها أن يساوي كلُّ نطاقٍ قيمةً حاليّة.
    """
    urls_mod = _urls_mod()
    urls = urls_mod.load()          # يُفشِل على قيمةٍ مكسورة أو دائرةٍ أو مفتاحٍ مجهول

    # شاهدُ النمط نفسِه: ما يجب أن يُلتقَط وما يجب أن يُترَك.
    for s in ("https://" + "mihrab" + ".dev/x", "APP." + "MIHRAB" + ".DEV", "mihrab" + "\\.dev",
              "almihrab" + ".github.io/mihrab", "و" + "app." + "mihrab" + ".dev",
              "app\\." + "mihrab" + "\\.dev", "https://github.com/" + "almihrab" + "/mihrab.git",
              "(+" + "almihrab" + "/mihrab)", "https://{{uuid}}." + "mihrab-cdn" + ".net/out/",
              "x." + "MIHRAB-CDN" + ".NET", "mihrab-cdn" + "\\.net", "https://*." + "mihrab-cdn" + ".net",
              "https://*." + "mihrab" + ".dev", "{{uuid}}." + "mihrab" + ".dev", "و" + "mihrab" + ".dev"):
        assert _URL_DOMAIN.search(s), "النمطُ لا يلتقط " + repr(s) + " — الحارسُ أعمى [URL-01]"
    # والاسمُ كاملًا بفرعه، ولو هُرِّبت نقطتُه: النقطةُ قبل النطاق مقبولةٌ، فالنطاقُ وحده يُلتقَط
    # ويخفي فرعًا لا يقرؤه النمط.
    for s in ("app\\." + "mihrab" + "\\.dev", "x.app." + "mihrab" + ".dev"):
        hit = _URL_DOMAIN.search(s)
        assert hit and hit.group(0) == s, "النمطُ لا يلتقط الاسمَ كاملًا " + repr(s) + ": " + repr(hit and hit.group(0)) + " [URL-01]"
    for s in ("mihrab" + ".devx", "not" + "mihrab" + ".dev", "mihrab-dev", "almihrab" + "/mihrabx",
              "not" + "almihrab" + "/mihrab", "not" + "mihrab-cdn" + ".net", "mihrab-cdn" + ".network"):
        assert not _URL_DOMAIN.search(s), "النمطُ يلتقط " + repr(s) + " وليس نطاقًا لنا [URL-01]"

    allow = json.loads(_read(os.path.join(ROOT, "tests", "static", "url_allowlist.json")))["files"]
    for p, e in allow.items():
        # ‏`pending` كانت فئةَ نقلٍ مؤقّتة (الطلبات 1ب و1ج) وأُغلقت بنقل آخرِ مواضعها: لا تُفتَح ثانيةً
        # بابًا خلفيًّا لعنوانٍ جديد بوعدِ «سننقله لاحقًا».
        assert e.get("kind") != "pending", (
            "‏`pending` في url_allowlist.json: " + p + " — الفئةُ أُغلقت مع 1ج؛ اقرأ العنوانَ من urls.json "
            "أو صنِّفه بفئةٍ تصفه [URL-01]")
        assert e.get("kind") in _URL_KINDS and isinstance(e.get("count"), int) and e["count"] > 0, (
            "مدخلٌ غيرُ صالح في url_allowlist.json: " + p)
        assert (os.path.isdir if p == _url_allow_key(_MUTANTS_DIR + "/x") else os.path.isfile)(
                os.path.join(ROOT, *p.split("/"))), (
            "url_allowlist.json يسمّي ملفًّا أو مجلّدًا غائبًا: " + p + " — احذف مدخلَه [URL-01]")
    stale = sorted(set(_URL_ALLOW_FROZEN) - set(allow))
    assert not stale, ("‏`_URL_ALLOW_FROZEN` (‏tests/static/lint_checks/urls_json.py) يسمّي ما ليس في url_allowlist.json: " + " · ".join(stale)
                       + " — احذفه هنا أيضًا، وإلّا عاد الملفُّ بلا تعديلٍ مرئيّ [URL-01]")
    assert [p for p, e in allow.items() if e["kind"] == "owner"] == ["urls.json"], (
        "مالكُ العناوين في url_allowlist.json غيرُ urls.json وحده [URL-01]")
    for p, e in allow.items():
        fk = _URL_ALLOW_FROZEN.get(p)
        assert fk and e.get("kind") == fk[0] and isinstance(e.get("count"), int) and e["count"] == fk[1], (
            "مدخلُ url_allowlist.json ليس في القائمة المجمَّدة بفئته وعددِه: " + p + " " + repr(
                (e.get("kind"), e.get("count"))) + " والمجمَّدُ " + repr(fk)
            + " — نطاقٌ جديدٌ يُقرأ من urls.json؛ وإن كان سجلًّا حقًّا فأضِفه إلى `_URL_ALLOW_FROZEN` (‏tests/static/lint_checks/urls_json.py) [URL-01]")
    files = _url_scan_files()
    missing = [s for s in _URL_SENTINELS if s not in files]
    assert len(files) >= 300 and not missing, (
        "مسحُ [URL-01] لم يقرأ إلّا " + str(len(files)) + " ملفًّا، وغابت عنه: " + ", ".join(missing))

    # النطاقان القديمان ليسا وجهةً حاليّة: لا يُكتبان في مرآة.
    hosts = {re.match(r"https://([^/]+)", v).group(1).lower() for k, v in urls.items()
             if not k.startswith("legacy_")}
    hosts.add("/".join(urls["repo"].split("/")[3:5]).lower())     # ‏`<منظّمة>/<اسم>` من `repo`
    found, bad = {}, []
    for p in files:
        try:
            with open(os.path.join(ROOT, *p.split("/")), "rb") as f:
                b = f.read()
        except OSError:
            continue
        if b"\0" in b:
            continue
        try:
            text = b.decode("utf-8")
        except UnicodeDecodeError:
            continue
        hits = _URL_DOMAIN.findall(text)
        if hits:
            p = _url_allow_key(p)
            found[p] = found.get(p, 0) + len(hits)
            if allow.get(p, {}).get("kind") == "mirror":
                bad += [p + ": " + h + " ليس قيمةً حاليّة في urls.json" for h in hits
                        if h.lower().replace("\\", "") not in hosts]
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-o", "--exclude-standard", "-z"],
                           cwd=ROOT, capture_output=True, check=True)
        untracked = set(p for p in r.stdout.decode("utf-8").split("\0") if p)
    except (OSError, subprocess.CalledProcessError):
        untracked = set()
    for p in sorted(set(found) | set(allow)):
        n, m = found.get(p, 0), allow.get(p, {}).get("count", 0)
        if n != m:
            bad.append(p + (" (غيرُ متتبَّع — محلّيٌّ لا في CI)" if p in untracked else "") + ": " + str(n) + " موضعًا لنطاق المشروع والمسموحُ " + str(m)
                       + (" — اقرأ العنوانَ من urls.json (‏build/lib/urls.py)" if n > m
                          else " — أنقِص العددَ في tests/static/url_allowlist.json"))
    assert not bad, " ؛ ".join(bad[:8]) + (" …" if len(bad) > 8 else "") + " [URL-01]"


# ‏[URL-02] الملفّاتُ التي تحمل رموزَ عناوين (‏`@@مفتاح@@`)، وما يصيّرها قبل أن تُشحَن. رمزٌ في
# ملفٍّ لا يصيّره أحدٌ يصل المستخدمَ نصًّا مكانَ رابط — والبناءُ أخضر.
# صفحاتُ المحتوى: رابطُ محرابِ المتصفّح في ترويسة القيود، يصيّره المولِّدُ قبل التحليل.
_URL_SITE_CONTENT = (
    ("site/build.py", 'raw = render_urls(open(os.path.join(content_dir, fn), encoding="utf-8").read())'),
    ("site/sitegen/data.py", "return _URLS_MOD.render(text, URLS)"),
)


_URL_RENDERED = {
    "site/content/debug.md": _URL_SITE_CONTENT,
    "site/content/extensions.md": _URL_SITE_CONTENT,
    "site/content/folders.md": _URL_SITE_CONTENT,
    "site/content/git.md": _URL_SITE_CONTENT,
    "site/content/intellisense.md": _URL_SITE_CONTENT,
    "site/content/policies.md": _URL_SITE_CONTENT,
    "site/content/start.md": _URL_SITE_CONTENT,
    "site/content/terminal.md": _URL_SITE_CONTENT,
    "site/content/whats-new.md": _URL_SITE_CONTENT,
    # ودليلُ المساهم (‏`site/dev/`) يمرّ بالدالّة نفسِها (‏`_collect` في `build.py`): روابطُه إلى ملفّات المستودع.
    "site/dev/start.md": _URL_SITE_CONTENT,
    "site/dev/authoring.md": _URL_SITE_CONTENT,
    "site/dev/checks.md": _URL_SITE_CONTENT,
    "site/dev/deploy.md": _URL_SITE_CONTENT,
    "site/dev/decisions.md": _URL_SITE_CONTENT,
    # ملاحظاتُ الإصدار يبنيها المولِّدُ مُصيَّرةً؛ و`v1_126` سجلٌّ تاريخيٌّ حرفيّ (‏url_allowlist.json).
    "release-notes/v1_143.md": (
        ("site/sitegen/notes.py", "out[name] = render_urls(text)"),
        ("site/build.py", 'write(os.path.join(OUT, "notes", _name), _text)'),
    ),
    "product-overrides/product.json": (
        ("build/lib/urls.py", 'PRODUCT = os.path.join(ROOT, "product-overrides", "product.json")'),
        ("build/build.sh", 'urls.py" render "$_OVERRIDES_SRC" "$OVERRIDES"'),
        # والدمجان (‏ز-2 و`reforce_identity`) يقرآن المُصيَّرَ لا الخام.
        ("build/build.sh", 'OVERRIDES="$UP/.mihrab-product-overrides.json"'),
        # وبوّابةُ `assert_identity` على الشجرتين: رمزٌ باقٍ في المشحون يُجهض البناء.
        ("build/build.sh", "if grep -qE '@@[^@[:space:]]{1,40}@@' \"$_dir/product.json\"; then"),
    ),
    # ‏[UPD-02b] مفتاحا المحدِّث لويندوز: يُصيَّران في build.sh على كلّ منصّة، ويُدمَج المُصيَّرُ وحدَه.
    "product-overrides/product.win32.json": (
        ("build/build.sh", 'urls.py" render "$_WIN_UPDATER_SRC" "$WIN_UPDATER"'),
        ("build/build.sh", '"$_dir/product.json" "$WIN_UPDATER" > "$_dir/product.json.tmp"'),
        ("build/build.sh", "if grep -qE '@@[^@[:space:]]{1,40}@@' \"$_dir/product.json\"; then"),
    ),
    # ‏[NET-02] ملفُّ الاتّصالات لا يُشحَن: يصيّر رموزَه كلُّ من يقرؤه قبل أن يعرض عنوانًا أو يقيسه.
    "network.json": (
        ("tests/static/lint_checks/network_json.py", "N.shape_problems(N.load(), render=_urls_mod().render)"),
    ),
    "extensions/language-pack-ar/translations/main.i18n.json": (
        ("build/build.sh", 'urls.py" render "$_I18N_MAIN" "$_I18N_MAIN"'),
        # الإبرةُ تبدأ من مسار الترجمة: سطرُ التصيير وحده يتكرّر (‏package.json يُصيَّر أعلاه).
        ("build/dev_sync.py", 'i18n = os.path.join(dst, "translations", "main.i18n.json")\n'
         '            with open(i18n, encoding="utf-8", newline="") as f:\n'
         '                text = urls.render(f.read())'),
    ),
    # رابطُ المستودع (‏`repository.url`) في كلّ امتدادٍ للدار: يُصيَّر في المرحلة وفي مزامنة التطوير.
    **{"extensions/%s/package.json" % _e: (
        ("build/build.sh", 'urls.py" render "$_dst/package.json" "$_dst/package.json"'),
        ("build/dev_sync.py", 'pkg_json = os.path.join(dst, "package.json")\n        if os.path.isfile(pkg_json):\n            with open(pkg_json, encoding="utf-8", newline="") as f:\n                text = urls.render(f.read())'),
    ) for _e in ("mihrab-icons", "mihrab-shell", "mihrab-themes", "mihrab-welcome")},
    # ‏[TAR-01] فحصُ الحاجز في `bin/mihrab` من أرشيف لينكس: يُصيَّر ثمّ يُدرَج المُصيَّرُ وحدَه، و`stage_linux_tar`
    # تقف على رمزٍ باقٍ.
    "build/lib/tar_sandbox_check.sh": (
        ("build/package_assets.sh", 'urls.py" render "$HERE/build/lib/tar_sandbox_check.sh" "$TAR_CHECK"'),
        ("build/package_assets.sh", 'stage_linux_tar "$OUT" "$TAR_STAGE" "$TAR_CHECK"'),
    ),
    # ‏[T238] ‏`اقرأني.txt` في مجلّد أرشيف لينكس: يُصيَّر ثمّ يُكتب في النسخة باسم الأرشيف، و`readme_linux_tar`
    # تقف على رمزٍ باقٍ.
    "build/lib/tar_readme.txt": (
        ("build/package_assets.sh", 'urls.py" render "$HERE/build/lib/tar_readme.txt" "$TAR_README"'),
        ("build/package_assets.sh", 'readme_linux_tar "$TAR_README" "$TAR_STAGE"'),
    ),
    # ‏[WEB-13] ووجهةُ إطارات الـwebview في boot.js من `webview`: يُصيَّر مع الصفحة (‏`PAGE_FILES`).
    "web/boot.js": (
        ("build/patch_web_host.py", 'PAGE_FILES = ("index.html", "boot.js", "boot-early.js")'),
        ("build/patch_web_host.py", "return urls.render(f.read()).encode(\"utf-8\")"),
    ),
    "web/index.html": (
        ("build/patch_web_host.py", "return urls.render(f.read()).encode(\"utf-8\")"),
        # و`apply` يكتب المُصيَّر: ‏`verify` وحده يستعمل `_page_bytes` فتبقى الإبرةُ الأولى لو نُسخ خامًا.
        ("build/patch_web_host.py", "_write_atomic(os.path.join(web, name), _page_bytes(name))"),
    ),
}


# ما يصف الرمزَ أو يختبره ولا يُشحَن: المصدرُ نفسُه ومحمِّلُه وحرّاسُه.
# شكلُ الرمز لا صيغتُه الصارمة (‏`urls.TOKEN`): ‏`@@site|host@@` أو `@@Site@@` لا يطابق الصارمة، فلا
# يمرّ على التصيير ولا يراه كنسٌ بها — ويُشحَن نصًّا.
_URL_TOKEN_SHAPE = re.compile(r"@@[A-Za-z_]+(?:\|[A-Za-z_]+)?@@")


# رموزُ تغليف المنبع نفسِه، لا رموزُ عناوين: يصيّرها gulpfile.vscode.ts لا build.sh (‏`@@VERSIONFOLDER@@` في
# بلاطة قائمة ابدأ ⇐ ‏`replace('@@VERSIONFOLDER@@', …)`). بالاسم وبالملفّ الذي يمرّ على gulp، فرمزُ عنوانٍ جديد
# لا يختبئ بينها، ولا يُشحن الرمزُ نصًّا من ملفٍّ لا يصيّره أحد.
_UPSTREAM_PLACEHOLDERS = {
    "assets/branding/windows/VisualElementsManifest.xml": frozenset({"@@VERSIONFOLDER@@"}),  # يصيّره gulpfile
    "assets/branding/README.md": frozenset({"@@VERSIONFOLDER@@"}),        # يصفه للمساهم
    "tests/bundle/check_injected.py": frozenset({"@@VERSIONFOLDER@@"}),   # يقارن ما بعده في البلاطة المشحونة
    # يبني به اختبارُ مِجَسّ البلاطة حزمًا وهميّةً مصيَّرةً وغيرَ مصيَّرة [TST-04]
    "tests/static/lint_checks/tests/bundle/check_injected.py": frozenset({"@@VERSIONFOLDER@@"}),
    # يشترطه في مصدر البلاطة ويختبر مساعدَها بحذفه [L0-7]
    "tests/static/lint_checks/assets/branding/windows/VisualElementsManifest_xml.py": frozenset({"@@VERSIONFOLDER@@"}),
}


_URL_TOKEN_DESCRIBERS = ("urls.json", "build/lib/urls.py", "tests/static/test_urls.py",
                         "tests/static/lint_checks/urls_json.py",
                         "tests/static/lint_checks/web/index_html.py",
                         "tests/static/lint_checks/build/patch_policy_links.py",
                         "tests/static/lint_checks/extensions/mihrab_welcome/extension_js.py")   # وسجلُّ المُصابات كلُّه: ‏`_in_mutants`


@check("رموزُ العناوين في ملفّاتٍ معدودةٍ يصيّرها البناء [URL-02]",
       subject="urls.json", reads=["site/build.py", "site/sitegen/data.py", "site/sitegen/notes.py", "build/lib/urls.py", "build/build.sh", "build/dev_sync.py", "build/patch_web_host.py", "tests/static/lint_checks/network_json.py"])
def _url_tokens_rendered():
    """‏[URL-02] الرمزُ (‏`@@site@@docs/`) وعدٌ بأن يصير عنوانًا قبل أن يراه أحد. ووعدٌ بلا موضعِ
    تصييرٍ يُشحَن كما هو: ملفٌّ جديدٌ يحمل رمزًا ولا خطوةَ تصيّره، أو خطوةٌ حُذفت.

    فيُقاس: (1) لا رمزَ إلّا في ملفٍّ مسجَّلٍ في `_URL_RENDERED` (أو ملفٍّ يصف الرمزَ نفسَه)؛
    (2) كلُّ مسجَّلٍ يحمل رمزًا (سجلٌّ لا يبلى)، ويُصيَّر بلا خطأ — فالمفتاحُ المكتوبُ خطأً
    يحمرّ هنا لا في بناءٍ بعد ساعة؛ (3) موضعُ تصييره موصولٌ في شيفرته.
    """
    urls_mod = _urls_mod()
    found = {}
    for rel in _url_scan_files():
        if rel in _URL_TOKEN_DESCRIBERS or _in_mutants(rel):
            continue
        try:
            text = _read(os.path.join(ROOT, *rel.split("/")))
        except (OSError, UnicodeDecodeError):
            continue
        toks = [t for t in _URL_TOKEN_SHAPE.findall(text) if t not in _UPSTREAM_PLACEHOLDERS.get(rel, ())]
        if toks:
            found[rel] = toks
    stray = sorted(set(found) - set(_URL_RENDERED))
    assert not stray, (
        "رمزُ عنوانٍ في ملفٍّ لا يصيّره البناء: " + " · ".join(r + " (" + " ".join(sorted(set(found[r]))) + ")" for r in stray)
        + " — يُشحَن `@@…@@` نصًّا. صيِّره وسجِّله في `_URL_RENDERED` (‏tests/static/lint_checks/urls_json.py)، أو اقرأ القيمةَ "
        "من urls.py. وإن كان رمزًا منبعيًّا يقصده الملفّ (‏`@@VERSIONFOLDER@@` مثلًا) فأعفِه باسمه في "
        "`_UPSTREAM_PLACEHOLDERS` (‏tests/static/lint_checks/urls_json.py) [URL-02]")
    stale = []
    for rel, toks in _UPSTREAM_PLACEHOLDERS.items():
        path = os.path.join(ROOT, *rel.split("/"))
        text = _read(path) if os.path.isfile(path) else ""
        stale += [f"{rel} ({t})" for t in sorted(toks) if t not in text]
    assert not stale, (
        "إعفاءٌ في `_UPSTREAM_PLACEHOLDERS` (‏tests/static/lint_checks/urls_json.py) لرمزٍ ليس في ملفّه: " + " · ".join(stale)
        + " — احذفه، وإلّا مرّ الرمزُ إن عاد إلى الملفّ لغير ما أُعفي له [URL-02]")
    for rel, sites in _URL_RENDERED.items():
        assert found.get(rel), (
            rel + " مسجَّلٌ في `_URL_RENDERED` (‏tests/static/lint_checks/urls_json.py) ولا رمزَ فيه — سجلٌّ يبلى يُعفي ما لا يعرفه [URL-02]")
        try:
            urls_mod.render(_read(os.path.join(ROOT, *rel.split("/"))))
        except urls_mod.UrlsError as e:
            raise AssertionError(rel + ": " + str(e) + " [URL-02]")
        for src, needle in sites:
            assert needle in _read(os.path.join(ROOT, *src.split("/"))), (
                rel + " لا يُصيَّر في " + src + " (لا `" + needle + "`) — يُشحَن خامًا [URL-02]")


@check("روابطُ المستودع المُصيَّرةُ تحت `repo` من urls.json [URL-02]",
       subject="urls.json", reads=["product-overrides/product.json", "web/index.html"])
def _repo_links_resolve_to_repo():
    """‏`@@site@@` مكانَ `@@repo@@` مفتاحٌ صحيح: يُصيَّر بلا خطأ فلا يراه [URL-02]، ولا نطاقَ
    حرفيًّا فلا يعدّه [URL-01] — ويصل المستخدمَ رابطٌ إلى غير المستودع. فيُقاس المُصيَّرُ بقيمته."""
    urls_mod = _urls_mod()
    repo = urls_mod.load()["repo"]
    prod = _product()
    for k, tail in (("reportIssueUrl", "/issues/new"), ("requestFeatureUrl", "/issues/new"),
                    ("licenseUrl", "/blob/main/LICENSE"), ("releaseNotesUrl", "/releases")):
        assert prod.get(k) == repo + tail, (
            "‏`" + k + "` المُصيَّرُ ليس تحت `repo`: " + repr(prod.get(k)) + " لا " + repr(repo + tail) + " [URL-02]")
    web = urls_mod.render(_read(os.path.join(ROOT, "web", "index.html")))
    assert 'href="' + repo + '"' in web, (
        "رابطُ «المستودع» في web/index.html المُصيَّر ليس تحت `repo`: لا `href=\"" + repo + "\"` [URL-02]")
    for e in ("mihrab-icons", "mihrab-shell", "mihrab-themes", "mihrab-welcome"):
        got = json.loads(urls_mod.render(_read(os.path.join(ROOT, "extensions", e, "package.json"))))
        url = (got.get("repository") or {}).get("url")
        assert url == repo + ".git", (
            "‏`repository.url` في " + e + "/package.json المُصيَّر ليس تحت `repo`: " + repr(url) + " [URL-02]")


@check("مراجعُ المستودع كلُّها على المنظّمة الحاليّة [ORG-01]",
       subject="urls.json", reads=["product-overrides/product.json"])
def _repo_references_are_current():
    """مراجعُ المستودع نُقلت آليًّا عبر الشجرة — ولا شيءَ يمنع بقاءَ واحد.

    ‏**ولا عددَ مكتوبًا هنا عمدًا.** كُتب أوّلًا «أربعةٌ وثلاثون مرجعًا في سبعةَ عشرَ
    ملفًّا»، فانحرف بعد ثلاثة إيداعاتٍ بلا أن يحمرّ شيء: رقمٌ في نثرٍ لا يحرسه
    حارسٌ يكذب في صمت. والعددُ المقيسُ هو `seen_new` أدناه، وحدُّه الأدنى مرسًى
    حقيقيّ.

    والمراجعُ ليست روابطَ توثيقٍ فقط: أربعةٌ منها في `product-overrides/product.json`
    تصل المستخدمَ في «أبلغ عن مشكلة» و«الترخيص»، واثنان في بيانات ملفّات ويندوز
    التي **تُطبَع في ثنائيّاتٍ موقَّعة**. ومرجعٌ بائتٌ واحدٌ يعمل اليومَ (‏GitHub
    يحوّل بعد النقل) ويسقط يومَ يُعاد استعمالُ الاسم القديم لشيءٍ آخر.

    والفحصُ يقيس **الشجرةَ المتعقَّبة** لا القرصَ: السجلّاتُ ومخرَجاتُ البناء تحوي
    نسخًا قديمةً بحكم كونها لقطاتٍ لما مضى.
    """
    import subprocess
    _repo = _urls_mod().load()["repo"]
    _canon = re.fullmatch(r"https://github\.com/([A-Za-z0-9_.-]+)/mihrab", _repo)
    assert _canon, "‏`repo` في urls.json ليس `https://github.com/<منظّمة>/mihrab`: " + _repo
    ORG = _canon.group(1)
    NEW = ORG + "/mihrab"
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT,
                             capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        raise AssertionError(f"تعذّر سردُ الملفّات المتعقَّبة: {e}")
    assert out.returncode == 0, "‏git ls-files فشل — لا يمكن قياسُ الشجرة المتعقَّبة"
    tracked = [n.decode("utf-8") for n in out.stdout.split(b"\0") if n]
    assert tracked, "لا ملفّاتٍ متعقَّبة — الحارسُ يقيس الهواء"

    # **سجلُّ المُصابات مستثنًى ببادئته** (‏`_in_mutants`): هو بحكم وظيفته مخزنُ أعطابٍ مقصودة —
    # مُصابُ `org-reference-foreign` يحمل منظّمةً غريبةً عمدًا كي يُزرَع. ومسحُه يجعل
    # الحارسَ يبلّغ عن الأداة التي تحرسه. (أُوقِع فعلًا: احمرّ على شجرةٍ سليمةٍ
    # فأسقط ثمانيةَ مُصاباتٍ أخرى معه.)

    # ── ومنظّمةٌ **ثالثة** لا تمرّ ──
    # الفحصُ كان يعرف اسمين: السابقَ فيحمرّ عليه، والحاليَّ فيعدّه. ومرجعٌ إلى
    # منظّمةٍ ثالثةٍ — خطأُ طباعة، أو اسمٌ جُرِّب ثمّ تُرك — لا هو القديمُ ولا
    # الجديد، فكان يمرّ أخضر. قِيس فعلًا: مرجعٌ كاملٌ إلى `mihrab-org` (منظّمةٌ
    # **غيرُ مسجَّلةٍ** على GitHub، أي اسمٌ يستطيع أيُّ أحدٍ تسجيلَه) عاش في
    # تعليقٍ والحارسُ أخضر. فيُقاس **كلُّ** مرجعٍ على شكل «github.com/‹منظّمة›/mihrab»
    # و«‹منظّمة›.github.io/mihrab»، والمنظّمةُ المعتمَدةُ **تُقرأ من `repo` في urls.json
    # لا تُكتَب هنا** [URL-01]. وما يصل المستخدمَ في «أبلغ عن مشكلة» يُقاس مُصيَّرًا تحتها.
    _issue = _product().get("reportIssueUrl", "")
    assert _issue.startswith(_repo + "/"), (
        f"‏`reportIssueUrl` المُصيَّرُ ليس تحت `repo` من urls.json: {_issue}")
    _org_pats = (
        re.compile(r"github\.com/([A-Za-z0-9_.-]+)/mihrab(?![A-Za-z0-9_-])"),
        re.compile(r"(?<![A-Za-z0-9_.-])([A-Za-z0-9-]+)\.github\.io/mihrab(?![A-Za-z0-9_-])"),
    )
    foreign = []

    seen_new = 0
    for rel in tracked:
        if _in_mutants(rel):
            continue
        f = os.path.join(ROOT, rel.replace("/", os.sep))
        if not os.path.isfile(f):
            continue
        try:
            text = _read(f)
        except (UnicodeDecodeError, OSError):
            continue  # ثنائيّ
        seen_new += text.count(NEW)
        for _pat in _org_pats:
            for i, line in enumerate(text.splitlines(), 1):
                for _m in _pat.finditer(line):
                    if _m.group(1) != ORG:
                        foreign.append(f"{rel}:{i} ← {_m.group(1)}")

    assert not foreign, (
        "مرجعٌ إلى المستودع على منظّمةٍ **ليست** منظّمتَه (" + ORG + "):\n       "
        + "\n       ".join(foreign[:20])
        + "\n       اسمٌ غيرُ مسجَّلٍ يستطيع أيُّ أحدٍ تسجيلَه ثمّ رفعَ أرشيفٍ بالاسم "
        "المتوقَّع. بدِّله إلى " + NEW + " أو اكتبه مقطوعًا إن كان مثالًا.")
    # تفعيلٌ موجب: لو زالت المراجعُ كلُّها لمرّ الفحصُ أخضرَ بلا معنى. والمراجعُ الحرفيّةُ
    # قلّت إلى ما يعدّه [URL-01] (المصدرُ نفسُه، وسجلٌّ، ومرآة): ثلاثةٌ حدٌّ أدنى.
    assert seen_new >= 3, (
        f"لم يُرَ إلّا {seen_new} مرجعًا لـ{NEW} — إمّا أنّ الاسمَ تغيّر (فيُحدَّث "
        f"الحارس) أو أنّ المراجعَ زالت. لا يُترَك أخضرَ فارغًا.")
