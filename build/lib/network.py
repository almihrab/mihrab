# -*- coding: utf-8 -*-
"""اتّصالاتُ محراب الشبكيّة من `network.json` [NET-02]: قراءتُه، والتحقّقُ من شكله، وتصنيفُ مفاتيح العناوين.

يقرؤه حارسان: ‏L0 (‏`tests/static/lint_checks/network_json.py`: ‏product-overrides وملفّاتُ الامتدادات، وإعداداتُ
المنبع الموسومة usesOnlineServices [NET-SETTINGS]) وL2 (‏`tests/bundle/check_injected.py`: ‏product.json المشحون)،
فقاعدةُ التصنيف واحدةٌ في الطبقتين. ويقرؤه كذلك حارسا افتراضات القشرة [DEF-01، NPM-01]
(‏`tests/static/lint_checks/extensions/mihrab_shell/package_json.py`) عبر المساعد `_network.py`.
ويُولَّد منه ما يقرؤه المستخدم: صفحةُ الخصوصيّة على الموقع (‏`site/sitegen/privacy.py`) [PRIV-PAGE]، وصفحتُها في مثبِّت ويندوز
(‏`build/patch_installer_privacy.py`) [INS-PRIV]؛ وجملةُ الإيقاف فيهما واحدة (‏`off_text`).
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, "network.json")

CLASSES = ("automatic", "after_consent", "on_request")
PLATFORMS = ("win", "mac", "linux")
# طرقُ الإيقاف: إعدادٌ وقيمتُه، أو الجوابُ الذي يرفض، أو فعلٌ يفعله المستخدم (كالخروج من حساب).
OFF_FORMS = ("setting", "answer", "action")
ORIGIN = re.compile(r"^https://[a-z0-9.-]+$")
# رقمُ بناء محراب كما يكتبه product.json (‏`version`).
BUILD = re.compile(r"^\d+\.\d+\.\d+$")
# قيمةٌ يُجرى إليها اتّصال: عنوانٌ مطلق، أو رمزُ urls.json يصير عنوانًا وقتَ البناء.
URL_VALUE = re.compile(r"^(https?://|@@[a-z_]+(\|[a-z]+)?@@)")
# نداءُ شبكةٍ في شيفرة امتداد: ما يفتح اتّصالًا بنفسه، لا ما يطلب من المحرّر فتحَ رابطٍ في المتصفّح
# (‏openExternal). و‏`repo.fetch(` جلبُ Git من خادم المشروع بزرٍّ يلمسه صاحبُه، تجريه إضافةُ git. سلكُ إنذارٍ لا محلِّل: اسمٌ مستعارٌ لوحدةٍ لا يُرى إلّا باستيرادها، ولذلك يُمسَك الاستيراد.
_NET_MODULES = r"(node:)?(https?|http2|net|tls|dgram|undici)"
NET_CALL = re.compile(
    r"(?<!\brepo\.)\bfetch\s*\("
    r"|\bhttps?\s*\.\s*(get|request)\s*\("
    r"|\bnew\s+(XMLHttpRequest|WebSocket|EventSource)\b"
    r"|\brequire\s*\(\s*['\"`]" + _NET_MODULES + r"['\"`]\s*\)"
    r"|\bfrom\s+['\"]" + _NET_MODULES + r"['\"]"
    r"|\bimport\s*\(\s*['\"]" + _NET_MODULES + r"['\"]\s*\)")
# جدولُ NET_CALL: ما يجب أن يراه وما يجب ألّا يراه — يحمرّ L0 إن ضاق النمطُ أو اتّسع.
NET_CALL_SAMPLES = (
    ("const r = await fetch(url);", True),
    ("await fetch (url)", True),
    ("globalThis.fetch(u)", True),
    ("await repo.fetch({ remote })", False),
    ("await myrepo.fetch(u)", True),
    ("https.get(u, cb)", True),
    ("http.request(opts)", True),
    ("const h = require('node:https');", True),
    ('const { request } = require("undici");', True),
    ("import http2 from 'http2';", True),
    ("await import('net')", True),
    ("new WebSocket(u)", True),
    ("new XMLHttpRequest()", True),
    ("const es = new EventSource(u);", True),
    ("require(`https`)", True),
    ("vscode.env.openExternal(vscode.Uri.parse(u));", False),
    ("const prefetch = 1; refetchAll();", False),
    ("require('./https-utils')", False),
)


def load(path=PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def off_text(off, code=str):
    """ما يوقف الاتّصالَ جملةً يقرؤها المستخدم: صفحةُ الخصوصيّة على الموقع وصفحتُها في المثبِّت [INS-PRIV]، فلا
    تختلف الصياغةُ بينهما. ‏`code` يلفّ اسمَ الإعداد وقيمتَه (الموقعُ يجعلهما شيفرة، والمثبِّتُ نصًّا خامًا)."""
    if "setting" in off:
        return "اضبط %s على %s في الإعدادات." % (code(off["setting"]), code(json.dumps(off["value"], ensure_ascii=False)))
    if "answer" in off:
        return "أجب «%s» حين يسألك." % off["answer"]
    return off["action"]


def url_keys(obj, prefix=""):
    """{مسارُ المفتاح: القيمة} لكلّ قيمةٍ نصّيّةٍ هي عنوان، بلا مفاتيح `_comment…`. المسار: ‏`a.b` و`a[0]`."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.startswith("_"):
                continue
            out.update(url_keys(v, prefix + "." + k if prefix else k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(url_keys(v, "%s[%d]" % (prefix, i)))
    elif isinstance(obj, str) and URL_VALUE.match(obj):
        out[prefix] = obj
    return out


def _pattern(p):
    """‏`a.b` حرفيًّا، و`[*]` أيُّ عنصرٍ في قائمة."""
    return re.compile("^" + re.escape(p).replace(r"\[\*\]", r"\[\d+\]") + "$")


def entries(data):
    """كلُّ ما يصنّف مفاتيحَ product.json: ‏(الوسم، الأنماط، موروثٌ؟) — اتّصالاتٌ ثمّ ما ليس اتّصالًا."""
    out = []
    for c in data.get("connections", []):
        src = c.get("source", {})
        if src.get("product"):
            out.append((c.get("id", "?"), src["product"], bool(src.get("inherited"))))
    for i, n in enumerate(data.get("not_connections", [])):
        out.append(("not_connections[%d]" % i, n.get("product", []), bool(n.get("inherited"))))
    return out


def classify(keys, data, *, include_inherited):
    """‏(مشكلات، {النمط: عددُ ما طابقه}): كلُّ مفتاحٍ يطابقه نمطٌ واحدٌ بالضبط.

    ‏`include_inherited=False` (‏L0، على product-overrides): مفتاحٌ يطابقه نمطٌ موروث مشكلة — نكتبه نحن فليس
    موروثًا؛ ‏`True` (‏L2، على المشحون): الأنماطُ كلُّها تصنّف، ومفتاحٌ لا يصنّفه شيءٌ هناك موروثٌ من المنبع غالبًا."""
    problems = []
    pats = [(tag, p, inh, _pattern(p)) for tag, ps, inh in entries(data) for p in ps]
    hits = {(tag, p): 0 for tag, p, _, _ in pats}
    hint = (" — لا تراه في product-overrides؟ فهو موروثٌ من المنبع: صنِّفه بنمطٍ في source.product لاتّصالٍ (و\"inherited\": true داخلَ source) "
            "أو في not_connections (و\"inherited\": true بجانب product)" if include_inherited else
            " — صنِّفه اتّصالًا أو في not_connections (انظر product-overrides/README.md)")
    for key in sorted(keys):
        m = [(tag, p, inh) for tag, p, inh, rx in pats if rx.match(key)]
        if not m:
            problems.append("مفتاحُ العنوان %s (%s) غيرُ مصنَّفٍ في network.json%s" % (key, keys[key], hint))
        elif len(m) > 1:
            problems.append("مفتاحُ العنوان %s مصنَّفٌ أكثرَ من مرّة: %s" % (key, "، ".join("%s ⇐ %s" % (t, p) for t, p, _ in m)))
        else:
            tag, p, inh = m[0]
            hits[(tag, p)] += 1
            if inh and not include_inherited:
                problems.append("%s مكتوبٌ في product-overrides و%s يعدّه موروثًا (‏inherited) ⇐ %s" % (key, tag, p))
    return problems, hits


def _text(v):
    return isinstance(v, str) and bool(v.strip())


def _str_list(v):
    return isinstance(v, list) and bool(v) and all(_text(x) for x in v)


def _off_ok(off):
    if not isinstance(off, dict) or len([f for f in OFF_FORMS if f in off]) != 1:
        return False
    if "setting" in off:
        return _text(off["setting"]) and "value" in off
    return _text(off.get("answer") or off.get("action"))


def shape_problems(data, render=None):
    """شكلُ الملفّ: صنفٌ معروف، ومنصّاتٌ معروفة، وحقولٌ غيرُ فارغة، وطريقةُ إيقافٍ لكلّ اتّصالٍ لا يطلبه المستخدم.
    ‏`render`: دالّةُ رموز urls.json (‏`build/lib/urls.py`) لفحص الأصول والسياسات بعد استبدالها."""
    problems = []
    seen = set()
    titles = set()
    rend = render or (lambda s: s)
    if not _text(data.get("every_connection")):
        problems.append("الحقلُ every_connection فارغ: ما يكشفه كلُّ اتّصالٍ لمن يستقبله")
    for c in data.get("connections", []):
        cid = c.get("id") or "?"
        if cid in seen:
            problems.append("معرِّفٌ مكرَّر: %s" % cid)
        seen.add(cid)
        if c.get("class") not in CLASSES:
            problems.append("%s: صنفٌ غيرُ معروف %r (المعروف: %s)" % (cid, c.get("class"), "، ".join(CLASSES)))
        # الاسمُ عنوانُ قسمه في صفحة الخصوصيّة، وبه يجد حارسُها [PRIV-03] الاتّصال: اسمان متطابقان كتلةٌ واحدة.
        if _text(c.get("title")) and c["title"] in titles:
            problems.append("%s: الاسمُ (‏title) مكرَّر: %s" % (cid, c["title"]))
        titles.add(c.get("title"))
        for f in ("title", "what", "when", "operator"):
            if not _text(c.get(f)):
                problems.append("%s: الحقلُ %s فارغ" % (cid, f))
        plats = c.get("platforms")
        if not plats or any(p not in PLATFORMS for p in plats):
            problems.append("%s: منصّاتٌ %r — من %s، ولا تكون فارغة" % (cid, plats, "، ".join(PLATFORMS)))
        origins = c.get("origins") or []
        if not origins:
            problems.append("%s: بلا أصول (‏origins)" % cid)
        for field in ("origins", "redirects"):
            for o in c.get(field) or []:
                r = rend(o)
                if not ORIGIN.match(r):
                    problems.append("%s: ‏%s فيه %s (⇐ %s) — ‏https://مضيفٌ بلا مسار" % (cid, field, o, r))
        pols = c.get("policies")
        if not _str_list(pols) or any(not re.match(r"^https://\S+$", rend(p)) for p in pols):
            problems.append("%s: روابطُ السياسات (‏policies) قائمةٌ من عناوين https لا تفرغ" % cid)
        if "inherited" in c:
            problems.append("%s: ‏inherited مكانُه داخلَ source لا في الاتّصال نفسِه — هنا لا يقرؤه أحد" % cid)
        src = c.get("source") or {}
        if not (src.get("product") or src.get("extension") or src.get("setting")):
            problems.append("%s: بلا مصدر (‏source.product أو source.extension أو source.setting)" % cid)
        for k in ("product", "extension", "setting"):
            if k in src and not _str_list(src[k]):
                problems.append("%s: ‏source.%s قائمةُ نصوصٍ لا تفرغ، لا %r" % (cid, k, src[k]))
        if "setting" in src and src.get("inherited") is not True:
            problems.append("%s: ‏source.setting إعدادُ ميزةٍ من المنبع، فمعه \"inherited\": true داخلَ source" % cid)
        if c.get("class") in ("automatic", "after_consent") and not _off_ok(c.get("off")):
            problems.append("%s: اتّصالٌ لا يطلبه المستخدم بلا طريقة إيقاف (‏off: واحدٌ من setting+value أو answer أو action)"
                            % cid)
        # ‏`measured_alone` ادّعاءٌ تنشره صفحةُ الخصوصيّة («قيس إيقافُه») [PRIV-PAGE]: رقمُ بناءٍ، ومع إعدادٍ وحدَه
        # (سيناريو solo يطفئ إعدادًا لا جوابًا ولا فعلًا)، وفي اتّصالٍ يقع بلا طلبٍ (‏solo لا يقيس on_request).
        off = c.get("off")
        if isinstance(off, dict) and "measured_alone" in off:
            if not (isinstance(off["measured_alone"], str) and BUILD.match(off["measured_alone"])):
                problems.append("%s: ‏off.measured_alone رقمُ بناءٍ (‏1.143.18412)، لا %r" % (cid, off["measured_alone"]))
            if "setting" not in off or c.get("class") not in ("automatic", "after_consent"):
                problems.append("%s: ‏off.measured_alone لإعدادٍ يوقف اتّصالًا automatic أو after_consent وحدَه — "
                                "ذلك ما يقيسه سيناريو solo" % cid)
    for i, n in enumerate(data.get("not_connections", [])):
        if not _str_list(n.get("product")):
            problems.append("not_connections[%d]: بلا مفاتيح (‏product قائمةُ نصوص)" % i)
        if not _text(n.get("why")):
            problems.append("not_connections[%d]: بلا سبب (‏why)" % i)
        if not _text(n.get("title")):
            problems.append("not_connections[%d]: بلا اسم (‏title) يعرضه قسمُها في صفحة الخصوصيّة" % i)
    return problems


def extension_sources(data):
    return [f for c in data.get("connections", []) for f in (c.get("source") or {}).get("extension", [])]


def origin_problems(keys, data, render=None):
    """كلُّ مفتاحٍ يصنّفه اتّصال: أصلُ قيمته (المخطّطُ والمضيف) من أصول ذلك الاتّصال (‏origins) — فإن نقل المنبعُ
    عنوانًا إلى مضيفٍ آخر لم تعد صفحةُ الخصوصيّة صادقة. ‏`keys`: قيمٌ مصيَّرة، و`render` لرموز الأصول.
    و`redirects` لا تُقابَل بمفتاح: مضيفٌ يحوِّل إليه الأصلُ، يقبله مجسُّ الشبكة الحيّ (‏tests/runtime/network.live.mjs) لا هذا."""
    from urllib.parse import urlsplit
    rend = render or (lambda s: s)
    problems = []
    for c in data.get("connections", []):
        pats = [_pattern(p) for p in (c.get("source") or {}).get("product", [])]
        allowed = {rend(o).rstrip("/") for o in c.get("origins", [])}
        for key, value in sorted(keys.items()):
            if not any(rx.match(key) for rx in pats):
                continue
            u = urlsplit(value)
            got = "%s://%s" % (u.scheme, u.netloc)
            if got not in allowed:
                problems.append("%s: ‏%s = %s وأصلُه %s ليس من أصول الاتّصال (%s)"
                                % (c.get("id"), key, value, got, "، ".join(sorted(allowed))))
    return problems
