# -*- coding: utf-8 -*-
"""‏`build/package_assets.sh`: نسخةُ `inno_updater` المثبَّتة هي نسخةُ VSCodium الحاضرة [SIGN-06]، وكلُّ منصّةٍ
تُعلنها صفحةُ التنزيل لها فرعُ تغليفٍ فيه وصفٌّ في مصفوفة البناء [PKG-01].

نثبّت النسخةَ والبصمةَ لـx64 وarm64 [UPD-06]، و`.upstream/build.sh` يبدّل أداةَ x64 بنسخته (‏`INNO_VERSION` في
‏`build/windows/install_inno_update.sh`) قبلنا. فإن رفعت VSCodium نسختَها (إصلاحٌ في التحديث مثلًا) بقينا على
القديمة بصمت، ولا يقول ذلك إلّا تنبيهٌ في سجلّ التغليف لا يقرؤه أحد. فيُقرأ رقمُها هنا في وظيفة البناء حيث
‏`.upstream` حاضر: الاختلافُ يُرى فيُرفع رقمُنا وبصمتُنا معه، لا انحرافٌ صامت. والمساواةُ تامّة: إن احتجنا يومًا
أن نسبق VSCodium أو نتأخّر عنها عمدًا، فذاك قرارٌ يغيّر هذا الفحصَ نفسَه، ويُكتب سببُه فيه.

وفحصُ PKG-01 في آخر الملفّ منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.package_assets_sh` (ثانية)،
و`--where build/package_assets.sh` يسردها.
"""
import os
import re

from lint_checks._framework import ROOT, _read, _upstream, check

_VSCODIUM = "build/windows/install_inno_update.sh"


@check("نسخةُ inno_updater المثبَّتة في package_assets.sh هي نسخةُ VSCodium الحاضرة [SIGN-06]",
       subject="build/package_assets.sh")
def _inno_updater_version_matches_vscodium():
    ours = re.search(r'^INNO_UPDATER_VERSION="([0-9.]+)"$', _read(os.path.join(ROOT, "build", "package_assets.sh")), re.M)
    assert ours, "package_assets.sh بلا INNO_UPDATER_VERSION [SIGN-06]"
    p = _upstream(_VSCODIUM, "نسخةُ inno_updater في VSCodium [SIGN-06]")
    if not p:
        return
    theirs = re.search(r'^INNO_VERSION="([0-9.]+)"\s*$', _read(p), re.M)
    assert theirs, f"‏.upstream/{_VSCODIUM} بلا INNO_VERSION — تغيّرت طريقةُ VSCodium في تبديل الأداة؟ [SIGN-06]"
    assert theirs.group(1) == ours.group(1), (
        f"VSCodium على inno_updater {theirs.group(1)} ونحن على {ours.group(1)} (‏build/package_assets.sh): "
        "ارفع INNO_UPDATER_VERSION وبصمتَه إلى نسختها [SIGN-06]")


# ── كلُّ منصّةٍ تُعلنها صفحةُ التنزيل تُبنى وتُغلَّف [PKG-01] (من نقطة الدخول)
@check("كلُّ منصّةٍ تُعلِنُها الصفحةُ تُبنى وتُغلَّف [PKG-01]",
       subject="build/package_assets.sh", reads=["site/data/site.json", ".github/workflows/build-matrix.yml"])
