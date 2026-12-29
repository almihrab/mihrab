/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — وجهاتُ التنقّل السفليّ على الهاتف ومنطقُه، وبنودُ «المزيد» (الطبقة 3) [PHN-01 · T399 · T671].
 *
 *  بلا استيرادٍ من المنبع، فيختبره ‏tests/apply/phone_nav.test.mjs بـnode وحدَه. والشريطُ نفسُه في ‏mihrabPhoneNav.ts.
 *--------------------------------------------------------------------------------------------*/

/** ارتفاعُ الشريط: 60 كما في المواصفة (‏ux/الهاتف). */
export const NAV_HEIGHT = 60;

/** عرضُه عمودًا والهاتفُ بالعرض [T409]. */
export const NAV_SIDE_WIDTH = 64;

export interface INavItem {
	readonly id: string;
	readonly label: string;
	/** أيقونةُ codicon، أو ‏'arch' لقوس محراب. */
	readonly icon: string;
	/** ما يُشغَّل باللمس. */
	readonly command: string;
	/** الوجهةُ شريطٌ جانبيّ بهذا المعرّف، فاللمسةُ وهو ظاهرٌ تُغلقه. */
	readonly view?: string;
	/** الوجهةُ اللوحة (الطرفيّة)، فاللمسةُ وهي ظاهرةٌ تُغلقها. */
	readonly panel?: true;
}

const FILES: INavItem = { id: 'files', label: 'الملفّات', icon: 'files', command: 'workbench.view.explorer', view: 'workbench.view.explorer' };
const SEARCH: INavItem = { id: 'search', label: 'البحث', icon: 'search', command: 'workbench.view.search', view: 'workbench.view.search' };
const COMMANDS: INavItem = { id: 'commands', label: 'الأوامر', icon: 'arch', command: 'workbench.action.showCommands' };
const EXTENSIONS: INavItem = { id: 'extensions', label: 'الإضافات', icon: 'extensions', command: 'workbench.view.extensions', view: 'workbench.view.extensions' };
const TERMINAL: INavItem = { id: 'terminal', label: 'الطرفيّة', icon: 'terminal', command: 'workbench.action.terminal.focus', panel: true };
const CHANGES: INavItem = { id: 'changes', label: 'التغييرات', icon: 'source-control', command: 'workbench.view.scm', view: 'workbench.view.scm' };
/** أمرُ «المزيد»: يفتح قائمةً بأهمّ ما في «ملف» و«تحرير»، وقوائمُهما مخفيّةٌ على الهاتف [T671]. */
export const MORE_COMMAND = 'mihrab.phone.more';
const MORE: INavItem = { id: 'more', label: 'المزيد', icon: 'menu', command: MORE_COMMAND };

/**
 * الوجهاتُ الخمس من أوّل السطر (اليمين): الثلاثُ الأولى والخامسةُ واحدةٌ في التطبيق والمتصفّح، والأوامرُ في الوسط.
 * الرابعةُ في التطبيق الطرفيّة، وفي المتصفّح الإضافات. والخامسةُ «المزيد» [T671]: لم يجد المالكُ على الهاتف كيف يُنشئ ملفًّا،
 * فقوائمُ «ملف» و«تحرير» مخفيّةٌ مع شريط النشاط (قرارُه 2026-12-26). والتغييراتُ والإضافاتُ في التطبيق في أوّل «المزيد».
 */
export function navItems(app: boolean): readonly INavItem[] {
	return app ? [FILES, SEARCH, COMMANDS, TERMINAL, MORE] : [FILES, SEARCH, COMMANDS, EXTENSIONS, MORE];
}

/** مجموعاتُ «المزيد»، بينها فواصلُ كما في النموذج: التغييراتُ والإضافات، فالملفّ، فالتحرير، فالضبط، فكلُّ الأوامر. */
export type MoreGroup = 'changes' | 'notifications' | 'file' | 'edit' | 'settings' | 'commands';

/** بندٌ في قائمة «المزيد»: اسمُه، وأيقونةُ codicon، والأمرُ الذي يشغّله، ومجموعتُه. */
export interface IMoreItem {
	readonly id: string;
	readonly label: string;
	readonly icon: string;
	readonly command: string;
	readonly group: MoreGroup;
}

/** «كل القوائم»: قوائمُ «ملف» و«تحرير» وأخواتُها صفحاتٍ في اللوح، وشريطُها مخفيٌّ على الهاتف. قائمةٌ لا أمر، فلا يسجّلها أحد. */
export const ALL_MENUS = 'mihrab.phone.allMenus';
/** «الحساب»: تُقرأ الحساباتُ من مزوّداتها ثمّ تُفتح قائمتُها، فهو أمرٌ يفتح لوحًا. */
export const ACCOUNT_COMMAND = 'mihrab.phone.account';

const more = (group: MoreGroup, id: string, label: string, icon: string, command: string): IMoreItem => ({ id, label, icon, command, group });
const OPEN_FOLDER = more('file', 'openFolder', 'فتح مجلد...', 'folder-opened', 'workbench.action.files.openFolder');

