/*---------------------------------------------------------------------------------------------
 *  محراب — وصلُ لغة التطبيق بماك [T313]: يُستدعى من ‏app.ts عند الإقلاع، ومع كلّ تغييرٍ للإعداد.
 *--------------------------------------------------------------------------------------------*/

import { execFile } from 'child_process';
import { systemPreferences } from 'electron';
import { Disposable, IDisposable } from '../../base/common/lifecycle.js';
import { isMacintosh } from '../../base/common/platform.js';
import { IConfigurationService } from '../../platform/configuration/common/configuration.js';
import { ILogService } from '../../platform/log/common/log.js';
import { IMacDefaults, isArabicInterface, LANGUAGES_KEY, updateMacLanguage } from './mihrabMacLanguage.js';

const SETTING = 'window.nativeRightToLeft';

/** ‏`bundleIdentifier` غائبٌ في التشغيل من المصدر: هناك يكون المجالُ مجالَ Electron، فلا يُكتب فيه. */
export function registerMacLanguage(bundleIdentifier: string | undefined, configurationService: IConfigurationService, logService: ILogService): IDisposable {
	if (!isMacintosh || !bundleIdentifier) {
		return Disposable.None;
	}
	const defaults: IMacDefaults = {
		get: (key, type) => systemPreferences.getUserDefault(key, type),
		set: (key, value) => typeof value === 'string' ? systemPreferences.setUserDefault(key, 'string', value) : systemPreferences.setUserDefault(key, 'array', value),
		remove: key => systemPreferences.removeUserDefault(key),
		// ‏getUserDefault يرتدّ إلى لغات النظام، و‏defaults يقرأ مجالَ التطبيق وحدَه ويخرج 1 إن غاب المفتاح
		hasOwnLanguages: () => new Promise(resolve => execFile('/usr/bin/defaults', ['read', bundleIdentifier, LANGUAGES_KEY], { timeout: 5000 },
			error => resolve(!error ? true : error.code === 1 ? false : undefined)))
	};
	// العمليّةُ الرئيسة لا تعرف افتراضَ الإعداد (مسجَّلٌ في المنضدة)، فالغائبُ مفعَّل
	const isWanted = () => configurationService.getValue(SETTING) !== false && isArabicInterface(process.env['VSCODE_NLS_CONFIG']);
	const update = () => updateMacLanguage(defaults, isWanted).catch(error => logService.error(error));
	update();
	return configurationService.onDidChangeConfiguration(e => {
		if (e.affectsConfiguration(SETTING)) {
			update();
		}
	});
}