def _every_advertised_platform_is_actually_built():
    """صفحةُ التنزيل تُعلِن ثمانيَ منصّاتٍ ولا يُبنى منها إلّا ثلاث.

    والأثرُ ليس نقصَ ميزةٍ بل **إعلانٌ يُنقَض في الشاشة نفسِها**: خمسةُ صفوفٍ
    رماديّةٍ تقول «لم يُبنَ بعد» من ثمانٍ — أي أنّ أغلبَ الجدول «لا»، والانطباعُ
    الأوّل «مشروعٌ ناقص». وجدولُ المتطلّبات تحتَه يَعِد صراحةً بـ«macOS 12 أو
    أحدث · Intel أو Apple Silicon» — وعدٌ في الجدول ونقضُه في الجدول نفسِه.

    والضلعان يُقاسان معًا لأنّ أحدَهما وحدَه لا يكفي: فرعُ تغليفٍ بلا صفٍّ في
    المصفوفة شيفرةٌ لا تُشغَّل، وصفٌّ بلا فرعٍ وظيفةُ ساعةٍ تنتهي بلا ملفّ.
    """
    import json as _json
    import re as _re

    site = _json.loads(_read(os.path.join(ROOT, "site", "data", "site.json")))
    ids = [p["id"] for p in site["platforms"]]
    assert len(ids) >= 6, (
        "لم تُقرَأ إلّا %d منصّةً في صفحة التنزيل — تغيّرت البنية؛ لا يُترَك "
        "الحارسُ يقيس الهواء [PKG-01]" % len(ids))

    # ── ١ · المُغلِّفُ يعرف كلَّ معرّف ──
    # المعرّفاتُ فيه مكتوبةٌ بمعماريّةٍ متغيّرة (`win-$VSCODE_ARCH-zip`)، فيُوضَع
    # مكانَها ما يطابقها قبل المقارنة.
    pkg_raw = _read(os.path.join(ROOT, "build", "package_assets.sh"))

    # ── ويُقاس النصُّ **الحيّ** لا التعليقات ──
    # كان المقياسُ يقرأ الملفَّ خامًّا، فحذفُ حلقة التحقّق كلِّها مع إبقاء أضلاعها
    # الثلاثة في تعليقٍ يمرّ أخضرَ حرفًا بحرف (قِيس: مرّت، و`bash -n` سليم).
    # فالاشتراطُ على ثلاث سلاسلَ بدل واحدةٍ لم يُغلق الثقب — نقله من سلسلةٍ إلى
    # ثلاث. والإغلاقُ هو تجريدُ التعليقات.
    def _sh_strip(text):
        out = []
        for line in text.splitlines(True):
            q = None
            for i, ch in enumerate(line):
                if q:
                    if ch == q:
                        q = None
                elif ch in "'\"":
                    q = ch
                elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
                    line = line[:i] + ("\n" if line.endswith("\n") else "")
                    break
            out.append(line)
        return "".join(out)

    pkg = _sh_strip(pkg_raw)

    # ‏`want` لا مجرّدُ ورودٍ في الملفّ: الاسمُ يظهر في السكربت ثلاثَ مرّاتٍ
    # (الشرطُ ومهمّةُ gulp واسمُ المخرَج)، فـ«موجودٌ في النصّ» أضعفُ ممّا يلزم.
    #
    # ⚠️ **وحدُّ هذا الحارس معلَنٌ هنا**: هو يقيس أنّ الاسمَ مكتوبٌ في شرطِ `want`،
    # **لا أنّ الفرعَ يُنفَّذ**. فمن لفَّ الفرعَ بشرطٍ كاذبٍ أو أفرغ جسمَه يمرّ
    # خضراءَ عليه (جُرِّب: مرّت). وتنفيذُ Bash ساكنًا ليس متاحًا، فالطبقةُ التي
    # تمسك ذلك هي **وقتُ التشغيل**: `package_assets.sh` يتحقّق في نهايته أنّ كلَّ
    # أصلٍ طُلِب قد وُلِد له ملفٌّ فعلًا، ويسقط بخطأٍ يسمّي المنصّةَ إن لم يُولَد.
    # حارسان في طبقتين، وادّعاءُ كلٍّ منهما بقدره — **وهذا الحارسُ يشترط بقاءَ
    # أخيه**: إفراغُ تلك الحلقة في السكربت كان يمرّ خضراءَ هنا، فتنهار الطبقةُ
    # الثانيةُ بلا أثرٍ بينما يُحيل هذا التعليقُ إليها.
    # والشرطُ على **الحلقة** لا على الرسالة: إبقاءُ السلسلة في تعليقٍ مع إفراغ
    # الحلقة كان يمرّ أخضر. فتُشترَط أضلاعُها الثلاثةُ معًا — المسحُ والشرطُ
    # والخروج — إذ لا ينفع واحدٌ منها بلا صاحبَيه.
    # ‏و`exit 1` مقيَّدٌ بكتلة `_missing`: في السكربت `exit 1` كثيرةٌ غيرُها، فشرطُه على الملفّ كلِّه يصدق دائمًا.
    _born = _re.search(r'^if \[\[ -n "\$_missing" \]\]; then\n(.*?)^fi$', pkg, _re.M | _re.S)
    for _need, _has in (('for a in $ASSETS', 'for a in $ASSETS' in pkg),
                        ('compgen -G "$DIST/$STEM-$a."*', 'compgen -G "$DIST/$STEM-$a."*' in pkg),
                        ("exit 1` في كتلة `_missing", bool(_born and _re.search(r'^\s*exit 1\s*$', _born.group(1), _re.M)))):
        assert _has, (
            "فحصُ «كلُّ أصلٍ طُلِب قد وُلِد» ناقصٌ في `build/package_assets.sh`: "
            "ينقص `%s`. وهو الطبقةُ الوحيدةُ التي تمسك فرعًا مكتوبًا لا يُنفَّذ — "
            "وبدونه يخرج المُغلِّفُ بـ0 و`dist/` فارغة، ويرفع `upload-artifact` "
            "لا شيء، والسيرُ أخضر [PKG-01]" % _need)
    # ‏`codesign --verify` كذلك: بناءُ ماك بلا توقيعٍ صالحٍ لا يُقلِع على Apple
    # Silicon البتّة (النواةُ ترفض تنفيذَه)، وذلك عطبٌ لا يظهر إلّا عند المستخدم.
    assert "codesign --verify" in pkg, (
        "‏`codesign --verify` زال من `build/package_assets.sh` — فتوقيعٌ فاشلٌ "
        "يمرّ صامتًا، وحزمةُ ماك تُشحَن غيرَ قابلةٍ للإقلاع على Apple Silicon [PKG-01]")
    assert "طُلِبَ تغليفُها ولم يُولَد لها ملفّ" in pkg, (
        "فحصُ «كلُّ أصلٍ طُلِب قد وُلِد» زال من `build/package_assets.sh` — وهو "
        "الطبقةُ الوحيدةُ التي تمسك فرعًا مكتوبًا لا يُنفَّذ. وبدونه يخرج المُغلِّفُ "
        "بـ0 و`dist/` فارغة، ويرفع `upload-artifact` لا شيء، والسيرُ أخضر [PKG-01]")
    def _covered(pid):
        cands = {pid}
        for arch in ("x64", "arm64"):
            cands.add(pid.replace("-" + arch + "-", "-$VSCODE_ARCH-"))
            if pid.endswith("-" + arch):
                cands.add(pid[:-len(arch)] + "$VSCODE_ARCH")
        return any(_re.search(r'want\s+"?' + _re.escape(c) + r'"?(\s|$|;|\|)', pkg)
                   for c in cands)

    missing_pkg = [p for p in ids if not _covered(p)]
    assert not missing_pkg, (
        "منصّةٌ تُعلِنُها صفحةُ التنزيل ولا فرعَ تغليفٍ لها في "
        "`build/package_assets.sh`:\n       " + "\n       ".join(missing_pkg)
        + "\n       الأثر: صفٌّ رماديٌّ دائمٌ يقول «لم يُبنَ بعد» ولا شيءَ يبنيه [PKG-01].")

    # ── ٢ · والمصفوفةُ تطلُبه فعلًا ──
    wf = _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
    declared = set()
    for m in _re.finditer(r"assets:\s*([A-Za-z0-9 _.-]+?)\s*[,}]", wf):
        declared.update(m.group(1).split())
    assert declared, (
        "لا حقلَ `assets:` في مصفوفة البناء — تغيّرت صيغةُ السير؛ يُحدَّث الحارس [PKG-01]")
    missing_ci = [p for p in ids if p not in declared]
    assert not missing_ci, (
        "منصّةٌ تُعلِنُها الصفحةُ ولا تبنيها مصفوفةُ البناء:\n       "
        + "\n       ".join(missing_ci)
        + "\n       الأثر: فرعُ تغليفٍ مكتوبٌ لا يُشغّلُه أحدٌ [PKG-01].")
    stray = [d for d in sorted(declared) if d not in ids and d != "web"]
    assert not stray, (
        "المصفوفةُ تبني معرّفًا لا تعرفه صفحةُ التنزيل: " + ", ".join(stray)
        + " — وظيفةُ ساعةٍ تُنتِج أصلًا لا يظهر في الجدول [PKG-01].")

    # ── ٣ · ونسخةُ الويب أصلٌ خارجَ الجدول [WEB-11] ──
    # لا صفَّ لها في الصفحة فلا يطلبها الضلعان أعلاه، ولا يراها أحدٌ إن سقطت: يبقى الإصدارُ بلا
    # نسخة ويب، ويبقى المضيفُ الثابتُ على السابق. فتُطلَب في صفِّ لينكس x64 وحدَه — مرّتان
    # أصلان بالاسم نفسِه يكتب ثانيهما فوق أوّلهما — وبفرعٍ يتحقّق من الشجرة قبل أن يحزمها.
    _web_rows = [m.group(1).strip() for m in _re.finditer(
        r"-\s*\{\s*name:\s*([^,]+),[^}]*?assets:\s*[^,}]*(?<![\w-])web(?![\w-])", wf)]
    assert _web_rows == ["لينكس x64"], (
        "نسخةُ الويب (‏`web` في `assets:`) تُحزَم من صفِّ «لينكس x64» وحدَه، ووُجدت في: %r — "
        "فإمّا إصدارٌ بلا نسخة ويب، وإمّا أصلان بالاسم نفسِه [WEB-11]" % (_web_rows,))
    for _need in ('want web', 'patch_web_host.py" --verify "$WEB"', 'web_tree.py" pack "$WEB" "$DIST/$STEM-web.tar.gz"'):
        assert _need in pkg, (
            "فرعُ نسخة الويب في `build/package_assets.sh` ينقصه `%s`: شجرةٌ لم تُتحقَّق تُحزَم كما هي، "
            "أو لا تُحزَم أصلًا [WEB-11]" % _need)
