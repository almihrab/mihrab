# -*- coding: utf-8 -*-
"""‏`build/package_assets.sh`: نسخةُ `inno_updater` المثبَّتة هي نسخةُ VSCodium الحاضرة [SIGN-06].

نثبّت النسخةَ والبصمةَ لـx64 وarm64 [UPD-06]، و`.upstream/build.sh` يبدّل أداةَ x64 بنسخته (‏`INNO_VERSION` في
‏`build/windows/install_inno_update.sh`) قبلنا. فإن رفعت VSCodium نسختَها (إصلاحٌ في التحديث مثلًا) بقينا على
القديمة بصمت، ولا يقول ذلك إلّا تنبيهٌ في سجلّ التغليف لا يقرؤه أحد. فيُقرأ رقمُها هنا في وظيفة البناء حيث
‏`.upstream` حاضر: الاختلافُ يُرى فيُرفع رقمُنا وبصمتُنا معه، لا انحرافٌ صامت. والمساواةُ تامّة: إن احتجنا يومًا
أن نسبق VSCodium أو نتأخّر عنها عمدًا، فذاك قرارٌ يغيّر هذا الفحصَ نفسَه، ويُكتب سببُه فيه.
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
