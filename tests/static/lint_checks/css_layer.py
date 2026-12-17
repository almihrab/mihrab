# -*- coding: utf-8 -*-
"""L0-6: طبقةُ CSS — لونُ التطبيق ومظهرُ الزجاج في امتداد الترحيب، ومقروئيّةُ التبويبات في سمتَي الزجاج؛ ومعها
ما جاورها في القسم: لقطةُ L1، وشريطُ العنوان مع القشرة.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
وحرّاسُ ورقة الزجاج نفسِها (بوّابتُها وحدودُها وقشرتُها ومضيفو القوائم وتباينُها والنافذةُ الشفّافة وحلقةُ البطاقة
وسياقُ التكديس وترتيبُ الرسم) انتقلت إلى patches/mihrab_glass_css.py، وحارسا ورقة الاتّجاه (القصرُ على RTL ومحرّرُ
الدمج) إلى patches/mihrab_rtl_css.py، وحارسُ ورقة الهويّة إلى patches/mihrab_identity_css.py
(وجدولُ أصنافها إلى المساعد _css.py)، وحقنُ ورقتَي الهويّة والزجاج في مسار البناء إلى
build/patch_workbench_rtl.py، ووصلُ الخطّ بعد البناء إلى build/patch_workbench_font.py، وحرّاسُ افتراضات القشرة
(إبرازُ يونيكود، والخطُّ العربيّ المحزوم، وصندوقُ رسالة الالتزام، ووحدةُ التصحيح، وحدودُ الكلمة) إلى
extensions/mihrab_shell/package_json.py.
ولونُ التطبيق ومظهرُ الزجاج هنا يعيدان تشغيلَ حرّاس الزجاج، ويبدّلان `_contrast` و`_glass_values` بـ`patched(...)`
لا بـ`globals()`: يبدّلهما في كلِّ وحدةٍ تحمل نسختَهما، فحارسُ الزجاج في وحدته يرى المبدَّلَ أيضًا.
"""
import json
import os
import re
import subprocess

from lint_checks._contrast import AA_MIN, AA_NON_TEXT, _contrast, _mix_hex, colors_of
from lint_checks._css import _glass_body, _glass_theme_classes
from lint_checks._glass import _MENU_FG_DEFAULT, _glass_values
from lint_checks._framework import M, ROOT, _read, check, patched
# ‏حرّاسُ لون التطبيق ومظهرِ الزجاج يعيدون تشغيلَ حرّاس الورقة على ما يكتبه الامتداد.
from lint_checks.patches.mihrab_glass_css import _glass_contrast, _glass_menu_contrast, _glass_popup_contrast


@check("لقطة L1 مواكِبة لوسم المنبع المثبَّت (upstream.json)",
       subject="tests/apply/snapshot/SNAPSHOT_TAG.txt", reads=["upstream.json"])
def _snapshot_matches_upstream():
    # يُغلق حلقيّة L1-في-CI: لو رُقِّي المنبع دون refresh_snapshot، يصير الفحص على لقطة
    # قديمة بلا معنى. نُلزِم أنّ وسم اللقطة = وسم upstream.json (وإلّا: حدِّث اللقطة).
    tag_file = os.path.join(ROOT, "tests", "apply", "snapshot", "SNAPSHOT_TAG.txt")
    up_file = os.path.join(ROOT, "upstream.json")
    # ‏اللقطةُ متتبَّعة، فغيابُها مسارٌ خاطئ لا «فرعٌ بلا لقطة»: نقلُ `apply/` دون تحديث هذا السطر
    # كان سيُحوِّل الفحصَ إلى نجاحٍ صامت [TST-02].
    assert os.path.isfile(tag_file), "لا %s — هل نُقلت اللقطة؟" % os.path.relpath(tag_file, ROOT)
    assert os.path.isfile(up_file), "لا upstream.json في الجذر %s" % ROOT
    up_tag = json.load(open(up_file, encoding="utf-8")).get("vscodium", {}).get("tag", "")
    snap_tag = ""
    for line in open(tag_file, encoding="utf-8"):
        if "tag:" in line:
            snap_tag = line.split("tag:", 1)[1].strip()
            break
    assert snap_tag == up_tag, (
        f"لقطة L1 ({snap_tag}) ≠ وسم المنبع ({up_tag}) — شغّل `python tests/apply/refresh_snapshot.py` بعد ترقية المنبع؛ "
        "لا تحرّر SNAPSHOT_TAG.txt باليد: يخضرّ الفحصُ واللقطةُ قديمة")


