#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«Trusted by Microsoft» يصير «Trusted by default in Mihrab» [BR-15 · T51 · قرار المالك D3] — الطبقة 3.

## العطب، من الشيفرة

فاصلُ قائمة الامتدادات الموثوقة في إدارة الحساب يقول «Trusted by Microsoft»، وتلميحُها «This extension is trusted by
Microsoft and always has access to this account»، وكذلك خوادمُ MCP، وفاصلُ نماذج اللغة في المحادثة. والقائمةُ في محراب
لا تقرّرها Microsoft: هي ‏`trustedExtensionAuthAccess` في product.json الذي يشحنه محراب. فالعبارةُ تنسب إلى غيرنا
قرارًا في منتجنا.

## ما يُرقَّع

النصُّ الإنجليزيّ الافتراضيّ داخل ‏`localize` في ثلاثة ملفّات، خمسةُ مواضع:
  • manageTrustedExtensionsForAccountAction.ts: الفاصلُ والتلميح.
  • manageTrustedMcpServersForAccountAction.ts: الفاصلُ والتلميح.
  • chatLanguageModelActions.ts: الفاصل.
المفاتيحُ لا تتغيّر، فتبقى ترجمةُ الحزمة تصل إليها، ويوحّدها `mihrab_brand.unify_terms` بالعربيّة («موثوقٌ افتراضيًّا في
محراب»). والاسمُ هنا حرفيّ: ‏`localize` لا يقبل إلّا نصًّا حرفيًّا يستخرجه البناء.

لكلّ موضعٍ عددٌ منتظَر: أقلُّ أو أكثرُ يُفشِل — المنبعُ تغيّر. ومُرقَّعٌ سلفًا (الجديدُ بعدده بلا قديم) يُتخطّى، والقديمُ
والجديدُ معًا نصفُ ترقيع يُفشِل. النصُّ داخل سطرٍ واحدٍ فلا تمسّه نهاياتُ الأسطر (LF أو CRLF) [CRLF-01]. كتابة ذرّيّة.

الاستعمال: python patch_trusted_label.py <جذر مصدر vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# ‏`FILES` مساراتٌ حرفيّة (يقرؤها المانيفست وL1 بالشجرة النحويّة).
FILES = [
    "src/vs/workbench/contrib/authentication/browser/actions/manageTrustedExtensionsForAccountAction.ts",
    "src/vs/workbench/contrib/authentication/browser/actions/manageTrustedMcpServersForAccountAction.ts",
    "src/vs/workbench/contrib/chat/browser/actions/chatLanguageModelActions.ts",
]
_EXT, _MCP, _CHAT = FILES

OLD_LABEL, NEW_LABEL = "Trusted by Microsoft", "Trusted by default in Mihrab"
_TIP = r" is trusted by {} and\nalways has access to this account"

# {ملفّ: [(القديم، العدد المنتظَر، الجديد)]} — الاقتباسُ جزءٌ من المرساة: النصُّ كلُّه لا بعضُه.
EDITS = {
    _EXT: [('"' + OLD_LABEL + '"', 1, '"' + NEW_LABEL + '"'),
           ('"This extension' + _TIP.format("Microsoft") + '"', 1,
            '"This extension' + _TIP.format("default in Mihrab") + '"')],
    _MCP: [('"' + OLD_LABEL + '"', 1, '"' + NEW_LABEL + '"'),
           ('"This MCP server' + _TIP.format("Microsoft") + '"', 1,
            '"This MCP server' + _TIP.format("default in Mihrab") + '"')],
    _CHAT: [("'" + OLD_LABEL + "'", 1, "'" + NEW_LABEL + "'")],
}


def apply_text(rel, text):
    """⇒ (النصّ الجديد، None) نجاحًا · (None، سبب) إخفاقًا · (text، "skip") مُرقَّعًا سلفًا."""
    plan = EDITS[rel]
    olds = [text.count(old) for old, _, _ in plan]
    news = [text.count(new) for _, _, new in plan]
    wants = [n for _, n, _ in plan]
    if any(news):
        if any(olds) or news != wants:
            return None, (f"القديمُ {olds} والجديدُ {news}، والمنتظَرُ الجديدُ {wants} بلا قديم: نصفُ ترقيع. "
                          "أعِده من المنبع ثمّ رقِّع من جديد")
        return text, "skip"
    for (old, n, new), got in zip(plan, olds):
        if got != n:
            return None, (f"«{old}» وقع {got} مرّةً والمنتظَرُ {n}: تغيّر المنبع. اقرأ المواضعَ الجديدة "
                          "وحدِّث EDITS")
        text = text.replace(old, new)
    return text, None


def _patch(root, rel):
    path = os.path.join(root, *rel.split("/"))
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {rel}: {e}", file=sys.stderr)
        return False
    new, why = apply_text(rel, text)
    if why == "skip":
        print(f"  ⏭️  {rel} — مُرقَّع مسبقًا.")
        return True
    if new is None:
        print(f"❌ {rel}: {why} [T51]", file=sys.stderr)
        return False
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
        print(f"⚠️ تعذّر كتابة {rel}: {e}", file=sys.stderr)
        return False
    print(f"  ✅ {rel}")
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_trusted_label.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    ok = True
    for rel in FILES:
        ok = _patch(sys.argv[1], rel) and ok
    if not ok:
        print("❌ رقعةُ عبارة «Trusted by Microsoft» لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ الموثوقُ افتراضيًّا ينسبه النصُّ إلى محراب لا إلى Microsoft [T51]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
