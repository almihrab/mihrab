# -*- coding: utf-8 -*-
"""فحصُ `build/patch_workbench_font.py` [AR-02]: وصلُ الخطّ بملفٍّ مجاور بعد البناء — ورقةٌ محزومةٌ بلا قاعدة Kawkab
تُفشِله لا تُتخطّى.

منقولٌ من css_layer.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_workbench_font` (ثانية)،
و`--where build/patch_workbench_font.py` يسرده.
"""
import os
import re
import subprocess
import sys

from lint_checks._framework import BUILD, check


@check("وصلُ الخطّ بملفٍّ مجاور بعد البناء: ورقةٌ بلا قاعدة Kawkab تُفشِله لا تُتخطّى [AR-02]",
       subject="build/patch_workbench_font.py")
def _workbench_font_missing_rule_fatal():
    """‏patch_workbench_font.py يعمل على ناتج البناء: ورقةٌ محزومةٌ بلا قاعدة @font-face تعني أنّ خطوةَ
    shell_assets في المنفِّذ لم تحقنها. كان هذا «سقوطًا رشيقًا» يمرّ بخروجٍ صفر، فيُشحَن محرّرٌ بلا خطٍّ عربيّ
    أحاديّ العرض صامتًا (تنكسر المسطراتُ والتحديدُ الكتليّ). يُشغَّل المرقِّعُ على شجرةٍ مؤقّتةٍ بالحالتين."""
    import tempfile
    script = os.path.join(BUILD, "patch_workbench_font.py")
    sheet = os.path.join("out", "vs", "workbench", "workbench.desktop.main.css")
    with tempfile.TemporaryDirectory() as tmp:
        css = os.path.join(tmp, sheet)
        os.makedirs(os.path.dirname(css))
        with open(css, "w", encoding="utf-8") as f:
            f.write(".monaco-workbench{color:red}\n")
        r = subprocess.run([sys.executable, "-B", script, tmp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        assert r.returncode != 0 and "Kawkab Mono" in r.stderr and "shell_assets" in r.stderr, (
            f"ورقةٌ بلا قاعدة الخطّ لم توقف patch_workbench_font.py برسالةٍ تسمّي shell_assets "
            f"(rc={r.returncode}): {(r.stdout + r.stderr)[-300:]}")
        with open(css, encoding="utf-8") as f:
            assert f.read() == ".monaco-workbench{color:red}\n", "الورقةُ تغيّرت مع أنّ المرقِّع فشل"
        # ولا ورقةَ أصلًا: الرسالةُ الأخرى، لا خروجٌ صفر.
        os.remove(css)
        r = subprocess.run([sys.executable, "-B", script, tmp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        assert r.returncode != 0 and "لا ورقةَ أنماطٍ محزومة" in r.stderr, (
            f"شجرةٌ بلا ورقةٍ محزومة لم توقف المرقِّع برسالتها (rc={r.returncode}): {r.stderr[-300:]}")



@check("كلُّ نسخةٍ يضعها وصلُ الخطّ تصحبها رخصتُه، ونصٌّ ينقصه جزءٌ منها يوقفه قبل أن تُمسّ الورقة [LIC-02]",
       subject="build/patch_workbench_font.py", reads=["patches/fonts/OFL.txt"])
def _workbench_font_license():
    """‏OFL-1.1 (البندُ ٢) يشترط أن تصحب الرخصةُ كلَّ نسخةٍ تُوزَّع، والخطُّ لا يحمل إلّا رابطَها؛ وقِيس الإصدارُ
    1.143.18359 فإذا نسخةُ الورشة بلا رخصتها. يُشغَّل المرقِّعُ على شجرةٍ مؤقّتة:
    - خطُّ الترحيب بلا رخصةٍ بجانبه، ثمّ رخصتُنا وقد نقص منها جزءٌ واحدٌ من الأربعة في كلّ مرّة، ثمّ الترويسةُ
      وحدَها (سطرُ الحقوق وسطرُ اسم الرخصة): كلُّها توقفه والورقةُ كما هي، والرسالةُ تسمّي ما نقص.
    - ورخصتُنا بإشعارٍ بلا «(c)» («Copyright 2015» و«Copyright © 2015»، صيغُ خطوط OFL الشائعة) تمرّ.
    - ثمّ الرخصةُ كاملةً تُنسخ كما هي بجانب الورقة، وورقةٌ موصولةٌ سلفًا بلا رخصةٍ تُستكمل.
    - ثمّ شجرةٌ بلا امتداد الترحيب (كالشجرة الثابتة): الخطُّ ورخصتُه من `patches/fonts/` (‏OFL.txt)."""
    import tempfile
    script = os.path.join(BUILD, "patch_workbench_font.py")
    repo_lic = os.path.join(os.path.dirname(BUILD), "patches", "fonts", "OFL.txt")
    with open(repo_lic, encoding="utf-8", newline="") as f:
        lic_full = f.read()
    lines = lic_full.splitlines(True)
    # الحالةُ ← (نصُّها، وأسماءُ الأجزاء التي يجب أن تقولها الرسالة). والمتنُ بلا سطر الإشعار يبقى فيه
    # «Copyright Holder» (السطران 65 و71)، فهو يقيس أنّ تلك العبارة لا تُعدّ إشعارًا.
    partial = {
        "إشعارُ الحقوق": ("".join(ln for ln in lines if not ln.startswith("Copyright (c)")), ["إشعارُ الحقوق"]),
        "اسمُ الرخصة ونسختُها": (re.sub(r"SIL Open Font License,? Version 1\.1", "SIL Open Font License", lic_full),
                                 ["اسمُ الرخصة ونسختُها"]),
        "شروطُها": (lic_full.replace("PERMISSION & CONDITIONS", "TERMS"), ["شروطُها"]),
        "إخلاءُ المسؤوليّة": (lic_full.replace("DISCLAIMER", "NOTICE"), ["إخلاءُ المسؤوليّة"]),
        "الترويسةُ وحدَها": ("".join(lines[:4]), ["شروطُها", "إخلاءُ المسؤوليّة"]),
    }
    sound = {
        "إشعارٌ بالسنة وحدها": lic_full.replace("Copyright (c) 2015", "Copyright 2015", 1),
        "إشعارٌ بـ©": lic_full.replace("Copyright (c) 2015", "Copyright © 2015", 1),
    }
    assert "Copyright Holder" in partial["إشعارُ الحقوق"][0], (
        f"متنُ {repo_lic} بلا «Copyright Holder» — حالةُ الإشعار لم تعد تقيس أنّ تلك العبارة ليست إشعارًا")
    for name, txt in list((k, v[0]) for k, v in partial.items()) + list(sound.items()):
        assert txt != lic_full, f"حالةُ «{name}» لم تغيّر شيئًا في {repo_lic} — تغيّر نصُّ الرخصة، فحدِّث الحالة"
    rule = "@font-face{font-family:Kawkab Mono;src:url(data:font/woff2;base64,AAAA)}"

    def run(tree):
        return subprocess.run([sys.executable, "-B", script, tree], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60)

    def make_sheet(tree):
        css = os.path.join(tree, "out", "vs", "workbench", "workbench.desktop.main.css")
        os.makedirs(os.path.dirname(css), exist_ok=True)
        with open(css, "w", encoding="utf-8") as f:
            f.write(".a{}" + rule + "\n")
        return css

    with tempfile.TemporaryDirectory() as tmp:
        css = make_sheet(tmp)
        media = os.path.join(tmp, "extensions", "mihrab-welcome", "media")
        os.makedirs(media)
        with open(os.path.join(media, "kawkab-mono.woff2"), "wb") as f:
            f.write(b"wOF2-test")
        beside = os.path.join(os.path.dirname(css), "kawkab-mono.OFL.txt")

        def sheet():
            with open(css, encoding="utf-8") as f:
                return f.read()

        r = run(tmp)
        assert r.returncode != 0 and "LIC-02" in r.stderr and "OFL.txt" in r.stderr and "MIHRAB_ARABIC_FONT" in r.stderr \
            and rule in sheet() and not os.path.exists(beside), (
            f"خطٌّ بلا رخصةٍ بجانبه لم يوقف المرقِّعَ قبل أن تُمسّ الورقة برسالةٍ تقول ما يُفعل "
            f"(rc={r.returncode}): {r.stderr[-300:]}")
        for name, (txt, said) in partial.items():
            with open(os.path.join(media, "kawkab-mono.OFL.txt"), "w", encoding="utf-8", newline="") as f:
                f.write(txt)
            r = run(tmp)
            assert r.returncode != 0 and all(s in r.stderr for s in said) and rule in sheet() \
                and not os.path.exists(beside), (
                f"رخصةٌ ينقصها «{name}» مرّت في المرقِّع، أو لم تُسمِّ رسالتُه {said} (rc={r.returncode}): {r.stderr[-300:]}")
        for name, txt in sound.items():
            with open(os.path.join(media, "kawkab-mono.OFL.txt"), "w", encoding="utf-8", newline="") as f:
                f.write(txt)
            r = run(tmp)
            assert r.returncode == 0 and "LIC-02" not in r.stderr, (
                f"رخصةٌ سليمةٌ ({name}) رُفضت في المرقِّع (rc={r.returncode}): {r.stderr[-300:]}")
            with open(css, "w", encoding="utf-8") as f:
                f.write(".a{}" + rule + "\n")  # تعود الورقةُ غيرَ موصولة للحالة التالية
            os.remove(beside)
        with open(os.path.join(media, "kawkab-mono.OFL.txt"), "w", encoding="utf-8", newline="") as f:
            f.write(lic_full)
        r = run(tmp)
        assert r.returncode == 0 and rule not in sheet(), f"المرقِّعُ فشل والرخصةُ كاملة (rc={r.returncode}): {r.stderr[-300:]}"
        with open(beside, encoding="utf-8", newline="") as f:
            assert f.read() == lic_full, "الرخصةُ لم تُنسخ كما هي بجانب الورقة (kawkab-mono.OFL.txt)"
        # ورقةٌ موصولةٌ سلفًا بلا رخصةٍ بجانبها: «لا عمل» لا يعني أن تبقى بلاها.
        os.remove(beside)
        r = run(tmp)
        assert r.returncode == 0 and os.path.isfile(beside), (
            f"ورقةٌ موصولةٌ سلفًا بقيت بلا رخصة الخطّ بجانبها (rc={r.returncode}): {r.stderr[-300:]}")

    # شجرةٌ بلا امتداد الترحيب: الاحتياطُ من المستودع، ورخصتُه باسمها الثاني OFL.txt.
    with tempfile.TemporaryDirectory() as tmp:
        css = make_sheet(tmp)
        r = run(tmp)
        beside = os.path.join(os.path.dirname(css), "kawkab-mono.OFL.txt")
        assert r.returncode == 0 and os.path.isfile(beside), (
            f"شجرةٌ بلا امتداد الترحيب لم تأخذ رخصةَ الخطّ من patches/fonts/OFL.txt (rc={r.returncode}): {r.stderr[-300:]}")
        with open(beside, encoding="utf-8", newline="") as f:
            assert f.read() == lic_full, "رخصةُ الاحتياط بجانب الورقة ليست patches/fonts/OFL.txt كما هي"
