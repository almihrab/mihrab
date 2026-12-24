import XCTest

final class PickerTests: XCTestCase {
    /// يختار مجلدًا من «على الـiPhone»، خارج حاوية التطبيق.
    func testPickFolder() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "picker"]; app.launch()
        let name = "مشروع-خارجي"
        let cell = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@ OR identifier CONTAINS %@", name, name)).firstMatch
        let browse = app.descendants(matching: .any).matching(NSPredicate(format: "label IN %@", ["Browse", "استعراض", "تصفح"])).firstMatch
        if !cell.waitForExistence(timeout: 60), browse.exists { browse.tap(); _ = cell.waitForExistence(timeout: 10) }
        if !cell.exists {
            let mine = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS 'On My iPhone' OR label CONTAINS 'iPhone'")).firstMatch
            if mine.exists { mine.tap(); _ = cell.waitForExistence(timeout: 10) }
        }
        shot("picker")
        guard cell.exists else { print(app.debugDescription); return XCTFail("folder not in picker") }
        cell.tap()
        let open = app.buttons.matching(NSPredicate(format: "label IN %@", ["Open", "فتح"])).firstMatch
        XCTAssertTrue(open.waitForExistence(timeout: 10)); sleep(1); shot("inside"); open.tap()
        sleep(80); shot("after")
        XCUIDevice.shared.press(.home); sleep(4); app.terminate()
    }
    private func shot(_ n: String) {
        let a = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); a.name = n; a.lifetime = .keepAlways; add(a)
    }
}
