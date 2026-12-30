/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — تشغيلُ الملفّ على الهاتف: ما يُشغَّل، وما يقال عنه (الطبقة 3) [PHN-01 · T365].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_run.test.mjs). والعمليّةُ في ‏mihrabRunner.ts، والزرُّ
 *  والناتجُ في ‏mihrabRunView.ts.
 *--------------------------------------------------------------------------------------------*/

/** ما يُشغَّل به ملفّ. */
export interface IRunCommand {
	/** الملفُّ نفسُه، ليُشغَّل ثانية. */
	readonly path: string;
	readonly executable: string;
	readonly args: readonly string[];
	readonly cwd: string;
	/** ما يقال إن لم يبدأ. */
	readonly missing: string;
}

const NO_START = 'تعذّر التشغيل.';

/** ما برنامجُه في التطبيق. وما ليس هنا، كملفّات ألف، يشغّله الزرُّ بأمر إضافته (‏mihrabRunView.ts). */
const RUNNERS: { readonly [extension: string]: string } = {
	js: 'node', mjs: 'node', cjs: 'node', ts: 'node', mts: 'node', cts: 'node',
	sh: 'bash',
	py: 'python',
};

/** لغةُ ملفٍّ لم يُحفظ بعد، وامتدادُها. */
const LANGUAGES: { readonly [languageId: string]: string } = { javascript: 'js', typescript: 'ts', shellscript: 'sh', python: 'py' };

const extensionOf = (path: string) => /[^/]\.([^./]+)$/.exec(path)?.[1].toLowerCase() ?? '';

/** أيُعرف كيف يُشغَّل هذا الملفّ؟ وما لم يُحفظ يُعرف بلغته. */
export function canRun(path: string, languageId: string | undefined, untitled: boolean): boolean {
	return Object.hasOwn(RUNNERS, untitled ? LANGUAGES[languageId ?? ''] ?? '' : extensionOf(path));
}

/**
 * أمرُ التشغيل بين ما تضعه الإضافاتُ أعلى المحرّر: أوّلُ مفعَّلٍ أيقونتُه تشغيل، فقد يسبقه «صحِّح». وإن كانت كلُّها معطَّلةً فلا شيء.
 * وإن لم تكن لأيٍّ منها هذه الأيقونةُ فأوّلُها وحدَه، لا ما بعده: قد يكون «أوقف». و«أوقف» وحدَه، كما تضعه بعضُ الإضافات حين تعمل، ليس تشغيلًا.
 */
export function runAction<T extends { readonly enabled: boolean }>(actions: readonly T[], iconOf: (action: T) => string | undefined): T | undefined {
	const named = actions.filter(action => ['play', 'run'].includes(iconOf(action) ?? ''));
	const action = named.length ? named.find(({ enabled }) => enabled) : actions[0];
	return action?.enabled && !iconOf(action)?.includes('stop') ? action : undefined;
}

/** أألغاه صاحبُه؟ مضيفُ الإضافات يلفّ خطأَ أمرها، فلا يبقى من الإلغاء إلّا رسالتُه، ولا تعرفه ‏isCancellationError. */
export const isCancelled = (error: unknown) => error instanceof Error && error.message === 'Canceled';

/** ‏`folder` مجلّدُ المشروع إن كان الملفُّ فيه. فالأمرُ ما يكتبه صاحبُه في الطرفيّة، والبرنامجُ يجد ملفّاتِه حيث يتوقّعها. */
export function commandFor(path: string, folder: string | undefined): IRunCommand | undefined {
	const extension = extensionOf(path);
	if (!Object.hasOwn(RUNNERS, extension)) {
		return undefined;
	}
	const cwd = folder && path.startsWith(folder.replace(/\/?$/, '/')) ? folder.replace(/(?<=.)\/$/, '') : path.slice(0, path.lastIndexOf('/')) || '/';
	const relative = path.slice(cwd === '/' ? 1 : cwd.length + 1);
	// ما بدأ بشرطةٍ يحسبه البرنامجُ خيارًا لا ملفًّا.
	return { path, executable: RUNNERS[extension], args: [relative.startsWith('-') ? `./${relative}` : relative], cwd, missing: NO_START };
}

/** الأمرُ كما يُكتب في الطرفيّة. */
export function commandLine({ executable, args }: IRunCommand): string {
	return [executable, ...args].map(part => /^[\p{L}\p{N}_./:@%+=-]+$/u.test(part) ? part : `'${part.replaceAll('\'', '\'\\\'\'')}'`).join(' ');
}

/** ‏lost: انقطع ولا نعرف كيف انتهى. */
export type RunState = 'running' | 'stopping' | 'ok' | 'failed' | 'stopped' | 'lost';

export const isRunning = (state: RunState) => state === 'running' || state === 'stopping';

/** رمزُ من أوقفه ‏Ctrl+C. */
const INTERRUPTED = 130;

/** كيف انتهى. ومن أوقفه صاحبُه لم يتوقّف بخطأ، أيًّا كان رمزُ خروجه، ولو أوقفه من لوحة المفاتيح. */
export function endOf(state: RunState, exitCode: number | undefined): RunState {
	return state === 'stopping' || exitCode === INTERRUPTED ? 'stopped' : exitCode === undefined ? 'lost' : exitCode === 0 ? 'ok' : 'failed';
}

