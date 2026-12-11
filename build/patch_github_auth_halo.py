#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""هالةُ الشعار ولونُ الروابط في صفحة الدخول بحساب GitHub بألوان محراب [BR-08] — الطبقة 3.

## المشكلة

بعد الدخول بحساب GitHub يفتح امتدادُ المصادقة صفحةً في المتصفّح (‏`extensions/github-authentication/media/`).
شعارُها صار قوسَ محراب (‏`BRANDING_AUTH_ASSETS`)، لكنّه يصعد بحركة ‏`rise-and-glow` وحوله هالةٌ
(‏`drop-shadow`) بأزرق VS Code ‏`rgba(0, 122, 204, …)`، وفرعُ Insiders بأخضرَ مزرقّ ‏`rgba(36, 191, 165, …)`.
فيظهر لونُ VS Code حول قوسنا التيليّ. وروابطُها (‏«فافتح هذا الرابط») بأزرق روابط VS Code
(‏`--vscode-textLink-foreground`: ‏`#4daafc` داكنًا و`#005FB8` فاتحًا)، بلا خطٍّ تحتها إلّا عند المرور.

## الحلّ

في `auth.css`:
  • لونُ الهالة في متغيّراتها الثمانية (‏`--vscode-filter-{0,50,70,100}` و`--vscode-insiders-filter-*`) ←
    تيلُ القوس (‏`BRANDING_GITHUB_AUTH_HALO` في `assets/branding/manifest.py`)، بالشفافيّات نفسها. والمجموعتان
    معًا: لا يحوي اسمُ تطبيقنا «insiders» اليوم، لكن لا مسارَ يُظهر لونًا آخر.
  • لونُ الروابط ← لونُ روابط سمتَي محراب (‏`textLink.foreground` في `mihrab-dark`/`mihrab-light`): السمةُ
    مصدرُه الواحد، فما يراه المستخدمُ في المحرّر يراه هنا. لا تيلُ القوس: على خلفيّة الصفحة ‎3.9:1‎ داكنًا
    و‎4.23:1‎ فاتحًا، دون ‎4.5:1‎ لنصّ الرابط. وكلٌّ من الإعلانين يقع **مرّةً واحدة** بقيمته في المنبع.
  • والرابطُ مسطَّرٌ دائمًا: يقع داخل جملة، ولونُه عن النصّ حوله ‎≈1.5:1‎، فاللونُ وحده لا يميّزه [WCAG 1.4.1].
  • ولا يبقى لونا هالة المنبع ولا لونا روابطه بأيّ صيغة: ما بقي منها خارج الإعلانات قاعدةٌ لم نقرأها، فيفشل البناء.
  • الحركةُ تبقى (مرّةً واحدة، 1.8 ثانية، وتنتهي ساكنة)، وتُضاف قاعدةُ ‏`prefers-reduced-motion` الغائبةُ في
    المنبع: من طلب تقليلَ الحركة يرى الحالةَ الأخيرة (الهالةُ كاملة) بلا صعود.

كلُّ متغيّرٍ من الثمانية يقع **مرّةً واحدة** وإلّا يفشل البناء، ولا يُرقَّع ملفٌّ فيه قاعدةُ تقليل حركةٍ سلفًا.
ومُرقَّعٌ سلفًا يُتخطّى (الوسمُ تعليقُ CSS). يتبع نهاياتِ الملفّ [CRLF-01]. كتابةٌ ذرّيّة.
الاستعمال: python patch_github_auth_halo.py <مسار auth.css>
"""
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# [URL-04 · L3-03]. ويُستورَد بلا بايتكود: لا يترك المرقِّعُ `__pycache__` في build/lib.
_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.join(_HERE, "lib")
if not os.path.isfile(os.path.join(_LIB, "urls.py")):
    sys.exit("❌ لا build/lib/urls.py بجوار المرقِّع (" + _HERE + ") — يُشغَّل من build/ في المستودع "
             "(‏patches/apply.py)، لا من نسخةٍ في موضعٍ آخر [URL-04]")
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
sys.path.insert(0, _LIB)
try:
    import urls  # noqa: E402
finally:
    sys.dont_write_bytecode = _dwb
    sys.path.remove(_LIB)

ROOT = urls.ROOT


def halo():
    """لونُ الهالة ‎#RRGGBB‎ من جداول الهويّة عبر المحمِّل الوحيد، من الجذر. عند الحاجة لا عند الاستيراد [L3-03]."""
    sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
    _was, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        import manifests  # noqa: E402
    finally:
        sys.dont_write_bytecode = _was
        sys.path.pop(0)
    return manifests.branding(ROOT).BRANDING_GITHUB_AUTH_HALO


# سمتا محراب: لونُ روابط الصفحة منهما (الداكنةُ افتراضُ الصفحة، والفاتحةُ تحت ‎prefers-color-scheme: light‎).
THEMES = ("extensions/mihrab-themes/themes/mihrab-dark-color-theme.json",
          "extensions/mihrab-themes/themes/mihrab-light-color-theme.json")


def links():
    """(الداكن، الفاتح): ‏`textLink.foreground` من سمتَي محراب، و‏None مكانَ ما ليس ‎#RRGGBB‎ أو غاب."""
    out = []
    for rel in THEMES:
        with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as f:
            value = json.load(f).get("colors", {}).get("textLink.foreground")
        out.append(value if re.fullmatch(r"#[0-9A-Fa-f]{6}", value or "") else None)
    return tuple(out)