@check("[AC-01] لونُ التطبيق: نموذجُ الامتداد نموذجُ حرّاس الزجاج بقيمه، وألوانُه السبعة تجتازها بالنموذجين معًا",
       subject="extensions/mihrab-welcome/accent-color.js", reads=["patches/mihrab-glass.css", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "build/patch_menu_tokens.py", "patches/manifest.py"])
def _accent_model():
    """لونُ التطبيق يكتب ‏focusBorder، ومنه يُشتقّ التوهّجُ وصبغةُ القوائم وحبّةُ التبويب — فكلُّ لونٍ يعرضه يجب أن يجتاز
    حرّاسَ الزجاج الثلاثة كما يجتازها الفيروزيّ. والامتدادُ يقرّب اللونَ المخصَّص بنموذجٍ منقولٍ عنها (‏MODEL في
    accent-color.js)؛ فهنا: ‏(١) قيمُ النموذج هي ما تقرؤه الحرّاسُ من السمتين والورقة، ‏(٢) الألوانُ السبعةُ تجتاز
    الحرّاسَ أنفسَهم (والتبويبات) بالسمة وفوقها ما يكتبه الامتدادُ فعلًا (‏customizationsFor) — ومعها عيّناتُ اللون المخصَّص
    بعد تقريبها، ‏(٣) أدنى تباينٍ في نموذج الامتداد (يُشغَّل بـnode) هو أدناه هنا بعينه
    — وإلّا قرّب الامتدادُ لونًا مخصَّصًا بنموذجٍ غيرِ ما يُرسَم. (كان النموذجُ قد بقي على صيغة القسم 1 فرسبت ستّةٌ
    من السبعة لمّا اتّسعت الحرّاسُ.)"""
    rel = os.path.join("extensions", "mihrab-welcome", "accent-color.js")
    src = _read(os.path.join(ROOT, rel))
    m = re.search(r"// MODEL-BEGIN\nconst MODEL = (\{.*?\});\n// MODEL-END", src, re.S)
    assert m, f"لا كتلةَ MODEL بين علامتيها في {rel}"
    model = json.loads(m.group(1))
    body = _glass_body()
    v = _glass_values()
    num = lambda var: float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", body).group(1)) / 100
    off = lambda var: float(re.search(re.escape(var) + r"\s*:\s*color-mix\([^;]*?calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\)",
                                      body).group(1)) / 100
    want = {"tint": v["tint"], "teal": v["teal"], "bottom": v["bottom"], "tealInactive": v["teal_inactive"],
            "bottomInactive": v["bottom_inactive"], "titlebarOff": v["titlebar_off"], "header": v["header"],
            "menuTint": num("--mihrab-glass-menu-tint"), "menuSelection": num("--mihrab-glass-menu-selection"),
            "menuOff": off("--modern-ui-glass-menu-background"), "quickInputOff": off("--modern-ui-glass-quick-input-background"),
            "notificationsOff": off("--modern-ui-glass-notifications-background")}
    got = model["glass"]
    assert set(got) == set(want) and all(abs(got[k] - want[k]) < 1e-9 for k in want), (
        f"نسبُ الزجاج في {rel} غيرُ نسب الورقة: " + str({k: (got.get(k), want[k]) for k in want if got.get(k) != want[k]}))
    kb_default = float(re.search(r'KB_OPACITY = "var\(--mihrab-menu-keybinding-opacity, ([\d.]+)\)"',
                                 _read(os.path.join(ROOT, "build", "patch_menu_tokens.py"))).group(1))
    theme_cls = _glass_theme_classes()
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    TEXT = ("foreground", "sideBar.foreground", "sideBarTitle.foreground", "panelTitle.activeForeground",
            "activityBar.foreground", "sideBarSectionHeader.foreground")
    files = {"dark": "mihrab-dark-color-theme.json", "light": "mihrab-light-color-theme.json"}
    assert set(files.values()) == set(M.GLASS_THEME_FILES), f"سمتا الزجاج تغيّرتا: {M.GLASS_THEME_FILES}"
    for name, fn in files.items():
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        kind = td.get("type", "dark")
        kb = re.search(r"\." + re.escape(theme_cls[fn]) + r"\s*\{[^}]*--mihrab-menu-keybinding-opacity\s*:\s*([\d.]+)\s*;", body)
        widget_bg, widget_fg = c.get("editorWidget.background"), c.get("editorWidget.foreground") or c["foreground"]
        want_t = {"sheen": v["sheen"][fn], "saturate": v["saturate"][fn], "keybindingOpacity": float(kb.group(1)) if kb else kb_default,
                  "colors": {
                      "editor": c["editor.background"], "sideBar": c["sideBar.background"], "panel": c["panel.background"],
                      "activityBar": c.get("modernActivityBar.background") or c["activityBar.background"],
                      "shell": c["modernUI.shellBackground"],
                      "inactiveShell": c.get("modernUI.inactiveShellBackground") or c["modernUI.shellBackground"],
                      "sectionHeader": c.get("sideBarSectionHeader.background"),
                      "text": [c[k] for k in TEXT if k in c], "activityInactive": c["activityBar.inactiveForeground"],
                      "titleActive": c["titleBar.activeForeground"], "titleInactive": c["titleBar.inactiveForeground"],
                      "menuBackground": c.get("menu.background") or c.get("dropdown.background"),
                      "menuForeground": c.get("menu.foreground") or c.get("dropdown.foreground") or _MENU_FG_DEFAULT.get(
                          "vs-dark" if kind == "dark" else "vs", None) or c.get("foreground"),
                      "menuEdge": c["menu.selectionBorder"],
                      "quickInputBackground": c.get("quickInput.background") or widget_bg,
                      "quickInputForeground": c.get("quickInput.foreground") or widget_fg,
                      "notificationsBackground": c.get("notifications.background") or widget_bg,
                      "notificationsForeground": c.get("notifications.foreground") or widget_fg}}
        assert model.get(name) == want_t, (
            f"نموذجُ «{name}» في {rel} غيرُ ما تقرؤه الحرّاسُ: " +
            str({k: (model.get(name, {}).get("colors", {}).get(k), x) for k, x in want_t["colors"].items()
                 if model.get(name, {}).get("colors", {}).get(k) != x} or
                {k: (model.get(name, {}).get(k), want_t[k]) for k in ("sheen", "saturate", "keybindingOpacity")}))
    # ما يكتبه الامتدادُ لكلّ لونٍ في كلّ سمة، وكلُّ تباينٍ يقيسه نموذجُه — من node: الألوانُ السبعةُ كما في ACCENTS،
    # و**عيّناتٌ من اللون المخصَّص بعد تقريبها** (‏resolveAccent): ‏violations حَكَمٌ على ‏fitAccent في الامتداد، فهنا
    # حَكَمٌ مستقلٌّ عنه — حرّاسُ Python — يقيس ما يُطبَّق لمن كتب لونًا فاقعًا (مراجعةُ الاختبارات).
    # و‏node شرطٌ لا يُتخطّى: البناءُ نفسُه يحتاجه، ووظيفتا CI اللتان تشغّلان L0 تشغّلان ‏node --test في الخطوة نفسِها
    # — فغيابُه عطبٌ في البيئة لا نسخةُ عملٍ نظيفة (خلافًا لـ‏.upstream الذي يُتخطّى بإعلان).
    samples = ["#FF0000", "#FFFF00", "#00FF00", "#0000FF", "#FFFFFF", "#000000", "#808080", "#CC1122"]
    script = ("const A=require(process.argv[1]);const S=JSON.parse(process.argv[2]);"
              "const items=A.ACCENTS.map(a=>({id:a.id,dark:a.dark,light:a.light}));"
              "for(const h of S){const r=A.resolveAccent(A.CUSTOM_ID,h);if(!r)throw new Error('لا يُقرَّب '+h);"
              "items.push({id:'custom'+h,dark:r.dark,light:r.light});}"
              "for(const it of items){const r={},w={},v={};for(const t of ['dark','light']){w[t]=A.customizationsFor(it[t],A.THEMES[t]);"
              "const c=A.glassChecks(it[t],A.THEMES[t]);for(const k in c.raw){r[k]=Math.min(r[k]??Infinity,c.raw[k]);"
              "(v[k]??=[]).push(...c.seen[k].map(x=>x.toFixed(9)));}}Object.assign(it,{raw:r,seen:v,write:w});}"
              "console.log(JSON.stringify(items));")
    try:
        out = subprocess.run(["node", "-e", script, os.path.join(ROOT, rel), json.dumps(samples)], capture_output=True, text=True,
                             encoding="utf-8", timeout=300)
    except FileNotFoundError:
        raise AssertionError("لا node — نموذجُ لون التطبيق في الامتداد لا يُطابَق بحرّاس الزجاج")
    assert out.returncode == 0, f"تعذّر تشغيلُ نموذج الامتداد: {out.stderr[-300:]}"
    js = {it["id"]: it for it in json.loads(out.stdout)}
    presets = [(i, it["dark"], it["light"]) for i, it in js.items()]
    assert presets[0][0] == "teal" and len(presets) == 7 + len(samples), (
        f"ألوانُ التطبيق في {rel}: {[p[0] for p in presets]}")
    # (٢) كلُّ لونٍ يجتاز الحرّاسَ بما يكتبه الامتدادُ فوق السمة — ويُسجَّل أدنى تباينٍ في كلٍّ من الثلاثة.
    orig = _contrast
    py = {}
    for pid, dark, light in presets:
        over = {files[t]: js[pid]["write"][t] for t in files}
        assert over[files["dark"]]["focusBorder"] == dark and over[files["light"]]["focusBorder"] == light, (
            f"«{pid}»: الامتدادُ لا يكتب لونَه نفسَه في ‏focusBorder")
        for group, fn_ in (("glass", _glass_contrast), ("menu", _glass_menu_contrast), ("popup", _glass_popup_contrast),
                           ("tabs", _glass_tabs_readable)):
            seen = []
            try:
                with patched(_contrast=lambda a, b: seen.append(orig(a, b)) or seen[-1]):
                    fn_(over=over)
            except AssertionError as e:
                raise AssertionError(f"لونُ التطبيق «{pid}» ({dark} · {light}) يرسب في حارس {group}: {str(e)[:300]}")
            assert seen, f"لونُ التطبيق «{pid}»: حارسُ {group} لم يقس تباينًا واحدًا — التبديلُ لم يبلغ قارئَه [TST-04]"
            py[(pid, group)] = (min(seen), {f"{x:.9f}" for x in seen})
    # (٣) نموذجُ الامتداد يقيس الحالاتِ نفسَها ويحسب الأدنى نفسَه — مجموعةُ التباينات كلُّها لا الأدنى وحدَه: نموذجٌ
    # أسقط التوهّجَ السفليَّ من القوائم بقي أدناه أدنى L0 في الألوان السبعة (مُصابٌ نجا) وهو يقبل لونًا مخصَّصًا يرسب.
    # (والتبويباتُ يقيسها ‏violations() في الامتداد بقيودها، لا هنا.)
    bad = []
    for (pid, group), (low, cases) in py.items():
        if group == "tabs":
            continue
        theirs = set(js[pid]["seen"][group])
        if abs(js[pid]["raw"][group] - low) > 1e-9 or theirs != cases:
            bad.append((pid, group, round(js[pid]["raw"][group], 3), round(low, 3),
                        f"في L0 وحده: {sorted(cases - theirs)[:2]}", f"في الامتداد وحده: {sorted(theirs - cases)[:2]}"))
    assert not bad, f"نموذجُ الامتداد يقيس غيرَ ما تقيسه الحرّاس (لون، حارس، أدنى الامتداد، أدنى L0، …): {bad[:3]}"


