/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — مفاتيحُ الشيفرة والطرفيّة فوق لوحة الشاشة: ما هي، وماذا تفعل (الطبقة 3) [PHN-01 · T363، T396، T397، T1172].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_keys.test.mjs). ورسمُها ووصلُها في ‏mihrabKeyRow.ts.
 *--------------------------------------------------------------------------------------------*/

/** ارتفاعُ الصفّ وفيه خطُّه الأعلى ونقاطُ صفحاته، بوحدة CSS. */
export const KEY_ROW_HEIGHT = 57;

/** ما يغيّر المفتاحَ التالي وحدَه. وتجتمع: ‏ctrl ثمّ ‏shift ثمّ ‏p. */
export type Modifier = 'ctrl' | 'alt' | 'shift';
export type Modifiers = { readonly [name in Modifier]?: boolean };

export interface IPhoneKey {
	/** ما يُرسَم. */
	readonly label: string;
	/** ما ينطقه قارئُ الشاشة. */
	readonly name: string;
	/** نصٌّ يُكتب كأنّ اليدَ كتبته: يأتي القوسُ بزوجه، ويُحاط المحدَّد، كما في لوحة المفاتيح الموصولة. */
	readonly type?: string;
	/** أو مفتاحٌ يُضغط، باسمه في ملفّ الاختصارات: يفعل ما يفعله هناك في كلّ سياق (‏Tab يقبل الاقتراحَ وهو ظاهر). */
	readonly press?: string;
	/** يتكرّر ما دام مضغوطًا. */
	readonly repeat?: boolean;
	/** أو ‏move: الأسهمُ الأربعةُ في مفتاحٍ يُسحب أو تُلمس جهتُه. وما سواه يغيّر المفتاحَ التالي وحدَه. */
	readonly act?: 'move' | Modifier;
	/** ما يفعله سحبُه إلى أعلى، ويُرسَم صغيرًا فوقه. ولكلّ ما في السحب والضغط المطوّل مفتاحٌ ظاهرٌ في إحدى الصفحات. */
	readonly up?: IPhoneKey;
	/** وما يعرضه الضغطُ المطوّل. */
	readonly hold?: readonly IPhoneKey[];
}

type Gestures = Pick<IPhoneKey, 'up' | 'hold'>;

const type = (text: string, name: string, label = text, gestures?: Gestures): IPhoneKey => ({ label, name, type: text, ...gestures });
const press = (label: string, name: string, key: string, repeat = false, gestures?: Gestures): IPhoneKey => ({ label, name, press: key, repeat, ...gestures });

const MOVE: IPhoneKey = { label: '', name: 'الأسهم: المس لعرض كلّ سهمٍ في مفتاح، أو اسحب لتحريك المؤشّر', act: 'move' };
const modifier = (act: Modifier, name: string): IPhoneKey => ({ label: act, name: `${name}، مع المفتاح التالي وحدَه`, act });
const CTRL = modifier('ctrl', 'تحكّم، Ctrl'), ALT = modifier('alt', 'بديل، Alt'), SHIFT = modifier('shift', 'عالٍ، Shift');
const ESC = press('esc', 'إلغاء، Esc', 'escape');
const ARROWS = [press('←', 'يسار', 'left', true), press('↓', 'أسفل', 'down', true), press('↑', 'أعلى', 'up', true), press('→', 'يمين', 'right', true)];

/** لغاتٌ يُكتب فيها ‏`:` أكثرَ من ‏`;`. */
const COLON_LANGUAGES = new Set(['python', 'alif', 'yaml', 'json', 'jsonc', 'ruby', 'go', 'swift', 'kotlin']);

const SEMICOLON = type(';', 'فاصلة منقوطة'), COLON = type(':', 'نقطتان');
const OUTDENT = press('⇤', 'إزاحة عكسيّة', 'shift+tab'), COMMA = type(',', 'فاصلة لاتينيّة'), DOT = type('.', 'نقطة');
const BRACE = type('}', 'قوس معقوف يغلق'), PAREN = type(')', 'قوس يغلق'), SQUARE = type(']', 'قوس مربّع يغلق');
const SQUARES = type('[', 'قوسان مربّعان', '[ ]', { up: SQUARE }), DASH = type('-', 'ناقص'), HASH = type('#', 'شبّاك'), QUOTE = type('\'', 'علامة تنصيص مفردة'), BACKTICK = type('`', 'علامة اقتباس مائلة');
const LESS = type('<', 'أصغر من'), GREATER = type('>', 'أكبر من'), ARROW = type('=>', 'سهم الدالّة');
/** ما يبدأ بـ‏`=` أو ينتهي بها. والسهمُ خامسُها، فيقع فوق المفتاح في كلّ عرض (‏choicesLeft). */
const EQUALS = [type('==', 'يساوي؟'), type('===', 'يطابق؟'), type('!=', 'لا يساوي؟'), type('!==', 'لا يطابق؟'), ARROW, type('<=', 'أصغر أو يساوي'), type('>=', 'أكبر أو يساوي')];

