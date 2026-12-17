# -*- coding: utf-8 -*-
"""فحوصُ المنفِّذ `patches/apply.py` [L3-03]: يفعل ما يقول على شجرةٍ وهميّة — يطبّق الخطّةَ بترتيبها، ويتوقّف
عند الغياب والفشل، ويحتاط بـ`--3way` بعد التطبيق العاديّ [APPLY-01]، ويتخطّى في dev رقعةً مطبَّقةً باسمها
معلنًا ذلك، ويكتب الأوراقَ الثلاث وبايتاتِ الخطّ المثبَّتة وغيابُ الخطّ قاتل [AR-02]. والشجرةُ الوهميّة في
المساعد `_apply.py`.

منقولٌ من apply_plan.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.apply` (نحو خمس ثوانٍ)،
و`--where patches/apply.py` يسرده.
"""
import base64
import contextlib
import io
import os
import shutil
import tempfile

from lint_checks._apply import _Fake, _GIT_ISOLATED, _apply_mod, _diff_repo, _env, _git, _rmtree
from lint_checks._framework import check


@check("المنفِّذ (patches/apply.py): ترتيبٌ، وتوقّفٌ عند الغياب والفشل، و--3way احتياطًا، وتخطٍّ مُعلَن في dev [L3-03]",
       subject="patches/apply.py")
