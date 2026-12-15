#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ترويسةُ User-Agent بحروفٍ لاتينيّة: اسمُ محراب العربيّ لا يُرسَل في ترويسة HTTP [UA-01] — الطبقة 3.

## العطب، مقيسًا

امتداداتٌ مدمجةٌ ومضيفُ الامتدادات تبني ترويسةَ User-Agent من اسم التطبيق الطويل (‏`env.appName` في
الامتدادات، و`product.nameLong` في النواة)، وهو في محراب «محراب». وترويسةُ HTTP لا تقبل إلّا Latin-1:
‏`fetch` في Electron يرمي «Cannot convert argument to a ByteString»، و`http.request` يرمي `ERR_INVALID_CHAR`
(قِيس على وقت تشغيل البناء المشحون، Electron ‏43). فالطلبُ يسقط داخل الجهاز قبل أن يخرج:

  • ‏`json-language-features`: تنزيلُ مخطّطات JSON (‏schemastore.org) يفشل دائمًا، فلا إكمالَ ولا كشفَ أخطاءٍ
    في package.json وtsconfig.json وأخواتهما. قِيس على بناءٍ محلّيّ: «Invalid character in header content».
  • ‏`github-authentication`: طلبُ بيانات الحساب بعد كلّ تسجيل دخول (فيسقط الدخولُ نفسُه)، وفحصُ صلاحيّات الرمز
    في الدخول برمزٍ شخصيّ، وحذفُ الرمز عند الخروج، وطلبا education.github.com و/meta حين تكون القياساتُ
    (telemetry) مفعّلة. استُنتج هذا من الشيفرة ولم يُقَس.
  • ‏`extHostMcp.ts`: ترويسةُ نقل MCP عبر HTTP، فخادمُ MCP بعيدٌ يضيفه المستخدم لا يُبلَغ.

وسوقُ الامتدادات سليم: ترويستُه من `nameShort`. و`git` يقبل الاسمَ العربيّ في GIT_HTTP_USER_AGENT
(قِيس: يرسله بايتاتِ UTF-8 ويكمل)، فلا يُمَسّ.

## ما يُرقَّع

في الامتدادات: الاسمُ في الترويسة يصير `nameShort` من product-overrides/product.json (‏«Mihrab»)، يُقرأ وقتَ
الترقيع؛ ويبقى `env.appName` في هذه الملفّات خارجَ الترويسة كما هو (وصفُ الرمز الشخصيّ في flows.ts)، والعنوانُ
ونافذةُ «حول» لا يمسّهما المرقِّع.
وفي النواة: ‏`product.nameLong` في ترويسة MCP يصير `product.nameShort`.

لكلّ موضعٍ عددٌ منتظَر: أقلُّ أو أكثرُ يُفشِل — المنبعُ تغيّر، ولا يُرقَّع ما لم يُقرأ. ومُرقَّعٌ سلفًا (الوسمُ
بعددِه، والجديدُ بعددِه، ولا أثرَ للقديم) يُتخطّى، ونصفُ ترقيعٍ أو ترقيعٌ باسمٍ غيرِ الاسم الحاليّ يُفشِل. ويتبع نهاياتِ الملفّ (LF أو CRLF) [CRLF-01]. كتابة ذرّيّة.

والأثرُ يُقاس في الحزمة لا هنا: بوّابة (ي-5) في build/build.sh ترفض أيَّ ترويسة User-Agent يبدأ
قالبُها بـ`appName` أو `nameLong` في جافاسكربت الحزمة كلِّها — فموضعٌ جديدٌ تأتي به ترقيةُ المنبع يحمرّ هناك.

الاستعمال: python patch_ascii_user_agent.py <جذر مصدر vscode>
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

MARK = "/* mihrab-ascii-user-agent */ "
_HERE = os.path.dirname(os.path.abspath(__file__))
PRODUCT = os.path.join(os.path.dirname(_HERE), "product-overrides", "product.json")

