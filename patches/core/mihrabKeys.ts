/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — مفاتيحُ الشيفرة والطرفيّة فوق لوحة الشاشة: ما هي، وماذا تفعل (الطبقة 3) [PHN-01 · T363، T396، T397].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_keys.test.mjs). ورسمُها ووصلُها في ‏mihrabKeyRow.ts.
 *--------------------------------------------------------------------------------------------*/

/** ارتفاعُ الصفّ وفيه خطُّه الأعلى، بوحدة CSS. */
export const KEY_ROW_HEIGHT = 51;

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
	/** أو ‏move: يُسحب فيتحرّك المؤشّر، وmore: يُظهر الصفَّ الثاني ويُخفيه، وctrl: يغيّر المفتاحَ التالي وحدَه. */
	readonly act?: 'move' | 'more' | 'ctrl';
	/** ما يفعله سحبُه إلى أعلى، ويُرسَم صغيرًا فوقه. ولكلّ ما في السحب والضغط المطوّل مفتاحٌ ظاهرٌ في أحد الصفّين. */
	readonly up?: IPhoneKey;
	/** وما يعرضه الضغطُ المطوّل. */
	readonly hold?: readonly IPhoneKey[];
}

type Gestures = Pick<IPhoneKey, 'up' | 'hold'>;

const type = (text: string, name: string, label = text, gestures?: Gestures): IPhoneKey => ({ label, name, type: text, ...gestures });
const press = (label: string, name: string, key: string, repeat = false, gestures?: Gestures): IPhoneKey => ({ label, name, press: key, repeat, ...gestures });

const MOVE: IPhoneKey = { label: '', name: 'اسحب لتحريك المؤشّر، والمس لإظهار الأسهم', act: 'move' };
const MORE: IPhoneKey = { label: '', name: 'مفاتيح أكثر', act: 'more' };
const CTRL: IPhoneKey = { label: 'Ctrl', name: 'تحكّم، مع المفتاح التالي وحدَه', act: 'ctrl' };
const ARROWS = [press('←', 'يسار', 'left', true), press('↓', 'أسفل', 'down', true), press('↑', 'أعلى', 'up', true), press('→', 'يمين', 'right', true)];

/** لغاتٌ يُكتب فيها ‏`:` أكثرَ من ‏`;`. */
const COLON_LANGUAGES = new Set(['python', 'alif', 'yaml', 'json', 'jsonc', 'ruby', 'go', 'swift', 'kotlin']);

const SEMICOLON = type(';', 'فاصلة منقوطة'), COLON = type(':', 'نقطتان');
const OUTDENT = press('⇤', 'إزاحة عكسيّة', 'shift+tab'), COMMA = type(',', 'فاصلة لاتينيّة'), DOT = type('.', 'نقطة');
const BRACE = type('}', 'قوس معقوف يغلق'), PAREN = type(')', 'قوس يغلق'), SQUARE = type(']', 'قوس مربّع يغلق');
const SQUARES = type('[', 'قوسان مربّعان', '[ ]'), QUOTE = type('\'', 'علامة تنصيص مفردة'), BACKTICK = type('`', 'علامة اقتباس مائلة');
const LESS = type('<', 'أصغر من'), GREATER = type('>', 'أكبر من'), ARROW = type('=>', 'سهم الدالّة');
/** ما يبدأ بـ‏`=` أو ينتهي بها. والسهمُ خامسُها، فيقع فوق المفتاح في كلّ عرض (‏choicesLeft). */
const EQUALS = [type('==', 'يساوي؟'), type('===', 'يطابق؟'), type('!=', 'لا يساوي؟'), type('!==', 'لا يطابق؟'), ARROW, type('<=', 'أصغر أو يساوي'), type('>=', 'أكبر أو يساوي')];

/** الصفُّ الظاهرُ دائمًا: ثمانيةٌ تملأ عرضَ الهاتف. ومن اليسار إلى اليمين في كلّ لغةِ لوحة، فلا يتبدّل موضعُ مفتاحٍ على اليد. */
export function firstRow(languageId: string | undefined): readonly IPhoneKey[] {
	const colon = COLON_LANGUAGES.has(languageId ?? '');
	return [
		press('Tab', 'إزاحة، أو قبول الاقتراح', 'tab', false, { up: OUTDENT }),
		type('{', 'قوسان معقوفان', '{ }', { up: BRACE, hold: [BRACE, LESS, GREATER] }),
		type('(', 'قوسان', '( )', { up: PAREN, hold: [PAREN, SQUARES, SQUARE] }),
		type('"', 'علامتا تنصيص', '" "', { up: QUOTE, hold: [QUOTE, BACKTICK] }),
		{ ...(colon ? COLON : SEMICOLON), up: COMMA, hold: [COMMA, colon ? SEMICOLON : COLON, DOT] },
		type('=', 'يساوي', '=', { up: ARROW, hold: EQUALS }),
		MOVE,
		MORE,
	];
}

