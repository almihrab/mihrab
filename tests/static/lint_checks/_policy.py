# -*- coding: utf-8 -*-
"""ملفّاتُ السياسة المؤسّسيّة في شجرةٍ مبنيّة [BR-05]: موضعُها، وقراءتُها، ووجهاتُ المنبع فيها، ورابطُ صفحة محراب الذي
يضعه `build/patch_policy_links.py`.

مساعدٌ بلا فحوص: تستورده مرآةُ build.sh (‏`build/build_sh.py`، شاهدُ وجهة المنبع في رُقَع البناء) ويختبره
tests/static/test_upstream_flag.py. منقولٌ من نقطة الدخول كما هو [TST-04].
"""
import functools
import os

from lint_checks._framework import ROOT


# ── ملفّاتُ السياسة المؤسّسيّة في شجرةٍ مبنيّة [BR-05] ──
# يولّدها `policyGenerator.ts` في `.build/policies/<منصّة>` وتنسخها gulp إلى `policies/` تحت
# جذر التطبيق: ‏`<شجرة>/policies/*.admx|adml` على ويندوز، و`resources/app/policies/policy.json`
# على لينكس، و`*.app/Contents/Resources/app/policies/*.mobileconfig|<لغة>/*.plist` على ماك.
# فمجلّدُ السياسة هو `policies` **في جذر الشجرة أو تحت `app`** لا أيُّ مجلّدٍ بهذا الاسم: حزمةٌ في
# ‏`node_modules/*/policies/` (كـ@azure) ليست ملفَّ سياسة. ويُلتقَط خارجَه `.plist|.mobileconfig`
# يحمل `pfm_` أو `PayloadType` إن نقلته gulp يومًا؛ أمّا Info.plist وأخواتُه فلا يحملانهما.
def _policy_dir(parts):
    return any(p == "policies" and (i == 0 or parts[i - 1] == "app") for i, p in enumerate(parts))


def _policy_files(tree):
    """⇒ [(مسارٌ نسبيٌّ للشجرة، محتوًى، أفي مجلّد السياسة)] لكلّ ملفّ سياسةٍ مشحونٍ فيها.

    ويُقرأ بالبادئة `\\\\?\\` على ويندوز احتياطًا لجذرٍ طويل: مساراتُ الشجرة تتجاوز MAX_PATH حين
    يطول جذرُ نسخة العمل (قِيس على المسح القديم الذي فتح كلَّ `.js`؛ ملفّاتُ السياسة اليومَ قصيرة).
    وكان يُبتلَع `OSError` لذلك، فملفُّ سياسةٍ لا يُقرأ يمرّ أخضرَ بلا قياس. صار كلُّ خطأِ قراءةٍ أو
    مسحٍ فشلًا.
    """
    top = os.path.abspath(tree)
    if os.name == "nt" and not top.startswith("\\\\?\\"):
        top = "\\\\?\\" + top

    def _fail(e):
        raise AssertionError(f"تعذّر مسحُ {e.filename} — لا يُقاس ملفُّ السياسة [BR-05]: {e}")

    out = []
    for base, _dirs, files in os.walk(top, onerror=_fail):
        rel = os.path.relpath(base, top)
        parts = [] if rel == os.curdir else rel.split(os.sep)
        in_dir = _policy_dir(parts)
        for fn in sorted(files):
            if not (in_dir or fn.endswith((".plist", ".mobileconfig"))):
                continue
            try:
                with open(os.path.join(base, fn), "rb") as f:
                    body = f.read()
            except OSError as e:
                _fail(e)
            if in_dir or b"pfm_" in body or b"PayloadType" in body:
                out.append(("/".join(parts + [fn]), body, in_dir))
    return out


# هويّةُ المنبع التي لا تُكتَب في ملفّ سياسةٍ مشحون. والأولى **اسمُه كلُّه** لا وجهتُه وحدها:
# كانت `VSCodium/vscodium` (رقعةٌ كتبتها في `pfm_app_url`)، فمرّ تحتها `!!ORG_NAME!!` بـ`VSCodium`
# في مفتاح السجلّ `Software\Policies\VSCodium\Mihrab` و`PayloadOrganization` — والاسمُ يشمل
# الوجهة. و`aka.ms` مختصرُ روابطِ مايكروسوفت: وصفُ `AllowedExtensions` كان يحيل إليه
# (‏`patch_policy_links.py`). تُقاس في test_upstream_flag.py إبرةً إبرة.
_POLICY_UPSTREAM = (b"VSCodium", b"code.visualstudio.com", b"aka.ms")


