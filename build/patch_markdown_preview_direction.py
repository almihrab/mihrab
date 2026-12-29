#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""معاينةُ ماركداون: القوائمُ والجداولُ والاقتباسُ العربيّةُ من اليمين [T923] — المقترح م-١٠٧.

تضع المعاينةُ `dir="auto"` على كلِّ كتلة، فتأخذ الفقرةُ والعنوانُ اتّجاهَهما من أوّل حرفٍ فيهما. أمّا القائمةُ والجدولُ والاقتباسُ فنصُّها في
كتلٍ داخلها لها `dir` هي أيضًا، و`auto` يتخطّى ما له `dir`، فلا يجد حرفًا ويبقى من اليسار. فتقف نقطةُ القائمة العربيّة أو رقمُها في جهةٍ ونصُّها في
الأخرى، ويبدأ الجدولُ العربيُّ بآخر أعمدته.

والحلّ في موضعين:
- `src/markdownEngine.ts`: يُحسب اتّجاهُ القائمة والاقتباس من أكثر أسطرهما، واتّجاهُ الجدول من رأسه، ويُكتب صريحًا. وما داخلها من بنودٍ وصفوفٍ
  يرثه، فتبقى النقاطُ في جهةٍ واحدة.
- `media/markdown.css`: نصُّ البنود والخلايا في جهة البداية، ومن خالف اتّجاهَ قائمته رُتِّب نصُّه من أوّل حرفٍ فيه، وحدُّ الاقتباس في جهته. والشيفرةُ من اليسار
  أينما كانت، وإلّا ضاعت إزاحةُ أسطرها داخل قائمةٍ عربيّة أو حين يكون أوّلُها تعليقًا عربيًّا.
يشغّل الحسابَ `tests/apply/markdown_preview_direction.test.mjs`.

كلُّ مرساةٍ مرّةً واحدة وإلّا فشل البناء، ولا يُكتب ملفٌّ قبل أن تصحّ المراسي كلُّها. ومُرقَّعٌ سلفًا يُتخطّى، ويتبع نهاياتِ الملفّ [CRLF-01]، وكتابتُه ذرّيّة.
الاستعمال: python patch_markdown_preview_direction.py <جذر مصدر vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ENGINE = "extensions/markdown-language-features/src/markdownEngine.ts"
CSS = "extensions/markdown-language-features/media/markdown.css"
FILES = (ENGINE, CSS)

HELPERS = """/**
 * Blocks whose text sits in child blocks. `dir="auto"` skips children that have a `dir` of their own, so it finds no text here
 * and always resolves to left to right.
 */
const containerTokens = new Set(['bullet_list_open', 'ordered_list_open', 'blockquote_open', 'table_open']);

/** Blocks that follow the list or table they are part of, so that its markers and its columns stay on one side. */
const inheritingTokens = new Set(['list_item_open', 'thead_open', 'tbody_open', 'tr_open']);

function isContainerClose(token: MarkdownIt.Token): boolean {
	return token.nesting === -1 && containerTokens.has(token.type.replace(/_close$/, '_open'));
}

/** A line inside nested lists is asked about once for each list around it. */
const knownDirections = new WeakMap<MarkdownIt.Token, boolean | undefined>();

function isRightToLeft(inline: MarkdownIt.Token): boolean | undefined {
	if (!knownDirections.has(inline)) {
		knownDirections.set(inline, hasMostlyRightToLeftLetters(inline));
	}
	return knownDirections.get(inline);
}

/** Whether most letters of a piece of text are right to left. Code and the box of a task say nothing about its language. */
function hasMostlyRightToLeftLetters(inline: MarkdownIt.Token): boolean | undefined {
	const text = (inline.children ?? []).filter(child => child.type === 'text').map(child => child.content).join('').replace(/^\\s*\\[[ xX]\\]\\s/, '');
	const letters = text.match(/\\p{L}/gu)?.length ?? 0;
	const rtlLetters = text.match(/(?=\\p{L})[\\p{Script=Arabic}\\p{Script=Hebrew}\\p{Script=Syriac}\\p{Script=Thaana}\\p{Script=Nko}]/gu)?.length ?? 0;
	return letters ? rtlLetters * 2 > letters : undefined;
}

/** The direction of most lines of a list, an item or a quote, or of most headings of a table. */
function getContainerDirection(tokens: readonly MarkdownIt.Token[], start: number): 'rtl' | 'ltr' | 'auto' {
	const own = { rtl: 0, ltr: 0 }, nested = { rtl: 0, ltr: 0 };
	let depth = 0;
	for (let i = start + 1; i < tokens.length && tokens[i].level > tokens[start].level; i++) {
		if (containerTokens.has(tokens[i].type)) {
			depth++;
		} else if (isContainerClose(tokens[i])) {
			depth--;
		} else if (tokens[i].type === 'thead_close' && tokens[start].type === 'table_open') {
			break;
		} else if (tokens[i].type === 'inline') {
			const rtl = isRightToLeft(tokens[i]);
			if (rtl !== undefined) {
				(depth ? nested : own)[rtl ? 'rtl' : 'ltr']++;
			}
		}
	}
	const { rtl, ltr } = own.rtl || own.ltr ? own : nested;
	return rtl || ltr ? (rtl >= ltr ? 'rtl' : 'ltr') : 'auto';
}

"""

