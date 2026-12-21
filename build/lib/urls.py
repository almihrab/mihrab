#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عناوينُ المشروع من مصدرٍ واحد: ‏`urls.json` في جذر المستودع.

    python build/lib/urls.py get <مفتاح>          # يطبع القيمةَ المحلولة؛ وbash يقرؤها بـ`url_get` (urls.sh)
    python build/lib/urls.py render <دخل> <خرج>   # يستبدل الرموزَ في ملفّ
    python build/lib/urls.py write-ext <مجلّد>     # ‏<مجلّد>/data/urls.json بالقيم المحلولة
    python build/lib/urls.py product <مفتاح>      # مفتاحٌ من هويّة المنتج مُصيَّرًا

## من يُصيَّر وأين

ملفّاتٌ معدودةٌ تحمل الرمز، وكلٌّ منها يُصيَّر في موضعٍ معروف قبل أن يُشحَن (يحرس السجلَّ
‏[URL-02] في L0، وكنسُ المشحون [URL-03] في L2):
  ‏`product-overrides/product.json`   ⇐ `product()` هنا، و`build.sh` إلى `$UP/.mihrab-product-overrides.json`
  ‏`…/language-pack-ar/…/main.i18n.json` ⇐ `build.sh` في المرحلة قبل الخبز، و`dev_sync.py`
  ‏`web/index.html` و`web/boot.js`     ⇐ `patch_web_host.py` عند النسخ إلى الشجرة الثابتة (‏`PAGE_FILES`)
  ‏`site/content/*.md`                 ⇐ `site/build.py` (‏`render_urls` في `sitegen/data.py`)
  ‏`release-notes/v1_143.md`           ⇐ `site/build.py` (‏`sitegen/notes.py`) إلى `notes/`
  ‏`extensions/*/package.json`         ⇐ `build.sh` في المرحلة، و`dev_sync.py`
وامتدادُ الترحيب لا يحمل رمزًا: يقرأ `data/urls.json` الذي يكتبه `write-ext`. ومولِّدُ الموقع يقرأ
أصلَه وأصلَ المحرِّر من هنا (‏`site` و`app`)، لا من `site/data/site.json`.

## الرمز

‏`@@مفتاح@@` يصير قيمتَه. ومعه مرشّحان:
  ‏`@@مفتاح|origin@@`  ⇐ المخطّطُ والمضيفُ وحدهما   (`https://app.example.org`)
  ‏`@@مفتاح|bare@@`    ⇐ بلا مخطّطٍ ولا شرطةٍ أخيرة  (`app.example.org/path`)

اختير `@@` لأنّ غيرَه محجوز: ‏`{{…}}` اختصارُ لوحة المفاتيح في محتوى الموقع، و`!!…!!`
عناصرُ VSCodium النائبة في رُقَعه، و`${…}` و`%s` لهما معنًى في bash وJS وقوالب بايثون.

## القواعد (يفرضها `load()`)

- كلُّ قيمةٍ `https://`، ومفتاحٌ مجهولٌ أو دائرةٌ في الاشتقاق يُفشِلان.
- ‏`site` و`download_page` و`downloads` تنتهي بـ`/`:
  يُلحَق بها مسار (‏SLASH).
- ‏`app` و`webview` و`release_notes` و`update_feed` و`repo` بلا شرطةٍ أخيرة: يُلحَق بها `/…` أو تُقرأ أصلًا كما هي (‏NO_SLASH).
- ‏`releases_manifest` و`tunnel_server` ملفٌّ أو نقطةُ نهاية، بلا شرطةٍ أخيرة (‏FILE).
- مفتاحٌ جديدٌ لا تضمّه إحدى الثلاث يُفشِل: صنِّفه قبل أن يُقرأ.
- ‏`webview` أصلٌ بلا مسار، ونطاقُه لا يشارك `app` ولا `site` جذرَهما [WEB-13]: إطاراتُ الـwebview
  تُخدَم تحته، وعزلُها عن الورشة هو سببُ وجوده. فنطاقٌ فرعيٌّ من نطاقنا يجعلها من الموقع نفسِه
  (‏same-site) وتشمل قاعدةُ `frame-src` العامّةُ `app` نفسَه.