/**
 * صفحاتُ مفاتيح الشيفرة، تُقلَّب بالسحب. ومن اليسار إلى اليمين في كلّ لغةِ لوحة، فلا يتبدّل موضعُ مفتاحٍ على اليد. وفيها كلُّ رمزٍ لا تعطيه
 * لوحةُ الهاتف إلّا بعد صفحةٍ أو صفحتين، والأكثرُ أقربُ. والأخيرةُ الأسهمُ مفردةً: لمن لا يسحب، ولقارئ الشاشة، ومعها شريطُ التحديد [T398].
 *
 * ‏`simple` حقلٌ من محرّرٍ مبسَّط (رسالةُ الإيداع): يكتب بغير الأوامر، فلا يؤخذ منه الحرفُ لـ‏Ctrl وأخويه، ولو عُرضت لكُتب الحرفُ فوق المحدَّد.
 * ومكانَها ما تكثر كتابتُه فيها.
 */
export function codePages(languageId: string | undefined, simple = false): readonly (readonly IPhoneKey[])[] {
	const colon = COLON_LANGUAGES.has(languageId ?? '');
	const first = [
		press('tab', 'إزاحة، Tab، أو قبول الاقتراح', 'tab', false, { up: OUTDENT }),
		ESC,
		...simple ? [DASH, COLON, HASH] : [CTRL, ALT, SHIFT],
		MOVE,
		type('{', 'قوسان معقوفان', '{ }', { up: BRACE, hold: [LESS, GREATER, BRACE] }),
	];
	return [first, ...[
		[
			type('(', 'قوسان', '( )', { up: PAREN, hold: [PAREN, SQUARES, SQUARE] }),
			SQUARES,
			type('"', 'علامتا تنصيص', '" "', { up: QUOTE, hold: [QUOTE, BACKTICK] }),
			QUOTE,
			{ ...(colon && !simple ? COLON : SEMICOLON), up: COMMA, hold: [COMMA, colon ? SEMICOLON : COLON, DOT] },
			type('=', 'يساوي', '=', { up: ARROW, hold: EQUALS }),
			BACKTICK,
			type('_', 'شرطة سفليّة'),
		],
		[colon && !simple ? SEMICOLON : COLON, COMMA, DOT, type('/', 'شرطة مائلة'), DASH, type('+', 'زائد'), type('*', 'ضرب'), type('\\', 'شرطة مائلة عكسيّة')],
		[LESS, GREATER, type('&', 'علامة و'), type('|', 'خطّ عموديّ'), type('!', 'تعجّب'), type('?', 'استفهام لاتينيّ'), type('%', 'نسبة مئويّة'), type('^', 'أُسّ')],
		[BRACE, PAREN, SQUARE, HASH, type('@', 'آت'), type('$', 'دولار'), type('~', 'مَدّة'), OUTDENT],
		EQUALS,
		ARROWS,
	].map(page => page.filter(key => !first.includes(key)))];
}

/**
 * وصفحاتُ الطرفيّة: ما في الأولى في موضعه من صفحة الشيفرة، ومكانَ ‏shift إيقافُ الأمر. والسحبُ عموديًّا على الأسهم يستعيد الأوامرَ السابقة:
 * تفعله الصدفةُ بالسهمين.
 */