MARK ="/* mihrab-github-halo */"
NAMES = [f"--vscode-{p}filter-{n}" for p in ("", "insiders-") for n in (0, 50, 70, 100)]
# ‏‎--vscode-filter-50: drop-shadow(0 4px 12px rgba(0, 122, 204, 0.15));‎ — اللونُ وحده يُبدَّل، والإزاحةُ والشفافيّة تبقيان.
DECL = re.compile(r"(?P<name>--vscode-(?:insiders-)?filter-\d+)(?P<pre>:\s*drop-shadow\([^;()]*rgba\()"
                  r"(?P<rgb>\s*\d+\s*,\s*\d+\s*,\s*\d+)(?P<post>\s*,\s*[0-9.]+\s*\)\s*\)\s*;)")
# لونا هالة المنبع بأيّ صيغة (‏rgba/rgb بفواصل أو مسافات، أو سداسيّ): ما بقي منهما بعد تلوين المتغيّرات قاعدةٌ لم نقرأها.
VSCODE = re.compile(r"rgba?\(\s*0\s*[,\s]\s*122\s*[,\s]\s*204\b|rgba?\(\s*36\s*[,\s]\s*191\s*[,\s]\s*165\b"
                   r"|#007acc(?:[0-9a-f]{2})?\b|#24bfa5(?:[0-9a-f]{2})?\b|#4daafc\b|#005fb8\b", re.I)
# إعلانا لون الروابط في المنبع (الداكنُ في ‎:root‎ ثمّ الفاتح)، كلٌّ مرّةً واحدة بقيمته.
LINK_DECLS = ("--vscode-textLink-foreground: #4daafc;", "--vscode-textLink-foreground: #005FB8;")
ICON = ".vscode-icon {"
REDUCED = "prefers-reduced-motion"
RULE = ("\n" + MARK + "\n"
        "@media (prefers-reduced-motion: reduce) {\n"
        "\t.vscode-icon {\n"
        "\t\tanimation: none;\n"
        "\t\tfilter: var(--vscode-filter-100);\n"
        "\t}\n"
        "}\n"
        "\n"
        "a {\n"
        "\ttext-decoration: underline;\n"
        "\ttext-underline-offset: 0.2em;\n"
        "}\n")


def rgb(hex_color):
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", hex_color or ""):
        return None
    return ", ".join(str(int(hex_color[i:i + 2], 16)) for i in (1, 3, 5))


def patch(text):
    """(النصُّ المرقَّع، رسالةُ خطأ أو None). النصُّ مرقَّعٌ سلفًا يعود كما هو."""
    if MARK in text:
        return text, None
    color = rgb(halo())
    if color is None:
        return text, f"BRANDING_GITHUB_AUTH_HALO «{halo()}» ليس ‎#RRGGBB‎ [BR-08]"
    link = links()
    if None in link:
        return text, f"‏textLink.foreground في سمتَي محراب {link} ليس ‎#RRGGBB‎ — من {THEMES} [BR-08]"
    for decl in LINK_DECLS:
        if text.count(decl) != 1:
            return text, (f"«{decl}» وقع {text.count(decl)} مرّةً لا مرّةً واحدة — تغيّرت ورقةُ المنبع، "
                          "ولا يُرقَّع موضعٌ لم يُقرأ [BR-08]")
    found = [m.group("name") for m in DECL.finditer(text)]
    for name in NAMES:
        if found.count(name) != 1:
            return text, (f"«{name}: drop-shadow(… rgba(…))» وقع {found.count(name)} مرّةً لا مرّةً واحدة — "
                          "تغيّرت ورقةُ المنبع، ولا يُرقَّع موضعٌ لم يُقرأ [BR-08]")
    unknown = sorted(set(found) - set(NAMES))
    if unknown:
        return text, f"متغيّراتُ هالةٍ لا نعرفها: {unknown} — تغيّرت ورقةُ المنبع [BR-08]"
    if text.count(ICON) != 1:
        return text, f"«{ICON}» وقع {text.count(ICON)} مرّةً لا مرّةً واحدة — تغيّرت ورقةُ المنبع [BR-08]"
    if REDUCED in text:
        return text, f"في الورقة «{REDUCED}» سلفًا — المنبعُ أضاف قاعدتَه، فراجِع قبل أن نضيف ثانية [BR-08]"
    text = DECL.sub(lambda m: m.group("name") + m.group("pre") + color + m.group("post"), text)
    for decl, value in zip(LINK_DECLS, link):
        text = text.replace(decl, decl.split("#")[0] + value + ";")
    left = VSCODE.search(text)
    if left:
        return text, (f"لونُ VS Code «{left.group(0)}» خارج متغيّرات الهالة والروابط —المنبعُ أضاف قاعدةً لم نقرأها، "
                      "فراجِعها قبل الترقيع [BR-08]")
    nl = "\r\n" if "\r\n" in text else "\n"
    text = text.rstrip("\r\n") + nl + RULE.replace("\n", nl)
    return text, None


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_github_auth_halo.py <مسار auth.css>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
        return 1
    if MARK in text:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0
    new, err = patch(text)
    if err:
        print(f"⚠️ {err}", file=sys.stderr)
        return 1
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(new)
        os.replace(tmp, path)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return 1
    print("✅ رُقِّع auth.css (صفحةُ دخول GitHub: هالةُ الشعار بتيل القوس، وروابطُ سمة محراب، وتقليلُ الحركة).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
