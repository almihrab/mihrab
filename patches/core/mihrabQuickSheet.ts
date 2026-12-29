/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — لوحةُ الأوامر وكلُّ اختيارٍ سريعٍ لوحًا سفليًّا على الهاتف (الطبقة 3) [PHN-01 · T366].
 *
 *  الحقلُ أسفلَ اللوح قربَ الإبهام، والنتائجُ فوقه. وما يُختار منه لا تنفتح له لوحةُ المفاتيح حتّى يُلمس حقلُه، وما يُكتب فيه (‏InputBox:
 *  اسمٌ أو رسالة) تنفتح له من أوّله (قرارُ المالك 2026-12-27). والمؤشّرُ في الحقل في الحالين: لوحةٌ موصولةٌ تكتب بلا لمس.
 *  الموضعُ والترتيبُ من ‏mihrabQuickSheet.css، والمنبعُ كما هو إلّا ارتفاعَ صفوفه (‏mihrabQuickRows.ts): هنا المقبضُ والستارُ
 *  ولوحةُ المفاتيح ونصُّ الحقل الخافت [T917] وجوابُ الارتفاع. والرجوعُ في ‏mihrabPhoneShell.ts.
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py).
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabQuickSheet.css';
import { $, addDisposableListener, EventType } from '../../base/browser/dom.js';
import { Disposable, MutableDisposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { IContextKeyService } from '../../platform/contextkey/common/contextkey.js';
import { phoneQuickRow, setInputKeyboard, setQuickRowSize } from '../../platform/quickinput/browser/mihrabQuickRows.js';
import { IQuickInputService, IQuickPick, IQuickPickItem, QuickInputType } from '../../platform/quickinput/common/quickInput.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { dragToClose } from './mihrabMenuSheet.js';
import { PHONE_CONTEXT, textScale } from './mihrabPhone.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';
import { commandHint, QuickTyping } from './mihrabSheet.js';

export class MihrabQuickSheet extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabQuickSheet';

	private readonly scrim = $('div.mihrab-sheet-scrim.mihrab-quick-scrim', { 'aria-hidden': 'true' });
	private readonly typing = new QuickTyping();
	private readonly value = this._register(new MutableDisposable());
	private field: HTMLInputElement | undefined;

	constructor(
		@IQuickInputService private readonly quickInputService: IQuickInputService,
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IContextKeyService private readonly contextKeyService: IContextKeyService,
		@IMihrabShellService shell: IMihrabShellService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		// تُسأل عند كلّ قائمةٍ تُملأ، فتتبع خطَّ النظام وجهازًا يُطوى من غير إعادة تشغيل.
		setQuickRowSize(upstream => this.phone ? phoneQuickRow(upstream, textScale(shell.fontScale)) : upstream);
		setInputKeyboard(() => !this.phone);
		this._register(quickInputService.onShow(() => this.show()));
		this._register(quickInputService.onHide(() => {
			this.typing.hidden();
			this.value.clear();
			this.scrim.remove();
		}));
		// لمسُ الستار يغلق ويعيد المؤشّرَ إلى المحرّر، ولا يغلق ما طلب صاحبُه أن يبقى. ولا يُغلقه إلّا لمسٌ بدأ عليه: نقرةُ الزرّ الذي
		// فتح اللوحَ قد تقع عليه.
		let down = false;
		this._register(addDisposableListener(this.scrim, EventType.POINTER_DOWN, () => { down = true; }));
		this._register(addDisposableListener(this.scrim, EventType.MOUSE_DOWN, e => e.preventDefault()));
		this._register(addDisposableListener(this.scrim, EventType.CLICK, () => {
			if (down && !quickInputService.currentQuickInput?.ignoreFocusOut) {
				quickInputService.cancel();
			}
			down = false;
		}));
	}

	private get phone(): boolean {
		return !!this.contextKeyService.getContextKeyValue(PHONE_CONTEXT);
	}

	/** يسبق وضعَ المؤشّر في الحقل: المنبعُ يخبر بالفتح ثمّ يضعه. */
	private show(): void {
		const field = this.field ??= this.attach();
		if (field) {
			const input = this.quickInputService.currentQuickInput;
			const keyboard = !this.phone || this.typing.shown(input?.type === QuickInputType.InputBox);
			field.inputMode = keyboard ? '' : 'none';
			field.enterKeyHint = this.phone && input?.type === QuickInputType.InputBox ? 'done' : ''; // مفتاحُ التأكيد يقول «تمّ» بكلمةٍ أو علامة، ولا جملةَ تشرحه [T977]
			// من الاختيار نفسِه لا من الحقل: المنبعُ يخبر بالفتح قبل أن يكتب فيه. ويتبع قيمتَه: يكتبها صاحبُه، أو لوحةٌ موصولةٌ بلا لمس.
			const pick = input?.type === QuickInputType.QuickPick ? input as IQuickPick<IQuickPickItem> : undefined;
			const hint = (value: string | undefined) => this.hint(commandHint(value, field.inputMode !== 'none'));
			hint(pick?.value);
			this.value.value = pick?.onDidChangeValue(hint);
		}
		this.layoutService.mainContainer.append(this.scrim); // والورقةُ تُظهره للّوح وحدَه، فيزول إن فُتح جهازٌ يُطوى
	}

	/** ترسمه الورقةُ بعد «>»، فلا يدخل في ما يُبحث به. */
	private hint(text: string | undefined): void {
		const box = this.field?.parentElement;
		if (text) {
			box?.setAttribute('data-mihrab-hint', text);
		} else {
			box?.removeAttribute('data-mihrab-hint');
		}
	}

	/** اللوحُ يُبنى عند أوّل فتحٍ ويبقى: المقبضُ والمستمعُ مرّةً واحدة. */
	private attach(): HTMLInputElement | undefined {
		const widget = this.layoutService.mainContainer.querySelector<HTMLElement>(':scope > .quick-input-widget');
		const field = widget?.querySelector<HTMLInputElement>('.quick-input-filter .input');
		if (!widget || !field) {
			return undefined;
		}
		const head = $('.mihrab-menu-head.mihrab-quick-head', { 'aria-hidden': 'true' }, $('.grip'));
		widget.prepend(head);
		dragToClose(head, () => this.quickInputService.cancel());
		// قبل أن يرى المتصفّحُ اللمسة، فتنفتح لوحةُ المفاتيح بها.
		this._register(addDisposableListener(field, EventType.POINTER_DOWN, () => {
			this.typing.touched();
			field.inputMode = '';
			this.hint(undefined);
		}));
		return field;
	}
}

registerWorkbenchContribution2(MihrabQuickSheet.ID, MihrabQuickSheet, WorkbenchPhase.BlockRestore);
