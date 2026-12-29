/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — شاشةُ البداية على الهاتف: متى تظهر، وبأيّ شيءٍ يُبدأ، واسمُ المشروع الجديد (الطبقة 3) [PHN-01 · T404].
 *
 *  بلا استيرادٍ من المنبع، فيختبره ‏tests/apply/phone_start.test.mjs بـnode وحدَه. والشاشةُ نفسُها في ‏mihrabPhoneStart.ts.
 *--------------------------------------------------------------------------------------------*/

export type StartFolder = 'none' | 'projects' | 'empty' | 'other';

export interface IStartState {
	readonly phone: boolean;
	/** الشريطُ الجانبيّ ظاهر، فالشاشةُ له: لا يقرأ قارئُ الشاشة ما تحته. */
	readonly sidebar: boolean;
	/** خلف الصفحة خادمٌ ولم يتّصل التطبيق: إمّا لم يصل بعد، وإمّا متصفّحٌ ملفّاتُه على خادم، فلا يصحّ له وعدٌ من الوعدين. */
	readonly server: boolean;
	/** ملفٌّ أو صفحةٌ مفتوحةٌ في المحرّر. */
	readonly editors: boolean;
	/** المفتوح: لا مجلّد، أو مجلّدُ المشاريع كلِّها (يفتحه التطبيقُ أوّلَ مرّة)، أو مشروعٌ لا شيءَ فيه، أو مشروع. */
	readonly folder: StartFolder;
}

/** حين لا ملفَّ ولا مشروعَ مفتوحًا. ومن فتح مشروعَه بدأ، إلّا أن يكون فارغًا [T975]. */
export function startShown({ phone, sidebar, server, editors, folder }: IStartState): boolean {
	return phone && !sidebar && !server && !editors && folder !== 'other';
}

/** جذرُ المشروعات في التطبيق (‏ServerService.java: projects)، تحت بيت المستخدم. */
export const PROJECTS_FOLDER = 'projects';

/** أهذا المجلّدُ جذرُها؟ فاسمُه لا يُعرض: لم يسمّه صاحبُه، ولا يعرفه. */
export function isProjectsRoot(app: boolean, path: string): boolean {
	return app && path.endsWith(`/files/home/${PROJECTS_FOLDER}`);
}

export type StartId = 'firstFile' | 'newProject' | 'clone' | 'openFolder' | 'newFile' | 'openFile';

export interface IStartRow {
	readonly id: StartId;
	readonly label: string;
	readonly hint: string;
	/** أيقونةُ codicon. */
	readonly icon: string;
}

const NEW_PROJECT: IStartRow = { id: 'newProject', label: 'مشروع جديد', hint: 'مجلد فارغ باسم تختاره', icon: 'add' };
/** مشروعٌ فارغ [T975]: المستكشفُ فيه أيقوناتٌ بلا كلمة، فلا يعرف المبتدئُ ما بعد «مشروع جديد». */
export const FIRST_FILE: IStartRow = { id: 'firstFile', label: 'ملف جديد', hint: 'مثل main.py', icon: 'new-file' };
export const EMPTY_TITLE = 'مشروعك جاهز';
export const EMPTY_PROMISE = 'أنشئ أول ملف فيه، واكتب لاحقته ليعرف محراب لغته.';

const CLONE: IStartRow = { id: 'clone', label: 'استنساخ مستودع', hint: 'من رابط Git', icon: 'repo-clone' };
const APP_FOLDER: IStartRow = { id: 'openFolder', label: 'فتح مجلد', hint: 'من ملفات التطبيق', icon: 'folder-opened' };
const WEB_FOLDER: IStartRow = { id: 'openFolder', label: 'فتح مجلد', hint: 'مجلد من ملفات هاتفك', icon: 'folder-opened' };
const NEW_FILE: IStartRow = { id: 'newFile', label: 'ملف جديد', hint: 'اكتب الآن، واحفظه متى شئت', icon: 'new-file' };
const OPEN_FILE: IStartRow = { id: 'openFile', label: 'فتح ملف', hint: 'ملف واحد من هاتفك', icon: 'go-to-file' };

