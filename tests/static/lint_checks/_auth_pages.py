# -*- coding: utf-8 -*-
"""صفحاتُ الدخول الثلاث [BR-08]: مساراتُ المرقِّعات وأهدافُها في اللقطة، ومحمِّلاتُها، ولونا روابط الصفحة من سمتَي محراب.

مساعدٌ بلا فحوص: تستورده مرايا build/patch_ms_loopback.py وbuild/patch_github_auth_page.py
وbuild/patch_github_auth_halo.py، ومرآةُ tests/bundle/check_injected.py لاختبارات مِجَسّات L2.
منقولٌ من نقطة الدخول كما هو [TST-04].
"""
import json
import os
import re
import sys

from lint_checks._framework import ROOT, _read


# ── صفحاتُ الدخول: المرقِّعاتُ وأهدافُها ومحمِّلاتُها [BR-08] (من نقطة الدخول)
_MS_LOOPBACK_PATCHER = "build/patch_ms_loopback.py"


_MS_LOOPBACK_TARGET = "extensions/microsoft-authentication/src/node/loopbackTemplate.ts"


def _ms_loopback_module():
    import importlib.util
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(
            "_mihrab_patch_ms_loopback", os.path.join(ROOT, *_MS_LOOPBACK_PATCHER.split("/")))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    return mod


_GITHUB_PAGE_PATCHER = "build/patch_github_auth_page.py"


_GITHUB_PAGE_TARGET = "extensions/github-authentication/media/index.html"


def _github_page_module():
    import importlib.util
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(
            "_mihrab_patch_github_auth_page", os.path.join(ROOT, *_GITHUB_PAGE_PATCHER.split("/")))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    return mod


_GITHUB_HALO_PATCHER = "build/patch_github_auth_halo.py"


_GITHUB_HALO_TARGET = "extensions/github-authentication/media/auth.css"


# لونا هالة المنبع بأيّ صيغة (‏rgba/rgb بفواصل أو مسافات، أو سداسيّ)، ولونا روابطه.
_GITHUB_HALO_VSCODE = re.compile(r"rgba?\(\s*0\s*[,\s]\s*122\s*[,\s]\s*204\b|rgba?\(\s*36\s*[,\s]\s*191\s*[,\s]\s*165\b"
                   r"|#007acc(?:[0-9a-f]{2})?\b|#24bfa5(?:[0-9a-f]{2})?\b|#4daafc\b|#005fb8\b", re.I)


# لونُ روابط الصفحة من سمتَي محراب (الداكنةُ افتراضُ الصفحة ثمّ الفاتحة).
_GITHUB_LINK_THEMES = ("extensions/mihrab-themes/themes/mihrab-dark-color-theme.json",
                       "extensions/mihrab-themes/themes/mihrab-light-color-theme.json")


def _github_links():
    return [json.loads(_read(os.path.join(ROOT, *t.split("/"))))["colors"]["textLink.foreground"]
            for t in _GITHUB_LINK_THEMES]


_GITHUB_HALO_EXTRA = "\n.vscode-icon:hover {\n\tfilter: drop-shadow(0 8px 24px rgba(0,122,204,.4));\n}\n"


def _github_halo_module():
    import importlib.util
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(
            "_mihrab_patch_github_auth_halo", os.path.join(ROOT, *_GITHUB_HALO_PATCHER.split("/")))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    return mod
