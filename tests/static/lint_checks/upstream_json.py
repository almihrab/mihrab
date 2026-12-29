# -*- coding: utf-8 -*-
"""فحوصُ ‏`upstream.json`، ملفِّ تثبيت المنبع: VSCodium مثبَّتٌ بإيداعٍ كامل لا بوسمٍ يمكن نقلُه [PIN-01]،
وأداةُ التحديث كذلك [UPD-09].

مرآةُ upstream.json في الجذر، منقولةٌ من نقطة الدخول كما هي [TST-04]. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module upstream_json` (ثانية)،
و`--where upstream.json` يسردها.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("upstream.json يثبّت VSCodium بإيداعٍ كامل [PIN-01]",
       subject="upstream.json")
def _upstream_pins_commit():
    """الوسمُ وحدَه اسمٌ يمكن نقلُه. والسكربتان يرفضان تثبيتًا مختصَرًا، فهذا يمسكه قبل أيّ بناء."""
    pin = json.loads(_read(os.path.join(ROOT, "upstream.json")))["vscodium"]
    c = pin.get("commit") or ""
    assert re.fullmatch(r"[0-9a-f]{40}", c), (
        "upstream.json: vscodium.commit=%r ليس إيداعًا كاملًا (40 حرفًا من 0-9 وa-f) [PIN-01]" % c)

@check("مصدرُ أداة التحديث ومصرِّفُها مثبَّتان، ونسختُها النسخةُ المشحونة [UPD-09]",
       subject="upstream.json", reads=["build/package_assets.sh"])
def _pins():
    d = json.loads(_read(os.path.join(ROOT, "upstream.json")))
    pin, rust = d["innoUpdater"], d["toolchain"]["rust"]
    assert re.fullmatch(r"[0-9a-f]{40}", pin["commit"]), (
        f"upstream.json: innoUpdater.commit={pin['commit']!r} ليس إيداعًا كاملًا [UPD-09]")
    assert re.fullmatch(r"\d+\.\d+\.\d+", rust), (
        f"upstream.json: toolchain.rust={rust!r} ليس إصدارًا كاملًا (‏stable يتغيّر وحدَه) [UPD-09]")
    pkg = _read(os.path.join(ROOT, "build", "package_assets.sh"))
    ver = re.search(r'(?m)^INNO_UPDATER_VERSION="([0-9.]+)"$', pkg)
    sha = re.search(r'(?m)^INNO_UPDATER_SHA256="([0-9a-f]{64})"$', pkg)
    assert ver and sha, "package_assets.sh بلا INNO_UPDATER_VERSION أو INNO_UPDATER_SHA256 [UPD-09]"
    assert (pin["tag"], pin["releaseSha256"]) == ("v" + ver.group(1), sha.group(1)), (
        f"upstream.json: innoUpdater على {pin['tag']} والمشحونةُ {ver.group(1)} (‏build/package_assets.sh)، "
        "أو بصمتاهما مختلفتان — يُرفعان معًا [UPD-09]")
