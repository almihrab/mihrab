# -*- coding: utf-8 -*-
"""[SRC-01] محلِّلُ عمق الكتل (‏lint_checks/_sh.py) على الحالات التي أخطأ فيها.

شاهدُه في الحارس أن ينتهيَ `build.sh` على عمقِ صفر. وأوّلُ صياغةٍ له كانت تنتهي على صفرٍ
**وهي عمياء**: اقتباسٌ متداخل (`"${V:-$(grep '"node"' f)}"`) قلب حالتَها فطمست ستَّمئة سطر،
والتوازنُ وقع صدفة. فيُقاس هنا على كلّ صيغةٍ أخطأ فيها: لكلّ نصٍّ سطرٌ معلَّمٌ وعمقُه المنتظَر.

    python tests/static/test_sh_blocks.py
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
# ‏بلا ‎__pycache__‎ للمساعد، كنقطة الدخول (‏lint_patchers.py): طفراتُ `sh-*` تُزرَع في _sh.py، وبايتكودٌ
# مختومٌ بالثانية والحجم كان سيُبقي طفرةً بالحجم نفسِه تُزال في الثانية نفسِها.
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
from lint_checks import _sh  # noqa: E402

# (الوصف، النصّ، العمقُ المنتظَر لسطر «MARK»). والعمقُ عند بداية السطر.
CASES = [
    ("اقتباسٌ متداخلٌ داخل $(…) داخل \"${…}\"",
     'V="${A:-$(grep -oE \'"node"[^"]*"\' f | head -1)}"\nif true; then\nMARK\nfi\n', 1),
    ("$(…) مباشرةً داخل \"…\" وفيه اقتباسٌ مفرد",
     'X="$(echo "it\'s")"\nif true; then\nMARK\nfi\n', 1),
    ("heredoc داخل $(…) لا يُعدّ كودُه أوامر",
     'x="$(python - <<\'PY\'\nif True:\n    pass\nPY\n)"\nMARK\n', 0),
    ("here-string ليس heredoc",
     'while read -r l; do\n  :\ndone <<< "$v"\nMARK\n', 0),
    ("تعليقٌ يذكر <<X لا يفتح heredoc",
     '# <<BLOCK — سياج\nif true; then\nMARK\nfi\n', 1),
    ("دالّة: name() { … }",
     'f() {\nMARK\n}\n', 1),
    ("دالّةٌ على سطرٍ واحدٍ وفيها if",
     'f() { if [[ x ]]; then a; else b; fi; }\nMARK\n', 0),
    ("|| { …; exit 1; } على سطرٍ واحد",
     'cmd || { echo "x" >&2; exit 1; }\nMARK\n', 0),
    ("|| { مفتوحةٌ تُغلَق في سطرٍ لاحق",
     'cmd || {\n  MARK\n  exit 1; }\n', 1),
    ("اقتباسٌ يعبر الأسطر بشرطةٍ مائلة",
     'S="$("$P" "$R/x.py" \\\n     "$U/y.rs")" || {\n  MARK\n  exit 1; }\n', 1),
    ("case بأنماطٍ مفصولةٍ بـ| و;;",
     'case "$x" in\n  a|b) y=1 ;;\n  *) MARK ;;\nesac\n', 1),
    ("كلماتٌ محجوزةٌ داخل نصٍّ مقتبس لا تُعدّ",
     'echo "if then fi done {"\nMARK\n', 0),
    ("if false; then … fi متعدّدُ الأسطر",
     'if false; then\nMARK\nfi\n', 1),
    # ── حالاتُ مراجعة الاختبارات (الجولة 4): ما أخطأ فيه محلِّلُ 41333e4 ──
    ("جسمُ heredoc فيه فاصلةٌ عليا لا يفتح اقتباسًا",
     "cat <<EOF\nDon't\nEOF\nif true; then\nMARK\nfi\n", 1),
    ("نصٌّ مقتبسٌ يذكر <<WORD ليس heredoc",
     'echo "use <<EOF here"\nMARK\n', 0),
    ("إزاحةٌ في $((…)) ليست heredoc",
     'x=$(( a << b ))\nMARK\n', 0),
    ("ذراعُ case وفيها if على السطر نفسِه",
     'case $x in\n  a) if true; then y; fi ;;\n  (b) { :; } ;;\nesac\nMARK\n', 0),
    ("function name { … }",
     'function foo {\n  MARK\n}\n', 1),
    ("قوقعةٌ فرعيّة ( … ) كتلة",
     'false && (\n  MARK\n)\n', 1),
    ("قوقعةٌ فرعيّةٌ فيها if: كلماتُها أوامر",
     '(\n  if true; then\n    MARK\n  fi\n)\n', 2),
    ("دالّةٌ جسمُها قوقعةٌ فرعيّة",
     'f() (\n  MARK\n)\n', 1),
    ("مصفوفةٌ متعدّدةُ الأسطر وعناصرُها كلماتٌ محجوزة",
     'arr=(\n  done\n  fi\n)\nMARK\n', 0),
    ("سطرٌ مكمَّلٌ بشرطةٍ مائلة يبدأ بكلمةٍ محجوزة",
     'echo a \\\n  if\nMARK\n', 0),
    ("$'…' فيه فاصلةٌ عليا مُهرَّبة",
     "x=$'it\\'s'\nMARK\n", 0),
    ("كلماتٌ محجوزةٌ وسائطَ لأمر: echo then fi",
     'echo then fi { done\nif true; then\nMARK\nfi\n', 1),
    ("if { …; }; then: ما بعد if موضعُ أمر",
     'if { true; }; then\nMARK\nfi\n', 1),
    # ── حالاتُ مراجعة الاختبارات (الجولة 6): كلُّ كلمةٍ في `_SH_LEADERS` يليها موضعُ أمرٍ مقيس ──
    ("! { …; }: ما بعد ! موضعُ أمر",
     '! { :; }\nif true; then\nMARK\nfi\n', 1),
    ("time { …; }: ما بعد time موضعُ أمر",
     'time { :; }\nif true; then\nMARK\nfi\n', 1),
    ("while { …; }; do: ما بعد while موضعُ أمر",
     'while { false; }; do\nMARK\ndone\n', 1),
    ("until { …; }; do: ما بعد until موضعُ أمر",
     'until { true; }; do\nMARK\ndone\n', 1),
    ("elif { …; }; then: ما بعد elif موضعُ أمر",
     'if false; then :; elif { true; }; then\nMARK\nfi\n', 1),
    ("then { على السطر نفسِه",
     'if true; then {\nMARK\n}; fi\n', 2),
    ("do { على السطر نفسِه",
     'for i in 1; do {\nMARK\n}; done\n', 2),
    ("else { على السطر نفسِه",
     'if false; then :; else {\nMARK\n}; fi\n', 2),
]

bad = ran = 0
for label, text, want in CASES:
    ran += 1
    end, depths, neg = _sh._sh_block_depths(text)
    lines = text.split("\n")
    idx = [i for i, l in enumerate(lines) if "MARK" in l]
    got = depths[idx[0]] if idx else "؟"
    visible = bool(idx) and "MARK" in _sh._sh_blank(text).split("\n")[idx[0]]
    ok = end == 0 and neg is None and got == want and visible
    print(("  ✅ " if ok else "  ❌ ") + label
          + ("" if ok else f" — عمق {got} لا {want}، النهاية {end}، الهبوط {neg}، مرئيّ {visible}"))
    bad += not ok

TOTAL = len(CASES)
if ran != TOTAL or TOTAL < 13:
    print(f"  ❌ شُغِّلت {ran} حالةً من {TOTAL}")
    bad += 1
print(f"─── {ran - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
