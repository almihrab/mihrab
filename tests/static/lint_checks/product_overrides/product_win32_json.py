# -*- coding: utf-8 -*-
"""‏`product-overrides/product.win32.json` [UPD-02b]: مفتاحا المحدِّث في ويندوز وحدَه رمزا urls.json، وقيمتاهما
مقبولتان في رقعة 038، ويُدمجان في شجرة المكتب على ويندوز وحده.

نُقل من product.py [TST-04].
"""
import json
import os
import re

from lint_checks._framework import ROOT, _urls_mod, check


# ───────── [UPD-02b] المحدِّث في ويندوز وحدَه: وجهتاه رمزا urls.json لا عنوانان ─────────
WIN_UPDATER = os.path.join(ROOT, "product-overrides", "product.win32.json")
# المفتاحُ ⇐ مفتاحُ رمزه في urls.json. لا يُكتب عنوانٌ حرفيٌّ: نقلُ الموقع أو المستودع يغيّر urls.json وحده.
# (‏المفتاحُ وحدَه لا الرمزُ كاملًا: رمزٌ مكتوبٌ هنا يعدّه [URL-02] ملفًّا يُشحَن خامًا.)
WIN_UPDATER_KEYS = {"updateUrl": "update_feed", "updateDownloadPrefix": "downloads"}


def _token(key):
    return "@@" + key + "@@"


def _canonical_prefix_problem(v):
    """ما يمنع رقعةَ 038 من قبول `v` بادئةً (أو صفحةَ أرشيف)، أو None. تقريبٌ بايثونيّ لشرطها
    (‏`new URL(v).href === v` وhttps وينتهي بـ`/` بلا اسم مستخدمٍ ولا استعلامٍ ولا مرساة)."""
    from urllib.parse import urlsplit
    u = urlsplit(v)
    if not v.startswith("https://") or v.startswith("https:///"):
        return "ليس https:// بمضيف (WHATWG يصغّر المخطّطَ ويعيد قراءة ///)"
    if u.username is not None or u.password is not None or "@" in u.netloc:
        return "فيه اسمُ مستخدم"
    if u.query or u.fragment or "?" in v or "#" in v:
        return "فيه استعلامٌ أو مرساة"
    if u.netloc != u.netloc.lower() or ":" in u.netloc:
        return "مضيفٌ بحروفٍ كبيرة أو منفذ: WHATWG يكتبه بغير ما كُتب"
    if not v.endswith("/"):
        return "لا ينتهي بـ/"
    if any(ord(ch) > 126 or ord(ch) < 33 or ch in '\\"<>{}|^`' for ch in v):
        return "محرفٌ يرمّزه WHATWG أو يحذفه"
    # مقطعٌ من نقطةٍ أو نقطتين، صريحتين أو مرمَّزتين `%2e`: يطبّعه WHATWG فيحذفه أو يصعد به.
    if any(seg.lower().replace("%2e", ".") in (".", "." * 2) for seg in u.path.split("/")):
        return "مقطعُ مسارٍ من نقطةٍ أو نقطتين يطبّعه WHATWG"
    return None


@check("المحدِّث في ويندوز وحدَه: مفتاحاه رمزا urls.json وقيمتاه مقبولتان في رقعة 038 [UPD-02b]",
       subject="product-overrides/product.win32.json", reads=["product-overrides/product.json", "urls.json", "build/lib/urls.py", "build/build.sh"])
