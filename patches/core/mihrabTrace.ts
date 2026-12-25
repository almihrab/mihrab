/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — الخطأُ من ناتج البرنامج: رسالتُه، وملفُّه وسطرُه من المشروع (الطبقة 3) [PHN-01 · T403].
 *
 *  منطقٌ خالصٌ بلا استيراد، يُقاس على أثرٍ حقيقيٍّ من Node وPython (‏tests/apply/phone_trace.test.mjs). وسطرٌ خاطئٌ أسوأُ من لا سطر:
 *  ما لا يُعرف يقينًا لا يُقال. والبطاقةُ في ‏mihrabRunView.ts.
 *--------------------------------------------------------------------------------------------*/

export interface IRunError {
	readonly message: string;
	/** من ملفّات المشروع، لا من مكتبة. */
	readonly path?: string;
	readonly line?: number;
	readonly column?: number;
}

type Place = Omit<IRunError, 'message'>;

export const fileName = (error: IRunError | undefined) => error?.path?.replace(/^.*\//, '');

/** ‏`cwd` مجلّدُ المشروع. والناتجُ بلا ألوان، وأسطرُه كما كُتبت لا كما تلفّها الشاشة. */
export function errorIn(output: string, cwd: string): IRunError | undefined {
	const root = cwd.replace(/\/?$/, '/');
	if (root.startsWith('/data/user/0/')) { // مجلّدٌ واحدٌ باسمين في أندرويد: يُفتح بهذا، والنواةُ تقول للبرنامج /data/data
		output = output.replaceAll('/data/data/', '/data/user/0/');
	}
	const own = (place: Place | undefined) => place?.path?.startsWith(root) && !place.path.slice(root.length).split('/').includes('node_modules') ? place : undefined;
	const error = nodeError(output, own) ?? pythonError(output, root, own);
	return error && { ...error, message: error.message.replaceAll(root, '').trim() };
}

function placeOf(path: string, line: string, column?: string): Place {
	if (path.startsWith('file://')) {
		try {
			path = decodeURIComponent(path.slice('file://'.length));
		} catch {
			// رابطٌ مبتور: لا ملفَّ بهذا الاسم
		}
	}
	return { path, line: Number(line), column: column === undefined ? undefined : Number(column) };
}

/**
 * ما يكتبه Node حين يسقط: موضعٌ وسطرُه وعلامةُ ‏`^`، ثمّ الرسالةُ وأثرُها، ثمّ نسختُه. والموضعُ في الرأس قد يكون من Node نفسِه
 * أو من نصٍّ يُقرأ (‏`JSON.parse`)، فالأثرُ أولى، إلّا خطأَ الصياغة: أثرُه من استورد الملفَّ لا من أخطأ.
 */
function nodeError(output: string, own: (place: Place) => Place | undefined): IRunError | undefined {
	const end = output.search(/\n\nNode\.js v\d+\.\d+\.\d+\S*\s*$/);
	const head = end < 0 ? undefined : [...output.slice(0, end).matchAll(/^(.+):(\d+)\n(?:.*\n){1,3}?([ \t]*)\^+[ \t]*\n\n?(?=\S)/gm)].at(-1);
	if (!head) {
		return undefined;
	}
	const [said, ...rest] = output.slice(head.index + head[0].length, end).split('\n');
	const first = /^\[([\w$.]*Error\b.*?)\](?: \{.*)?$/.exec(said)?.[1] ?? said; // خطأٌ بلا أثرٍ يُكتب بين قوسين
	const syntax = first.startsWith('SyntaxError') && !rest.some(line => line.startsWith('    at JSON.parse '));
	// ما أزيح أكثرَ من أربعةٍ أثرُ سببٍ أقدم. وبعد `async` قد لا يكون اسمٌ ولا قوس، وآخرُها يتبعه ` {` إن كان للخطأ خصائص. وما في eval ليس ملفًّا.
	const frames = rest.map(line => /^ {4}at (?:.*\(|async )?((?:file:\/\/)?\/[^()]*(?:\([^()]*\)[^()]*)*):(\d+):(\d+)\)?(?: \{)?$/.exec(line)).filter(frame => !!frame).map(([, ...at]) => own(placeOf(at[0], at[1], at[2])));
	const header = own(placeOf(head[1], head[2], syntax ? String(head[3].length + 1) : undefined)), frame = frames.find(at => !!at);
	const [, missing, importer] = /^(.*) imported from (\/.+)$/.exec(first) ?? [];
	let message = (missing ?? first).replace(/^(?:[\w$.]*Error|[\p{L}\w$.]+(?= \[))(?: \[\w+\])*: (?=.)/u, '');
	message = /rejected with the reason "(.*)"\.$/.exec(message)?.[1] ?? message; // وقبله فقرةٌ من Node لا تخصّ البرنامج
	if (message.endsWith(':')) {
		message = `${message} ${rest.find(line => line.trim())?.trim() ?? ''}`; // «يُنتظر أن يتساويا:» ثمّ القيمتان
	} else if (message === 'fetch failed') { // والسببُ في ما تحته
		const cause = /^ {2}\[cause\]: (?:[\w$.]*Error: )?(.*\S)/m.exec(rest.join('\n'))?.[1];
		message = cause ? `${message}: ${cause}` : message;
	}
	return { message, ...(syntax && header) || frame || header || (importer ? own({ path: importer }) : undefined) };
}

/** وما يكتبه Python: الملفّاتُ من أبعدها، وآخرُها موضعُ الخطأ، ثمّ نوعُه ورسالتُه. والنوعُ يبقى: ‏`KeyError: 'name'` بلا نوعه لا يُفهم. */
function pythonError(output: string, root: string, own: (place: Place) => Place | undefined): IRunError | undefined {
	const start = Math.max(output.lastIndexOf('Traceback (most recent call last):\n'), /^ {2}File ".+", line \d+\n(?:.*\n)+?\w*(?:Syntax|Indentation|Tab)Error: /m.exec(output)?.index ?? -1);
	const lines = start < 0 ? [] : output.slice(start).split('\n'), last = lines.findLastIndex(line => /^ {2}File "/.test(line));
	const message = last < 0 ? undefined : lines.slice(last + 1).find(line => /^[\p{L}_][\p{L}\w.]*(?:: |$)/u.test(line));
	if (!message) {
		return undefined;
	}
	const frames = lines.map(line => /^ {2}File "(.+)", line (\d+)/.exec(line)).filter(frame => !!frame).map(([, path, line]) => own(placeOf(path.startsWith('/') ? path : root + path, line)));
	return { message: message.replace(/^(?:[\p{L}\w]+\.)+(?=[\p{L}\w]+(?:: |$))/u, ''), ...frames.findLast(at => !!at) };
}
