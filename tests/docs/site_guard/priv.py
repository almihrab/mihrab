# -*- coding: utf-8 -*-
"""دعوى الخصوصيّة وما يكذّبها في المخرَج [PRIV-01/02]، وصفحةُ الخصوصيّة [PRIV-03] وفقرتُها الإنجليزيّة [PRIV-04].

أقسامُ `main()` القديمة بنصّها، بترتيبها في `check_site.py` (‏`SECTIONS`)."""
from .core import *  # noqa: F401,F403

# الوسومُ التي تحرسها أقسامُ هذه الوحدة، بما يمسكه كلٌّ منها — منها يُولَّد جدولُها في
# `site/dev/checks.md` (‏`python tests/docs/check_site.py --list`)، ويحرس التطابقَ [GRD-03].
TAGS = {
    "PRIV-01": "دعوى خصوصيّةٍ في الصفحة الأولى أوسعَ ممّا يُبرهَن عليه",
    "PRIV-02": "كلمةً من معجم المراقبة أو ملفّات تعريف الارتباط في نصّ أيّ صفحةٍ خارج الجملة المضبوطة — ولو فعلًا عاديًّا، فأعِد الصياغة —، أو JS يكتب على جهاز الزائر أو يبلّغ أصلًا آخر، أو مفتاحَ `localStorage` غيرَ مفتاحَي التفضيل",
    "PRIV-04": "فقرةً إنجليزيّةً (للحاسوب أو لأندرويد) غائبةً من رأس صفحة الخصوصيّة، أو بلا `lang=\"en\" dir=\"ltr\"`، أو بعد أوّل قسم؛ أو بلا رابط `network.json` الذي يذكره المتنُ العربيّ أو برابطٍ غيرِه؛ أو بلا «we know» و«we did not»، أو بدعوى اكتمال (all/every … connections، أو complete list أو full list، أو everything) لا يتبعها «we know»",
    "PRIV-03": "صفحةَ خصوصيّةٍ غائبةً، أو اتّصالًا من `network.json` غائبًا عن قسم صنفه، أو نصَّ `what`/`when`/`operator`/`gap` أو رابطَ سياسةٍ أو طريقةَ إيقافٍ ناقصًا منه، أو «قيس إيقافُه» بلا `off.measured_alone` (أو غائبًا معه)، أو إيقافًا لم يُقَس لا تقول الصفحةُ ذلك، أو قسمَ «ما لم يُقَس» غائبًا، أو قسمَ «تطبيق أندرويد» ناقصًا ممّا يطلبه Google Play (ما يصلنا والحفظُ والحمايةُ والوصولُ والحذفُ ومن يُسأل) أو من حدود قياسه، أو رأسَ صفحةٍ لا يحيل إليه بالعربيّة والإنجليزيّة، أو دعوى اكتمال («كلُّ الاتّصالات»)؛ وتذييلًا أو قسمَ «الخصوصيّة» في التنزيل أو سياسةَ توقيعٍ بلا إحالةٍ إليها، أو قسمَ التنزيل لا يسمّي اتّصالًا يقع بلا طلب",
}

def s06_priv01_claim(c):
    _c = vars(c)
    if "home" in _c:
        home = _c['home']
    # ── [PRIV-01] ⭐ دعوى الخصوصيّة مضبوطةٌ بقدرِ ما يُبرهَن عليه ───────────
    # جملةُ خصوصيّةٍ تكذب أسوأُ من غيابها: «بلا تتبّع» مجرّدةً أوسعُ ممّا نبرهن
    # عليه — الخادمُ يكتب سجلَّ طلباتٍ فيه عنوانُ من طلب. فالدعوى ضُيِّقت إلى ما
    # يُفحَص في الصفحة نفسِها: لا كعكةَ ولا سكربتَ في هذه الصفحة.
    if "بلا حساب، وبلا تتبّع." in home:
        bad("[PRIV-01] الصفحةُ الأولى تُعلن «بلا تتبّع» مجرّدةً — دعوى أوسعُ ممّا "
            "يُبرهَن عليه: الخادمُ يكتب سجلَّ طلباتٍ فيه عنوانُ من طلب. الصيغةُ "
            "المضبوطةُ تحدّد ما يُفحَص في هذه الصفحة: لا كعكةَ ولا سكربتَ تتبّع")
    if "وبلا كعكةٍ ولا سكربتِ تتبّعٍ في هذه الصفحة" not in home:
        bad("[PRIV-01] الصفحةُ الأولى بلا الدعوى المضبوطة — وهي التي تُفحَص فعلًا "
            "بحارسِ «لا سكربتَ داخليًّا في مخرَج الموقع»")


