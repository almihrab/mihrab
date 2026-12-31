// إقلاعُ محرابٍ في المتصفّح — بلا خادم.
//
// ‏`create()` هي كلُّ ما يُصدِّره بناءُ `vscode-web` المنبعيّ. وما نمرّره لها هنا هو
// **كلُّ هويّة محراب**: لا `product.json` في هذا البناء، فالإعدادُ يأتي من الصفحة.
//
// وما لا يُمرَّر مقصودٌ كذلك: لا `remoteAuthority` — ومن غيابه ينشأ كلُّ شيءٍ آخر.
// مضيفُ الامتدادات يعمل في **عاملِ ويب** لا في عمليّةِ Node، فلا طرفيّةَ لأوامر النظام ولا تصريفَ
// ولا خادمَ لغةٍ أصليّ. وهذا هو الثمنُ المدفوعُ عن قصد مقابل ألّا يكون خلف الصفحة
// جهازٌ يُخترَق.
//
// ⚠️ مصدرُ الحقيقة. ‏`build/patch_web_host.py` ينسخه إلى الشجرة المبنيّة ويؤكّد
//    التطابق. لا يُحرَّر هناك.

// ‏[WEB-12] في إطارٍ لا إقلاع: `boot-early.js` رسم رسالةً بدل المحرِّر وعلّم `__mihrabFramed`.
// والشرطُ «ليس `false` صراحةً» لا «`true`»: إن لم يُنفَّذ `boot-early.js` فلا قرار، ولا يُقلَع
// بلا قرار. ووعدٌ لا يُحَلّ يوقف الوحدةَ هنا (لا `return` في أعلى وحدة)، فلا تُستورَد الحزمة.
if (globalThis.__mihrabFramed !== false) { await new Promise(() => {}); }

// ‏[T442] «نافذة جديدة» علامةُ تبويبٍ جديدة. والمتصفّحُ ينسخ إليها ‏`sessionStorage` صاحبتِها، فبه يصلها ما طُلب معها
// (ملفُّ تعريفٍ، أو ملفٌّ يُفتح) بلا رابطٍ يستطيع غيرُنا أن يصوغه. ومعه معرّفُ صاحبتها: يُحذف، فلا تنتظر قفلَه [T658]، ويُحفظ
// باسمٍ آخر: فتبدأ فارغةً، ولا تقول إنّ في صاحبتها نصًّا (‏patches/core/mihrabTabWindow.ts) [T746].
const NEW_WINDOW = 'mihrab.newWindow';
let payload;
try {
  const asked = sessionStorage.getItem(NEW_WINDOW);
  if (asked) {
    sessionStorage.removeItem(NEW_WINDOW);
    const opener = sessionStorage.getItem('mihrab.tabWindow') ?? '';
    sessionStorage.removeItem('mihrab.tabWindow');
    payload = JSON.parse(asked);
    sessionStorage.setItem('mihrab.tabWindow.opener', opener); // آخرًا: تخزينٌ ممتلئٌ يرمي هنا، وما طُلب وصل
  }
} catch { /* تخزينٌ محجوبٌ أو طلبٌ تالف: تُقلع بلا ما طُلب معها */ }

function openTab(asked = []) {
  try { sessionStorage.setItem(NEW_WINDOW, JSON.stringify(asked)); } catch { /* تُفتح بلا ما طُلب معها */ }
  // بلا ‏`noopener`: معه لا تُنسخ ‏`sessionStorage`، ويعود الجوابُ `null` كأنّ المتصفّحَ منع.
  const opened = window.open(location.origin + location.pathname, '_blank');
  try { sessionStorage.removeItem(NEW_WINDOW); } catch { /* لم يُكتب */ }
  return !!opened;
}

// ‏[T658] علامةٌ يُعاد تحميلُها بلا قفلٍ حتّى تعمل الحزمة، فتقول هنا إنّها عائدة: فلا تأخذ علامةٌ أخرى معرّفَها ولا
// نصوصَها. والمفتاحان من ‏patches/core/mihrabTabWindow.ts.
try {
  const tab = sessionStorage.getItem('mihrab.tabWindow');
  if (tab) { localStorage.setItem('mihrab.tabWindow.back.' + tab, String(Date.now())); }
} catch { /* تخزينٌ محجوب: لا عزلَ أصلًا */ }

const boot = globalThis.__mihrabBoot || { ok() {}, fail() {} };