# رابطُ صفحة محراب كما يكتبه `patch_policy_links.py` — شاهدٌ إيجابيٌّ في ملفّات السياسة المشحونة.
# ويُحمَّل حين يُطلَب لا عند استيراد هذه الوحدة: مرقِّعٌ معطوبٌ كان يُسقط الفحوصَ كلَّها عند
# الاستيراد لا فحصَ [BR-05] وحده (قِيس).
# ‏المسارُ يُثبَّت عند الاستيراد: الاختباراتُ تبدّل `ROOT` إلى مستودعٍ مُختلَقٍ بلا `build/`، والرابطُ
# يُقرأ دائمًا من مرقِّع المستودع الحقيقيّ.
_POLICY_LINKS_PY = os.path.join(ROOT, "build", "patch_policy_links.py")


@functools.lru_cache(maxsize=None)
def _policy_link():
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("_policy_link_const", _POLICY_LINKS_PY)
    _m = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_m)
    return _m.LINK.encode("utf-8")


def _policy_leaks(found):
    """⇒ [(مسارٌ نسبيّ، الوجهة)] لكلّ وجهةِ منبعٍ في ملفّات `_policy_files`."""
    return [(rel, n.decode()) for rel, body, _d in found for n in _POLICY_UPSTREAM if n in body]


def _policy_tree_problems(up):
    """⇒ (مشكلات، أقِيست شجرةُ سطح مكتب) لكلّ `VSCode-*` تحت `up`، ولـ`vscode-web` إن وُجد.

    والاسمُ يُطابَق بحالة حروفه: `glob` على ويندوز لا يميّزها، فكان `VSCode-*` يلتقط
    ‏`vscode-web` و`vscode-reh-*` شجرةَ سطح مكتب (قِيس) — والخادمُ لا يشحن ملفَّ سياسة.
    ومرسًى موجب على كلّ شجرةِ سطح مكتب: مسحٌ لا يجد `policies/` يخضرّ بلا قياس.
    والشجرةُ الثابتة تُمسَح **بلا مرسى**: لا يشحن المتصفّحُ ملفَّ سياسةٍ (قِيس: صفرٌ فيها)، فلا
    يُطلَب فيها ولا يحمرّ غيابُه. ويبقى مسحُها حارسًا على أن تبلغها gulp يومًا.
    """
    import glob as _glob
    trees = sorted(p for p in _glob.glob(os.path.join(up, "VSCode-*"))
                   if os.path.isdir(p) and os.path.basename(p).startswith("VSCode-"))
    web = os.path.join(up, "vscode-web")
    out = []
    for tree in trees + ([web] if os.path.isdir(web) else []):
        name = os.path.basename(tree)
        found = _policy_files(tree)
        # وشاهدٌ إيجابيّ: الرقعةُ بلغت المولِّد. ‏`policy.json` لينكس قيمٌ بلا أوصاف، فالشاهدُ على
        # ملفّات ADML وplist وحدها؛ ومرقِّعٌ يحذف الرابطَ أو ترميزٌ يُفسد مرساتَه يمرّ من الغياب.
        described = [b for r, b, _d in found if r.endswith((".adml", ".plist"))]
        if described and not any(_policy_link() in b for b in described):
            out.append("لا ملفَّ سياسةٍ في " + name + " يحمل رابطَ صفحة محراب (" + _policy_link().decode()
                       + ") — الرقعةُ لم تبلغ المولِّد، أو أفسد الترميزُ المرساة [BR-05]")
        # وشجرتا ويندوز وماك تحملان الوصفَ حتمًا (ADML وplist بلغة كلٍّ منهما)، فخلوُّهما منه يعني أنّ
        # الشاهدَ أعمى لا أنّ الرابطَ سليم — والمرسى أدناه يرضيه ملفُّ ADMX وحده.
        if not described and ("-win32-" in name or "-darwin-" in name):
            out.append("لا ملفَّ ADML أو plist في " + name + " — الشاهدُ على رابط صفحة محراب لا يقيس "
                       "شيئًا؛ تغيّرت أسماءُ ملفّات السياسة؟ [BR-05]")
        if tree != web and not any(d for _r, _b, d in found):
            out.append("لا ملفَّ سياسةٍ في " + name + " (لا `policies/` في جذر الشجرة ولا تحت "
                       "`app`) — نُقلت؟ حدِّث `_policy_files` (‏tests/static/lint_checks/_policy.py)، فالمسحُ لا يقيس شيئًا [BR-05]")
        out += ["ملفُّ سياسةٍ مشحونٌ يحمل هويّةَ المنبع (" + u + "): " + name + "/" + rel + " [BR-05]"
                for rel, u in _policy_leaks(found)]
    return out, bool(trees)
