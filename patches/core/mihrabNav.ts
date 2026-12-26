/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — وجهاتُ التنقّل السفليّ على الهاتف ومنطقُه (الطبقة 3) [PHN-01 · T399].
 *
 *  بلا استيرادٍ من المنبع، فيختبره ‏tests/apply/phone_nav.test.mjs بـnode وحدَه. والشريطُ نفسُه في ‏mihrabPhoneNav.ts.
 *--------------------------------------------------------------------------------------------*/

/** ارتفاعُ الشريط: 60 كما في المواصفة (‏ux/الهاتف). */
export const NAV_HEIGHT = 60;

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

/**
 * الوجهاتُ الخمس من أوّل السطر (اليمين): الثلاثُ الأولى واحدةٌ في التطبيق والمتصفّح، والأوامرُ في الوسط.
 * في التطبيق الطرفيّةُ والتغييرات. وفي المتصفّح الإضافاتُ، والموضعُ الخامس للإعدادات فارغٌ حتّى تتّسع لعرض الهاتف
 * ويُغلقها الرجوع (‏T420، ‏T400): قرارُ 2026-12-25. والفارغُ ‏undefined، فلا تنتقل الأوامرُ عن الوسط.
 */
export function navItems(app: boolean): readonly (INavItem | undefined)[] {
	return app ? [FILES, SEARCH, COMMANDS, TERMINAL, CHANGES] : [FILES, SEARCH, COMMANDS, EXTENSIONS, undefined];
}

/** ما يظهر الآن: الشريطُ الجانبيّ ووجهتُه، واللوحة. */
export interface INavState {
	readonly sidebar: string | undefined;
	readonly panel: boolean;
}

/** الوجهةُ الظاهرة، إن كانت إحدى الخمس. والشريطُ الجانبيّ أوّلًا: هو فوق اللوحة على الهاتف (‏T364)، فاللوحةُ تحته لا تُعلَّم وإن لم يكن من الخمس. */
export function navActive(items: readonly (INavItem | undefined)[], state: INavState): string | undefined {
	return items.find(i => i?.view && i.view === state.sidebar)?.id
		?? (state.panel && !state.sidebar ? items.find(i => i?.panel)?.id : undefined);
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