والاستبدالُ لا يمسّ شيئًا خارج الرمز: البايتاتُ ونهاياتُ السطر كما هي [CRLF-01].
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, "urls.json")
PRODUCT = os.path.join(ROOT, "product-overrides", "product.json")

TOKEN = re.compile(r"@@([a-z_]+)(?:\|(origin|bare))?@@")
# ما يشبه رمزًا ولا يطابق الصيغة (مرشّحٌ مجهول، حروفٌ كبيرة): يُرفَض لا يُترَك نصًّا.
LOOSE = re.compile(r"@@[^@\s]{1,40}@@")
SLASH = ("site", "download_page", "downloads")
NO_SLASH = ("app", "webview", "release_notes", "update_feed", "repo")
FILE = ("releases_manifest", "tunnel_server")   # ملفٌّ أو نقطةُ نهاية: بلا شرطةٍ أخيرة


class UrlsError(ValueError):
    pass


def _resolve(raw):
    out, stack = {}, []

    def value(key):
        if key in out:
            return out[key]
        if key not in raw:
            raise UrlsError("مفتاحٌ مجهول: " + key)
        if key in stack:
            raise UrlsError("دائرةٌ في الاشتقاق: " + " ← ".join(stack + [key]))
        stack.append(key)
        v = TOKEN.sub(lambda m: _apply(value(m.group(1)), m.group(2)), raw[key])
        stack.pop()
        out[key] = v
        return v

    for k in raw:
        value(k)
    return out


def _apply(value, filt):
    if filt and not value.startswith("https://"):
        # يُستدعى أثناء الاشتقاق قبل فحص `https` في load(): بلا هذا يسقط بـAttributeError.
        raise UrlsError("المرشّحُ |" + filt + " على قيمةٍ ليست https: " + value)
    if filt == "origin":
        return re.match(r"(https://[^/]+)", value).group(1)
    if filt == "bare":
        return value.split("://", 1)[1].rstrip("/")
    return value