def s07_priv02_claim_and_output(c):
    # ── [PRIV-02] لا دعوى خصوصيّةٍ إلّا المضبوطة، ولا ما يكذّبها في المخرَج ──
    # ‏[PRIV-01] يطابق جملةً واحدةً حرفيًّا، فكانت تمرّ (قِيس بالزرع): دعوى عامّةٌ **بجانب**
    # المضبوطة («… في هذه الصفحة. ولا نتتبّعك أبدًا.»)، وكعكةٌ تُكتب في site.js تكذّب
    # «بلا كعكة» نفسَها. فيُقاس الطرفان: كلُّ ذكرٍ للتتبّع أو الكعكة في نصّ **أيّ** صفحةٍ
    # خارجَ الجملة المضبوطة عطب، وJS المخرَج لا يكتب كعكةً ولا يبلّغ أصلًا آخر، و
    # `localStorage` لمفتاحَي التفضيل وحدَهما (السمةُ والنظام: اختيارٌ لا هويّة).
    _PRIV_OK = "بلا حساب، وبلا كعكةٍ ولا سكربتِ تتبّعٍ في هذه الصفحة"
    _PRIV_WORD = re.compile(r"[نيت]?تتب[ً-ْ]*ع|كعك|كوكي|cookie", re.I)
    for _pf in sorted(glob.glob(os.path.join(OUT, "**", "*.html"), recursive=True)):
        with open(_pf, encoding="utf-8") as _pff:
            _pt = re.sub(r"<(script|style)\b.*?</\1>", " ", _pff.read(), flags=re.S)
        _pt = _html.unescape(re.sub(r"<[^>]+>", " ", _pt)).replace(_PRIV_OK, " ")
        _pt = " ".join(_pt.split())
        for _pm in _PRIV_WORD.finditer(_pt):
            bad("[PRIV-02] %s يذكر «%s» خارج الدعوى المضبوطة: «…%s…»"
                % (os.path.relpath(_pf, OUT).replace(os.sep, "/"), _pm.group(0),
                   _pt[max(0, _pm.start() - 40):_pm.end() + 40]))
    _PRIV_KEYS = {"mihrab-docs-theme", "mihrab-docs-platform"}
    # مضيفُ الموقع من urls.json (‏`site`) — المستثنى الوحيدُ من «عنوانٍ مطلقٍ إلى أصلٍ آخر».
    _site_host = URLS["site"].split("//", 1)[1].split("/", 1)[0]
    for _jf in sorted(glob.glob(os.path.join(OUT, "assets", "*.js"))):
        with open(_jf, encoding="utf-8") as _jff:
            _jt = _jff.read()
        _jn = "assets/" + os.path.basename(_jf)
        for _pat, _why in ((r"document\.cookie", "يكتب كعكةً أو يقرؤها"),
                           (r"navigator\.sendBeacon|new\s+Image\s*\(|XMLHttpRequest|WebSocket|EventSource",
                            "يبلّغ بقناةٍ غيرِ `fetch` النسبيّ"),
                           (r"""["'`](?:https?:)?//(?!""" + re.escape(_site_host) + r"""[/"'`])""",
                            "فيه عنوانٌ مطلقٌ إلى أصلٍ آخر")):
            for _jm in re.finditer(_pat, _jt):
                bad("[PRIV-02] %s %s: «%s»" % (_jn, _why, _jt[_jm.start():_jm.start() + 60].split("\n")[0]))
        for _km in re.finditer(r"""localStorage\.setItem\(\s*['"]([^'"]*)['"]""", _jt):
            if _km.group(1) not in _PRIV_KEYS:
                bad("[PRIV-02] %s يحفظ في localStorage مفتاحًا غيرَ التفضيلَين: %r" % (_jn, _km.group(1)))