// ── الهويّة: مصدرٌ واحدٌ لا اثنان ──
// كانت مكتوبةً هنا حرفيًّا، فافترقت عن `product-overrides/product.json` في خمسةِ
// مفاتيح خلال أسبوع: روابطُ توثيقٍ لا وجودَ لها، و`controlUrl` — قائمةُ الإضافات
// المحظورة من Eclipse، وهي **حمايةٌ** لا زينة — سقطت بصمت.
// فصار البناءُ يشتقُّ `product.web.js` من ملفّ التجاوزات نفسِه، ونقرؤه هنا. الانحرافُ
// ممتنعٌ بالبناء لا بالانضباط.
const product = globalThis._MIHRAB_PRODUCT;
if (!product) {
  boot.fail('إعدادُ المنتَج غيرُ محمَّل (product.web.js) — بناءٌ ناقص.');
  throw new Error('mihrab: _MIHRAB_PRODUCT missing');
}

// أصلُنا موثوقٌ بداهةً: بدونه يستجوب المستخدمَ حوارُ حمايةِ روابطَ عند كلّ نقرةٍ
// داخليّة. ويُقرأ من `location` لا يُكتَب نصًّا — الحزمةُ نفسُها قد تُخدَم من نطاقٍ
// آخر أو من مسارٍ فرعيّ.
const trusted = (product.linkProtectionTrustedDomains || []).slice();
if (trusted.indexOf(location.origin) < 0) { trusted.push(location.origin); }

