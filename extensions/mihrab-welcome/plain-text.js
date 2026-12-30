"use strict";
/**
 * نصُّ الرسالة يُعرض كما كُتب [SEC-11]. كلُّ رسالةٍ ليست ثابتةً تمرّ من هنا كاملةً، ويحرس ذلك plain-text.test.js.
 */
const plain = (text) => String(text).replace(/\](?=\()/g, "] ");

module.exports = { plain };