# ═════════════════════ صفحةُ الخصوصيّة [PRIV-03] ═════════════════════
# النصوصُ منسوخةٌ هنا عمدًا لا مستورَدةً من المولِّد (‏`site/sitegen/privacy.py`): الحارسُ يقيس ما يُنشر.
_PV_SECTIONS = {"automatic": "ما يتّصل دون أن تطلبه", "after_consent": "ما يتّصل بعد إذنك",
                "on_request": "ما يتّصل حين تطلبه"}
_PV_MEASURED = "قيس إيقافُه (والبقيّةُ مطفأة)"
_PV_PLATFORMS = {"win": "ويندوز", "mac": "ماك", "linux": "لينكس"}
# حدودُ ما قيس بنصّها: الاتّجاهُ الذي لم يُقَس (‏NET-SOLO)، ونفيُ الاكتمال.
_PV_LIMITS = ("إطفاءُ مفتاحٍ واحدٍ والبقيّةُ تعمل: ما قيس هو كلُّ مفتاحٍ عنده «قيس إيقافُه» وحدَه يعمل والبقيّةُ مطفأة، لا هو وحدَه مطفأ.",
              "لا ضمانٌ أنّها كلُّ شيء")
_PV_ANDROID = ("لا يرسل التطبيقُ إلينا شيئًا من تلقاء نفسه.", "وترى Google محاولةَ الاتّصال", "ما يبقى على هاتفك:", "كيف يُحمى:", "ما يصل إليه من هاتفك:", "والحافظةُ", "ما نعرفه ممّا يتّصل دون أن تطلبه:", "content-autofill.googleapis.com", "الحذف:", "من تسأل:",
               "ما لم يُقَس: هاتفٌ حقيقيّ")
# دعوى «في كلّ بناءٍ لويندوز x64» يصدّقها هذا السطرُ في build-matrix.yml وحدَه.
_PV_CI_CLAIM = "في كلّ بناءٍ لويندوز x64"
_PV_CI_STEP = "node tests/runtime/network.live.mjs --exe "
_PV_CI_SCEN = "--only default,off"


def _pv_platforms(plats):
    if set(plats) == set(_PV_PLATFORMS):
        return "ويندوز وماك ولينكس"
    names = [_PV_PLATFORMS[p] for p in plats]
    return names[0] + " وحدَه" if len(names) == 1 else " و".join(names)
_PV_HARAKAT = re.compile(r"[ً-ْ‌-‏]")


def _pv_text(fragment):
    t = _html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    return " ".join(t.split())


def _pv_blocks(main, tag):
    """{نصُّ العنوان: ما بعده حتّى العنوانِ التالي من رتبته أو أعلى}."""
    stop = "h2" if tag == "h2" else "h[23]"
    out = {}
    for m in re.finditer(r"<%s[^>]*>(.*?)</%s>" % (tag, tag), main, re.S):
        rest = main[m.end():]
        n = re.search(r"<%s[\s>]" % stop, rest)
        out[_pv_text(m.group(1))] = rest[:n.start()] if n else rest
    return out