@check("[AC-03/04] مظهرُ الزجاج: عند كلّ كثافةٍ وقوّة توهّج، التوهّجُ الذي يكتبه الامتدادُ يجتاز الحرّاسَ وأقوى منه يرسب",
       subject="extensions/mihrab-welcome/accent-color.js", reads=["patches/mihrab-glass.css", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "build/patch_menu_tokens.py", "patches/manifest.py"])
def _accent_look():
    """كثافةُ الزجاج تنزل حتّى ‎15%‎ (‏modernUIFrostedGlassOpacity ‏50)، فيظهر التوهّجُ من خلف البطاقات. الامتدادُ يكتب لكلّ
    لونٍ وسمةٍ أقوى توهّجٍ لا يرسب ما دونه (نسبةٌ ‏‎0–100‎ — المنبعُ يرسم الشفافيّةَ بمنزلتين، فهي المستوياتُ المرسومة) في
    ‏mihrab.glassGlow (‏glowFor). هنا حَكَمٌ مستقلّ — حرّاسُ Python بقيم الورقة وقد طُبِّقت عليها الكثافةُ والتوهّجُ **بالشفافيّة
    المرسومة** — يقيس: ‏(١) ما يكتبه الامتدادُ يجتاز الحرّاسَ الثلاثة، وما دونه (الصفرُ ونصفُه)، ‏(٢) ونسبةٌ أقوى ترسب إن
    خُفِّف — أوّلُ رسوبٍ بالتعريف، فلا يُخفَّف بلا داع، ‏(٣) والبايتُ المكتوبُ يُرسَم بالنسبة نفسِها، ‏(٤) والفيروزيُّ
    بالمظهر الافتراضيّ لا يكتب شيئًا، ‏(٥) **واحتياطُ الورقة** لمن عطّل الامتداد يجتاز بالألوان السبعة عند كلّ كثافة."""
    rel = os.path.join("extensions", "mihrab-welcome", "accent-color.js")
    samples = ["#FF0000", "#FFFF00", "#FFFFFF", "#000000"]
    looks = [(50, 100), (65, 100), (64.6, 100), (100, 100), (50, 40), (80, 60)]
    script = ("const A=require(process.argv[1]);const S=JSON.parse(process.argv[2]),L=JSON.parse(process.argv[3]);"
              "const items=A.ACCENTS.map(a=>({id:a.id,dark:a.dark,light:a.light}));"
              "for(const h of S){const r=A.resolveAccent(A.CUSTOM_ID,h);items.push({id:'custom'+h,dark:r.dark,light:r.light});}"
              "const out=[];for(const it of items)for(const [op,g] of L){const look=A.lookOf(true,op,g);"
              "const w={};for(const t of ['dark','light'])w[t]={a:A.glowFor(it[t],A.THEMES[t],look),"
              "write:A.customizationsFor(it[t],A.THEMES[t])};"
              "out.push({id:it.id,dark:it.dark,light:it.light,op,g,w,blocks:A.desiredBlocks(it.id==='teal'?'teal':(A.ACCENTS.some(a=>a.id===it.id)?it.id:'custom'),"
              "it.id.startsWith('custom')?it.id.slice(6):'',look)});}"
              "console.log(JSON.stringify({out,teal:A.desiredBlocks('teal','',A.DEFAULT_LOOK),labels:{dark:A.THEMES.dark.label,light:A.THEMES.light.label}}));")
    try:
        res = subprocess.run(["node", "-e", script, os.path.join(ROOT, rel), json.dumps(samples), json.dumps(looks)],
                             capture_output=True, text=True, encoding="utf-8", timeout=300)
    except FileNotFoundError:
        raise AssertionError("لا node — مظهرُ الزجاج في الامتداد لا يُطابَق بحرّاس الزجاج")
    assert res.returncode == 0, f"تعذّر تشغيلُ نموذج الامتداد: {res.stderr[-300:]}"
    js = json.loads(res.stdout)
    assert js["teal"] == {}, f"الفيروزيُّ بالمظهر الافتراضيّ يكتب: {js['teal']}"
    files = {"dark": "mihrab-dark-color-theme.json", "light": "mihrab-light-color-theme.json"}
    base = _glass_values()

    def scaled(op, pct):
        k = pct / 100
        return {"tint": base["tint"] + (op - 80) / 100, "teal": base["teal"] * k, "bottom": base["bottom"] * k,
                "teal_inactive": base["teal_inactive"] * k, "bottom_inactive": base["bottom_inactive"] * k}

    def passes(over, op, alphas):
        v = {**base, "per": {files[t]: scaled(op, a) for t, a in alphas.items()}}
        try:
            with patched(_glass_values=lambda: v):
                for fn_ in (_glass_contrast, _glass_menu_contrast, _glass_popup_contrast):
                    fn_(over=over)
            return True
        except AssertionError:
            return False

    for it in js["out"]:
        want = it["g"]
        over = {fn: it["w"][t]["write"] for t, fn in files.items()}
        alphas = {t: it["w"][t]["a"] for t in files}
        tag0 = f"«{it['id']}» كثافة {it['op']} توهّج {it['g']}%"
        assert passes(over, it["op"], alphas), f"{tag0}: التوهّجُ الذي يكتبه الامتداد {alphas}% يرسب في حرّاس الزجاج"
        for lower in (0, 0.5):
            low = {t: int(a * lower) for t, a in alphas.items()}
            assert passes(over, it["op"], low), f"{tag0}: ما دون ما يكتبه الامتداد ({low}%) يرسب — ليس أوّلَ رسوب"
        for t, fn in files.items():
            a = alphas[t]
            tag = f"«{it['id']}» {t} كثافة {it['op']} توهّج {it['g']}%"
            assert isinstance(a, int) and 0 <= a <= want, f"{tag}: توهّجٌ {a} ليس نسبةً صحيحةً في ‎0–{want}‎"
            if a < want:
                assert not passes(over, it["op"], {**alphas, t: a + 1}), (
                    f"{tag}: خُفِّف التوهّجُ إلى {a}% و{a + 1}% يجتاز — تخفيفٌ بلا داع")
            byte = int(a * 2.55 + 0.5)
            assert round(byte / 255, 2) == a / 100, f"{tag}: البايتُ {byte} يُرسَم {byte / 255:.2f} لا {a / 100}"
            block = it["blocks"].get(f"[{js['labels'][t]}]", {})
            got = block.get("mihrab.glassGlow")
            exp = None if (a == 100 and it["op"] >= 80) else (it[t] + f"{byte:02X}")
            assert got == exp, f"{tag}: يكتب ‏mihrab.glassGlow = {got}، والمنتظَر {exp}"
    # (٥) احتياطُ الورقة (لا امتداد: لا لونَ مساهَم، والتوهّجُ ‏focusBorder مخفَّفًا بالكثافة) — للألوان السبعة، عند كلّ كثافةٍ
    # صحيحةٍ تحت الافتراض وكسريّة. معادلتُه بنصّها يحرسها فحصُ الورقة؛ وهنا أنّها تحت ما يُقرأ.
    presets = [it for it in js["out"] if not it["id"].startswith("custom") and it["op"] == 50 and it["g"] == 100]
    assert len(presets) == 7, [it["id"] for it in presets]
    for op in [x for x in range(50, 80)] + [64.6]:
        k = 100 - max(0, 80 - op) * 2
        for it in presets:
            over = {fn: it["w"][t]["write"] for t, fn in files.items()}
            assert passes(over, op, {t: k for t in files}), (
                f"احتياطُ الورقة بلا امتداد: «{it['id']}» عند كثافة {op} وتوهّجٍ {k}% يرسب — اخفض معامل --mihrab-glow-color")