def _apply_executor_behaviour():
    ap = _apply_mod()
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-apply-")
    try:
        # (1) الترتيبُ والوسائط: كما في الجدول، من جذر الشجرة.
        f = _Fake(os.path.join(tmp, "order"))
        steps = [("patcher", "build/patch_b.py", "src/one.ts"), ("patcher", "build/patch_a.py", "."),
                 ("patcher", "build/patch_c.py", "src/two.ts")]
        rc, out = f.run(ap, steps)
        assert rc == 0, f"خطّةٌ سليمة فشلت ({rc}):\n{out}"
        assert f.logged() == ["patch_b.py", "src/one.ts", "vscode", "patch_a.py", ".", "vscode",
                              "patch_c.py", "src/two.ts", "vscode"], (
            f"المنفِّذ لم يشغّل المرقِّعات بترتيب الجدول ووسائطه، من جذر الشجرة: {f.logged()}")

        # (2) ملفٌّ مفقودٌ في الخطّة: لا خطوةَ تعمل، والرسالةُ تذكر رقمَها.
        f = _Fake(os.path.join(tmp, "missing"))
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("patcher", "build/patch_gone.py", ".")])
        assert rc == 2 and f.logged() == [], f"مرقِّعٌ مفقود لم يوقف التطبيقَ قبل أيّ خطوة (rc={rc}، سُجِّل {f.logged()})"
        assert "02/02" in out and "patch_gone.py" in out, f"رسالةُ الغياب لا تذكر الخطوةَ ورقمَها:\n{out}"
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("magic", "build/patch_a.py", None)])
        assert rc == 2 and f.logged() == [], f"نوعُ خطوةٍ مجهول لم يوقف التطبيق (rc={rc})"
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", None)])
        assert rc == 2 and f.logged() == [] and "بلا هدف" in out, f"مرقِّعٌ بلا هدف لم يوقف التطبيق (rc={rc})"
        rc, out = f.run(ap, [("diff", "build/patch_a.py", "x.ts")])
        assert rc == 2 and "لا تأخذ هدفًا" in out, f"رقعةُ منبعٍ بهدفٍ لم توقف التطبيق (rc={rc})"

        # (3) فشلُ خطوة: يتوقّف عندها، ولا تعمل التي بعدها.
        f = _Fake(os.path.join(tmp, "fail"))
        with _env(FAKE_RC_patch_b="3"):
            rc, out = f.run(ap, steps)
        assert rc == 1, f"مرقِّعٌ خرج بـ3 ولم يُفشِل التطبيق (rc={rc})"
        assert f.logged() == ["patch_b.py", "src/one.ts", "vscode"], f"خطوةٌ عملت بعد فشل سابقتها: {f.logged()}"
        assert "01/03" in out, f"رسالةُ الفشل لا تذكر رقمَ الخطوة:\n{out}"

        # (4) رُقعةُ منبع: عاديًّا على شجرةٍ مطابقة.
        f = _Fake(os.path.join(tmp, "diff"))
        patch = _diff_repo(f)
        rc, out = f.run(ap, [("diff", patch, None)])
        assert rc == 0, f"رقعةٌ نظيفة لم تُطبَّق:\n{out}"
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            assert "line 10 — محراب" in h.read(), "الرقعةُ «طُبِّقت» والملفُّ لم يتغيّر"
        # ‏build صارم: الرقعةُ نفسُها مرّةً ثانية فشلٌ لا تخطٍّ.
        rc, out = f.run(ap, [("diff", patch, None)])
        assert rc == 1, f"وضعُ build تخطّى رقعةً مطبَّقةً سلفًا بدل أن يفشل (rc={rc})"
        # ‏dev: تخطٍّ مُعلَنٌ باسمها.
        rc, out = f.run(ap, [("diff", patch, None)], mode="dev")
        skip = [ln for ln in out.splitlines() if "تُخطّيت" in ln]
        assert rc == 0 and skip and "010-x.patch" in skip[0], f"وضعُ dev لم يُعلِن تخطّي الرقعة المطبَّقة باسمها:\n{out}"

        # (5) ‏--3way احتياطًا: سطرٌ في سياق الرقعة تغيّر **بلا تسجيل** (كما تفعل رُقَعُ VSCodium) ⇒ التطبيقُ
        # العاديّ يُرَدّ، والاحتياطُ يمرّ لأنّ المسارَ يُسجَّل في الفهرس قبله.
        f = _Fake(os.path.join(tmp, "3way"))
        patch = _diff_repo(f)
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            lines = h.readlines()
        lines[7] = "line 8 — VSCodium\n"
        with open(os.path.join(f.tree, "x.txt"), "w", encoding="utf-8", newline="\n") as h:
            h.writelines(lines)
        assert _git(f.tree, "apply", "--check", os.path.join(f.root, *patch.split("/")), check_rc=False).returncode, (
            "المِجَسُّ أعمى: التطبيقُ العاديّ يمرّ فلا يُقاس الاحتياط")
        rc, out = f.run(ap, [("diff", patch, None)])
        assert rc == 0, f"احتياطُ --3way لم يُنقذ رقعةً تغيّر سياقُها بلا تسجيل:\n{out}"
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            body = h.read()
        assert "line 10 — محراب" in body and "line 8 — VSCodium" in body, "الدمجُ الثلاثيّ أسقط أحدَ التعديلين"

        # (6) رقعةٌ لا تنطبق بأيّ طريق: السطرُ الذي تغيّره تغيّر في المنبع ⇒ فشلٌ يذكرها، لا مرورٌ صامت.
        f = _Fake(os.path.join(tmp, "drift"))
        patch = _diff_repo(f)
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            lines = h.readlines()
        lines[9] = "line 10 — المنبع تغيّر\n"
        with open(os.path.join(f.tree, "x.txt"), "w", encoding="utf-8", newline="\n") as h:
            h.writelines(lines)
        _git(f.tree, "commit", "-q", "--no-verify", "-am", "upstream moved")
        rc, out = f.run(ap, [("diff", patch, None), ("patcher", "build/patch_a.py", ".")])
        assert rc == 1 and "لم تُطبَّق 010-x.patch" in out and f.logged() == [], (
            f"رقعةٌ لا تنطبق لم تُفشِل التطبيق باسمها (rc={rc}، بعدها سُجِّل {f.logged()}):\n{out}")
        assert "علاماتُ تعارضٍ في: x.txt" in out, f"‏--3way الفاشل ترك تعارضًا ولم يُسمِّ ملفَّه:\n{out}"
        # و dev لا يتسامح إلّا مع المطبَّقة سلفًا: رقعةٌ انجرفت فشلٌ فيه كما في build.
        _git(f.tree, "reset", "-q", "--hard")
        rc, out = f.run(ap, [("diff", patch, None)], mode="dev")
        assert rc == 1 and "لم تُطبَّق 010-x.patch" in out, (
            f"وضعُ dev تخطّى رقعةً لا تنطبق بدل أن يفشل (rc={rc}):\n{out}")

        # (6ب) ‏GIT_DIR موروثٌ (المنفِّذ من خطّاف git): يُهمَل، فتُرقَّع الشجرةُ لا المستودعُ الذي يشير إليه.
        f = _Fake(os.path.join(tmp, "gitdir"))
        patch = _diff_repo(f)
        decoy = os.path.join(tmp, "decoy")
        os.makedirs(decoy)
        _git(decoy, "init", "-q")
        with _env(**_GIT_ISOLATED), _env(GIT_DIR=os.path.join(decoy, ".git"), GIT_WORK_TREE=decoy):
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with _env(FAKE_LOG=f.log), contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = ap.run([("diff", patch, None)], f.m, f.root, f.tree, "build")
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            hit = "line 10 — محراب" in h.read()
        assert rc == 0 and hit and not os.path.exists(os.path.join(decoy, "x.txt")), (
            f"‏GIT_DIR الموروث وجّه git apply إلى مستودعٍ آخر (rc={rc}):\n{out_buf.getvalue()}{err_buf.getvalue()}")

        # (7) الشجرةُ مجلّدٌ داخل مستودعٍ أكبر: ‏`git apply` سيرقّع نسبةً إلى جذرٍ آخر ⇒ رفضٌ قبل أيّ خطوة.
        f = _Fake(os.path.join(tmp, "nested"))
        with open(os.path.join(f.root, "patches", "core", "010-x.patch"), "w", encoding="utf-8") as h:
            h.write("")
        _git(os.path.dirname(f.tree), "init", "-q")
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("diff", "patches/core/010-x.patch", None)])
        assert rc == 2 and f.logged() == [] and "ليست جذرَ مستودع" in out, (
            f"شجرةٌ ليست جذرَ مستودعها لم توقف التطبيق (rc={rc}):\n{out}")

        # (8) مساراتُ الرقعة لاحتياط --3way: بنهايات CRLF، وبلاحقةِ تاريخٍ بعد tab كما يكتبها diff -u.
        crlf = os.path.join(tmp, "crlf.patch")
        with open(crlf, "wb") as h:
            h.write(b"--- a/src/a.ts\r\n+++ b/src/a.ts\r\n@@ -1 +1 @@\r\n"
                    b"--- a/b.ts\t2026-01-01\n+++ b/b.ts\t2026-01-01\n")
        assert ap.diff_paths(crlf) == ["src/a.ts", "b.ts"], (
            f"مساراتُ الرقعة تحمل \\r أو لاحقةَ التاريخ فلا يُسجَّل في الفهرس شيء: {ap.diff_paths(crlf)}")
        quoted = os.path.join(tmp, "quoted.patch")
        with open(quoted, "wb") as h:
            h.write(b'--- "a/src/\\331\\205.ts"\n+++ "b/src/\\331\\205.ts"\n')
        try:
            ap.diff_paths(quoted)
            raise AssertionError("مسارٌ مقتبَس في الرقعة تُجوهِل بلا كلمة — يسقط احتياطُ --3way بلا سببٍ ظاهر")
        except ap.StepError:
            pass

        # (9) ما يحتاجه مرقِّعٌ في الشجرة (‏TREE_NEEDS): غيابُه يوقف التطبيقَ قبل أيّ خطوة.
        f = _Fake(os.path.join(tmp, "needs"))
        shutil.copyfile(os.path.join(f.root, "build", "patch_a.py"), os.path.join(f.root, "build", "patch_xterm_bidi.py"))
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("patcher", "build/patch_xterm_bidi.py", ".")])
        assert rc == 2 and f.logged() == [] and "node_modules/@xterm/xterm" in out, (
            f"مرقِّعُ xterm بلا node_modules في الشجرة لم يوقف التطبيقَ قبل أن تُمسّ (rc={rc}، سُجِّل {f.logged()})")
        # ‏check (شجرةُ L1 من ملفّات المنبع، بلا حزم): الخطوةُ نفسُها تُتخطّى **باسمها**، وما سواها يعمل كالبناء.
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("patcher", "build/patch_xterm_bidi.py", "."),
                             ("patcher", "build/patch_b.py", ".")], mode="check")
        skipped = [ln for ln in out.splitlines() if "⏭️" in ln]
        assert rc == 0 and [x for x in f.logged() if x.endswith(".py")] == ["patch_a.py", "patch_b.py"], (
            f"وضعُ check لم يشغّل إلّا ما لا يحتاج الشجرة (rc={rc}، سُجِّل {f.logged()}):\n{out}")
        assert len(skipped) == 1 and "patch_xterm_bidi.py" in skipped[0] and "02/03" in skipped[0], (
            f"وضعُ check تخطّى مرقِّعَ xterm بلا سطرٍ يسمّيه برقمه في الخطّة:\n{out}")
        assert "03/03" in out, f"وضعُ check أعاد ترقيمَ ما بعد المتخطّى، فلا يطابق --dry-run:\n{out}"
        # و dev يبقى كالبناء: ‏dev_sync بلا npm ci يُشغِّل محرّرًا بلا اتّجاه xterm إن تُخطّي فيه.
        open(f.log, "w").close()
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("patcher", "build/patch_xterm_bidi.py", ".")],
                        mode="dev")
        assert rc == 2 and f.logged() == [], (
            f"وضعُ dev تخطّى مرقِّعَ xterm بلا node_modules بدل أن يتوقّف (rc={rc}، سُجِّل {f.logged()})")

        # (10) سطرُ الأوامر: ‏--mode افتراضُه build ويُمرَّر، و--tree بلا src/vs يُرفض قبل أيّ تطبيق.
        calls = []
        real_run = ap.run
        ap.run = lambda steps, m, root, tree, mode: calls.append((root, tree, mode)) or 0
        try:
            sink = io.StringIO()
            with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                rc_build = ap.main(["--tree", f.tree])
                rc_dev = ap.main(["--tree", f.tree, "--mode", "dev"])
                rc_check = ap.main(["--tree", f.tree, "--mode", "check"])
                rc_bad = ap.main(["--tree", os.path.join(tmp, "needs")])
        finally:
            ap.run = real_run
        assert rc_build == 0 and rc_dev == 0 and rc_check == 0 and [c[2] for c in calls] == ["build", "dev", "check"], (
            f"سطرُ الأوامر لا يمرّر الوضع كما طُلب، أو افتراضُه ليس build: {calls}")
        assert calls[0][0] == ap.ROOT and calls[0][1] == os.path.abspath(f.tree), f"سطرُ الأوامر يمرّر جذرًا خاطئًا: {calls}"
        assert rc_bad == 2 and len(calls) == 3, f"‏--tree بلا src/vs لم يُرفَض قبل التطبيق (rc={rc_bad})"
    finally:
        _rmtree(tmp)