export interface IRunResult {
	readonly name: string;
	readonly state: RunState;
	readonly exitCode?: number;
	readonly ms?: number;
	/** لم يطبع شيئًا. */
	readonly silent?: boolean;
	/** سطرُ الخطأ إن عُرف. */
	readonly line?: number;
	/** وملفُّه، وقد يكون غيرَ الذي شُغّل. */
	readonly file?: string;
}

export function duration(ms: number): string {
	return ms < 1000 ? `${Math.round(ms)} م.ث` : ms < 60000 ? `${(Math.floor(ms / 100) / 10).toFixed(1)} ث` : `${Math.floor(ms / 60000)} د ${Math.floor(ms / 1000) % 60} ث`;
}

const LABELS: { readonly [state in RunState]: string } = { running: 'يعمل', stopping: 'يتوقف…', ok: 'نجح', failed: 'توقف بخطأ', stopped: 'أوقفته', lost: 'انقطع' };

/** ⇒ الحالةُ وما بعدها، كما تُكتب في عنوان الناتج. */
export function statusText({ state, exitCode, ms, silent, line }: IRunResult): readonly [label: string, detail: string] {
	const time = ms === undefined ? '' : duration(ms);
	return [LABELS[state], state === 'ok' ? silent ? 'بلا ناتج' : time : state === 'failed' ? line === undefined ? `رمز ${exitCode}` : time : ''];
}

/** وكما ينطقها قارئُ الشاشة. */
export function spokenStatus({ name, state, exitCode, silent, line, file = name }: IRunResult): string {
	switch (state) {
		case 'running': return `${name} يعمل`;
		case 'stopping': return 'يتوقف';
		case 'ok': return silent ? 'نجح، ولم يطبع شيئًا' : 'نجح';
		case 'failed': return line === undefined ? `توقف بخطأ، رمز الخروج ${exitCode}` : `توقف بخطأ في السطر ${line}${file === name ? '' : ` من ${file}`}`;
		case 'stopped': return 'أوقفته';
		case 'lost': return 'انقطع البرنامج حين غاب محراب';
	}
}

/** وما ينطقه في شريطه المطويّ. ‏other: الملفُّ الظاهرُ غيرُ الذي شُغّل، فيُذكر اسمُه لئلّا تُظَنّ النتيجةُ له. */
export function stripLabel(result: IRunResult, other: boolean): string {
	return `${other && result.state !== 'running' ? `${result.name}، ` : ''}${spokenStatus(result)}. أظهر الناتج`;
}

/** ما كتبه البرنامجُ بلا ألوانٍ ولا أوامر للطرفيّة. */
export function plainOutput(data: string): string {
	// eslint-disable-next-line no-control-regex
	return data.replace(/\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[PX^_][^\x1b]*\x1b\\|[ -/]*[0-~])/g, '').replace(/\r\n/g, '\n').replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g, '');
}

/** آخرُ سطرٍ فيه شيء. والسطرُ الذي أُعيدت كتابتُه في مكانه (عدّادٌ مثلًا) آخرُ ما كُتب فيه. و‏`^C` تكتبها الطرفيّةُ لا البرنامج. */
export function lastLine(output: string): string {
	return output.split('\n').map(line => line.split('\r').map(part => part.replace(/\^C/g, '').trim()).filter(Boolean).at(-1) ?? '').filter(Boolean).at(-1) ?? '';
}

/** ما يُحفظ من الناتج: آخرُه، ففيه الخطأ. */
export const KEEP = 1 << 16;

export function keepOutput(before: string, more: string): string {
	const all = before + more;
	return all.length > KEEP * 2 ? all.slice(-KEEP) : all;
}

/** لا تُحسب لمسةٌ بعد أن تغيّر الزرُّ مباشرة. */
export const SETTLE = 500;

/**
 * زرٌّ يتبدّل معناه في موضعه: «شغّل» ثمّ «أوقف». لمستان متتاليتان لا توقفان ما شُغّل الآن، ولمسةُ «أوقف» التي سبقها انتهاءُ
 * البرنامج لا تشغّله ثانية.
 */
export class SettledTap {

	private meaning = '';
	private since = -Infinity;

	/** صار للزرّ هذا المعنى الآن. */
	means(meaning: string, now: number): void {
		if (meaning !== this.meaning) {
			this.since = this.meaning ? now : -Infinity;
			this.meaning = meaning;
		}
	}

	allowed(now: number): boolean {
		return now - this.since >= SETTLE;
	}
}

/** عنوانُ الناتج، وحصّتُه من المحرّر. */
export const RUN_TITLE_HEIGHT = 48, RUN_SHARE = 0.46;

/** عرضُ الناتج بجانب الشيفرة ممّا بقي لهما [T409]: لها 1.15 ضعفِه كما في النموذج، فأسطرُها أطول. */
export function outputWidth(available: number): number {
	return Math.round(available / 2.15);
}

/** ارتفاعُ الناتج من ارتفاع المحرّر قبل أن يُقتطع منه. وفي نصف شاشةٍ أعرضَ من ارتفاعه لا يتّسع نصفُه لشيءٍ فيُعطى كلَّه. */
export function outputHeight(editor: number, width: number, height: number): number {
	return width > height ? editor : Math.round(editor * RUN_SHARE);
}
