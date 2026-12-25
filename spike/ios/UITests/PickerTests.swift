import XCTest

final class PickerTests: XCTestCase {
    /// يختار مجلدًا من «على الـiPhone»، خارج حاوية التطبيق.
    func testPickFolder() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "picker"]; app.launch()
        let name = "مشروع-خارجي"
        let cell = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@ OR identifier CONTAINS %@", name, name)).firstMatch
        let browse = app.descendants(matching: .any).matching(NSPredicate(format: "label IN %@", ["Browse", "استعراض", "تصفح"])).firstMatch
        let mine = app.cells.matching(NSPredicate(format: "label CONTAINS 'iPhone'")).firstMatch
        // المنتقي يفتح على آخر مكان: قد يكون الأخيرة، أو مجلد محراب نفسه. النقر على «استعراض» مرة أخرى يعود إلى الأصل.
        XCTAssertTrue(browse.waitForExistence(timeout: 120))
        for round in 0..<8 where !cell.waitForExistence(timeout: round == 0 ? 20 : 8) {
            shot("round\(round)")
            if mine.exists { mine.tap() } else if browse.exists { browse.tap() }
        }
        shot("picker")
        guard cell.exists else { print(app.debugDescription); return XCTFail("folder not in picker") }
        cell.tap()
        let open = app.buttons.matching(NSPredicate(format: "label IN %@", ["Open", "فتح"])).firstMatch
        XCTAssertTrue(open.waitForExistence(timeout: 10)); sleep(1); shot("inside"); open.tap()
        sleep(100); shot("after")
        XCUIDevice.shared.press(.home); sleep(4); app.terminate()
    }
    private func shot(_ n: String) {
        let a = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); a.name = n; a.lifetime = .keepAlways; add(a)
    }
}