@check("رُقَعُ النواة تُطبَّق عاديًّا قبل --3way: ملفٌّ عدّله VSCodium بلا تسجيل لا يُسقطها [APPLY-01]",
       subject="patches/apply.py")
def _core_patches_apply_plain_first():
    """‏`git apply --3way` وحدَه يرفض ملفًّا عدّلته رقعُ VSCodium بلا تهيئة.

    الرقعةُ ‎036‎ (مصدرُ ملاحظات الإصدار) سقطت على CI في ثلاثَ عشرةَ دفعةً متتاليةً
    بـ«does not match index» — لا لأنّ سياقَها انجرف، بل لأنّ `--3way` يشترط مطابقةَ
    شجرةِ العمل للفهرس، ورقعُ VSCodium (‏`00-brand-remove-branding`، `12-update-add-cooldown`)
    تمسّ `product.ts` و`update.config.contribution.ts` قبلها **بلا `git add`**. والحارسُ
    المحلّيّ `check_anchors` لم يره: يقيس الرقعةَ على منبعٍ **نظيف**.

    فيُعاد المشهدُ على المنفِّذ: سطرٌ **بعيدٌ عن سياق الرقعة** في الملفّ نفسِه تغيّر بلا تسجيل. الشاهدُ أنّ
    ‏`--3way --check` يرفضها هنا فعلًا؛ والمنفِّذُ يطبّقها عاديًّا بلا احتياط، ويبقى التعديلان. (والاحتياطُ حين
    يُرَدّ العاديّ — سياقٌ تغيّر — يقيسه `_apply_executor_behaviour` (5).)
    """
    ap = _apply_mod()
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-plain-")
    try:
        f = _Fake(os.path.join(tmp, "plain"))
        patch = _diff_repo(f)
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            lines = h.readlines()
        lines[19] = "line 20 — VSCodium\n"
        with open(os.path.join(f.tree, "x.txt"), "w", encoding="utf-8", newline="\n") as h:
            h.writelines(lines)
        pf = os.path.join(f.root, *patch.split("/"))
        assert _git(f.tree, "apply", "--3way", "--check", pf, check_rc=False).returncode, (
            "المِجَسُّ أعمى: ‏--3way يقبل الرقعةَ هنا، فلا يُقاس أنّ العاديَّ أوّلًا")
        rc, out = f.run(ap, [("diff", patch, None)])
        assert rc == 0, f"رقعةٌ ملفُّها عدّله VSCodium بلا تسجيل سقطت — ‏--3way قبل العاديّ؟ [APPLY-01]:\n{out}"
        assert "--3way" not in out, f"المنفِّذ احتاط بـ--3way والعاديُّ ينطبق — العاديُّ أوّلًا [APPLY-01]:\n{out}"
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            body = h.read()
        assert "line 10 — محراب" in body and "line 20 — VSCodium" in body, "سقط أحدُ التعديلين"
    finally:
        _rmtree(tmp)


