# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/049-default-configuration-copy.patch` [T391]: نموذجُ الافتراضات يُنسخ قبل تعديله، فيبلغ
الافتراضُ الجديدُ المحرّرَ المفتوح. مِجَسُّ L2 يعدّ النسخَ في الحزمة بعد بناءٍ كامل ولا يرى ترتيبَه، وهذا يقيس الترتيبَ قبل البناء.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.default_configuration_copy`.
"""
import os

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/049-default-configuration-copy.patch"
_SERVICE = ("const [, policyModel, userModel] = await Promise.all([this.defaultConfiguration.initialize(), this.policyConfiguration.initialize(), "
            "this.userConfiguration.loadConfiguration()]);", "this.defaultConfiguration.configurationModel,")
_WANT = ["protected onDidUpdateConfiguration(properties: string[], defaultsOverrides?: boolean): void {",
         "this._configurationModel = this._configurationModel.merge();",
         "this.updateConfigurationModel(properties, this.getConfigurationProperties());",
         "this._onDidChangeConfiguration.fire({ defaults: this.configurationModel, properties });",
         "}"]


@check("الرقعةُ 049 تنسخ نموذجَ الافتراضات قبل تعديله لا بعده، وخدمةُ الإعدادات تقرؤه بعد التحميل لا قبله [T391]",
       subject=_REL, reads=["patches/manifest.py"])
def _defaults_copied_before_update():
    assert ("diff", _REL, None) in M.APPLY_STEPS, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    service, _, model = _read(os.path.join(ROOT, _REL)).partition("diff --git a/src/vs/platform/configuration/common/configurations.ts")
    added = [l[1:].strip() for l in service.splitlines() if l.startswith("+") and not l.startswith("+++")]
    assert added[:1] + added[-1:] == [_SERVICE[0], _SERVICE[1]], f"configurationService.ts لا تقرأ الافتراضات بعد التحميل: {added}"
    lines = model.splitlines()
    after = [l[1:].strip() for l in lines if l[:1] in (" ", "+") and not l.startswith("+++")]
    after = [l for l in after if l and not l.startswith("//")]
    assert _WANT[0] in after, f"{_REL} لا تمسّ onDidUpdateConfiguration"
    at = after.index(_WANT[0])
    assert after[at:at + len(_WANT)] == _WANT, f"onDidUpdateConfiguration بعد الرقعة ليست نسخًا ثمّ تعديلًا ثمّ إخبارًا: {after[at:]}"
