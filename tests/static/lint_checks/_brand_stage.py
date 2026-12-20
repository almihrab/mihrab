# -*- coding: utf-8 -*-
"""كتلةُ تجهيز الهويّة في `build/build.sh` ومواضعُ رسائل الهويّة [L0-7] [TST-04].

مساعدٌ بلا فحوص: تستورده مرآتا `build/build.sh` (حارسُ التجهيز) و`build/patch_bundle_extensions.py` (الفحصُ
السلوكيّ يشغّل كتلةَ التجهيز قبل الحقن)، و`_diff_msg` مرآةُ `build/patch_filetype_icons.py` أيضًا. منقولٌ من نقطة الدخول كما هو.
"""
from lint_checks._sh import _sh_expand


# ── مواضعُ الرسائل، وشكلُ كتلة التجهيز (من نقطة الدخول)
_INJECT_WHERE = " (الكتلة: build/patch_bundle_extensions.py · الجدول: assets/branding/manifest.py)"


_STAGE_WHERE = " (الكتلة: build/build.sh · الجدول: assets/branding/manifest.py BRANDING_STAGE)"


def _diff_msg(head, parts, where=None):
    """«رأس: وصفٌ [عناصر] · وصفٌ [عناصر]» بالأجزاء غير الفارغة وحدها، وأين يُصلَح."""
    body = " · ".join(f"{label}: {sorted(items)}" for label, items in parts if items)
    return f"{head} — {body}{_INJECT_WHERE if where is None else where}"


_STAGE_FIXED = ('BRAND_SRC="$ROOT/assets/branding"', 'BRAND_STAGE="$UP/.mihrab-branding"',
                'rm -rf "$BRAND_STAGE"; mkdir -p "$BRAND_STAGE"')


def _stage_errors(lines):
    """(أخطاء، المفحوصُ بـ[[ -f ]]، أزواجُ (مصدر، اسم)) لكتلة التجهيز في build.sh. أسطرٌ لا ملفّ.

    كلُّ سطرٍ يذكر `$BRAND_SRC` أو `$BRAND_STAGE` يُطابَق **كاملًا** بأحد أشكالٍ معروفة، فلا يمرّ سطرٌ
    معطَّل (‏`: …`، ‏`echo cp …`) ولا `|| true`. ومجلّدُ التجهيز هو الذي يقرؤه الحقن
    (‏`.mihrab-branding`) ويُنشأ قبل النسخ. والمشروطُ تحت شرطٍ واحدٍ بمصدره هو."""
    import re
    errs, tested, pairs = [], set(), set()
    one = re.compile(r'^\[\[ -f "\$BRAND_SRC/([^"]+)" \]\] && cp -f "\$BRAND_SRC/([^"]+)" "\$BRAND_STAGE/([^"]+)"$')
    ifl = re.compile(r'^if \[\[ -f "\$BRAND_SRC/([^"]+)" \]\]; then$')
    cpl = re.compile(r'^cp -f "\$BRAND_SRC/([^"]+)" "\$BRAND_STAGE/([^"]+)"$')
    for_re = re.compile(r"^for (\w+) in ([\w. -]+?);\s*do$")
    stack, fixed, assigns, order = [], {f: 0 for f in _STAGE_FIXED}, [], []
    for ln in lines:
        t = ln.strip()
        if not t:
            continue
        if t.startswith("BRAND_STAGE="):
            assigns.append(t)
        if t in fixed:
            fixed[t] += 1
            order.append(t)
            if stack:
                errs.append(f"سطرُ مجلّد التجهيز داخل حلقةٍ أو شرط: {t}")
            continue
        m = for_re.match(t)
        if m:
            stack.append(("for", m.group(1), m.group(2).split()))
            continue
        m = ifl.match(t)
        if m:
            stack.append(("if", m.group(1)))
            continue
        if t in ("done", "fi"):
            if stack and stack[-1][0] == ("for" if t == "done" else "if"):
                stack.pop()
            else:
                errs.append(f"«{t}» بلا ما يغلقه في كتلة التجهيز")
            continue
        loops = {f[1]: f[2] for f in stack if f[0] == "for"}
        ifs = [f[1] for f in stack if f[0] == "if"]
        m = one.match(t)
        if m:
            if m.group(1) != m.group(2):
                errs.append(f"سطرُ تجهيزٍ يفحص {m.group(1)} وينسخ {m.group(2)}: {t}")
            if ifs:
                errs.append(f"سطرُ تجهيزٍ تحت شرطٍ آخر {ifs}: {t}")
            for x, _x2, y in _sh_expand(loops, m.group(1), m.group(2), m.group(3)):
                tested.add(x)
                pairs.add((x, y))
            continue
        m = cpl.match(t)
        if m:
            if ifs != [m.group(1)]:
                errs.append(f"نسخٌ من {m.group(1)} تحت الشروط {ifs} لا تحت ‎[[ -f ]]‎ مصدرِه وحده: {t}")
            for x, y in _sh_expand(loops, m.group(1), m.group(2)):
                tested.add(x)
                pairs.add((x, y))
            continue
        if re.match(r'^echo "[^"]*"$', t) or t.startswith("BRAND_STAGE="):
            continue  # ‏echo مقبول؛ وإسنادُ BRAND_STAGE غيرُ الحرفيّ له رسالتُه الدقيقة أدناه
        # قائمةٌ بيضاء: ما لم يكن شكلًا معروفًا فخطأ (مجموعةٌ مشروطة، إسنادٌ ثانٍ، rm، …).
        errs.append(f"سطرُ تجهيزٍ بشكلٍ غير معروف (معطَّل، أو `|| true`، أو مجلّدٌ آخر، أو شرطٌ يلفّه؟): {t}"
                    f"{_STAGE_WHERE}")
    if fixed[_STAGE_FIXED[1]] == 0:
        errs.append(f"BRAND_STAGE يجب أن يكون \"$UP/.mihrab-branding\" حرفيًّا (الحقنُ يقرأ ../.mihrab-branding)؛ "
                    f"وُجد: {assigns or 'لا إسنادَ له'}{_STAGE_WHERE}")
    for f, n in fixed.items():
        if n > 1 or (n == 0 and f != _STAGE_FIXED[1]):
            errs.append(f"«{f}» يرد {n} مرّة في كتلة التجهيز والمطلوب مرّةٌ واحدة{_STAGE_WHERE}")
    if all(fixed.values()) and order.index(_STAGE_FIXED[2]) < order.index(_STAGE_FIXED[1]):
        errs.append(f"«{_STAGE_FIXED[2]}» قبل إسناد BRAND_STAGE{_STAGE_WHERE}")
    if stack:
        errs.append(f"كتلةٌ لم تُغلق في التجهيز: {[f[0] for f in stack]}")
    errs = [e if "(الكتلة:" in e or "(الجدول:" in e else e + _STAGE_WHERE for e in errs]
    return errs, tested, pairs


_STAGE_START, _STAGE_END = 'BRAND_SRC="$ROOT/assets/branding"', 'BSH="$UP/build.sh"'
_STAGE_SRC, _STAGE_FIX = "build/build.sh", "tests/static/lint_checks/_brand_stage.py (‏_STAGE_START/_STAGE_END)"
