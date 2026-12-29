import XCTest

/// ما لا يحتاج مجلدًا خارجيًا ولا منتقي آبل: رسائل الروابط، والتكبير بإصبعين.
final class TouchTests: XCTestCase {
    private let app = XCUIApplication()
    override func setUp() { continueAfterFailure = false }
    private func label(_ t: String) -> XCUIElement { app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", t)).firstMatch }
    /// رسالة ظاهرة لا تسقط سؤال البريد: ينتظر إغلاقها. والبريد الثاني لا يضيف سؤالًا.
    func testLinkMessages() {
        app.launchArguments = ["-stage", "notices", "-noopen", "YES"]; app.launch()
        let far = app.alerts["رابط لمحراب على الحاسوب"], mail = app.alerts["كتابة رسالة إلى هذا العنوان؟"]
        XCTAssertTrue(far.waitForExistence(timeout: 90), "no message for a mihrab link"); shot("mihrab link")
        sleep(6); XCTAssertTrue(far.exists); far.buttons["حسنًا"].tap()
        XCTAssertTrue(mail.waitForExistence(timeout: 10), "the mail question was lost"); shot("mail after message"); mail.buttons["إلغاء"].tap()
        sleep(2); XCTAssertFalse(mail.exists, "asked twice")
        let open = app.buttons["فتح"].firstMatch; XCTAssertTrue(open.waitForExistence(timeout: 60)); open.tap()
        let failed = app.alerts["تعذر فتح الرابط"]; XCTAssertTrue(failed.waitForExistence(timeout: 20), "a link that did not open, and nothing was said"); shot("failed link"); failed.buttons["حسنًا"].tap()
        XCTAssertTrue(label("T376-DONE").waitForExistence(timeout: 30)); shot("after messages"); app.terminate()
    }
    /// يكبر المستخدم الصفحة، وينقر ويكتب وهي مكبرة، ثم يعيدها. والنقر مرتين يحدد كلمة ولا يكبر. والأرقام في السجل، ويحكم عليها verdict.py
    func testPinch() {
        app.launchArguments = ["-stage", "zoom"]; app.launch(); XCTAssertTrue(label("TYPE-NOW").waitForExistence(timeout: 90)); sleep(2)
        let web = app.webViews.firstMatch, at = { (x: Double, y: Double) in self.app.coordinate(withNormalizedOffset: CGVector(dx: x, dy: y)) }, menu = label("لوحة الأوامر...")
        web.pinch(withScale: 2.2, velocity: 2); sleep(2); shot("zoomed"); XCTAssertFalse(menu.exists, "two fingers opened a menu")
        press { at(0.5, 0.2).tap() }; XCTAssertTrue(app.keyboards.firstMatch.waitForExistence(timeout: 10), "no keyboard while zoomed"); sleep(2); shot("keyboard while zoomed")
        at(0.5, 0.3).doubleTap(); sleep(2); shot("double tap")
        app.typeText("س") /* لا زر من اللوحة: المحاكي قد يعد لوحة الماك خارجية فيخفيها */; sleep(2); shot("typed while zoomed")
        web.pinch(withScale: 0.2, velocity: -2); sleep(2); shot("back"); XCTAssertFalse(menu.exists)
        XCTAssertTrue(label("T376-DONE").waitForExistence(timeout: 60)); app.terminate()
    }
}
