# -*- coding: utf-8 -*-
"""‏`build/lib/network.py` محمَّلًا مرّةً (‏`_net`)، لحرّاس network.json ولحارسَي افتراضات القشرة [TST-04].

مساعدٌ بلا فحوص: تستورده network_json.py وextensions/mihrab_shell/package_json.py، فلا تقترن الوحدتان في `--changed`.
منقولٌ من network.py كما هو.
"""
import importlib.util as _ilu
import os
import sys

from lint_checks._framework import ROOT

_NET = None


def _net():
    """‏`build/lib/network.py` يُحمَّل مرّةً، بلا `__pycache__` يكتبه في المستودع."""
    global _NET
    if _NET is None:
        _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec = _ilu.spec_from_file_location("_mihrab_network", os.path.join(ROOT, "build", "lib", "network.py"))
            _NET = _ilu.module_from_spec(spec)
            spec.loader.exec_module(_NET)
        finally:
            sys.dont_write_bytecode = _dwb
    return _NET
