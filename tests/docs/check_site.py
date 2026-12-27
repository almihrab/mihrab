#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحصٌ بنيويّ لمخرَج موقع محراب.

يمسك الأعطالَ التي **لا تظهر في المتصفّح**: زرًّا يقود إلى صفحةٍ لم تُبنَ، ووسمًا
يبحث عنه جافاسكربت ولا يجده فيموت السلوكُ كلُّه صامتًا، ومسارًا مطلقًا يربط المخرَج
بمضيفٍ بعينه فيكسر المرآة. وكلُّها أعطالٌ تمرّ من مراجعةِ العين لأنّ الصفحة تبدو سليمة.

    python tests/docs/check_site.py          # يبني ثمّ يفحص
    python tests/docs/check_site.py --no-build

هذا الملفّ نقطةُ الدخول وحدَها (‏CI و`docs-pages.yml` وحارسُ الحرّاس يستدعونه باسمه). الفحوصُ في
`site_guard/` بأقسامها القديمة من `main()` وبنصّها:
- `core.py`: ‏`check`/`need`/`bad` والعدّادُ والبصمة، و`read`، وشجرةُ الصفحة، وماسحُ CSS، و`report`.
- `out.py`: الحتميّةُ [DET-01] وحدودُ المولِّد [GEN-01] والمطابقةُ لبناءٍ نظيف [OUT-0x] والتجريدُ [MIN-0x].
- `priv.py`: دعوى الخصوصيّة [PRIV-01/02].   ‏`fonts.py`: الأوراق [CSS-01] والخطوط [FNT-01].
- `android.py`: ‏[AND-01..08].   ‏`capture.py`: البحثُ والطباعة والالتقاط وصندوقُ السلوك [CAP-0x].
- `release.py`: ‏404 [W404] وروابطُ الهويّة وملاحظاتُ الإصدار [RN-01] وتغذيةُ المحدِّث [UPD-01].
وما يعبر الأقسام (‏≈٢٧ اسمًا) يمرّ في سياقٍ صريح `c`: كلُّ قسمٍ يقرأ ما يحتاجه في أوّله ويكتب ما
يحتاجه غيرُه في آخره.
"""
import os
import sys
import types

# ولا بايتكود بجانب الحارس: ‏`.pyc` يُتحقَّق منه بالحجم وبزمن التعديل بالثواني، فمُصابٌ بالطول
# نفسه يُزرَع في الثانية نفسها قد يُشغَّل قديمُه — فيُقرأ «نجا» وهو لم يُقَس.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_guard.core import *  # noqa: E402,F401,F403 — ‏test_strip يستورد css_strip_comments و_Stop من هنا
from site_guard import android, capture, fonts, guides, host, out, priv, release, sign  # noqa: E402
from site_guard import core as _core  # noqa: E402 — القسمُ الجاري وتتبّعُه (‏MIHRAB_GUARD_TRACE)

# الأقسامُ بترتيبها القديم في `main()` — الترتيبُ دلالة: ‏`need` وبوّاباتُ `if fails: return` توقف ما بعدها.
SECTIONS = [
    out.s01_det01_determinism,
    out.s02_gen01_sitegen_bounds,
    out.s03_required_files,
    out.s04_out02_clean_build,
    out.s05_site_js_anchors,
    priv.s06_priv01_claim,
    priv.s07_priv02_claim_and_output,
    out.s08_out03_nothing_foreign,
    out.s09_min01_strip_equivalence,
    out.s10_min02_gzip_cap,
    out.s11_data_island,
    out.s12_no_absolute_paths,
    out.s13_local_assets_exist,
    fonts.s14_css01_stylesheets,
    fonts.s15_fnt01_faces,
    fonts.s16_fnt01_inventory,
    fonts.s17_fnt01_font_faces_promise,
    fonts.s18_fnt01_hash_family_weight,
    fonts.s19_fnt01_pages_load_sheet,
    fonts.s20_fnt01_glyph_coverage,
    fonts.s21_fnt01_license,
    fonts.s22_fnt01_mono_alias,
    android.s23_and01_measured,
    android.s24_and01_no_serif,
    android.s25_and06_letter_spacing,
    android.s26_and07_decimal_size,
    android.s27_and01_copy_edge,
    android.s28_and01_hero_gap,
    android.s29_and02_capture_ime,
    android.s30_and03_ios_card,
    android.s31_and04_touch_targets,
    android.s32_and05_boot_numbers,
    android.s33_and08_search_arrows_filter,
    capture.s34_prn01_print,
    capture.s35_cap01_chord_order,
    capture.s36_cap02_sequences,
    capture.s37_cap03_key_not_char,
    capture.s38_cap04_sandbox,
    release.s39_w404_every_origin,
    release.s40_manifest_platforms,
    release.s41_identity_links,
    out.s42_out01_fresh_output,
    release.s43_rn01_notes_published,
    host.s44_host01_headers,
    host.s45_host02_redirects,
    guides.s46_dev01_guides,
    guides.s47_lnk01_internal_links,
    guides.s48_md01_rendered_markdown,
    guides.s49_img01_media,
    guides.s50_media01_video,
    release.s51_upd01_update_feed,
    sign.s52_sign05_policy_page,
    priv.s53_priv03_privacy_page,
    sign.s54_sign10_english_summary,
    priv.s55_priv04_english_line,
    guides.s56_dsn01_phone_menu,
    guides.s57_dsn01_theme_colours,
    guides.s58_dsn02_docs_layout,
    guides.s59_dsn04_search,
    release.s60_dsn05_download,
    release.s61_dsn06_home,
    guides.s62_dsn07_images,
    guides.s63_dsn08_video,
]


# وحداتُ الأقسام، بترتيب جداولها في `site/dev/checks.md`. ‏`_layout` يمسحها و`--list` يولّد منها.
CATALOG = (out, priv, fonts, android, capture, release, host, guides, sign)


def _layout():
    """[GRD-01] كلُّ قسمٍ `sNN_…` في وحدات `site_guard` مسجَّلٌ في SECTIONS مرّةً، وبترتيبٍ متّصل.

    قسمٌ يُسقَط من القائمة لا يُرى في العدد ولا في البصمة إن كان فشلُه بـ`bad()` وحدها (قِيس:
    ‎11‎ قسمًا من ‎44‎ يُسقَط أحدُها والحارسُ أخضرُ بالعدد والبصمة نفسيهما). ويُبلَّغ بـ`bad` لا
    `check` عمدًا: ‏`check` يدخل العدّادَ والبصمة، فيصير فحصُ البنية نفسُه فرقًا في `same_guard`."""
    import inspect
    import re as _re
    mods = CATALOG  # الوحداتُ في مكانٍ واحد: جداولُ الدليل وبنيةُ الحارس
    defined = {f for m in mods for n, f in vars(m).items()
               if _re.fullmatch(r"s\d\d_\w+", n) and inspect.isfunction(f)}
    errs = []
    lost = sorted(f.__module__ + "." + f.__name__ for f in defined - set(SECTIONS))
    if lost:
        errs.append("قسمٌ معرَّفٌ غيرُ مسجَّل في SECTIONS: %s" % "، ".join(lost))
    nums = [s.__name__[1:3] for s in SECTIONS]
    if nums != ["%02d" % i for i in range(1, len(nums) + 1)]:
        errs.append("SECTIONS ليست s01..s%02d متّصلةً بلا تكرار: %s" % (len(nums), " ".join(nums)))
    return errs


def main():
    """يشغّل الأقسامَ بترتيبها؛ قسمٌ يُرجع قيمةً يُنهي الحارسَ بها. والسياقُ يحمل ما يعبر الأقسام."""
    # بنيةٌ مكسورةٌ توقف الحارسَ **قبل** أيّ قسم: لا يُوثَق بقياسٍ على حارسٍ أُسقط منه قسمٌ أو
    # تكرّر — والإيقافُ صريحٌ هنا لا ضمنيٌّ عند أوّل بوّابة `if fails`.
    _lay = _layout()
    if _lay:
        for _e in _lay:
            bad("[GRD-01] بنيةُ الحارس: " + _e)
        report()
        return 1
    c = types.SimpleNamespace()
    for _sec in SECTIONS:
        _core.current = _sec.__name__
        _r = _sec(c)
        if _r is not None:
            # [GRD-01] قسمٌ يُنهي الحارسَ يُنهيه **بفشل**: قيمةٌ فارغةٌ (‏`0`، `1 if fails else 0`
            # بلا أعطاب، `len(fails)`…) كانت تُسقط ما بعده وتخرج بصفر. والنجاحُ يُحكَم في آخر main وحده.
            if not _r:
                bad("[GRD-01] %s أنهى الحارسَ بـ%r — قسمٌ يُنهي الحارسَ يُنهيه بفشل" % (_sec.__name__, _r))
                report()
                return 1
            # قسمٌ أنهى الحارسَ ولا عطبَ مجموعًا قطّ: الفشلُ فشلُه هو، مطبوعًا لا بـ`bad`
            # (فشلُ البناء في s02). أمّا بوّابةُ `if fails: return 1` فعطوبُها لأقسامٍ قبلها.
            if not fails:
                _core._mark("return")
            return _r
    _core.current = None
    # الحكمُ هنا وحده: قسمٌ أخيرٌ كان يُنهي الحارسَ بـ`report(); return 1 if fails else 0`، فصار
    # تبديلُه إلى `return 0` يطبع أعطابًا ويخرج بصفر (قِيس).
    report()
    return 1 if fails else 0


def _run():
    """‏`need` يوقف بعد عرض ما جُمع، وانهيارٌ غيرُ متوقَّعٍ يُعرَض مع ما جُمع قبله."""
    try:
        try:
            return main()
        except _Stop as e:
            _core.current = None  # الإيقافُ سُجِّل في `need` نفسِه
            bad(str(e))
        except Exception:  # noqa: BLE001
            # الانهيارُ يُنسَب إلى قسمه نوعًا مستقلًّا، فلا يُقرأ «احمرّ القسم» تغطيةً — وموضعُه
            # من الاستثناء نفسِه لا من هنا. وخارجَ الأقسام (‏`_layout`) يُسجَّل لـ`<main>`.
            import traceback
            _fr = traceback.extract_tb(sys.exc_info()[2])[-1]
            _core._mark("crash", at="%s:%d" % (os.path.basename(_fr.filename), _fr.lineno))
            _core.current = None
            traceback.print_exc()
            bad("انهار الحارسُ بعد %d عطبٍ مجموع — الانهيارُ أعلاه" % len(fails))
        report()
        return 1
    finally:
        _core.write_trace()


def _list(keys, write=False):
    """‏`--list [وحدة…]`: جداولُ الوسوم كما تُكتب في `checks.md` [GRD-03]، ولا يُشغَّل الحارس.
    و`--write` يكتبها في `site/dev/checks.md` بين علاماتها بدل طباعتها."""
    from site_guard import catalog
    mods = [m for m in CATALOG if not keys or m.__name__.rsplit(".", 1)[1] in keys]
    unknown = set(keys) - {m.__name__.rsplit(".", 1)[1] for m in CATALOG}
    if unknown:
        print("❌ لا وحدةَ بهذا الاسم: %s" % "، ".join(sorted(unknown)))
        return 2
    if write:
        path = os.path.join(ROOT, "site", "dev", "checks.md")
        with open(path, encoding="utf-8") as f:
            md = f.read()
        for m in mods:
            md, ok = catalog.replace_block(md, m.__name__.rsplit(".", 1)[1], catalog.render(m, SECTIONS))
            if not ok:
                print("❌ لا علامتَين لـ%s في checks.md — أضِفهما حيث يقع جدولُه" % m.__name__)
                return 1
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(md)
        print("▶ كُتبت جداولُ الوسوم في site/dev/checks.md")
        return 0
    for m in mods:
        key = m.__name__.rsplit(".", 1)[1]
        print(catalog.BEGIN % (key, key) + "\n")
        print(catalog.render(m, SECTIONS) + "\n")
        print(catalog.END + "\n")
    return 0


if __name__ == "__main__":
    # ‏`--write` يعني `--list` ويكتب: وحدَه كان يُتجاهَل فيُشغَّل الحارسُ كلُّه ويُبنى الموقع.
    if "--list" in sys.argv or "--write" in sys.argv:
        flag = "--list" if "--list" in sys.argv else "--write"
        sys.exit(_list([a for a in sys.argv[sys.argv.index(flag) + 1:] if not a.startswith("--")],
                       write="--write" in sys.argv))
    sys.exit(_run())