@check("سمتا الزجاج: التبويبُ النشطُ حبّةٌ تُرى ونصُّ التبويبات مقروء",
       subject="extensions/mihrab-themes/gen_themes.py", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "patches/mihrab-glass.css", "patches/manifest.py"])
def _glass_tabs_readable(over=None):
    """الحبّةُ النشطةُ بلون المحرّر حرفًا كانت نصًّا عائمًا لا زرًّا في الداكنة (مراجعةُ التجربة): تتميّز عن شريط
    التبويبات ‎≥1.3:1‎ ولها حافّةٌ بلون التمييز في الورقة، ونصُّها ونصُّ غيرِ النشطة ‎≥4.5:1‎."""
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    for fn in M.GLASS_THEME_FILES:
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        if over:
            c = {**c, **over[fn]}
        strip = c["editor.background"]
        active = c["modernEditorTab.activeBackground"]
        assert _contrast(active, strip) >= 1.3, f"{fn}: الحبّةُ النشطة {active} لا تتميّز عن {strip}"
        for fg, bg in (("modernEditorTab.activeForeground", active), ("tab.inactiveForeground", strip)):
            r = _contrast(c[fg], bg)
            assert r >= AA_MIN, f"{fn}: {fg} = {c[fg]} فوق {bg} تباينه {r:.2f}:1 < {AA_MIN}:1"
    body = _glass_body()
    assert re.search(r"\.tab\.active\s*\{[^}]*box-shadow\s*:\s*inset 0 0 0 1px var\(--mihrab-glass-accent-edge\)", body), (
        "الحبّةُ النشطةُ بلا حافّةٍ بلون التمييز في الورقة")
    # والحافّةُ مؤشّرُ حالةٍ غيرُ نصّيّ: ‎≥3:1‎ مع الحبّة ومع الصفّ المحدَّد (WCAG 1.4.11 — مراجعةُ الاختبارات).
    edge = re.search(r"--mihrab-glass-accent-edge\s*:\s*([^;]+);", body).group(1).strip()
    m = re.fullmatch(r"color-mix\(in srgb, var\(--vscode-focusBorder\) (\d+)%, transparent\)", edge)
    assert edge == "var(--vscode-focusBorder)" or m, f"حافّةُ الحالة ليست من لون التمييز: {edge}"
    alpha = 1.0 if not m else int(m.group(1)) / 100
    for fn in M.GLASS_THEME_FILES:
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        if over:
            c = {**c, **over[fn]}
        for under in ("modernEditorTab.activeBackground", "list.inactiveSelectionBackground"):
            r = _contrast(_mix_hex(c["focusBorder"], c[under], alpha), c[under])
            assert r >= AA_NON_TEXT, f"{fn}: حافّةُ الحالة فوق {under} تباينها {r:.2f}:1 < {AA_NON_TEXT}:1"