export function terminalPages(): readonly (readonly IPhoneKey[])[] {
	return [
		[press('tab', 'إكمال الأمر، Tab', 'tab', false, { up: OUTDENT }), ESC, CTRL, ALT, type('\x03', 'أوقف الأمر', '^C'), MOVE, type('/', 'شرطة مائلة')],
		[DASH, type('|', 'خطّ عموديّ'), type('~', 'مَدّة'), DOT, type('_', 'شرطة سفليّة'), type('$', 'دولار'), type('"', 'علامة تنصيص'), QUOTE],
		[type('*', 'ضرب'), type('&', 'علامة و'), GREATER, LESS, type('=', 'يساوي'), COLON, SEMICOLON, type('\\', 'شرطة مائلة عكسيّة')],
		[BACKTICK, type('(', 'قوس يفتح'), PAREN, type('[', 'قوس مربّع يفتح'), SQUARE, type('{', 'قوس معقوف يفتح'), BRACE, type('!', 'تعجّب')],
		[type('?', 'استفهام لاتينيّ'), HASH, type('%', 'نسبة مئويّة'), type('@', 'آت'), type('+', 'زائد'), type('^', 'أُسّ'), COMMA, OUTDENT],
		ARROWS,
	];
}

/** حروفُ لوحة المفاتيح العربيّة، وما يقع في مواضعها من اللاتينيّة: من لوحتُه عربيّةٌ يضغط ‏Ctrl ثمّ «ؤ» فيوقف الأمر. */
const ARABIC = ['ضصثقفغعهخحج', 'qwertyuiop[', 'شسيبلاتنم', 'asdfghjkl', 'ئءؤرىة', 'zxcvnm'];

function latinOf(text: string): string {
	for (let i = 0; i < ARABIC.length; i += 2) {
		const at = text.length === 1 ? ARABIC[i].indexOf(text) : -1;
		if (at >= 0) {
			return ARABIC[i + 1][at];
		}
	}
	return text === 'لا' ? 'b' : text;
}

/** المفتاحُ ومعه ما ضُغط قبله، باسمه في ملفّ الاختصارات. */
export function withModifiers(key: string, { ctrl, alt, shift }: Modifiers): string {
	return `${ctrl ? 'ctrl+' : ''}${alt ? 'alt+' : ''}${shift && !key.startsWith('shift+') ? 'shift+' : ''}${key}`;
}