try {
  // استيرادٌ **ديناميّ** لا ساكن: الساكنُ يُقيَّم قبل أن يُنفَّذ سطرٌ واحدٌ من هذا
  // الملفّ، فلو فشل تحميلُ الحزمة (404 أو نوعُ MIME خاطئ — أرجحُ عطبِ نشرٍ ثابت)
  // ما بلغَنا الخبرُ أصلًا. وشاشةُ الإقلاع في `index.html` تلتقط ما يفلت من هنا.
  const { create } = await import('./out/vs/workbench/workbench.web.main.internal.js');

  create(document.body, {
    productConfiguration: {
      ...product,
      linkProtectionTrustedDomains: trusted,
      // ‏[WEB-30] ترجماتُ الإضافات المدمجة من حزمتنا المشحونة مع هذه الشجرة (رقعةُ 048)، لا من حزمةٍ يجدها البحثُ في
      // السوق: بلا هذا المفتاح يسأل المنبعُ Open VSX عن `tag:"lp-ar"` فتجيب حزمةُ طرفٍ ثالث. والعنوانُ من أصل الصفحة
      // لا نصًّا، كأصلِنا في `trusted`. و`{language}` يملؤه المنبع، فيُلحَق نصًّا: ‏`URL` يرمّز القوسين.
      builtInExtensionsLanguagePackUrlTemplate: new URL('extensions/', location.href).href + 'language-pack-{language}'
    },

    // ── الـwebviews من نطاقٍ مستقلٍّ لا من أصلِنا [WEB-13] ──
    // ⚠️ تركُ هذا فارغًا **لا** يخدمها محلّيًّا: المنبعُ يرتدّ إلى
    // `https://{{uuid}}.vscode-cdn.net/…` (environmentService.ts)، فيُرسَل عنوانُ الزائر
    // إلى شبكة مايكروسوفت ثمّ يرجع 404.
    //
    // ولا يصلح أصلُنا نفسُه كذلك: `pre/index.html` لا يعمل إلّا إن **بدأ اسمُ مضيفه
    // ببصمة** (‏`Expected '…' as hostname or subdomain!`)، فكانت كلُّ لوحةٍ فارغة:
    // «مساعدة محراب» من جولة الترحيب، ومعاينةُ Markdown، وتفاصيلُ الامتداد.
    // والبصمةُ تجزئةٌ لأصل الورشة مع معرّفٍ عشوائيٍّ لكلّ webview، يملؤها المنبعُ في
    // `{{uuid}}` (webviewElement.ts) — فلكلّ لوحةٍ أصلٌ غيرُ أصل الورشة وغيرُ أصل أختها،
    // ولا تقرأ إضافةٌ من السوق تخزينَ الورشة ولا مقابضَ ملفّاتِ الزائر.
    //
    // فالإطاراتُ من `webview` في urls.json: نطاقٌ مسجَّلٌ وحدَه لا فرعٌ تحت الموقع، فلا
    // يشارك الورشةَ جذرَها ولا كعكاتِها ولا «الموقعَ نفسَه» عند المتصفّح (‏`urls.py` يرفض
    // غيرَ ذلك). وكلُّ اسمٍ تحته (‏`<البصمة>.…`) يصل العاملَ نفسَه بمسارٍ ضيّق: `pre/` وحدَه،
    // فلا تُخدَم الورشةُ كاملةً من هناك.
    // ⚠️ في التطوير المحلّيّ تُجلَب `pre/` من هذا النطاق المنشور لا من الشجرة المحلّيّة.
    webviewEndpoint: 'https://{{uuid}}.@@webview|bare@@/out/vs/workbench/contrib/webview/browser/pre/',

    // ── ما يفتحه أوّلَ مرّة ──
    // مساحةٌ فارغةٌ لا مجلّد: لا نظامَ ملفّاتٍ على خادمٍ نفتح منه. والزائرُ يفتح
    // مجلّدًا من **جهازه** عبر File System Access.
    // ‏`open` لا يُنادى عند فتح مجلّد: الرقعةُ 050 تُدخل المجلّدَ في النافذة نفسِها [T417].
    // ⚠️ ولا مساحةَ مؤقّتةً (`tmp:`) كما يفعل vscode.dev: النصوصُ غيرُ المحفوظة تُخزَّن باسم مساحة العمل، فتبديلُها
    // يُخفي عن كلّ زائرٍ عائدٍ ما كتبه ولم يحفظه (قِيس).
    workspaceProvider: {
      workspace: undefined,
      trusted: true,
      payload,
      // ‏[T442] الورشةُ هنا تبدأ فارغة: «نافذة جديدة» هي الصفحةُ نفسُها في علامةٍ أخرى، و«إغلاق المجلّد» إعادةُ تحميلها.
      // وكان `false` يُظهر «المتصفّح منع فتحَ نافذة» ولم يُطلب فتحُها. ومجلّدٌ في علامةٍ أخرى لا يُفتح: إذنُه لا ينتقل برابط.
      async open(workspace, options) {
        if (workspace) { return false; }
        if (options?.reuse) { location.reload(); return true; }
        return openTab(options?.payload);
      }
    },

    windowIndicator: {
      label: '$(globe) محراب في المتصفّح',
      tooltip: 'محرابٌ يعمل في متصفّحك — بلا خادمٍ وبلا تثبيت',
      command: ''
    },

    // الاسمُ الصحيح `enableWorkspaceTrust` لا `workspaceTrustEnabled`: الأخيرُ ليس في
    // ‏`IWorkbenchConstructionOptions` فيُتجاهَل صامتًا، وكانت النتيجةُ تتحقّق
    // بالمصادفة (`disableWorkspaceTrust = !options.enableWorkspaceTrust`) لا بالقرار.
    // ولا شيءَ يُنفَّذ خارج عاملِ الويب أصلًا، فالسؤالُ عن الثقة بلا معنًى هنا.
    enableWorkspaceTrust: false,

    configurationDefaults: {
      'window.commandCenter': true,
      // اسمُ السمة **حرفيٌّ** ويجب أن يطابق `label` في mihrab-themes/package.json.
      // كان «محراب الداكن» والصوابُ «محراب الداكنة»، فكانت الورشةُ ترتدّ إلى
      // ‏Dark Modern — أي أنّ محرابَ المتصفّح كان يبدو VS Code. يحرسه [WEB-03].
      'workbench.colorTheme': 'محراب الداكنة',
      'workbench.iconTheme': 'mihrab-icons',
      // لوحُ الترحيب **موجودٌ ومعرَّبٌ في هذه الشجرة** (رقعتا welcome_rtl و
      // walkthroughs_drop تعملان على `src/` فتدخلان الشجرتين). و`'none'` كانت تُخفيه
      // فتترك الزائرَ الأوّلَ أمام فراغ.
      'workbench.startupEditor': 'welcomePageInEmptyWorkbench',
      'editor.fontFamily': "'Kawkab Mono', 'Noto Sans Mono', monospace",
      'editor.fontLigatures': false,
      'files.autoSave': 'afterDelay'
    },

    developmentOptions: { logLevel: 3 }   // Info: لا ضجيجَ في وحدة التحكّم
  });

  // ‏`create` لا تعيد وعدًا بالجاهزيّة؛ فنُخفي شاشةَ الإقلاع حين تظهر الورشةُ فعلًا لا
  // حين تعود الدالّة — الفرقُ ثوانٍ على اتّصالٍ بطيء.
  //
  // **ومنضدةٌ لم تلبس سمتَها لم تظهر بعد [T704].** في أوّل زيارةٍ تصل السمةُ والواجهةُ الحديثة مع الإضافات بعد أوّل رسمٍ
  // بنصف ثانية، فكان شريطُ الحالة ‎22‎ ثمّ ‎28‎ ثمّ ‎38‎ أمام الزائر ويتحرّك المحرّرُ معه (قِيس). والعائدُ سمتُه محفوظة، فلا
  // ينتظر. وصنفُ السمة المحمَّلة ينتهي بامتداد ملفّها (`-json` أو `-tmTheme`). ولا يُنتظر أكثرَ من ثانيةٍ ونصف: سمةٌ لا تصل لا تحبس المحرّر.
  const seen = new MutationObserver(() => {
    const workbench = document.querySelector('.monaco-workbench');
    if (!workbench) { return; }
    seen.disconnect();
    const dressed = () => /-(json|tmTheme)(\s|$)/.test(workbench.className);
    const theme = new MutationObserver(() => { if (dressed()) { show(); } });
    const late = setTimeout(show, 1500);
    function show() {
      theme.disconnect();
      clearTimeout(late);
      boot.ok();
      capabilityNotice();
    }
    theme.observe(workbench, { attributes: true, attributeFilter: ['class'] });
    if (dressed()) { show(); }
  });
  seen.observe(document.body, { childList: true, subtree: true });
} catch (err) {
  boot.fail('تعذّر إقلاعُ المحرِّر: ' + ((err && err.message) || err));
  console.error('[محراب]', err);
}

