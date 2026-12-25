/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — مفاتيحُ الشيفرة والطرفيّة فوق لوحة الشاشة: ما هي، وماذا تفعل (الطبقة 3) [PHN-01 · T363، T396].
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
}

const type = (text: string, name: string, label = text): IPhoneKey => ({ label, name, type: text });
const press = (label: string, name: string, key: string, repeat = false): IPhoneKey => ({ label, name, press: key, repeat });

const MOVE: IPhoneKey = { label: '', name: 'اسحب لتحريك المؤشّر، والمس لإظهار الأسهم', act: 'move' };
const MORE: IPhoneKey = { label: '', name: 'مفاتيح أكثر', act: 'more' };
const ARROWS = [press('←', 'يسار', 'left', true), press('↓', 'أسفل', 'down', true), press('↑', 'أعلى', 'up', true), press('→', 'يمين', 'right', true)];

/** لغاتٌ يُكتب فيها ‏`:` أكثرَ من ‏`;`. */
const COLON_LANGUAGES = new Set(['python', 'alif', 'yaml', 'json', 'jsonc', 'ruby', 'go', 'swift', 'kotlin']);

const SEMICOLON = type(';', 'فاصلة منقوطة'), COLON = type(':', 'نقطتان');

/** الصفُّ الظاهرُ دائمًا: ثمانيةٌ تملأ عرضَ الهاتف. ومن اليسار إلى اليمين في كلّ لغةِ لوحة، فلا يتبدّل موضعُ مفتاحٍ على اليد. */
export function firstRow(languageId: string | undefined): readonly IPhoneKey[] {
	return [
		press('Tab', 'إزاحة، أو قبول الاقتراح', 'tab'),
		type('{', 'قوسان معقوفان', '{ }'),
		type('(', 'قوسان', '( )'),
		type('"', 'علامتا تنصيص', '" "'),
		COLON_LANGUAGES.has(languageId ?? '') ? COLON : SEMICOLON,
		type('=', 'يساوي'),
		MOVE,
		MORE,
	];
}

/** الصفُّ الثاني: يُسحب أفقيًّا، ففيه كلُّ رمزٍ لا تعطيه لوحةُ الهاتف إلّا بعد صفحةٍ أو صفحتين. */
export function secondRow(languageId: string | undefined): readonly IPhoneKey[] {
	return [
		press('Esc', 'إلغاء، Esc', 'escape'),
		type('[', 'قوسان مربّعان', '[ ]'),
		type('_', 'شرطة سفليّة'),
		COLON_LANGUAGES.has(languageId ?? '') ? SEMICOLON : COLON,
		...ARROWS,
		type(',', 'فاصلة لاتينيّة'),
		type('.', 'نقطة'),
		type('\'', 'علامة تنصيص مفردة'),
		type('`', 'علامة اقتباس مائلة'),
		type('<', 'أصغر من'),
		type('>', 'أكبر من'),
		type('/', 'شرطة مائلة'),
		type('\\', 'شرطة مائلة عكسيّة'),
		type('|', 'خطّ عموديّ'),
		type('&', 'علامة و'),
		type('!', 'تعجّب'),
		type('?', 'استفهام لاتينيّ'),
		type('+', 'زائد'),
		type('-', 'ناقص'),
		type('*', 'ضرب'),
		type('%', 'نسبة مئويّة'),
		type('#', 'شبّاك'),
		type('@', 'آت'),
		type('$', 'دولار'),
		type('^', 'أُسّ'),
		type('~', 'مَدّة'),
	];
}

/** صفُّ الطرفيّة. والسحبُ عموديًّا على مفتاح التحريك يستعيد الأوامرَ السابقة: تفعله الصدفةُ بالسهمين. */
export function terminalFirstRow(): readonly IPhoneKey[] {
	return [
		{ label: 'Ctrl', name: 'تحكّم، مع المفتاح التالي وحدَه', act: 'ctrl' },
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

/** ما يصل البرنامجَ حين يُضغط ‏Ctrl مع هذا الحرف، أو لا شيءَ إن لم يكن له معه معنى. */
export function controlOf(text: string): string | undefined {
	let latin = text === 'لا' ? 'b' : text;
	for (let i = 0; i < ARABIC.length; i += 2) {
		const at = text.length === 1 ? ARABIC[i].indexOf(text) : -1;
		latin = at < 0 ? latin : ARABIC[i + 1][at];
	}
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