/**
 * البدايات، وأوّلُها أبرزُها. لا يُعرض ما لا يعمل: المتصفّحُ بلا خادمٍ لا يُنشئ مجلّدًا ولا يستنسخ، و‏`folders` هل يختار مجلّدًا
 * (لا في سفاري وفايرفوكس). و‏`git` في التطبيق هل هو حاضر.
 */
export function startRows({ app, folders, git }: { readonly app: boolean; readonly folders: boolean; readonly git: boolean }): readonly IStartRow[] {
	return app ? [NEW_PROJECT, ...(git ? [CLONE] : []), APP_FOLDER] : [...(folders ? [WEB_FOLDER] : []), NEW_FILE, OPEN_FILE];
}

export const TITLE = 'ماذا تبرمج اليوم؟';

/** الوعدُ تحت العنوان، وما يلزم أن يُعرف قبل البدء: في التطبيق الحذفُ يمحو المشاريع، وفي المتصفّح ما لا يعمل. */
export function startPromise(app: boolean): string {
	return app ? 'كل شيء يعمل على هاتفك، ولا يحتاج إلى الشبكة.' : 'ملفاتك تبقى على هاتفك ولا ترفع إلى خادم.';
}

export const WARNING = 'حذف التطبيق يمحو مشاريعك. صدّر المشروع لتحفظه.';
export const LIMITS = 'ما الذي لا يعمل هنا؟';

/** كم مشروعًا يُعرض. وبقيّتُها خلف «كل المشاريع». */
export const PROJECTS_SHOWN = 3;

/** المشاريع: ما فُتح أخيرًا أوّلًا، ثمّ ما لم يُفتح بعد. وما حُذف منها لا يُعرض وإن بقي في سجلّ المفتوح. */
export function latestProjects(existing: readonly string[], recent: readonly string[]): readonly string[] {
	const opened = [...new Set(recent)].filter(name => existing.includes(name));
	return [...opened, ...existing.filter(name => !opened.includes(name))].filter(name => !name.startsWith('.'));
}

/** أطولُ اسمٍ في نظام الملفّات، بالبايت: الحرفُ العربيُّ اثنان. */
const NAME_BYTES = 255;

export const NAME_TAKEN = 'عندك مشروع بهذا الاسم.';

/** ما يمنع هذا الاسم، أو ‏undefined. و‏dotted: يجوز أن يبدأ بنقطة، إلّا «.» و«..». */
export function projectNameProblem(value: string, existing: readonly string[], missing = 'اكتب اسمًا للمشروع.', taken = NAME_TAKEN, dotted = false): string | undefined {
	const name = value.trim();
	if (!name) {
		return missing;
	}
	if (/[/\\]/.test(name)) {
		return 'لا تستعمل / أو \\ في الاسم.';
	}
	// eslint-disable-next-line no-control-regex
	if (/[\x00-\x1f\x7f]/.test(name)) {
		return 'في الاسم حرف لا يُرى. اكتبه من جديد.';
	}
	if (dotted ? /^\.{1,2}$/.test(name) : name.startsWith('.')) {
		return dotted ? 'هذا الاسم محجوز. اختر غيره.' : 'لا يبدأ الاسم بنقطة.';
	}
	if (new TextEncoder().encode(name).length > NAME_BYTES) {
		return 'الاسم طويل. اختصره.';
	}
	return existing.includes(name) ? taken : undefined;
}

export const FILE_TAKEN = 'في المشروع ملف بهذا الاسم.';

/** والملفُّ قد يبدأ بنقطة: ‎.gitignore. */
export function fileNameProblem(value: string, existing: readonly string[]): string | undefined {
	return projectNameProblem(value, existing, 'اكتب اسمًا للملف.', FILE_TAKEN, true);
}