// ── قُل ما لا يعمل **قبل** أن يُجرَّب ──
// فايرفوكس وسفاري لا يفتحان المجلّدات، والواجهةُ تعرض عندهما فتحَ الملفّات (الرقعة 056 [T422]).
// والسببُ يُقال هنا قبل أن يبحث الزائرُ عن المجلّد، وحوارُ المنبع يُحيل إلى وثيقةٍ إنجليزيّةٍ على
// ‏aka.ms. فالتحذيرُ يسبق الضغطةَ ولا يتبعها.
//
// شريطٌ في المنضدة لا إشعارُ ورشة: طبقةُ الإقلاع لا تملك خدماتِ الورشة، فتضعه عنصرًا
// فيها حين تظهر، فوق شريط الحالة [T702].
function capabilityNotice() {
  // **مفتاحان لا مفتاحٌ واحد.** كان الشرطُ `if (!noFolders && seen)`، فزائرُ فايرفوكس
  // يرى الشريطَ في **كلّ زيارةٍ مهما ضغط «فهمت»** — وزرٌّ لا يفي بوعده يعلّم
  // المستخدمَ ألّا يثق بالأزرار. فلكلّ رسالةٍ إغلاقُها.
  const KEY = 'mihrab.web.notice.v1';
  const KEY_FS = 'mihrab.web.notice.nofs.v1';
  const noFolders = !('showDirectoryPicker' in globalThis);
  const key = noFolders ? KEY_FS : KEY;
  try { if (localStorage.getItem(key)) { return; } } catch { /* تخزينٌ محجوب */ }

  // سطرٌ رئيسٌ لحالةِ الزائر، وسطرٌ ثانٍ أخفتُ **لا يسقط أبدًا**.
  // كانت الرسالتان بديلتين، فزائرُ فايرفوكس لا يرى قطُّ «ملفّاتُك تبقى على جهازك» —
  // وهي أثمنُ ما تقوله الصفحة: قيدُ المجلّدات إزعاج، وأمانُ الملفّات **سببُ البقاء**.
  // فكان الاعتذارُ يطرد الوعد. وتسعُ كلماتٍ خافتةٍ ليست جدارَ نصّ.
  // آيفون وآيباد [T422]: كلُّ متصفّحٍ عليهما بلا فتحِ مجلّدات، فنصيحةُ Chrome أو Edge خطأ. وآيباد يعرّف نفسَه «Macintosh»، واللمسُ يميّزه.
  const ios = /iPhone|iPad|iPod/.test(navigator.userAgent)
    || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  const lead = noFolders
    ? (ios ? 'المتصفّحاتُ على آيفون وآيباد لا تفتح المجلّدات. ' : 'متصفّحك لا يفتح المجلّدات — تحتاج Chrome أو Edge. ')
      + 'ويبقى فتحُ الملفّات المفردة ' + (ios ? 'يعمل.' : 'وسحبُها إلى النافذة يعمل.')
    : 'محرابٌ يعمل في متصفّحك بلا خادم — ولا طرفيّةَ لأوامر النظام، ولا تشغيلَ إلّا بإضافةٍ تعمل في المتصفّح. وكلاهما في نسخة المكتب.';
  const tail = 'ملفّاتُك تبقى على جهازك؛ لا خادمَ خلف هذه الصفحة يقرؤها.';

  const bar = document.createElement('div');
  bar.setAttribute('role', 'status');
  bar.dir = 'rtl';
  // **ابنٌ للمنضدة لا للصفحة [T702].** كان فوق كلّ شيء (‏`z-index: 9998` على الصفحة)، فغطّى على الهاتف حقلَ لوحة
  // الأوامر وزرَّها في التنقّل السفليّ. والآن فوق اللوحات ومقابضِها (‎35‎) ودون القوائم ولوحة الأوامر، كأشرطتنا على الهاتف.
  bar.style.cssText = 'position:absolute;z-index:36;'
    + 'right:var(--mihrab-phone-right,0px);left:var(--mihrab-phone-left,0px);'
    + 'background:#13302b;color:#cfe8e3;border-top:1px solid #2ec4a6;'
    + 'padding:.85rem 1.2rem;gap:1rem;align-items:center;'
    + 'font:13px/1.9 "Noto Sans Arabic",system-ui,sans-serif';

  const body = document.createElement('div');
  body.style.flex = '1';
  const l1 = document.createElement('div');
  l1.textContent = lead;
  const l2 = document.createElement('div');
  l2.textContent = tail;
  l2.style.cssText = 'opacity:.7;font-size:12px';
  body.appendChild(l1);
  body.appendChild(l2);

  const close = document.createElement('button');
  close.type = 'button';
  close.textContent = 'فهمت';
  close.style.cssText = 'font:inherit;color:#0d1f1c;background:#2ec4a6;border:0;'
    + 'border-radius:4px;padding:.3rem 1rem;cursor:pointer'
    + (matchMedia('(pointer: coarse)').matches ? ';min-height:44px' : '');
  close.addEventListener('click', () => {
    resized.disconnect();
    bar.remove();
    try { localStorage.setItem(key, '1'); } catch { /* تخزينٌ محجوب */ }
  });

  bar.appendChild(body);
  bar.appendChild(close);

  // فوق شريط الحالة حيث هو، لا فوق ارتفاعٍ مكتوبٍ هنا: كان ‎22‎ وهو في سمتَي محراب ‎38‎، وعلى الهاتف تحته التنقّل. وإن
  // أُخفي وقف الشريطُ فوق ما تحجزه أشرطةُ الهاتف من الأسفل (‏mihrabPhoneBar.ts).
  const workbench = document.querySelector('.monaco-workbench');
  const place = () => {
    // من يكتب على الهاتف لا يبقى له فوق لوحة المفاتيح إلّا أسطر، وصفُّ المفاتيح في المنضدة ما دام يكتب (‏mihrabKeyRow.ts).
    bar.style.display = workbench.querySelector(':scope > .mihrab-key-row') ? 'none' : 'flex';
    const status = workbench.querySelector('.part.statusbar')?.getBoundingClientRect();
    bar.style.bottom = status?.height
      ? `${workbench.getBoundingClientRect().bottom - status.top}px`
      : 'var(--mihrab-phone-bar,0px)';
  };
  // الشبكةُ تتغيّر حين تنفتح لوحةُ المفاتيح أو يُدار الهاتف، وأشرطةُ الهاتف تحجز أماكنَها من هامشها. وشريطُ الحالة يتغيّر حين
  // يُخفى أو يظهر.
  const resized = new ResizeObserver(place);
  for (const el of [workbench, ...workbench.querySelectorAll(':scope > .monaco-grid-view, .part.statusbar')]) {
    resized.observe(el);
  }
  workbench.appendChild(bar);
  place();
}