@check("سمتا الزجاج: شريطُ العنوان بلون القشرة نفسِه ونصُّه مقروء — لا شريطٌ بلونين حين يغيب الزجاج",
       subject="extensions/mihrab-themes/gen_themes.py", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "patches/manifest.py"])
def _titlebar_matches_shell():
    """المنبعُ يلوّن عنصرَ الشريط بـ`titleBar.*Background` والقشرةَ بلونٍ منفصل (‏titlebarPart.ts)، وأزرارُ
    النافذة الأصليّة تأخذ لونَ الشريط. فإن اختلفا رأى من أطفأ الزجاجَ شريطًا بلونين وكتلةً تحت الأزرار
    (مراجعةُ الشيفرة)."""
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    for fn in M.GLASS_THEME_FILES:
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        for bar, shell in (("titleBar.activeBackground", "modernUI.shellBackground"),
                           ("titleBar.inactiveBackground", "modernUI.inactiveShellBackground")):
            assert c.get(bar, "").upper() == c.get(shell, "").upper(), (
                f"{fn}: {bar} = {c.get(bar)} ≠ {shell} = {c.get(shell)} — عدِّلهما معًا في gen_themes.py")
        # ونصُّ الشريط ‎≥4.5:1‎ فوقه نشطًا وغيرَ نشط: تعميقُ الشريط إلى لون القشرة أنزل نصَّ النافذة غيرِ النشطة
        # في الفاتحة إلى ‎3.05:1‎ (مراجعةُ الشيفرة) — والقرارُ ألّا يُستثنى غيرُ النشط.
        for fg, bg in (("titleBar.activeForeground", "titleBar.activeBackground"),
                       ("titleBar.inactiveForeground", "titleBar.inactiveBackground")):
            r = _contrast(c[fg], c[bg])
            assert r >= AA_MIN, f"{fn}: {fg} = {c[fg]} فوق {c[bg]} تباينه {r:.2f}:1 < {AA_MIN}:1"