# ‏`FILES` مساراتٌ حرفيّة (يقرؤها المانيفست وL1 بالشجرة النحويّة).
FILES = [
    "extensions/json-language-features/client/src/node/jsonClientMain.ts",
    "extensions/github-authentication/src/common/gitHubAccount.ts",
    "extensions/github-authentication/src/flows.ts",
    "extensions/github-authentication/src/githubServer.ts",
    "src/vs/workbench/api/common/extHostMcp.ts",
]
_JSON, _ACCOUNT, _FLOWS, _SERVER, _MCP = FILES

_ENV = "'User-Agent': `${env.appName} (${env.appHost})`"
_VSENV = "'User-Agent': `${vscode.env.appName} (${vscode.env.appHost})`"
_MCP_OLD = "'user-agent': `${product.nameLong}/${product.version}`"
_MCP_NEW = "'user-agent': " + MARK + "`${product.nameShort}/${product.version}`"


def name_short(path=PRODUCT):
    """‏`nameShort` من product-overrides: لاتينيٌّ يُكتب في قالب نصٍّ حرفيًّا، فلا علامةَ قالبٍ فيه."""
    with open(path, encoding="utf-8") as f:
        name = json.load(f).get("nameShort")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9 ._-]+", name):
        raise ValueError(f"nameShort في product-overrides/product.json ليس اسمًا لاتينيًّا بسيطًا: {name!r}")
    return name


def edits(name):
    """{ملفّ: [(القديم، العدد المنتظَر، الجديد)]}."""
    ext = lambda host: "'User-Agent': " + MARK + "`" + name + " (${" + host + ".appHost})`"
    return {
        _JSON: [(_ENV, 1, ext("env"))],
        _ACCOUNT: [(_VSENV, 1, ext("vscode.env"))],
        _FLOWS: [(_ENV, 1, ext("env"))],
        _SERVER: [(_VSENV, 3, ext("vscode.env"))],
        _MCP: [(_MCP_OLD, 1, _MCP_NEW)],
    }


def apply_text(rel, text, name):
    """⇒ (النصّ الجديد، None) نجاحًا · (None، سبب) إخفاقًا · (text، "skip") مُرقَّعًا سلفًا."""
    plan = edits(name)[rel]
    want = sum(n for _, n, _ in plan)
    olds = sum(text.count(old) for old, _, _ in plan)
    marks = text.count(MARK)
    if marks:
        news = sum(text.count(new) for _, _, new in plan)
        if olds or marks != want:
            return None, (f"الوسمُ {marks} مرّةً والقديمُ {olds}، والمنتظَرُ الوسمُ {want} مرّةً بلا قديم: "
                          "نصفُ ترقيع. أعِده من المنبع ثمّ رقِّع من جديد")
        if news != want:
            return None, (f"مرقَّعٌ سلفًا باسمٍ غيرِ «{name}» ({news} من {want}). "
                          "أعِده من المنبع ثمّ رقِّع من جديد")
        return text, "skip"
    for old, n, new in plan:
        got = text.count(old)
        if got != n:
            return None, (f"«{old}» وقع {got} مرّةً والمنتظَرُ {n}: تغيّر المنبع. اقرأ المواضعَ الجديدة "
                          "وحدِّث العددَ في edits()")
        text = text.replace(old, new)
    return text, None


def _patch(root, rel, name):
    path = os.path.join(root, *rel.split("/"))
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {rel}: {e}", file=sys.stderr)
        return False
    new, why = apply_text(rel, text, name)
    if why == "skip":
        print(f"  ⏭️  {rel} — مُرقَّع مسبقًا.")
        return True
    if new is None:
        print(f"❌ {rel}: {why} [UA-01]", file=sys.stderr)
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
        print("الاستعمال: python patch_ascii_user_agent.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    try:
        name = name_short()
    except (OSError, ValueError) as e:
        print(f"❌ {e} [UA-01]", file=sys.stderr)
        return 1
    ok = True
    for rel in FILES:
        ok = _patch(sys.argv[1], rel, name) and ok
    if not ok:
        print("❌ رقعةُ ترويسة User-Agent لم تكتمل.", file=sys.stderr)
        return 1
    print(f"✅ ترويسةُ User-Agent باسم «{name}» اللاتينيّ [UA-01]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