def _win_updater_keys():
    """
    ‏[UPD-02b] `product.win32.json` يُدمَج في نسخة ويندوز المكتبيّة وحدها (‏build.sh: ‏`apply_win_updater`)
    فيشغّل المحدِّث. وثلاثةُ أعطابٍ لا يراها البناءُ ولا المستخدمُ إلّا في السجلّ:
    - عنوانٌ حرفيٌّ لا رمز: نقلُ الموقع أو المستودع يغيّر urls.json ولا يغيّره، فيبقى المحدِّثُ على القديم.
    - بادئةٌ أو صفحةُ تنزيلٍ لا يكتبها WHATWG كما كُتبت (‏`:443`، أو حرفٌ كبير، أو مسارٌ عربيٌّ غيرُ
      مرمَّز): رقعةُ 038 تقارن `href` حرفًا فترفض **كلَّ** تحديث.
    - مفتاحٌ يتسرّب إلى `product.json` المشترك: يشغّل المحدِّثَ على ماك (لا توقيع) أو الويب.
    """
    with open(WIN_UPDATER, encoding="utf-8") as f:
        raw = json.load(f)
    keys = {k for k in raw if not k.startswith("_comment")}
    assert keys == set(WIN_UPDATER_KEYS), \
        f"product.win32.json يحمل {sorted(keys)} لا {sorted(WIN_UPDATER_KEYS)} — لا يُدمَج غيرُ مفتاحَي المحدِّث"
    for k, key in WIN_UPDATER_KEYS.items():
        assert raw[k] == _token(key), f"product.win32.json:{k} = {raw[k]!r} لا الرمزُ {_token(key)}"
    with open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8") as f:
        shared_raw = json.load(f)
    assert shared_raw.get("downloadUrl") == _token("download_page"), \
        f"downloadUrl = {shared_raw.get('downloadUrl')!r} لا رمزُ download_page — رقعةُ 038 لا تفتح في الأرشيف إلّا ما تحته"
    assert "updateDownloadPrefix" not in shared_raw, \
        "updateDownloadPrefix في product.json المشترك — يُشحَن لماك ولينكس والويب"
    urls = _urls_mod()
    for key in ("downloads", "download_page"):
        why = _canonical_prefix_problem(urls.get(key))
        assert why is None, f"urls.json:{key} = {urls.get(key)!r} {why} — رقعةُ 038 ترفض كلَّ تحديث"
    # والدمجُ نفسُه: في شجرة المكتب وحدها، على ويندوز وحده، بعد إعادة فرض الهويّة (التي تعيده فارغًا)،
    # وبوّابةُ الهويّة تسأل عنه. نداءٌ لشجرة الويب أو خارج الشرط يشغّل المحدِّثَ حيث لا يُخدَم.
    with open(os.path.join(ROOT, "build", "build.sh"), encoding="utf-8") as f:
        sh = f.read()
    block = ('reforce_identity "$APP_DIR" "المكتبيّ" || exit 1\n'
             'APP_UPDATER=off\n'
             'if [[ "$IS_WIN" == "yes" ]]; then\n'
             '  apply_win_updater "$APP_DIR" || exit 1\n'
             '  APP_UPDATER=updater\n'
             'fi\n')
    assert block in sh, "build.sh: مفتاحا المحدِّث لا يُدمَجان في شجرة المكتب على ويندوز وحده بعد reforce_identity"
    # والدالّةُ تدمج المُصيَّرَ فوق المشحون (‏`.[0] * .[1]`: مفتاحاه يغلبان `null`) وتحذف التعليق.
    m = re.search(r"^apply_win_updater\(\) \{\n(.*?)^\}", sh, re.M | re.S)
    assert m, "build.sh: لا دالّةَ apply_win_updater"
    body = m.group(1)
    for needle in ('''-s '.[0] * .[1] | with_entries(select(.key | startswith("_comment") | not))' ''',
                   '"$_dir/product.json" "$WIN_UPDATER" > "$_dir/product.json.tmp"'):
        assert needle in body, f"build.sh: ‏apply_win_updater لا يدمج مفتاحَي المحدِّث فوق المشحون: لا «{needle.strip()}»"
    # وإعادةُ فرض الهويّة على المكتب مرّةً قبل الدمج: ثانيةٌ بعده تعيد `updateUrl` إلى `null`.
    reforce = [ln for ln in sh.splitlines() if ln.startswith('reforce_identity "$APP_DIR"')]
    assert len(reforce) == 1, f"build.sh: ‏reforce_identity على المكتب {len(reforce)} مرّة — ثانيةٌ بعد الدمج تطفئ المحدِّث"
    calls = [ln for ln in sh.splitlines() if "apply_win_updater " in ln and not ln.lstrip().startswith("#")]
    assert len(calls) == 1, f"build.sh: ‏apply_win_updater يُنادى {len(calls)} مرّة لا مرّةً واحدة: {calls}"
    assert 'assert_identity "$APP_DIR" "المكتبيّ" "$APP_UPDATER" || exit 1' in sh, (
        "build.sh: بوّابةُ هويّة المكتب لا تسأل عن المحدِّث (‏$APP_UPDATER)")
