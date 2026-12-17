#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""نصوصُ الواجهة تسمّي المنتجَ «محراب» لا «Mihrab»: الاسمُ الطويلُ في جملٍ يقرؤها المستخدم [BR-14] — الطبقة 3.

## العطب، من الشيفرة

المنبعُ يكتب الاسمَ القصير (‏`nameShort`) في جملٍ تظهر للمستخدم، وهو في محراب «Mihrab» بحروفٍ لاتينيّة (يلزم
لاتينيًّا: مساراتٌ وترويسةُ User-Agent [UA-01]). ولهذه الجمل ترجماتٌ عربيّةٌ في الحزمة أو الملحق تكتب الاسمَ في
موضع {0}، فيقرأ المستخدمُ مثلًا «يبدو أن تثبيت Mihrab تالف» و«هل تريد أن يفتح Mihrab الموقع الخارجي؟».

بعد واجهة التحديث [BR-13] يرقّع هذا منها ما له ترجمةٌ عربيّة، وكلُّها مقروءةٌ من الشيفرة لا مرئيّة في تشغيل:

  • العمليّةُ الرئيسيّة: فتحُ ملفٍّ من تطبيقٍ خارجيّ (٣)، ونسخةٌ ثانيةٌ أو ‎--status (٣)، وتثبيتٌ جارٍ (يُكتب في السجلّ لا في نافذة)،
    وطلبُ صلاحيات المسؤول لأمر الصدفة في ماك (٢).
  • منضدةُ العمل: الثقةُ بمساحة العمل (٣)، والتشغيلُ كمسؤول root، وسلامةُ التثبيت، وتنصيفُ الامتدادات، وفتحُ رابطٍ
    خارجيّ، و«تحديث محراب» على زرّ الامتداد، وإذنُ تسجيل الشاشة في مُبلِّغ المشكلات (٢)، والنفقُ البعيد، وإعدادُ MCP
    العامّ وتنبيهُ أدواته، وبوّابةُ سياسات المؤسّسة لميزات الذكاء الاصطناعيّ (٦).

وخارجَه موضعان: جملةُ جمع البيانات في صفحة البدء (‏gettingStarted.ts) لا تظهر إلّا مع enableTelemetry في product.json،
ولا يضبطه المنبعُ ولا محراب؛ ونافذةُ مضيف الوكلاء عبر SSH بلا ترجمةٍ عربيّة بعد.
وما لا يُرقَّع عمدًا: نصوصُ نافذة الوكلاء (‏`vs/sessions`، بلا ترجمةٍ عربيّة بعد: الاسمُ العربيّ وسط جملةٍ إنجليزيّة
أسوأ)، وما ليس جملةً للمستخدم (مسارُ ‎.icns، ونسخةُ مُبلِّغ المشكلات، ورسالةُ اختبارات الامتدادات في سطر الأوامر).

## ما يُرقَّع

‏`<مرجع>.nameShort` في هذه المواضع وحدَها يصير `<مرجع>.nameLong`. والمرساةُ ذيلُ الجملة الإنجليزيّة قبل الاسم حين يقعان
في سطرٍ واحد؛ وحيث الاسمُ في سطرٍ وحده (تنبيهُ أدوات MCP، والرابطُ الخارجيّ) فالمرساةُ مسافتُه البادئة، ويحرسها العددُ
والاختبار: كلُّ سطرٍ مرقَّعٍ داخلَ ‏`localize` لمفتاحٍ من مفاتيح جمله (test_name_long_ui.py).

لكلّ موضعٍ عددٌ منتظَر: أقلُّ أو أكثرُ يُفشِل — المنبعُ تغيّر، ولا يُرقَّع ما لم يُقرأ. ومُرقَّعٌ سلفًا (الوسمُ بعددِه،
ولا أثرَ للقديم) يُتخطّى، ونصفُ ترقيعٍ يُفشِل. ويتبع نهاياتِ الملفّ (LF أو CRLF) [CRLF-01]. كتابة ذرّيّة.

الاستعمال: python patch_name_long_ui.py <جذر مصدر vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "/* mihrab-name-long */ "