EDITS = {
    ENGINE: (
        ("/**\n * Adds begin line index to the output via the 'data-line' data attribute.\n */\n",
         HELPERS + "/**\n * Adds begin line index to the output via the 'data-line' data attribute.\n */\n"),
        ("		for (const token of state.tokens) {\n"
         "			if (token.map && token.type !== 'inline') {\n",
         "		const directions: string[] = [];\n"
         "		for (const [i, token] of state.tokens.entries()) {\n"
         "			if (containerTokens.has(token.type)) {\n"
         "				directions.push(getContainerDirection(state.tokens, i));\n"
         "			} else if (isContainerClose(token)) {\n"
         "				directions.pop();\n"
         "			} else if (token.type === 'list_item_open' && ![directions.at(-1), 'auto'].includes(getContainerDirection(state.tokens, i))) {\n"
         "				token.attrJoin('class', 'other-direction');\n"
         "			}\n"
         "			if (token.map && token.type !== 'inline') {\n"),
        ("				token.attrJoin('dir', 'auto');\n",
         "				if (!inheritingTokens.has(token.type)) {\n"
         "					token.attrJoin('dir', containerTokens.has(token.type) ? directions.at(-1)! : 'auto');\n"
         "				}\n"),
    ),
    CSS: (
        ("code {\n	font-family: var(--vscode-editor-font-family,",
         "/* A list or a table keeps one side, and text in the other direction inside it is still ordered by its own first letter. */\n"
         "li.other-direction,\n"
         "th,\n"
         "td {\n"
         "	unicode-bidi: plaintext;\n"
         "}\n"
         "\n"
         "[dir=\"ltr\"] > li,\n"
         "table[dir=\"ltr\"],\n"
         "blockquote[dir=\"ltr\"] {\n"
         "	text-align: left;\n"
         "}\n"
         "\n"
         "[dir=\"rtl\"] > li,\n"
         "table[dir=\"rtl\"] th,\n"
         "table[dir=\"rtl\"] td {\n"
         "	text-align: right;\n"
         "}\n"
         "\n"
         "table[dir=\"rtl\"] {\n"
         "	margin-left: auto;\n"
         "}\n"
         "\n"
         "pre,\n"
         "pre code {\n"
         "	direction: ltr;\n"
         "	text-align: left;\n"
         "}\n"
         "\n"
         "blockquote[dir=\"rtl\"] {\n"
         "	text-align: right;\n"
         "	padding: 0px 10px 0 16px;\n"
         "	border-left-width: 0;\n"
         "	border-right-width: 5px;\n"
         "	border-right-style: solid;\n"
         "}\n"
         "\n"
         "code {\n	font-family: var(--vscode-editor-font-family,"),
    ),
}
MARKS = {ENGINE: "function getContainerDirection(", CSS: 'blockquote[dir="rtl"]'}


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_markdown_preview_direction.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    out = {}
    for rel in FILES:
        path = os.path.join(sys.argv[1], *rel.split("/"))
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except OSError as e:
            print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
            return 1
        if MARKS[rel] in text:
            print(f"{rel}: مُرقَّع مسبقًا — تخطٍّ.")
            continue
        nl = "\r\n" if "\r\n" in text else "\n"
        for old, new in EDITS[rel]:
            old, new = old.replace("\n", nl), new.replace("\n", nl)
            if text.count(old) != 1:
                print(f"⚠️ المرساةُ في {text.count(old)} موضعٍ لا واحد في {path} — ربّما تغيّر المنبع:\n{old}", file=sys.stderr)
                return 1
            text = text.replace(old, new)
        out[path] = text

    for path, text in out.items():
        tmp = path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            os.replace(tmp, path)
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            print(f"⚠️ تعذّرت كتابةُ {path}: {e}", file=sys.stderr)
            return 1

    print("✅ معاينةُ ماركداون: القوائمُ والجداولُ والاقتباسُ في اتّجاه نصّها.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