/** الاختصارُ الذي يساويه ‏Ctrl أو ‏Alt مع هذا الحرف في المحرّر، أو لا شيء. و‏Shift وحدَه ليس اختصارًا. */
export function chordOf(text: string, modifiers: Modifiers): string | undefined {
	const latin = latinOf(text).toLowerCase(), key = latin === ' ' ? 'space' : /^[a-z0-9[\]\\/;',.`=-]$/.test(latin) ? latin : undefined;
	return key && (modifiers.ctrl || modifiers.alt) ? withModifiers(key, modifiers) : undefined;
}

/** الحرفُ الكبيرُ من ‏Shift وحدَه، أو لا شيءَ إن لم يكن له كبير. */
export function capitalOf(text: string, { ctrl, alt, shift }: Modifiers): string | undefined {
	return shift && !ctrl && !alt && /^\p{Ll}$/u.test(text) ? text.toUpperCase() : undefined;
}

/** ما يصل البرنامجَ حين يُضغط ‏Ctrl مع هذا الحرف، أو لا شيءَ إن لم يكن له معه معنى. */
export function controlOf(text: string): string | undefined {
	const latin = latinOf(text);
	if (latin.length !== 1) {
		return undefined;
	}
	const code = latin.toUpperCase().charCodeAt(0);
	return code >= 64 && code < 96 ? String.fromCharCode(code - 64) : latin === ' ' ? '\0' : latin === '/' ? '\x1f' : undefined;
}

/** ما يصل البرنامجَ من هذا النصّ ومعه ما ضُغط قبله. و‏Alt مع حرفٍ يسبقه ‏Esc. وما لا معنى له يصل كما هو. */
export function terminalText(text: string, modifiers: Modifiers): string {
	const sent = modifiers.ctrl ? controlOf(text) ?? text : capitalOf(text, { shift: modifiers.shift }) ?? text, latin = latinOf(sent);
	return modifiers.alt && latin.length === 1 ? `\x1b${latin}` : sent;
}

const STROKES: { readonly [name: string]: readonly [key: string, keyCode: number] } = {
	tab: ['Tab', 9], escape: ['Escape', 27], left: ['ArrowLeft', 37], up: ['ArrowUp', 38], right: ['ArrowRight', 39], down: ['ArrowDown', 40],
};

/** المفتاحُ حدثًا كما تطلقه لوحةٌ موصولة: الطرفيّةُ تختار تتابعَه بحسب ما يطلبه البرنامجُ الجاري فيها. */
export function strokeOf(name: string, { ctrl = false, alt = false, shift = false }: Modifiers): { key: string; code: string; keyCode: number; ctrlKey: boolean; altKey: boolean; shiftKey: boolean; bubbles: true; cancelable: true } {
	const [key, keyCode] = STROKES[name.replace('shift+', '')];
	return { key, code: key, keyCode, ctrlKey: ctrl, altKey: alt, shiftKey: shift || name.startsWith('shift+'), bubbles: true, cancelable: true };
}

/** موضعُ مؤشّرٍ في سطر: عمودُه، ومكانُه على الشاشة. والسطرُ الملتفُّ صفوفٌ يفرّقها `y`. */
export interface ICaretStop {
	readonly column: number;
	readonly x: number;
	readonly y: number;
}

/** صفُّ المواضع كما تُرى من اليسار. وموضعان في مكانٍ واحد (حدُّ العربيّة واللاتينيّة) بترتيب النصّ، فلا يُتخطّى أحدُهما. */
function seen(stops: readonly ICaretStop[], y: number, rtl: boolean): ICaretStop[] {
	return stops.filter(stop => stop.y === y).sort((a, b) => a.x - b.x || (rtl ? b.column - a.column : a.column - b.column));
}

/**
 * أين يذهب السهمُ كما يراه من يضغطه [T368]: اليمينُ إلى يمين الشاشة، ولو كان السطرُ عربيًّا فيه شيفرة، أو شيفرةً فيها تعليقٌ عربيّ. والمنبعُ
 * يعكس السهمَ للسطر كلِّه، فيسير في الكلمة المخالفة إلى الجهة الأخرى.
 *
 * ⇒ عمودٌ في السطر نفسِه، أو `undefined` إن انتهى السطرُ من تلك الجهة. والمواضعُ كلُّها تُزار، ولا يعود إلى موضعٍ زاره.
 */
export function arrowTarget(stops: readonly ICaretStop[], column: number, right: boolean, rtl: boolean): number | undefined {
	const here = stops.find(stop => stop.column === column);
	if (!here) {
		return undefined;
	}
	const row = seen(stops, here.y, rtl), next = row[row.indexOf(here) + (right ? 1 : -1)];
	if (next) {
		return next.column;
	}
	const rows = [...new Set(stops.map(stop => stop.y))].sort((a, b) => a - b), y = rows[rows.indexOf(here.y) + (right === rtl ? -1 : 1)];
	return y === undefined ? undefined : entrance(stops, y, right, rtl);
}

function entrance(stops: readonly ICaretStop[], y: number, right: boolean, rtl: boolean): number {
	return seen(stops, y, rtl).at(right ? 0 : -1)!.column;
}

/** من خرج من سطرٍ من اليمين يدخل جارَه من اليسار، وبالعكس: من أوّله إن نزل، ومن آخر صفوفه إن صعد. */
export function arrowEntrance(stops: readonly ICaretStop[], right: boolean, rtl: boolean): number {
	const rows = stops.map(stop => stop.y);
	return entrance(stops, right === rtl ? Math.max(...rows) : Math.min(...rows), right, rtl);
}

const CLOSERS = ')]}', QUOTES = '"\'`';

/**
 * هل يخرج ‏Tab من القوس بدل أن يُزيح؟ حين يكون المؤشّرُ قبل القوس الذي كُتب مع زوجه: بلا هذا لا يُخرَج منه إلّا بسهم.
 *
 * ‏`before` و`after` ما قبل المؤشّر وما بعده في سطره. وفي أوّل السطر يُزيح دائمًا. وعلامةُ التنصيص تُغلق إن فتحتها أختُها قبله:
 * والمؤشّرُ قبل نصٍّ يبدأ لا يقفز إلى داخله.
 */
export function tabLeavesPair(before: string, after: string): boolean {
	const next = after.charAt(0);
	if (!next || !before.trim()) {
		return false;
	}
	return CLOSERS.includes(next) || (QUOTES.includes(next) && before.split(next).length % 2 === 0);
}

/** كم يُسحب الإصبعُ إلى أعلى ليؤخذ ما فوق المفتاح: أكثرُ من رجفة اللمسة، ودون ارتفاع المفتاح. */
export const SWIPE_UP = 18;

export function swipesUp(dx: number, dy: number): boolean {
	return dy <= -SWIPE_UP && -dy > Math.abs(dx);
}

/**
 * أين يبدأ معروضُ الضغط المطوّل: ورمزُ السحب فوق المفتاح نفسِه، فمن سحب ببطءٍ وجد ما وجده من أسرع. ولا يخرج من الشاشة.
 *
 * ‏`center` وسطُ المفتاح، و`index` موضعُ رمز السحب من `count`.
 */
export function choicesLeft(center: number, index: number, count: number, list: number, width: number): number {
	return Math.max(4, Math.min(center - (index + 0.5) * list / count, width - list - 4));
}

/** لغاتٌ أكثرُ ما يُكتب فيها كلامٌ لا شيفرة، ولا يميّز نحوُها أحدَهما من الآخر. والشيفرةُ المضمَّنةُ فيها (‏script في HTML) بلغتها. */
const PROSE_LANGUAGES = new Set(['plaintext', 'markdown', 'mdx', 'html', 'xml', 'xsl', 'vue', 'svelte', 'astro', 'handlebars', 'razor', 'jade', 'tex', 'latex', 'bibtex',
	'restructuredtext', 'git-commit', 'git-rebase', 'scminput', 'search-result', 'log', 'csv']);

/**
 * أرقامُ اللوحة العربيّة كما تُكتب في الشيفرة، أو لا شيءَ إن لم تكن أرقامًا أو كان موضعُها كلامًا.
 *
 * ‏`before` ما قبلها في سطرها. و`plain`: ليست في نصٍّ ولا تعليق. وفي ‏JSX كلامٌ بلا علامة: يُعرف بأنّه بعد كلمةٍ عربيّةٍ أو بعد
 * ‏`>` ملاصقةٍ أو ‏`}`.
 */
export function codeDigits(text: string, languageId: string, plain: boolean, before: string): string | undefined {
	if (!plain || !/^[٠-٩۰-۹]+$/.test(text) || PROSE_LANGUAGES.has(languageId)) {
		return undefined;
	}
	if (languageId.endsWith('react') && /(?:[\u0621-\u064a]\s*|[>}])$/.test(before)) {
		return undefined;
	}
	return text.replace(/./g, digit => String(digit.charCodeAt(0) & 15));
}