@check("أصولُ القشرة في المنفِّذ: الأوراقُ الثلاث، وبايتاتُ الخطّ كما ثُبِّتت، وغيابُ الخطّ قاتل [L3-03 · AR-02]",
       subject="patches/apply.py")
def _apply_shell_assets():
    ap = _apply_mod()
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-shell-")
    try:
        with _env(MIHRAB_ARABIC_FONT=None):
            f = _Fake(os.path.join(tmp, "ok"))
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 0, f"أصولُ القشرة فشلت:\n{out}"
            media = os.path.join(f.tree, "src", "vs", "workbench", "browser", "media")
            for name in ("mihrab-identity", "mihrab-glass"):
                with open(os.path.join(media, name + ".css"), "rb") as h, \
                        open(os.path.join(f.root, "patches", name + ".css"), "rb") as s:
                    assert h.read() == s.read(), f"{name}.css لم تُنسَخ كما هي"
            with open(os.path.join(media, "mihrab-rtl.css"), "rb") as h:
                got = h.read()

            # الشاهد: القاعدةُ التي كانت تكتبها كتلةُ الحقن قبل المنفِّذ، مكتوبةً هنا حرفًا بحرف لا مستورَدةً منه —
            # ‏printf بلا مسافة، ثمّ `\n`، ثمّ الورقةُ كما هي. تغييرُها تغييرٌ في المشحون يُقرَّر هنا عمدًا.
            with open(os.path.join(f.root, "patches", "fonts", "f.woff2"), "rb") as h:
                b64 = base64.b64encode(h.read())
            with open(os.path.join(f.root, "patches", "mihrab-rtl.css"), "rb") as h:
                want = (b'@font-face{font-family:"Kawkab Mono";font-style:normal;font-weight:400;font-display:swap;'
                        b'src:url("data:font/woff2;base64,' + b64 + b'") format("woff2");}\n' + h.read())
            at = next((i for i, (x, y) in enumerate(zip(got, want)) if x != y), min(len(got), len(want)))
            assert got == want, (f"بايتاتُ ورقة الاتّجاه تختلف عن القاعدة المثبَّتة ({len(got)} · {len(want)} بايت) — "
                                 f"أوّلُ فرقٍ عند البايت {at}")

            # خطٌّ فارغ (تنزيلٌ مبتور) قاتلٌ كذلك، قبل أن تُمسّ الشجرة.
            f = _Fake(os.path.join(tmp, "emptyfont"))
            open(os.path.join(f.root, "patches", "fonts", "f.woff2"), "wb").close()
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 2 and "فارغ" in out, f"خطٌّ فارغ لم يوقف التطبيقَ قبل أن تُمسّ الشجرة (rc={rc}):\n{out}"
            # شجرةٌ بلا media/: رسالةٌ تقول أين الخلل، لا استثناءُ نسخٍ خام.
            f = _Fake(os.path.join(tmp, "nomedia"))
            os.rmdir(os.path.join(f.tree, "src", "vs", "workbench", "browser", "media"))
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 1 and "لا مجلّد src/vs/workbench/browser/media" in out, (
                f"شجرةٌ بلا مجلّد media لم تُسمِّه (rc={rc}):\n{out}")
            # غيابُ الخطّ قاتلٌ قبل أن تُمسّ الشجرة [قرارُ المالك].
            f = _Fake(os.path.join(tmp, "nofont"))
            os.remove(os.path.join(f.root, "patches", "fonts", "f.woff2"))
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 2 and "f.woff2" in out, f"غيابُ الخطّ لم يوقف التطبيق (rc={rc}):\n{out}"
            assert not os.listdir(os.path.join(f.tree, "src", "vs", "workbench", "browser", "media")), (
                "مُسّت الشجرةُ قبل أن يُكتشف غيابُ الخطّ")
            # ورقةٌ مفقودة كذلك.
            f = _Fake(os.path.join(tmp, "nosheet"))
            os.remove(os.path.join(f.root, "patches", "mihrab-glass.css"))
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 2 and "mihrab-glass.css" in out, f"ورقةٌ مفقودة لم توقف التطبيق (rc={rc})"

        # ‏MIHRAB_ARABIC_FONT يُبدِّل الخطّ، ومسارٌ لا ملفَّ فيه قاتل.
        f = _Fake(os.path.join(tmp, "override"))
        alt = os.path.join(tmp, "alt.woff2")
        with open(alt, "wb") as h:
            h.write(b"ALT-FONT")
        with _env(MIHRAB_ARABIC_FONT=alt):
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
        assert rc == 0, f"خطٌّ بديلٌ موجود رُفض:\n{out}"
        with open(os.path.join(f.tree, "src", "vs", "workbench", "browser", "media", "mihrab-rtl.css"), "rb") as h:
            assert b"base64,QUxULUZPTlQ=" in h.read(), "MIHRAB_ARABIC_FONT لم يُبدِّل الخطّ المحقون"
        with _env(MIHRAB_ARABIC_FONT=os.path.join(tmp, "none.woff2")):
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
        assert rc == 2 and "none.woff2" in out, f"MIHRAB_ARABIC_FONT إلى ملفٍّ غائب لم يوقف التطبيق (rc={rc})"
    finally:
        _rmtree(tmp)