def load(path=PATH):
    """⇒ {مفتاح: قيمةٌ محلولة}. يُفشِل بـUrlsError على كلّ قاعدةٍ مكسورة."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    raw = {k: v for k, v in data.items() if not k.startswith("_")}
    for k, v in raw.items():
        if not isinstance(v, str) or not re.fullmatch(r"[a-z_]+", k):
            raise UrlsError("مدخلٌ غيرُ صالح: " + repr(k))
    urls = _resolve(raw)
    for k, v in urls.items():
        if not v.startswith("https://") or LOOSE.search(v):
            raise UrlsError(k + ": ليس عنوانَ https محلولًا: " + v)
        if k in SLASH and not v.endswith("/"):
            raise UrlsError(k + ": يجب أن ينتهي بـ`/` — يُلحَق به مسار: " + v)
        if k not in SLASH + NO_SLASH + FILE:
            raise UrlsError(k + ": مفتاحٌ بلا قاعدةِ شرطة — صنِّفه في SLASH أو NO_SLASH أو FILE")
        if k in NO_SLASH + FILE and v.endswith("/"):
            raise UrlsError(k + ": بلا شرطةٍ أخيرة — يُلحَق به `/…`: " + v)
    _webview_isolated(urls)
    return urls


def _root(host):
    """⇒ آخرُ وسمين من اسم المضيف: الجذرُ المسجَّلُ تقريبًا (‏`app.example.org` ⇐ `example.org`).

    التقريبُ يخطئ في الاتّجاه الآمن وحده: الجذرُ المسجَّلُ لا يقصر عن آخر وسمين، فاسمان يشتركان
    فيه يشتركان فيهما. فيُرفض نطاقان مختلفان تحت لاحقةٍ من وسمين (‏`co.uk`) عمدًا، ولا يُقبل نطاقٌ
    غيرُ معزول."""
    return ".".join(host.lower().rstrip(".").split(".")[-2:])


def _webview_isolated(urls):
    """‏[WEB-13] ‏`webview` أصلٌ مجرّدٌ في نطاقٍ غيرِ نطاق `app` و`site`."""
    w = urls.get("webview")
    if w is None:
        return
    m = re.fullmatch(r"https://([a-z0-9.-]+)", w)
    if not m:
        raise UrlsError("webview: أصلٌ مجرّدٌ بلا مسارٍ ولا منفذ — تُسبَق باسم الإطار `{{uuid}}.`: " + w)
    host = m.group(1)
    for k in ("app", "site"):
        other = re.match(r"https://([^/:]+)", urls[k]).group(1)
        if _root(host) == _root(other):
            raise UrlsError("webview: نطاقُ إطارات الـwebview يشارك `" + k + "` جذرَه (" + _root(host)
                            + ") — فلا عزلَ بينها وبين الورشة [WEB-13]: " + w)


def get(key, urls=None):
    urls = urls if urls is not None else load()
    if key not in urls:
        raise UrlsError("مفتاحٌ مجهول: " + key)
    return urls[key]


def render(text, urls=None):
    """يستبدل كلَّ رمز، ويُفشِل على مفتاحٍ مجهولٍ أو رمزٍ مشوَّه."""
    urls = urls if urls is not None else load()

    def sub(m):
        if m.group(1) not in urls:
            raise UrlsError("رمزٌ بمفتاحٍ مجهول: " + m.group(0))
        return _apply(urls[m.group(1)], m.group(2))
    out = TOKEN.sub(sub, text)
    left = LOOSE.search(out)
    if left:
        raise UrlsError("رمزٌ لا يُقرأ: " + left.group(0))
    return out


def load_json(path, urls=None):
    """ملفُّ JSON يحمل رموزًا ⇒ قيمتُه بعد التصيير. والقراءةُ الخامُ لمثله ترى `@@…@@` لا عناوين."""
    with open(path, encoding="utf-8") as f:
        return json.loads(render(f.read(), urls))


def product(urls=None):
    """تجاوزاتُ الهويّة مُصيَّرةً، بلا مفاتيح التعليق (ليست هويّةً ولا تُشحَن)."""
    over = load_json(PRODUCT, urls)
    return {k: v for k, v in over.items() if not k.startswith("_comment")}


def ext_data(urls=None):
    """ما يكتبه `write-ext`: القيمُ المحلولة كلُّها، مرتّبةً — فخرجُه محدَّدٌ بايتًا ببايت."""
    urls = urls if urls is not None else load()
    return json.dumps(urls, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def _main(argv):
    for s in (sys.stdout, sys.stderr):
        try:
            # ‏`\n` لا `\r\n` على ويندوز: ‏`$(…)` في غير MSYS يُبقي `\r` ملتصقًا بالعنوان.
            s.reconfigure(encoding="utf-8", newline="\n")
        except (AttributeError, ValueError):
            pass
    try:
        if len(argv) == 2 and argv[0] == "get":
            sys.stdout.write(get(argv[1]) + "\n")
            return 0
        if len(argv) == 3 and argv[0] == "render":
            with open(argv[1], encoding="utf-8", newline="") as f:
                text = f.read()
            _write(argv[2], render(text))
            return 0
        if len(argv) == 2 and argv[0] == "write-ext":
            if not os.path.isdir(argv[1]):
                raise UrlsError("ليس مجلّدًا: " + argv[1])
            data = os.path.join(argv[1], "data")
            os.makedirs(data, exist_ok=True)
            _write(os.path.join(data, "urls.json"), ext_data())
            return 0
        if len(argv) == 2 and argv[0] == "product":
            prod = product()
            if not isinstance(prod.get(argv[1]), str):
                raise UrlsError("لا مفتاحَ نصّيًّا في هويّة المنتج: " + argv[1])
            sys.stdout.write(prod[argv[1]] + "\n")
            return 0
    except (UrlsError, OSError, json.JSONDecodeError) as e:
        print("❌ urls: " + str(e), file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