/**
 * الصفُّ الثاني: يُسحب أفقيًّا، ففيه كلُّ رمزٍ لا تعطيه لوحةُ الهاتف إلّا بعد صفحةٍ أو صفحتين.
 *
 * ‏`simple` حقلٌ من محرّرٍ مبسَّط (رسالةُ الإيداع): يكتب بغير الأوامر، فلا يؤخذ منه الحرفُ لـ‏Ctrl، ولو عُرض لكُتب الحرفُ فوق المحدَّد.
 */
export function secondRow(languageId: string | undefined, simple = false): readonly IPhoneKey[] {
	return [
		press('Esc', 'إلغاء، Esc', 'escape'),
		...simple ? [] : [CTRL],
		SQUARES,
		COLON_LANGUAGES.has(languageId ?? '') ? SEMICOLON : COLON,
		...ARROWS,
		type('_', 'شرطة سفليّة'),
		type('/', 'شرطة مائلة'),
		type('-', 'ناقص'),
		type('+', 'زائد'),
		type('*', 'ضرب'),
		type('&', 'علامة و'),
		type('|', 'خطّ عموديّ'),
		type('!', 'تعجّب'),
		type('?', 'استفهام لاتينيّ'),
		type('\\', 'شرطة مائلة عكسيّة'),
		type('#', 'شبّاك'),
		type('@', 'آت'),
		type('$', 'دولار'),
		type('%', 'نسبة مئويّة'),
		type('^', 'أُسّ'),
		type('~', 'مَدّة'),
		// وما يلي له بابٌ آخر: السحبُ أو الضغطُ المطوّل في الصفّ الأوّل.
		OUTDENT,
		BRACE,
		PAREN,
		SQUARE,
		COMMA,
		DOT,
		QUOTE,
		BACKTICK,
		LESS,
		GREATER,
		...EQUALS,
	];
}

/** صفُّ الطرفيّة. والسحبُ عموديًّا على مفتاح التحريك يستعيد الأوامرَ السابقة: تفعله الصدفةُ بالسهمين. */
export function terminalFirstRow(): readonly IPhoneKey[] {
	return [
		CTRL,
		press('Tab', 'إكمال الأمر', 'tab'),
		type('\x03', 'أوقف الأمر', '^C'),
		type('/', 'شرطة مائلة'),
		type('-', 'ناقص'),
		type('|', 'خطّ عموديّ'),
		MOVE,
		MORE,
	];
}

export function terminalSecondRow(): readonly IPhoneKey[] {
	return [
		press('Esc', 'إلغاء، Esc', 'escape'),
		type('~', 'مَدّة'),
		type('$', 'دولار'),
		type('"', 'علامة تنصيص'),
		...ARROWS,
		type('.', 'نقطة'),
		type('_', 'شرطة سفليّة'),
		type('*', 'ضرب'),
		type('&', 'علامة و'),
		type('>', 'أكبر من'),
		type('<', 'أصغر من'),
		type('=', 'يساوي'),
		type(':', 'نقطتان'),
		type(';', 'فاصلة منقوطة'),
		type('\'', 'علامة تنصيص مفردة'),
		type('`', 'علامة اقتباس مائلة'),
		type('\\', 'شرطة مائلة عكسيّة'),
		type('(', 'قوس يفتح'),
		type(')', 'قوس يغلق'),
		type('[', 'قوس مربّع يفتح'),
		type(']', 'قوس مربّع يغلق'),
		type('{', 'قوس معقوف يفتح'),
		type('}', 'قوس معقوف يغلق'),
		type('!', 'تعجّب'),
		type('?', 'استفهام لاتينيّ'),
		type('#', 'شبّاك'),
		type('%', 'نسبة مئويّة'),
		type('@', 'آت'),
		type('+', 'زائد'),
		type('^', 'أُسّ'),
		type(',', 'فاصلة لاتينيّة'),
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

/** الاختصارُ الذي يساويه ‏Ctrl مع هذا الحرف في المحرّر، باسمه في ملفّ الاختصارات، أو لا شيء. */
export function chordOf(text: string): string | undefined {
	const latin = latinOf(text).toLowerCase();
	return latin === ' ' ? 'ctrl+space' : /^[a-z0-9[\]\\/;',.`=-]$/.test(latin) ? `ctrl+${latin}` : undefined;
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

const STROKES: { readonly [name: string]: readonly [key: string, keyCode: number] } = {
	tab: ['Tab', 9], escape: ['Escape', 27], left: ['ArrowLeft', 37], up: ['ArrowUp', 38], right: ['ArrowRight', 39], down: ['ArrowDown', 40],
};

/** المفتاحُ حدثًا كما تطلقه لوحةٌ موصولة: الطرفيّةُ تختار تتابعَه بحسب ما يطلبه البرنامجُ الجاري فيها. */
export function strokeOf(name: string, ctrlKey: boolean): { key: string; code: string; keyCode: number; ctrlKey: boolean; bubbles: true; cancelable: true } {
	const [key, keyCode] = STROKES[name];
	return { key, code: key, keyCode, ctrlKey, bubbles: true, cancelable: true };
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