/**
 * بنودُ «المزيد» بترتيبها [T671]: في التطبيق التغييراتُ فالإضافاتُ أوّلًا، ولا مكانَ لهما في الشريط [T978]. وبلا مجلّدٍ مفتوحٍ «فتح مجلد» أوّلُ ما يُرى
 * (قرارُ المالك 2026-12-26): بلا مجلّدٍ لا يرى المطوّرُ ملفّاتِه في «الملفّات». ثمّ الحفظ، فالتراجع، فما يُضبط، وآخرُها كلُّ الأوامر.
 * و‏`has` يُسقط أمرًا لا يسجّله المنبعُ هنا. وهو يسأل عن التسجيل لا عن شرط التفعيل: أمرٌ مسجَّلٌ شرطُه كاذبٌ يبقى بندُه.
 * و«الحساب» مع ما يُضبط، و«كل القوائم» قبل «كل الأوامر» [T681]. و‏`notifications` اسمُ بندها حين يكون شريطُ الحالة مخفيًّا [T623].
 */
export function moreItems(app: boolean, folder: boolean, has: (command: string) => boolean, notifications?: string): readonly IMoreItem[] {
	return [
		...(app ? [CHANGES, EXTENSIONS].map(i => more('changes', i.id, i.label, i.icon, i.command)) : []),
		...(notifications ? [more('notifications', 'notifications', notifications, 'bell', 'notifications.showList')] : []),
		...(folder ? [] : [OPEN_FOLDER]),
		more('file', 'newFile', 'ملف نصي جديد', 'new-file', 'workbench.action.files.newUntitledFile'),
		more('file', 'openFile', 'فتح ملف...', 'go-to-file', 'workbench.action.files.openFile'),
		...(folder ? [OPEN_FOLDER] : []),
		more('file', 'save', 'حفظ', 'save', 'workbench.action.files.save'),
		more('file', 'saveAs', 'حفظ باسم...', 'save-as', 'workbench.action.files.saveAs'),
		more('edit', 'undo', 'تراجع', 'discard', 'undo'),
		more('edit', 'redo', 'إعادة', 'redo', 'redo'),
		more('settings', 'theme', 'السمة...', 'color-mode', 'workbench.action.selectTheme'),
		more('settings', 'settings', 'الإعدادات', 'settings-gear', 'workbench.action.openSettings'),
		more('settings', 'keybindings', 'اختصارات لوحة المفاتيح', 'keyboard', 'workbench.action.openGlobalKeybindings'),
		more('settings', 'account', 'الحساب', 'account', ACCOUNT_COMMAND),
		more('commands', 'menus', 'كل القوائم', 'menu', ALL_MENUS),
		more('commands', 'commands', 'كل الأوامر...', 'list-flat', COMMANDS.command),
	].filter(i => i.command === ALL_MENUS || has(i.command));
}

/** صفوفُ اللوح: البنودُ بترتيبها، وفاصلٌ بين مجموعتين. */
export function moreRows<A>(items: readonly IMoreItem[], row: (item: IMoreItem) => A, separator: () => A): readonly A[] {
	return items.flatMap((i, n) => [
		...(n > 0 && items[n - 1].group !== i.group ? [separator()] : []),
		row(i),
	]);
}

/** حسابٌ في «الحساب»: مزوّدُه واسمُه، وما يُفعل به بأوامر المنبع (‏globalCompositeBar.ts). */
export interface IPhoneAccount {
	readonly provider: string;
	readonly providerLabel: string;
	readonly label: string;
}

/** حساباتُ المزوّدات كلِّها. مزوّدٌ يفشل، أو أُزيل أثناء القراءة، يُتخطّى ولا يُخفي حساباتِ غيره. وما يبدأ بـ‏`internal` داخليٌّ في المنبع. */
export async function phoneAccounts(providers: readonly string[], internal: string, label: (provider: string) => string, accounts: (provider: string) => Promise<readonly { readonly label: string }[]>): Promise<readonly IPhoneAccount[]> {
	const found = await Promise.all(providers.filter(id => !id.startsWith(internal)).map(async provider => {
		try {
			const names = new Set((await accounts(provider)).map(account => account.label));
			const providerLabel = label(provider);
			return [...names].map(name => ({ provider, providerLabel, label: name }));
		} catch {
			return [];
		}
	}));
	return found.flat();
}

/** ما يظهر الآن: الشريطُ الجانبيّ ووجهتُه، واللوحة. */
export interface INavState {
	readonly sidebar: string | undefined;
	readonly panel: boolean;
}

/** الوجهةُ الظاهرة، إن كانت إحدى الخمس. والشريطُ الجانبيّ أوّلًا: هو فوق اللوحة على الهاتف (‏T364)، فاللوحةُ تحته لا تُعلَّم وإن لم يكن من الخمس. */
export function navActive(items: readonly INavItem[], state: INavState): string | undefined {
	return items.find(i => i.view && i.view === state.sidebar)?.id
		?? (state.panel && !state.sidebar ? items.find(i => i.panel)?.id : undefined);
}

/** ما تفعله اللمسة: الوجهةُ الظاهرةُ تُغلَق فيعود المحرّر، وغيرُها يُفتح. */
export function navAction(item: INavItem, state: INavState): 'closeSidebar' | 'closePanel' | 'run' {
	if (item.view && item.view === state.sidebar) {
		return 'closeSidebar';
	}
	if (item.panel && state.panel && !state.sidebar) {
		return 'closePanel';
	}
	return 'run';
}
