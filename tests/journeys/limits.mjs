// جدولُ الحدود [UXJ-01]: خطواتٌ لا وجودَ لها على منصّةٍ بعينها، بسببها. ما ليس هنا ولم ينجح يُفشل التشغيلة.
const NO_UPDATER = "لا محدِّثَ مدمجًا هنا: السؤالُ في الجلسة الثانية هو المنتظَر";
const MAC_MENUS = "قوائمُ ماك يرسمها النظامُ خارج النافذة: تُصوَّر في r06 مفتوحة";
const UPDATER = "على ويندوز محدِّثٌ مدمج، فلا يسأل محرابٌ عن فحص الإصدارات";

export const LIMITS = {
  "win-x64-setup": { "r02/consent-no": UPDATER, "r02/consent-remembered": UPDATER, "r02/consent-yes": UPDATER },
  "win-x64-zip": { "r02/consent-no": UPDATER, "r02/consent-remembered": UPDATER, "r02/consent-yes": UPDATER },
  "mac-arm64": { "r02/updater-silent": NO_UPDATER, "m9/hover-menu": MAC_MENUS },
  "mac-x64": { "r02/updater-silent": NO_UPDATER, "m9/hover-menu": MAC_MENUS },
  "linux-x64-deb": { "r02/updater-silent": NO_UPDATER },
  "linux-x64-tar": { "r02/updater-silent": NO_UPDATER },
};