/** وسطُ مفتاح الأسهم: لمستُه لا جهةَ لها. */
const PAD_CENTER = 7;

/** السهمُ الذي في جهة اللمسة من وسط المفتاح، أو لا شيءَ في وسطه. */
export function padArrow(x: number, y: number, width: number, height: number): string | undefined {
	return Math.hypot(x, y) < PAD_CENTER ? undefined : Math.abs(x) / width >= Math.abs(y) / height ? x < 0 ? 'left' : 'right' : y < 0 ? 'up' : 'down';
}

/** كم يُسحب الإصبعُ لحركةٍ واحدة: حرفٌ أفقيًّا، وسطرٌ عموديًّا. */
export const MOVE_X = 12, MOVE_Y = 24;

/** سحبٌ يصير حركات. كلُّ محورٍ يحفظ ما بقي منه، فلا يضيع بطيءُ السحب. */
export class MovePad {

	private x = 0;
	private y = 0;
	/** تحرّك المؤشّرُ به ولو مرّة؟ إن لم يتحرّك فهي لمسة. */
	moved = false;

	/** ⇒ المفاتيحُ التي يساويها هذا السحب، بترتيبها. */
	drag(dx: number, dy: number): string[] {
		this.x += dx;
		this.y += dy;
		const steps: string[] = [];
		const take = (value: number, step: number, back: string, forward: string): number => {
			const count = Math.trunc(value / step);
			for (let i = 0; i < Math.abs(count); i++) {
				steps.push(count < 0 ? back : forward);
			}
			return value - count * step;
		};
		// المحورُ الأغلبُ وحدَه: السحبُ أفقيًّا يميل قليلًا، ولو حُسب ميلُه لقفز المؤشّرُ سطرًا.
		if (Math.abs(this.x) / MOVE_X >= Math.abs(this.y) / MOVE_Y) {
			this.x = take(this.x, MOVE_X, 'left', 'right');
			if (steps.length) {
				this.y = 0;
			}
		} else {
			this.y = take(this.y, MOVE_Y, 'up', 'down');
			if (steps.length) {
				this.x = 0;
			}
		}
		this.moved ||= steps.length > 0;
		return steps;
	}
}