def s53_priv03_privacy_page(c):
    """صفحةُ الخصوصيّة من network.json، وإحالتُها من التنزيل والتذييل وسياسةِ التوقيع"""
    # ── [PRIV-03] كلُّ اتّصالٍ في network.json في قسم صنفه بنصّه، و«مقيس» حيث قيس وحدَه ──
    # شرطُ SignPath سياسةُ خصوصيّةٍ تصف ما ينقله البرنامج وسياساتِ الأطراف الأخرى. والصفحةُ تُولَّد من
    # network.json، فتُقاس به: اتّصالٌ أو فجوةٌ أو رابطُ سياسةٍ يسقط من المخرَج عطب، و«قيس إيقافُه»
    # بلا `off.measured_alone` ادّعاءٌ لم يُقَس.
    rel = "privacy/index.html"
    need(os.path.isfile(os.path.join(OUT, rel)), "[PRIV-03] لا صفحةَ %s في المخرَج" % rel)
    page = read(rel)
    main = page[page.find("<main"):page.find("</main>")]
    check("<h1>سياسة الخصوصيّة</h1>" in main, "[PRIV-03] صفحةُ الخصوصيّة بلا عنوانها")
    with open(os.path.join(ROOT, "network.json"), encoding="utf-8") as f:
        net = json.load(f)
    sections = _pv_blocks(main, "h2")
    # كلُّ قسمِ صنفٍ يحوي عناوينَ صنفه بالضبط: لا اتّصالَ في قسمين، ولا كتلةَ لا يقابلها اتّصال.
    for cls, head in _PV_SECTIONS.items():
        want = sorted(x["title"] for x in net["connections"] if x["class"] == cls)
        got = sorted(_pv_blocks(sections.get(head, ""), "h3"))
        check(got == want, lambda: "[PRIV-03] عناوينُ قسم «%s» %s لا عناوينُ صنفه %s" % (head, got, want))
    render = lambda u: urls_mod().render(u, URLS)  # noqa: E731
    for c_ in net["connections"]:
        head = _PV_SECTIONS[c_["class"]]
        sec = sections.get(head, "")
        check(sec, "[PRIV-03] لا قسمَ «%s» لـ%s" % (head, c_["id"]))
        block = _pv_blocks(sec, "h3").get(c_["title"])
        check(block is not None, "[PRIV-03] %s («%s») غائبٌ عن قسم «%s»" % (c_["id"], c_["title"], head))
        text = _pv_text(block or "")
        for field in ("what", "when", "operator", "gap"):
            if c_.get(field):
                check(" ".join(c_[field].split()) in text,
                      "[PRIV-03] %s: نصُّ %s غائبٌ عن قسمه أو مغيَّر" % (c_["id"], field))
        for o in c_["origins"] + c_.get("redirects", []):
            host = render(o).split("//", 1)[-1].split("/", 1)[0]
            check(re.search(r"<code[^>]*>%s</code>" % re.escape(host), block or ""),
                  "[PRIV-03] %s: المضيفُ %s (إلى من) غائبٌ عن قسمه" % (c_["id"], host))
        check("على: " + _pv_platforms(c_["platforms"]) in text,
              "[PRIV-03] %s: منصّاتُه (%s) غائبةٌ أو مغيَّرة" % (c_["id"], "، ".join(c_["platforms"])))
        hrefs = set(re.findall(r'href="([^"]*)"', block or ""))
        for p in c_["policies"]:
            check(p in hrefs, "[PRIV-03] %s: رابطُ السياسة %s غائب" % (c_["id"], p))
        off = c_.get("off") or {}
        # الإعدادُ وقيمتُه في الجملة نفسِها: قيمةٌ في مكانٍ واسمٌ في آخر لا يوقفان شيئًا.
        want = (["اضبط %s على %s" % (off["setting"], json.dumps(off["value"], ensure_ascii=False))] if "setting" in off
                else [off[k] for k in ("answer", "action") if k in off])
        for w in want:
            check(w in text, "[PRIV-03] %s: طريقةُ الإيقاف (%s) غائبة" % (c_["id"], w))
        measured = off.get("measured_alone")
        if measured:
            check(_PV_MEASURED in text and ("في البناء %s،" % measured) in text,
                  "[PRIV-03] %s: ‏off.measured_alone = %s ولا يقول قسمُه «%s» بالبناء" % (c_["id"], measured, _PV_MEASURED))
            check("لم يُقَس" not in text, "[PRIV-03] %s: قسمُه يقول «مقيس» و«لم يُقَس» معًا" % c_["id"])
        else:
            check(_PV_MEASURED not in text,
                  "[PRIV-03] %s يقول «%s» بلا off.measured_alone — ادّعاءٌ لم يُقَس" % (c_["id"], _PV_MEASURED))
            if c_["class"] != "on_request":
                check("لم يُقَس" in text, "[PRIV-03] %s: إيقافُه لم يُقَس والصفحةُ لا تقول ذلك" % c_["id"])
    whole = _pv_text(main)
    check(net["every_connection"] in whole, "[PRIV-03] ما يكشفه كلُّ اتّصال (‏every_connection) غائب")
    limits = _pv_blocks(main, "h3").get("ما لم يُقَس")
    check(limits is not None, "[PRIV-03] صفحةُ الخصوصيّة بلا «ما لم يُقَس»")
    # وما ليس اتّصالًا: كلُّ مدخلٍ باسمه وسببه، فبندٌ بسببه وحده لا يُعرف عمّ يتكلّم.
    nc = _pv_text(sections.get("عناوين لا يتّصل بها محراب", ""))
    for i, n in enumerate(net["not_connections"]):
        check("%s: %s" % (n["title"], n["why"]) in nc,
              "[PRIV-03] not_connections[%d] («%s») غائبٌ عن «عناوين لا يتّصل بها محراب» باسمه وسببه" % (i, n["title"]))
    for line in _PV_LIMITS:
        check(line in _pv_text(limits or ""), "[PRIV-03] «ما لم يُقَس» بلا «%s»" % line)
    # وتطبيقُ أندرويد: ما يطلبه Google Play من سياسة خصوصيّة، ولا يُحذف منه بندٌ ولا حدُّ ما قيس.
    android = sections.get("تطبيق أندرويد", "")
    for line in _PV_ANDROID:
        check(line in _pv_text(android), "[PRIV-03] «تطبيق أندرويد» بلا «%s»" % line)
    for href in ("https://policies.google.com/privacy", URLS["repo"].rstrip("/") + "/issues/new"):
        check('href="%s"' % href in android, "[PRIV-03] «تطبيق أندرويد» لا يحيل إلى %s" % href)
    aid = re.search(r'<h2[^>]*id="([^"]+)"[^>]*>(?:(?!</h2>).)*تطبيق أندرويد', main, re.S)
    top = main[:main.find("<details")]
    check(aid and top.count('href="#%s"' % aid.group(1)) == 2, "[PRIV-03] رأسُ الصفحة لا يحيل إلى «تطبيق أندرويد» بالعربيّة والإنجليزيّة")
    # المولِّدُ يكتب الدعوى دائمًا؛ فغيابُها تغييرٌ في نصّها يُسقط ربطَها بالخطوة صامتًا لو كان الفحصُ مشروطًا بها.
    check(_PV_CI_CLAIM in whole, "[PRIV-03] الصفحةُ بلا «%s» — عُدِّلت الدعوى؟ حدِّث _PV_CI_CLAIM وربطَها بالخطوة" % _PV_CI_CLAIM)
    with open(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"), encoding="utf-8") as f:
        step = [ln for ln in f if _PV_CI_STEP in ln and not ln.lstrip().startswith("#")]
    check(any(_PV_CI_SCEN in ln for ln in step),
              "[PRIV-03] الصفحةُ تقول «%s» وbuild-matrix.yml لا يشغّل %s%s" % (_PV_CI_CLAIM, _PV_CI_STEP, _PV_CI_SCEN))
    # لا دعوى اكتمال: القائمةُ ما نعرفه ونقيسه.
    bare = _PV_HARAKAT.sub("", whole.replace(net["every_connection"], " "))
    for claim in ("كل الاتصالات", "جميع الاتصالات", "كل اتصال يجريه", "كل ما يتصل به"):
        check(claim not in bare, "[PRIV-03] دعوى اكتمالٍ في صفحة الخصوصيّة: «%s»" % claim)

    # ── الإحالةُ إليها: التذييلُ في كلّ صفحة، وقسمُ التنزيل، وسياسةُ التوقيع ──
    for p, href in (("index.html", "./privacy/"), ("download/index.html", "../privacy/"),
                    ("docs/index.html", "../privacy/")):
        check('<a href="%s"' % href in read(p), "[PRIV-03] %s بلا رابطٍ إلى صفحة الخصوصيّة" % p)
    dl = read("download/index.html")
    i = dl.find("<h2>الخصوصيّة</h2>")
    check(i >= 0, "[PRIV-03] صفحةُ التنزيل بلا قسم «الخصوصيّة»")
    sec = dl[i:dl.find("</section>", i)] if i >= 0 else ""
    check('href="../privacy/"' in sec, "[PRIV-03] قسمُ «الخصوصيّة» في التنزيل لا يحيل إلى صفحتها")
    check(net["every_connection"] in _pv_text(sec),
          "[PRIV-03] قسمُ «الخصوصيّة» في التنزيل لا يقول ما يكشفه كلُّ اتّصال (‏every_connection)")
    for c_ in net["connections"]:
        if c_["class"] != "on_request":
            check(c_["title"] in _pv_text(sec),
                  "[PRIV-03] قسمُ «الخصوصيّة» في التنزيل لا يسمّي %s («%s»)" % (c_["id"], c_["title"]))
    pol = read("code-signing-policy/index.html")
    # المتنُ العربيّ والملخّصُ الإنجليزيّ كلٌّ بقارئه: رابطٌ في أحدهما لا يشهد للآخر.
    en = re.search(r'<section class="sign-en".*?</section>', pol, re.S)
    check(en, "[PRIV-03] سياسةُ التوقيع بلا ملخّصها الإنجليزيّ (‏section.sign-en) — تغيّرت بنيتُها؛ "
              "وإن تغيّر الصنفُ عمدًا فحدِّث النمطَ في tests/docs/site_guard/priv.py")
    en = en.group(0) if en else ""
    link = 'href="%sprivacy/"' % URLS["site"]
    where = "لا يحيل إلى صفحة الخصوصيّة (‏%s) — أضِف الرابطَ في docs/سياسة-توقيع-الشيفرة.md" % link
    check(link in pol.replace(en, "", 1), "[PRIV-03] المتنُ العربيّ لسياسة التوقيع " + where)
    if en:      # غيابُ القسم أُبلغ عنه فوق: لا سطرَ ثانيًا لسببٍ واحد
        check(link in en, "[PRIV-03] الملخّصُ الإنجليزيّ لسياسة التوقيع " + where)


def s55_priv04_english_line(c):
    """الفقرةُ الإنجليزيّة في رأس صفحة الخصوصيّة، تطابق المتنَ في مصدره وحدوده"""
    # ── [PRIV-04] لمن لا يقرأ العربيّة، ومنهم مراجعُ SignPath: أوّلُ ما في الصفحة، معزولةُ الاتّجاه، وتحيل إلى
    # ملفّ network.json نفسِه الذي يذكره قسمُ «كيف قسنا»، ولا تَعِد بأكثرَ من المتن: «ما نعرفه» لا «كلُّ
    # الاتّصالات»، و«ما لم نقِس» مذكورٌ. يُقاس بالصفحة المبنيّة، والرابطُ بالمتن العربيّ فيها لا بنصٍّ منسوخٍ هنا.
    page = read("privacy/index.html")
    main = page[page.find("<main"):page.find("</main>")]
    m = re.search(r'<p class="sub" lang="en" dir="ltr">(.*?)</p>', main, re.S)
    # فقرتان: للحاسوب ثمّ لأندرويد. وكلتاهما معزولة.
    both = re.findall(r'<p class="sub" lang="en" dir="ltr">', main[:main.find("<details")])
    check(m and len(both) == 2, "[PRIV-04] صفحةُ الخصوصيّة بلا فقرةٍ إنجليزيّةٍ lang=\"en\" dir=\"ltr\" للحاسوب أو لأندرويد")
    if not m:
        return
    first_h2 = main.find("<h2")
    check(first_h2 > m.start(), "[PRIV-04] قسمٌ عربيٌّ يسبق الفقرةَ الإنجليزيّة في صفحة الخصوصيّة")
    en = m.group(1)
    src = re.compile(r'href="([^"]*/blob/[^"]*network\.json)"')
    ar = set(src.findall(main[m.end():]))
    check(len(ar) == 1, lambda: "[PRIV-04] قسمُ «كيف قسنا» بلا رابطٍ واحدٍ إلى network.json (%d) — الحارسُ يقيس الهواء"
          % len(ar))
    got = set(src.findall(en))
    check(got and got == ar, lambda: "[PRIV-04] رابطُ network.json في الفقرة الإنجليزيّة %s لا يطابق المتنَ %s"
          % (sorted(got), sorted(ar)))
    text = " ".join(_pv_text(en).split())
    for need_ in ("we know", "we did not"):
        check(need_ in text, "[PRIV-04] الفقرةُ الإنجليزيّة بلا «%s»: تَعِد بأكثرَ من المتن" % need_)
    # الكمُّ وبينه وبين الاسم حتّى ثلاثُ كلمات («all of the connections»، «every outgoing connection»)، و«complete
    # list» و«full list» و«everything»؛ وما يتبعه «we know» صادقٌ («every connection we know of») كما في المتن العربيّ.
    claim = re.search(r"\b(?:(?:all|every)\b(?:\s+\w+){0,3}?\s+connections?|(?:complete|full)\s+list|everything)\b"
                      r"(?!\s+(?:that\s+)?we\s+know)", text, re.I)
    check(not claim, lambda: "[PRIV-04] دعوى اكتمالٍ في الفقرة الإنجليزيّة: «%s»" % claim.group(0))