# ‏`FILES` مساراتٌ حرفيّة (يقرؤها المانيفست وL1 بالشجرة النحويّة).
FILES = [
    "src/vs/code/electron-main/app.ts",
    "src/vs/code/electron-main/main.ts",
    "src/vs/platform/native/electron-main/nativeHostMainService.ts",
    "src/vs/workbench/contrib/extensions/browser/extensionsActions.ts",
    "src/vs/workbench/contrib/issue/electron-browser/issueReporterEditorPane.ts",
    "src/vs/workbench/contrib/mcp/browser/mcpWorkbenchService.ts",
    "src/vs/workbench/contrib/mcp/common/mcpLanguageModelToolContribution.ts",
    "src/vs/workbench/contrib/remoteTunnel/electron-browser/remoteTunnel.contribution.ts",
    "src/vs/workbench/contrib/url/browser/trustedDomainsValidator.ts",
    "src/vs/workbench/contrib/workspace/browser/workspace.contribution.ts",
    "src/vs/workbench/contrib/workspace/browser/workspaceTrustEditor.ts",
    "src/vs/workbench/electron-browser/window.ts",
    "src/vs/workbench/services/extensionManagement/browser/extensionBisect.ts",
    "src/vs/workbench/services/integrity/electron-browser/integrityService.ts",
    "src/vs/workbench/services/policies/browser/accountPolicyGateContribution.ts",
]
(_APP, _MAIN, _NATIVE, _EXT, _ISSUE, _MCP_WB, _MCP_TOOL, _TUNNEL, _LINK, _WS, _TRUST, _WINDOW, _BISECT, _INTEGRITY,
 _POLICY) = FILES


def _swap(tail, ref, n):
    """(القديم، العدد، الجديد): ذيلُ الجملة ثمّ `<مرجع>.nameShort` ⇒ الوسمُ ثمّ `<مرجع>.nameLong`."""
    return (tail + ref + ".nameShort", n, tail + MARK + ref + ".nameLong")


_PS, _TPS = "productService", "this.productService"

# {ملفّ: [(القديم، العدد المنتظَر، الجديد)]}
EDITS = {
    _APP: [_swap("openableUri.toString(true), ", _TPS, 3)],
    _MAIN: [_swap("before launching.\", ", _PS, 1),
            _swap("already running as administrator.\", ", _PS, 1),
            _swap("is running but not responding\", ", _PS, 1),
            _swap("again after {0} has started.\", ", _PS, 1)],
    _NATIVE: [_swap("the shell command.\", ", _TPS, 2)],
    _EXT: [_swap("'Update {0}', ", _TPS, 1)],
    _ISSUE: [_swap("then click Record again.\", ", "product", 1),
             _swap("record the screen and try again.\", ", "product", 1)],
    _MCP_WB: [_swap("'Global in {0}', ", _TPS, 1)],
    _MCP_TOOL: [_swap("\t\t\t", "this._productService", 1)],
    _TUNNEL: [_swap("'Run whenever {0} is open', ", _PS, 1)],
    _LINK: [_swap("\t\t\t\t\t", "this._productService", 1)],
    _WS: [_swap("files in this workspace.\", ", _TPS, 1),
          _swap("files in this folder.\", ", _TPS, 1)],
    _TRUST: [_swap("for safe code browsing.\", ", _TPS, 1)],
    _WINDOW: [_swap("{0} as root user.\", ", _TPS, 1)],
    _BISECT: [_swap("a problem with {0}.\", ", _PS, 1)],
    _INTEGRITY: [_swap("Please reinstall.\", ", _TPS, 1)],
    _POLICY: [_swap(".\", ", _TPS, 6)],
}


def apply_text(rel, text):
    """⇒ (النصّ الجديد، None) نجاحًا · (None، سبب) إخفاقًا · (text، "skip") مُرقَّعًا سلفًا."""
    plan = EDITS[rel]
    want = sum(n for _, n, _ in plan)
    olds = sum(text.count(old) for old, _, _ in plan)
    marks = text.count(MARK)
    if marks:
        news = sum(text.count(new) for _, _, new in plan)
        if olds or marks != want or news != want:
            return None, (f"الوسمُ {marks} مرّةً والقديمُ {olds} والجديدُ {news}، والمنتظَرُ الوسمُ والجديدُ {want} "
                          "مرّةً بلا قديم: نصفُ ترقيع. أعِده من المنبع ثمّ رقِّع من جديد")
        return text, "skip"
    for old, n, new in plan:
        got = text.count(old)
        if got != n:
            return None, (f"«{old.strip()}» وقع {got} مرّةً والمنتظَرُ {n}: تغيّر المنبع. اقرأ المواضعَ الجديدة "
                          "وحدِّث العددَ في EDITS")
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
        print(f"❌ {rel}: {why} [BR-14]", file=sys.stderr)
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
        print("الاستعمال: python patch_name_long_ui.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    ok = True
    for rel in FILES:
        ok = _patch(sys.argv[1], rel) and ok
    if not ok:
        print("❌ رقعةُ اسم المنتج في نصوص الواجهة لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ نصوصُ الواجهة تسمّي المنتجَ باسمه الطويل [BR-14]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
